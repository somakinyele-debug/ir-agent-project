"""Build templates/reference.docx: the Word styles every generated report uses.

Run once:  python -m src.report_style
"""
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Inches

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"
REFERENCE = TEMPLATES / "reference.docx"            # full report: each ticket on a new page
REFERENCE_FLOW = TEMPLATES / "reference-flow.docx"  # summary report: tickets follow on

FONT = "Calibri"
MONO = "Consolas"
NAVY = RGBColor(0x1F, 0x3A, 0x5F)
GREY = RGBColor(0x59, 0x59, 0x59)


def _style(doc, name):
    """Find a style by its displayed name (python-docx's own lookup misses pandoc's built-ins)."""
    return next((s for s in doc.styles if s.name == name), None)


def _font(style, size=None, bold=None, color=None, name=FONT):
    f = style.font
    f.name = name
    rpr = style.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(attr), name)
    for theme_attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if fonts.get(qn(theme_attr)) is not None:
            del fonts.attrib[qn(theme_attr)]
    if size:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if color is not None:
        f.color.rgb = color
    f.italic = False


def _spacing(style, before, after, line=None):
    pf = style.paragraph_format
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    if line:
        pf.line_spacing = line


def _page_number_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        run._r.append(el)
    run.font.size = Pt(9)
    run.font.color.rgb = GREY


def build(flow=False):
    TEMPLATES.mkdir(exist_ok=True)
    base = TEMPLATES / "pandoc-default.docx"
    subprocess.run(["pandoc", "-o", str(base), "--print-default-data-file", "reference.docx"], check=True)
    doc = Document(base)

    # Page: US Letter, 1-inch margins, page numbers in the footer
    for s in doc.sections:
        s.page_width, s.page_height = Inches(8.5), Inches(11)
        s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(1)
        _page_number_footer(s)

    for name in ("Normal", "Body Text", "First Paragraph", "Compact"):
        st = _style(doc, name)
        if st:
            _font(st, 11, color=RGBColor(0x26, 0x26, 0x26))
            _spacing(st, 0, 6 if name != "Compact" else 2, 1.15)

    # Title page
    _font(_style(doc, "Title"), 28, True, NAVY)
    _spacing(_style(doc, "Title"), 180, 12)
    for name, size in (("Subtitle", 16), ("Author", 13), ("Date", 12)):
        st = _style(doc, name)
        if st:
            _font(st, size, False, GREY)
            _spacing(st, 0, 8)
            st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _style(doc, "Title").paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Headings: each ticket (Heading 1) starts on a new page
    sizes = {1: 18, 2: 14, 3: 12, 4: 11}
    for level, size in sizes.items():
        st = _style(doc, f"Heading {level}")
        _font(st, size, True, NAVY)
        _spacing(st, (30 if flow else 18) if level == 1 else 12, 6)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.page_break_before = level == 1 and not flow

    toc = _style(doc, "TOC Heading")
    if toc:
        _font(toc, 18, True, NAVY)
        toc.paragraph_format.page_break_before = True

    # Code (KQL, PowerShell, CLI)
    for name in ("Source Code", "Verbatim Char"):
        st = _style(doc, name)
        if st:
            _font(st, 9, name=MONO, color=RGBColor(0x1E, 0x1E, 0x1E))
    code = _style(doc, "Source Code")
    if code:
        ppr = code.element.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:fill"), "F2F4F7")
        ppr.append(shd)

    target = REFERENCE_FLOW if flow else REFERENCE
    doc.save(target)
    base.unlink()
    return target


if __name__ == "__main__":
    print("Saved", build())
    print("Saved", build(flow=True))
