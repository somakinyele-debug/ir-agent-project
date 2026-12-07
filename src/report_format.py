"""Finishing touches pandoc can't do on its own: table borders and header shading, code block shading."""
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

HEADER_FILL = "1F3A5F"   # navy header row, white text
STRIPE_FILL = "F5F7FA"   # light stripe on alternate rows
BORDER = "BFC5CE"
CODE_FILL = "F2F4F7"


def _shade(cell_or_par_pr, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    cell_or_par_pr.append(shd)


def _borders(table):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), BORDER)
        borders.append(el)
    tbl_pr.append(borders)


TEXT_WIDTH_TWIPS = 9360  # 6.5 inches: US Letter minus 1-inch margins


def _fit_columns(table):
    """Size columns by how much text they hold, instead of pandoc's equal split."""
    cols = len(table.columns)
    lengths = [0] * cols
    for row in table.rows:
        for i, cell in enumerate(row.cells[:cols]):
            lengths[i] = max(lengths[i], min(len(cell.text), 60))
    weights = [max(l, 12) for l in lengths]
    widths = [int(TEXT_WIDTH_TWIPS * w / sum(weights)) for w in weights]

    tbl_pr = table._tbl.tblPr
    for old in tbl_pr.findall(qn("w:tblW")) + tbl_pr.findall(qn("w:tblLayout")):
        tbl_pr.remove(old)
    tbl_w = OxmlElement("w:tblW")
    tbl_w.set(qn("w:w"), str(TEXT_WIDTH_TWIPS))
    tbl_w.set(qn("w:type"), "dxa")
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(tbl_w)
    tbl_pr.append(layout)

    for grid_col, w in zip(table._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        grid_col.set(qn("w:w"), str(w))
    for row in table.rows:
        for cell, w in zip(row.cells[:cols], widths):
            tc_pr = cell._tc.get_or_add_tcPr()
            for old in tc_pr.findall(qn("w:tcW")):
                tc_pr.remove(old)
            tc_w = OxmlElement("w:tcW")
            tc_w.set(qn("w:w"), str(w))
            tc_w.set(qn("w:type"), "dxa")
            tc_pr.insert(0, tc_w)


def _space_after_table(table):
    """Add breathing room between a table and the paragraph that follows it."""
    nxt = table._tbl.getnext()
    if nxt is not None and nxt.tag == qn("w:p"):
        ppr = nxt.get_or_add_pPr()
        spacing = OxmlElement("w:spacing")
        spacing.set(qn("w:before"), "200")
        ppr.append(spacing)


def format_tables(doc):
    for table in doc.tables:
        _fit_columns(table)
        _space_after_table(table)
        _borders(table)
        for r, row in enumerate(table.rows):
            for cell in row.cells:
                tc_pr = cell._tc.get_or_add_tcPr()
                if r == 0:
                    _shade(tc_pr, HEADER_FILL)
                elif r % 2 == 0:
                    _shade(tc_pr, STRIPE_FILL)
                for p in cell.paragraphs:
                    p.paragraph_format.space_after = Pt(2)
                    for run in p.runs:
                        run.font.size = Pt(9.5)
                        if r == 0:
                            run.font.bold = True
                            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)


def format_code(doc):
    for p in doc.paragraphs:
        if p.style.name == "Source Code":
            _shade(p._p.get_or_add_pPr(), CODE_FILL)
            p.paragraph_format.space_after = Pt(8)
            for run in p.runs:
                run.font.name = "Consolas"
                run.font.size = Pt(9)


def finish(path):
    doc = Document(path)
    format_tables(doc)
    format_code(doc)
    doc.save(path)
