"""Zero-dependency PDF 1.4 generator for the QuickDeal Part A Evidence Index Pack.
Never fabricates screenshots; lists all 29 required screenshot slots honestly as PENDING
until real images are captured in Salesforce and placed under evidence/A1..A12/.
"""
import csv
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence"
CSV_PATH = EVIDENCE / "SCREENSHOT_TRACKING_CHECKLIST.csv"
OUT_PDF = EVIDENCE / "QuickDeal_PartA_Evidence_Pack.pdf"


def esc(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
        .encode("latin-1", "replace")
        .decode("latin-1")
    )


class PdfBuilder:
    def __init__(self):
        self.pages = []
        self.current = []
        self.y = 800
        self.page_w = 595
        self.page_h = 842
        self.margin = 42

    def new_page(self):
        if self.current:
            self.pages.append("\n".join(self.current))
        self.current = []
        self.y = 795

    def ensure_space(self, needed: int):
        if self.y - needed < 50:
            self.new_page()

    def rect(self, x, y, w, h, fill_rgb):
        r, g, b = fill_rgb
        self.current.append(f"{r:.3f} {g:.3f} {b:.3f} rg {x:.1f} {y:.1f} {w:.1f} {h:.1f} re f")

    def text(self, x, y, s, font="F1", size=10, rgb=(0.11, 0.15, 0.23)):
        r, g, b = rgb
        self.current.append(f"BT /{font} {size} Tf {r:.3f} {g:.3f} {b:.3f} rg {x:.1f} {y:.1f} Td ({esc(s)}) Tj ET")

    def line(self, s, font="F1", size=9.5, step=13, indent=0, rgb=(0.11, 0.15, 0.23)):
        self.ensure_space(step)
        self.text(self.margin + indent, self.y, s, font=font, size=size, rgb=rgb)
        self.y -= step

    def wrap_line(self, s, max_chars=92, font="F1", size=9, step=12, indent=0, rgb=(0.15, 0.20, 0.28)):
        words = s.split()
        buf = []
        length = 0
        for w in words:
            if length + len(w) + (1 if buf else 0) > max_chars:
                self.line(" ".join(buf), font=font, size=size, step=step, indent=indent, rgb=rgb)
                buf = [w]
                length = len(w)
            else:
                buf.append(w)
                length += len(w) + (1 if buf else 0)
        if buf:
            self.line(" ".join(buf), font=font, size=size, step=step, indent=indent, rgb=rgb)

    def heading(self, s):
        self.ensure_space(30)
        self.y -= 8
        self.rect(self.margin, self.y - 4, self.page_w - 2 * self.margin, 18, (0.04, 0.22, 0.33))
        self.text(self.margin + 6, self.y, s, font="F2", size=10.5, rgb=(1, 1, 1))
        self.y -= 20

    def finish(self, out_path: Path):
        if self.current:
            self.pages.append("\n".join(self.current))

        objs = []
        objs.append("1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj")
        page_ids = []
        content_ids = []
        next_id = 5  # 3=F1, 4=F2
        for _ in self.pages:
            page_ids.append(next_id)
            content_ids.append(next_id + 1)
            next_id += 2
        kids = " ".join(f"{pid} 0 R" for pid in page_ids)
        objs.append(f"2 0 obj\n<< /Type /Pages /Kids [ {kids} ] /Count {len(page_ids)} >>\nendobj")
        objs.append("3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj")
        objs.append("4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj")

        for pid, cid, stream in zip(page_ids, content_ids, self.pages):
            data = stream.encode("latin-1", "replace")
            objs.append(
                f"{pid} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.page_w} {self.page_h}] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {cid} 0 R >>\nendobj"
            )
            objs.append(
                f"{cid} 0 obj\n<< /Length {len(data)} >>\nstream\n{stream}\nendstream\nendobj"
            )

        out = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for obj in objs:
            offsets.append(len(out))
            out.extend(obj.encode("latin-1", "replace"))
            out.extend(b"\n")
        xref_pos = len(out)
        out.extend(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
        out.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
        out.extend(
            (
                f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
                f"startxref\n{xref_pos}\n%%EOF\n"
            ).encode("latin-1")
        )
        out_path.write_bytes(bytes(out))


def main():
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    captured = sum(1 for r in rows if (ROOT / r["RelativePath"]).exists())
    pending = len(rows) - captured

    pdf = PdfBuilder()
    pdf.rect(0, 770, 595, 72, (0.04, 0.22, 0.33))
    pdf.rect(0, 764, 595, 6, (0.83, 0.63, 0.09))
    pdf.text(42, 808, "QuickDeal Electronics - Part A Evidence Pack", font="F2", size=19, rgb=(1, 1, 1))
    pdf.text(42, 786, "Sales Order & Inventory Management System | Salesforce Org: QuickDeal (00DgK00000hpzezUAA) | API 68.0", font="F1", size=9.5, rgb=(0.88, 0.93, 0.98))

    pdf.y = 740
    pdf.line(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}   |   UI Screenshots Captured: {captured}/{len(rows)}   |   Pending: {pending}", font="F2", size=9.5, rgb=(0.11, 0.15, 0.23))
    pdf.wrap_line(
        "INTEGRITY NOTICE: No screenshots have been fabricated. Authenticated Salesforce Lightning UI screenshots "
        "require an interactive browser session. Every pending item below is explicitly marked PENDING.",
        max_chars=95, font="F1", size=8.5, step=11, rgb=(0.57, 0.25, 0.05)
    )

    pdf.heading("1. Verified Implementation Status (A1 - A12)")
    summary = [
        ("A1", "Data Model & Relationships", "Completed", "Account.Customer_Code__c, Product__c, Order__c, Order_Item__c, roll-ups"),
        ("A2", "Data Management", "Completed", "4/6/6/11 rows imported (0 errors); Gross INR 484,500; Non-cancelled Net INR 403,550"),
        ("A3", "Formulas & Validation Rules", "Completed", "4 formulas verified; 3 validation rules (8/8 rollback tests passed)"),
        ("A4", "Security & Access Mgmt", "Completed", "3 roles, 3 users, muting on both PSGs, OWD Private, sharing rule, manual share ORD-1005"),
        ("A5", "Layouts & Record Types", "Completed", "Standard_Order (5), Bulk_Order (4), 2 layouts, compact layout, 3 tabs"),
        ("A6", "Flows & Approval Process", "Completed", "3 Active Flows, Cancel_Order action, High_Value_Order_Approval verified live"),
        ("A7/A8", "Apex Trigger, Handler & Tests", "Completed", "Run 707gK00001FuaCz: 10/10 passed, 92% org-wide (Trigger 100%, Handler 90.7%)"),
        ("A9", "SOQL, SOSL & GraphQL", "Completed", "All 5 queries matched expected outputs; GraphQL note in implementation guide"),
        ("A10", "Reports, Dashboard & Sales Cloud", "Completed", "5 reports, dynamic dashboard, Opp INR 650,000, Campaign 701gK000023ucsfQAA"),
        ("A11", "Lightning Page & LWC", "Completed", "Order_Record_Page activated as Org Default (LARGE); LWC controller verified live"),
        ("A12", "Deployment & ADLC Docs", "Partial", "Local Git initialized with commits; remote push & UI screenshot capture pending"),
    ]
    for sec, name, st, note in summary:
        pdf.line(f"{sec:<6} | {name:<30} | {st:<10} | {note}", font="F1", size=7.8, step=11.5)

    pdf.heading("2. Live orderSummary Controller Verification (ORD-1001 & ORD-1004)")
    pdf.line("ORD-1001 | High Value | Items=2 | Gross=134,000.00 | Disc=5.00% | Net=127,300.00 | Shipped | CancelReason=null", font="F1", size=8.2, step=12)
    pdf.line("   - Laptop Pro 14 (Qty 2 x 65,000.00 = 130,000.00) | Wireless Mouse (Qty 5 x 800.00 = 4,000.00)", font="F1", size=7.8, step=11)
    pdf.line("ORD-1004 | Standard   | Items=1 | Gross=50,000.00  | Disc=0.00% | Net=50,000.00  | Cancelled | Customer postponed purchase", font="F1", size=8.2, step=12)
    pdf.line("   - HD Webcam (Qty 20 x 2,500.00 = 50,000.00)", font="F1", size=7.8, step=11)

    pdf.heading("3. Screenshot Tracking Index (29 Required UI Screenshots)")
    for r in rows:
        p = ROOT / r["RelativePath"]
        status = "CAPTURED" if p.exists() else "PENDING"
        pdf.ensure_space(28)
        bg = (0.91, 0.99, 0.93) if p.exists() else (0.98, 0.98, 0.99)
        pdf.rect(pdf.margin, pdf.y - 18, pdf.page_w - 2 * pdf.margin, 24, bg)
        badge_rgb = (0.09, 0.40, 0.20) if p.exists() else (0.57, 0.25, 0.05)
        pdf.text(pdf.margin + 6, pdf.y - 4, f"[{status}] {r['ID']}  -  {r['RelativePath']}", font="F2", size=8.2, rgb=badge_rgb)
        pdf.text(pdf.margin + 6, pdf.y - 14, r["Caption"][:102], font="F1", size=7.5, rgb=(0.20, 0.25, 0.33))
        pdf.y -= 28

    pdf.heading("4. How to Embed Real Screenshots into This Pack")
    pdf.wrap_line(
        "Capture each screenshot from your authenticated QuickDeal Salesforce org and save it to the exact "
        "path shown above (evidence/A1..A12/). Then open evidence/QuickDeal_PartA_Evidence_Pack.html after "
        "running scripts/build_evidence_pack.ps1 and choose Print -> Save as PDF to produce the final visual PDF pack.",
        max_chars=96, font="F1", size=8.5, step=12
    )

    pdf.finish(OUT_PDF)
    print(f"Generated {OUT_PDF} ({OUT_PDF.stat().st_size} bytes) | Pages={len(pdf.pages)} | Captured={captured} Pending={pending}")


if __name__ == "__main__":
    main()
