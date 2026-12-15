"""
Authoritative PDF and Word (.docx) generator for SmartGrid Sentinel
Electricity Anomaly Parameters, ML Ensemble Rules & Statutory Notice Terms.

Pure Python (no external PDF/Word dependencies) so documents render reliably
in Chrome PDF Viewer, Adobe Reader, Microsoft Word, and LibreOffice.
"""
from __future__ import annotations

import io
import textwrap
import zipfile
from datetime import datetime, timezone
from xml.sax.saxutils import escape as _xml_escape


_UNICODE_TO_ASCII = {
    "\u2014": "-",
    "\u2013": "-",
    "\u2212": "-",
    "\u2192": "->",
    "\u2265": ">=",
    "\u2264": "<=",
    "\u2260": "!=",
    "\u00d7": "x",
    "\u00b7": "|",
    "\u2022": "*",
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2026": "...",
}


def _pdf_clean(text: object) -> str:
    s = str(text or "")
    for k, v in _UNICODE_TO_ASCII.items():
        s = s.replace(k, v)
    s = s.encode("latin-1", "replace").decode("latin-1")
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _plain_clean(text: object) -> str:
    s = str(text or "")
    for k, v in _UNICODE_TO_ASCII.items():
        s = s.replace(k, v)
    return s


def build_terms_pdf(terms: dict) -> bytes:
    """Build a multi-page A4 PDF document detailing all electricity parameters & terms."""
    W, H = 595.0, 842.0
    LM, RM = 44.0, 44.0
    TM, BM = 46.0, 52.0
    CW = W - LM - RM  # 507 pt

    pages_ops: list[list[str]] = []
    cur: list[str] = []
    y = H - TM

    def _new_page() -> None:
        nonlocal cur, y
        if cur:
            pages_ops.append(cur)
        cur = []
        y = H - TM
        # Subtle running top stripe on continuation pages
        if len(pages_ops) >= 1:
            cur.append("0.10 0.14 0.21 rg 44 806 507 1.5 re f")
            cur.append(
                f"BT /F2 8.5 Tf 0.35 0.42 0.52 rg 44 814 Td ({_pdf_clean('SMARTGRID SENTINEL - ELECTRICITY ANOMALY & THEFT PARAMETERS')}) Tj ET"
            )
            y = 790.0

    def _ensure(need_h: float) -> None:
        if y - need_h < BM:
            _new_page()

    def _draw_text(x: float, ypos: float, text: str, font: str = "F1", size: float = 9.5, rgb=(0.12, 0.16, 0.22)) -> None:
        r, g, b = rgb
        cur.append(f"BT /{font} {size:.1f} Tf {r:.2f} {g:.2f} {b:.2f} rg {x:.1f} {ypos:.1f} Td ({_pdf_clean(text)}) Tj ET")

    def _section_header(num: str, title: str) -> None:
        nonlocal y
        _ensure(34)
        y -= 8
        cur.append(f"0.11 0.16 0.25 rg {LM:.1f} {y - 16:.1f} {CW:.1f} 20 re f")
        cur.append(f"0.06 0.72 0.51 rg {LM:.1f} {y - 16:.1f} 4 20 re f")
        _draw_text(LM + 11, y - 9.5, f"{num}. {title}", font="F2", size=10.5, rgb=(0.96, 0.98, 1.00))
        y -= 24

    def _paragraph(text: str, indent: float = 0.0, size: float = 9.2, font: str = "F1", rgb=(0.15, 0.19, 0.26)) -> None:
        nonlocal y
        max_chars = max(36, int((CW - indent) / (size * 0.50)))
        lines = textwrap.wrap(_plain_clean(text), width=max_chars) or [""]
        lh = size + 4.0
        for line in lines:
            _ensure(lh + 2)
            _draw_text(LM + indent, y - size, line, font=font, size=size, rgb=rgb)
            y -= lh

    def _kv_box(label: str, body: str, accent_rgb=(0.10, 0.45, 0.72)) -> None:
        nonlocal y
        max_chars = 82
        wrapped = textwrap.wrap(_plain_clean(body), width=max_chars) or [""]
        box_h = 16 + len(wrapped) * 12.5 + 8
        _ensure(box_h + 6)
        top_y = y
        bot_y = top_y - box_h
        cur.append(f"0.95 0.97 0.99 rg {LM:.1f} {bot_y:.1f} {CW:.1f} {box_h:.1f} re f")
        cur.append(f"0.84 0.88 0.93 RG 0.6 w {LM:.1f} {bot_y:.1f} {CW:.1f} {box_h:.1f} re S")
        ar, ag, ab = accent_rgb
        cur.append(f"{ar:.2f} {ag:.2f} {ab:.2f} rg {LM:.1f} {bot_y:.1f} 3.5 {box_h:.1f} re f")
        _draw_text(LM + 10, top_y - 13, label, font="F2", size=9.2, rgb=(0.08, 0.13, 0.22))
        ly = top_y - 26
        for line in wrapped:
            _draw_text(LM + 10, ly, line, font="F1", size=8.8, rgb=(0.22, 0.27, 0.35))
            ly -= 12.5
        y = bot_y - 6

    def _table(headers: list[str], rows: list[list[str]], col_widths: list[float]) -> None:
        nonlocal y
        row_pad = 5.0
        hdr_h = 20.0
        _ensure(hdr_h + 24)
        # Header bar
        cur.append(f"0.14 0.20 0.30 rg {LM:.1f} {y - hdr_h:.1f} {CW:.1f} {hdr_h:.1f} re f")
        cx = LM
        for h_txt, w in zip(headers, col_widths):
            _draw_text(cx + 6, y - 13.5, h_txt, font="F2", size=8.5, rgb=(0.96, 0.98, 1.00))
            cx += w
        y -= hdr_h

        for r_idx, row in enumerate(rows):
            wrapped_cols: list[list[str]] = []
            max_lines = 1
            for cell, w in zip(row, col_widths):
                c_chars = max(12, int((w - 12) / 4.4))
                lines = textwrap.wrap(_plain_clean(cell), width=c_chars) or [""]
                wrapped_cols.append(lines)
                if len(lines) > max_lines:
                    max_lines = len(lines)
            rh = max(18.0, max_lines * 11.2 + row_pad * 2)
            _ensure(rh + 2)
            bg = "0.97 0.98 0.99" if r_idx % 2 == 0 else "1.00 1.00 1.00"
            cur.append(f"{bg} rg {LM:.1f} {y - rh:.1f} {CW:.1f} {rh:.1f} re f")
            cur.append(f"0.86 0.89 0.94 RG 0.4 w {LM:.1f} {y - rh:.1f} {CW:.1f} {rh:.1f} re S")
            cx = LM
            for c_idx, (lines, w) in enumerate(zip(wrapped_cols, col_widths)):
                ly = y - row_pad - 9.0
                for line in lines:
                    _draw_text(
                        cx + 6,
                        ly,
                        line,
                        font="F2" if c_idx == 0 else "F1",
                        size=8.4,
                        rgb=(0.10, 0.14, 0.22) if c_idx == 0 else (0.20, 0.25, 0.33),
                    )
                    ly -= 11.2
                cx += w
            y -= rh
        y -= 8

    # ── Page 1 Cover Header ───────────────────────────────────────────────────
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    hdr_box_h = 68.0
    cur.append(f"0.08 0.13 0.20 rg {LM:.1f} {y - hdr_box_h:.1f} {CW:.1f} {hdr_box_h:.1f} re f")
    cur.append(f"0.06 0.72 0.51 rg {LM:.1f} {y - hdr_box_h:.1f} {CW:.1f} 3 re f")
    _draw_text(LM + 14, y - 22, "SMARTGRID SENTINEL", font="F2", size=15.0, rgb=(0.98, 0.99, 1.00))
    _draw_text(LM + 14, y - 38, "Official Electricity Anomaly Parameters, Detection Thresholds & Legal Terms", font="F1", size=10.0, rgb=(0.75, 0.86, 0.96))
    _draw_text(LM + 14, y - 54, f"Generated: {now_str}  |  Electricity Act 2003 Compliance Reference  |  v1.3", font="F3", size=8.0, rgb=(0.56, 0.74, 0.86))
    y -= hdr_box_h + 14

    # ── 1. Master Verdict Criteria ────────────────────────────────────────────
    vr = terms.get("verdict_rule", {})
    _section_header("1", "MASTER VERDICT RULE (THIEF VS. COMPLIANT CONSUMER)")
    _kv_box("THEFT / ALERT TRIGGERED WHEN:", vr.get("thief_alert_condition", ""), accent_rgb=(0.88, 0.24, 0.33))
    _kv_box("NOT A THIEF (COMPLIANT CLEARANCE) WHEN:", vr.get("not_thief_condition", ""), accent_rgb=(0.06, 0.72, 0.51))

    # ── 2. AI 3-Model Ensemble & 7 Electrical Anomaly Parameters ──────────────
    ml = terms.get("ml_ensemble", {})
    mw = ml.get("weights", {})
    _section_header(
        "2",
        f"AI 3-MODEL ENSEMBLE WEIGHTS (RF {mw.get('random_forest_pct', 35)}% + GBM {mw.get('gradient_boosting_pct', 35)}% + AE {mw.get('autoencoder_pct', 30)}%)",
    )
    _table(
        ["Score Band", "Score Range", "Operational Action & Meaning"],
        [[b.get("band", ""), b.get("range", ""), b.get("meaning", "")] for b in ml.get("bands", [])],
        [105.0, 95.0, 307.0],
    )
    _paragraph("7 Electrical Anomaly Parameters Evaluated by the Machine Learning Ensemble:", font="F2", size=9.2)
    _table(
        ["Parameter", "Telemetry Field", "Anomaly Trigger", "Physical / Theft Meaning"],
        [
            [s.get("signal", ""), s.get("metric", ""), s.get("condition", ""), s.get("meaning", "")]
            for s in ml.get("anomaly_signals", [])
        ],
        [102.0, 128.0, 82.0, 195.0],
    )

    # ── 3. Transmission Tract Supply vs. Consume Balance ──────────────────────
    tb = terms.get("tract_balance", {})
    _section_header("3", f"TRANSMISSION TRACT LINE BALANCE (ALLOWED TECH LOSS: {tb.get('default_expected_loss_pct', 5.0)}%)")
    _kv_box("ENERGY BALANCE FORMULA:", tb.get("formula", ""), accent_rgb=(0.25, 0.55, 0.90))
    _table(
        ["Tract Status", "Unexplained Deficit %", "Interpretation"],
        [[b.get("band", ""), b.get("range", ""), b.get("meaning", "")] for b in tb.get("bands", [])],
        [110.0, 110.0, 287.0],
    )

    # ── 4. NASA VIIRS Satellite Verification ──────────────────────────────────
    sv = terms.get("satellite_viirs", {})
    _section_header("4", "NASA VIIRS NIGHTTIME RADIANCE & MULTIMODAL FUSION")
    _kv_box("ORBITAL RADIANCE FORMULA & FUSION:", f"{sv.get('formula', '')} | {sv.get('fusion', '')}", accent_rgb=(0.60, 0.45, 0.90))
    _table(
        ["VIIRS Status", "Mismatch %", "Interpretation"],
        [[b.get("band", ""), b.get("range", ""), b.get("meaning", "")] for b in sv.get("bands", [])],
        [110.0, 110.0, 287.0],
    )

    # ── 5. Transformer Collusion Rings ────────────────────────────────────────
    tr = terms.get("transformer_rings", {})
    _section_header("5", "SHARED TRANSFORMER COLLUSION RING RULES")
    _table(
        ["Cluster Status", "Trigger Condition", "Grid Risk Meaning"],
        [[r.get("status", ""), r.get("condition", ""), r.get("meaning", "")] for r in tr.get("rules", [])],
        [105.0, 232.0, 170.0],
    )

    # ── 6. Statutory & Compliance Notice Clauses ──────────────────────────────
    _section_header("6", "STATUTORY NOTICE CLAUSES & CONSUMER RIGHTS")
    _table(
        ["Clause / Rule", "Applies When", "Terms & Legal Effect"],
        [[c.get("clause", ""), c.get("applies_when", ""), c.get("terms", "")] for c in terms.get("notice_legal_terms", [])],
        [135.0, 132.0, 240.0],
    )

    pages_ops.append(cur)

    # Add page numbers footer onto every page
    total_pages = len(pages_ops)
    for idx, ops in enumerate(pages_ops, 1):
        ops.append("0.84 0.88 0.93 RG 0.5 w 44 40 m 551 40 l S")
        ops.append(
            f"BT /F3 8.0 Tf 0.40 0.46 0.55 rg 44 27 Td ({_pdf_clean('SmartGrid Sentinel Official Parameters PDF  |  Download Word copy: /api/terms/docx')}) Tj ET"
        )
        ops.append(
            f"BT /F3 8.0 Tf 0.40 0.46 0.55 rg 492 27 Td ({_pdf_clean(f'Page {idx} of {total_pages}')}) Tj ET"
        )

    # Serialize PDF objects:
    # 1: Catalog, 2: Pages, 3: F1 Helvetica, 4: F2 Helvetica-Bold, 5: F3 Courier, then Page+Stream pairs
    objs: list[bytes] = []
    # placeholders inserted cleanly
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    page_refs = " ".join(f"{6 + i * 2} 0 R" for i in range(total_pages))
    objs.append(f"<< /Type /Pages /Kids [ {page_refs} ] /Count {total_pages} >>".encode("latin-1"))
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>")

    for i, ops in enumerate(pages_ops):
        page_obj_id = 6 + i * 2
        stream_obj_id = page_obj_id + 1
        stream_bytes = ("\n".join(ops) + "\n").encode("latin-1", "replace")
        objs.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> "
                f"/Contents {stream_obj_id} 0 R >>"
            ).encode("latin-1")
        )
        objs.append(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
            + stream_bytes
            + b"endstream"
        )

    out = io.BytesIO()
    out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = [0]
    for obj_id, body in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(f"{obj_id} 0 obj\n".encode("latin-1"))
        out.write(body)
        out.write(b"\nendobj\n")

    xref_pos = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n".encode("latin-1"))
    out.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.write(f"{off:010d} 00000 n \n".encode("latin-1"))
    out.write(
        (
            f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("latin-1")
    )
    return out.getvalue()


def build_terms_docx(terms: dict) -> bytes:
    """Build a genuine Office Open XML (.docx) Word file of all electricity parameters & terms."""
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    vr = terms.get("verdict_rule", {})
    ml = terms.get("ml_ensemble", {})
    mw = ml.get("weights", {})
    tb = terms.get("tract_balance", {})
    sv = terms.get("satellite_viirs", {})
    tr = terms.get("transformer_rings", {})

    def p(text: str, bold: bool = False, size_half_pt: int = 20, color: str = "1F2937", space_after: int = 80) -> str:
        rpr = f'<w:rPr><w:color w:val="{color}"/><w:sz w:val="{size_half_pt}"/><w:szCs w:val="{size_half_pt}"/>'
        if bold:
            rpr += "<w:b/>"
        rpr += "</w:rPr>"
        return (
            f'<w:p><w:pPr><w:spacing w:after="{space_after}"/></w:pPr>'
            f'<w:r>{rpr}<w:t xml:space="preserve">{_xml_escape(_plain_clean(text))}</w:t></w:r></w:p>'
        )

    def heading(text: str) -> str:
        return (
            '<w:p><w:pPr><w:spacing w:before="220" w:after="90"/>'
            '<w:shd w:val="clear" w:color="auto" w:fill="192231"/></w:pPr>'
            '<w:r><w:rPr><w:b/><w:color w:val="F8FAFC"/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr>'
            f'<w:t xml:space="preserve">  {_xml_escape(_plain_clean(text))}</w:t></w:r></w:p>'
        )

    def tbl(headers: list[str], rows: list[list[str]]) -> str:
        parts = [
            '<w:tbl><w:tblPr>'
            '<w:tblW w:w="9200" w:type="dxa"/>'
            '<w:tblBorders>'
            '<w:top w:val="single" w:sz="6" w:color="CBD5E1"/>'
            '<w:bottom w:val="single" w:sz="6" w:color="CBD5E1"/>'
            '<w:left w:val="single" w:sz="6" w:color="CBD5E1"/>'
            '<w:right w:val="single" w:sz="6" w:color="CBD5E1"/>'
            '<w:insideH w:val="single" w:sz="4" w:color="E2E8F0"/>'
            '<w:insideV w:val="single" w:sz="4" w:color="E2E8F0"/>'
            '</w:tblBorders></w:tblPr>'
        ]
        # Header row
        parts.append("<w:tr>")
        for h in headers:
            parts.append(
                '<w:tc><w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="212B3E"/></w:tcPr>'
                + p(h, bold=True, size_half_pt=18, color="FFFFFF", space_after=40)
                + "</w:tc>"
            )
        parts.append("</w:tr>")
        for idx, row in enumerate(rows):
            fill = "F8FAFC" if idx % 2 == 0 else "FFFFFF"
            parts.append("<w:tr>")
            for c_idx, cell in enumerate(row):
                parts.append(
                    f'<w:tc><w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="{fill}"/></w:tcPr>'
                    + p(cell, bold=(c_idx == 0), size_half_pt=18, color="111827" if c_idx == 0 else "334155", space_after=40)
                    + "</w:tc>"
                )
            parts.append("</w:tr>")
        parts.append("</w:tbl>")
        return "".join(parts)

    body_parts = [
        p("SMARTGRID SENTINEL", bold=True, size_half_pt=32, color="0F172A", space_after=40),
        p("Official Electricity Anomaly Parameters, Detection Thresholds & Legal Notice Terms", bold=True, size_half_pt=22, color="0E7490", space_after=40),
        p(f"Generated: {now_str} | Electricity Act 2003 Compliance Reference | v1.3", size_half_pt=18, color="64748B", space_after=140),

        heading("1. MASTER CLASSIFICATION RULE (THIEF VS. COMPLIANT)"),
        p(f"Alert / Thief Verdict Trigger: {vr.get('thief_alert_condition', '')}", bold=True, size_half_pt=19, color="991B1B"),
        p(f"Not a Thief (Compliant Clearance): {vr.get('not_thief_condition', '')}", bold=True, size_half_pt=19, color="065F46"),

        heading(f"2. AI 3-MODEL ENSEMBLE WEIGHTS (RF {mw.get('random_forest_pct', 35)}% + GBM {mw.get('gradient_boosting_pct', 35)}% + AE {mw.get('autoencoder_pct', 30)}%)"),
        tbl(["Score Band", "Range", "Meaning"], [[b.get("band", ""), b.get("range", ""), b.get("meaning", "")] for b in ml.get("bands", [])]),
        p("7 Electrical Anomaly Parameters Monitored Per Consumer:", bold=True, size_half_pt=19, color="0F172A", space_after=60),
        tbl(
            ["Parameter", "Telemetry Field", "Anomaly Condition", "Physical Meaning"],
            [[s.get("signal", ""), s.get("metric", ""), s.get("condition", ""), s.get("meaning", "")] for s in ml.get("anomaly_signals", [])],
        ),

        heading(f"3. TRANSMISSION TRACT LINE BALANCE (ALLOWED TECH LOSS: {tb.get('default_expected_loss_pct', 5.0)}%)"),
        p(f"Formula: {tb.get('formula', '')}", size_half_pt=18, color="1E40AF"),
        tbl(["Status", "Deficit %", "Interpretation"], [[b.get("band", ""), b.get("range", ""), b.get("meaning", "")] for b in tb.get("bands", [])]),

        heading("4. NASA VIIRS SATELLITE RADIANCE & FUSION"),
        p(f"Formula: {sv.get('formula', '')}", size_half_pt=18, color="5B21B6"),
        p(f"Fusion: {sv.get('fusion', '')}", size_half_pt=18, color="334155"),
        tbl(["Status", "Mismatch %", "Interpretation"], [[b.get("band", ""), b.get("range", ""), b.get("meaning", "")] for b in sv.get("bands", [])]),

        heading("5. TRANSFORMER COLLUSION RING RULES"),
        tbl(["Cluster Status", "Trigger Condition", "Meaning"], [[r.get("status", ""), r.get("condition", ""), r.get("meaning", "")] for r in tr.get("rules", [])]),

        heading("6. STATUTORY NOTICE CLAUSES & CONSUMER RIGHTS"),
        tbl(["Clause", "Applies When", "Terms & Legal Effect"], [[c.get("clause", ""), c.get("applies_when", ""), c.get("terms", "")] for c in terms.get("notice_legal_terms", [])]),
    ]

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f'<w:body>{"".join(body_parts)}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1000" w:right="1000" w:bottom="1000" w:left="1000"/></w:sectPr></w:body>'
        '</w:document>'
    )
    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '</Types>'
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>'
    )
    doc_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>'
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("word/_rels/document.xml.rels", doc_rels_xml)
        zf.writestr("word/document.xml", document_xml)
    return buf.getvalue()
