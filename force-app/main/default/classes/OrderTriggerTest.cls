/**
 * Unit and bulk tests for OrderTrigger and OrderTriggerHandler (A8).
 * Target: >= 90% coverage across trigger and handler with meaningful assertions.
 */
@isTest
private class OrderTriggerTest {
    @TestSetup
    static void setupData() {
        Account acc = new Account(
            Name = 'Apex Test Solutions',
            Industry = 'IT Services',
            BillingCity = 'Chennai',
            Customer_Code__c = 'TST01'
        );
        insert acc;

        List<Product__c> products = new List<Product__c>{
            new Product__c(
                Name = 'Mechanical Keyboard',
                Product_Code__c = 'TP003',
                Category__c = 'Accessories',
                Unit_Price__c = 3500,
                Stock_Qty__c = 120,
                Active__c = true
            ),
            new Product__c(
                Name = 'Wireless Mouse',
                Product_Code__c = 'TP002',
                Category__c = 'Accessories',
                Unit_Price__c = 800,
                Stock_Qty__c = 200,
                Active__c = true
            )
        };
        insert products;

        Order__c sampleOrder = new Order__c(
            Account__c = acc.Id,
            Order_Ref__c = 'TORD-1002',
            Order_Date__c = Date.today(),
            Status__c = 'Submitted',
            Discount_Percent__c = 0
        );
        insert sampleOrder;

        insert new List<Order_Item__c>{
            new Order_Item__c(
                Order__c = sampleOrder.Id,
                Product__c = products[0].Id,
                Quantity__c = 10,
                Unit_Price__c = 3500
            ),
            new Order_Item__c(
                Order__c = sampleOrder.Id,
                Product__c = products[1].Id,
                Quantity__c = 10,
                Unit_Price__c = 800
            )
        };
    }

    @isTest
    static void shipOrder_reducesStock() {
        Order__c ord = [SELECT Id, Status__c FROM Order__c WHERE Order_Ref__c = 'TORD-1002' LIMIT 1];
        ord.Status__c = 'Shipped';

        Test.startTest();
        update ord;
        Test.stopTest();

        Map<String, Decimal> stockByCode = new Map<String, Decimal>();
        for (Product__c p : [SELECT Product_Code__c, Stock_Qty__c FROM Product__c WHERE Product_Code__c IN ('TP003', 'TP002')]) {
            stockByCode.put(p.Product_Code__c, p.Stock_Qty__c);
        }

        System.assertEquals(110, stockByCode.get('TP003'), 'Mechanical Keyboard stock should decrease from 120 to 110.');
        System.assertEquals(190, stockByCode.get('TP002'), 'Wireless Mouse stock should decrease from 200 to 190.');
    }

    @isTest
    static void shipOrder_insufficientStock_blocked() {
        Account acc = [SELECT Id FROM Account WHERE Customer_Code__c = 'TST01' LIMIT 1];
        Product__c keyboard = [SELECT Id FROM Product__c WHERE Product_Code__c = 'TP003' LIMIT 1];

        Product__c laptop = new Product__c(
            Name = 'Laptop Pro 14',
            Product_Code__c = 'TP001',
            Category__c = 'Computers',
            Unit_Price__c = 65000,
            Stock_Qty__c = 40,
            Active__c = true
        );
        insert laptop;

        Order__c ord = new Order__c(
            Account__c = acc.Id,
            Order_Ref__c = 'TORD-1008',
            Order_Date__c = Date.today(),
            Status__c = 'Submitted',
            Discount_Percent__c = 0
        );
        insert ord;

        insert new List<Order_Item__c>{
            new Order_Item__c(Order__c = ord.Id, Product__c = keyboard.Id, Quantity__c = 3, Unit_Price__c = 3500),
            new Order_Item__c(Order__c = ord.Id, Product__c = laptop.Id, Quantity__c = 50, Unit_Price__c = 65000)
        };

        ord.Status__c = 'Shipped';

        Test.startTest();
        Database.SaveResult sr = Database.update(ord, false);
        Test.stopTest();

        System.assertEquals(false, sr.isSuccess(), 'Order with insufficient stock must be blocked.');
        System.assert(
            sr.getErrors()[0].getMessage().contains('Insufficient stock for Laptop Pro 14. Available: 40, Requested: 50'),
            'Unexpected error message: ' + sr.getErrors()[0].getMessage()
        );

        Product__c laptopAfter = [SELECT Stock_Qty__c FROM Product__c WHERE Id = :laptop.Id];
        Product__c keyboardAfter = [SELECT Stock_Qty__c FROM Product__c WHERE Id = :keyboard.Id];
        System.assertEquals(40, laptopAfter.Stock_Qty__c, 'Laptop stock must remain 40.');
        System.assertEquals(120, keyboardAfter.Stock_Qty__c, 'Keyboard stock must remain 120 (all-or-nothing rollback).');
    }

    @isTest
    static void shipOrders_bulk200() {
        Account acc = [SELECT Id FROM Account WHERE Customer_Code__c = 'TST01' LIMIT 1];
        Product__c bulkProd = new Product__c(
            Name = 'USB-C Dock',
            Product_Code__c = 'TPBULK',
            Category__c = 'Accessories',
            Unit_Price__c = 7500,
            Stock_Qty__c = 1000,
            Active__c = true
        );
        insert bulkProd;

        List<Order__c> orders = new List<Order__c>();
        for (Integer i = 0; i < 200; i++) {
            orders.add(new Order__c(
                Account__c = acc.Id,
                Order_Ref__c = 'TBULK-' + i,
                Order_Date__c = Date.today(),
                Status__c = 'Approved',
                Discount_Percent__c = 0
            ));
        }
        insert orders;

        List<Order_Item__c> items = new List<Order_Item__c>();
        for (Order__c o : orders) {
            items.add(new Order_Item__c(
                Order__c = o.Id,
                Product__c = bulkProd.Id,
                Quantity__c = 1,
                Unit_Price__c = 7500
            ));
        }
        insert items;

        for (Order__c o : orders) {
            o.Status__c = 'Shipped';
        }

        Test.startTest();
        Integer queriesBefore = Limits.getQueries();
        Integer dmlBefore = Limits.getDmlStatements();
        update orders;
        Integer queriesUsed = Limits.getQueries() - queriesBefore;
        Integer dmlUsed = Limits.getDmlStatements() - dmlBefore;
        Test.stopTest();

        Product__c prodAfter = [SELECT Stock_Qty__c FROM Product__c WHERE Id = :bulkProd.Id];
        System.assertEquals(800, prodAfter.Stock_Qty__c, 'Bulk shipping 200 orders of qty 1 should reduce stock from 1000 to 800.');
        System.assert(queriesUsed <= 3, 'Expected minimal SOQL queries for bulk ship, used: ' + queriesUsed);
        System.assert(dmlUsed <= 2, 'Expected minimal DML statements for bulk ship, used: ' + dmlUsed);
    }

    @isTest
    static void nonShipStatus_noStockChange() {
        Account acc = [SELECT Id FROM Account WHERE Customer_Code__c = 'TST01' LIMIT 1];
        Product__c keyboard = [SELECT Id, Stock_Qty__c FROM Product__c WHERE Product_Code__c = 'TP003' LIMIT 1];

        Order__c draftOrd = new Order__c(
            Account__c = acc.Id,
            Order_Ref__c = 'TDRAFT-1',
            Order_Date__c = Date.today(),
            Status__c = 'Draft',
            Discount_Percent__c = 0
        );
        insert draftOrd;

        insert new Order_Item__c(
            Order__c = draftOrd.Id,
            Product__c = keyboard.Id,
            Quantity__c = 5,
            Unit_Price__c = 3500
        );

        draftOrd.Status__c = 'Submitted';

        Test.startTest();
        update draftOrd;
        Test.stopTest();

        Product__c keyboardAfter = [SELECT Stock_Qty__c FROM Product__c WHERE Id = :keyboard.Id];
        System.assertEquals(keyboard.Stock_Qty__c, keyboardAfter.Stock_Qty__c, 'Moving Draft to Submitted must not change stock.');
    }

    @isTest
    static void discountValidation_blocksAbove30() {
        Account acc = [SELECT Id FROM Account WHERE Customer_Code__c = 'TST01' LIMIT 1];
        Order__c badOrd = new Order__c(
            Account__c = acc.Id,
            Order_Ref__c = 'TBAD-DISC',
            Order_Date__c = Date.today(),
            Status__c = 'Draft',
            Discount_Percent__c = 35
        );

        Test.startTest();
        Database.SaveResult sr = Database.insert(badOrd, false);
        Test.stopTest();

        System.assertEquals(false, sr.isSuccess(), 'Order with discount > 30% must fail validation.');
        System.assert(
            sr.getErrors()[0].getMessage().contains('Discount must be between 0 and 30 percent.'),
            'Unexpected validation message: ' + sr.getErrors()[0].getMessage()
        );
    }

    @isTest
    static void shipOrders_competingPartialSuccess() {
        Account acc = [SELECT Id FROM Account WHERE Customer_Code__c = 'TST01' LIMIT 1];
        Product__c laptop = new Product__c(
            Name = 'Laptop Pro 14',
            Product_Code__c = 'TPCOMP',
            Category__c = 'Computers',
            Unit_Price__c = 65000,
            Stock_Qty__c = 40,
            Active__c = true
        );
        insert laptop;

        Order__c ordA = new Order__c(Account__c = acc.Id, Order_Ref__c = 'TORD-A', Order_Date__c = Date.today(), Status__c = 'Approved', Discount_Percent__c = 0);
        Order__c ordB = new Order__c(Account__c = acc.Id, Order_Ref__c = 'TORD-B', Order_Date__c = Date.today(), Status__c = 'Approved', Discount_Percent__c = 0);
        insert new List<Order__c>{ ordA, ordB };

        insert new List<Order_Item__c>{
            new Order_Item__c(Order__c = ordA.Id, Product__c = laptop.Id, Quantity__c = 25, Unit_Price__c = 65000),
            new Order_Item__c(Order__c = ordB.Id, Product__c = laptop.Id, Quantity__c = 25, Unit_Price__c = 65000)
        };

        ordA.Status__c = 'Shipped';
        ordB.Status__c = 'Shipped';

        Test.startTest();
        List<Database.SaveResult> results = Database.update(new List<Order__c>{ ordA, ordB }, false);
        Test.stopTest();

        System.assertEquals(true, results[0].isSuccess(), 'ORD-A should ship successfully.');
        System.assertEquals(false, results[1].isSuccess(), 'ORD-B should fail due to remaining stock of 15.');
        System.assert(
            results[1].getErrors()[0].getMessage().contains('Insufficient stock for Laptop Pro 14. Available: 15, Requested: 25'),
            'Unexpected ORD-B error: ' + results[1].getErrors()[0].getMessage()
        );

        Product__c laptopAfter = [SELECT Stock_Qty__c FROM Product__c WHERE Id = :laptop.Id];
        System.assertEquals(15, laptopAfter.Stock_Qty__c, 'Remaining laptop stock should be 15 after ORD-A ships.');
    }
}
