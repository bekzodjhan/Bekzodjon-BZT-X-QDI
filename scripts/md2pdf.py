#!/usr/bin/env python3
"""Minimal Markdown -> PDF renderer (reportlab), used for the BZT reports.

Supported: h1-h3, paragraphs, **bold**, *italic*, `code`, pipe tables, bullet and
numbered lists, fenced code blocks, images (![alt](path)) with captions, rules.

    python3 tools/md2pdf.py docs/en/REPORT.md docs/en/REPORT.pdf "Report title"
"""
from __future__ import annotations

import html
import pathlib
import re
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, PageBreak,
                                Paragraph, Preformatted, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

ACCENT = colors.HexColor("#4B3FD6")
INK = colors.HexColor("#12142B")

ss = getSampleStyleSheet()
S = {
    "title": ParagraphStyle("t", parent=ss["Title"], fontSize=22, leading=27, textColor=INK,
                            spaceAfter=6),
    "sub": ParagraphStyle("s", parent=ss["Normal"], fontSize=10, textColor=colors.HexColor("#555"),
                          spaceAfter=14, alignment=TA_JUSTIFY),
    "h1": ParagraphStyle("h1", parent=ss["Heading1"], fontSize=16, leading=20, textColor=ACCENT,
                         spaceBefore=14, spaceAfter=6),
    "h2": ParagraphStyle("h2", parent=ss["Heading2"], fontSize=13, leading=16, textColor=INK,
                         spaceBefore=10, spaceAfter=4),
    "h3": ParagraphStyle("h3", parent=ss["Heading3"], fontSize=11, leading=14, textColor=INK,
                         spaceBefore=8, spaceAfter=3),
    "body": ParagraphStyle("b", parent=ss["Normal"], fontSize=9.4, leading=13.4,
                           alignment=TA_JUSTIFY, spaceAfter=4),
    "small": ParagraphStyle("sm", parent=ss["Normal"], fontSize=8, leading=10.5,
                            textColor=colors.HexColor("#555")),
    "cell": ParagraphStyle("c", parent=ss["Normal"], fontSize=7.6, leading=9.6),
    "cellh": ParagraphStyle("ch", parent=ss["Normal"], fontSize=7.6, leading=9.6,
                            textColor=colors.white, fontName="Helvetica-Bold"),
    "code": ParagraphStyle("cd", parent=ss["Code"], fontSize=7.6, leading=9.6,
                           backColor=colors.HexColor("#F4F4FA"), borderPadding=4),
    "caption": ParagraphStyle("cap", parent=ss["Normal"], fontSize=7.8, leading=10,
                              textColor=colors.HexColor("#444"), alignment=1, spaceAfter=8),
}


def inline(text: str) -> str:
    t = html.escape(text, quote=False)
    t = re.sub(r"`([^`]+)`", r'<font face="Courier" size="8">\1</font>', t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'\1', t)
    return t


def table_flow(block: list[str], avail: float):
    rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in block]
    rows = [r for r in rows if not re.match(r"^:?-{2,}", r[0].replace(" ", ""))]
    ncol = max(len(r) for r in rows)
    data = []
    for i, r in enumerate(rows):
        r = r + [""] * (ncol - len(r))
        style = S["cellh"] if i == 0 else S["cell"]
        data.append([Paragraph(inline(c), style) for c in r])
    widths = [avail / ncol] * ncol
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F3FB")]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#C9C9E0")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    return t


def build(md_path: pathlib.Path, pdf_path: pathlib.Path, title: str):
    lines = md_path.read_text(encoding="utf-8").splitlines()
    avail = A4[0] - 36 * mm
    story, i, first_h1 = [], 0, False
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if s.startswith("```"):
            buf = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            story.append(Preformatted("\n".join(buf), S["code"]))
            story.append(Spacer(1, 5))
            continue
        m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)", s)
        if m:
            alt, src = m.group(1), m.group(2)
            p = (md_path.parent / src).resolve()
            if p.exists():
                from PIL import Image as PILImage
                w, h = PILImage.open(p).size
                iw = min(avail, 165 * mm)
                ih = iw * h / w
                story.append(KeepTogether([Image(str(p), width=iw, height=ih),
                                           Paragraph(inline(alt), S["caption"])]))
            i += 1
            continue
        if s.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            story.append(table_flow(block, avail))
            story.append(Spacer(1, 6))
            continue
        if re.match(r"^(---|\*\*\*)$", s):
            story.append(Spacer(1, 8))
            i += 1
            continue
        if s.startswith("#"):
            level = len(s) - len(s.lstrip("#"))
            text = s[level:].strip()
            if level == 1 and not first_h1:
                story.append(Paragraph(inline(text), S["title"]))
                first_h1 = True
            else:
                story.append(Paragraph(inline(text), S[f"h{min(level, 3)}" if level <= 3 else "h3"]))
            i += 1
            continue
        if s.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            story.append(Paragraph(inline(" ".join(buf)), S["sub"]))
            continue
        if re.match(r"^([-*]|\d+\.)\s+", s):
            ordered = bool(re.match(r"^\d+\.", s))
            pat = r"^\d+\.\s+" if ordered else r"^[-*]\s+"
            items = []
            while i < len(lines):
                cur = lines[i]
                st = cur.strip()
                if re.match(pat, st):
                    txt = re.sub(r"^(\d+\.|[-*])\s+", "", st)
                    i += 1
                    while i < len(lines) and lines[i].startswith(("   ", "\t")) and lines[i].strip():
                        txt += " " + lines[i].strip()
                        i += 1
                    items.append(ListItem(Paragraph(inline(txt), S["body"]), leftIndent=10))
                elif not st and i + 1 < len(lines) and re.match(pat, lines[i + 1].strip()):
                    i += 1
                else:
                    break
            story.append(ListFlowable(items, bulletType="1" if ordered else "bullet",
                                      start="1" if ordered else None, leftIndent=12,
                                      bulletFontSize=8))
            story.append(Spacer(1, 4))
            continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(
                r"^(#|\||```|>|([-*]|\d+\.)\s|!\[|---)", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        story.append(Paragraph(inline(" ".join(buf)), S["body"]))

    def footer(canv, doc):
        canv.saveState()
        canv.setFont("Helvetica", 7)
        canv.setFillColor(colors.HexColor("#777"))
        canv.drawString(18 * mm, 10 * mm, title)
        canv.drawRightString(A4[0] - 18 * mm, 10 * mm, f"{doc.page}")
        canv.restoreState()

    doc = SimpleDocTemplate(str(pdf_path), pagesize=A4, leftMargin=18 * mm,
                            rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title=title, author="Xudoyberdiyev Bekzodjon Xamroqul o'g'li")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print("ok", pdf_path)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        raise SystemExit(1)
    build(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]),
          sys.argv[3] if len(sys.argv) > 3 else pathlib.Path(sys.argv[1]).stem)
