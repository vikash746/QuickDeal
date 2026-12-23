"""Single source of truth for QuickDeal Part A evidence: screenshot list and
A1-A12 requirement map. Used by capture_ui_screenshots.py and build_submission_pdfs.py.

Record and setup IDs below were looked up read-only from org QuickDeal (00DgK00000hpzezUAA).
"""

ORD = {
    "1001": "a08gK00001613eDQAQ", "1002": "a08gK00001613eEQAQ", "1003": "a08gK00001613eFQAQ",
    "1004": "a08gK00001613eGQAQ", "1005": "a08gK00001613eHQAQ", "1006": "a08gK00001613eIQAQ",
}
REPORTS = {
    "High Value Orders": "00OgK00000HySm3UAF", "Orders by Status": "00OgK00000HySm5UAF",
    "Industry by Status": "00OgK00000HySm4UAF", "Active Orders by Status": "00OgK00000HySm1UAF",
    "Active Revenue by Customer": "00OgK00000HySm2UAF",
}
DASHBOARD = "01ZgK000009puKjUAI"
CAMPAIGN = "701gK000023ucsfQAA"
OPP = "006gK00000Un6hJQAR"
DISCOUNT_FIELD = "00NgK00005cidrlUAA"
CLS_HANDLER = "01pgK00000NfllkQAB"
CLS_EXCEPTION = "01pgK00000NfllhQAB"
CLS_CONTROLLER = "01pgK00000NflliQAB"
PSG_SALES_TEAM = "0PGgK000004itrKWAQ"
PSG_SALES_MGR = "0PGgK000004itrJWAQ"
MEERA, KARTHIK, RAVI = "005gK0000BhmwEbQQI", "005gK0000BhmwEcQQI", "005gK0000BhmwEdQQI"

OM = "/lightning/setup/ObjectManager"


def rec(o):
    return f"/lightning/r/Order__c/{ORD[o]}/view"


def setup_page(address):
    return f"/lightning/setup/{address}"


def S(id_, section, slug, caption, mode="auto", path=None, steps="", wait=6):
    return {"id": id_, "section": section, "file": f"{id_}_{slug}.png", "caption": caption,
            "mode": mode, "path": path, "steps": steps, "wait": wait}


LOGIN_AS = ("Setup > Users > click 'Login' next to {who}. (If no Login link: Setup > Login Access "
            "Policies > tick 'Administrators Can Log in as Any User' - only if you are allowed to change it.) ")

SHOTS = [
    # ---------------- A1
    S("A1_01", "A1", "Schema_Builder", "Schema Builder: Account, Product__c, Order__c and Order_Item__c with Lookup and Master-Detail lines",
      "guided", setup_page("SchemaBuilder/home"),
      "In the left panel click 'Clear All', then tick Account, Order, Order Item, Product. Click 'Auto-Layout'. Wait for lines to draw.", 10),
    S("A1_02", "A1", "Order_Fields", "Order__c fields: Account__c Lookup, roll-ups Total_Amount__c / Item_Count__c, formulas, Status picklist",
      path=f"{OM}/Order__c/FieldsAndRelationships/view"),
    S("A1_03", "A1", "Order_Item_Fields_MasterDetail", "Order_Item__c junction: Order__c and Product__c Master-Detail, Line_Total__c formula",
      path=f"{OM}/Order_Item__c/FieldsAndRelationships/view"),
    S("A1_04", "A1", "Product_Fields", "Product__c fields: Product_Code__c (Unique, External ID), Category, Unit Price, Stock Qty, Active",
      path=f"{OM}/Product__c/FieldsAndRelationships/view"),
    S("A1_05", "A1", "Account_Customer_Code", "Account.Customer_Code__c Text(10) Unique External ID",
      "guided", f"{OM}/Account/FieldsAndRelationships/view",
      "Type 'Customer' in the Quick Find box at the top right of the field list so Customer_Code__c is visible."),
    S("A1_06", "A1", "ORD1001_Rollups", "ORD-1001: Total_Amount__c 134,000, Item_Count__c 2, Order Items related list with 2 items",
      path=rec("1001"), wait=10),
    # ---------------- A2
    S("A2_01", "A2", "Bulk_Data_Load_Jobs", "Bulk Data Load Jobs: the four QuickDeal loads, records processed and 0 failed",
      path=setup_page("AsyncApiJobStatus/home"), wait=8),
    S("A2_02", "A2", "Accounts_List", "Accounts list with Customer Codes C001-C004",
      "guided", "/lightning/o/Account/list?filterName=AllAccounts",
      "If Customer Code is not a column, use the list-view gear > Select Fields to Display only if you are happy to change your list view; otherwise just capture."),
    S("A2_03", "A2", "Products_List", "Product__c list: 6 products P001-P006", path="/lightning/o/Product__c/list?filterName=All", wait=8),
    S("A2_04", "A2", "Orders_List", "Order__c list: 6 orders ORD-1001 to ORD-1006", path="/lightning/o/Order__c/list?filterName=All", wait=8),
    S("A2_05", "A2", "Order_Items_List", "Order_Item__c list: 11 items", path="/lightning/o/Order_Item__c/list?filterName=All", wait=8),
    # ---------------- A3
    S("A3_01", "A3", "ORD1003_Formulas", "ORD-1003: Net 114,750, High Value, Healthcare (formula fields)", path=rec("1003"), wait=10),
    S("A3_02", "A3", "ORD1002_Formulas", "ORD-1002: Net 43,000, Standard, Retail", path=rec("1002"), wait=10),
    S("A3_03", "A3", "Order_Validation_Rules", "Order__c validation rules (discount range, cancellation reason)",
      path=f"{OM}/Order__c/ValidationRules/view"),
    S("A3_04", "A3", "Order_Item_Validation_Rule", "Order_Item__c validation rule (quantity > 0)",
      path=f"{OM}/Order_Item__c/ValidationRules/view"),
    S("A3_05", "A3", "Discount35_Blocked", "Save blocked: Discount must be between 0 and 30 percent.",
      "guided", "/lightning/o/Order__c/new",
      "Choose record type Standard Order if asked. Pick Account 'Apex Solutions', Order Date today, Discount % = 35. Click Save. Capture when the red error shows. Then click Cancel (nothing is saved)."),
    S("A3_06", "A3", "Cancel_Reason_Blocked", "Save blocked: Please enter a cancellation reason before cancelling the order.",
      "guided", "/lightning/o/Order__c/new",
      "Record type Standard Order. Account 'Apex Solutions', Order Date today, Status = Cancelled, Cancel Reason blank. Click Save, capture the error, then Cancel."),
    S("A3_07", "A3", "Quantity0_Blocked", "Save blocked: Quantity must be greater than zero.",
      "guided", rec("1002"),
      "In the Order Items related list click New. Product 'HD Webcam', Quantity 0, Unit Price 2500. Click Save, capture the error, then Cancel."),
    # ---------------- A4
    S("A4_01", "A4", "Users", "Users Meera Nair, Karthik Rao, Ravi Kumar with roles and profiles", path=setup_page("ManageUsers/home"), wait=8),
    S("A4_02", "A4", "Role_Hierarchy", "Role hierarchy: Sales Manager > Sales Rep, Warehouse",
      "guided", setup_page("Roles/home"), "Click 'Expand All' so Sales Manager, Sales Rep and Warehouse are visible."),
    S("A4_03", "A4", "Permission_Sets", "Permission sets Order_Entry, Order_Approver, Order_Warehouse_ReadOnly",
      path=setup_page("PermSets/home"), wait=8),
    S("A4_04", "A4", "PSG_Sales_Team_Muting", "Permission Set Group Sales_Team: Order_Entry + muting permission set",
      path=setup_page(f"PermSetGroups/page?address=%2F{PSG_SALES_TEAM}"), wait=8),
    S("A4_05", "A4", "PSG_Sales_Manager_Access", "Permission Set Group Sales_Manager_Access: Order_Entry + Order_Approver + muting",
      path=setup_page(f"PermSetGroups/page?address=%2F{PSG_SALES_MGR}"), wait=8),
    S("A4_06", "A4", "Discount_FLS", "Field-level security on Discount_Percent__c",
      "guided", f"{OM}/Order__c/FieldsAndRelationships/{DISCOUNT_FIELD}/view",
      "Click 'Set Field-Level Security' (view only - do NOT click Save)."),
    S("A4_07", "A4", "OWD_and_Sharing_Rule", "Sharing Settings: Order OWD Private and rule Approved_Orders_Warehouse_Team",
      "guided", setup_page("SecuritySharing/home"),
      "Scroll so the Order row of Organization-Wide Defaults is visible; capture. (Run again with --only A4_08 for the rule.)", 8),
    S("A4_08", "A4", "Order_Sharing_Rules", "Order Sharing Rules: Approved orders shared read-only with Warehouse Team",
      "guided", setup_page("SecuritySharing/home"), "Scroll down to 'Order Sharing Rules' and capture.", 8),
    S("A4_09", "A4", "ORD1005_Manual_Share", "ORD-1005 sharing: Ravi Kumar Read Only (manual share)",
      "guided", rec("1005"), "Click the 'Sharing' button (or the action menu > Sharing / Sharing Hierarchy) so Ravi Kumar - Read Only is listed."),
    S("A4_10", "A4", "Meera_Discount_ReadOnly_NoDelete", "As Meera: Discount % read-only and no Delete action on her order",
      "guided", None, LOGIN_AS.format(who="Meera Nair") + "Open one of Meera's orders (or any order she can see), open the action menu to show there is no Delete, click the pencil to show Discount % is not editable."),
    S("A4_11", "A4", "Karthik_Edit_Discount", "As Karthik: Discount % editable on Meera's order (do not save)",
      "guided", None, "Log out of Meera, then " + LOGIN_AS.format(who="Karthik Rao") + "Open Meera's order, click Edit and show Discount % is editable. Capture, then Cancel."),
    S("A4_12", "A4", "Ravi_Orders_List", "As Ravi: Orders list shows only Approved orders + ORD-1005",
      "guided", None, "Log out, then " + LOGIN_AS.format(who="Ravi Kumar") + "Open Orders > All list view."),
    S("A4_13", "A4", "Ravi_ORD1005_ReadOnly", "As Ravi: ORD-1005 is read-only (no Edit)",
      "guided", None, "Still as Ravi, open ORD-1005: no Edit button / pencil icons. Capture, then log out back to your admin user."),
    # ---------------- A5
    S("A5_01", "A5", "Record_Types", "Order record types Standard Order and Bulk Order", path=f"{OM}/Order__c/RecordTypes/view"),
    S("A5_02", "A5", "Page_Layouts", "Page layouts Order - Standard Layout and Order - Bulk Layout", path=f"{OM}/Order__c/PageLayouts/view"),
    S("A5_03", "A5", "Compact_Layout", "Compact layout Order_Compact_Layout", path=f"{OM}/Order__c/CompactLayouts/view"),
    S("A5_04", "A5", "Custom_Tabs", "Custom tabs for Product, Order and Order Item", path=setup_page("CustomTabs/home")),
    S("A5_05", "A5", "New_Bulk_Order_Form", "New Bulk Order: Status shows 4 values (no Cancelled) and Bulk Handling section",
      "guided", "/lightning/o/Order__c/new",
      "Choose 'Bulk Order' > Next. Open the Status dropdown so the 4 values show and scroll so 'Bulk Handling' is visible. Capture, then Cancel."),
    S("A5_06", "A5", "New_Standard_Order_Form", "New Standard Order: Status shows 5 values, no Bulk Handling",
      "guided", "/lightning/o/Order__c/new", "Choose 'Standard Order' > Next. Open Status dropdown. Capture, then Cancel."),
    S("A5_07", "A5", "Highlights_Panel", "Highlights panel (compact layout) on ORD-1001: Order Number, Account, Status, Net Amount, Priority",
      path=rec("1001"), wait=10),
    # ---------------- A6
    S("A6_01", "A6", "Flows_List", "Active flows: Create Follow-up Task, Order - Submitted Follow-up, Cancel Order",
      path=setup_page("Flows/home"), wait=10),
    S("A6_02", "A6", "Submitted_Followup_Flow", "Order - Submitted Follow-up record-triggered flow in Flow Builder",
      "guided", setup_page("Flows/home"), "Click 'Order - Submitted Follow-up' to open it in Flow Builder; wait for the canvas, capture."),
    S("A6_03", "A6", "Create_Followup_Task_Flow", "Create Follow-up Task auto-launched subflow",
      "guided", setup_page("Flows/home"), "Open 'Create Follow-up Task' in Flow Builder; capture."),
    S("A6_04", "A6", "Approval_Process", "High Value Order Approval: entry criteria, approver, final approval/rejection actions",
      "guided", setup_page("ApprovalProcesses/home"),
      "Pick object 'Order' in the dropdown, click 'High Value Order Approval'. Capture the detail page."),
    S("A6_05", "A6", "Cancel_Order_Required_Reason", "Cancel Order screen flow on ORD-1005: reason required, flow does not continue",
      "guided", rec("1005"),
      "Click the 'Cancel Order' button, leave reason blank, click Next. Capture the required-field error, then close the dialog (X). Do NOT enter a reason."),
    # ---------------- A7
    S("A7_01", "A7", "Apex_Triggers", "OrderTrigger (after update on Order__c)", path=setup_page("ApexTriggers/home"), wait=8),
    S("A7_02", "A7", "OrderTriggerHandler", "OrderTriggerHandler: bulkified handleShipped with running stock map",
      path=setup_page(f"ApexClasses/page?address=%2F{CLS_HANDLER}"), wait=8),
    S("A7_03", "A7", "InsufficientStockException", "InsufficientStockException custom exception",
      path=setup_page(f"ApexClasses/page?address=%2F{CLS_EXCEPTION}"), wait=8),
    # ---------------- A8
    S("A8_01", "A8", "Apex_Test_Execution", "Apex Test Execution history: OrderTriggerTest and OrderSummaryControllerTest passed",
      path=setup_page("ApexTestQueue/home"), wait=8),
    S("A8_02", "A8", "Apex_Classes_Coverage", "Apex Classes list with code coverage",
      "guided", setup_page("ApexClasses/home"),
      "If coverage shows blank, click 'Estimate your organization's code coverage' first (read-only). Capture."),
    # ---------------- A9
    S("A9_01", "A9", "SOQL_HighValue", "Developer Console: Net Amount >= 100,000 returns ORD-1001 and ORD-1003",
      "guided", None,
      "Open Developer Console (gear > Developer Console). Query Editor: SELECT Name, Net_Amount__c FROM Order__c WHERE Net_Amount__c >= 100000 > Execute. Bring the Console window to front over this one, then press Enter (or capture it with Win+Shift+S into evidence/A9/A9_01_SOQL_HighValue.png and press 's')."),
    S("A9_02", "A9", "SOQL_Parent_Child", "Parent-to-child query: Accounts with their orders", "guided", None,
      "Query: SELECT Name, (SELECT Name FROM Orders__r) FROM Account WHERE Customer_Code__c != null. Capture as above."),
    S("A9_03", "A9", "SOQL_Child_Parent", "Child-to-parent: items of ORD-1005", "guided", None,
      "Query: SELECT Product__r.Name, Quantity__c, Order__r.Account__r.Name FROM Order_Item__c WHERE Order__r.Name = 'ORD-1005'"),
    S("A9_04", "A9", "SOQL_Aggregate", "Aggregate by Status", "guided", None,
      "Query: SELECT Status__c, COUNT(Id), SUM(Total_Amount__c) FROM Order__c GROUP BY Status__c"),
    S("A9_05", "A9", "SOSL_Nova", "SOSL search for Nova", "guided", None,
      "Debug > Open Execute Anonymous: System.debug(JSON.serialize([FIND 'Nova' IN NAME FIELDS RETURNING Account(Name, Industry)])); tick Open Log, Execute, filter Debug Only."),
    # ---------------- A10
    S("A10_01", "A10", "High_Value_Orders_Report", "Tabular report High Value Orders: ORD-1001 and ORD-1003",
      path=f"/lightning/r/Report/{REPORTS['High Value Orders']}/view", wait=12),
    S("A10_02", "A10", "Orders_by_Status_Report", "Summary report Orders by Status with donut chart",
      path=f"/lightning/r/Report/{REPORTS['Orders by Status']}/view", wait=12),
    S("A10_03", "A10", "Industry_by_Status_Matrix", "Matrix report Industry by Status",
      path=f"/lightning/r/Report/{REPORTS['Industry by Status']}/view", wait=12),
    S("A10_04", "A10", "Active_Orders_by_Status", "Dashboard source report Active Orders by Status (Cancelled excluded)",
      path=f"/lightning/r/Report/{REPORTS['Active Orders by Status']}/view", wait=12),
    S("A10_05", "A10", "Active_Revenue_by_Customer", "Dashboard source report Active Revenue by Customer",
      path=f"/lightning/r/Report/{REPORTS['Active Revenue by Customer']}/view", wait=12),
    S("A10_06", "A10", "Sales_Overview_Dashboard", "QuickDeal Sales Overview dynamic dashboard: metric 403,550, donut, bar, table",
      path=f"/lightning/r/Dashboard/{DASHBOARD}/view", wait=18),
    S("A10_07", "A10", "Campaign_Nov_Tech_Refresh", "Campaign Nov Tech Refresh with member Kavya Rao",
      path=f"/lightning/r/Campaign/{CAMPAIGN}/view", wait=10),
    S("A10_08", "A10", "Opportunity_650000", "Opportunity Zenith Logistics - Laptop Refresh: 650,000, Prospecting, 10 x Laptop Pro 14",
      path=f"/lightning/r/Opportunity/{OPP}/view", wait=10),
    # ---------------- A11
    S("A11_01", "A11", "ORD1001_LWC", "ORD-1001: orderSummary card (High Value, Items 2, Gross 134,000, Net 127,300) and items table",
      path=rec("1001"), wait=12),
    S("A11_02", "A11", "ORD1002_CancelReason_Hidden", "ORD-1002: Standard, Net 43,000; Cancel Reason hidden (Dynamic Forms)",
      path=rec("1002"), wait=12),
    S("A11_03", "A11", "ORD1004_CancelReason_Visible", "ORD-1004: Cancel Reason visible - Customer postponed purchase",
      path=rec("1004"), wait=12),
    S("A11_04", "A11", "Lightning_Pages_List", "Lightning pages: Order Record Page (activation)", path=setup_page("FlexiPageList/home"), wait=8),
    S("A11_05", "A11", "LWC_Bundle", "Lightning Components: orderSummary", path=setup_page("LightningComponentBundles/home"), wait=8),
    # ---------------- A12
    S("A12_01", "A12", "Deployment_Status", "Setup > Deployment Status: CLI deployments and validations (incl. 0AfgK00000fDVXqSAO)",
      path=setup_page("DeployStatus/home"), wait=10),
]

# Requirement map: (section, requirement, CLI/document evidence, screenshot ids)
REQUIREMENTS = [
    ("A1", "Account.Customer_Code__c Text(10) Unique External ID", "evidence/cli/A1_CLI.txt", ["A1_05"]),
    ("A1", "Product__c with 5 specified fields", "force-app/.../objects/Product__c", ["A1_04"]),
    ("A1", "Order__c auto-number ORD-{0000} from 1001 + 7 fields", "force-app/.../objects/Order__c", ["A1_02"]),
    ("A1", "Order_Item__c junction: 2 Master-Detail, Quantity, Unit Price, Line Total", "force-app/.../objects/Order_Item__c", ["A1_03"]),
    ("A1", "Roll-ups Total_Amount__c, Item_Count__c (ORD-1001 = 134,000 / 2)", "evidence/cli/fresh/A2_A9_A10_queries.txt", ["A1_06"]),
    ("A1", "Schema Builder screenshot", "-", ["A1_01"]),
    ("A1", "Written note: cascade delete and Lookup choice", "Project Report section A1", []),
    ("A2", "Load 4 Accounts, 6 Products, 6 Orders, 11 Items; 0 errors", "data/import-results/*.csv", ["A2_01", "A2_02", "A2_03", "A2_04", "A2_05"]),
    ("A2", "Control totals: 66 units, gross 484,500, net 403,550", "evidence/cli/fresh/A2_A9_A10_queries.txt", []),
    ("A2", "Four CSV files used for loading", "data/*.csv", []),
    ("A3", "Formulas Net_Amount, Priority_Label, Days_Open, Account_Industry", "evidence/cli/fresh/A2_A9_A10_queries.txt", ["A3_01", "A3_02"]),
    ("A3", "3 validation rules with friendly messages", "evidence/cli/A3_CLI_RULES.txt", ["A3_03", "A3_04", "A3_05", "A3_06", "A3_07"]),
    ("A4", "Users Meera, Karthik, Ravi + role hierarchy", "evidence/cli/A4_CLI.txt", ["A4_01", "A4_02"]),
    ("A4", "Permission sets, PSGs and muting", "force-app/.../permissionsetgroups, mutingpermissionsets", ["A4_03", "A4_04", "A4_05"]),
    ("A4", "FLS Discount_Percent__c read-only (Sales Team) / editable (Managers)", "evidence/cli/A4_CLI.txt", ["A4_06"]),
    ("A4", "OWD Private, sharing rule to Warehouse Team, manual share ORD-1005", "force-app/.../sharingRules", ["A4_07", "A4_08", "A4_09"]),
    ("A4", "5 user acceptance scenarios", "QUICKDEAL_TEST_RESULTS.md (A4)", ["A4_10", "A4_11", "A4_12", "A4_13"]),
    ("A5", "Record types Standard (5 status) / Bulk (4 status)", "force-app/.../recordTypes", ["A5_01", "A5_05", "A5_06"]),
    ("A5", "Page layouts incl. Bulk Handling section", "force-app/.../layouts", ["A5_02", "A5_05"]),
    ("A5", "Compact layout with 5 fields", "force-app/.../compactLayouts", ["A5_03", "A5_07"]),
    ("A6", "Auto-launched, record-triggered and screen flows", "force-app/.../flows", ["A6_01", "A6_02", "A6_03", "A6_05"]),
    ("A6", "Approval process High Value Order Approval", "force-app/.../approvalProcesses", ["A6_04"]),
    ("A6", "Live flow/approval tests (tasks, approve, reject)", "QUICKDEAL_TEST_RESULTS.md (A6)", []),
    ("A6", "Agentforce for Admins prompt + review in AI log", "AI log (not recorded - see outstanding)", []),
    ("A6", "Written migration note", "Project Report section A6", []),
    ("A7", "OrderTrigger, OrderTriggerHandler, InsufficientStockException, bulkified", "force-app/.../classes, triggers", ["A7_01", "A7_02", "A7_03"]),
    ("A8", "OrderTriggerTest 5 required methods, >= 90% coverage", "evidence/cli/fresh/A8_apex_test_run.txt", ["A8_01", "A8_02"]),
    ("A9", "5 SOQL/SOSL tasks with expected results", "evidence/cli/fresh/A2_A9_A10_queries.txt", ["A9_01", "A9_02", "A9_03", "A9_04", "A9_05"]),
    ("A9", "GraphQL 3-line comment", "Project Report section A9", []),
    ("A10", "Tabular, Summary (donut), Matrix reports", "force-app/.../reports", ["A10_01", "A10_02", "A10_03"]),
    ("A10", "Dynamic dashboard QuickDeal Sales Overview (4 components)", "force-app/.../dashboards", ["A10_04", "A10_05", "A10_06"]),
    ("A10", "Campaign, Lead conversion, Opportunity 650,000", "evidence/cli/fresh/A2_A9_A10_queries.txt", ["A10_07", "A10_08"]),
    ("A11", "Order record page with Dynamic Forms + orderSummary LWC", "force-app/.../flexipages, lwc", ["A11_01", "A11_02", "A11_03", "A11_04", "A11_05"]),
    ("A12", "SFDX project + Git commits", "git log (Deployment Report)", []),
    ("A12", "Deploy to a SECOND org/sandbox via CLI", "Not done (only validation in same org)", ["A12_01"]),
    ("A12", "Change Sets vs CLI vs Copado comparison", "Project Report section A12", []),
    ("A12", "AI-assisted development log (>= 4 interactions)", "Deployment Report section 5", []),
]
