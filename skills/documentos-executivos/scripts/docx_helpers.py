# -*- coding: utf-8 -*-
"""Auxiliares para python-docx: documento A4 em Calibri, títulos com filete, quadros de pergunta com caixa de resposta.

Uso típico:
    import os, sys; sys.path.insert(0, os.path.expanduser("~/.claude/skills/documentos-executivos/scripts"))
    from docx_helpers import new_document, header_block, intro, heading, question_box, closing
    doc = new_document()
    header_block(doc, "EMPRESA EXEMPLO", "Perguntas sobre a operação atual", "10 perguntas de fato", "De: Nome Completo · Mês de 2026")
    intro(doc, "Por que estou perguntando.", "…")
    heading(doc, "A. Onde o dinheiro fica")
    question_box(doc, 1, "Pergunta…", options=["opção a", "opção b"], note="observação em itálico", answer_cm=2.4)
    closing(doc, "Obrigado…")
    doc.save("saida.docx")
"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

NAVY = RGBColor(0x0B, 0x2A, 0x4A)
TEAL = RGBColor(0x0E, 0x7C, 0x7B)
MUTED = RGBColor(0x5B, 0x6B, 0x7A)


def new_document(font="Calibri", size=11):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.2)
    sec.top_margin, sec.bottom_margin = Cm(2), Cm(1.8)
    st = doc.styles["Normal"]
    st.font.name = font
    st.element.rPr.rFonts.set(qn("w:eastAsia"), font)
    st.font.size = Pt(size)
    st.paragraph_format.space_after = Pt(4)
    return doc


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def row_height(row, cm):
    trPr = row._tr.get_or_add_trPr()
    h = OxmlElement("w:trHeight")
    h.set(qn("w:val"), str(int(cm * 567))); h.set(qn("w:hRule"), "atLeast")
    trPr.append(h)


def para(doc, text="", bold=False, size=None, color=None, after=4, italic=False):
    p = doc.add_paragraph()
    if text:
        r = p.add_run(text); r.bold = bold; r.italic = italic
        if size: r.font.size = Pt(size)
        if color: r.font.color.rgb = color
    p.paragraph_format.space_after = Pt(after)
    return p


def header_block(doc, brand, title, subtitle, byline):
    p = para(doc, brand, bold=True, size=10, color=TEAL, after=0); p.runs[0].font.all_caps = True
    para(doc, title, bold=True, size=20, color=NAVY, after=2)
    para(doc, subtitle, size=12, color=MUTED, after=8)
    para(doc, byline, size=10, color=MUTED, after=10)


def intro(doc, lead, text, after=6):
    p = doc.add_paragraph()
    p.add_run(lead + " ").bold = True
    p.add_run(text)
    p.paragraph_format.space_after = Pt(after)
    return p


def heading(doc, text):
    p = doc.add_paragraph()
    r = p.add_run(text); r.bold = True; r.font.size = Pt(13); r.font.color.rgb = NAVY
    p.paragraph_format.space_before = Pt(12); p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    pPr = p._p.get_or_add_pPr(); pbdr = OxmlElement("w:pBdr"); b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single"); b.set(qn("w:sz"), "6"); b.set(qn("w:space"), "1"); b.set(qn("w:color"), "0B2A4A")
    pbdr.append(b); pPr.append(pbdr)


def question_box(doc, num, text, options=None, note=None, answer_cm=2.6):
    """Tabela de 1 coluna: linha 1 = pergunta sombreada (+ opções ☐ e nota), linha 2 = caixa de resposta."""
    t = doc.add_table(rows=2, cols=1); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    q = t.rows[0].cells[0]; shade(q, "EEF2F6")
    p = q.paragraphs[0]
    r = p.add_run(f"{num}. "); r.bold = True; r.font.color.rgb = NAVY
    p.add_run(text).bold = True
    p.paragraph_format.space_after = Pt(2)
    for opt in (options or []):
        po = q.add_paragraph(); po.add_run("☐  " + opt)
        po.paragraph_format.space_after = Pt(0); po.paragraph_format.left_indent = Cm(0.4)
    if note:
        pn = q.add_paragraph(); rn = pn.add_run(note)
        rn.italic = True; rn.font.size = Pt(9.5); rn.font.color.rgb = MUTED
        pn.paragraph_format.space_after = Pt(2)
    a = t.rows[1].cells[0]; row_height(t.rows[1], answer_cm)
    ra = a.paragraphs[0].add_run("Resposta:"); ra.font.size = Pt(9); ra.font.color.rgb = MUTED
    for row in t.rows:
        for c in row.cells:
            for pp in c.paragraphs:
                pp.paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def closing(doc, text):
    p = doc.add_paragraph(); r = p.add_run(text)
    r.font.size = Pt(10.5); r.font.color.rgb = MUTED
    p.paragraph_format.space_before = Pt(8)
