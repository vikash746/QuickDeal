"""Build the QuickDeal Part A final project report (HTML + PDF).

Usage:
    python scripts/build_final_report.py [--edge PATH] [--no-pdf]

What it does:
- Writes QuickDeal_PartA_Final_Project_Report.html in the project root.
- Renders it to QuickDeal_PartA_Final_Project_Report.pdf with headless Edge/Chrome.
- Renders twice: the first pass finds the page on which each heading lands
  (requires the `pypdf` package), the second pass writes those page numbers
  into the table of contents.

Integrity rules:
- Salesforce results, IDs and test outcomes are copied from the project logs
  (QUICKDEAL_TEST_RESULTS.md, QUICKDEAL_DEPLOYMENT_LOG.md, QUICKDEAL_PROGRESS.md).
  Nothing is re-queried from the org and nothing is invented.
- Screenshot status is read from the evidence/ folders at build time. A
  screenshot is only reported as captured if the image file exists.
- Diagrams in this report are drawn diagrams and are labelled as such; they
  are never presented as Salesforce screenshots.
"""
from __future__ import annotations

import argparse
import csv
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML_OUT = ROOT / "QuickDeal_PartA_Final_Project_Report.html"
PDF_OUT = ROOT / "QuickDeal_PartA_Final_Project_Report.pdf"
TRACKER = ROOT / "evidence" / "SCREENSHOT_TRACKING_CHECKLIST.csv"
FORCE_APP = ROOT / "force-app" / "main" / "default"

E = html.escape


# --------------------------------------------------------------------------- helpers
def git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True
        ).stdout.strip()
    except Exception:
        return ""


def find_browser(explicit: str | None) -> str | None:
    if explicit:
        return explicit
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    return shutil.which("msedge") or shutil.which("chrome") or shutil.which("chromium")


def _pdf_ok(pdf_path: Path) -> bool:
    try:
        data = pdf_path.read_bytes()
    except OSError:
        return False
    return data[:5] == b"%PDF-" and b"%%EOF" in data[-1024:]


def render_pdf(browser: str, html_path: Path, pdf_path: Path, attempts: int = 3) -> None:
    """Print html_path to a temp PDF with headless Edge/Chrome, then copy it to pdf_path.

    Rendering into a temp folder avoids OneDrive or viewer locks on the destination file.
    """
    import time

    work = Path(tempfile.mkdtemp(prefix="qd_pdf_"))
    tmp_pdf = work / pdf_path.name
    try:
        _render_to(browser, html_path, tmp_pdf, attempts)
        for i in range(20):
            try:
                shutil.copyfile(tmp_pdf, pdf_path)
                break
            except PermissionError:
                if i == 19:
                    raise RuntimeError(
                        f"{pdf_path.name} is locked (open in a viewer or syncing). Close it and re-run."
                    )
                time.sleep(1.5)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if not _pdf_ok(pdf_path):
        raise RuntimeError(f"Copied PDF is not valid: {pdf_path}")


def _render_to(browser: str, html_path: Path, pdf_path: Path, attempts: int) -> None:
    import time

    for attempt in range(1, attempts + 1):
        if pdf_path.exists():
            pdf_path.unlink()
        profile = tempfile.mkdtemp(prefix="qd_edge_")
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-pdf-header-footer",
            f"--user-data-dir={profile}",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
        for _ in range(60):  # the browser can return before the file is flushed
            if _pdf_ok(pdf_path):
                break
            time.sleep(0.5)
        shutil.rmtree(profile, ignore_errors=True)
        if _pdf_ok(pdf_path):
            return
        tail = [ln for ln in (proc.stderr or "").splitlines() if "bytes written" in ln or "rror" in ln][-3:]
        print(f"Render attempt {attempt} failed (exit {proc.returncode}): {tail}", file=sys.stderr)
    raise RuntimeError(f"PDF render failed for {html_path}")


def evidence_rows() -> list[dict]:
    rows = []
    with TRACKER.open(newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            stem = Path(r["RelativePath"]).with_suffix("")
            found = None
            for ext in (".png", ".jpg", ".jpeg"):
                for cand in (ROOT / f"{stem}{ext}", ROOT / "evidence" / f"{stem.name}{ext}"):
                    if found is None and cand.exists():
                        found = cand
            r["Captured"] = found is not None
            r["FoundPath"] = found.relative_to(ROOT).as_posix() if found else ""
            rows.append(r)
    return rows


def metadata_inventory() -> list[tuple[str, int, str]]:
    labels = {
        "objects": "Object folders (Account extension + 3 custom objects)",
        "classes": "Apex classes (incl. tests)",
        "triggers": "Apex triggers",
        "lwc": "Lightning Web Components",
        "flexipages": "Lightning record pages",
        "flows": "Flows",
        "approvalProcesses": "Approval processes",
        "workflows": "Workflow (field updates + email alert used by approval)",
        "email": "Email template folder + template",
        "permissionsets": "Permission sets",
        "permissionsetgroups": "Permission set groups",
        "mutingpermissionsets": "Muting permission sets",
        "profiles": "Profiles",
        "roles": "Roles",
        "groups": "Public groups",
        "sharingRules": "Sharing rules files",
        "layouts": "Page layouts",
        "quickActions": "Quick actions",
        "tabs": "Custom tabs",
        "reports": "Report folder + reports",
        "dashboards": "Dashboard folder + dashboards",
    }
    out = []
    for folder, label in labels.items():
        p = FORCE_APP / folder
        if not p.exists():
            continue
        if folder == "lwc":
            n = len([d for d in p.iterdir() if d.is_dir()])
        elif folder == "objects":
            n = len([d for d in p.iterdir() if d.is_dir()])
        elif folder == "classes":
            n = len(list(p.glob("*.cls")))
        elif folder == "triggers":
            n = len(list(p.glob("*.trigger")))
        else:
            n = len([f for f in p.rglob("*") if f.is_file() and f.name.endswith("-meta.xml")
                     and not f.name.endswith((".cls-meta.xml", ".trigger-meta.xml"))])
        out.append((folder, n, label))
    return out


def count_fields() -> dict[str, int]:
    res = {}
    for obj in sorted((FORCE_APP / "objects").iterdir()):
        f = obj / "fields"
        res[obj.name] = len(list(f.glob("*.field-meta.xml"))) if f.exists() else 0
    return res


# --------------------------------------------------------------------------- doc model
class Doc:
    def __init__(self) -> None:
        self.parts: list[str] = []
        self.toc: list[tuple[int, str, str]] = []  # (level, number+title, anchor)
        self.sec = 0
        self.sub = 0
        self.table_no = 0
        self.fig_no = 0

    def h1(self, title: str, page_break: bool = True) -> None:
        self.sec += 1
        self.sub = 0
        text = f"{self.sec}. {title}"
        anchor = f"s{self.sec}"
        self.toc.append((1, text, anchor))
        cls = "h1 pb" if page_break else "h1"
        self.parts.append(f'<h1 id="{anchor}" class="{cls}">{E(text)}</h1>')

    def h2(self, title: str) -> None:
        self.sub += 1
        text = f"{self.sec}.{self.sub} {title}"
        anchor = f"s{self.sec}_{self.sub}"
        self.toc.append((2, text, anchor))
        self.parts.append(f'<h2 id="{anchor}">{E(text)}</h2>')

    def appendix(self, letter: str, title: str) -> None:
        text = f"Appendix {letter}. {title}"
        anchor = f"app{letter}"
        self.toc.append((1, text, anchor))
        self.parts.append(f'<h1 id="{anchor}" class="h1 pb">{E(text)}</h1>')

    def p(self, raw_html: str) -> None:
        self.parts.append(f"<p>{raw_html}</p>")

    def raw(self, raw_html: str) -> None:
        self.parts.append(raw_html)

    def ul(self, items: list[str]) -> None:
        self.parts.append("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")

    def callout(self, raw_html: str, kind: str = "info") -> None:
        self.parts.append(f'<div class="callout {kind}">{raw_html}</div>')

    def table(self, headers: list[str], rows: list[list[str]], caption: str,
              widths: list[str] | None = None, cls: str = "") -> None:
        self.table_no += 1
        cols = ""
        if widths:
            cols = "<colgroup>" + "".join(f'<col style="width:{w}">' for w in widths) + "</colgroup>"
        head = "".join(f"<th>{h}</th>" for h in headers)
        body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
        self.parts.append(
            f'<table class="t {cls}"><caption>Table {self.table_no}: {E(caption)}</caption>'
            f"{cols}<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"
        )

    def figure(self, svg: str, caption: str) -> None:
        self.fig_no += 1
        self.parts.append(
            f'<figure class="fig">{svg}<figcaption>Figure {self.fig_no}: {E(caption)}</figcaption></figure>'
        )

    def code(self, text: str) -> None:
        self.parts.append(f'<pre class="code">{E(text)}</pre>')


def c(text: str) -> str:
    """Inline code."""
    return f"<code>{E(text)}</code>"


PASS = '<span class="pill ok">PASS</span>'
PEND = '<span class="pill warn">Pending</span>'
DONE = '<span class="pill ok">Complete</span>'
PART = '<span class="pill part">Partial</span>'
GAP = '<span class="pill gap">Not done</span>'


# --------------------------------------------------------------------------- diagrams
SVG_DATA_MODEL = """
<svg viewBox="0 0 700 340" xmlns="http://www.w3.org/2000/svg" class="diagram" font-family="Segoe UI, Arial" font-size="10">
 <defs><marker id="arr" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#0b3954"/></marker></defs>
 <g>
  <rect x="8" y="30" width="172" height="112" rx="5" fill="#f8fafc" stroke="#0b3954"/>
  <rect x="8" y="30" width="172" height="22" rx="5" fill="#0b3954"/>
  <text x="16" y="45" fill="#fff" font-weight="700">Account (standard)</text>
  <text x="16" y="68">Name</text>
  <text x="16" y="82">Customer_Code__c  Text(10)</text>
  <text x="26" y="95" fill="#475569">Unique, External ID</text>
  <text x="16" y="109">Industry</text>
  <text x="16" y="123">BillingCity</text>
 </g>
 <g>
  <rect x="228" y="8" width="214" height="324" rx="5" fill="#f8fafc" stroke="#0b3954"/>
  <rect x="228" y="8" width="214" height="22" rx="5" fill="#0b3954"/>
  <text x="236" y="23" fill="#fff" font-weight="700">Order__c (custom)</text>
  <text x="236" y="46">Name  Auto Number ORD-{0000} from 1001</text>
  <text x="236" y="60">Order_Ref__c  Text, Unique, External ID</text>
  <text x="236" y="74">Account__c  Lookup(Account)</text>
  <text x="236" y="88">Order_Date__c  Date</text>
  <text x="236" y="102">Status__c  Picklist (5 values)</text>
  <text x="236" y="116">Discount_Percent__c  Number(5,2)</text>
  <text x="236" y="130">Cancel_Reason__c  Text(255)</text>
  <text x="236" y="144">Bulk_Notes__c  Text Area</text>
  <line x1="236" y1="152" x2="434" y2="152" stroke="#cbd5e1"/>
  <text x="236" y="166" fill="#1d4ed8">Total_Amount__c  Roll-up SUM(Line_Total__c)</text>
  <text x="236" y="180" fill="#1d4ed8">Item_Count__c  Roll-up COUNT(items)</text>
  <line x1="236" y1="188" x2="434" y2="188" stroke="#cbd5e1"/>
  <text x="236" y="202" fill="#7c3aed">Net_Amount__c  Formula (Currency)</text>
  <text x="236" y="216" fill="#7c3aed">Priority_Label__c  Formula (Text)</text>
  <text x="236" y="230" fill="#7c3aed">Days_Open__c  Formula (Number)</text>
  <text x="236" y="244" fill="#7c3aed">Account_Industry__c  Formula (Text)</text>
  <line x1="236" y1="252" x2="434" y2="252" stroke="#cbd5e1"/>
  <text x="236" y="266" fill="#475569">Record types: Standard_Order, Bulk_Order</text>
  <text x="236" y="280" fill="#475569">OWD: Private</text>
  <text x="236" y="294" fill="#475569">Validation: Discount_Range,</text>
  <text x="246" y="308" fill="#475569">Cancellation_Reason_Required</text>
  <text x="236" y="322" fill="#475569">Trigger: OrderTrigger (after update)</text>
 </g>
 <g>
  <rect x="490" y="8" width="202" height="134" rx="5" fill="#f8fafc" stroke="#0b3954"/>
  <rect x="490" y="8" width="202" height="22" rx="5" fill="#0b3954"/>
  <text x="498" y="23" fill="#fff" font-weight="700">Order_Item__c (junction)</text>
  <text x="498" y="46">Order__c  Master-Detail (primary)</text>
  <text x="498" y="60">Product__c  Master-Detail (secondary)</text>
  <text x="498" y="74">Quantity__c  Number(5,0)</text>
  <text x="498" y="88">Unit_Price__c  Currency</text>
  <text x="498" y="102" fill="#7c3aed">Line_Total__c  Formula (Qty x Price)</text>
  <text x="498" y="120" fill="#475569">Validation: Quantity_Greater_Than_Zero</text>
  <text x="498" y="134" fill="#475569">Sharing: Controlled by Parent</text>
 </g>
 <g>
  <rect x="490" y="196" width="202" height="122" rx="5" fill="#f8fafc" stroke="#0b3954"/>
  <rect x="490" y="196" width="202" height="22" rx="5" fill="#0b3954"/>
  <text x="498" y="211" fill="#fff" font-weight="700">Product__c (custom)</text>
  <text x="498" y="234">Product_Code__c  Text(10), Unique, Ext ID</text>
  <text x="498" y="248">Category__c  Picklist (3 values)</text>
  <text x="498" y="262">Unit_Price__c  Currency</text>
  <text x="498" y="276">Stock_Qty__c  Number(6,0)</text>
  <text x="498" y="290">Active__c  Checkbox (default true)</text>
 </g>
 <line x1="180" y1="86" x2="226" y2="86" stroke="#0b3954" stroke-width="1.6" marker-end="url(#arr)"/>
 <text x="184" y="80" font-size="8.5" fill="#0b3954">Lookup</text>
 <text x="190" y="100" font-size="8.5" fill="#0b3954">1 : N</text>
 <line x1="442" y1="70" x2="488" y2="70" stroke="#0b3954" stroke-width="1.6" marker-end="url(#arr)"/>
 <text x="446" y="64" font-size="8.5" fill="#0b3954">M-D</text>
 <text x="448" y="84" font-size="8.5" fill="#0b3954">1 : N</text>
 <line x1="590" y1="196" x2="590" y2="144" stroke="#0b3954" stroke-width="1.6" marker-end="url(#arr)"/>
 <text x="596" y="168" font-size="8.5" fill="#0b3954">M-D (secondary) 1 : N</text>
</svg>
"""

SVG_LIFECYCLE = """
<svg viewBox="0 0 700 250" xmlns="http://www.w3.org/2000/svg" class="diagram" font-family="Segoe UI, Arial" font-size="10">
 <defs><marker id="a2" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#334155"/></marker></defs>
 <g font-weight="700" font-size="11">
  <rect x="10" y="20" width="110" height="30" rx="15" fill="#e2e8f0" stroke="#334155"/><text x="48" y="40">Draft</text>
  <rect x="190" y="20" width="110" height="30" rx="15" fill="#dbeafe" stroke="#1d4ed8"/><text x="214" y="40">Submitted</text>
  <rect x="370" y="20" width="110" height="30" rx="15" fill="#dcfce7" stroke="#166534"/><text x="397" y="40">Approved</text>
  <rect x="560" y="20" width="110" height="30" rx="15" fill="#fef3c7" stroke="#92400e"/><text x="592" y="40">Shipped</text>
  <rect x="10" y="200" width="110" height="30" rx="15" fill="#fee2e2" stroke="#991b1b"/><text x="36" y="220">Cancelled</text>
 </g>
 <line x1="120" y1="35" x2="188" y2="35" stroke="#334155" marker-end="url(#a2)"/>
 <line x1="300" y1="35" x2="368" y2="35" stroke="#334155" marker-end="url(#a2)"/>
 <line x1="480" y1="35" x2="558" y2="35" stroke="#334155" marker-end="url(#a2)"/>
 <path d="M370,44 C320,90 150,90 118,48" fill="none" stroke="#991b1b" stroke-dasharray="4 3" marker-end="url(#a2)"/>
 <text x="190" y="92" font-size="9" fill="#991b1b">Approval rejected: Status back to Draft</text>
 <line x1="65" y1="50" x2="65" y2="198" stroke="#991b1b" stroke-dasharray="4 3" marker-end="url(#a2)"/>
 <g font-size="9.2" fill="#1e293b">
  <rect x="160" y="110" width="170" height="78" rx="4" fill="#eff6ff" stroke="#93c5fd"/>
  <text x="168" y="125" font-weight="700">Order - Submitted Follow-up</text>
  <text x="168" y="139">Record-triggered, after save</text>
  <text x="168" y="153">Net &gt;= 100,000: Task High, due +1,</text>
  <text x="168" y="166">and submit for approval</text>
  <text x="168" y="179">Else: Task Normal, due +3</text>
  <rect x="350" y="110" width="170" height="78" rx="4" fill="#f0fdf4" stroke="#86efac"/>
  <text x="358" y="125" font-weight="700">High Value Order Approval</text>
  <text x="358" y="139">Entry: Submitted and Net &gt;= 100,000</text>
  <text x="358" y="153">Approver: Karthik (Sales Manager)</text>
  <text x="358" y="166">Email alert on submission</text>
  <text x="358" y="179">Approve: Approved / Reject: Draft</text>
  <rect x="540" y="110" width="152" height="78" rx="4" fill="#fffbeb" stroke="#fcd34d"/>
  <text x="548" y="125" font-weight="700">OrderTrigger (after update)</text>
  <text x="548" y="139">OrderTriggerHandler</text>
  <text x="548" y="153">Reduces Stock_Qty__c,</text>
  <text x="548" y="166">all-or-nothing per order,</text>
  <text x="548" y="179">2 SOQL + 1 DML per batch</text>
  <rect x="140" y="200" width="300" height="40" rx="4" fill="#fef2f2" stroke="#fca5a5"/>
  <text x="148" y="215" font-weight="700">Cancel Order screen flow (quick action button)</text>
  <text x="148" y="230">Required reason, sets Cancelled, confirmation screen</text>
 </g>
 <line x1="245" y1="50" x2="245" y2="108" stroke="#93c5fd" stroke-dasharray="3 3"/>
 <line x1="425" y1="50" x2="425" y2="108" stroke="#86efac" stroke-dasharray="3 3"/>
 <line x1="615" y1="50" x2="615" y2="108" stroke="#fcd34d" stroke-dasharray="3 3"/>
 <line x1="120" y1="215" x2="138" y2="215" stroke="#fca5a5"/>
</svg>
"""


# --------------------------------------------------------------------------- content
def build_body(ev: list[dict]) -> Doc:
    d = Doc()
    captured = sum(1 for r in ev if r["Captured"])
    total = len(ev)
    commits = git("rev-list", "--count", "HEAD") or "?"
    fields = count_fields()

    # ---------------------------------------------------------------- 1 overview
    d.h1("Project Overview and Objectives", page_break=False)
    d.p("QuickDeal Electronics distributes laptops and accessories to corporate customers. Sales "
        "representatives take orders, managers approve high-value orders, and the warehouse ships "
        "orders and updates stock. The team previously worked from spreadsheets, so order totals, "
        "discounts and stock levels drifted out of step.")
    d.p("This report covers <strong>Part A (Salesforce, 50 marks)</strong> of the QuickDeal Mini "
        "Project Assessment. Part A replaces the spreadsheets with a configured and customised "
        "Salesforce org: a custom data model, automation, security, Apex, a Lightning Web Component, "
        "reports, a dashboard and a source-tracked SFDX project. Part B (Python and SQLite) is out of "
        "scope for this report.")
    d.h2("Objectives")
    d.ul([
        "Model customers, products, orders and order items with the relationships, roll-ups and formulas the business rules need.",
        "Load the shared sample data so every control total matches the assessment (for example, a net value of 403,550 for non-cancelled orders).",
        "Enforce discount, cancellation and quantity rules at the point of entry.",
        "Restrict access by role: sales reps enter orders, managers approve and set discounts, the warehouse sees only what it ships.",
        "Automate follow-up tasks, high-value approval, cancellation and stock reduction on shipping.",
        "Give users an order summary on the record page and management reporting on a dashboard.",
        "Keep all metadata in a Git-tracked SFDX project and log AI-assisted development.",
    ])
    d.h2("Environment")
    d.table(["Item", "Value"], [
        ["Salesforce org", f"QuickDeal Developer Edition, Org ID {c('00DgK00000hpzezUAA')}"],
        ["API version", "68.0"],
        ["Project", f"SFDX project, source in {c('force-app/main/default')}"],
        ["Version control", f"Local Git repository, branch {c('main')}, {commits} commits, no remote configured"],
        ["Deployment tool", "Salesforce CLI from VS Code"],
        ["Currency", "INR (amounts in this report are INR)"],
    ], "Project environment", ["28%", "72%"])
    d.h2("Business rules and where they are enforced")
    d.table(["#", "Rule", "Salesforce implementation"], [
        ["R1", "An order has one customer and one or more items; a product appears once per order.", f"{c('Account__c')} lookup; {c('Order_Item__c')} junction with two master-detail fields."],
        ["R2", "Gross = sum(qty x price); Net = Gross x (1 - Discount% / 100); blank discount = 0.", f"{c('Line_Total__c')} formula, {c('Total_Amount__c')} roll-up, {c('Net_Amount__c')} formula with ISBLANK guard."],
        ["R3", "Discount between 0 and 30 percent.", f"Validation rule {c('Discount_Range')}."],
        ["R4", "Net of 100,000 or more is High Value, else Standard.", f"{c('Priority_Label__c')} formula."],
        ["R5", "Status path Draft, Submitted, Approved, Shipped, Cancelled; cancellation needs a reason.", f"{c('Status__c')} picklist, validation rule {c('Cancellation_Reason_Required')}, Cancel Order screen flow."],
        ["R6", "Stock reduces only on Shipped; all-or-nothing per order.", f"{c('OrderTrigger')} and {c('OrderTriggerHandler')}."],
        ["R7a", "High Value orders need Sales Manager approval.", f"Approval process {c('High_Value_Order_Approval')}."],
        ["R8", "Cancelled orders excluded from revenue.", "Report and dashboard filters exclude Cancelled."],
    ], "Shared business rules mapped to the implementation", ["7%", "43%", "50%"])

    # ---------------------------------------------------------------- 2 status summary
    d.h1("A1 to A12 Completion Summary")
    d.p("The table below follows the assessment's exact A1 to A12 structure. <em>Build status</em> "
        "describes the org and project. <em>Screenshot evidence</em> describes the UI screenshots the "
        f"assessment asks for; at the time this report was generated, <strong>{captured} of {total}</strong> "
        "planned screenshots had been captured.")
    by_sec: dict[str, list[dict]] = {}
    for r in ev:
        by_sec.setdefault(r["Section"], []).append(r)

    def shot_status(sec: str) -> str:
        rows = by_sec.get(sec, [])
        n = sum(1 for r in rows if r["Captured"])
        pill = "ok" if rows and n == len(rows) else "warn"
        return f'<span class="pill {pill}">{n} / {len(rows)}</span>'

    summary = [
        ["A1", "Data Model and Relationships", "5", DONE, "Objects, fields, master-detail junction and roll-ups deployed; ORD-1001 roll-ups verified."],
        ["A2", "Data Management", "3", DONE, "4 / 6 / 6 / 11 rows loaded, 0 errors. Loaded with Bulk API through the CLI, not the Import Wizard or Data Loader (see 4.1)."],
        ["A3", "Formula Fields and Validation Rules", "5", DONE, "4 formulas and 3 validation rules; 12 checks passed."],
        ["A4", "Security and Access Management", "5", DONE, "Roles, users, permission sets, groups, muting, OWD and sharing; 5 scenarios verified through permission queries."],
        ["A5", "Page Layouts and Record Types", "2", DONE, "2 record types, 2 layouts, compact layout deployed. UI checks are pending screenshots."],
        ["A6", "Flow, Approval Process, Migration", "6", PART, "3 flows and approval process verified live. Agentforce for Admins use is not recorded."],
        ["A7", "Apex Trigger", "6", DONE, "Bulkified trigger and handler; behaviour covered by A8 tests."],
        ["A8", "Apex Test Class", "5", DONE, "8 test methods passed; trigger 100%, handler 90.7%."],
        ["A9", "SOQL, SOSL and GraphQL", "2", DONE, "5 queries matched expected output; GraphQL note written."],
        ["A10", "Reports, Dashboard, Sales Cloud", "4", DONE, "5 reports and dynamic dashboard deployed; Sales Cloud steps verified."],
        ["A11", "Lightning App Builder and LWC", "3", DONE, "Record page activated; controller verified on ORD-1001 and ORD-1004."],
        ["A12", "Deployment and ADLC", "4", PART, "CLI deployments and Git history in place. No second-org deploy, no remote repository."],
    ]
    rows = [[s[0], s[1], s[2], s[3], shot_status(s[0]), s[4]] for s in summary]
    d.table(["Task", "Topic", "Marks", "Build status", "Screenshots", "Notes"], rows,
            "Part A completion summary (build status and screenshot evidence)",
            ["7%", "20%", "7%", "11%", "11%", "44%"])
    cli_n = len(list((ROOT / "evidence" / "cli").glob("*.txt"))) if (ROOT / "evidence" / "cli").exists() else 0
    d.callout(
        f"<strong>Evidence status.</strong> {captured} of {total} UI screenshots are captured. "
        f"{cli_n} verbatim, read-only Salesforce CLI captures from the live org (evidence/cli/, "
        "reproduced in the screenshot pack) confirm the A1, A2, A3, A4, A6, A8, A9, A10, A11 and "
        "A12 results. Other results come from the project's test and deployment logs "
        f"({c('QUICKDEAL_TEST_RESULTS.md')}, {c('QUICKDEAL_DEPLOYMENT_LOG.md')}). Section 14 lists "
        "every screenshot still to be captured and the remaining submission gaps.",
        "warn")

    # ---------------------------------------------------------------- 3 A1
    d.h1("System Architecture and Data Model (A1)")
    d.p("The solution uses the standard Account object plus three custom objects. "
        f"{c('Order_Item__c')} is a junction object: it is the detail side of two master-detail "
        f"relationships, so an order can hold many products and a product can appear on many orders. "
        f"Roll-up summary fields on {c('Order__c')} total the line items, and formula fields derive net "
        "amount, priority, age and the customer's industry.")
    d.figure(SVG_DATA_MODEL, "QuickDeal data model (drawn diagram, not a Schema Builder screenshot)")
    d.h2("Objects and fields")
    d.table(["Object", "Fields in project", "Key fields"], [
        ["Account (standard)", str(fields.get("Account", 0)), f"{c('Customer_Code__c')} Text(10), Unique, External ID"],
        ["Product__c", str(fields.get("Product__c", 0)), f"{c('Product_Code__c')}, {c('Category__c')}, {c('Unit_Price__c')}, {c('Stock_Qty__c')}, {c('Active__c')}"],
        ["Order__c", str(fields.get("Order__c", 0)), "8 entry fields, 2 roll-ups, 4 formulas (see Figure 1)"],
        ["Order_Item__c", str(fields.get("Order_Item__c", 0)), f"{c('Order__c')} M-D primary, {c('Product__c')} M-D secondary, {c('Quantity__c')}, {c('Unit_Price__c')}, {c('Line_Total__c')}"],
    ], "Custom fields per object (counted from force-app at build time)", ["22%", "16%", "62%"])
    d.h2("Verification")
    d.table(["Sample input", "Expected", "Actual", "Result"], [
        ["Open ORD-1001 after data load", "Total_Amount__c = 134,000; Item_Count__c = 2", "134,000; 2", PASS],
        ["Delete a test order with 2 items", "Items deleted with the order (cascade)", "Behaviour of master-detail; not separately logged", PEND],
    ], "A1 expected checks", ["30%", "30%", "28%", "12%"])
    d.h2("Written note: cascade delete and the Account lookup")
    d.callout(
        f"Because {c('Order_Item__c')} is the detail side of master-detail relationships to both "
        f"{c('Order__c')} (primary) and {c('Product__c')} (secondary), deleting an order cascade-deletes "
        "all of its order items, so no orphan line items remain. Deleting a product likewise "
        "cascade-deletes every order item that references it, and the parent orders' roll-up totals "
        f"recalculate. {c('Order__c.Account__c')} is a Lookup rather than a master-detail so that "
        "orders keep their own owner, org-wide default (Private), sharing rules and approval "
        "security, and so that deleting a customer account does not silently erase its order and "
        "revenue history.")

    # ---------------------------------------------------------------- 4 A2
    d.h1("Data Management (A2)")
    d.p("The four CSV files in " + c("data/") + " carry exactly the assessment's sample data. "
        "Relationships are mapped through external IDs: orders reference accounts by "
        f"{c('Account__r:Customer_Code__c')}, and order items reference orders and products by "
        f"{c('Order__r:Order_Ref__c')} and {c('Product__r:Product_Code__c')}.")
    d.h2("Load approach")
    d.table(["Object", "File", "Rows", "Operation", "Job ID", "Result"], [
        ["Account", c("Accounts.csv"), "4", "Upsert on Customer_Code__c", c("750gK00000sETW6QAO"), "4 succeeded, 0 failed"],
        ["Product__c", c("Products.csv"), "6", "Upsert on Product_Code__c", c("750gK00000sDTpvQAG"), "6 succeeded, 0 failed"],
        ["Order__c", c("Orders.csv"), "6", "Upsert on Order_Ref__c", c("750gK00000sFEGTQA4"), "6 succeeded, 0 failed"],
        ["Order_Item__c", c("Order_Items.csv"), "11", "Insert", c("750gK00000sEQXjQAO"), "11 succeeded, 0 failed"],
    ], "Data loads (success files saved in data/import-results/)", ["15%", "16%", "7%", "22%", "22%", "18%"])
    d.callout(
        "<strong>Deviation from the brief.</strong> The assessment asks for the Data Import Wizard "
        "(Account, Product) and Data Loader (Order, Order Item). The project log records Bulk API "
        "jobs run through the Salesforce CLI instead. The same external-ID mappings and data were "
        "used, and the Bulk API success files are kept as evidence. No error files were saved "
        "because every job had 0 failed rows. If the assessor requires the named tools, the loads "
        "can be repeated with them as upserts on the same external IDs.", "warn")
    d.h2("Control totals")
    d.table(["Check", "Expected", "Actual", "Result"], [
        ["Record counts (Account / Product / Order / Item)", "4 / 6 / 6 / 11", "4 / 6 / 6 / 11", PASS],
        ["Units across all items", "66", "66", PASS],
        ["Gross value of all orders (sum of Total_Amount__c)", "484,500", "484,500", PASS],
        ["Net value of non-cancelled orders (5 orders)", "403,550", "403,550", PASS],
        ["Error rows across the four loads", "0", "0", PASS],
    ], "A2 control totals", ["44%", "20%", "20%", "16%"])

    # ---------------------------------------------------------------- 5 A3
    d.h1("Formula Fields and Validation Rules (A3)")
    d.h2("Formula fields on Order__c")
    d.table(["Field", "Type", "Formula"], [
        [c("Net_Amount__c"), "Currency", c("IF(ISBLANK(Discount_Percent__c), Total_Amount__c, Total_Amount__c * (1 - Discount_Percent__c / 100))")],
        [c("Priority_Label__c"), "Text", c('IF(Net_Amount__c >= 100000, "High Value", "Standard")')],
        [c("Days_Open__c"), "Number", c("TODAY() - Order_Date__c")],
        [c("Account_Industry__c"), "Text", c("TEXT(Account__r.Industry)") + " (cross-object)"],
    ], "Formula fields (copied from the field metadata)", ["24%", "12%", "64%"])
    d.table(["Order", "Total", "Disc %", "Net_Amount__c", "Priority", "Industry", "Result"], [
        ["ORD-1001", "134,000", "5", "127,300", "High Value", "IT Services", PASS],
        ["ORD-1002", "43,000", "0", "43,000", "Standard", "Retail", PASS],
        ["ORD-1003", "127,500", "10", "114,750", "High Value", "Healthcare", PASS],
        ["ORD-1005", "80,000", "5", "76,000", "Standard", "Education", PASS],
    ], "Formula results verified in the org", ["13%", "13%", "9%", "16%", "15%", "18%", "16%"])
    d.p(f"{c('Days_Open__c')} is evaluated against today's date, so its value changes daily. The "
        "assessment's expected values (27, 25, 20 and 15) apply on 30-Nov-2026. The CLI capture "
        "taken on 21-Dec-2026 shows 48, 46, 41 and 36 for ORD-1001, 1002, 1003 and 1005, which is the "
        "same 21-day offset, confirming the formula.")
    d.h2("Validation rules")
    d.table(["ID", "Rule", "Input", "Expected", "Result"], [
        ["A3-V1", "Discount_Range", "Discount 35", "Blocked: Discount must be between 0 and 30 percent.", PASS],
        ["A3-V2", "Discount_Range", "Discount -5", "Blocked (same message)", PASS],
        ["A3-V3", "Discount_Range", "Discount 12.5", "Saves", PASS],
        ["A3-V4", "Cancellation_Reason_Required", "Cancelled, blank reason", "Blocked: Please enter a cancellation reason before cancelling the order.", PASS],
        ["A3-V5", "Cancellation_Reason_Required", "Cancelled, reason given", "Saves", PASS],
        ["A3-V6", "Quantity_Greater_Than_Zero", "Quantity 0", "Blocked: Quantity must be greater than zero.", PASS],
        ["A3-V7", "Quantity_Greater_Than_Zero", "Quantity -2", "Blocked (same message)", PASS],
        ["A3-V8", "Quantity_Greater_Than_Zero", "Quantity 3", "Saves", PASS],
    ], "Validation rule tests (run in the org and rolled back)", ["10%", "24%", "18%", "38%", "10%"])

    # ---------------------------------------------------------------- 6 A4
    d.h1("Security and Access Management (A4)")
    d.p("Every user starts from a minimum-access profile; object, field and approval rights come "
        "from permission sets combined into permission set groups. Record visibility comes from a "
        "Private org-wide default on orders, the role hierarchy, a criteria-based sharing rule and "
        "one manual share.")
    d.h2("Users, roles and access model")
    d.table(["User", "Role", "Profile (baseline)", "Access granted through"], [
        ["Meera Nair", "Sales_Rep", "Minimum Access - Salesforce", "PSG Sales_Team"],
        ["Karthik Rao", "Sales_Manager (above Sales_Rep)", "Minimum Access - Salesforce", "PSG Sales_Manager_Access"],
        ["Ravi Kumar", "Warehouse", "QuickDeal_Warehouse_Baseline (Salesforce Platform licence)", "PS Order_Warehouse_ReadOnly; member of public group Warehouse_Team"],
    ], "Users (synthetic training users)", ["16%", "24%", "30%", "30%"])
    d.table(["Component", "Contents"], [
        ["Order_Entry (PS)", "Create, read, edit, delete on Order and Order Item; read on Product; Discount_Percent__c read-only"],
        ["Order_Approver (PS)", "Edit on Order, Discount_Percent__c and Status__c (Karthik is the named approver in the approval process)"],
        ["Sales_Team (PSG)", "Order_Entry + muting set Sales_Team_Muted (mutes Delete and Modify All on Order)"],
        ["Sales_Manager_Access (PSG)", "Order_Entry + Order_Approver + muting set Sales_Manager_Access_Muted (mutes Delete and Modify All on Order)"],
        ["Order__c OWD", "Private (Order_Item__c is Controlled by Parent)"],
        ["Sharing rule", "Approved_Orders_Warehouse_Team: Status = Approved, read-only to Warehouse Team"],
        ["Manual share", "ORD-1005 shared read-only with Ravi"],
    ], "Permission and sharing components", ["30%", "70%"])
    d.callout(
        "<strong>Design note.</strong> The brief describes Sales_Manager_Access as \"Sales_Team plus "
        "Order_Approver\". Salesforce does not allow one permission set group to contain another, "
        "and a muting permission set belongs to exactly one group. The group was therefore built "
        "from the same parts (Order_Entry + Order_Approver) with its own muting set, which gives the "
        "same effective access: managers keep Delete muted and gain edit on Discount %. Muting "
        "Delete also required muting Modify All Records.")
    d.h2("Acceptance scenarios")
    d.table(["User", "Action", "Expected", "Verified (permission queries)", "Result"], [
        ["Meera", "Edit Discount % on own order", "Read-only", "Discount_Percent__c R=true, E=false", PASS],
        ["Meera", "Look for Delete on own order", "Not available", "Order__c D=false; record access D=false", PASS],
        ["Karthik", "Set Discount 12 on Meera's order", "Saves", "Record access R/E=true; Discount editable", PASS],
        ["Ravi", "Open Orders list", "Approved orders + ORD-1005", "ORD-1005 readable; temporary Approved order readable via rule (then removed)", PASS],
        ["Ravi", "Edit ORD-1005", "Read-only", "Read=true, Edit=false, Delete=false", PASS],
    ], "A4 scenarios", ["10%", "22%", "18%", "38%", "12%"])
    d.p("These scenarios were verified through ObjectPermissions, FieldPermissions and "
        "UserRecordAccess queries rather than by logging in as each user. The seed data has no "
        "Approved order, so Ravi's list view will show only ORD-1005 until an order is approved; the "
        "screenshots in A4_02 to A4_04 still need to be captured with \"Log in as\".")

    # ---------------------------------------------------------------- 7 A5
    d.h1("Page Layouts and Record Types (A5)")
    d.table(["Component", "Configuration"], [
        ["Record type Standard_Order", "All 5 Status values; assigned layout Order - Standard Layout"],
        ["Record type Bulk_Order", "Draft, Submitted, Approved, Shipped (no Cancelled); assigned layout Order - Bulk Layout"],
        ["Order - Bulk Layout", "Adds highlighted section Bulk Handling containing Bulk_Notes__c"],
        ["Order_Compact_Layout", "Order Number, Account, Status, Net Amount, Priority Label"],
        ["Custom tabs", "Product__c, Order__c, Order_Item__c"],
    ], "A5 components (deployment 0AfgK00000fAP7DSAW)", ["32%", "68%"])
    d.table(["Sample input", "Expected output", "Evidence"], [
        ["New order, record type Bulk Order", "4 Status values, Bulk Handling section shown", PEND + " A5_01"],
        ["New order, record type Standard Order", "5 Status values, no Bulk Handling", PEND + " A5_02"],
        ["Open any order (highlights panel)", "Compact layout shows the 5 fields", PEND + " A5_03"],
    ], "A5 expected checks", ["32%", "44%", "24%"])

    # ---------------------------------------------------------------- 8 A6
    d.h1("Flows and Approval Process (A6)")
    d.figure(SVG_LIFECYCLE, "Order status lifecycle and the automation attached to each step (drawn diagram)")
    d.h2("Automation components")
    d.table(["Component", "Type", "Behaviour"], [
        ["Create Follow-up Task", "Auto-launched flow", "Inputs OrderId, Subject, Priority, DueDays; creates a Task related to the order"],
        ["Order - Submitted Follow-up", "Record-triggered flow (after save)", "When Status changes to Submitted: High Value calls the subflow with Priority High, due today + 1, and submits for approval; otherwise Priority Normal, due today + 3"],
        ["Cancel Order", "Screen flow + quick action", "Asks for a required reason, sets Status to Cancelled, shows a confirmation screen"],
        ["High Value Order Approval", "Approval process", "Entry: Status = Submitted and Net Amount >= 100,000. Approver: Karthik (Sales Manager). Email alert on submission. Approve sets Approved; reject sets Draft"],
    ], "A6 components (deployment 0AfgK00000fBFQjSAO)", ["24%", "22%", "54%"])
    d.h2("Live tests")
    d.table(["Test", "Expected", "Actual", "Result"], [
        ["Test order ORD-1009 (net 40,000) Draft to Submitted", "Task 'Follow up on order ORD-1009', Normal, due today + 3", "1 task, Normal, due 2026-12-23", PASS],
        ["Test order ORD-1010 (net 123,500) Draft to Submitted", "Task 'Review high-value order ORD-1010', High, due today + 1; submitted for approval", "1 task, High, due 2026-12-21; approval Pending with Karthik", PASS],
        ["Karthik approves ORD-1010", "Status = Approved", "Approved", PASS],
        ["Karthik rejects a test High Value order", "Status = Draft", "Draft", PASS],
        ["Cancel Order flow: blank reason, then valid reason", "Flow blocks blank reason; confirmation shown", "Not recorded in test log", PEND],
    ], "A6 tests (isolated test records, removed afterwards; seed orders untouched)", ["30%", "30%", "28%", "12%"])
    d.p("The assessment's samples use ORD-1001 and ORD-1002. Those seed records were deliberately "
        "left unchanged, so equivalent test orders ORD-1009 and ORD-1010 were used instead.")
    d.callout(
        "<strong>Gap.</strong> The brief asks for Agentforce for Admins to be used at least once to "
        "draft a flow element or formula, with the prompt and review recorded in the AI log. No such "
        "interaction is recorded in the project.", "warn")
    d.h2("Written note: migration from Workflow Rules and Process Builder")
    d.callout(
        "Salesforce no longer allows new Workflow Rules or Process Builder processes, and support "
        "for them ended on 31 Dec 2025; existing ones still run and can be viewed and updated. The "
        "legacy rule <em>Order Shipped</em> (criteria Status = Shipped, field update Shipped Date = "
        "today, email alert to the customer) would be rebuilt as an after-save record-triggered flow "
        "on Order__c whose entry condition is Status changed to Shipped. An Update Records element "
        "stamps Shipped Date and a Send Email action (or the existing email alert) notifies the "
        "customer. A Process Builder process with a scheduled action becomes a Scheduled Path on the "
        "same flow, offset from the trigger time or a date field. The <strong>Migrate to Flow</strong> "
        "tool converts existing workflow rules and many processes into equivalent flows; I would use "
        "it in a sandbox when retiring active legacy automation, then test, consolidate overlapping "
        "flows per object and deploy.")

    # ---------------------------------------------------------------- 9 A7 A8
    d.h1("Apex Trigger and Test Results (A7, A8)")
    d.h2("Trigger design")
    d.table(["Component", "Requirement", "Implementation"], [
        [c("OrderTrigger"), "After update, no business logic", "One line: calls OrderTriggerHandler.handleShipped(Trigger.new, Trigger.oldMap)"],
        [c("OrderTriggerHandler"), "Act only on orders whose status changed to Shipped", "Compares old and new Status__c; ignores all other changes"],
        [c("InsufficientStockException"), "Message 'Insufficient stock for {Product}. Available: {n}, Requested: {n}'", "Custom exception; message built by the handler"],
        ["Bulkification", "At most 2 SOQL and 1 DML for up to 200 orders", "SOQL 1: items of shipped orders. SOQL 2: products FOR UPDATE. One update of changed products. No SOQL or DML in loops"],
        ["Competing orders", "Two orders in one save compete for stock", "Running stock map (Map&lt;Id, Decimal&gt;) updated only after an order passes every item check"],
        ["Error handling", "Catch, addError, log", "Catches the custom exception, calls addError on the order, writes System.debug(LoggingLevel.ERROR, ...)"],
    ], "A7 requirements and implementation", ["22%", "34%", "44%"])
    d.code(
        "trigger OrderTrigger on Order__c (after update) {\n"
        "    OrderTriggerHandler.handleShipped(Trigger.new, Trigger.oldMap);\n"
        "}")
    d.p("All-or-nothing behaviour: for each shipped order the handler first totals the requested "
        "quantity per product and checks every product against the running stock. Only when all "
        "checks pass are the deductions applied to the map. A failing order raises the custom "
        "exception, receives addError and contributes nothing to the final product update.")
    d.h2("Test class and results")
    d.table(["Test method", "Scenario", "Expected assertion", "Result"], [
        [c("shipOrder_reducesStock"), "P003 x 10, P002 x 10 shipped (120 / 200)", "P003 = 110, P002 = 190", PASS],
        [c("shipOrder_insufficientStock_blocked"), "P001 x 50 shipped (stock 40)", "Error 'Insufficient stock for Laptop Pro 14. Available: 40, Requested: 50'; stock stays 40", PASS],
        [c("shipOrders_bulk200"), "200 orders, 1 unit each, stock 1,000, one update", "No limit exception; stock 800", PASS],
        [c("nonShipStatus_noStockChange"), "Draft to Submitted", "Stock unchanged", PASS],
        [c("discountValidation_blocksAbove30"), "Insert order with discount 35", "Fails with the discount message", PASS],
        [c("shipOrders_competingPartialSuccess"), "ORD-A and ORD-B, P001 x 25 each, stock 40, partial-success DML", "A saves (stock 15); B gets 'Available: 15, Requested: 25'", PASS],
        [c("getSummary_returnsExpectedValuesAndItems"), "OrderSummaryControllerTest", "Summary values and item rows", PASS],
        [c("getSummary_nullOrderId_throwsException"), "OrderSummaryControllerTest", "AuraHandledException", PASS],
    ], "Apex test methods (run 707gK00001FuaCz)", ["34%", "26%", "30%", "10%"])
    d.table(["Class / trigger", "Lines covered", "Coverage", "Target"], [
        [c("OrderTrigger"), "1 / 1", "100%", "90% or higher"],
        [c("OrderTriggerHandler"), "68 / 75", "90.7%", "90% or higher"],
        [c("OrderSummaryController"), "28 / 29", "96.6%", "75% org minimum"],
        ["Org-wide", "97 / 105", "92%", ""],
    ], "Code coverage from the final test run", ["40%", "20%", "18%", "22%"])
    d.p("Final run " + c("707gK00001FuaCz") + ": all 8 test methods passed, 0 failed, 0 skipped "
        "(the CLI summary records this as 10/10 including the two @TestSetup executions). The same "
        "tests also ran during deployment " + c("0AfgK00000fBEo1SAG") + ". These results are taken "
        "from the project test log; they were not re-run when this report was generated.")

    # ---------------------------------------------------------------- 10 A9
    d.h1("SOQL, SOSL and GraphQL (A9)")
    d.p("Reference statements for the five tasks are saved in " + c("scripts/soql/A9_queries.soql")
        + " and " + c("scripts/apex/A9_sosl.apex") + " for re-running in the Developer Console when "
        "capturing screenshot A9_01. The exact statement text used in the original run was not saved "
        "in the project; the results below are from the test log.")
    d.table(["#", "Task", "Expected output", "Actual", "Result"], [
        ["1", "Orders with Net Amount >= 100,000", "ORD-1001 (127,300), ORD-1003 (114,750)", "Exact match, 2 rows", PASS],
        ["2", "Parent-to-child: accounts with their orders", "Apex: 1001, 1004 | BrightEdge: 1002, 1006 | Nova: 1003 | Orion: 1005", "Exact match, 4 rows", PASS],
        ["3", "Child-to-parent: items of ORD-1005", "Laptop Pro 14 qty 1 Orion | USB-C Dock qty 2 Orion", "Exact match, 2 rows", PASS],
        ["4", "COUNT and SUM(Total_Amount__c) by Status", "Shipped 3 / 311,500 | Submitted 2 / 123,000 | Cancelled 1 / 50,000", "Exact match, 3 groups", PASS],
        ["5", "SOSL: Nova in Account name fields", "Nova Healthcare (Healthcare)", "Exact match, 1 row", PASS],
    ], "A9 query results", ["5%", "25%", "38%", "20%", "12%"])
    d.code(
        "SELECT Name, Net_Amount__c FROM Order__c WHERE Net_Amount__c >= 100000 ORDER BY Name\n"
        "SELECT Name, (SELECT Name FROM Orders__r ORDER BY Name) FROM Account\n"
        "    WHERE Customer_Code__c != null ORDER BY Name\n"
        "SELECT Product__r.Name, Quantity__c, Order__r.Account__r.Name FROM Order_Item__c\n"
        "    WHERE Order__r.Name = 'ORD-1005'\n"
        "SELECT Status__c, COUNT(Id) orders, SUM(Total_Amount__c) total FROM Order__c GROUP BY Status__c\n"
        "FIND {Nova} IN NAME FIELDS RETURNING Account(Name, Industry)")
    d.h2("Written note: when to choose GraphQL")
    d.callout(
        "Choose the GraphQL API when a client such as an LWC (through lightning/uiGraphQLApi) or an "
        "external app needs several related objects in one round trip, with exactly the fields it "
        "asks for, built-in pagination and UI API security and caching. Choose SOQL for server-side "
        "Apex, aggregates and precise relational queries on known objects, and SOSL for text search "
        "across many objects and fields at once.")

    # ---------------------------------------------------------------- 11 A10
    d.h1("Reports, Dashboard and Sales Cloud (A10)")
    d.h2("Reports and dashboard")
    d.table(["Report / component", "Format", "Specification", "Expected output"], [
        ["High Value Orders", "Tabular", "Priority Label = High Value; Order, Account, Status, Net Amount", "2 rows: ORD-1001, ORD-1003"],
        ["Orders by Status", "Summary + donut", "Group by Status, sum Total Amount", "Shipped 3 / 311,500; Submitted 2 / 123,000; Cancelled 1 / 50,000"],
        ["Industry by Status", "Matrix", "Rows Account Industry, columns Status, record count", "IT Services: Shipped 1, Cancelled 1; Retail: Shipped 1, Submitted 1; Healthcare: Shipped 1; Education: Submitted 1"],
        ["Active Orders by Status", "Summary", "Source for dashboard donut, excludes Cancelled", "Shipped and Submitted only"],
        ["Active Revenue by Customer", "Summary", "Source for dashboard metric and bar, excludes Cancelled", "Apex 127,300; Nova 114,750; BrightEdge 85,500; Orion 76,000"],
        ["QuickDeal Sales Overview", "Dashboard", "Metric, donut, bar, table; runs as logged-in user (dynamic)", "Metric 403,550; table lists 2 High Value orders"],
    ], "A10 reports and dashboard (deployment 0AfgK00000fBMOzSAO)", ["22%", "14%", "32%", "32%"])
    d.p("The underlying figures are confirmed by the A9 aggregate query and the A2 control totals. "
        "The report and dashboard outputs themselves were not read back through the API; screenshots "
        "A10_01 to A10_04 are needed to evidence them.")
    d.h2("Sales Cloud touchpoint")
    d.table(["Check", "Expected", "Actual", "Result"], [
        ["Product2 and Standard Price Book entry", "Laptop Pro 14 at 65,000", "Created and verified", PASS],
        ["Lead conversion", "Account Zenith Logistics, Contact Kavya Rao, Opportunity Zenith Logistics - Laptop Refresh", "Conversion succeeded", PASS],
        ["Opportunity product", "10 x Laptop Pro 14, Amount 650,000, Stage Prospecting", "Amount 650,000.00, Prospecting", PASS],
        ["Campaign Nov Tech Refresh", "Active campaign with Kavya Rao as member", "Active, In Progress; member status Sent", PASS],
    ], "Sales Cloud checks", ["26%", "34%", "28%", "12%"])
    d.p("Order of steps: the log shows the campaign was created after the lead had been converted "
        "(the admin user first needed the Marketing User setting), and Kavya Rao was added as a "
        "contact member. The brief adds the lead to the campaign before conversion so that the member "
        "status carries over; the assessor may want this sequence noted.")

    # ---------------------------------------------------------------- 12 A11
    d.h1("Lightning Web Component and Record Page (A11)")
    d.table(["Component", "Implementation"], [
        ["Order_Record_Page", "Lightning record page for Order__c: Highlights Panel, Dynamic Forms details, Order Items related list, Cancel Order action, orderSummary LWC in the right sidebar. Activated as org default (desktop)"],
        ["Dynamic Forms rule", "Cancel_Reason__c visible only when Status = Cancelled"],
        ["orderSummary (LWC)", "@api recordId; @wire(getSummary); summary card (order, priority badge, item count, gross, discount, net) and lightning-datatable of items"],
        ["OrderSummaryController", "@AuraEnabled(cacheable=true) getSummary(orderId); queries WITH USER_MODE; returns item count, gross, discount, net, priority, status and item rows"],
    ], "A11 components (deployments 0AfgK00000fBEo1SAG and 0AfgK00000fAbZpSAK)", ["26%", "74%"])
    d.table(["Sample input", "Expected output", "Controller check", "UI evidence"], [
        ["Open ORD-1001", "ORD-1001 | High Value | Items 2 | Gross 134,000.00 | Discount 5% | Net 127,300.00; rows Laptop Pro 14 and Wireless Mouse", "Verified", PEND + " A11_01"],
        ["Open ORD-1002", "Standard, Items 2, Net 43,000.00; Cancel Reason hidden", "Not separately logged", PEND],
        ["Open ORD-1004", "Cancel Reason visible: Customer postponed purchase", "Verified", PEND + " A11_02"],
    ], "A11 checks", ["16%", "46%", "18%", "20%"])

    # ---------------------------------------------------------------- 13 A12
    d.h1("Deployment and AI Development Log (A12)")
    d.h2("Source control")
    d.p(f"The SFDX project is tracked in a local Git repository on {c('main')} with {commits} commits "
        "using conventional messages that name the assessment task. No remote is configured, so "
        "nothing has been pushed to GitHub.")
    log = git("log", "--format=%h|%ad|%s", "--date=short")
    rows = [[c(h), dt, E(s)] for h, dt, s in (ln.split("|", 2) for ln in log.splitlines() if ln.count("|") >= 2)]
    d.table(["Commit", "Date", "Message"], rows, "Git history (read at build time)", ["12%", "14%", "74%"])
    d.h2("Deployment log")
    d.table(["Task", "Action", "Deploy / job ID", "Result"], [
        ["A2 FLS", "Deploy QuickDeal_Admin_Access", c("0AfgK00000fAfn3SAC"), "Succeeded"],
        ["A3", "Validate, then deploy formulas and rules", c("0AfgK00000fANF7SAO") + " / " + c("0AfgK00000fA5lDSAS"), "Succeeded, 7/7"],
        ["A3 FLS", "Deploy formula field access", c("0AfgK00000fA3I0SAK"), "Succeeded"],
        ["A4", "Validate (first attempt)", c("0AfgK00000fAPNKSA4"), "Failed: muting and description length (fixed)"],
        ["A4", "Validate, then deploy security", c("0AfgK00000fA1w8SAC") + " / " + c("0AfgK00000fB3vpSAC"), "Succeeded"],
        ["A4+A5", "Three failed attempts (role access, layout column, related list field)", c("0AfgK00000fBAKbSAO") + ", " + c("0AfgK00000fAtusSAC") + ", " + c("0AfgK00000fAxePSAS"), "Failed, each fixed"],
        ["A4+A5", "Roles, profile, record types, layouts, tabs", c("0AfgK00000fAP7DSAW"), "Succeeded"],
        ["A7/A8/A11", "Apex and LWC (first attempt)", c("0AfgK00000fBDS9SAO"), "Failed: API 68 needs WITH USER_MODE (fixed)"],
        ["A7/A8/A11", "Apex, tests and LWC", c("0AfgK00000fBEo1SAG"), "Succeeded, 8/8 tests"],
        ["A6", "Flows, quick action, approval, email", c("0AfgK00000fBFQjSAO"), "Succeeded, 11/11"],
        ["A11", "Order_Record_Page", c("0AfgK00000fAbZpSAK"), "Succeeded"],
        ["A10", "Reports and dashboard (first attempt)", c("0AfgK00000fAZWPSA4"), "Failed: donut needed sortBy (fixed)"],
        ["A10", "Reports and dashboard", c("0AfgK00000fBMOzSAO"), "Succeeded, 8/8"],
        ["Final", "Apex test run", c("707gK00001FuaCz"), "All tests passed, 92% coverage"],
    ], "Deployments to the QuickDeal org (from QUICKDEAL_DEPLOYMENT_LOG.md)", ["12%", "38%", "30%", "20%"])
    d.callout(
        "<strong>Gap.</strong> The brief asks for a deployment to a <em>second</em> org or sandbox with "
        "the CLI output attached. All deployments above went to the single QuickDeal org; no "
        "second-org deployment has been made.", "warn")
    d.h2("Written note: Change Sets, VS Code / CLI and Copado")
    d.callout(
        "<strong>Change Sets</strong> are point-and-click deployments between connected orgs of the "
        "same production. They suit small admin changes but have no version control, no branching "
        "and no scripted, repeatable pipeline. <strong>VS Code with the Salesforce CLI</strong> "
        "deploys metadata from a Git-tracked source project; it supports validation-only deploys, "
        "test enforcement, code review and CI scripts, which is how this project was delivered. "
        "<strong>Copado</strong> is a Salesforce-native DevOps platform that layers user stories, "
        "pipelines, automated promotions between environments, conflict handling and quality gates "
        "over Git, and suits larger teams running coordinated release trains. Copado access was not "
        "provided for this project.")
    d.h2("AI-assisted development log (ADLC)")
    d.table(["ADLC stage", "Tool", "Prompt (summary)", "What the AI produced", "How it was checked and improved"], [
        ["Plan / Design", "Antigravity (Gemini)", "Inspect the existing org, find conflicts with A1 to A12 and confirm licences before changing anything", "Org inventory: no naming conflicts, licence counts, a missing field-access blocker", "Checked with Tooling API and FieldPermissions; added a dedicated admin permission set instead of changing unrelated metadata"],
        ["Build (A4)", "Antigravity (Gemini)", "Design Sales_Team and Sales_Manager_Access with Delete muted for both, Discount editable for managers, within the no-nested-PSG limit", "First draft left the manager group unmuted", "Validation deploy failed; added a dedicated manager muting set with Modify All muted; re-validated and checked effective permissions"],
        ["Build (A7, A8)", "Antigravity (Gemini)", "Bulkified after-update trigger and handler for R6: at most 2 SOQL, 1 DML, running stock map, custom exception; test class at 90%+ coverage", "Trigger, handler, exception and 6-method test class", "Deployed with tests; fixed the API 68 WITH USER_MODE error in the controller; confirmed 100% / 90.7% / 96.6% coverage"],
        ["Build / Test (A6, A10)", "Antigravity (Gemini)", "Build the flows, approval process, reports and dynamic dashboard, then verify with live test records", "Flows, approval process, 5 reports, dashboard, lead conversion script", "Fixed the missing donut sortBy and the Marketing User setting; verified tasks, approval and rejection; removed test records"],
        ["Deploy / Document", "Claude Code (VS Code extension)", "From the assessment PDF and project logs, build the final report, screenshot pack PDF and submission folder; do not fabricate screenshots or results, keep gaps visible", "Report and pack builders, A9 reference queries, submission folder", "Cross-checked each figure against the test and deployment logs; screenshots left pending; PDFs opened and page-counted programmatically"],
    ], "AI-assisted development log", ["12%", "12%", "26%", "22%", "28%"])
    d.callout(
        "<strong>Check before submitting.</strong> The assessment lists Claude in VS Code, Cursor, "
        "Agentforce Vibes and GitHub Copilot as examples of approved tools. Rows 1 to 4 used "
        "Antigravity (Gemini); confirm with the trainer that this tool is acceptable.", "warn")

    # ---------------------------------------------------------------- 14 evidence & gaps
    d.h1("Evidence Status and Remaining Gaps")
    d.h2("Screenshot tracker")
    rows = []
    for r in ev:
        st = '<span class="pill ok">Captured</span>' if r["Captured"] else PEND
        rows.append([r["ID"], E(r["Caption"]), c(r["FoundPath"] or r["RelativePath"]), st])
    d.table(["ID", "What the screenshot must show", "File", "Status"], rows,
            f"Screenshot evidence ({captured} of {total} captured at build time)",
            ["9%", "51%", "28%", "12%"], cls="small")
    d.h2("Remaining submission gaps")
    gaps = []
    if captured < total:
        gaps.append(["Screenshots", f"{total - captured} of {total} UI screenshots are not yet captured (read-only CLI captures are included as supporting evidence). The screenshot pack shows each UI slot as PENDING.", "Capture in the org, save with the listed filename, run scripts/build_final_submission.ps1"])
    gaps += [
        ["A12 second org", "No deployment to a second org or sandbox.", "Authorise a second org, run sf project deploy start, capture the output (A12_01)"],
        ["A12 Git link", "No remote repository; the submission needs a Git repository link.", "Create the remote and push once approved"],
        ["A6 Agentforce", "Agentforce for Admins use not recorded in the AI log.", "Use it to draft a flow element or formula, add a log row"],
        ["A2 load tools", "Bulk API via CLI used instead of Data Import Wizard and Data Loader.", "Confirm acceptability or repeat the loads with the named tools"],
        ["A10 campaign order", "Campaign created after lead conversion; member added as a contact.", "Note to assessor, or repeat with a fresh lead"],
        ["AI tool approval", "AI log rows 1 to 4 used Antigravity (Gemini).", "Confirm with the trainer"],
        ["Uncommitted files", "New report, pack and build scripts are not yet committed to Git.", "Review, then commit"],
    ]
    d.table(["Area", "Gap", "Action to close"], gaps, "Open items before final submission", ["18%", "44%", "38%"])

    # ---------------------------------------------------------------- appendices
    d.appendix("A", "Metadata Inventory")
    inv = metadata_inventory()
    d.table(["Folder", "Files", "Contents"], [[c(f), str(n), E(lbl)] for f, n, lbl in inv],
            "force-app/main/default inventory (counted at build time)", ["26%", "10%", "64%"])
    d.appendix("B", "Submission Package Contents")
    d.table(["Folder", "Contents"], [
        [c("01_Report"), "This report (PDF and HTML source)"],
        [c("02_Screenshot_Pack"), "Part A screenshot pack (PDF and HTML)"],
        [c("03_Source_Code"), "SFDX project: force-app, sfdx-project.json, config, scripts, tooling config"],
        [c("04_Documentation"), "Progress, implementation guide, test results, deployment log, checklists, screenshot tracker CSV"],
        [c("05_Data_CSV"), "Accounts.csv, Products.csv, Orders.csv, Order_Items.csv and the four Bulk API success files"],
        [c("06_Evidence"), "evidence/A1 to A12 folders with any captured screenshots, and cli/ with the verbatim CLI captures"],
        [c("MANIFEST.md"), "File list with sizes and SHA-256 hashes, and the open gaps"],
    ], "QuickDeal_Final_Submission folder", ["26%", "74%"])
    return d


# --------------------------------------------------------------------------- page assembly
CSS = """
@page { size: A4; margin: 20mm 16mm 18mm 16mm;
  @top-left { content: "QuickDeal | Part A Final Project Report"; font: 8pt "Segoe UI", Arial; color: #64748b; }
  @top-right { content: "LevelShift Trainee Mini Project"; font: 8pt "Segoe UI", Arial; color: #64748b; }
  @bottom-left { content: "Synthetic training data. Generated %GEN%"; font: 7.5pt "Segoe UI", Arial; color: #94a3b8; }
  @bottom-right { content: "Page " counter(page) " of " counter(pages); font: 8pt "Segoe UI", Arial; color: #334155; }
}
@page :first { margin: 0; @top-left { content: none; } @top-right { content: none; } @bottom-left { content: none; } @bottom-right { content: none; } }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 9.6pt; line-height: 1.5; color: #1b263b; margin: 0; }
.cover { height: 297mm; padding: 0; display: flex; flex-direction: column; background: #0b3954; color: #fff; page-break-after: always; }
.cover .band { height: 10mm; background: #d4a017; }
.cover .inner { padding: 34mm 22mm 0 22mm; flex: 1; }
.cover .kicker { color: #facc15; letter-spacing: 2px; font-size: 10pt; font-weight: 700; text-transform: uppercase; }
.cover h1 { font-size: 34pt; margin: 8mm 0 2mm; line-height: 1.1; border: none; color: #fff; }
.cover .sub { font-size: 15pt; color: #dbeafe; }
.cover .part { margin-top: 6mm; font-size: 12pt; color: #fde68a; }
.cover table { margin-top: 22mm; border-collapse: collapse; font-size: 10pt; width: 100%; }
.cover td { padding: 2.2mm 0; border-bottom: 1px solid #1e5a7e; color: #e2e8f0; vertical-align: top; }
.cover td:first-child { width: 42mm; color: #93c5fd; }
.cover .status { margin: 14mm 22mm 0; background: #fff7ed; color: #7c2d12; border-left: 5px solid #d97706; padding: 4mm 5mm; font-size: 9.5pt; border-radius: 2px; }
.cover .foot { padding: 0 22mm 12mm; font-size: 8.5pt; color: #94a3b8; }
.toc { page-break-after: always; }
.toc h1 { margin-top: 0; }
.toc .row { display: flex; align-items: baseline; font-size: 10pt; margin: 1.6mm 0; }
.toc .row.l2 { font-size: 9pt; margin-left: 7mm; color: #334155; margin-top: 0.8mm; margin-bottom: 0.8mm; }
.toc .row a { color: inherit; text-decoration: none; }
.toc .row.l1 a { font-weight: 600; color: #0b3954; }
.toc .dots { flex: 1; border-bottom: 1px dotted #94a3b8; margin: 0 2mm; transform: translateY(-1mm); }
.toc .pg { min-width: 8mm; text-align: right; }
h1 { font-size: 17pt; color: #0b3954; border-bottom: 2.5px solid #d4a017; padding-bottom: 1.5mm; margin: 0 0 4mm; }
h1.pb { page-break-before: always; }
h2 { font-size: 12pt; color: #104e73; margin: 6mm 0 2.5mm; page-break-after: avoid; }
p { margin: 0 0 3mm; text-align: justify; }
ul { margin: 0 0 3mm; padding-left: 6mm; } li { margin-bottom: 1mm; }
code { font-family: Consolas, "Courier New", monospace; font-size: 8.4pt; color: #0f3a5a; background: #f1f5f9; padding: 0 1mm; border-radius: 2px; }
table.t { width: 100%; border-collapse: collapse; margin: 2mm 0 5mm; font-size: 8.5pt; page-break-inside: auto; }
table.t caption { caption-side: bottom; text-align: left; font-size: 8pt; color: #475569; font-style: italic; padding-top: 1.5mm; }
table.t th { background: #0b3954; color: #fff; text-align: left; padding: 1.6mm 2mm; font-weight: 600; }
table.t td { border-bottom: 1px solid #e2e8f0; padding: 1.5mm 2mm; vertical-align: top; }
table.t tr:nth-child(even) td { background: #f8fafc; }
table.t tr { page-break-inside: avoid; }
table.t thead { display: table-header-group; }
table.small { font-size: 7.6pt; }
table.small code { font-size: 7pt; }
.pill { display: inline-block; font-size: 7.2pt; font-weight: 700; padding: 0.3mm 1.6mm; border-radius: 2mm; white-space: nowrap; }
.pill.ok { background: #dcfce7; color: #166534; }
.pill.warn { background: #fef3c7; color: #92400e; }
.pill.part { background: #e0e7ff; color: #3730a3; }
.pill.gap { background: #fee2e2; color: #991b1b; }
.callout { border-left: 4px solid #1d4ed8; background: #eff6ff; padding: 3mm 4mm; margin: 2mm 0 5mm; font-size: 9pt; page-break-inside: avoid; }
.callout.warn { border-color: #d97706; background: #fff7ed; color: #431407; }
pre.code { background: #0f172a; color: #e2e8f0; font-family: Consolas, monospace; font-size: 8pt; padding: 3mm 4mm; border-radius: 2px; white-space: pre-wrap; page-break-inside: avoid; margin: 2mm 0 4mm; }
figure.fig { margin: 3mm 0 5mm; page-break-inside: avoid; border: 1px solid #e2e8f0; padding: 3mm; }
figure.fig svg { width: 100%; height: auto; display: block; }
figure.fig figcaption { font-size: 8pt; color: #475569; font-style: italic; margin-top: 2mm; }
"""


def assemble(d: Doc, page_map: dict[str, int], ev: list[dict], gen: str) -> str:
    captured = sum(1 for r in ev if r["Captured"])
    author = git("config", "user.name") or "Trainee"
    toc_rows = []
    for level, text, anchor in d.toc:
        pg = page_map.get(anchor, "")
        toc_rows.append(
            f'<div class="row l{level}"><a href="#{anchor}">{E(text)}</a>'
            f'<span class="dots"></span><span class="pg">{pg}</span></div>'
        )
    cover = f"""
<section class="cover">
 <div class="band"></div>
 <div class="inner">
  <div class="kicker">LevelShift | Trainee Mini Project Assessment</div>
  <h1>QuickDeal</h1>
  <div class="sub">Sales Order &amp; Inventory Management System</div>
  <div class="part">Part A: Salesforce &mdash; Final Project Report (A1 to A12)</div>
  <table>
   <tr><td>Prepared by</td><td>{E(author)}</td></tr>
   <tr><td>Salesforce org</td><td>QuickDeal Developer Edition (00DgK00000hpzezUAA), API 68.0</td></tr>
   <tr><td>Project</td><td>SFDX project, local Git repository (branch main)</td></tr>
   <tr><td>Report generated</td><td>{E(gen)}</td></tr>
   <tr><td>Companion file</td><td>QuickDeal_PartA_Screenshot_Pack.pdf</td></tr>
  </table>
 </div>
 <div class="status"><strong>Evidence status:</strong> {captured} of {len(ev)} UI screenshots captured.
 Results in this report come from the project's test and deployment logs. Open items are listed in Section 14.</div>
 <div class="foot">All data in this report is synthetic training data from the assessment brief.</div>
</section>"""
    toc = f'<section class="toc"><h1>Table of Contents</h1>{"".join(toc_rows)}</section>'
    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
        "<title>QuickDeal Part A Final Project Report</title>"
        f"<style>{CSS.replace('%GEN%', gen)}</style></head><body>"
        f"{cover}{toc}<main>{''.join(d.parts)}</main></body></html>"
    )


def find_pages(pdf_path: Path, d: Doc) -> dict[str, int]:
    import io
    import time

    from pypdf import PdfReader  # type: ignore

    data = None
    for _ in range(40):  # new PDFs can be briefly locked by antivirus/DLP scanning
        try:
            data = pdf_path.read_bytes()
            break
        except PermissionError:
            time.sleep(1.5)
    if data is None:
        raise PermissionError(f"Could not read {pdf_path} (locked)")
    reader = PdfReader(io.BytesIO(data))
    texts = [re.sub(r"\s+", "", (pg.extract_text() or "")).lower() for pg in reader.pages]
    out: dict[str, int] = {}
    start = 2  # skip cover (0) and start searching after the first TOC page
    for level, text, anchor in d.toc:
        key = re.sub(r"\s+", "", html.unescape(text)).lower()
        for i in range(start, len(texts)):
            if key in texts[i]:
                out[anchor] = i + 1
                start = i  # headings appear in order
                break
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--edge", help="Path to msedge.exe or chrome.exe")
    ap.add_argument("--no-pdf", action="store_true", help="Write HTML only")
    ap.add_argument("--toc-from", help="First-pass PDF used to fill TOC page numbers (implies --no-pdf)")
    args = ap.parse_args()

    gen = datetime.now().strftime("%Y-%m-%d %H:%M")
    ev = evidence_rows()
    doc = build_body(ev)

    if args.toc_from:
        pages = find_pages(Path(args.toc_from), doc)
        HTML_OUT.write_text(assemble(doc, pages, ev, gen), encoding="utf-8")
        missing = [t for _, t, a in doc.toc if a not in pages]
        print(f"Written {HTML_OUT.name} with TOC page numbers: {len(pages)}/{len(doc.toc)} located")
        if missing:
            print("Not located: " + "; ".join(missing), file=sys.stderr)
        return 0

    HTML_OUT.write_text(assemble(doc, {}, ev, gen), encoding="utf-8")
    if args.no_pdf:
        print(f"Written {HTML_OUT.name} (PDF skipped)")
        return 0

    browser = find_browser(args.edge)
    if not browser:
        print("No Edge/Chrome found; HTML written only.", file=sys.stderr)
        return 2

    render_pdf(browser, HTML_OUT, PDF_OUT)
    try:
        pages = find_pages(PDF_OUT, doc)
    except ImportError:
        print("pypdf not installed: table of contents written without page numbers.", file=sys.stderr)
        pages = {}
    if pages:
        HTML_OUT.write_text(assemble(doc, pages, ev, gen), encoding="utf-8")
        render_pdf(browser, HTML_OUT, PDF_OUT)
        # Confirm numbers did not shift after inserting them.
        check = find_pages(PDF_OUT, doc)
        if check != pages:
            HTML_OUT.write_text(assemble(doc, check, ev, gen), encoding="utf-8")
            render_pdf(browser, HTML_OUT, PDF_OUT)
    missing = [t for _, t, a in doc.toc if a not in pages]
    print(f"Written {HTML_OUT.name} and {PDF_OUT.name}; TOC entries located: {len(pages)}/{len(doc.toc)}")
    if missing:
        print("Not located: " + "; ".join(missing), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
