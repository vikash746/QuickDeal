# QuickDeal Salesforce Assessment — Evidence & Screenshot Checklist

Generated from `scripts/evidence_catalog.py` by `scripts/build_submission_pdfs.py`. A box is ticked only when the PNG exists. No screenshots are fabricated.

**Captured: 62 of 67.** Capture with `python scripts/capture_ui_screenshots.py` (you sign in; auto shots run unattended, guided shots prompt you).

## A1 — Data Model and Relationships
- [x] `evidence/A1/A1_01_Schema_Builder.png` (guided) — Schema Builder: Account, Product__c, Order__c and Order_Item__c with Lookup and Master-Detail lines
- [x] `evidence/A1/A1_02_Order_Fields.png` (auto) — Order__c fields: Account__c Lookup, roll-ups Total_Amount__c / Item_Count__c, formulas, Status picklist
- [x] `evidence/A1/A1_03_Order_Item_Fields_MasterDetail.png` (auto) — Order_Item__c junction: Order__c and Product__c Master-Detail, Line_Total__c formula
- [x] `evidence/A1/A1_04_Product_Fields.png` (auto) — Product__c fields: Product_Code__c (Unique, External ID), Category, Unit Price, Stock Qty, Active
- [x] `evidence/A1/A1_05_Account_Customer_Code.png` (guided) — Account.Customer_Code__c Text(10) Unique External ID
- [x] `evidence/A1/A1_06_ORD1001_Rollups.png` (auto) — ORD-1001: Total_Amount__c 134,000, Item_Count__c 2, Order Items related list with 2 items

## A2 — Data Management
- [x] `evidence/A2/A2_01_Bulk_Data_Load_Jobs.png` (auto) — Bulk Data Load Jobs: the four QuickDeal loads, records processed and 0 failed
- [x] `evidence/A2/A2_02_Accounts_List.png` (guided) — Accounts list with Customer Codes C001-C004
- [x] `evidence/A2/A2_03_Products_List.png` (auto) — Product__c list: 6 products P001-P006
- [x] `evidence/A2/A2_04_Orders_List.png` (auto) — Order__c list: 6 orders ORD-1001 to ORD-1006
- [x] `evidence/A2/A2_05_Order_Items_List.png` (auto) — Order_Item__c list: 11 items

## A3 — Formula Fields and Validation Rules
- [x] `evidence/A3/A3_01_ORD1003_Formulas.png` (auto) — ORD-1003: Net 114,750, High Value, Healthcare (formula fields)
- [x] `evidence/A3/A3_02_ORD1002_Formulas.png` (auto) — ORD-1002: Net 43,000, Standard, Retail
- [x] `evidence/A3/A3_03_Order_Validation_Rules.png` (auto) — Order__c validation rules (discount range, cancellation reason)
- [x] `evidence/A3/A3_04_Order_Item_Validation_Rule.png` (auto) — Order_Item__c validation rule (quantity > 0)
- [x] `evidence/A3/A3_05_Discount35_Blocked.png` (guided) — Save blocked: Discount must be between 0 and 30 percent.
- [x] `evidence/A3/A3_06_Cancel_Reason_Blocked.png` (guided) — Save blocked: Please enter a cancellation reason before cancelling the order.
- [ ] `evidence/A3/A3_07_Quantity0_Blocked.png` (guided) — Save blocked: Quantity must be greater than zero.

## A4 — Security and Access Management
- [x] `evidence/A4/A4_01_Users.png` (auto) — Users Meera Nair, Karthik Rao, Ravi Kumar with roles and profiles
- [x] `evidence/A4/A4_02_Role_Hierarchy.png` (guided) — Role hierarchy: Sales Manager > Sales Rep, Warehouse
- [x] `evidence/A4/A4_03_Permission_Sets.png` (auto) — Permission sets Order_Entry, Order_Approver, Order_Warehouse_ReadOnly
- [x] `evidence/A4/A4_04_PSG_Sales_Team_Muting.png` (auto) — Permission Set Group Sales_Team: Order_Entry + muting permission set
- [x] `evidence/A4/A4_05_PSG_Sales_Manager_Access.png` (auto) — Permission Set Group Sales_Manager_Access: Order_Entry + Order_Approver + muting
- [x] `evidence/A4/A4_06_Discount_FLS.png` (guided) — Field-level security on Discount_Percent__c
- [x] `evidence/A4/A4_07_OWD_and_Sharing_Rule.png` (guided) — Sharing Settings: Order OWD Private and rule Approved_Orders_Warehouse_Team
- [x] `evidence/A4/A4_08_Order_Sharing_Rules.png` (guided) — Order Sharing Rules: Approved orders shared read-only with Warehouse Team
- [x] `evidence/A4/A4_09_ORD1005_Manual_Share.png` (guided) — ORD-1005 sharing: Ravi Kumar Read Only (manual share)
- [ ] `evidence/A4/A4_10_Meera_Discount_ReadOnly_NoDelete.png` (guided) — As Meera: Discount % read-only and no Delete action on her order
- [ ] `evidence/A4/A4_11_Karthik_Edit_Discount.png` (guided) — As Karthik: Discount % editable on Meera's order (do not save)
- [ ] `evidence/A4/A4_12_Ravi_Orders_List.png` (guided) — As Ravi: Orders list shows only Approved orders + ORD-1005
- [ ] `evidence/A4/A4_13_Ravi_ORD1005_ReadOnly.png` (guided) — As Ravi: ORD-1005 is read-only (no Edit)

## A5 — Page Layouts and Record Types
- [x] `evidence/A5/A5_01_Record_Types.png` (auto) — Order record types Standard Order and Bulk Order
- [x] `evidence/A5/A5_02_Page_Layouts.png` (auto) — Page layouts Order - Standard Layout and Order - Bulk Layout
- [x] `evidence/A5/A5_03_Compact_Layout.png` (auto) — Compact layout Order_Compact_Layout
- [x] `evidence/A5/A5_04_Custom_Tabs.png` (auto) — Custom tabs for Product, Order and Order Item
- [x] `evidence/A5/A5_05_New_Bulk_Order_Form.png` (guided) — New Bulk Order: Status shows 4 values (no Cancelled) and Bulk Handling section
- [x] `evidence/A5/A5_06_New_Standard_Order_Form.png` (guided) — New Standard Order: Status shows 5 values, no Bulk Handling
- [x] `evidence/A5/A5_07_Highlights_Panel.png` (auto) — Highlights panel (compact layout) on ORD-1001: Order Number, Account, Status, Net Amount, Priority

## A6 — Flow, Approval Process and Legacy Migration
- [x] `evidence/A6/A6_01_Flows_List.png` (auto) — Active flows: Create Follow-up Task, Order - Submitted Follow-up, Cancel Order
- [x] `evidence/A6/A6_02_Submitted_Followup_Flow.png` (guided) — Order - Submitted Follow-up record-triggered flow in Flow Builder
- [x] `evidence/A6/A6_03_Create_Followup_Task_Flow.png` (guided) — Create Follow-up Task auto-launched subflow
- [x] `evidence/A6/A6_04_Approval_Process.png` (guided) — High Value Order Approval: entry criteria, approver, final approval/rejection actions
- [x] `evidence/A6/A6_05_Cancel_Order_Required_Reason.png` (guided) — Cancel Order screen flow on ORD-1005: reason required, flow does not continue

## A7 — Apex Trigger and Exception Handling
- [x] `evidence/A7/A7_01_Apex_Triggers.png` (auto) — OrderTrigger (after update on Order__c)
- [x] `evidence/A7/A7_02_OrderTriggerHandler.png` (auto) — OrderTriggerHandler: bulkified handleShipped with running stock map
- [x] `evidence/A7/A7_03_InsufficientStockException.png` (auto) — InsufficientStockException custom exception

## A8 — Apex Test Class
- [x] `evidence/A8/A8_01_Apex_Test_Execution.png` (auto) — Apex Test Execution history: OrderTriggerTest and OrderSummaryControllerTest passed
- [x] `evidence/A8/A8_02_Apex_Classes_Coverage.png` (guided) — Apex Classes list with code coverage

## A9 — SOQL, SOSL and GraphQL
- [x] `evidence/A9/A9_01_SOQL_HighValue.png` (guided) — Developer Console: Net Amount >= 100,000 returns ORD-1001 and ORD-1003
- [x] `evidence/A9/A9_02_SOQL_Parent_Child.png` (guided) — Parent-to-child query: Accounts with their orders
- [x] `evidence/A9/A9_03_SOQL_Child_Parent.png` (guided) — Child-to-parent: items of ORD-1005
- [x] `evidence/A9/A9_04_SOQL_Aggregate.png` (guided) — Aggregate by Status
- [x] `evidence/A9/A9_05_SOSL_Nova.png` (guided) — SOSL search for Nova

## A10 — Reports, Dashboard and Sales Cloud
- [x] `evidence/A10/A10_01_High_Value_Orders_Report.png` (auto) — Tabular report High Value Orders: ORD-1001 and ORD-1003
- [x] `evidence/A10/A10_02_Orders_by_Status_Report.png` (auto) — Summary report Orders by Status with donut chart
- [x] `evidence/A10/A10_03_Industry_by_Status_Matrix.png` (auto) — Matrix report Industry by Status
- [x] `evidence/A10/A10_04_Active_Orders_by_Status.png` (auto) — Dashboard source report Active Orders by Status (Cancelled excluded)
- [x] `evidence/A10/A10_05_Active_Revenue_by_Customer.png` (auto) — Dashboard source report Active Revenue by Customer
- [x] `evidence/A10/A10_06_Sales_Overview_Dashboard.png` (auto) — QuickDeal Sales Overview dynamic dashboard: metric 403,550, donut, bar, table
- [x] `evidence/A10/A10_07_Campaign_Nov_Tech_Refresh.png` (auto) — Campaign Nov Tech Refresh with member Kavya Rao
- [x] `evidence/A10/A10_08_Opportunity_650000.png` (auto) — Opportunity Zenith Logistics - Laptop Refresh: 650,000, Prospecting, 10 x Laptop Pro 14

## A11 — Lightning App Builder and LWC
- [x] `evidence/A11/A11_01_ORD1001_LWC.png` (auto) — ORD-1001: orderSummary card (High Value, Items 2, Gross 134,000, Net 127,300) and items table
- [x] `evidence/A11/A11_02_ORD1002_CancelReason_Hidden.png` (auto) — ORD-1002: Standard, Net 43,000; Cancel Reason hidden (Dynamic Forms)
- [x] `evidence/A11/A11_03_ORD1004_CancelReason_Visible.png` (auto) — ORD-1004: Cancel Reason visible - Customer postponed purchase
- [x] `evidence/A11/A11_04_Lightning_Pages_List.png` (auto) — Lightning pages: Order Record Page (activation)
- [x] `evidence/A11/A11_05_LWC_Bundle.png` (auto) — Lightning Components: orderSummary

## A12 — Deployment and AI-Assisted Development
- [x] `evidence/A12/A12_01_Deployment_Status.png` (auto) — Setup > Deployment Status: CLI deployments and validations (incl. 0AfgK00000fDVXqSAO)
