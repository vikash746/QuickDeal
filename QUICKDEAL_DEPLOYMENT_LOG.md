# QuickDeal Salesforce Assessment — Deployment Log

**Target Org:** `QuickDeal` (`00DgK00000hpzezUAA`, `London`, Developer Edition, API `68.0`)

| Date (UTC) | Section | Action | Job / Deploy ID | Components | Status | Notes |
|---|---|---|---|---|---|---|
| 2026-12-21 | A1 | Deploy (earlier user deploy) | *(org history)* | `Account.Customer_Code__c`, `Product__c`, `Order__c`, `Order_Item__c` | Succeeded | Verified via Tooling API (`01IgK000009KoMt`, `01IgK000009KoMs`, `01IgK000009KoMr`, `00NgK00005cidrfUAA`) |
| 2026-12-21 | A2 FLS | Deploy | `0AfgK00000fAfn3SAC` | `QuickDeal_Admin_Access` (initial) | Succeeded | Created (`0PSgK00000QrWnZWAV`); assigned to admin (`0PagK00000tJu21SAC`) |
| 2026-12-21 | A2 | Bulk Upsert | `750gK00000sETW6QAO` | `Account` (4 rows) | JobComplete | 4 succeeded, 0 failed |
| 2026-12-21 | A2 | Bulk Upsert | `750gK00000sDTpvQAG` | `Product__c` (6 rows) | JobComplete | 6 succeeded, 0 failed |
| 2026-12-21 | A2 | Bulk Upsert | `750gK00000sFEGTQA4` | `Order__c` (6 rows) | JobComplete | 6 succeeded, 0 failed |
| 2026-12-21 | A2 | Bulk Insert | `750gK00000sEQXjQAO` | `Order_Item__c` (11 rows) | JobComplete | 11 succeeded, 0 failed |
| 2026-12-21 | A3 | Validate | `0AfgK00000fANF7SAO` | 4 formula fields + 3 validation rules | Succeeded | 7/7 valid |
| 2026-12-21 | A3 | Deploy | `0AfgK00000fA5lDSAS` | 4 formula fields + 3 validation rules | Succeeded | 7/7 created |
| 2026-12-21 | A3 FLS | Deploy | `0AfgK00000fA3I0SAK` | `QuickDeal_Admin_Access` (+4 read-only formulas) | Succeeded | Verified `ORD-1001`–`ORD-1005` via SOQL |
| 2026-12-21 | A4 | Validate | `0AfgK00000fAPNKSA4` | Security metadata (initial) | Failed | 4 errors: mute `modifyAllRecords` + PSG description >255 chars |
| 2026-12-21 | A4 | Validate | `0AfgK00000fA1w8SAC` | Security metadata (fixed) | Succeeded | 0 errors |
| 2026-12-21 | A4 | Deploy | `0AfgK00000fB3vpSAC` | `Order_Entry`, `Order_Approver`, `Sales_Team_Muted`, `Sales_Manager_Access_Muted`, `Sales_Team`, `Sales_Manager_Access`, `Warehouse_Team`, `Order__c` OWD `Private`, `Approved_Orders_Warehouse_Team` | Succeeded | 0 errors; live effective perms verified |
| 2026-12-21 | A4+A5 | Deploy | `0AfgK00000fBAKbSAO` | Roles + Profile + PermSets (attempt 1) | Failed | Role access levels below org OWD (`ReadWrite`) |
| 2026-12-21 | A4+A5 | Deploy | `0AfgK00000fAtusSAC` | Roles + A5 (attempt 2) | Failed | Extra `<layoutColumns/>` in `OneColumn` layout section |
| 2026-12-21 | A4+A5 | Deploy | `0AfgK00000fAxePSAS` | Roles + A5 (attempt 3) | Failed | Related list lookup field needed `Product__c.NAME` |
| 2026-12-21 | A4+A5 | Deploy | `0AfgK00000fAP7DSAW` | 3 Roles, `QuickDeal_Warehouse_Baseline`, `Order_Warehouse_ReadOnly`, `Order_Entry` update, 2 Record Types, Compact Layout, 2 Page Layouts, 3 Custom Tabs | Succeeded | All created/updated, 0 errors |
| 2026-12-21 | A7/A8/A11 | Deploy + Test | `0AfgK00000fBDS9SAO` | Apex & LWC (attempt 1) | Failed | API v68.0 replaced `WITH SECURITY_ENFORCED` with `WITH USER_MODE` |
| 2026-12-21 | A7/A8/A11 | Deploy + Test | `0AfgK00000fBEo1SAG` | `InsufficientStockException`, `OrderTriggerHandler`, `OrderTrigger`, `OrderTriggerTest`, `OrderSummaryController`, `OrderSummaryControllerTest`, LWC `orderSummary` | Succeeded | 7/7 created, 8/8 tests passed, coverage 90.7%–100% |
| 2026-12-21 | A6 | Deploy | `0AfgK00000fBFQjSAO` | `QuickDeal_Templates`, Email Template, `Cancel_Order` Flow & Quick Action, `Create_Follow_up_Task`, `Order_Submitted_Follow_up`, Workflow updates/alert, `High_Value_Order_Approval` | Succeeded | 11/11 components deployed, 0 errors |
| 2026-12-21 | A11 | Deploy | `0AfgK00000fAbZpSAK` | `Order_Record_Page` FlexiPage (Dynamic Forms + `orderSummary` LWC) | Succeeded | 1/1 created |
| 2026-12-21 | A10 | Deploy | `0AfgK00000fAZWPSA4` | Reports & Dashboard (attempt 1) | Failed | Donut chart needed `<sortBy>` tag |
| 2026-12-21 | A10 | Deploy | `0AfgK00000fBMOzSAO` | `QuickDeal_Reports` + 5 Reports, `QuickDeal_Dashboards` + `QuickDeal_Sales_Overview` | Succeeded | 8/8 created |
| 2026-12-21 | Final Verification | Apex Test Run | `707gK00001FuaCz` | `OrderTriggerTest`, `OrderSummaryControllerTest` | Passed | 10/10 passed (`100%`), `92%` org-wide coverage (97/105 lines) |
