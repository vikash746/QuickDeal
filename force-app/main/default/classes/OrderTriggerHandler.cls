/**
 * Trigger handler for Order__c enforcing R6 (all-or-nothing stock reduction on shipment).
 * Governor-limit safe: at most 2 SOQL queries and 1 DML update for any batch up to 200 orders.
 */
public with sharing class OrderTriggerHandler {
    /**
     * Reduces Product__c.Stock_Qty__c when Order__c.Status__c transitions to 'Shipped'.
     * Uses a running stock map so competing orders in the same save validate accurately.
     */
    public static void handleShipped(List<Order__c> newList, Map<Id, Order__c> oldMap) {
        if (newList == null || newList.isEmpty() || oldMap == null) {
            return;
        }

        List<Order__c> shippedOrders = new List<Order__c>();
        Set<Id> shippedOrderIds = new Set<Id>();

        for (Order__c ord : newList) {
            Order__c oldOrd = oldMap.get(ord.Id);
            if (oldOrd != null && oldOrd.Status__c != 'Shipped' && ord.Status__c == 'Shipped') {
                shippedOrders.add(ord);
                shippedOrderIds.add(ord.Id);
            }
        }

        if (shippedOrderIds.isEmpty()) {
            return;
        }

        // SOQL #1: Fetch all order items for newly shipped orders.
        List<Order_Item__c> orderItems = [
            SELECT Id, Order__c, Product__c, Quantity__c
            FROM Order_Item__c
            WHERE Order__c IN :shippedOrderIds
        ];

        Map<Id, List<Order_Item__c>> itemsByOrder = new Map<Id, List<Order_Item__c>>();
        Set<Id> productIds = new Set<Id>();

        for (Order_Item__c item : orderItems) {
            if (item.Product__c == null) {
                continue;
            }
            if (!itemsByOrder.containsKey(item.Order__c)) {
                itemsByOrder.put(item.Order__c, new List<Order_Item__c>());
            }
            itemsByOrder.get(item.Order__c).add(item);
            productIds.add(item.Product__c);
        }

        if (productIds.isEmpty()) {
            return;
        }

        // SOQL #2: Lock and fetch current stock for all referenced products.
        Map<Id, Product__c> productsById = new Map<Id, Product__c>([
            SELECT Id, Name, Stock_Qty__c
            FROM Product__c
            WHERE Id IN :productIds
            FOR UPDATE
        ]);

        Map<Id, Decimal> runningStock = new Map<Id, Decimal>();
        for (Product__c prod : productsById.values()) {
            runningStock.put(prod.Id, prod.Stock_Qty__c == null ? 0 : prod.Stock_Qty__c);
        }

        Set<Id> updatedProductIds = new Set<Id>();

        for (Order__c ord : shippedOrders) {
            List<Order_Item__c> items = itemsByOrder.get(ord.Id);
            if (items == null || items.isEmpty()) {
                continue;
            }

            // Aggregate quantities per product within this order so validation is all-or-nothing.
            Map<Id, Decimal> requestedByProduct = new Map<Id, Decimal>();
            for (Order_Item__c item : items) {
                Decimal qty = item.Quantity__c == null ? 0 : item.Quantity__c;
                Decimal prev = requestedByProduct.containsKey(item.Product__c)
                    ? requestedByProduct.get(item.Product__c)
                    : 0;
                requestedByProduct.put(item.Product__c, prev + qty);
            }

            try {
                for (Id prodId : requestedByProduct.keySet()) {
                    Product__c prod = productsById.get(prodId);
                    if (prod == null) {
                        continue;
                    }
                    Decimal available = runningStock.get(prodId);
                    Decimal requested = requestedByProduct.get(prodId);

                    if (available < requested) {
                        String message =
                            'Insufficient stock for ' +
                            prod.Name +
                            '. Available: ' +
                            formatNumber(available) +
                            ', Requested: ' +
                            formatNumber(requested);
                        throw new InsufficientStockException(message);
                    }
                }

                // All items passed validation — commit deductions to running stock map.
                for (Id prodId : requestedByProduct.keySet()) {
                    Decimal remaining = runningStock.get(prodId) - requestedByProduct.get(prodId);
                    runningStock.put(prodId, remaining);
                    updatedProductIds.add(prodId);
                }
            } catch (InsufficientStockException ex) {
                System.debug(
                    LoggingLevel.ERROR,
                    'QuickDeal shipping stock error on order ' + ord.Name + ' (' + ord.Id + '): ' + ex.getMessage()
                );
                ord.addError(ex.getMessage());
            }
        }

        if (!updatedProductIds.isEmpty()) {
            List<Product__c> productsToUpdate = new List<Product__c>();
            for (Id prodId : updatedProductIds) {
                productsToUpdate.add(
                    new Product__c(Id = prodId, Stock_Qty__c = runningStock.get(prodId))
                );
            }
            // Single bulkified DML statement.
            update productsToUpdate;
        }
    }

    private static String formatNumber(Decimal val) {
        if (val == null) {
            return '0';
        }
        Decimal stripped = val.stripTrailingZeros();
        return stripped.scale() <= 0 ? String.valueOf(stripped.longValue()) : stripped.toPlainString();
    }
}
