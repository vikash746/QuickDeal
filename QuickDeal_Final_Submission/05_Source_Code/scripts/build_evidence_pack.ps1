# Generates QuickDeal Part A Evidence Pack HTML + PDF using Microsoft Edge headless.
# Re-run after dropping real screenshots into evidence/A1..A12/ to embed them automatically.
# Never fabricates screenshots; missing images are clearly marked PENDING.

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$evidenceDir = Join-Path $root "evidence"
$csvPath = Join-Path $evidenceDir "SCREENSHOT_TRACKING_CHECKLIST.csv"
$htmlPath = Join-Path $evidenceDir "QuickDeal_PartA_Evidence_Pack.html"
$pdfPath = Join-Path $evidenceDir "QuickDeal_PartA_Evidence_Pack.pdf"

$rows = Import-Csv $csvPath
$capturedCount = 0
$pendingCount = 0
$cardsHtml = New-Object System.Text.StringBuilder

foreach ($r in $rows) {
    $imgFull = Join-Path $root ($r.RelativePath -replace '/', '\')
    $altPath = Join-Path $evidenceDir $r.Filename
    $found = $null
    if (Test-Path $imgFull) { $found = $imgFull }
    elseif (Test-Path $altPath) { $found = $altPath }

    $safeCap = [System.Net.WebUtility]::HtmlEncode($r.Caption)
    $safeNote = [System.Net.WebUtility]::HtmlEncode($r.Notes)

    if ($found) {
        $capturedCount++
        $bytes = [System.IO.File]::ReadAllBytes($found)
        $b64 = [Convert]::ToBase64String($bytes)
        [void]$cardsHtml.AppendLine(@"
<div class="card">
  <div class="card-head"><span class="badge ok">CAPTURED</span> <strong>$($r.ID)</strong> &middot; $($r.RelativePath)</div>
  <img src="data:image/png;base64,$b64" alt="$safeCap" />
  <div class="caption">$safeCap</div>
</div>
"@)
    } else {
        $pendingCount++
        [void]$cardsHtml.AppendLine(@"
<div class="card pending">
  <div class="card-head"><span class="badge warn">PENDING</span> <strong>$($r.ID)</strong> &middot; $($r.RelativePath)</div>
  <div class="placeholder">UI Screenshot Pending Capture from Authenticated Salesforce Org<br/><small>$safeNote</small></div>
  <div class="caption">$safeCap</div>
</div>
"@)
    }
}

$generatedAt = (Get-Date).ToString("yyyy-MM-dd HH:mm")
$html = @"
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>QuickDeal Part A - Evidence Pack</title>
<style>
  @page { size: A4; margin: 14mm; }
  body { font-family: "Segoe UI", Arial, sans-serif; color: #1b263b; font-size: 10pt; line-height: 1.4; }
  .cover { border-top: 6px solid #0b3954; border-bottom: 3px solid #d4a017; padding: 18px 0; margin-bottom: 18px; }
  h1 { color: #0b3954; margin: 0 0 6px; font-size: 20pt; }
  h2 { color: #0b3954; border-bottom: 1px solid #cbd5e1; padding-bottom: 4px; margin-top: 20px; font-size: 13pt; }
  .meta { color: #475569; font-size: 9.5pt; }
  table { width: 100%; border-collapse: collapse; margin: 10px 0 16px; font-size: 8.8pt; }
  th, td { border: 1px solid #cbd5e1; padding: 5px 7px; text-align: left; }
  th { background: #0b3954; color: #fff; }
  .card { border: 1px solid #cbd5e1; border-radius: 6px; padding: 10px; margin-bottom: 12px; page-break-inside: avoid; }
  .card.pending { background: #f8fafc; border-style: dashed; }
  .card-head { font-size: 9pt; margin-bottom: 6px; color: #334155; }
  .card img { max-width: 100%; height: auto; border: 1px solid #e2e8f0; display: block; margin: 6px 0; }
  .placeholder { background: #fff7ed; border: 1px dashed #d97706; color: #92400e; padding: 20px; text-align: center; font-size: 9pt; margin: 6px 0; border-radius: 4px; }
  .caption { font-size: 8.8pt; color: #1e293b; margin-top: 4px; }
  .badge { display: inline-block; padding: 1px 6px; border-radius: 3px; font-size: 7.5pt; font-weight: bold; }
  .badge.ok { background: #dcfce7; color: #166534; }
  .badge.warn { background: #fef3c7; color: #92400e; }
  .callout { background: #eff6ff; border-left: 4px solid #1d4ed8; padding: 8px 12px; font-size: 9pt; margin: 12px 0; }
</style>
</head>
<body>
  <div class="cover">
    <h1>QuickDeal Electronics &mdash; Part A Evidence Pack</h1>
    <div class="meta">
      Sales Order &amp; Inventory Management System (Salesforce Developer Edition &bull; API 68.0)<br/>
      Org: <strong>QuickDeal</strong> (<code>00DgK00000hpzezUAA</code>) &bull; Generated: $generatedAt<br/>
      Screenshots Captured: <strong>$capturedCount / $($rows.Count)</strong> &bull; Pending UI Capture: <strong>$pendingCount</strong>
    </div>
  </div>

  <div class="callout">
    <strong>Integrity Notice:</strong> No screenshots have been fabricated. Any slot marked <strong>PENDING</strong> indicates an authenticated Salesforce Lightning UI screenshot that must be captured in a browser, saved to the listed path, and re-compiled by running <code>scripts/build_evidence_pack.ps1</code>.
  </div>

  <h2>1. Verified Assessment Summary (A1&ndash;A12)</h2>
  <table>
    <tr><th>Section</th><th>Deliverable</th><th>Status</th><th>Key Verified Evidence</th></tr>
    <tr><td>A1</td><td>Data Model &amp; Relationships</td><td>Completed</td><td>Account.Customer_Code__c, Product__c, Order__c, Order_Item__c, roll-ups</td></tr>
    <tr><td>A2</td><td>Data Management</td><td>Completed</td><td>4/6/6/11 rows imported (0 errors); Gross &#8377;484,500; Non-cancelled Net &#8377;403,550</td></tr>
    <tr><td>A3</td><td>Formulas &amp; Validation Rules</td><td>Completed</td><td>4 formulas verified on sample orders; 3 rules (8/8 rollback tests passed)</td></tr>
    <tr><td>A4</td><td>Security &amp; Access Management</td><td>Completed</td><td>Roles, 3 users, muting on both PSGs, OWD Private, sharing rule, manual share ORD-1005</td></tr>
    <tr><td>A5</td><td>Page Layouts &amp; Record Types</td><td>Completed</td><td>Standard_Order (5 statuses), Bulk_Order (4 statuses), 2 layouts, compact layout, 3 tabs</td></tr>
    <tr><td>A6</td><td>Flows &amp; Approval Process</td><td>Completed</td><td>3 Active Flows, Cancel_Order action, High_Value_Order_Approval verified live</td></tr>
    <tr><td>A7 &amp; A8</td><td>Apex Trigger, Handler &amp; Tests</td><td>Completed</td><td>Run <code>707gK00001FuaCz</code>: 10/10 passed, 92% org-wide (Trigger 100%, Handler 90.7%)</td></tr>
    <tr><td>A9</td><td>SOQL, SOSL &amp; GraphQL</td><td>Completed</td><td>All 5 queries matched expected outputs; GraphQL note in implementation guide</td></tr>
    <tr><td>A10</td><td>Reports, Dashboard &amp; Sales Cloud</td><td>Completed</td><td>5 reports, dynamic dashboard, Opp &#8377;650,000, Campaign <code>701gK000023ucsfQAA</code></td></tr>
    <tr><td>A11</td><td>Lightning Page &amp; LWC</td><td>Completed</td><td><code>Order_Record_Page</code> activated as Org Default (LARGE); <code>orderSummary</code> verified on ORD-1001 &amp; ORD-1004</td></tr>
    <tr><td>A12</td><td>Deployment &amp; ADLC Docs</td><td>Partial</td><td>Local Git initialized with clean commits; push &amp; UI screenshot PDF pending</td></tr>
  </table>

  <h2>2. Live Order Summary Controller Verification (ORD-1001 &amp; ORD-1004)</h2>
  <table>
    <tr><th>Order</th><th>Priority</th><th>Items</th><th>Gross</th><th>Discount</th><th>Net</th><th>Status</th><th>Cancel Reason</th></tr>
    <tr><td>ORD-1001</td><td>High Value</td><td>2</td><td>134,000.00</td><td>5.00%</td><td>127,300.00</td><td>Shipped</td><td><em>(blank / hidden on page)</em></td></tr>
    <tr><td>ORD-1004</td><td>Standard</td><td>1</td><td>50,000.00</td><td>0.00%</td><td>50,000.00</td><td>Cancelled</td><td>Customer postponed purchase</td></tr>
  </table>

  <h2>3. Required UI Screenshots (29 Slots)</h2>
  $($cardsHtml.ToString())
</body>
</html>
"@

[System.IO.File]::WriteAllText($htmlPath, $html, (New-Object System.Text.UTF8Encoding($false)))
Write-Output "HTML written: $htmlPath"

$browser = @(
    "C:\Program Files\Google\Chrome\Application\chrome.exe",
    "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "C:\Program Files\Microsoft\Edge\Application\msedge.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $browser) { throw "Neither Google Chrome nor Microsoft Edge was found for headless PDF generation." }

$tempProfile = Join-Path $env:TEMP ("qd_pdf_" + [guid]::NewGuid().ToString("N"))
$tempPdf = Join-Path $env:TEMP ("QuickDeal_PartA_Evidence_Pack_" + [guid]::NewGuid().ToString("N") + ".pdf")
New-Item -ItemType Directory -Force -Path $tempProfile | Out-Null
$fileUri = "file:///" + ($htmlPath -replace '\\','/')
try {
    $proc = Start-Process -FilePath $browser -ArgumentList @("--headless=new", "--disable-gpu", "--no-sandbox", "--user-data-dir=`"$tempProfile`"", "--no-pdf-header-footer", "--print-to-pdf=`"$tempPdf`"", "`"$fileUri`"") -Wait -PassThru -NoNewWindow
    if (Test-Path $tempPdf) {
        Move-Item -Path $tempPdf -Destination $pdfPath -Force
    }
} finally {
    Remove-Item -Path $tempProfile -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -Path $tempPdf -Force -ErrorAction SilentlyContinue
}
if (Test-Path $pdfPath) {
    $len = (Get-Item $pdfPath).Length
    Write-Output "PDF written: $pdfPath ($len bytes) | Captured=$capturedCount Pending=$pendingCount"
} else {
    throw "PDF generation failed."
}
