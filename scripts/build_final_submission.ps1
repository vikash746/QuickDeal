# Builds the QuickDeal Part A final submission.
#   1. Rebuilds QuickDeal_PartA_Screenshot_Pack.html (embeds any screenshots found in evidence/).
#   2. Builds QuickDeal_PartA_Final_Project_Report.html, renders it with headless Edge,
#      fills TOC page numbers from the first pass (needs `pip install pypdf`), renders again.
#   3. Renders the screenshot pack PDF.
#   4. Copies report, pack, source, docs, CSVs and evidence into QuickDeal_Final_Submission/,
#      writes MANIFEST.md (sizes + SHA-256) and zips the folder.
# Nothing is sent to Salesforce or GitHub.
#
# Usage:  powershell -ExecutionPolicy Bypass -File scripts\build_final_submission.ps1 [-WorkDir <temp folder>]

param(
  [string]$WorkDir = (Join-Path $env:TEMP "quickdeal_build"),
  [switch]$NoRender   # assemble only, using the HTML/PDF files already in the project root
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$edge = @(
  "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
  "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
  "$env:ProgramFiles\Google\Chrome\Application\chrome.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $edge) { throw "Microsoft Edge or Google Chrome is required to render PDFs." }

New-Item -ItemType Directory -Force $WorkDir | Out-Null

function Render-Pdf([string]$htmlPath, [string]$pdfPath) {
  $profileDir = Join-Path $WorkDir ("edge_" + [guid]::NewGuid().ToString("N"))
  $tmpPdf = Join-Path $WorkDir ([IO.Path]::GetFileName($pdfPath))
  if (Test-Path $tmpPdf) { Remove-Item $tmpPdf -Force }
  $uri = ([Uri](Resolve-Path $htmlPath).Path).AbsoluteUri
  $edgeArgs = @("--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer",
            "--user-data-dir=$profileDir", "--print-to-pdf=$tmpPdf", $uri)
  Start-Process -FilePath $edge -ArgumentList $edgeArgs -Wait -WindowStyle Hidden
  for ($i = 0; $i -lt 60 -and -not (Test-Path $tmpPdf); $i++) { Start-Sleep -Milliseconds 500 }
  if (-not (Test-Path $tmpPdf)) { throw "Edge did not produce $tmpPdf" }
  Copy-Item $tmpPdf $pdfPath -Force
  Remove-Item $profileDir -Recurse -Force -ErrorAction SilentlyContinue
  Write-Output ("Rendered {0} ({1:N0} bytes)" -f (Split-Path -Leaf $pdfPath), (Get-Item $pdfPath).Length)
}

if (-not $NoRender) {
# 1. Screenshot pack HTML
& (Join-Path $PSScriptRoot "build_screenshot_pack.ps1")

# 2. Report (two passes for TOC page numbers)
$reportHtml = Join-Path $root "QuickDeal_PartA_Final_Project_Report.html"
$reportPdf  = Join-Path $root "QuickDeal_PartA_Final_Project_Report.pdf"
python scripts\build_final_report.py --no-pdf
Render-Pdf $reportHtml (Join-Path $WorkDir "pass1.pdf")
# Python may be blocked from opening .pdf files by local policy, so it reads a .bin copy.
Copy-Item (Join-Path $WorkDir "pass1.pdf") (Join-Path $WorkDir "pass1.bin") -Force
python scripts\build_final_report.py --toc-from (Join-Path $WorkDir "pass1.bin")
Render-Pdf $reportHtml $reportPdf

# 3. Screenshot pack PDF
Render-Pdf (Join-Path $root "QuickDeal_PartA_Screenshot_Pack.html") (Join-Path $root "QuickDeal_PartA_Screenshot_Pack.pdf")

}
$reportHtml = Join-Path $root "QuickDeal_PartA_Final_Project_Report.html"
$reportPdf  = Join-Path $root "QuickDeal_PartA_Final_Project_Report.pdf"
foreach ($f in $reportPdf, (Join-Path $root "QuickDeal_PartA_Screenshot_Pack.pdf")) { if (-not (Test-Path $f)) { throw "Missing $f" } }

# 4. Submission folder
$out = Join-Path $root "QuickDeal_Final_Submission"
if (Test-Path $out) { Remove-Item $out -Recurse -Force }
$dirs = "01_Report", "02_Screenshot_Pack", "03_Source_Code", "04_Documentation", "05_Data_CSV", "06_Evidence"
foreach ($d in $dirs) { New-Item -ItemType Directory -Force (Join-Path $out $d) | Out-Null }

Copy-Item $reportPdf, $reportHtml (Join-Path $out "01_Report")
Copy-Item QuickDeal_PartA_Screenshot_Pack.pdf, QuickDeal_PartA_Screenshot_Pack.html (Join-Path $out "02_Screenshot_Pack")

$src = Join-Path $out "03_Source_Code"
Copy-Item force-app, config, scripts -Destination $src -Recurse
foreach ($f in "sfdx-project.json", "package.json", ".forceignore", ".gitignore", "README.md", "eslint.config.js", "jest.config.js", ".prettierrc", ".prettierignore") {
  if (Test-Path $f) { Copy-Item $f $src }
}

$docs = Join-Path $out "04_Documentation"
Copy-Item QUICKDEAL_*.md $docs
Copy-Item evidence\SCREENSHOT_TRACKING_CHECKLIST.csv $docs
Get-ChildItem docs -File -ErrorAction SilentlyContinue | Copy-Item -Destination $docs
git log --format="%h %ad %s" --date=short | Out-File (Join-Path $docs "GIT_HISTORY.txt") -Encoding utf8

Copy-Item data\*.csv (Join-Path $out "05_Data_CSV")
Copy-Item data\import-results (Join-Path $out "05_Data_CSV") -Recurse

Get-ChildItem evidence -Directory | ForEach-Object {
  $dest = Join-Path (Join-Path $out "06_Evidence") $_.Name
  New-Item -ItemType Directory -Force $dest | Out-Null
  Get-ChildItem $_.FullName -File | Where-Object { $_.Extension -in ".png", ".jpg", ".jpeg", ".txt" } | Copy-Item -Destination $dest
}

# Evidence count from the tracker
$tracker = Import-Csv evidence\SCREENSHOT_TRACKING_CHECKLIST.csv
$captured = @($tracker | Where-Object {
  $stem = [IO.Path]::ChangeExtension($_.RelativePath, $null).TrimEnd('.')
  (Test-Path "$stem.png") -or (Test-Path "$stem.jpg") -or (Test-Path "$stem.jpeg")
}).Count
$total = $tracker.Count

# MANIFEST.md
$sb = New-Object System.Text.StringBuilder
[void]$sb.AppendLine("# QuickDeal Part A - Final Submission Manifest")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("Generated: $((Get-Date).ToString('yyyy-MM-dd HH:mm'))  ")
[void]$sb.AppendLine("Git HEAD: $(git rev-parse --short HEAD) on main (local repository, no remote configured)  ")
[void]$sb.AppendLine("Screenshots captured: $captured of $total")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("## Assessment deliverables (Part A)")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("| # | Deliverable | Location | Status |")
[void]$sb.AppendLine("|---|---|---|---|")
$shotStatus = if ($captured -eq $total) { "Complete" } else { "Pending: $captured of $total screenshots captured" }
[void]$sb.AppendLine("| 1 | Screenshot pack (PDF) with captions A1-A12 | 02_Screenshot_Pack/QuickDeal_PartA_Screenshot_Pack.pdf | $shotStatus |")
[void]$sb.AppendLine("| 2 | Git repository link with SFDX project | 03_Source_Code/force-app/main/default | Pending: no remote repository yet; add the link once pushed |")
[void]$sb.AppendLine("| 3 | Four CSV files used for loading | 05_Data_CSV/ | Complete |")
[void]$sb.AppendLine("| 4 | Written items (A1 note, A6 migration note, A9 GraphQL comment, A12 comparison, AI log) | 01_Report (Sections 3, 8, 10, 13) and 04_Documentation/QUICKDEAL_IMPLEMENTATION_GUIDE.md | Complete |")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("## Files")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("| File | Bytes | SHA-256 |")
[void]$sb.AppendLine("|---|---:|---|")
Get-ChildItem $out -Recurse -File | Sort-Object FullName | ForEach-Object {
  $rel = $_.FullName.Substring($out.Length + 1) -replace '\\', '/'
  $hash = (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower()
  [void]$sb.AppendLine("| $rel | $($_.Length) | $($hash.Substring(0,16))... |")
}
[IO.File]::WriteAllText((Join-Path $out "MANIFEST.md"), $sb.ToString(), (New-Object Text.UTF8Encoding($false)))

$zip = Join-Path $root "QuickDeal_Final_Submission.zip"
if (Test-Path $zip) { Remove-Item $zip -Force }
Compress-Archive -Path (Join-Path $out "*") -DestinationPath $zip
Write-Output ("Submission folder: {0} ({1} files) | Zip: {2:N0} bytes | Screenshots {3}/{4}" -f $out, (Get-ChildItem $out -Recurse -File).Count, (Get-Item $zip).Length, $captured, $total)
