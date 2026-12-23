/**
 * Controller for the orderSummary Lightning Web Component (A11).
 */
public with sharing class OrderSummaryController {
    public class OrderItemRow {
        @AuraEnabled public Id id;
        @AuraEnabled public String productName;
        @AuraEnabled public Decimal quantity;
        @AuraEnabled public Decimal unitPrice;
        @AuraEnabled public Decimal lineTotal;

        public OrderItemRow(Order_Item__c item) {
            this.id = item.Id;
            this.productName = item.Product__r != null ? item.Product__r.Name : '';
            this.quantity = item.Quantity__c == null ? 0 : item.Quantity__c;
            this.unitPrice = item.Unit_Price__c == null ? 0 : item.Unit_Price__c;
            this.lineTotal = item.Line_Total__c == null ? 0 : item.Line_Total__c;
        }
    }

    public class OrderSummaryWrapper {
        @AuraEnabled public Id orderId;
        @AuraEnabled public String orderNumber;
        @AuraEnabled public Integer itemCount;
        @AuraEnabled public Decimal grossAmount;
        @AuraEnabled public Decimal discountPercent;
        @AuraEnabled public Decimal netAmount;
        @AuraEnabled public String priority;
        @AuraEnabled public String status;
        @AuraEnabled public List<OrderItemRow> items;
    }

    @AuraEnabled(cacheable=true)
    public static OrderSummaryWrapper getSummary(Id orderId) {
        if (orderId == null) {
            throw new AuraHandledException('Order ID is required to load the order summary.');
        }

        List<Order__c> orders = [
            SELECT Id, Name, Item_Count__c, Total_Amount__c, Discount_Percent__c, Net_Amount__c, Priority_Label__c, Status__c
            FROM Order__c
            WHERE Id = :orderId
            WITH USER_MODE
            LIMIT 1
        ];

        if (orders.isEmpty()) {
            throw new AuraHandledException('Order record not found or you do not have access.');
        }

        Order__c ord = orders[0];
        List<Order_Item__c> orderItems = [
            SELECT Id, Product__r.Name, Quantity__c, Unit_Price__c, Line_Total__c
            FROM Order_Item__c
            WHERE Order__c = :orderId
            WITH USER_MODE
            ORDER BY Name ASC
        ];

        OrderSummaryWrapper summary = new OrderSummaryWrapper();
        summary.orderId = ord.Id;
        summary.orderNumber = ord.Name;
        summary.itemCount = ord.Item_Count__c == null ? 0 : ord.Item_Count__c.intValue();
        summary.grossAmount = ord.Total_Amount__c == null ? 0 : ord.Total_Amount__c;
        summary.discountPercent = ord.Discount_Percent__c == null ? 0 : ord.Discount_Percent__c;
        summary.netAmount = ord.Net_Amount__c == null ? 0 : ord.Net_Amount__c;
        summary.priority = ord.Priority_Label__c;
        summary.status = ord.Status__c;
        summary.items = new List<OrderItemRow>();

        for (Order_Item__c item : orderItems) {
            summary.items.add(new OrderItemRow(item));
        }

        return summary;
    }
}
