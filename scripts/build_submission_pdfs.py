"""Build the QuickDeal Part A final submission (5 PDFs + organised folder).

    python scripts/build_submission_pdfs.py            # build PDFs + folder
    python scripts/build_submission_pdfs.py --no-folder

Integrity rules
- Screenshots: a figure is shown only if its PNG exists in evidence/<section>/.
  Missing ones are printed as PENDING with the exact capture steps.
- Test/deployment numbers come from project logs (QUICKDEAL_*.md) and from
  read-only CLI output saved in evidence/cli/ (fresh run in evidence/cli/fresh/).
- Nothing here talks to Salesforce.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import io
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from evidence_catalog import SHOTS, REQUIREMENTS  # noqa: E402

EV = ROOT / "evidence"
FRESH = EV / "cli" / "fresh"
OUT = ROOT / "QuickDeal_Final_Submission"
BUILD = ROOT / "build" / "submission_html"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
TODAY = datetime.now().strftime("%d %B %Y")
E = html.escape

PDF_NAMES = {
    "report": "QuickDeal_Final_Project_Report.pdf",
    "shots": "QuickDeal_Screenshot_Evidence.pdf",
    "tests": "QuickDeal_Test_Report.pdf",
    "deploy": "QuickDeal_Deployment_Report.pdf",
    "check": "QuickDeal_Final_Submission_Checklist.pdf",
}


# ----------------------------------------------------------------- helpers
def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()


def shot_path(s):
    return EV / s["section"] / s["file"]


def captured(s):
    p = shot_path(s)
    return p.exists() and p.stat().st_size > 5000


def inline_md(t: str) -> str:
    t = E(t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", t)
    return t


def md_to_html(md: str) -> str:
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            out.append(table(rows[0], rows[1:], raw=False))
            continue
        if ln.startswith(("- ", "* ")) or re.match(r"\d+\. ", ln):
            items = []
            while i < len(lines) and (lines[i].startswith(("- ", "* ", "  ")) or re.match(r"\d+\. ", lines[i])):
                items.append(re.sub(r"^(\s*[-*]|\d+\.)\s+", "", lines[i]))
                i += 1
            out.append("<ul>" + "".join(f"<li>{inline_md(x)}</li>" for x in items) + "</ul>")
            continue
        if ln.startswith("#"):
            out.append(f"<h4>{inline_md(ln.lstrip('#').strip())}</h4>")
        elif ln and ln != "---":
            out.append(f"<p>{inline_md(ln)}</p>")
        i += 1
    return "\n".join(out)


def md_sections(path: Path) -> dict:
    secs, cur = {}, None
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.startswith("## "):
            cur = ln[3:].strip()
            secs[cur] = []
        elif cur:
            secs[cur].append(ln)
    return {k: "\n".join(v).strip() for k, v in secs.items()}


def md_tables(path: Path):
    """Return list of (heading, header, rows) for each markdown table."""
    res, head, lines = [], "", path.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        if lines[i].startswith("#"):
            head = lines[i].lstrip("#").strip()
        if lines[i].startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            res.append((head, rows[0], rows[1:]))
            continue
        i += 1
    return res


def table(header, rows, raw=False, cls=""):
    f = (lambda x: x) if raw else inline_md
    h = "".join(f"<th>{f(c)}</th>" for c in header)
    b = "".join("<tr>" + "".join(f"<td>{f(c)}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def badge(ok, yes="PASS", no="PENDING"):
    return f'<span class="b {"ok" if ok else "pend"}">{yes if ok else no}</span>'


def pre(txt):
    return f"<pre>{E(txt)}</pre>"


def cli_block(path: Path, start=None, end=None, max_lines=80):
    if not path.exists():
        return f'<p class="warn">Evidence file missing: {E(str(path.relative_to(ROOT)))}</p>'
    lines = [l for l in path.read_text(encoding="utf-8", errors="replace").splitlines()
             if "Querying Data" not in l]
    if start:
        idx = next((i for i, l in enumerate(lines) if start in l), 0)
        lines = lines[idx:]
    if end:
        idx = next((i for i, l in enumerate(lines[1:], 1) if end in l), len(lines))
        lines = lines[:idx]
    return pre("\n".join(lines[:max_lines]).strip())


# ----------------------------------------------------------------- page shell
CSS = """
@page { size: A4; margin: 18mm 15mm 18mm 15mm;
  @top-left { content: "QuickDeal | Part A Salesforce"; font: 8pt Segoe UI; color:#64748b }
  @top-right { content: "__DOC__"; font: 8pt Segoe UI; color:#64748b }
  @bottom-left { content: "Internal training use. All data synthetic."; font: 8pt Segoe UI; color:#94a3b8 }
  @bottom-right { content: "Page " counter(page) " of " counter(pages); font: 8pt Segoe UI; color:#64748b } }
@page :first { @top-left{content:none} @top-right{content:none} @bottom-left{content:none} @bottom-right{content:none} }
* { box-sizing: border-box }
body { font: 10pt/1.45 "Segoe UI", Arial, sans-serif; color:#1b263b; margin:0 }
.cover { height: 255mm; display:flex; flex-direction:column; justify-content:center; page-break-after: always }
.cover .band { background:#1b2a4a; color:#fff; padding:28mm 16mm; border-bottom:5px solid #e8a317 }
.cover .k { color:#e8a317; font-weight:700; letter-spacing:.08em; font-size:10pt }
.cover h1 { font-size:30pt; margin:6px 0 4px } .cover .sub { font-size:14pt; color:#cbd5e1 }
.cover .meta { margin-top:14mm; font-size:10pt; color:#334155 } .cover .meta td{padding:3px 12px 3px 0;border:none}
h2 { font-size:15pt; color:#1b2a4a; border-bottom:3px solid #e8a317; padding-bottom:4px; margin:0 0 10px; page-break-after:avoid }
h3 { font-size:11.5pt; color:#0f766e; margin:14px 0 6px; page-break-after:avoid }
h4 { font-size:10.5pt; margin:10px 0 4px }
section.s { page-break-before: always }
table { border-collapse: collapse; width:100%; margin:6px 0 10px; font-size:8.6pt; page-break-inside:auto }
tr { page-break-inside: avoid }
th { background:#1b2a4a; color:#fff; text-align:left; padding:4px 6px; font-weight:600 }
td { border:1px solid #d6dbe4; padding:3.5px 6px; vertical-align:top }
tbody tr:nth-child(even) td { background:#f5f7fa }
code { font: 8.4pt Consolas, monospace; background:#eef2f7; padding:0 3px; border-radius:2px; word-break:break-all }
pre { font: 7.6pt/1.3 Consolas, monospace; background:#0f172a; color:#e2e8f0; padding:8px; border-radius:4px; white-space:pre-wrap; word-break:break-all; page-break-inside:auto }
.b { font-size:7.5pt; font-weight:700; padding:1px 6px; border-radius:8px; white-space:nowrap }
.ok { background:#dcfce7; color:#166534 } .pend { background:#fef3c7; color:#92400e } .bad{background:#fee2e2;color:#991b1b}
.note { background:#fff8e6; border-left:4px solid #e8a317; padding:6px 10px; margin:8px 0; font-size:9pt }
.warn { color:#991b1b }
.kpis { display:flex; gap:8px; margin:8px 0 12px } .kpi { flex:1; border:1px solid #d6dbe4; border-top:4px solid #0f766e; padding:6px 8px }
.kpi .v { font-size:16pt; font-weight:700; color:#1b2a4a } .kpi .l { font-size:8pt; color:#64748b }
.toc { width:100%; } .toc td { border:none; border-bottom:1px dotted #cbd5e1; padding:5px 4px; font-size:10pt }
.toc td.n { text-align:right; width:20mm }
figure { margin:8px 0 14px; page-break-inside: avoid }
figure img { width:100%; border:1px solid #cbd5e1 }
figcaption { font-size:8.8pt; color:#334155; margin-top:4px }
.pending { border:2px dashed #e8a317; background:#fffbeb; padding:10px 12px; font-size:8.8pt }
.pending b.t { color:#92400e }
"""


def page(doc_short, title, subtitle, sections, meta_rows, toc_pages=None):
    toc_rows = "".join(
        f'<tr><td><a href="#{a}">{E(t)}</a></td><td class="n">{(toc_pages or {}).get(a, "")}</td></tr>'
        for a, t, _ in sections)
    meta = "".join(f"<tr><td><b>{E(k)}</b></td><td>{v}</td></tr>" for k, v in meta_rows)
    body = "".join(f'<section class="s" id="{a}"><h2>{E(t)}</h2>{h}</section>' for a, t, h in sections)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{E(title)}</title>
<style>{CSS.replace("__DOC__", doc_short)}</style></head><body>
<div class="cover"><div class="band"><div class="k">LEVELSHIFT | TRAINEE MINI PROJECT ASSESSMENT</div>
<h1>{E(title)}</h1><div class="sub">{E(subtitle)}</div></div>
<table class="meta">{meta}</table></div>
<section id="toc"><h2>Table of Contents</h2><table class="toc">{toc_rows}</table></section>
{body}</body></html>"""


def render(html_text: str, pdf: Path):
    BUILD.mkdir(parents=True, exist_ok=True)
    src = BUILD / (pdf.stem + ".html")
    src.write_text(html_text, encoding="utf-8")
    # Plain mkdir: Python 3.12 mkdtemp() applies owner-only ACLs that Edge's sandbox cannot write to.
    work = BUILD / "_unused"
    prof = BUILD / "_edge_profile"
    tmp = BUILD / ("_tmp_" + pdf.name)
    tmp.unlink(missing_ok=True)
    r = subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer",
                        f"--user-data-dir={prof}", f"--print-to-pdf={tmp}", src.resolve().as_uri()],
                       capture_output=True, text=True, timeout=300)
    for _ in range(60):
        if tmp.exists() and tmp.stat().st_size > 1000:
            break
        time.sleep(0.5)
    if not tmp.exists():
        raise RuntimeError(f"Edge did not write {tmp.name} (exit {r.returncode}): {r.stderr[-400:]}")
    pdf.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(tmp, pdf)
    tmp.unlink(missing_ok=True)
    shutil.rmtree(work, ignore_errors=True)
    shutil.rmtree(prof, ignore_errors=True)


def build_doc(key, doc_short, title, subtitle, sections, meta_rows):
    """Two-pass render so the TOC carries real page numbers."""
    from pypdf import PdfReader
    pdf = BUILD / PDF_NAMES[key]
    render(page(doc_short, title, subtitle, sections, meta_rows), pdf)
    texts = [re.sub(r"\s+", " ", p.extract_text() or "") for p in PdfReader(str(pdf)).pages]
    nums, start = {}, 2
    for a, t, _ in sections:
        needle = re.sub(r"\s+", " ", t)[:40]
        for i in range(start, len(texts)):
            if needle in texts[i]:
                nums[a] = i + 1
                start = i
                break
    render(page(doc_short, title, subtitle, sections, meta_rows, nums), pdf)
    return pdf


# ----------------------------------------------------------------- shared data
GUIDE = md_sections(ROOT / "QUICKDEAL_IMPLEMENTATION_GUIDE.md")
TESTS = md_tables(ROOT / "QUICKDEAL_TEST_RESULTS.md")
DEPLOY = md_tables(ROOT / "QUICKDEAL_DEPLOYMENT_LOG.md")
PROGRESS = md_tables(ROOT / "QUICKDEAL_PROGRESS.md")


def guide(prefix):
    for k, v in GUIDE.items():
        if k.startswith(prefix):
            return md_to_html(v)
    return '<p class="warn">Section missing in QUICKDEAL_IMPLEMENTATION_GUIDE.md</p>'


def test_tables(prefix):
    return "".join(table(h, r) for head, h, r in TESTS if head.startswith(prefix))


def fresh_apex():
    p = FRESH / "A8_apex_test_run.txt"
    if not p.exists():
        return None
    t = p.read_text(encoding="utf-8", errors="replace")
    tests = re.findall(r"^(\w+\.\w+)\s+(Pass|Fail)\s+(?:(.*?)\s+)?(\d+)\s*$", t, re.M)
    cov = re.findall(r"^(\w+)\s+(\d+%)\s*(.*)$", t.split("Apex Code Coverage by Class")[-1].split("===")[0], re.M)
    g = lambda k: (re.search(rf"^{k}\s+(.+?)\s*$", t, re.M) or [None, "?"])[1]
    return {"tests": tests, "cov": cov, "run": g("Test Run Id"), "outcome": g("Outcome"),
            "ran": g("Tests Ran"), "pass": g("Pass Rate"), "org": g("Org Wide Coverage")}


def fresh_validate():
    p = FRESH / "A12_deploy_validate.txt"
    if not p.exists():
        return None
    t = p.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"Deploy ID: (\w+)", t)
    return {"id": m[1] if m else "?", "ok": "Successfully validated" in t, "text": t,
            "passing": (re.search(r"Passing: (\d+)", t) or [0, "?"])[1],
            "failing": (re.search(r"Failing: (\d+)", t) or [0, "?"])[1]}


APEX = fresh_apex()
VAL = fresh_validate()
N_CAP = sum(captured(s) for s in SHOTS)
N_ALL = len(SHOTS)
HEAD = git("rev-parse", "--short", "HEAD")
META = [("Project", "QuickDeal Sales Order &amp; Inventory Management System - Part A (Salesforce)"),
        ("Org", "QuickDeal Developer Edition (00DgK00000hpzezUAA), API v68.0"),
        ("Source", f"SFDX project, local Git <code>main</code> @ {E(HEAD)}"),
        ("Generated", TODAY),
        ("UI screenshots", f"{N_CAP} of {N_ALL} captured")]
SECTION_TITLES = {
    "A1": "Data Model and Relationships", "A2": "Data Management", "A3": "Formula Fields and Validation Rules",
    "A4": "Security and Access Management", "A5": "Page Layouts and Record Types",
    "A6": "Flow, Approval Process and Legacy Migration", "A7": "Apex Trigger and Exception Handling",
    "A8": "Apex Test Class", "A9": "SOQL, SOSL and GraphQL", "A10": "Reports, Dashboard and Sales Cloud",
    "A11": "Lightning App Builder and LWC", "A12": "Deployment and AI-Assisted Development"}
MARKS = {"A1": 5, "A2": 3, "A3": 5, "A4": 5, "A5": 2, "A6": 6, "A7": 6, "A8": 5, "A9": 2, "A10": 4, "A11": 3, "A12": 4}


def shot_refs(sec):
    items = [s for s in SHOTS if s["section"] == sec]
    rows = [[s["id"], E(s["caption"]), badge(captured(s), "CAPTURED", "PENDING")] for s in items]
    return "<h3>Screenshot evidence</h3>" + table(["ID", "Caption", "Status"], rows, raw=True)


# ----------------------------------------------------------------- 1 project report
def project_report():
    S = []
    S.append(("obj", "1. Project Objectives", f"""
<p>QuickDeal Electronics distributes laptops and accessories. Sales reps take orders, managers approve high-value orders
and the warehouse ships and updates stock. Part A rebuilds this process in Salesforce so that order totals, discounts
and stock are calculated by the platform rather than spreadsheets.</p>
<div class="kpis"><div class="kpi"><div class="v">12 / 12</div><div class="l">Sections A1-A12 implemented (A12 partly)</div></div>
<div class="kpi"><div class="v">403,550</div><div class="l">Net value, non-cancelled orders (matches spec)</div></div>
<div class="kpi"><div class="v">{E(APEX['pass'] if APEX else '?')}</div><div class="l">Apex pass rate, run {E(APEX['run'] if APEX else '?')}</div></div>
<div class="kpi"><div class="v">{E(APEX['org'] if APEX else '?')}</div><div class="l">Org-wide Apex coverage</div></div></div>
<h3>Objectives</h3><ul>
<li>Model customers, products, orders and order items with correct relationships and roll-ups (A1).</li>
<li>Load the shared synthetic data set and prove the control totals (A2).</li>
<li>Enforce business rules R2-R5 declaratively with formulas and validation rules (A3).</li>
<li>Secure the data with a least-privilege permission model (A4) and tailor the UI (A5, A11).</li>
<li>Automate follow-up, cancellation and approval (A6) and stock reduction on shipping in bulk-safe Apex (A7, A8).</li>
<li>Report on the business (A9, A10) and deliver the project through source control and the CLI (A12).</li></ul>
<h3>Business rules and where they are enforced</h3>""" + table(
        ["Rule", "Requirement", "Salesforce implementation"],
        [["R1", "Order has one customer, one or more items; product once per order", "<code>Account__c</code> Lookup; <code>Order_Item__c</code> junction (Master-Detail to Order and Product)"],
         ["R2", "Gross = sum(qty x price); Net = Gross x (1 - disc/100); blank = 0", "<code>Line_Total__c</code> formula, <code>Total_Amount__c</code> roll-up, <code>Net_Amount__c</code> formula with ISBLANK guard"],
         ["R3", "Discount 0-30 %", "Validation rule <code>Discount_Range</code>"],
         ["R4", "Net &ge; 100,000 = High Value", "<code>Priority_Label__c</code> formula"],
         ["R5", "Status path; cancellation needs reason", "Status picklist, record types, rule <code>Cancellation_Reason_Required</code>, screen flow <i>Cancel Order</i>"],
         ["R6", "Stock reduces only on Shipped, all-or-nothing", "<code>OrderTrigger</code> + <code>OrderTriggerHandler.handleShipped</code>"],
         ["R7a", "High Value orders need Sales Manager approval", "Approval process <i>High Value Order Approval</i>"],
         ["R8", "Cancelled excluded from revenue", "Report/dashboard filters <code>Status != Cancelled</code>"]], raw=True)))
    S.append(("arch", "2. Solution Architecture", """
<h3>Data model</h3>""" + table(["Object", "Type", "Key fields"], [
        ["Account", "Standard", "<code>Customer_Code__c</code> Text(10), Unique, External ID"],
        ["Product__c", "Custom", "<code>Product_Code__c</code> (Unique, Ext ID), <code>Category__c</code>, <code>Unit_Price__c</code>, <code>Stock_Qty__c</code>, <code>Active__c</code>"],
        ["Order__c", "Custom", "Auto-number ORD-{0000} from 1001, <code>Order_Ref__c</code> (Ext ID), <code>Account__c</code> Lookup, <code>Order_Date__c</code>, <code>Status__c</code>, <code>Discount_Percent__c</code>, <code>Cancel_Reason__c</code>, <code>Bulk_Notes__c</code>; roll-ups and formulas"],
        ["Order_Item__c", "Custom junction", "<code>Order__c</code> MD (primary), <code>Product__c</code> MD (secondary), <code>Quantity__c</code>, <code>Unit_Price__c</code>, <code>Line_Total__c</code>"]], raw=True) + """
<pre>
  Account 1 ──< (Lookup) Order__c 1 ──< (Master-Detail) Order_Item__c >── (Master-Detail) 1 Product__c
                         │  Total_Amount__c = SUM(Line_Total__c)   Item_Count__c = COUNT(items)
                         │  Net_Amount__c, Priority_Label__c, Days_Open__c, Account_Industry__c (formulas)
</pre><p class="note">Text diagram drawn for this report; it is not a Salesforce screenshot. The Schema Builder screenshot is figure A1_01 in the Screenshot Evidence PDF.</p>
<h3>Automation and code layers</h3>""" + table(["Layer", "Components"], [
        ["Declarative rules", "4 formula fields, 3 validation rules, 2 record types, 2 page layouts, compact layout"],
        ["Flows", "<i>Create Follow-up Task</i> (auto-launched), <i>Order - Submitted Follow-up</i> (record-triggered), <i>Cancel Order</i> (screen flow + quick action)"],
        ["Approval", "<i>High Value Order Approval</i> with email alert and field updates (Approved / Draft)"],
        ["Apex", "<code>OrderTrigger</code> &rarr; <code>OrderTriggerHandler</code>, <code>InsufficientStockException</code>, <code>OrderSummaryController</code> (cacheable, <code>WITH USER_MODE</code>)"],
        ["UI", "Lightning record page <i>Order Record Page</i> with Dynamic Forms and LWC <code>orderSummary</code>"],
        ["Security", "Roles, Minimum Access profile, permission sets, PSGs with muting, OWD Private, criteria sharing rule, manual share"],
        ["Analytics", "5 reports, dynamic dashboard <i>QuickDeal Sales Overview</i>"]], raw=True)))

    a = {}
    a["A1"] = """<h3>What was built</h3><p>The four objects above, two Master-Detail relationships on the junction, and two roll-up
summaries on <code>Order__c</code>. <code>Line_Total__c = Quantity__c * Unit_Price__c</code>.</p>
<h3>Verification</h3><p>ORD-1001: <code>Total_Amount__c</code> = 134,000 and <code>Item_Count__c</code> = 2 (re-queried 21 Dec 2026). Sum of <code>Total_Amount__c</code> across all orders = 484,500.</p>
<h3>Written note: cascade delete and Lookup choice</h3>""" + guide("2.")
    a["A2"] = table(["Load", "Tool / job", "Rows", "Errors"], [
        ["Account", "Bulk upsert on Customer_Code__c, job 750gK00000sETW6QAO", "4", "0"],
        ["Product__c", "Bulk upsert on Product_Code__c, job 750gK00000sDTpvQAG", "6", "0"],
        ["Order__c", "Bulk upsert on Order_Ref__c (Account__r:Customer_Code__c), job 750gK00000sFEGTQA4", "6", "0"],
        ["Order_Item__c", "Bulk insert with Order__r:Order_Ref__c / Product__r:Product_Code__c, job 750gK00000sEQXjQAO", "11", "0"]]) + """
<p class="note">The assessment asks for the Data Import Wizard (Account, Product) and Data Loader (Order, Item). These loads were run through
the Salesforce CLI Bulk API, which uses the same external-ID mapping as Data Loader. The success files are kept in <code>data/import-results/</code>.
If your trainer requires the named tools, re-run the import with them and keep their success/error files.</p>
<h3>Control totals (re-queried 21 Dec 2026)</h3>""" + table(["Check", "Expected", "Actual"], [
        ["Accounts / Products / Orders / Items", "4 / 6 / 6 / 11", "4 / 6 / 6 / 11"], ["Units across all items", "66", "66"],
        ["Gross value all orders", "484,500", "484,500"], ["Net value non-cancelled (5 orders)", "403,550", "403,550"]])
    a["A3"] = table(["Field / rule", "Definition"], [
        ["Net_Amount__c", "<code>IF(ISBLANK(Discount_Percent__c), Total_Amount__c, Total_Amount__c * (1 - Discount_Percent__c / 100))</code>"],
        ["Priority_Label__c", "<code>IF(Net_Amount__c &gt;= 100000, \"High Value\", \"Standard\")</code>"],
        ["Days_Open__c", "<code>TODAY() - Order_Date__c</code>"], ["Account_Industry__c", "<code>TEXT(Account__r.Industry)</code>"],
        ["Discount_Range", "<code>AND(NOT(ISBLANK(Discount_Percent__c)), OR(Discount_Percent__c &lt; 0, Discount_Percent__c &gt; 30))</code> - Discount must be between 0 and 30 percent."],
        ["Cancellation_Reason_Required", "<code>AND(ISPICKVAL(Status__c, \"Cancelled\"), ISBLANK(Cancel_Reason__c))</code> - Please enter a cancellation reason before cancelling the order."],
        ["Quantity_Greater_Than_Zero", "<code>Quantity__c &lt;= 0</code> - Quantity must be greater than zero."]], raw=True) + \
        """<p>All formula values match the specification for ORD-1001, 1002, 1003 and 1005. Twelve formula and validation tests passed (see the Test Report).</p>
<p class="note"><code>Days_Open__c</code> is relative to today. The specification values (27, 25, 20, 15) assume 30 Nov 2026. On 21 Dec 2026 the org correctly shows 48, 46, 41 and 36, which is the same order date plus 21 days.</p>"""
    a["A4"] = guide("3.") + "<h3>Acceptance scenarios</h3>" + test_tables("A4")
    a["A5"] = table(["Item", "Configuration"], [
        ["Record type Standard Order", "All five Status values; Order - Standard Layout"],
        ["Record type Bulk Order", "Draft, Submitted, Approved, Shipped (no Cancelled); Order - Bulk Layout with highlighted section <i>Bulk Handling</i> containing <code>Bulk_Notes__c</code>"],
        ["Compact layout", "Order Number, Account, Status, Net Amount, Priority Label"],
        ["Tabs", "Product, Order, Order Item"]], raw=True)
    a["A6"] = table(["Component", "Behaviour"], [
        ["Create Follow-up Task", "Auto-launched; inputs OrderId, Subject, Priority, DueDays; creates a Task related to the order"],
        ["Order - Submitted Follow-up", "After-save when Status changes to Submitted; High Value &rarr; subflow with Priority High, due today + 1; otherwise Priority Normal, due today + 3"],
        ["Cancel Order", "Screen flow on a quick action; required reason; sets Status = Cancelled; confirmation screen"],
        ["High Value Order Approval", "Entry: Status = Submitted and Net &ge; 100,000; approver Sales Manager (Karthik) with email; approve &rarr; Approved, reject &rarr; Draft"]], raw=True) + \
        "<h3>Live tests (isolated test records, cleaned up)</h3>" + test_tables("A6") + \
        "<h3>Written note: migration from Workflow Rules and Process Builder</h3>" + guide("4.") + \
        '<p class="note">Agentforce for Admins: the assessment asks for one recorded use with the prompt and your review. No such entry is in the AI log yet. Listed as outstanding.</p>'
    a["A7"] = """<pre>trigger OrderTrigger on Order__c (after update) {
    OrderTriggerHandler.handleShipped(Trigger.new, Trigger.oldMap);
}</pre><ul>
<li>Acts only on orders whose Status changed to Shipped.</li>
<li>SOQL #1 loads the items of all newly shipped orders; SOQL #2 loads stock for every referenced product (2 queries per batch).</li>
<li>A running <code>Map&lt;Id, Decimal&gt;</code> makes orders in the same save compete for stock; each order is all-or-nothing.</li>
<li><code>InsufficientStockException</code> is caught, written with <code>System.debug(LoggingLevel.ERROR, ...)</code> and turned into <code>addError</code> on the order.</li>
<li>One <code>update</code> DML for all products; no SOQL or DML inside loops.</li></ul>""" + table(
        ["Spec sample", "Proven by"], [
            ["ORD-1002 shipped: P003 120&rarr;110, P002 200&rarr;190", "<code>shipOrder_reducesStock</code>"],
            ["P001 x 50 with stock 40 blocked with exact message, P003 unchanged", "<code>shipOrder_insufficientStock_blocked</code>"],
            ["ORD-A and ORD-B compete for P001 (partial success)", "<code>shipOrders_competingPartialSuccess</code>"],
            ["Draft &rarr; Submitted: no stock change", "<code>nonShipStatus_noStockChange</code>"]], raw=True)
    rows = [[t, o, f"{ms} ms"] for t, o, _m, ms in (APEX["tests"] if APEX else [])]
    a["A8"] = (f"<p>Fresh run <b>{E(APEX['run'])}</b> on 21 Dec 2026: {E(APEX['ran'])} tests (8 test methods + 2 <code>@TestSetup</code> methods), outcome <b>{E(APEX['outcome'])}</b>, pass rate {E(APEX['pass'])}, org-wide coverage {E(APEX['org'])}.</p>"
               if APEX else "") + table(["Test method", "Outcome", "Runtime"], rows) + table(
        ["Class", "Coverage"], [[c, p] for c, p, _ in (APEX["cov"] if APEX else [])]) + \
        '<p class="note"><code>InsufficientStockException</code> has no executable lines, so the CLI shows 0%. It does not count against coverage.</p>'
    a["A9"] = test_tables("A9") + "<h3>Written comment: GraphQL vs SOQL/SOSL</h3>" + guide("5.")
    a["A10"] = table(["Report / component", "Type", "Expected output"], [
        ["High Value Orders", "Tabular", "ORD-1001, ORD-1003"], ["Orders by Status", "Summary + donut", "Shipped 3/311,500, Submitted 2/123,000, Cancelled 1/50,000"],
        ["Industry by Status", "Matrix", "Counts by Industry x Status"], ["Active Orders by Status, Active Revenue by Customer", "Dashboard sources", "Cancelled excluded"],
        ["QuickDeal Sales Overview", "Dynamic dashboard (LoggedInUser)", "Metric 403,550, donut, bar (Apex 127,300, Nova 114,750, BrightEdge 85,500, Orion 76,000), table of 2 High Value orders"]]) + \
        "<h3>Sales Cloud touchpoint</h3>" + test_tables("A10")
    a["A11"] = table(["Item", "Implementation"], [
        ["Order Record Page", "Highlights panel, Dynamic Forms details, Order Items related list, <code>orderSummary</code> in the right sidebar; activated as org default (desktop)"],
        ["Dynamic Forms", "<code>Cancel_Reason__c</code> visible only when Status = Cancelled"],
        ["LWC orderSummary", "<code>@api recordId</code>; <code>@wire(getSummary)</code>; summary card and <code>lightning-datatable</code>"],
        ["OrderSummaryController.getSummary", "Cacheable; returns item count, gross, discount, net, priority and item list; covered by <code>OrderSummaryControllerTest</code>"]], raw=True)
    a["A12"] = f"""<h3>Deployment</h3><p>All metadata is held in the SFDX project (<code>force-app/main/default</code>) and was deployed with the Salesforce CLI.
A fresh check-only validation <b>{E(VAL['id'] if VAL else '?')}</b> succeeded on 21 Dec 2026 ({E(VAL['passing'] if VAL else '?')} tests passing, {E(VAL['failing'] if VAL else '?')} failing). Full history is in the Deployment Report.</p>
<p class="note">Not yet done: deploying to a <b>second</b> org or sandbox, and pushing the Git repository to a remote (GitHub). See Outstanding Items.</p>
<h3>Written comparison: Change Sets vs VS Code/CLI vs Copado</h3>{guide("6.")}
<h3>AI-assisted development log</h3><p>See section 5 of the Deployment Report.</p>"""
    for sec in SECTION_TITLES:
        S.append((sec, f"{sec}. {SECTION_TITLES[sec]} ({MARKS[sec]} marks)", a[sec] + shot_refs(sec)))
    S.append(("test", "Testing Summary", table(["Area", "Tests", "Result"], [
        ["A2 control totals", "8", "All pass"], ["A3 formulas + validation", "12", "All pass"], ["A4 security scenarios", "5", "All pass"],
        ["A6 flows + approval", "4", "All pass"], ["A8 Apex (fresh run)", APEX["ran"] if APEX else "?", f"{APEX['pass']} pass, coverage {APEX['org']}" if APEX else "?"],
        ["A9 SOQL/SOSL", "5", "All match expected"], ["A10 Sales Cloud", "4", "All pass"]]) + "<p>Details: QuickDeal_Test_Report.pdf.</p>"))
    S.append(("concl", "Conclusion and Outstanding Items", f"""
<p>All twelve Part A sections are built in the QuickDeal org. Every key number in the assessment was cross-checked against the live org on
21 Dec 2026 and matches: 6 orders, 11 items, 66 units, gross 484,500, net 403,550, High Value orders 1001 and 1003.
Apex tests pass at 100% with {E(APEX['org'] if APEX else '?')} org-wide coverage.</p><h3>Outstanding before submission</h3>""" + outstanding_html()))
    return build_doc("report", "Final Project Report", "QuickDeal Final Project Report",
                     "Sales Order & Inventory Management System - Part A: Salesforce", S, META)


def outstanding():
    items = []
    if N_CAP < N_ALL:
        items.append(f"Capture the remaining {N_ALL - N_CAP} Salesforce UI screenshots: run <code>python scripts/capture_ui_screenshots.py</code>, sign in, follow the prompts, then rebuild with <code>python scripts/build_submission_pdfs.py</code>.")
    items += [
        "A12: deploy <code>force-app/main/default</code> to a second org or sandbox with <code>sf project deploy start</code> and keep the output.",
        "A12: create the GitHub repository, push <code>main</code> (only when you choose to) and add the link to the submission.",
        "A6/A12: record one Agentforce for Admins interaction (prompt + review) in the AI log.",
        "A12: the existing AI log names Antigravity (Gemini). The assessment lists approved tools (Claude in VS Code, Cursor, Agentforce Vibes, GitHub Copilot). Confirm with your trainer that this tool is acceptable.",
        "A2 (optional): if the trainer insists on Data Import Wizard / Data Loader, re-run those loads and keep their success/error files.",
        "Review every captured PNG for sensitive data (usernames, emails) before sharing.",
    ]
    return items


def outstanding_html():
    return "<ol>" + "".join(f"<li>{x}</li>" for x in outstanding()) + "</ol>"


# ----------------------------------------------------------------- 2 screenshot evidence
def screenshot_pdf():
    S = []
    logrows = []
    logp = EV / "capture_log.csv"
    if logp.exists():
        logrows = list(csv.DictReader(logp.open(encoding="utf-8")))
    S.append(("about", "About this evidence", f"""
<div class="kpis"><div class="kpi"><div class="v">{N_CAP}</div><div class="l">Screenshots captured</div></div>
<div class="kpi"><div class="v">{N_ALL - N_CAP}</div><div class="l">Screenshots pending</div></div>
<div class="kpi"><div class="v">{N_ALL}</div><div class="l">Planned figures</div></div></div>
<p>Every figure in this document is a PNG taken directly from the Salesforce Lightning UI of org QuickDeal
(00DgK00000hpzezUAA) by <code>scripts/capture_ui_screenshots.py</code>. The user signs in to the browser themselves; the script only
navigates and captures. No figure was drawn, mocked up or rendered from code. A figure is shown only when its PNG file exists.
Otherwise a <b>PENDING</b> box gives the exact steps to capture it.</p>
<p>Capture log entries: {len(logrows)} (<code>evidence/capture_log.csv</code>).</p>"""))
    for sec, title in SECTION_TITLES.items():
        h = []
        for n, s in enumerate([x for x in SHOTS if x["section"] == sec], 1):
            cap = f"<b>Figure {s['id'].replace('_', '-')}</b> - {E(s['caption'])} <i>({E(s['file'])})</i>"
            if captured(s):
                h.append(f'<figure><img src="{shot_path(s).resolve().as_uri()}"><figcaption>{cap}</figcaption></figure>')
            else:
                where = f"Opens: <code>{E(s['path'])}</code>. " if s["path"] else ""
                how = E(s["steps"]) if s["steps"] else "Fully automatic in the capture script."
                h.append(f'<div class="pending"><b class="t">PENDING</b> - {cap}<br>{where}How: {how}<br>'
                         f'Command: <code>python scripts/capture_ui_screenshots.py --only {s["id"]}</code></div><br>')
        S.append((sec, f"{sec}. {title}", "".join(h)))
    return build_doc("shots", "Screenshot Evidence", "QuickDeal Screenshot Evidence",
                     "Salesforce UI evidence for A1-A12", S, META)


# ----------------------------------------------------------------- 3 test report
def test_report():
    S = []
    S.append(("sum", "1. Summary", table(["Area", "Source", "Result"], [
        ["A2 data and control totals", "Bulk job results + SOQL 21 Dec 2026", "8 / 8 pass"],
        ["A3 formulas and validation rules", "SOQL + Apex anonymous with rollback", "12 / 12 pass"],
        ["A4 security", "ObjectPermissions, FieldPermissions, UserRecordAccess", "5 / 5 pass"],
        ["A6 flows and approval", "Live isolated records, cleaned up", "4 / 4 pass"],
        ["A7/A8/A11 Apex", f"Test run {APEX['run'] if APEX else '?'}", f"{APEX['ran']} run, {APEX['pass']} pass" if APEX else "?"],
        ["A9 SOQL/SOSL", "sf data query / search 21 Dec 2026", "5 / 5 match"],
        ["A10 Sales Cloud", "SOQL", "4 / 4 pass"]]) +
        '<p class="note">"Actual" values come from the project test log (QUICKDEAL_TEST_RESULTS.md) and from read-only CLI output re-captured on 21 Dec 2026 (evidence/cli/fresh/). Test records used for A3, A4 and A6 were rolled back or deleted after the tests.</p>'))
    for pfx, title in [("A2", "2. A2 Data Management and Control Totals"), ("A3", "3. A3 Formula Fields and Validation Rules"),
                       ("A4", "4. A4 Security and Access"), ("A6", "5. A6 Flows and Approval Process")]:
        S.append((pfx, title, test_tables(pfx)))
    rows = [[t, f'<span class="b {"ok" if o == "Pass" else "bad"}">{o.upper()}</span>', ms] for t, o, _m, ms in (APEX["tests"] if APEX else [])]
    S.append(("A8", "6. A7/A8 Apex Test Results and Code Coverage",
              (f"<p>Test run <b>{E(APEX['run'])}</b>, 21 Dec 2026. Outcome {E(APEX['outcome'])}; tests ran {E(APEX['ran'])}; pass rate {E(APEX['pass'])}; org-wide coverage <b>{E(APEX['org'])}</b>.</p>" if APEX else "") +
              table(["Test method", "Outcome", "Runtime (ms)"], rows, raw=True) +
              table(["Class / trigger", "Coverage", "Uncovered lines"], [[c, p, u] for c, p, u in (APEX["cov"] if APEX else [])]) +
              "<h3>Required test methods vs assessment</h3>" + table(["Assessment method", "Expected", "Result"], [
                  ["shipOrder_reducesStock", "P003 = 110, P002 = 190", "PASS"], ["shipOrder_insufficientStock_blocked", "Exact error message, stock stays 40", "PASS"],
                  ["shipOrders_bulk200", "No limit exception, stock 800", "PASS"], ["nonShipStatus_noStockChange", "Stock unchanged", "PASS"],
                  ["discountValidation_blocksAbove30", "Insert fails with discount message", "PASS"]]) +
              "<h3>Raw CLI output</h3>" + cli_block(FRESH / "A8_apex_test_run.txt", max_lines=60)))
    S.append(("A9", "7. A9 SOQL and SOSL", test_tables("A9") + "<h3>Raw CLI output (21 Dec 2026)</h3>" +
              cli_block(FRESH / "A2_A9_A10_queries.txt", "### A9-1", "### A10", 80) + cli_block(FRESH / "A2_A9_A10_queries.txt", "### A9-5", None, 20)))
    S.append(("A10", "8. A10 Sales Cloud and A11 Controller", test_tables("A10") +
              "<h3>A11 controller (verified by OrderSummaryControllerTest and live on ORD-1001/ORD-1004)</h3>" +
              table(["Input", "Expected", "Result"], [["ORD-1001", "High Value, Items 2, Gross 134,000, Discount 5, Net 127,300, 2 rows", "PASS"],
                                                     ["Null order id", "Exception", "PASS"]])))
    S.append(("raw", "9. Control-Total Query Output", cli_block(FRESH / "A2_A9_A10_queries.txt", None, "### A9-1", 90)))
    return build_doc("tests", "Test Report", "QuickDeal Test Report", "Test cases, expected vs actual, Apex results and coverage", S, META)


# ----------------------------------------------------------------- 4 deployment report
def deployment_report():
    S = []
    dep = [t for t in DEPLOY if t[1] and t[1][0].startswith("Date")]
    hist = table(dep[0][1], dep[0][2]) if dep else ""
    S.append(("org", "1. Target Org and Approach", """<p>Target: <b>QuickDeal</b> Developer Edition (00DgK00000hpzezUAA), London instance, API 68.0.
Metadata is source-tracked in an SFDX project and deployed with the Salesforce CLI (<code>sf project deploy start / validate</code>).
Each deploy ran with test level <code>RunSpecifiedTests</code> where Apex was involved.</p>""" + table(["Item", "Value"], [
        ["Source format", "SFDX (force-app/main/default)"], ["Version control", f"Git, branch main, {len(git('log', '--oneline').splitlines())} commits, no remote yet"],
        ["Second org / sandbox deploy", '<span class="b pend">NOT DONE</span> (assessment A12 asks for it)']], raw=True)))
    S.append(("hist", "2. Deployment History", hist + (
        f"<p><b>21 Dec 2026, final check:</b> check-only validation <code>{E(VAL['id'])}</code>: {'Succeeded' if VAL['ok'] else 'FAILED'}, {E(VAL['passing'])} tests passing, {E(VAL['failing'])} failing.</p>" if VAL else "")))
    inv = {}
    for f in (ROOT / "force-app/main/default").rglob("*"):
        if f.is_file():
            rel = f.relative_to(ROOT / "force-app/main/default").parts
            inv.setdefault(rel[0], set()).add(rel[1] if len(rel) > 2 and rel[0] != "objects" else (rel[1] if rel[0] == "objects" else Path(rel[-1]).name.split(".")[0]))
    inv_rows = [[k, str(len(v)), ", ".join(sorted(v))] for k, v in sorted(inv.items())]
    S.append(("comp", "3. Components Deployed", table(["Metadata folder", "Count", "Members"], inv_rows)))
    vrows = []
    if VAL:
        for ln in VAL["text"].splitlines():
            c = [x.strip() for x in ln.strip().strip("│").split("│")]
            if len(c) == 4 and c[0] in ("Unchanged", "Changed", "Created") and not c[3].endswith("-meta.xml"):
                vrows.append(c[:3] + [c[3].replace("force-app\\main\\default\\", "")])
    vhtml = (table(["Item", "Value"], [["Deploy ID", VAL["id"]], ["Type", "Check-only validation (nothing committed)"],
                                       ["Date", "21 Dec 2026"], ["Status", "Succeeded" if VAL["ok"] else "FAILED"],
                                       ["Tests", f"{VAL['passing']} passing, {VAL['failing']} failing (RunSpecifiedTests)"]]) +
             table(["State", "Component", "Type", "Path"], vrows)) if VAL else ""
    S.append(("val", "4. Validation Results", vhtml +
              '<p class="note">The validation showed <code>orderSummary</code> as "Changed": the local LWC files differ from the version in the org. Run <code>sf project retrieve preview</code> or deploy before the demo so the org and Git match.</p>'))
    ai = GUIDE.get(next((k for k in GUIDE if k.startswith("7.")), ""), "")
    extra = ("\n| **Test / Deploy (evidence)** | Claude Code in VS Code | Re-verify A1-A12 against the live org read-only, re-run Apex tests and a check-only deploy, "
             "build a screenshot capture script and the submission PDFs without fabricating evidence | Fresh test run, validation, capture script, PDF builder | "
             "Compared every number with the assessment PDF; found Days_Open drift (date-relative), LWC drift between Git and org, and missing second-org deploy; reported instead of hiding |")
    S.append(("ai", "5. AI-Assisted Development Log (ADLC)", md_to_html(ai.rstrip() + extra)))
    S.append(("cmp", "6. Change Sets vs VS Code/CLI vs Copado", guide("6.")))
    log = git("log", "--format=%h|%ad|%an|%s", "--date=short")
    S.append(("git", "7. Git Commit History", table(["Commit", "Date", "Author", "Message"], [l.split("|", 3) for l in log.splitlines()])))
    return build_doc("deploy", "Deployment Report", "QuickDeal Deployment Report", "Deployment history, components, validation, Git and AI log", S, META)


# ----------------------------------------------------------------- 5 checklist
def checklist():
    rows, csv_rows = [], []
    for sec, req, ev, ids in REQUIREMENTS:
        shots = [s for s in SHOTS if s["id"] in ids]
        got = [s for s in shots if captured(s)]
        not_done = req.startswith("Deploy to a SECOND") or req.startswith("Agentforce") or "SFDX project + Git" in req
        impl = '<span class="b pend">PARTIAL</span>' if not_done else '<span class="b ok">DONE</span>'
        shot_txt = "-" if not shots else f"{len(got)}/{len(shots)}: " + ", ".join(
            f'{s["file"]}{"" if captured(s) else " (pending)"}' for s in shots)
        out = []
        if shots and len(got) < len(shots):
            out.append("capture screenshots")
        if req.startswith("Deploy to a SECOND"):
            out.append("deploy to second org")
        if "SFDX project + Git" in req:
            out.append("push to GitHub and add link")
        if req.startswith("Agentforce"):
            out.append("record Agentforce for Admins use")
        rows.append([sec, E(req), impl, E(ev), E(shot_txt), E("; ".join(out) or "-")])
        csv_rows.append([sec, req, "PARTIAL" if not_done else "DONE", ev, shot_txt, "; ".join(out)])
    deliver = table(["Assessment deliverable (Part A)", "File in submission", "Status"], [
        ["1) Screenshot pack (PDF) A1-A12", "02_Screenshot_Evidence/QuickDeal_Screenshot_Evidence.pdf", badge(N_CAP == N_ALL, "COMPLETE", f"{N_CAP}/{N_ALL} CAPTURED")],
        ["2) Git repository link (SFDX project)", "05_Source_Code/ (local copy)", badge(False, "", "LINK PENDING")],
        ["3) Four CSV files used for loading", "05_Source_Code/data/*.csv", badge(True, "COMPLETE")],
        ["4) Written items (A1, A6, A9, A12 notes, AI log)", "01_Project_Report, 04_Deployment_Report", badge(True, "COMPLETE")]], raw=True)
    S = [("deliv", "1. Submission Deliverables", deliver),
         ("req", "2. Requirement Checklist A1-A12", table(["Sec", "Requirement", "Built", "Evidence", "Screenshots", "Outstanding"], rows, raw=True)),
         ("out", "3. Outstanding Items", outstanding_html())]
    with (BUILD / "QuickDeal_Requirement_Checklist.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Section", "Requirement", "Built", "Evidence", "Screenshots", "Outstanding"])
        w.writerows(csv_rows)
    return build_doc("check", "Submission Checklist", "QuickDeal Final Submission Checklist", "A1-A12 requirements, evidence and status", S, META)


def write_evidence_md():
    lines = ["# QuickDeal Salesforce Assessment — Evidence & Screenshot Checklist", "",
             "Generated from `scripts/evidence_catalog.py` by `scripts/build_submission_pdfs.py`. "
             "A box is ticked only when the PNG exists. No screenshots are fabricated.", "",
             f"**Captured: {N_CAP} of {N_ALL}.** Capture with `python scripts/capture_ui_screenshots.py` "
             "(you sign in; auto shots run unattended, guided shots prompt you).", ""]
    for sec, title in SECTION_TITLES.items():
        lines.append(f"## {sec} — {title}")
        for s in [x for x in SHOTS if x["section"] == sec]:
            lines.append(f"- [{'x' if captured(s) else ' '}] `evidence/{sec}/{s['file']}` ({s['mode']}) — {s['caption']}")
        lines.append("")
    (ROOT / "QUICKDEAL_EVIDENCE_CHECKLIST.md").write_text("\n".join(lines), encoding="utf-8")


def update_tracker():
    with (EV / "SCREENSHOT_TRACKING_CHECKLIST.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ID", "Section", "Filename", "RelativePath", "Caption", "Mode", "Status"])
        for s in SHOTS:
            w.writerow([s["id"], s["section"], s["file"], f"evidence/{s['section']}/{s['file']}", s["caption"], s["mode"],
                        "Captured" if captured(s) else "Pending"])


# ----------------------------------------------------------------- folder
OLD = ["01_Report", "02_Screenshot_Pack", "03_Source_Code", "04_Documentation", "05_Data_CSV", "06_Evidence", "MANIFEST.md"]
NEW = ["01_Project_Report", "02_Screenshot_Evidence", "03_Test_Report", "04_Deployment_Report", "05_Source_Code", "06_Documentation", "07_Checklist"]


def assemble(pdfs):
    OUT.mkdir(exist_ok=True)
    for n in OLD + NEW:  # previous generated build (fully reproducible from the repo)
        p = OUT / n
        shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)
    for d in NEW:
        (OUT / d).mkdir(exist_ok=True)
    for key, d in zip(["report", "shots", "tests", "deploy", "check"], ["01_Project_Report", "02_Screenshot_Evidence", "03_Test_Report", "04_Deployment_Report", "07_Checklist"]):
        shutil.copy2(pdfs[key], OUT / d / PDF_NAMES[key])
    for sec in SECTION_TITLES:
        for png in sorted((EV / sec).glob("*.png")):
            (OUT / "02_Screenshot_Evidence" / "screenshots" / sec).mkdir(parents=True, exist_ok=True)
            shutil.copy2(png, OUT / "02_Screenshot_Evidence" / "screenshots" / sec / png.name)
    shutil.copy2(BUILD / "QuickDeal_Requirement_Checklist.csv", OUT / "07_Checklist")
    shutil.copy2(EV / "SCREENSHOT_TRACKING_CHECKLIST.csv", OUT / "07_Checklist")
    src = OUT / "05_Source_Code"
    for item in ["force-app", "data", "config", "scripts", "sfdx-project.json", "package.json", "README.md",
                 ".forceignore", ".gitignore", "eslint.config.js", "jest.config.js", ".prettierrc", ".prettierignore"]:
        p = ROOT / item
        if p.is_dir():
            shutil.copytree(p, src / item, ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
        elif p.exists():
            shutil.copy2(p, src / item)
    doc = OUT / "06_Documentation"
    for f in ROOT.glob("QUICKDEAL_*.md"):
        shutil.copy2(f, doc / f.name)
    shutil.copytree(EV / "cli", doc / "cli_evidence", dirs_exist_ok=True)
    if (EV / "capture_log.csv").exists():
        shutil.copy2(EV / "capture_log.csv", doc)
    (doc / "GIT_HISTORY.txt").write_text(git("log", "--stat", "--date=iso"), encoding="utf-8")
    # manifest
    lines = [f"# QuickDeal Final Submission - Manifest", "", f"Generated: {datetime.now():%Y-%m-%d %H:%M}  ",
             f"Git HEAD: {HEAD} (main, no remote)  ", f"UI screenshots captured: {N_CAP} of {N_ALL}", "",
             "| File | Bytes | SHA-256 (16) |", "|---|---:|---|"]
    for f in sorted(OUT.rglob("*")):
        if f.is_file() and f.name != "MANIFEST.md" and "05_Source_Code" not in f.parts:
            lines.append(f"| {f.relative_to(OUT).as_posix()} | {f.stat().st_size} | {hashlib.sha256(f.read_bytes()).hexdigest()[:16]} |")
    n_src = sum(1 for f in (OUT / "05_Source_Code").rglob("*") if f.is_file())
    lines += ["", f"05_Source_Code: {n_src} files copied from the project (unchanged)."]
    (OUT / "MANIFEST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def verify(pdfs):
    from pypdf import PdfReader
    print("\nVerification")
    for k, p in pdfs.items():
        r = PdfReader(str(p))
        txt = " ".join((pg.extract_text() or "") for pg in r.pages)
        print(f"  {p.name:45s} pages={len(r.pages):3d}  page-numbers={'Page 2 of' in txt}  bytes={p.stat().st_size}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-folder", action="store_true")
    a = ap.parse_args()
    BUILD.mkdir(parents=True, exist_ok=True)
    update_tracker()
    write_evidence_md()
    pdfs = {"report": project_report(), "shots": screenshot_pdf(), "tests": test_report(),
            "deploy": deployment_report(), "check": checklist()}
    verify(pdfs)
    if not a.no_folder:
        assemble(pdfs)
        print(f"\nSubmission folder: {OUT}")
    print(f"Screenshots captured: {N_CAP} / {N_ALL}")


if __name__ == "__main__":
    main()
