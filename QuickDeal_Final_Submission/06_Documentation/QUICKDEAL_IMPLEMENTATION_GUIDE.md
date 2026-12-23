# QuickDeal Salesforce Assessment — Implementation Guide & Written Deliverables

## 1. Architecture Overview
- **Objects:** Standard `Account` (`Customer_Code__c`), Custom `Product__c`, Custom `Order__c`, Custom Junction `Order_Item__c`
- **Relationships:** `Order__c.Account__c` (Lookup `Account`), `Order_Item__c.Order__c` (Primary Master-Detail), `Order_Item__c.Product__c` (Secondary Master-Detail)
- **Roll-ups on `Order__c`:** `Total_Amount__c` (`SUM(Line_Total__c)`), `Item_Count__c` (`COUNT(Order_Item__c)`)
- **Formulas on `Order__c`:** `Net_Amount__c`, `Priority_Label__c`, `Days_Open__c`, `Account_Industry__c` (`TEXT(Account__r.Industry)`)
- **OWD & Sharing:** `Order__c` = `Private`, `Order_Item__c` = `ControlledByParent`, Criteria rule `Approved_Orders_Warehouse_Team` (`Read` to `Warehouse_Team`), manual `Read` share on `ORD-1005` for Ravi.

---

## 2. Written Item — A1 Note (Cascade Delete & Lookup Choice)
Because `Order_Item__c` uses Master-Detail relationships to both `Order__c` (primary) and `Product__c` (secondary), deleting an `Order__c` automatically cascade-deletes all of its child `Order_Item__c` line items so no orphan line items remain. Likewise, deleting a `Product__c` cascade-deletes any `Order_Item__c` rows referencing that product (which would also recalculate the parent order's roll-up totals). `Order__c.Account__c` is intentionally modelled as a **Lookup** rather than a Master-Detail so that historical orders remain independent of `Account` ownership and deleting a customer account does not cascade-delete past sales orders or revenue history. Using a Lookup also lets `Order__c` maintain its own OWD (`Private`), sharing rules, and approval security independently from `Account`.

---

## 3. Security Architecture & Platform Limitation Note (A4)
- **Platform Limitation:** Salesforce does **not** support nesting one `PermissionSetGroup` inside another, nor sharing a single `MutingPermissionSet` across multiple groups. Additionally, muting `Delete` requires muting `Modify All Records` first.
- **Supported Configuration Implemented:**
  - `Sales_Team` = `Order_Entry` + `Sales_Team_Muted` (mutes `Delete` & `Modify All Records` on `Order__c`; `Discount_Percent__c` read-only).
  - `Sales_Manager_Access` = `Order_Entry` + `Order_Approver` + `Sales_Manager_Access_Muted` (mutes `Delete` & `Modify All Records` on `Order__c`; unions editable `Discount_Percent__c` from `Order_Approver`).
  - `QuickDeal_Warehouse_Baseline` (`Salesforce Platform` license, cloned restricted baseline with 0 `Account` CRUD) + `Order_Warehouse_ReadOnly` for Ravi.
- **Users Created:**
  - **Meera Nair** (`005gK0000BhmwEbQQI`) — `Sales_Rep`, `Minimum Access - Salesforce`, PSG `Sales_Team`
  - **Karthik Rao** (`005gK0000BhmwEcQQI`) — `Sales_Manager` (above `Sales_Rep`), `Minimum Access - Salesforce`, PSG `Sales_Manager_Access`
  - **Ravi Kumar** (`005gK0000BhmwEdQQI`) — `Warehouse`, `QuickDeal_Warehouse_Baseline`, PS `Order_Warehouse_ReadOnly`, member of `Warehouse_Team`, manual read share on `ORD-1005`

---

## 4. Written Item — A6 Legacy Automation Migration Note
Salesforce no longer permits creating new Workflow Rules or Process Builder processes, and formal support ended on **31 Dec 2025**, though existing ones continue to run and can still be viewed or updated. The legacy Workflow Rule **Order Shipped** (criteria `Status = Shipped`, field update `Shipped Date = TODAY()`, email alert to customer) would be rebuilt as an **after-save Record-Triggered Flow** on `Order__c` triggered when `Status__c` is updated to `Shipped`, using an Update Records element to stamp `Shipped_Date__c` and a Send Email action/alert element to notify the customer. A legacy Process Builder process with a scheduled action would be rebuilt using a **Scheduled Path** on that same Record-Triggered Flow, offsetting from the record update time or date field. Salesforce's **Migrate to Flow** tool automates converting many existing Workflow Rules and Process Builder processes into equivalent Flow definitions. It should be used when refactoring active legacy automation in a sandbox before testing, bulkifying, consolidating duplicate triggers, and deploying to production.

---

## 5. Written Item — A9 GraphQL Comment
Use the **Salesforce GraphQL API** instead of SOQL or SOSL when a client or UI component (such as an LWC via `lightning/uiGraphQLApi`) needs to fetch **multiple related objects in a single round trip** with exact field selection and automatic pagination/caching. Unlike SOSL (best for full-text search across many objects) or SOQL (best for server-side Apex/CLI relational and aggregate queries), GraphQL enforces UI API security, supports offline-ready Lightning caching, and avoids over-fetching or chaining separate Apex calls.

---

## 6. Written Item — A12 Deployment Comparison
- **Change Sets:** Point-and-click declarative deployments directly between connected orgs (sandbox to production). Easy for admins on small changes, but lack version control, automated branching, repeatable CI/CD scripting, and partial rollback flexibility.
- **VS Code / Salesforce CLI (`sf`):** Source-driven metadata deployments backed by Git repositories, automated validation (`--dry-run` / `validate`), Apex test enforcement, and scriptable CI/CD pipelines. Ideal for developer teams needing full traceability, code review, and multi-environment repeatability.
- **Copado:** Enterprise DevOps platform built natively on Salesforce that layers **User Stories**, **Pipelines**, conflict resolution, automated **Promotions**, compliance checks, and quality gates over Git branches. Best for larger multi-team release trains coordinating declarative and code changes across environments.

---

## 7. Written Item — A12 AI-Assisted Development Log (ADLC)

| ADLC Stage | Tool | Prompt Summary | What AI Produced | How Reviewed & Improved |
|---|---|---|---|---|
| **Plan / Design** | Antigravity (Gemini) | Inspect existing `QuickDeal` org metadata, identify conflicts with A1–A12, and confirm available user licenses/baseline profiles before changing anything | Full org inventory confirming 0 naming conflicts, 2 free `Salesforce` + 6 free `Salesforce Platform` licenses, and missing FLS blocker after metadata deploy | Verified via Tooling API & `FieldPermissions`; created dedicated `QuickDeal_Admin_Access` permset without modifying unrelated metadata |
| **Build (Security / A4)** | Antigravity (Gemini) | Design `Sales_Team` and `Sales_Manager_Access` preserving Delete muting on `Order__c` for both groups while giving Managers editable `Discount_Percent__c`, respecting no-nested-PSG platform limit | Initial PSG draft without mute on manager; corrected after review to use dedicated 1:1 `Sales_Manager_Access_Muted` + `modifyAllRecords=true` | Ran Salesforce deployment validation (`0AfgK00000fAPNKSA4` -> fixed -> `0AfgK00000fA1w8SAC`), verified live effective permissions in `ObjectPermissions`/`FieldPermissions` |
| **Build (Apex / A7–A8)** | Antigravity (Gemini) | Generate bulkified after-update `OrderTrigger` & `OrderTriggerHandler` enforcing R6 (<=2 SOQL, 1 DML, running stock map, all-or-nothing, `InsufficientStockException`) and `OrderTriggerTest` with >=90% coverage | `OrderTrigger`, `OrderTriggerHandler`, `InsufficientStockException`, and 6-method `OrderTriggerTest` | Deployed with `RunSpecifiedTests` (`0AfgK00000fBEo1SAG`); caught API v68.0 `WITH USER_MODE` requirement in `OrderSummaryController`; verified 100% trigger / 90.7% handler / 96.6% controller coverage |
| **Build / Verify (A6 & A10)** | Antigravity (Gemini) | Build Active Flows (`Create_Follow_up_Task`, `Order_Submitted_Follow_up`, `Cancel_Order`), `High_Value_Order_Approval`, reports, dynamic `QuickDeal_Sales_Overview` dashboard, and verify with live records | Flows, Approval Process, 5 reports, dynamic dashboard, Sales Cloud Lead conversion script | Caught missing `<sortBy>` on Donut dashboard component and `UserPermissionsMarketingUser=false` on admin user; verified Approval/Rejection & Task due dates live and cleaned up all temp test records |

---

## 8. Remaining Manual Items (Blocked by Org Settings / User Tools)
1. **A10 Campaign (`Nov Tech Refresh`):** Admin user `vikashsinghvks2003.fd8d13d638cd@agentforce.com` currently has `UserPermissionsMarketingUser = false`. Enable the **Marketing User** checkbox on the User record in Setup, create Campaign **`Nov Tech Refresh`**, and add Contact **`Kavya Rao`** as a Campaign Member (Account `Zenith Logistics`, Contact `Kavya Rao`, Opportunity `Zenith Logistics - Laptop Refresh` with `10 × Laptop Pro 14` = `₹650,000` are already created and verified).
2. **A11 Lightning Record Page Activation:** In Lightning App Builder, open **`Order Record Page`** and activate it as Org Default (or App/Record Type default) so users see the Dynamic Forms `Cancel_Reason__c` visibility rule and `orderSummary` LWC on `Order__c` records.
3. **A12 Git & Second Org Deploy:** Initialize/commit to a Git repository and optionally deploy `force-app/main/default` to a second org/sandbox for the CLI deployment evidence.
4. **Screenshots (`evidence/`):** Capture UI screenshots listed in `QUICKDEAL_EVIDENCE_CHECKLIST.md` and compile into the submission PDF pack.
