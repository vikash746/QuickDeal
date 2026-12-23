# Builds QuickDeal_PartA_Screenshot_Pack.html in the project root with A1-A12 sections,
# Table of Contents, page numbers (@page counters), written deliverables, verified sample
# calculations, and 29 screenshot slots (auto-embedding real PNGs when present, otherwise
# clearly labelled PENDING placeholders with exact capture instructions).

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$htmlOut = Join-Path $root "QuickDeal_PartA_Screenshot_Pack.html"

$commitCount = (git -C $root rev-list --count HEAD).Trim()

$items = @(
  @{ Sec="A1"; Title="Data Model and Relationships (5 marks)"; Intro="Standard Account (Customer_Code__c), Product__c, Order__c, Order_Item__c junction object, Master-Detail relationships, Roll-up Summary fields (Total_Amount__c, Item_Count__c).";
     Note="<strong>A1 Written Note (Cascade Delete &amp; Lookup):</strong> Deleting an Order__c cascade-deletes all child Order_Item__c records, and deleting a Product__c cascade-deletes any Order_Item__c rows referencing it (recalculating parent roll-ups). Order__c.Account__c is a Lookup so historical orders survive Account deletion and maintain independent OWD (Private), sharing rules, and approval security.";
     Shots=@(
       @{ Id="A1_01"; Path="evidence/A1/A1_01_Schema_Builder.png"; Cap="Complete Schema Builder diagram displaying Account, Product__c, Order__c, Order_Item__c and all Lookup / Master-Detail relationships."; How="Setup -> Schema Builder -> Select Account, Product, Order, Order Item -> Auto-Layout -> Zoom to fit -> Screenshot." },
       @{ Id="A1_02"; Path="evidence/A1/A1_02_ORD1001_Rollups.png"; Cap="Order ORD-1001 verifying Total_Amount__c = INR 1,34,000, Item_Count__c = 2, and 2 related Order Item rows (Laptop Pro 14 x2, Wireless Mouse x5)."; How="App Launcher -> Orders -> Open ORD-1001 -> Show Details + Order Items related list -> Screenshot." }
     )
  },
  @{ Sec="A2"; Title="Data Management (3 marks)"; Intro="Seed data loaded via Bulk API 2.0 using external IDs with 0 error rows. Expected control totals: 4 Accounts | 6 Products | 6 Orders | 11 Order Items | 66 total units | Gross total: INR 4,84,500 | Non-cancelled net total: INR 4,03,550 (5 orders).";
     Note="<strong>Evidence CSVs Saved:</strong> <code>data/import-results/750gK00000sETW6QAO-success-records.csv</code> (Account 4/4), <code>750gK00000sDTpvQAG-success-records.csv</code> (Product__c 6/6), <code>750gK00000sFEGTQA4-success-records.csv</code> (Order__c 6/6), <code>750gK00000sEQXjQAO-success-records.csv</code> (Order_Item__c 11/11).";
     Shots=@(
       @{ Id="A2_01"; Path="evidence/A2/A2_01_Import_Success_Files.png"; Cap="Four Salesforce Bulk API success CSV files in data/import-results/ confirming 4 Accounts, 6 Products, 6 Orders, and 11 Order Items loaded with 0 failures."; How="Setup -> Bulk Data Load Jobs (or open data/import-results/ in VS Code/Explorer showing the 4 success CSVs) -> Screenshot." },
       @{ Id="A2_02"; Path="evidence/A2/A2_02_Record_Counts.png"; Cap="All Orders list view confirming 6 seed orders (ORD-1001 to ORD-1006) summing to Gross INR 4,84,500 and Non-cancelled Net INR 4,03,550."; How="App Launcher -> Orders -> Select All list view showing Name, Account, Status, Total Amount, Net Amount -> Screenshot." }
     )
  },
  @{ Sec="A3"; Title="Formula Fields and Validation Rules (5 marks)"; Intro="Formula fields on Order__c: Net_Amount__c, Priority_Label__c, Days_Open__c, Account_Industry__c. Active validation rules: Discount_Range (R3), Cancellation_Reason_Required (R5), Quantity_Greater_Than_Zero.";
     Note="<strong>Verified Sample Values:</strong> ORD-1001: Gross 1,34,000 | Disc 5% | Net 1,27,300 | High Value | IT Services &bull; ORD-1002: Net 43,000 | Standard | Retail &bull; ORD-1003: Net 1,14,750 | High Value | Healthcare &bull; ORD-1005: Net 76,000 | Standard | Education &bull; ORD-1006: Net 42,500 | Standard | Retail &bull; Non-cancelled Net Total: <strong>INR 4,03,550</strong>.";
     Shots=@(
       @{ Id="A3_01"; Path="evidence/A3/A3_01_Formula_Fields_Orders.png"; Cap="Orders list/report view confirming calculated Net Amount, Priority Label, Days Open, and Account Industry for ORD-1001, ORD-1002, ORD-1003, and ORD-1005."; How="Orders tab -> Create/open list view displaying Order Name, Total Amount, Discount %, Net Amount, Priority Label, Account Industry, Days Open -> Screenshot." },
       @{ Id="A3_02"; Path="evidence/A3/A3_02_Discount_Validation_Error.png"; Cap="Discount_Range validation rule blocking Discount_Percent__c = 35 with message: 'Discount must be between 0 and 30 percent.'"; How="New Order -> Set Discount Percent = 35 -> Click Save -> Capture red error message -> Cancel without saving." },
       @{ Id="A3_03"; Path="evidence/A3/A3_03_Cancel_Reason_Validation_Error.png"; Cap="Cancellation_Reason_Required validation rule blocking Status = Cancelled with blank Cancel_Reason__c."; How="New Standard Order -> Set Status = Cancelled, leave Cancel Reason blank -> Click Save -> Capture error message -> Cancel." },
       @{ Id="A3_04"; Path="evidence/A3/A3_04_Item_Qty_Validation_Error.png"; Cap="Quantity_Greater_Than_Zero validation rule blocking Order_Item__c with Quantity__c = 0."; How="Order Item -> New -> Set Quantity = 0 -> Click Save -> Capture error message -> Cancel." }
     )
  },
  @{ Sec="A4"; Title="Security and Access Management (5 marks)"; Intro="Role hierarchy (Sales Manager > Sales Rep, separate Warehouse branch), 3 users (Meera, Karthik, Ravi), Order_Entry, Order_Approver, Order_Warehouse_ReadOnly, Sales_Team + Sales_Team_Muted, Sales_Manager_Access + Sales_Manager_Access_Muted, Warehouse_Team public group, Order__c OWD = Private, Approved Orders sharing rule, and manual Read share on ORD-1005.";
     Note="<strong>Platform Note:</strong> Because Salesforce prohibits nested PSGs and shared muting sets (and requires muting Modify All before Delete), Sales_Manager_Access uses Order_Entry + Order_Approver + dedicated Sales_Manager_Access_Muted so <strong>both</strong> Sales Rep and Sales Manager retain Order__c Delete=false while Managers gain editable Discount_Percent__c.";
     Shots=@(
       @{ Id="A4_01"; Path="evidence/A4/A4_01_Role_Hierarchy.png"; Cap="Role Hierarchy showing Sales Manager above Sales Rep and Warehouse on an independent branch under Director."; How="Setup -> Users -> Roles -> Expand Director -> Screenshot showing Sales Manager, Sales Rep, and Warehouse." },
       @{ Id="A4_02"; Path="evidence/A4/A4_02_Meera_Discount_ReadOnly_NoDelete.png"; Cap="Logged in as Meera Nair (Sales_Team): Discount_Percent__c is read-only and Delete action is unavailable (muted)."; How="Setup -> Users -> Log in as Meera Nair -> Open a Meera-owned test order -> Show Discount read-only and action menu without Delete -> Screenshot." },
       @{ Id="A4_03"; Path="evidence/A4/A4_03_Karthik_Edit_Discount.png"; Cap="Logged in as Karthik Rao (Sales_Manager_Access): editing Meera's order Discount % (Role Hierarchy + Order_Approver) with Delete still muted."; How="Log in as Karthik Rao -> Open Meera's test order -> Edit Discount % to 12 -> Save -> Screenshot." },
       @{ Id="A4_04"; Path="evidence/A4/A4_04_Ravi_Orders_List.png"; Cap="Logged in as Ravi Kumar (Warehouse): Orders list shows only Approved orders (sharing rule) plus ORD-1005 (manual Read-only share)."; How="Log in as Ravi Kumar -> Open Orders tab (All) and open ORD-1005 showing read-only access -> Screenshot." }
     )
  },
  @{ Sec="A5"; Title="Page Layouts, Record Types and Compact Layouts (2 marks)"; Intro="Standard_Order (all 5 Status values), Bulk_Order (4 Status values, excludes Cancelled), Order - Standard Layout, Order - Bulk Layout (Bulk Handling section + Bulk_Notes__c), Order_Compact_Layout (Order Number, Account, Status, Net Amount, Priority Label).";
     Note="";
     Shots=@(
       @{ Id="A5_01"; Path="evidence/A5/A5_01_Bulk_Order_Layout.png"; Cap="New Bulk Order record displaying Bulk Handling section (Bulk_Notes__c) and Status picklist with only 4 values (no Cancelled)."; How="Orders -> New -> Select Bulk Order -> Open Status picklist dropdown showing 4 values and Bulk Handling section -> Screenshot." },
       @{ Id="A5_02"; Path="evidence/A5/A5_02_Standard_Order_Layout.png"; Cap="New Standard Order record displaying all 5 Status values and no Bulk Handling section."; How="Orders -> New -> Select Standard Order -> Open Status picklist dropdown showing 5 values -> Screenshot." },
       @{ Id="A5_03"; Path="evidence/A5/A5_03_Compact_Layout.png"; Cap="Highlights panel displaying Order_Compact_Layout fields: Order Number, Account, Status, Net Amount, and Priority Label."; How="Open ORD-1001 -> Screenshot the top highlights panel showing all 5 compact layout fields." }
     )
  },
  @{ Sec="A6"; Title="Flow, Approval Process and Legacy Migration Note (6 marks)"; Intro="Active Flows: Create_Follow_up_Task (auto-launched), Order_Submitted_Follow_up (record-triggered after save), Cancel_Order (screen flow + Quick Action). Active Approval Process: High_Value_Order_Approval assigned to Karthik Rao.";
     Note="<strong>A6 Written Migration Note:</strong> Salesforce retired creation of new Workflow Rules/Process Builder processes and ended formal support on 31 Dec 2025. The legacy <em>Order Shipped</em> rule and scheduled Process Builder actions rebuild as an after-save Record-Triggered Flow on Order__c with an Update Records element, Email action, and Scheduled Path. Use the <strong>Migrate to Flow</strong> tool in a sandbox to convert existing active legacy automation before testing, bulkifying, and deploying.";
     Shots=@(
       @{ Id="A6_01"; Path="evidence/A6/A6_01_Flows_List.png"; Cap="Setup Flows list showing Create Follow-up Task, Order - Submitted Follow-up, and Cancel Order all Active."; How="Setup -> Process Automation -> Flows -> Filter/scroll to the 3 QuickDeal flows showing Status = Active -> Screenshot." },
       @{ Id="A6_02"; Path="evidence/A6/A6_02_Approval_Process.png"; Cap="Active High Value Order Approval configuration (Status = Submitted, Net Amount >= 1,00,000, Approver = Karthik Rao, Final Approve -> Approved, Reject -> Draft)."; How="Setup -> Process Automation -> Approval Processes -> Order__c -> Open High Value Order Approval -> Screenshot." },
       @{ Id="A6_03"; Path="evidence/A6/A6_03_Cancel_Order_Screen_Flow.png"; Cap="Cancel Order screen flow showing required Cancellation Reason check and confirmation screen ('Order ORD-XXXX has been cancelled.')."; How="Open a disposable test order -> Click Cancel Order button -> Test blank reason validation + valid cancellation confirmation -> Screenshot." }
     )
  },
  @{ Sec="A7"; Title="Apex Trigger with Governor-Limit Awareness & Exception Handling (6 marks)"; Intro="OrderTrigger (after update, zero logic), OrderTriggerHandler.handleShipped (<=2 SOQL, 1 DML, running stock map, all-or-nothing rollback per order, addError + System.debug ERROR), and InsufficientStockException.";
     Note="<strong>Verified Implementation:</strong> Trigger <code>01qgK000007dTPVQA2</code>, Handler <code>01pgK00000NfllkQAB</code>, Exception <code>01pgK00000NfllhQAB</code> (Deploy ID <code>0AfgK00000fBEo1SAG</code>).";
     Shots=@(
       @{ Id="A7_01"; Path="evidence/A7/A7_01_OrderTrigger_And_Handler.png"; Cap="Setup Apex Triggers / Apex Classes view showing OrderTrigger, OrderTriggerHandler, and InsufficientStockException Active."; How="Setup -> Custom Code -> Apex Classes (or Developer Console / VS Code) showing Active trigger & handler -> Screenshot." }
     )
  },
  @{ Sec="A8"; Title="Apex Test Class & Coverage (5 marks)"; Intro="OrderTriggerTest (@TestSetup, all 5 required methods + competing partial-success test) and OrderSummaryControllerTest. Live test run 707gK00001FuaCz: 10/10 passed (100%), org-wide coverage 92% (97/105 lines).";
     Note="<strong>Coverage Breakdown:</strong> OrderTrigger: <strong>100%</strong> (1/1) &bull; OrderTriggerHandler: <strong>90.7%</strong> (68/75) &bull; OrderSummaryController: <strong>96.6%</strong> (28/29) &bull; InsufficientStockException: <strong>100%</strong>.";
     Shots=@(
       @{ Id="A8_01"; Path="evidence/A8/A8_01_Apex_Test_Coverage.png"; Cap="Developer Console / Setup Apex Test Execution showing 100% pass rate and >=90% coverage on OrderTrigger and OrderTriggerHandler."; How="Setup -> Apex Test Execution (or Developer Console Tests tab) -> Run OrderTriggerTest & OrderSummaryControllerTest -> Screenshot results + coverage pane." }
     )
  },
  @{ Sec="A9"; Title="SOQL, SOSL and GraphQL (2 marks)"; Intro="All 5 queries verified live against QuickDeal seed data prior to Sales Cloud additions.";
     Note="<strong>A9 Written GraphQL Comment:</strong> Choose the <strong>GraphQL API</strong> over SOQL/SOSL when LWCs or client apps (<code>lightning/uiGraphQLApi</code>) need to fetch multiple related objects in one round trip with exact field selection, UI API security enforcement, and built-in pagination/caching &mdash; avoiding over-fetching or chained Apex calls.";
     Shots=@(
       @{ Id="A9_01"; Path="evidence/A9/A9_01_SOQL_SOSL_Results.png"; Cap="Developer Console Query Editor & Execute Anonymous outputs matching all 5 A9 tasks (High Value orders, Account->Orders, ORD-1005 items, Status aggregates: Shipped 3/3,11,500 | Submitted 2/1,23,000 | Cancelled 1/50,000, SOSL Nova Healthcare)."; How="Developer Console -> Run the 4 SOQL queries in Query Editor and SOSL in Execute Anonymous -> Capture results -> Screenshot." }
     )
  },
  @{ Sec="A10"; Title="Reports, Dashboard and Sales Cloud Basics (4 marks)"; Intro="5 reports in QuickDeal Reports, dynamic dashboard QuickDeal Sales Overview (LoggedInUser, excludes Cancelled), Standard Product2 + PricebookEntry (INR 65,000), Lead conversion (Zenith Logistics / Kavya Rao / Zenith Logistics - Laptop Refresh, 10 x 65,000 = INR 6,50,000, Prospecting), Campaign Nov Tech Refresh (701gK000023ucsfQAA, Active, In Progress) with Kavya Rao (Sent).";
     Note="<strong>Dashboard Control Totals (Excl. Cancelled):</strong> Metric = <strong>INR 4,03,550</strong> &bull; Bar: Apex 1,27,300 | Nova 1,14,750 | BrightEdge 85,500 | Orion 76,000 &bull; Table: ORD-1001 &amp; ORD-1003.";
     Shots=@(
       @{ Id="A10_01"; Path="evidence/A10/A10_01_High_Value_Orders_Report.png"; Cap="Tabular report High Value Orders returning 2 rows: ORD-1001 (INR 1,27,300) and ORD-1003 (INR 1,14,750)."; How="Reports -> QuickDeal Reports -> High Value Orders -> Run -> Screenshot." },
       @{ Id="A10_02"; Path="evidence/A10/A10_02_Orders_by_Status_Report.png"; Cap="Summary report Orders by Status with donut chart (Shipped 3/3,11,500 | Submitted 2/1,23,000 | Cancelled 1/50,000)."; How="Reports -> QuickDeal Reports -> Orders by Status -> Run (show chart + totals) -> Screenshot." },
       @{ Id="A10_03"; Path="evidence/A10/A10_03_Industry_by_Status_Matrix.png"; Cap="Matrix report Industry by Status (IT Services: 1 Shipped, 1 Cancelled; Retail: 1 Shipped, 1 Submitted; Healthcare: 1 Shipped; Education: 1 Submitted)."; How="Reports -> QuickDeal Reports -> Industry by Status -> Run -> Screenshot." },
       @{ Id="A10_04"; Path="evidence/A10/A10_04_QuickDeal_Dashboard.png"; Cap="QuickDeal Sales Overview dynamic dashboard showing Metric INR 4,03,550, Donut, Bar, and High Value Orders Table."; How="Dashboards -> QuickDeal Dashboards -> QuickDeal Sales Overview -> Refresh -> Screenshot all 4 widgets." },
       @{ Id="A10_05"; Path="evidence/A10/A10_05_Sales_Cloud_Opp_650000.png"; Cap="Opportunity Zenith Logistics - Laptop Refresh (Amount INR 6,50,000, Stage Prospecting, 10 x Laptop Pro 14) and Campaign Nov Tech Refresh with Kavya Rao (Sent)."; How="Open Opportunity Zenith Logistics - Laptop Refresh (and Campaign Nov Tech Refresh) -> Screenshot." }
     )
  },
  @{ Sec="A11"; Title="Lightning App Builder and Lightning Web Component (3 marks)"; Intro="Order_Record_Page FlexiPage (0M0gK00000Aw4K1SAJ) activated as Org Default (Desktop / LARGE) with Highlights Panel, Dynamic Forms (Cancel_Reason__c visible only when Status = Cancelled), Order Items related list, Cancel Order button, and orderSummary LWC (0RbgK0000066XkDSAU) calling OrderSummaryController.getSummary.";
     Note="<strong>Live Controller Verified:</strong> ORD-1001 &rarr; High Value | Items: 2 | Gross 1,34,000.00 | Discount 5% | Net 1,27,300.00 (Laptop Pro 14 x2, Wireless Mouse x5). ORD-1004 &rarr; Standard | Items: 1 | Net 50,000.00 | Status Cancelled | Cancel Reason: <em>Customer postponed purchase</em>.";
     Shots=@(
       @{ Id="A11_01"; Path="evidence/A11/A11_01_Order_Summary_LWC_ORD1001.png"; Cap="ORD-1001 on activated Order Record Page showing orderSummary LWC card/datatable (Gross 1,34,000, Net 1,27,300) and Cancel_Reason__c hidden."; How="Orders -> Open ORD-1001 -> Capture full desktop page showing right sidebar LWC and absence of Cancel Reason -> Screenshot." },
       @{ Id="A11_02"; Path="evidence/A11/A11_02_Dynamic_Form_Cancel_Reason_ORD1004.png"; Cap="ORD-1004 on activated Order Record Page showing Dynamic Forms displaying Cancel_Reason__c ('Customer postponed purchase') when Status = Cancelled."; How="Orders -> Open ORD-1004 -> Capture Cancel Reason field visible + orderSummary LWC -> Screenshot." }
     )
  },
  @{ Sec="A12"; Title="Deployment and AI-Assisted Development / ADLC (4 marks)"; Intro="Source-driven SFDX project tracked in local Git (main, $commitCount commits; no remote pushed), full deployment log, Change Sets vs VS Code/CLI vs Copado comparison, and 4-stage AI development log.";
     Note="<strong>Written Deliverables Location:</strong> Full deployment comparison and 4-stage ADLC AI development log are documented in <code>QUICKDEAL_IMPLEMENTATION_GUIDE.md</code>; complete deploy/test IDs in <code>QUICKDEAL_DEPLOYMENT_LOG.md</code>.";
     Shots=@(
       @{ Id="A12_01"; Path="evidence/A12/A12_01_CLI_Deploy_Output.png"; Cap="VS Code / Salesforce CLI deployment output and local Git commit log (git log --oneline)."; How="Open terminal in VS Code showing sf deploy status + git log --oneline (and second-org deploy if required) -> Screenshot." }
     )
  }
)

$captured = 0
$cliCount = 0
$placeholders = 0
$toc = New-Object System.Text.StringBuilder
$body = New-Object System.Text.StringBuilder

foreach ($sec in $items) {
    $secId = $sec.Sec
    $secTitle = [System.Net.WebUtility]::HtmlEncode($sec.Title)
    [void]$toc.AppendLine("<li><a href='#sec-$secId'><strong>$secId</strong> &mdash; $secTitle</a> <span class='toc-count'>($($sec.Shots.Count) item$(if($sec.Shots.Count -gt 1){'s'}else{''}))</span></li>")

    [void]$body.AppendLine("<section class='sec' id='sec-$secId'>")
    [void]$body.AppendLine("<h2><span class='sec-tag'>$secId</span> $secTitle</h2>")
    [void]$body.AppendLine("<p class='intro'>$([System.Net.WebUtility]::HtmlEncode($sec.Intro))</p>")
    if ($sec.Note) {
        [void]$body.AppendLine("<div class='note'>$($sec.Note)</div>")
    }

    # Verbatim read-only Salesforce CLI captures (evidence/cli/<Sec>_CLI*.txt), if present.
    $cliDir = Join-Path $root "evidence\cli"
    if (Test-Path $cliDir) {
        Get-ChildItem $cliDir -Filter "$($secId)_CLI*.txt" | Sort-Object Name | ForEach-Object {
            $cliCount++
            $lines = [System.IO.File]::ReadAllLines($_.FullName, [System.Text.Encoding]::UTF8)
            $title = ($lines[0] -replace '^#\s*', '')
            $stamp = ($lines[1] -replace '^#\s*', '')
            $text = [System.Net.WebUtility]::HtmlEncode((($lines | Select-Object -Skip 2) -join "`n").Trim())
            # Fit the widest line to the printable width (~470pt) using Consolas' 0.55em advance.
            $maxLen = ($lines | Select-Object -Skip 2 | Where-Object { $_ -notmatch '^\s*(\$ |sf |echo)' } | ForEach-Object { $_.Length } | Measure-Object -Maximum).Maximum
            $fontPt = [Math]::Min(6.8, [Math]::Round(470 / ([Math]::Max(1, $maxLen) * 0.55), 2))
            $fontCss = $fontPt.ToString([System.Globalization.CultureInfo]::InvariantCulture)
            [void]$body.AppendLine(@"
<figure class="shot cli">
  <figcaption class="shot-head"><span class="badge cli">CLI OUTPUT &mdash; VERBATIM</span> <strong>$([System.Net.WebUtility]::HtmlEncode($title))</strong> &middot; <code>evidence/cli/$($_.Name)</code></figcaption>
  <pre class="cli" style="font-size: $($fontCss)pt">$text</pre>
  <div class="shot-cap">Read-only Salesforce CLI output captured from the QuickDeal org ($([System.Net.WebUtility]::HtmlEncode($stamp))). Supporting evidence; it does not replace the UI screenshot(s) below.</div>
</figure>
"@)
        }
    }

    foreach ($sh in $sec.Shots) {
        # Accept .png, .jpg or .jpeg in the section folder or directly under evidence/.
        $found = $null
        $mime = "image/png"
        $stem = [System.IO.Path]::ChangeExtension(($sh.Path -replace '/', '\'), $null).TrimEnd('.')
        foreach ($ext in @('.png', '.jpg', '.jpeg')) {
            foreach ($cand in @((Join-Path $root ($stem + $ext)), (Join-Path $root ("evidence\" + (Split-Path -Leaf $stem) + $ext)))) {
                if (-not $found -and (Test-Path $cand)) {
                    $found = $cand
                    $mime = if ($ext -eq '.png') { "image/png" } else { "image/jpeg" }
                }
            }
        }
        $cap = [System.Net.WebUtility]::HtmlEncode($sh.Cap)
        $how = [System.Net.WebUtility]::HtmlEncode($sh.How)

        if ($found) {
            $captured++
            $b64 = [Convert]::ToBase64String([System.IO.File]::ReadAllBytes($found))
            [void]$body.AppendLine(@"
<figure class="shot captured">
  <figcaption class="shot-head"><span class="badge ok">CAPTURED</span> <strong>$($sh.Id)</strong> &middot; <code>$($sh.Path)</code></figcaption>
  <img src="data:$mime;base64,$b64" alt="$cap" />
  <div class="shot-cap">$cap</div>
</figure>
"@)
        } else {
            $placeholders++
            [void]$body.AppendLine(@"
<figure class="shot placeholder">
  <figcaption class="shot-head"><span class="badge warn">PLACEHOLDER &mdash; PENDING CAPTURE</span> <strong>$($sh.Id)</strong> &middot; <code>$($sh.Path)</code></figcaption>
  <div class="box">
    <div class="box-title">Genuine Salesforce Screenshot Required</div>
    <div class="box-sub">Save as: <code>$($sh.Path)</code></div>
    <div class="box-how"><strong>How to capture:</strong> $how</div>
  </div>
  <div class="shot-cap"><strong>Expected Caption:</strong> $cap</div>
</figure>
"@)
        }
    }
    [void]$body.AppendLine("</section>")
}

$gitLog = (git -C $root log --oneline -n 12) -join "`n"
$gitEsc = [System.Net.WebUtility]::HtmlEncode($gitLog)
$genDate = (Get-Date).ToString("yyyy-MM-dd HH:mm")

$html = @"
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>QuickDeal_PartA_Screenshot_Pack</title>
<style>
  @page {
    size: A4;
    margin: 16mm 14mm 18mm 14mm;
    @top-right { content: "QuickDeal Part A Screenshot Pack (A1-A12)"; font-family: "Segoe UI", Arial, sans-serif; font-size: 8pt; color: #64748b; }
    @bottom-left { content: "Org: QuickDeal (00DgK00000hpzezUAA) | API 68.0"; font-family: "Segoe UI", Arial, sans-serif; font-size: 8pt; color: #64748b; }
    @bottom-right { content: "Page " counter(page) " of " counter(pages); font-family: "Segoe UI", Arial, sans-serif; font-size: 8pt; color: #334155; }
  }
  @page :first {
    margin: 14mm;
    @top-right { content: none; }
    @bottom-left { content: none; }
    @bottom-right { content: none; }
  }
  * { box-sizing: border-box; }
  body { font-family: "Segoe UI", Arial, sans-serif; color: #1b263b; font-size: 9.5pt; line-height: 1.45; margin: 0; }
  .cover { background: linear-gradient(135deg, #0b3954 0%, #104e73 100%); color: #fff; padding: 48px 36px; border-bottom: 6px solid #d4a017; border-radius: 6px; margin-bottom: 24px; }
  .cover-kicker { color: #facc15; text-transform: uppercase; letter-spacing: 1.6px; font-size: 9pt; font-weight: 700; margin-bottom: 10px; }
  .cover h1 { margin: 0 0 10px; font-size: 26pt; line-height: 1.15; }
  .cover-sub { font-size: 12pt; color: #dbeafe; margin-bottom: 22px; }
  .kpis { display: table; width: 100%; border-collapse: separate; border-spacing: 10px 0; margin: 16px 0; }
  .kpi { display: table-cell; width: 25%; background: #f8fafc; border: 1px solid #cbd5e1; border-top: 4px solid #0b3954; border-radius: 4px; padding: 10px 12px; text-align: center; }
  .kpi .val { font-size: 15pt; font-weight: 700; color: #0b3954; }
  .kpi .lbl { font-size: 7.8pt; color: #475569; text-transform: uppercase; margin-top: 2px; }
  .notice { background: #fff7ed; border-left: 4px solid #d97706; padding: 10px 14px; font-size: 8.8pt; color: #7c2d12; margin: 16px 0; border-radius: 0 4px 4px 0; }
  .toc { background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; padding: 14px 20px; page-break-after: always; }
  .toc h2 { margin-top: 0; border: none; padding: 0; color: #0b3954; font-size: 13pt; }
  .toc ol { margin: 8px 0 0; padding-left: 18px; }
  .toc li { margin: 4px 0; font-size: 9pt; }
  .toc a { color: #0b3954; text-decoration: none; }
  .toc-count { color: #64748b; font-size: 8pt; }
  .sec { page-break-before: always; }
  .sec:first-of-type { page-break-before: auto; }
  h2 { color: #0b3954; border-bottom: 2px solid #0b3954; padding-bottom: 4px; margin: 0 0 8px; font-size: 13.5pt; }
  .sec-tag { background: #0b3954; color: #fff; padding: 2px 8px; border-radius: 3px; font-size: 10pt; margin-right: 6px; vertical-align: middle; }
  .intro { color: #334155; font-size: 9pt; margin: 0 0 8px; }
  .note { background: #eff6ff; border-left: 3px solid #1d4ed8; padding: 7px 11px; font-size: 8.4pt; color: #1e3a8a; margin: 8px 0 12px; }
  figure.shot { margin: 10px 0 14px; border: 1px solid #cbd5e1; border-radius: 5px; padding: 10px; page-break-inside: avoid; }
  figure.shot.placeholder { background: #f8fafc; border-style: dashed; border-color: #94a3b8; }
  .shot-head { font-size: 8.6pt; color: #334155; margin-bottom: 6px; }
  .badge { display: inline-block; padding: 1px 6px; border-radius: 3px; font-size: 7.2pt; font-weight: 700; margin-right: 4px; }
  .badge.ok { background: #dcfce7; color: #166534; }
  .badge.warn { background: #fef3c7; color: #92400e; }
  .badge.cli { background: #e0e7ff; color: #3730a3; }
  figure.shot.cli { background: #f8fafc; border-color: #a5b4fc; page-break-inside: auto; }
  pre.cli { background: #0f172a; color: #e2e8f0; font-family: Consolas, 'Cascadia Mono', monospace; font-size: 6.6pt; line-height: 1.25; white-space: pre-wrap; word-break: break-all; padding: 8px 10px; border-radius: 3px; margin: 4px 0; }
  .box { border: 1.5px dashed #d97706; background: #fffbeb; border-radius: 4px; padding: 18px 14px; text-align: center; margin: 6px 0; }
  .box-title { font-weight: 700; color: #92400e; font-size: 9.5pt; }
  .box-sub { font-size: 8.2pt; color: #78350f; margin-top: 4px; }
  .box-how { font-size: 8pt; color: #451a03; margin-top: 6px; }
  figure.shot img { max-width: 100%; height: auto; border: 1px solid #e2e8f0; display: block; margin: 6px auto; }
  .shot-cap { font-size: 8.4pt; color: #1e293b; margin-top: 6px; }
  pre { background: #0f172a; color: #e2e8f0; padding: 10px 12px; border-radius: 4px; font-size: 7.8pt; overflow-x: auto; }
  table.summary { width: 100%; border-collapse: collapse; font-size: 8.4pt; margin: 10px 0 14px; }
  table.summary th, table.summary td { border: 1px solid #cbd5e1; padding: 5px 7px; text-align: left; }
  table.summary th { background: #0b3954; color: #fff; }
</style>
</head>
<body>
  <div class="cover">
    <div class="cover-kicker">LEVELSHIFT &bull; Trainee Mini Project Assessment</div>
    <h1>QuickDeal Part A &mdash; Screenshot Pack</h1>
    <div class="cover-sub">Sales Order &amp; Inventory Management System &bull; Salesforce Org: <strong>QuickDeal</strong> (<code>00DgK00000hpzezUAA</code>) &bull; API 68.0</div>
    <div style="font-size: 9pt; color: #cbd5e1;">Generated: $genDate &nbsp;|&nbsp; Source HTML kept at project root: <code>QuickDeal_PartA_Screenshot_Pack.html</code></div>
  </div>

  <div class="kpis">
    <div class="kpi"><div class="val">&#8377;4,84,500</div><div class="lbl">Gross Total (6 Orders)</div></div>
    <div class="kpi"><div class="val">&#8377;4,03,550</div><div class="lbl">Non-Cancelled Net (5 Orders)</div></div>
    <div class="kpi"><div class="val">$captured / $($captured + $placeholders)</div><div class="lbl">Genuine Screenshots</div></div>
    <div class="kpi"><div class="val">$cliCount</div><div class="lbl">Verbatim CLI Captures</div></div>
  </div>

  <div class="notice">
    <strong>Integrity &amp; Evidence Status:</strong> No screenshots have been fabricated, and no source-code snippets are presented as screenshots. Every pending item below is explicitly marked <strong>PLACEHOLDER &mdash; PENDING CAPTURE</strong> with exact file path and capture instructions. Status at generation: <strong>$captured of $($captured + $placeholders) UI screenshots captured</strong> ($placeholders pending) and <strong>$cliCount verbatim read-only Salesforce CLI captures</strong> from the live org, shown in each section as supporting evidence; Salesforce results quoted in captions come from the project test and deployment logs, not from these placeholders. To complete the pack, save genuine PNG/JPG captures into <code>evidence/A1..A12/</code> with the filenames shown, then run <code>scripts/build_final_submission.ps1</code> to rebuild this HTML and its PDF.
  </div>

  <div class="toc">
    <h2>Table of Contents</h2>
    <ol>
      $($toc.ToString())
      <li><a href="#sec-appendix"><strong>Appendix</strong> &mdash; Git History &amp; Verified Written Deliverables</a></li>
    </ol>
  </div>

  $($body.ToString())

  <section class="sec" id="sec-appendix">
    <h2><span class="sec-tag">APP</span> Local Git History &amp; Verified Deliverables Reference</h2>
    <table class="summary">
      <tr><th>Metric / Control Check</th><th>Expected</th><th>Verified Live</th></tr>
      <tr><td>Seed Records (Accounts / Products / Orders / Items)</td><td>4 / 6 / 6 / 11</td><td>4 (+ Zenith Logistics A10) / 6 / 6 / 11</td></tr>
      <tr><td>Gross Total (All 6 Orders)</td><td>&#8377;4,84,500</td><td><strong>&#8377;4,84,500</strong></td></tr>
      <tr><td>Non-Cancelled Net Total (5 Orders)</td><td>&#8377;4,03,550</td><td><strong>&#8377;4,03,550</strong></td></tr>
      <tr><td>Apex Tests &amp; Org-Wide Coverage</td><td>&ge;90% Trigger &amp; Handler</td><td>Run <code>707gK00001FuaCz</code>: 10/10 Passed, 92% (Trigger 100%, Handler 90.7%, Controller 96.6%)</td></tr>
      <tr><td>Order_Record_Page Org Default</td><td>Activated</td><td>Confirmed (<code>LARGE</code> / <code>0M0gK00000Aw4K1SAJ</code>)</td></tr>
      <tr><td>Campaign &amp; Campaign Member</td><td>Nov Tech Refresh / Kavya Rao</td><td><code>701gK000023ucsfQAA</code> (Active, In Progress) / <code>00vgK00000Qh7iPQAR</code> (Sent)</td></tr>
    </table>
    <p class="intro"><strong>Local Git Commit Log (<code>main</code>, no remote pushed):</strong></p>
    <pre>$gitEsc</pre>
    <p class="intro"><strong>Companion Documentation Files:</strong> <code>QUICKDEAL_PROGRESS.md</code>, <code>QUICKDEAL_IMPLEMENTATION_GUIDE.md</code>, <code>QUICKDEAL_TEST_RESULTS.md</code>, <code>QUICKDEAL_DEPLOYMENT_LOG.md</code>, <code>QUICKDEAL_EVIDENCE_CHECKLIST.md</code>, <code>QUICKDEAL_FINAL_SUBMISSION_CHECKLIST.md</code>.</p>
  </section>
</body>
</html>
"@

[System.IO.File]::WriteAllText($htmlOut, $html, (New-Object System.Text.UTF8Encoding($false)))
Write-Output "Written: $htmlOut | Captured=$captured | Placeholders=$placeholders | Total=$($captured + $placeholders)"
