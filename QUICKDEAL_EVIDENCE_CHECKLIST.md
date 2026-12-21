# QuickDeal Salesforce Assessment — Evidence & Screenshot Checklist

Save captured UI screenshots in `evidence/` using the exact filenames below. **No screenshots have been fabricated.**

- [ ] `evidence/A1_01_Schema_Builder.png` — Complete Schema Builder model showing `Account`, `Product__c`, `Order__c`, `Order_Item__c` and relationships
- [ ] `evidence/A1_02_ORD1001_Rollups.png` — `ORD-1001` showing `Total_Amount__c = 134,000`, `Item_Count__c = 2`, 2 related items
- [ ] `evidence/A2_01_Import_Success_Files.png` — Success CSVs under `data/import-results/` (already saved!)
- [ ] `evidence/A2_02_Record_Counts.png` — Record counts (4 Accounts, 6 Products, 6 Orders, 11 Order Items)
- [ ] `evidence/A3_01_Formula_Fields_Orders.png` — `ORD-1001`, `ORD-1002`, `ORD-1003`, `ORD-1005` showing formulas
- [ ] `evidence/A3_02_Discount_Validation_Error.png` — Save blocked for `Discount_Percent__c = 35`
- [ ] `evidence/A3_03_Cancel_Reason_Validation_Error.png` — Save blocked for `Cancelled` with blank reason
- [ ] `evidence/A3_04_Item_Qty_Validation_Error.png` — Save blocked for `Quantity__c = 0`
- [ ] `evidence/A4_01_Role_Hierarchy.png` — Role hierarchy (`Sales Manager` > `Sales Rep`, `Warehouse`)
- [ ] `evidence/A4_02_Meera_Discount_ReadOnly_NoDelete.png` — Logged in as Meera: Discount read-only & Delete hidden
- [ ] `evidence/A4_03_Karthik_Edit_Discount.png` — Logged in as Karthik: editing Meera's order Discount %
- [ ] `evidence/A4_04_Ravi_Orders_List.png` — Logged in as Ravi: Approved orders + `ORD-1005` read-only
- [ ] `evidence/A5_01_Bulk_Order_Layout.png` — New Bulk Order (4 Status values, `Bulk Handling` section)
- [ ] `evidence/A5_02_Standard_Order_Layout.png` — New Standard Order (5 Status values, no `Bulk Handling` section)
- [ ] `evidence/A5_03_Compact_Layout.png` — Highlights panel showing 5 chosen fields
- [ ] `evidence/A6_01_Flows_List.png` — Active flows (`Create Follow-up Task`, `Order - Submitted Follow-up`, `Cancel Order`)
- [ ] `evidence/A6_02_Approval_Process.png` — `High Value Order Approval` active configuration & sample approval history
- [ ] `evidence/A6_03_Cancel_Order_Screen_Flow.png` — Required reason check & confirmation message
- [ ] `evidence/A7_01_OrderTrigger_And_Handler.png` — Trigger/handler in Setup or VS Code
- [ ] `evidence/A8_01_Apex_Test_Coverage.png` — 8/8 passing tests and coverage (`OrderTrigger` 100%, `OrderTriggerHandler` 90.7%)
- [ ] `evidence/A9_01_SOQL_SOSL_Results.png` — Results of all 5 Developer Console SOQL/SOSL queries
- [ ] `evidence/A10_01_High_Value_Orders_Report.png` — Tabular report (2 rows)
- [ ] `evidence/A10_02_Orders_by_Status_Report.png` — Summary report + donut chart
- [ ] `evidence/A10_03_Industry_by_Status_Matrix.png` — Matrix report
- [ ] `evidence/A10_04_QuickDeal_Dashboard.png` — `QuickDeal Sales Overview` dynamic dashboard (Metric `403,550`, Donut, Bar, Table)
- [ ] `evidence/A10_05_Sales_Cloud_Opp_650000.png` — `Zenith Logistics - Laptop Refresh` Opportunity (`₹650,000`, `Prospecting`) + `Nov Tech Refresh` Campaign
- [ ] `evidence/A11_01_Order_Summary_LWC_ORD1001.png` — `ORD-1001` with `orderSummary` LWC & `Cancel_Reason__c` hidden
- [ ] `evidence/A11_02_Dynamic_Form_Cancel_Reason_ORD1004.png` — `ORD-1004` with `Cancel_Reason__c` visible (`Customer postponed purchase`)
- [ ] `evidence/A12_01_CLI_Deploy_Output.png` — VS Code / CLI deployment output + Git commit log
