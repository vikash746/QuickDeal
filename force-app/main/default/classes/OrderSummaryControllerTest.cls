/**
 * Unit tests for OrderSummaryController (A11).
 */
@isTest
private class OrderSummaryControllerTest {
    @TestSetup
    static void setupData() {
        Account acc = new Account(
            Name = 'Summary Test Co',
            Industry = 'IT Services',
            BillingCity = 'Chennai',
            Customer_Code__c = 'SUM01'
        );
        insert acc;

        Product__c laptop = new Product__c(
            Name = 'Laptop Pro 14',
            Product_Code__c = 'SP001',
            Category__c = 'Computers',
            Unit_Price__c = 65000,
            Stock_Qty__c = 40,
            Active__c = true
        );
        Product__c mouse = new Product__c(
            Name = 'Wireless Mouse',
            Product_Code__c = 'SP002',
            Category__c = 'Accessories',
            Unit_Price__c = 800,
            Stock_Qty__c = 200,
            Active__c = true
        );
        insert new List<Product__c>{ laptop, mouse };

        Order__c ord = new Order__c(
            Account__c = acc.Id,
            Order_Ref__c = 'SORD-1001',
            Order_Date__c = Date.today(),
            Status__c = 'Draft',
            Discount_Percent__c = 5
        );
        insert ord;

        insert new List<Order_Item__c>{
            new Order_Item__c(Order__c = ord.Id, Product__c = laptop.Id, Quantity__c = 2, Unit_Price__c = 65000),
            new Order_Item__c(Order__c = ord.Id, Product__c = mouse.Id, Quantity__c = 5, Unit_Price__c = 800)
        };
    }

    @isTest
    static void getSummary_returnsExpectedValuesAndItems() {
        Order__c ord = [SELECT Id FROM Order__c WHERE Order_Ref__c = 'SORD-1001' LIMIT 1];

        Test.startTest();
        OrderSummaryController.OrderSummaryWrapper res = OrderSummaryController.getSummary(ord.Id);
        Test.stopTest();

        System.assertEquals(2, res.itemCount, 'Expected 2 order items.');
        System.assertEquals(134000, res.grossAmount, 'Gross should be 134,000.');
        System.assertEquals(5, res.discountPercent, 'Discount should be 5%.');
        System.assertEquals(127300, res.netAmount, 'Net should be 127,300.');
        System.assertEquals('High Value', res.priority, 'Priority should be High Value.');
        System.assertEquals(2, res.items.size(), 'Items list should have 2 rows.');
        System.assertEquals('Laptop Pro 14', res.items[0].productName, 'First item should be Laptop Pro 14.');
        System.assertEquals(130000, res.items[0].lineTotal, 'First line total should be 130,000.');
    }

    @isTest
    static void getSummary_nullOrderId_throwsException() {
        Boolean threw = false;
        Test.startTest();
        try {
            OrderSummaryController.getSummary(null);
        } catch (AuraHandledException ex) {
            threw = true;
        }
        Test.stopTest();

        System.assertEquals(true, threw, 'Expected AuraHandledException for null orderId.');
    }
}
