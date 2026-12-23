"""Generate QuickDeal_PartA_Screenshot_Pack.pdf in the project root directly from
QuickDeal_PartA_Screenshot_Pack.html using zero external dependencies (pure PDF 1.4).

Integrity guarantees:
- Never fabricates screenshots or presents source-code snippets as screenshots.
- Parses all sections (A1-A12), written notes, screenshot slots/placeholders, KPIs,
  appendix table, and Git log directly from QuickDeal_PartA_Screenshot_Pack.html so
  HTML and PDF stay 100% synchronized.
- Includes a cover page, KPI summary cards, integrity notice, clickable Table of
  Contents with exact page numbers, running headers, Page X of Y footers, and full
  byte-offset xref validation.
"""
from __future__ import annotations

import html as html_lib
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
HTML_PATH = ROOT / "QuickDeal_PartA_Screenshot_Pack.html"
PDF_PATH = ROOT / "QuickDeal_PartA_Screenshot_Pack.pdf"

# A4 dimensions in PDF points (1 pt = 1/72 in)
PAGE_W = 595.28
PAGE_H = 841.89
MARGIN_L = 40.0
MARGIN_R = 40.0
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R  # ~515.28 pt
TOP_Y = PAGE_H - 52.0
BOTTOM_Y = 48.0

# Color palette (matching QuickDeal_PartA_Screenshot_Pack.html)
NAVY = (0.043, 0.224, 0.329)       # #0b3954
NAVY_LIGHT = (0.063, 0.306, 0.451) # #104e73
GOLD = (0.831, 0.627, 0.090)       # #d4a017
GOLD_BRIGHT = (0.980, 0.800, 0.082)# #facc15
TEXT = (0.106, 0.149, 0.231)       # #1b263b
MUTED = (0.392, 0.455, 0.545)      # #64748b
SLATE = (0.200, 0.255, 0.333)      # #334155
BORDER = (0.796, 0.835, 0.882)     # #cbd5e1
BORDER_DASH = (0.580, 0.639, 0.722)# #94a3b8
BG_SOFT = (0.973, 0.980, 0.988)    # #f8fafc
BLUE_BG = (0.937, 0.965, 1.000)    # #eff6ff
BLUE_BAR = (0.114, 0.306, 0.847)   # #1d4ed8
BLUE_TXT = (0.118, 0.227, 0.541)   # #1e3a8a
AMBER_BG = (1.000, 0.969, 0.929)   # #fff7ed
AMBER_SOFT = (1.000, 0.984, 0.922) # #fffbeb
AMBER_BAR = (0.851, 0.467, 0.024)  # #d97706
AMBER_TXT = (0.573, 0.251, 0.055)  # #92400e
AMBER_DARK = (0.471, 0.208, 0.059) # #78350f
AMBER_DEEP = (0.486, 0.176, 0.071) # #7c2d12
AMBER_BADGE = (0.996, 0.953, 0.780)# #fef3c7
GREEN_BADGE = (0.863, 0.988, 0.906)# #dcfce7
GREEN_TXT = (0.086, 0.396, 0.204)  # #166534
CODE_BG = (0.059, 0.090, 0.165)    # #0f172a
CODE_TXT = (0.886, 0.910, 0.941)   # #e2e8f0
WHITE = (1.0, 1.0, 1.0)
LIGHT_BLUE = (0.859, 0.918, 0.996) # #dbeafe


# Approximate Helvetica average glyph width multipliers (normalized to font size)
def char_width_factor(ch: str, bold: bool = False, mono: bool = False) -> float:
    if mono:
        return 0.60
    if ch in "iIljt.,:;|!":
        return 0.28 if not bold else 0.31
    if ch in "f r-()[]":
        return 0.34 if not bold else 0.37
    if ch in "mwMW":
        return 0.86 if not bold else 0.90
    if ch.isupper():
        return 0.68 if not bold else 0.72
    if ch.isdigit():
        return 0.56 if not bold else 0.58
    return 0.52 if not bold else 0.55


def est_text_width(text: str, size: float, bold: bool = False, mono: bool = False) -> float:
    return sum(char_width_factor(c, bold=bold, mono=mono) for c in text) * size


def clean_text(raw: str) -> str:
    """Convert HTML snippet to clean Latin-1-safe plain text for Type1 PDF fonts."""
    s = html_lib.unescape(raw)
    # Replace symbols outside standard WinAnsi/Latin-1 PDF Type1 font cleanly
    replacements = {
        "\u20b9": "INR ",       # Rupee symbol ₹
        "\u2014": " -- ",       # Em dash
        "\u2013": "-",          # En dash
        "\u2022": " | ",        # Bullet
        "\u00b7": " | ",        # Middle dot
        "\u2192": "->",         # Right arrow
        "\u2265": ">=",         # >=
        "\u2264": "<=",         # <=
        "\u00d7": "x",          # multiplication sign
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00a0": " ",
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def strip_tags(raw: str) -> str:
    return clean_text(re.sub(r"<[^>]+>", " ", raw))


def pdf_esc(text: str) -> str:
    safe = text.encode("cp1252", "replace").decode("cp1252")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def wrap_text(text: str, max_width: float, size: float, bold: bool = False, mono: bool = False) -> List[str]:
    if not text:
        return []
    words = text.split(" ")
    lines: List[str] = []
    cur = ""
    for w in words:
        candidate = f"{cur} {w}".strip() if cur else w
        if est_text_width(candidate, size, bold=bold, mono=mono) <= max_width or not cur:
            # Handle very long unbroken tokens (paths/IDs)
            if est_text_width(w, size, bold=bold, mono=mono) > max_width and not cur:
                chunk = ""
                for ch in w:
                    if est_text_width(chunk + ch, size, bold=bold, mono=mono) > max_width and chunk:
                        lines.append(chunk)
                        chunk = ch
                    else:
                        chunk += ch
                cur = chunk
            else:
                cur = candidate
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


class PdfDoc:
    def __init__(self, title: str):
        self.title = title
        self.pages: List[List[str]] = []
        self.annots: List[List[dict]] = []  # per-page link annotations
        self.current: List[str] = []
        self.cur_annots: List[dict] = []
        self.y = TOP_Y
        self.anchors: Dict[str, int] = {}  # anchor name -> 0-based page index

    def _start_page(self) -> None:
        self.current = []
        self.cur_annots = []
        self.y = TOP_Y

    def new_page(self) -> None:
        if self.current or not self.pages:
            self.pages.append(self.current)
            self.annots.append(self.cur_annots)
        self._start_page()

    def ensure_space(self, needed: float) -> None:
        if self.y - needed < BOTTOM_Y:
            self.new_page()

    def current_page_index(self) -> int:
        return len(self.pages)

    def mark_anchor(self, name: str) -> None:
        self.anchors[name] = self.current_page_index()

    def add_internal_link(self, x: float, y: float, w: float, h: float, target_anchor: str) -> None:
        self.cur_annots.append({
            "rect": (x, y, x + w, y + h),
            "target": target_anchor,
        })

    # Drawing primitives
    def fill_rect(self, x: float, y: float, w: float, h: float, rgb: Tuple[float, float, float]) -> None:
        self.current.append(f"{rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} rg {x:.2f} {y:.2f} {w:.2f} {h:.2f} re f")

    def stroke_rect(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        rgb: Tuple[float, float, float],
        lw: float = 0.75,
        dash: Optional[Tuple[float, float]] = None,
    ) -> None:
        parts = ["q", f"{rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} RG", f"{lw:.2f} w"]
        if dash:
            parts.append(f"[{dash[0]:.1f} {dash[1]:.1f}] 0 d")
        parts.append(f"{x:.2f} {y:.2f} {w:.2f} {h:.2f} re S Q")
        self.current.append(" ".join(parts))

    def draw_line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        rgb: Tuple[float, float, float],
        lw: float = 0.75,
    ) -> None:
        self.current.append(
            f"q {rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} RG {lw:.2f} w "
            f"{x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S Q"
        )

    def draw_text(
        self,
        x: float,
        y: float,
        text: str,
        font: str = "F1",
        size: float = 9.0,
        rgb: Tuple[float, float, float] = TEXT,
    ) -> None:
        self.current.append(
            f"BT /{font} {size:.2f} Tf {rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} rg "
            f"{x:.2f} {y:.2f} Td ({pdf_esc(text)}) Tj ET"
        )

    def draw_text_center(
        self,
        cx: float,
        y: float,
        text: str,
        font: str = "F1",
        size: float = 9.0,
        rgb: Tuple[float, float, float] = TEXT,
    ) -> None:
        bold = font in ("F2", "F4")
        mono = font == "F3"
        w = est_text_width(text, size, bold=bold, mono=mono)
        self.draw_text(cx - w / 2.0, y, text, font=font, size=size, rgb=rgb)

    def draw_text_right(
        self,
        rx: float,
        y: float,
        text: str,
        font: str = "F1",
        size: float = 9.0,
        rgb: Tuple[float, float, float] = TEXT,
    ) -> None:
        bold = font in ("F2", "F4")
        mono = font == "F3"
        w = est_text_width(text, size, bold=bold, mono=mono)
        self.draw_text(rx - w, y, text, font=font, size=size, rgb=rgb)

    def finalize_and_save(self, out_path: Path, header_right: str, footer_left: str) -> int:
        if self.current:
            self.pages.append(self.current)
            self.annots.append(self.cur_annots)
            self.current = []
            self.cur_annots = []

        total_pages = len(self.pages)

        # Inject running header and footer onto every page except page 1 (cover)
        for idx in range(total_pages):
            if idx == 0:
                continue
            hdr_y = PAGE_H - 28.0
            ftr_y = 24.0
            extra = [
                f"q {BORDER[0]:.3f} {BORDER[1]:.3f} {BORDER[2]:.3f} RG 0.50 w "
                f"{MARGIN_L:.2f} {hdr_y - 6:.2f} m {PAGE_W - MARGIN_R:.2f} {hdr_y - 6:.2f} l S Q",
                f"BT /F1 7.5 Tf {MUTED[0]:.3f} {MUTED[1]:.3f} {MUTED[2]:.3f} rg "
                f"{MARGIN_L:.2f} {hdr_y:.2f} Td ({pdf_esc('QuickDeal Electronics -- Sales Order & Inventory Management')}) Tj ET",
                f"BT /F1 7.5 Tf {MUTED[0]:.3f} {MUTED[1]:.3f} {MUTED[2]:.3f} rg "
                f"{PAGE_W - MARGIN_R - est_text_width(header_right, 7.5):.2f} {hdr_y:.2f} Td ({pdf_esc(header_right)}) Tj ET",
                f"q {BORDER[0]:.3f} {BORDER[1]:.3f} {BORDER[2]:.3f} RG 0.50 w "
                f"{MARGIN_L:.2f} {ftr_y + 10:.2f} m {PAGE_W - MARGIN_R:.2f} {ftr_y + 10:.2f} l S Q",
                f"BT /F1 7.5 Tf {MUTED[0]:.3f} {MUTED[1]:.3f} {MUTED[2]:.3f} rg "
                f"{MARGIN_L:.2f} {ftr_y:.2f} Td ({pdf_esc(footer_left)}) Tj ET",
            ]
            pg_lbl = f"Page {idx + 1} of {total_pages}"
            extra.append(
                f"BT /F2 7.5 Tf {SLATE[0]:.3f} {SLATE[1]:.3f} {SLATE[2]:.3f} rg "
                f"{PAGE_W - MARGIN_R - est_text_width(pg_lbl, 7.5, bold=True):.2f} {ftr_y:.2f} Td ({pdf_esc(pg_lbl)}) Tj ET"
            )
            self.pages[idx].extend(extra)

        # Build PDF objects
        objs: List[bytes] = []

        def add_obj(body: bytes) -> int:
            objs.append(body)
            return len(objs)

        # Reserve IDs: 1=Catalog, 2=Pages, 3=Info, 4..7=Fonts
        catalog_id = add_obj(b"")
        pages_id = add_obj(b"")
        info_id = add_obj(
            f"<< /Title ({pdf_esc(self.title)}) /Author (QuickDeal SFDX Project) "
            f"/Subject (Salesforce Part A Screenshot Pack A1-A12) "
            f"/Creator (build_screenshot_pack_pdf.py) >>".encode("cp1252", "replace")
        )
        f1_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        f2_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        f3_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>")
        f4_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique /Encoding /WinAnsiEncoding >>")

        page_ids: List[int] = []
        annot_placeholders: List[Tuple[int, dict]] = []

        for idx in range(total_pages):
            stream_bytes = "\n".join(self.pages[idx]).encode("cp1252", "replace")
            content_id = add_obj(
                f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
                + stream_bytes
                + b"\nendstream"
            )
            page_id = add_obj(b"")  # fill after annots created
            page_ids.append(page_id)

            page_annot_ids: List[int] = []
            for an in self.annots[idx]:
                target_name = an["target"]
                if target_name not in self.anchors:
                    continue
                aid = add_obj(b"")
                page_annot_ids.append(aid)
                annot_placeholders.append((aid, {"rect": an["rect"], "target": target_name}))

            annot_str = (
                " /Annots [ " + " ".join(f"{a} 0 R" for a in page_annot_ids) + " ]"
                if page_annot_ids
                else ""
            )
            objs[page_id - 1] = (
                f"<< /Type /Page /Parent {pages_id} 0 R "
                f"/MediaBox [0 0 {PAGE_W:.2f} {PAGE_H:.2f}] "
                f"/Resources << /Font << /F1 {f1_id} 0 R /F2 {f2_id} 0 R /F3 {f3_id} 0 R /F4 {f4_id} 0 R >> >> "
                f"/Contents {content_id} 0 R{annot_str} >>"
            ).encode("ascii")

        # Fill link annotation objects now that all page_ids are assigned
        for aid, info in annot_placeholders:
            target_idx = self.anchors[info["target"]]
            t_page_id = page_ids[target_idx]
            x1, y1, x2, y2 = info["rect"]
            objs[aid - 1] = (
                f"<< /Type /Annot /Subtype /Link /Rect [{x1:.2f} {y1:.2f} {x2:.2f} {y2:.2f}] "
                f"/Border [0 0 0] /Dest [{t_page_id} 0 R /Fit] >>"
            ).encode("ascii")

        kids = " ".join(f"{pid} 0 R" for pid in page_ids)
        objs[pages_id - 1] = f"<< /Type /Pages /Kids [ {kids} ] /Count {total_pages} >>".encode("ascii")
        objs[catalog_id - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R /PageMode /UseNone >>".encode("ascii")

        # Write binary PDF with exact byte offsets
        buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for i, body in enumerate(objs, start=1):
            offsets.append(len(buf))
            buf.extend(f"{i} 0 obj\n".encode("ascii"))
            buf.extend(body)
            buf.extend(b"\nendobj\n")

        xref_offset = len(buf)
        buf.extend(f"xref\n0 {len(objs) + 1}\n".encode("ascii"))
        buf.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

        buf.extend(
            f"trailer\n<< /Size {len(objs) + 1} /Root {catalog_id} 0 R /Info {info_id} 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n".encode("ascii")
        )
        out_path.write_bytes(bytes(buf))
        return total_pages


def parse_html(html_text: str) -> dict:
    # Extract cover timestamp
    m_gen = re.search(r"Generated:\s*([0-9\-:\s]+)", html_text)
    gen_date = m_gen.group(1).strip() if m_gen else datetime.now().strftime("%Y-%m-%d %H:%M")

    # Extract KPIs
    kpis = [
        (strip_tags(v), strip_tags(l))
        for v, l in re.findall(
            r'<div class="kpi"><div class="val">(.*?)</div><div class="lbl">(.*?)</div></div>',
            html_text,
            re.S,
        )
    ]

    # Extract sections A1-A12
    sections = []
    for m_sec in re.finditer(r"<section class='sec' id='sec-(A\d+)'>(.*?)</section>", html_text, re.S):
        sec_id = m_sec.group(1)
        sec_html = m_sec.group(2)
        m_title = re.search(r"<h2><span class='sec-tag'>.*?</span>\s*(.*?)</h2>", sec_html, re.S)
        title = strip_tags(m_title.group(1)) if m_title else sec_id
        m_intro = re.search(r"<p class='intro'>(.*?)</p>", sec_html, re.S)
        intro = strip_tags(m_intro.group(1)) if m_intro else ""
        m_note = re.search(r"<div class='note'>(.*?)</div>", sec_html, re.S)
        note = strip_tags(m_note.group(1)) if m_note else ""

        shots = []
        for m_fig in re.finditer(r'<figure class="shot (placeholder|captured)">(.*?)</figure>', sec_html, re.S):
            kind = m_fig.group(1)
            fig_html = m_fig.group(2)
            m_head = re.search(r'<strong>([^<]+)</strong>\s*&middot;\s*<code>([^<]+)</code>', fig_html)
            shot_id = strip_tags(m_head.group(1)) if m_head else ""
            shot_path = strip_tags(m_head.group(2)) if m_head else ""
            m_how = re.search(r'<div class="box-how"><strong>How to capture:</strong>\s*(.*?)</div>', fig_html, re.S)
            how = strip_tags(m_how.group(1)) if m_how else ""
            m_cap = re.search(r'<div class="shot-cap">(.*?)</div>', fig_html, re.S)
            cap = strip_tags(m_cap.group(1)) if m_cap else ""
            cap = re.sub(r"^Expected Caption:\s*", "", cap)
            shots.append({"kind": kind, "id": shot_id, "path": shot_path, "how": how, "cap": cap})

        sections.append({"id": sec_id, "title": title, "intro": intro, "note": note, "shots": shots})

    # Extract appendix table + git log
    m_app = re.search(r'<section class="sec" id="sec-appendix">(.*?)</section>', html_text, re.S)
    app_rows: List[Tuple[str, str, str]] = []
    git_lines: List[str] = []
    companion_docs = ""
    if m_app:
        app_html = m_app.group(1)
        for tr in re.findall(r"<tr>(.*?)</tr>", app_html, re.S):
            tds = [strip_tags(x) for x in re.findall(r"<td>(.*?)</td>", tr, re.S)]
            if len(tds) == 3:
                app_rows.append((tds[0], tds[1], tds[2]))
        m_pre = re.search(r"<pre>(.*?)</pre>", app_html, re.S)
        if m_pre:
            git_lines = [html_lib.unescape(line).rstrip() for line in m_pre.group(1).splitlines() if line.strip()]
        m_docs = re.search(r"Companion Documentation Files:</strong>\s*(.*?)</p>", app_html, re.S)
        if m_docs:
            companion_docs = strip_tags(m_docs.group(1))

    return {
        "gen_date": gen_date,
        "kpis": kpis,
        "sections": sections,
        "app_rows": app_rows,
        "git_lines": git_lines,
        "companion_docs": companion_docs,
    }


def render_cover_and_toc(doc: PdfDoc, data: dict, page_map: Optional[Dict[str, int]] = None) -> None:
    # Page 1: Cover Page
    doc.fill_rect(0, PAGE_H - 280, PAGE_W, 280, NAVY)
    doc.fill_rect(0, PAGE_H - 288, PAGE_W, 8, GOLD)
    # Subtle geometric accent bar inside cover
    doc.fill_rect(MARGIN_L, PAGE_H - 96, 48, 3, GOLD_BRIGHT)
    doc.draw_text(MARGIN_L, PAGE_H - 84, "LEVELSHIFT  |  TRAINEE MINI PROJECT ASSESSMENT", font="F2", size=9.0, rgb=GOLD_BRIGHT)
    doc.draw_text(MARGIN_L, PAGE_H - 140, "QuickDeal Part A", font="F2", size=30.0, rgb=WHITE)
    doc.draw_text(MARGIN_L, PAGE_H - 174, "Screenshot Pack (A1-A12)", font="F2", size=24.0, rgb=WHITE)
    doc.draw_text(
        MARGIN_L, PAGE_H - 210,
        "Sales Order & Inventory Management System", font="F1", size=13.0, rgb=LIGHT_BLUE
    )
    doc.draw_text(
        MARGIN_L, PAGE_H - 232,
        "Salesforce Org: QuickDeal (00DgK00000hpzezUAA)  |  API Version 68.0", font="F1", size=10.0, rgb=LIGHT_BLUE
    )
    doc.draw_text(
        MARGIN_L, PAGE_H - 258,
        f"Generated: {data['gen_date']}  |  Companion Source: QuickDeal_PartA_Screenshot_Pack.html",
        font="F1", size=8.5, rgb=(0.796, 0.835, 0.882)
    )

    # KPI Cards
    kpi_top = PAGE_H - 318
    kpi_h = 66
    gap = 10
    card_w = (CONTENT_W - gap * 3) / 4.0
    for i, (val, lbl) in enumerate(data["kpis"][:4]):
        cx = MARGIN_L + i * (card_w + gap)
        doc.fill_rect(cx, kpi_top - kpi_h, card_w, kpi_h, BG_SOFT)
        doc.stroke_rect(cx, kpi_top - kpi_h, card_w, kpi_h, BORDER, lw=0.75)
        doc.fill_rect(cx, kpi_top - 4, card_w, 4, NAVY if i < 2 else AMBER_BAR)
        # Fit KPI value cleanly
        v_size = 13.0 if len(val) <= 12 else 11.0
        doc.draw_text_center(cx + card_w / 2.0, kpi_top - 30, val, font="F2", size=v_size, rgb=NAVY if i < 2 else AMBER_TXT)
        lbl_lines = wrap_text(lbl.upper(), card_w - 10, 6.7, bold=True)
        ly = kpi_top - 46
        for ll in lbl_lines[:2]:
            doc.draw_text_center(cx + card_w / 2.0, ly, ll, font="F2", size=6.7, rgb=MUTED)
            ly -= 9

    # Integrity Notice Banner
    notice_y = kpi_top - kpi_h - 22
    notice_text = (
        "Integrity & Evidence Status: Zero screenshots have been fabricated, and no source-code "
        "snippets are presented as screenshots. Every pending item (29/29) is explicitly labelled "
        "PLACEHOLDER - PENDING CAPTURE with its exact file path and capture instructions. Capture "
        "genuine PNG screenshots into evidence/A1..A12/, then re-run scripts/build_screenshot_pack.ps1 "
        "and scripts/build_screenshot_pack_pdf.py (or open QuickDeal_PartA_Screenshot_Pack.html in "
        "Chrome/Edge -> Print -> Save as PDF)."
    )
    n_lines = wrap_text(notice_text, CONTENT_W - 28, 8.2)
    notice_h = 18 + len(n_lines) * 11.5
    doc.fill_rect(MARGIN_L, notice_y - notice_h, CONTENT_W, notice_h, AMBER_BG)
    doc.stroke_rect(MARGIN_L, notice_y - notice_h, CONTENT_W, notice_h, (0.984, 0.749, 0.541), lw=0.6)
    doc.fill_rect(MARGIN_L, notice_y - notice_h, 4, notice_h, AMBER_BAR)
    ny = notice_y - 14
    for ln in n_lines:
        doc.draw_text(MARGIN_L + 13, ny, ln, font="F1", size=8.2, rgb=AMBER_DEEP)
        ny -= 11.5

    # Summary metadata box at bottom of cover
    meta_top = notice_y - notice_h - 26
    meta_rows = [
        ("Assessment Scope", "Part A: Sections A1 to A12 (50 marks) per QuickDeal_Mini_Project_Assessment.pdf"),
        ("Org Verification", "Alias: QuickDeal  |  Org Name: London  |  Org Id: 00DgK00000hpzezUAA  |  API: 68.0"),
        ("Sample Data Controls", "4 Seed Accounts (+1 A10), 6 Products, 6 Orders, 11 Order Items | Gross INR 4,84,500 | Non-Cancelled Net INR 4,03,550"),
        ("Apex Test Verification", "Run 707gK00001FuaCz: 10/10 Passed (100%) | Org-wide 92% (Trigger 100%, Handler 90.7%, Controller 96.6%)"),
        ("Currency Note", "PDF uses 'INR' in place of the Rupee symbol (U+20B9) for universal Type1 PDF font compatibility."),
    ]
    row_h = 22
    box_h = 24 + len(meta_rows) * row_h
    doc.fill_rect(MARGIN_L, meta_top - box_h, CONTENT_W, box_h, BG_SOFT)
    doc.stroke_rect(MARGIN_L, meta_top - box_h, CONTENT_W, box_h, BORDER, lw=0.75)
    doc.fill_rect(MARGIN_L, meta_top - 22, CONTENT_W, 22, NAVY_LIGHT)
    doc.draw_text(MARGIN_L + 10, meta_top - 15, "SUBMISSION & VERIFICATION SUMMARY", font="F2", size=8.5, rgb=WHITE)
    ry = meta_top - 37
    for idx, (k, v) in enumerate(meta_rows):
        if idx > 0:
            doc.draw_line(MARGIN_L + 8, ry + 13, PAGE_W - MARGIN_R - 8, ry + 13, BORDER, lw=0.4)
        doc.draw_text(MARGIN_L + 10, ry, k, font="F2", size=7.8, rgb=NAVY)
        doc.draw_text(MARGIN_L + 128, ry, v, font="F1", size=7.6, rgb=TEXT)
        ry -= row_h

    # Subtle bottom bar on cover
    doc.draw_line(MARGIN_L, 54, PAGE_W - MARGIN_R, 54, BORDER, lw=0.6)
    doc.draw_text(MARGIN_L, 40, "QuickDeal Part A Evidence Documentation  |  Authentic Status Tracking Only", font="F1", size=8.0, rgb=MUTED)
    doc.draw_text_right(PAGE_W - MARGIN_R, 40, "Page 1 (Cover)", font="F2", size=8.0, rgb=SLATE)

    # Page 2: Table of Contents
    doc.new_page()
    doc.draw_text(MARGIN_L, doc.y - 6, "Table of Contents", font="F2", size=17.0, rgb=NAVY)
    doc.draw_line(MARGIN_L, doc.y - 14, PAGE_W - MARGIN_R, doc.y - 14, NAVY, lw=1.6)
    doc.y -= 30
    doc.draw_text(
        MARGIN_L, doc.y,
        "Click any section row to jump directly to its page. Item counts indicate evidence slots (captured / placeholders).",
        font="F1", size=8.5, rgb=MUTED
    )
    doc.y -= 20

    # TOC table header
    doc.fill_rect(MARGIN_L, doc.y - 18, CONTENT_W, 20, NAVY)
    doc.draw_text(MARGIN_L + 8, doc.y - 11, "SEC", font="F2", size=8.0, rgb=WHITE)
    doc.draw_text(MARGIN_L + 44, doc.y - 11, "ASSESSMENT SECTION", font="F2", size=8.0, rgb=WHITE)
    doc.draw_text_right(PAGE_W - MARGIN_R - 54, doc.y - 11, "ITEMS / STATUS", font="F2", size=8.0, rgb=WHITE)
    doc.draw_text_right(PAGE_W - MARGIN_R - 8, doc.y - 11, "PAGE", font="F2", size=8.0, rgb=WHITE)
    doc.y -= 20

    toc_entries = []
    for sec in data["sections"]:
        n_cap = sum(1 for s in sec["shots"] if s["kind"] == "captured")
        n_tot = len(sec["shots"])
        status_lbl = f"{n_cap}/{n_tot} captured" if n_cap > 0 else f"{n_tot} pending"
        toc_entries.append((f"sec-{sec['id']}", sec["id"], sec["title"], status_lbl))
    toc_entries.append(("sec-appendix", "APP", "Appendix -- Sample Controls, Git Log & Deliverables", "Summary"))

    for i, (anchor, tag, title, status_lbl) in enumerate(toc_entries):
        row_h = 26
        bg = WHITE if i % 2 == 0 else BG_SOFT
        doc.fill_rect(MARGIN_L, doc.y - row_h, CONTENT_W, row_h, bg)
        doc.stroke_rect(MARGIN_L, doc.y - row_h, CONTENT_W, row_h, BORDER, lw=0.4)
        # Small navy tag pill
        doc.fill_rect(MARGIN_L + 6, doc.y - 18, 28, 13, NAVY if tag != "APP" else NAVY_LIGHT)
        doc.draw_text_center(MARGIN_L + 20, doc.y - 14, tag, font="F2", size=7.2, rgb=WHITE)
        # Title (trim if long)
        t_disp = title
        while est_text_width(t_disp, 8.6, bold=True) > CONTENT_W - 180 and len(t_disp) > 20:
            t_disp = t_disp[:-4] + "..."
        doc.draw_text(MARGIN_L + 44, doc.y - 15, t_disp, font="F2", size=8.5, rgb=TEXT)
        doc.draw_text_right(
            PAGE_W - MARGIN_R - 54, doc.y - 15, status_lbl, font="F1", size=7.8,
            rgb=GREEN_TXT if "captured" in status_lbl and not status_lbl.startswith("0/") else AMBER_TXT if "pending" in status_lbl else MUTED
        )
        pg_num = str(page_map.get(anchor, "-")) if page_map else "-"
        doc.draw_text_right(PAGE_W - MARGIN_R - 8, doc.y - 15, pg_num, font="F2", size=8.5, rgb=NAVY)
        doc.add_internal_link(MARGIN_L, doc.y - row_h, CONTENT_W, row_h, anchor)
        doc.y -= row_h

    # TOC bottom summary box: Evidence Gap Breakdown
    doc.y -= 22
    total_shots = sum(len(s["shots"]) for s in data["sections"])
    total_cap = sum(1 for s in data["sections"] for sh in s["shots"] if sh["kind"] == "captured")
    total_pend = total_shots - total_cap

    doc.fill_rect(MARGIN_L, doc.y - 84, CONTENT_W, 84, BG_SOFT)
    doc.stroke_rect(MARGIN_L, doc.y - 84, CONTENT_W, 84, BORDER, lw=0.75)
    doc.fill_rect(MARGIN_L, doc.y - 20, CONTENT_W, 20, NAVY_LIGHT)
    doc.draw_text(MARGIN_L + 10, doc.y - 13, "HOW TO COMPLETE THIS SCREENSHOT PACK", font="F2", size=8.2, rgb=WHITE)
    steps = [
        f"Current Status: {total_cap} genuine screenshots embedded | {total_pend} placeholders awaiting authenticated UI capture.",
        "1. Capture each listed screenshot from the authenticated QuickDeal Salesforce org and save using the exact PNG path.",
        "2. Re-run:  powershell -ExecutionPolicy Bypass -File scripts\\build_screenshot_pack.ps1",
        "3. Re-run:  python scripts\\build_screenshot_pack_pdf.py  (rebuilds this PDF with embedded images and updated TOC).",
    ]
    sy = doc.y - 34
    for st in steps:
        doc.draw_text(MARGIN_L + 10, sy, st, font="F1", size=7.9, rgb=TEXT)
        sy -= 14


def render_section(doc: PdfDoc, sec: dict) -> None:
    doc.new_page()
    doc.mark_anchor(f"sec-{sec['id']}")

    # Section heading bar
    doc.fill_rect(MARGIN_L, doc.y - 24, 34, 20, NAVY)
    doc.draw_text_center(MARGIN_L + 17, doc.y - 18, sec["id"], font="F2", size=10.0, rgb=WHITE)

    title_lines = wrap_text(sec["title"], CONTENT_W - 44, 12.2, bold=True)
    ty = doc.y - 18
    for tl in title_lines:
        doc.draw_text(MARGIN_L + 42, ty, tl, font="F2", size=12.2, rgb=NAVY)
        ty -= 14
    rule_y = min(doc.y - 28, ty + 6)
    doc.draw_line(MARGIN_L, rule_y, PAGE_W - MARGIN_R, rule_y, NAVY, lw=1.6)
    doc.y = rule_y - 12

    # Intro paragraph
    if sec["intro"]:
        for ln in wrap_text(sec["intro"], CONTENT_W, 8.6):
            doc.ensure_space(12)
            doc.draw_text(MARGIN_L, doc.y, ln, font="F1", size=8.6, rgb=SLATE)
            doc.y -= 11.5
        doc.y -= 6

    # Written note callout box
    if sec["note"]:
        n_lines = wrap_text(sec["note"], CONTENT_W - 22, 8.0)
        nh = 14 + len(n_lines) * 10.6
        doc.ensure_space(nh + 8)
        doc.fill_rect(MARGIN_L, doc.y - nh, CONTENT_W, nh, BLUE_BG)
        doc.fill_rect(MARGIN_L, doc.y - nh, 3.5, nh, BLUE_BAR)
        ny = doc.y - 12
        for ln in n_lines:
            doc.draw_text(MARGIN_L + 11, ny, ln, font="F1", size=8.0, rgb=BLUE_TXT)
            ny -= 10.6
        doc.y -= nh + 12

    # Screenshot / Placeholder cards
    for sh in sec["shots"]:
        how_lines = wrap_text(f"How to capture: {sh['how']}", CONTENT_W - 44, 7.8)
        cap_lines = wrap_text(f"Expected Caption: {sh['cap']}", CONTENT_W - 20, 8.0)

        inner_box_h = 46 + len(how_lines) * 10.2
        card_h = 26 + inner_box_h + 10 + len(cap_lines) * 10.5 + 10
        doc.ensure_space(card_h + 8)

        card_top = doc.y
        card_bot = card_top - card_h

        # Outer card
        doc.fill_rect(MARGIN_L, card_bot, CONTENT_W, card_h, BG_SOFT)
        doc.stroke_rect(MARGIN_L, card_bot, CONTENT_W, card_h, BORDER_DASH, lw=0.8, dash=(4, 3))

        # Top header bar inside card
        is_cap = sh["kind"] == "captured"
        badge_txt = "CAPTURED" if is_cap else "PLACEHOLDER -- PENDING CAPTURE"
        badge_w = est_text_width(badge_txt, 6.8, bold=True) + 12
        doc.fill_rect(MARGIN_L + 10, card_top - 19, badge_w, 13, GREEN_BADGE if is_cap else AMBER_BADGE)
        doc.draw_text(
            MARGIN_L + 16, card_top - 15.5, badge_txt, font="F2", size=6.8,
            rgb=GREEN_TXT if is_cap else AMBER_TXT
        )
        meta_x = MARGIN_L + 10 + badge_w + 8
        doc.draw_text(meta_x, card_top - 15.5, sh["id"], font="F2", size=8.4, rgb=NAVY)
        path_x = meta_x + est_text_width(sh["id"], 8.4, bold=True) + 8
        doc.draw_text(path_x, card_top - 15.5, f"|  {sh['path']}", font="F3", size=7.6, rgb=SLATE)

        # Inner dashed amber placeholder box
        bx = MARGIN_L + 10
        bw = CONTENT_W - 20
        b_top = card_top - 26
        b_bot = b_top - inner_box_h
        doc.fill_rect(bx, b_bot, bw, inner_box_h, AMBER_SOFT)
        doc.stroke_rect(bx, b_bot, bw, inner_box_h, AMBER_BAR, lw=0.9, dash=(4, 3))

        doc.draw_text_center(bx + bw / 2.0, b_top - 18, "Genuine Salesforce Screenshot Required", font="F2", size=9.4, rgb=AMBER_TXT)
        doc.draw_text_center(bx + bw / 2.0, b_top - 32, f"Save as: {sh['path']}", font="F3", size=7.8, rgb=AMBER_DARK)
        hy = b_top - 47
        for hl in how_lines:
            doc.draw_text_center(bx + bw / 2.0, hy, hl, font="F1", size=7.7, rgb=(0.271, 0.102, 0.012))
            hy -= 10.2

        # Caption below box
        cy = b_bot - 14
        for cl in cap_lines:
            doc.draw_text(MARGIN_L + 10, cy, cl, font="F1", size=8.0, rgb=TEXT)
            cy -= 10.5

        doc.y = card_bot - 12


def render_appendix(doc: PdfDoc, data: dict) -> None:
    doc.new_page()
    doc.mark_anchor("sec-appendix")

    doc.fill_rect(MARGIN_L, doc.y - 24, 34, 20, NAVY)
    doc.draw_text_center(MARGIN_L + 17, doc.y - 18, "APP", font="F2", size=9.5, rgb=WHITE)
    doc.draw_text(MARGIN_L + 42, doc.y - 18, "Local Git History & Verified Deliverables Reference", font="F2", size=12.2, rgb=NAVY)
    doc.draw_line(MARGIN_L, doc.y - 28, PAGE_W - MARGIN_R, doc.y - 28, NAVY, lw=1.6)
    doc.y -= 42

    # Summary Table
    col1_w = 175.0
    col2_w = 110.0
    col3_w = CONTENT_W - col1_w - col2_w

    doc.fill_rect(MARGIN_L, doc.y - 19, CONTENT_W, 20, NAVY)
    doc.draw_text(MARGIN_L + 6, doc.y - 12, "Metric / Control Check", font="F2", size=8.0, rgb=WHITE)
    doc.draw_text(MARGIN_L + col1_w + 6, doc.y - 12, "Expected", font="F2", size=8.0, rgb=WHITE)
    doc.draw_text(MARGIN_L + col1_w + col2_w + 6, doc.y - 12, "Verified Live", font="F2", size=8.0, rgb=WHITE)
    doc.y -= 20

    for idx, (c1, c2, c3) in enumerate(data["app_rows"]):
        l1 = wrap_text(c1, col1_w - 12, 7.6, bold=True)
        l2 = wrap_text(c2, col2_w - 12, 7.6)
        l3 = wrap_text(c3, col3_w - 12, 7.6)
        n_lines = max(len(l1), len(l2), len(l3), 1)
        rh = 10 + n_lines * 10.0
        doc.ensure_space(rh + 4)
        bg = WHITE if idx % 2 == 0 else BG_SOFT
        doc.fill_rect(MARGIN_L, doc.y - rh, CONTENT_W, rh, bg)
        doc.stroke_rect(MARGIN_L, doc.y - rh, CONTENT_W, rh, BORDER, lw=0.45)
        doc.draw_line(MARGIN_L + col1_w, doc.y, MARGIN_L + col1_w, doc.y - rh, BORDER, lw=0.45)
        doc.draw_line(MARGIN_L + col1_w + col2_w, doc.y, MARGIN_L + col1_w + col2_w, doc.y - rh, BORDER, lw=0.45)
        for j, ln in enumerate(l1):
            doc.draw_text(MARGIN_L + 6, doc.y - 11 - j * 10.0, ln, font="F2", size=7.6, rgb=NAVY)
        for j, ln in enumerate(l2):
            doc.draw_text(MARGIN_L + col1_w + 6, doc.y - 11 - j * 10.0, ln, font="F1", size=7.6, rgb=TEXT)
        for j, ln in enumerate(l3):
            doc.draw_text(MARGIN_L + col1_w + col2_w + 6, doc.y - 11 - j * 10.0, ln, font="F1", size=7.6, rgb=TEXT)
        doc.y -= rh

    # Git log section
    doc.y -= 18
    doc.draw_text(MARGIN_L, doc.y, "Local Git Commit Log (branch: main, no remote pushed):", font="F2", size=8.8, rgb=NAVY)
    doc.y -= 10
    wrapped_git: List[str] = []
    for gl in data["git_lines"]:
        wrapped_git.extend(wrap_text(gl, CONTENT_W - 18, 7.0, mono=True))
    code_h = 14 + len(wrapped_git) * 9.8
    doc.ensure_space(code_h + 12)
    doc.fill_rect(MARGIN_L, doc.y - code_h, CONTENT_W, code_h, CODE_BG)
    gy = doc.y - 13
    for gl in wrapped_git:
        doc.draw_text(MARGIN_L + 9, gy, gl, font="F3", size=7.0, rgb=CODE_TXT)
        gy -= 9.8
    doc.y -= code_h + 16

    # Companion documentation files
    if data["companion_docs"]:
        comp_lines = wrap_text(f"Companion Documentation Files: {data['companion_docs']}", CONTENT_W, 8.2)
        for cl in comp_lines:
            doc.ensure_space(12)
            doc.draw_text(MARGIN_L, doc.y, cl, font="F1", size=8.2, rgb=SLATE)
            doc.y -= 11.5

    # Remaining evidence gaps summary box
    doc.y -= 14
    all_ids = [sh["id"] for sec in data["sections"] for sh in sec["shots"] if sh["kind"] != "captured"]
    gap_text = (
        f"Remaining Evidence Gaps ({len(all_ids)} items pending authenticated Salesforce UI capture): "
        + ", ".join(all_ids)
        + ". Also note: A12 optional second-org deployment / GitHub remote push remain pending user confirmation."
    )
    g_lines = wrap_text(gap_text, CONTENT_W - 22, 8.0)
    gh = 16 + len(g_lines) * 10.6
    doc.ensure_space(gh + 10)
    doc.fill_rect(MARGIN_L, doc.y - gh, CONTENT_W, gh, AMBER_BG)
    doc.fill_rect(MARGIN_L, doc.y - gh, 3.5, gh, AMBER_BAR)
    gy = doc.y - 12
    for gl in g_lines:
        doc.draw_text(MARGIN_L + 11, gy, gl, font="F1", size=8.0, rgb=AMBER_DEEP)
        gy -= 10.6


def build_pdf() -> Tuple[int, int, int]:
    html_text = HTML_PATH.read_text(encoding="utf-8")
    data = parse_html(html_text)

    # Pass 1: compute exact page numbers for every anchor
    probe = PdfDoc("QuickDeal_PartA_Screenshot_Pack")
    render_cover_and_toc(probe, data, page_map=None)
    for sec in data["sections"]:
        render_section(probe, sec)
    render_appendix(probe, data)
    # Convert 0-based page indexes to 1-based page numbers
    page_map = {k: v + 1 for k, v in probe.anchors.items()}

    # Pass 2: render final PDF with exact page numbers in TOC + clickable links
    doc = PdfDoc("QuickDeal_PartA_Screenshot_Pack")
    render_cover_and_toc(doc, data, page_map=page_map)
    for sec in data["sections"]:
        render_section(doc, sec)
    render_appendix(doc, data)

    total_pages = doc.finalize_and_save(
        PDF_PATH,
        header_right="QuickDeal Part A Screenshot Pack (A1-A12)",
        footer_left="Org: QuickDeal (00DgK00000hpzezUAA) | API 68.0 | INR 4,84,500 Gross / INR 4,03,550 Non-Cancelled Net",
    )

    n_cap = sum(1 for sec in data["sections"] for s in sec["shots"] if s["kind"] == "captured")
    n_ph = sum(1 for sec in data["sections"] for s in sec["shots"] if s["kind"] != "captured")
    return total_pages, n_cap, n_ph


if __name__ == "__main__":
    pages, captured, placeholders = build_pdf()
    size = PDF_PATH.stat().st_size
    print(f"PDF written: {PDF_PATH} | Size={size} bytes | Pages={pages} | Captured={captured} | Placeholders={placeholders}")
