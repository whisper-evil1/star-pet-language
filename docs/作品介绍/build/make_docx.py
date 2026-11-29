# -*- coding: utf-8 -*-
"""作品介绍 · Word 版（黑白灰）。

从 content.py 取内容，输出 A4 DOCX：三线表、浅灰表头、无蓝色、页脚页码。
表格不跨页、跨页时表头自动重复；两个图位并排，不各占一页。
"""
import os
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import content as C  # noqa: E402

ROOT = os.path.dirname(HERE)
INK = RGBColor(0x1A, 0x1A, 0x1A)
BODY = RGBColor(0x33, 0x33, 0x33)
DIM = RGBColor(0x6B, 0x6B, 0x6B)
FAINT = RGBColor(0x9A, 0x9A, 0x9A)
LINE = "BFBFBF"
HEAD_FILL = "F2F2F2"
FONT = "微软雅黑"
CONTENT_W = 16.2


def _el(tag, **attrs):
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn(k), v)
    return e


def _font(run, size=None, bold=None, color=None, name=FONT):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run._element.rPr.rFonts.set(qn("w:ascii"), name)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color


def _spacing(p, before=0, after=0, line=1.55):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE


_PPR_AFTER_PBDR = (
    "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap",
    "w:overflowPunct", "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN",
    "w:bidi", "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind",
    "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc",
    "w:textDirection", "w:textAlignment", "w:textboxTightWrap", "w:outlineLvl",
    "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange",
)


def _pborder(p, edge, sz=4, color=LINE, space=4):
    """段落边框必须插在 pPr 的规定位置：append 到末尾会破坏元素顺序，
    Word 会因此丢弃同段的其他属性（例如 keepNext）。"""
    pPr = p._p.get_or_add_pPr()
    pBdr = pPr.find(qn("w:pBdr"))
    if pBdr is None:
        pBdr = _el("w:pBdr")
        pPr.insert_element_before(pBdr, *_PPR_AFTER_PBDR)
    pBdr.append(_el("w:" + edge, **{"w:val": "single", "w:sz": str(sz),
                                    "w:space": str(space), "w:color": color}))
    return pBdr


def _left_bar(p, color="2B2B2B", sz=18):
    _pborder(p, "left", sz=sz, color=color, space=6)


def _cell_border(cell, edge, sz=8, color=LINE, val="single"):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = _el("w:tcBorders")
        tcPr.append(borders)
    old = borders.find(qn("w:" + edge))
    if old is not None:
        borders.remove(old)
    borders.append(_el("w:" + edge, **{"w:val": val, "w:sz": str(sz),
                                      "w:space": "0", "w:color": color}))


def _shade(cell, fill):
    cell._tc.get_or_add_tcPr().append(
        _el("w:shd", **{"w:val": "clear", "w:color": "auto", "w:fill": fill}))


def _table_setup(table, widths):
    table.autofit = False
    table._tbl.tblPr.append(_el("w:tblLayout", **{"w:type": "fixed"}))
    for i, w in enumerate(widths):
        table.columns[i].width = Cm(w)
    for row in table.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)


def _no_borders(table):
    borders = _el("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        borders.append(_el("w:" + edge, **{"w:val": "none", "w:sz": "0",
                                           "w:space": "0", "w:color": "auto"}))
    table._tbl.tblPr.append(borders)


def _cell_margins(table, top=70, bottom=70, left=90, right=90):
    mar = _el("w:tblCellMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        mar.append(_el("w:" + k, **{"w:w": str(v), "w:type": "dxa"}))
    table._tbl.tblPr.append(mar)


def _no_split(table, header=False):
    """行内不断页；header=True 时首行作为跨页重复的表头。"""
    for i, row in enumerate(table.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(_el("w:cantSplit"))
        if header and i == 0:
            trPr.append(_el("w:tblHeader"))


def _field(run, code):
    fld = _el("w:fldSimple", **{"w:instr": code})
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "1"
    r.append(t)
    fld.append(r)
    run._r.addnext(fld)


def _toc_field(p, instr=' TOC \\o "1-1" \\z \\u '):
    """插入目录域。导出 PDF 前用 Word 更新一次，即得带真实页码的目录。"""
    parts = (("begin", None), ("instr", instr), ("separate", None),
             ("text", "正在生成目录……"), ("end", None))
    for kind, payload in parts:
        r = OxmlElement("w:r")
        if kind == "instr":
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = payload
        elif kind == "text":
            e = OxmlElement("w:t")
            e.text = payload
        else:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), kind)
            if kind == "begin":
                e.set(qn("w:dirty"), "true")
        r.append(e)
        p._p.append(r)


def _toc_style(doc):
    """目录条目样式：与正文同字体、黑色，不用 Word 默认的蓝色超链接。"""
    from docx.enum.style import WD_STYLE_TYPE
    from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
    try:
        st = doc.styles["TOC 1"]
    except KeyError:
        st = doc.styles.add_style("TOC 1", WD_STYLE_TYPE.PARAGRAPH)
    st.font.name = FONT
    st.font.size = Pt(11.5)
    st.font.color.rgb = INK
    try:
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        st.font.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    except Exception:
        pass
    pf = st.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(15)
    pf.line_spacing = 1.55
    try:
        pf.tab_stops.add_tab_stop(Cm(CONTENT_W), WD_TAB_ALIGNMENT.RIGHT,
                                  WD_TAB_LEADER.DOTS)
    except Exception:
        pass


def build(out_path):
    doc = Document()

    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.4)
    sec.top_margin = Cm(2.3)
    sec.bottom_margin = Cm(2.1)
    sec.header_distance = Cm(1.2)
    sec.footer_distance = Cm(1.2)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = BODY
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    normal.paragraph_format.line_spacing = 1.55

    sec.different_first_page_header_footer = True   # 封面不排页眉
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _font(hp.add_run("星宠语 · 桌面宠物　｜　作品介绍"), 8, color=DIM)
    _pborder(hp, "bottom", sz=4, color=LINE, space=4)

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for txt, code in (("第 ", None), ("", "PAGE"), (" 页　共 ", None),
                      ("", "NUMPAGES"), (" 页", None)):
        r = fp.add_run(txt)
        _font(r, 8.5, color=DIM)
        if code:
            _field(r, code)
            _font(r, 8.5, color=DIM)

    # ── 封面区 ──────────────────────────────────────────
    p = doc.add_paragraph()
    _spacing(p, 0, 6, 1.2)
    p.paragraph_format.space_before = Cm(1.4)
    _font(p.add_run(C.META["event"]), 8.5, color=DIM)

    p = doc.add_paragraph()
    _spacing(p, 0, 2, 1.08)
    _font(p.add_run(C.META["title"]), 30, bold=True, color=INK)

    p = doc.add_paragraph()
    _spacing(p, 0, 15, 1.4)
    _font(p.add_run(C.META["subtitle"]), 11.5, color=RGBColor(0x4A, 0x4A, 0x4A))

    p = doc.add_paragraph()
    _spacing(p, 0, 11, 1.0)
    _pborder(p, "bottom", sz=10, color="1A1A1A", space=1)

    # 封面主视觉（AI 生成），通栏
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _spacing(p, 0, 4, 1.0)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(os.path.join(ROOT, C.FIG["cover_ai"]), width=Cm(CONTENT_W))

    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _spacing(cp, 0, 7, 1.4)
    _font(cp.add_run(C.META["cover_cap"]), 8, color=DIM)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _spacing(p, 0, 0, 1.2)
    _font(p.add_run(C.META["stats"]), 9, color=RGBColor(0x4A, 0x4A, 0x4A))

    # 封面底部：团队署名
    pl = doc.add_paragraph()
    _spacing(pl, 0, 9, 1.0)
    pl.paragraph_format.space_before = Cm(4.2)
    pl.paragraph_format.line_spacing = Pt(1)
    pl.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    _pborder(pl, "bottom", sz=6, color="C9C9C9", space=10)

    p = doc.add_paragraph()
    _spacing(p, 8, 2, 1.1)
    pPr = p._p.get_or_add_pPr()
    pPr.insert_element_before(_el("w:autoSpaceDE", **{"w:val": "0"}),
                              "w:autoSpaceDN", "w:bidi", "w:adjustRightInd",
                              "w:snapToGrid", "w:spacing", "w:ind", "w:jc",
                              "w:rPr", "w:sectPr", "w:pPrChange")
    pPr.insert_element_before(_el("w:autoSpaceDN", **{"w:val": "0"}),
                              "w:bidi", "w:adjustRightInd", "w:snapToGrid",
                              "w:spacing", "w:ind", "w:jc", "w:rPr",
                              "w:sectPr", "w:pPrChange")
    _font(p.add_run(C.META["team"]), 19, bold=True, color=INK)

    p = doc.add_paragraph()
    _spacing(p, 0, 3, 1.3)
    _font(p.add_run(C.META["members_line"]), 10.5, color=RGBColor(0x33, 0x33, 0x33))

    p = doc.add_paragraph()
    _spacing(p, 0, 0, 1.4)
    _font(p.add_run("%s　｜　%s" % (C.META["date"], C.META["repo"])), 8.5, color=DIM)

    # 正文另起一节（页眉页脚沿用）。封面顶部留白用固定段前距，比 vAlign 可靠
    body_sec = doc.add_section(WD_SECTION.NEW_PAGE)

    # ── 目录 ────────────────────────────────────────────
    _toc_style(doc)
    p = doc.add_paragraph()
    _spacing(p, 0, 6, 1.2)
    _font(p.add_run("目　录"), 17, bold=True, color=INK)

    p = doc.add_paragraph()
    _spacing(p, 0, 18, 1.0)
    _pborder(p, "bottom", sz=8, color="1A1A1A", space=1)

    tp = doc.add_paragraph()
    _spacing(tp, 0, 0, 1.4)
    _toc_field(tp)

    np_ = doc.add_paragraph()
    np_.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _spacing(np_, 22, 0, 1.5)
    _font(np_.add_run("正文共 5 页，含 4 张表、5 处插图"), 8.5, color=FAINT)

    doc.add_page_break()

    # ── 正文 ────────────────────────────────────────────
    for bi, b in enumerate(C.BLOCKS):
        kind = b["t"]
        nxt = C.BLOCKS[bi + 1]["t"] if bi + 1 < len(C.BLOCKS) else None

        if kind == "h1":
            p = doc.add_paragraph(style="Heading 1")
            _spacing(p, 13, 6, 1.25)
            p.paragraph_format.keep_with_next = True
            _left_bar(p)
            p.paragraph_format.left_indent = Cm(0.25)
            _font(p.add_run(b["x"]), 14.5, bold=True, color=INK)

        elif kind in ("p", "lead"):
            p = doc.add_paragraph()
            _spacing(p, 0, 6, 1.72 if kind == "p" else 1.6)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            _font(p.add_run(b["x"]), 11.5 if kind == "lead" else 10.5,
                  color=INK if kind == "lead" else BODY)

        elif kind == "bullets":
            for item in b["items"]:
                p = doc.add_paragraph(style="List Bullet")
                _spacing(p, 0, 3, 1.66)
                p.paragraph_format.left_indent = Cm(0.95)
                p.paragraph_format.first_line_indent = Cm(-0.48)
                _font(p.add_run(item), 10.5, color=BODY)

        elif kind == "note":
            p = doc.add_paragraph()
            _spacing(p, 3, 10, 1.5)
            p.paragraph_format.left_indent = Cm(0.3)
            _left_bar(p, color="C9C9C9", sz=12)
            _font(p.add_run(b["x"]), 9, color=DIM)

        elif kind == "table":
            table = doc.add_table(rows=1, cols=len(b["head"]))
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            _no_borders(table)
            _cell_margins(table)
            for i, h in enumerate(b["head"]):
                cell = table.rows[0].cells[i]
                cell.text = ""
                p = cell.paragraphs[0]
                _spacing(p, 0, 0, 1.2)
                _font(p.add_run(h), 9.5, bold=True, color=INK)
                _shade(cell, HEAD_FILL)
                _cell_border(cell, "bottom", sz=8, color="8A8A8A")
            for row in b["rows"]:
                cells = table.add_row().cells
                for i, txt in enumerate(row):
                    cells[i].text = ""
                    p = cells[i].paragraphs[0]
                    _spacing(p, 0, 0, 1.35)
                    _font(p.add_run(txt), 9, color=BODY)
            _table_setup(table, b["widths"])
            for cell in table.rows[0].cells:
                _cell_border(cell, "top", sz=12, color="1A1A1A")
            for cell in table.rows[-1].cells:
                _cell_border(cell, "bottom", sz=12, color="1A1A1A")
            _no_split(table, header=True)
            # 整张表不跨页：除末行外全部与下一段同页，Word 会把整表推到下一页
            for row in table.rows[:-1]:
                for cell in row.cells:
                    for p_ in cell.paragraphs:
                        p_.paragraph_format.keep_with_next = True
            sp = doc.add_paragraph()
            _spacing(sp, 0, 0, 1.0)
            sp.paragraph_format.line_spacing = Pt(6)
            sp.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY

        elif kind == "fig":
            # 图与图注放同一段：Word 不会把含图的段落拆开，避免图注掉到下一页
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _spacing(p, 8, 12, 1.0)
            p.paragraph_format.keep_together = True
            p.add_run().add_picture(os.path.join(ROOT, b["src"]), width=Cm(b["w"]))
            br = p.add_run()
            br.add_break(WD_BREAK.LINE)
            _font(br, 8.5, color=DIM)
            _font(p.add_run(b["cap"]), 8.5, color=DIM)

        elif kind == "slots":
            table = doc.add_table(rows=1, cols=len(b["items"]))
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            _no_borders(table)
            _cell_margins(table, 60, 60, 80, 80)
            w = (CONTENT_W - 0.4) / len(b["items"])
            for i, item in enumerate(b["items"]):
                cell = table.rows[0].cells[i]
                cell.text = ""
                for edge in ("top", "bottom", "left", "right"):
                    _cell_border(cell, edge, sz=6, color="9A9A9A", val="dashed")
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                _spacing(p, 0, 2, 1.3)
                _font(p.add_run("［ 图位 ］"), 9.5, color=FAINT)
                p2 = cell.add_paragraph()
                p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
                _spacing(p2, 0, 2, 1.3)
                _font(p2.add_run("把截图拖到这里替换"), 8, color=FAINT)
                p3 = cell.add_paragraph()
                p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
                _spacing(p3, 4, 0, 1.35)
                _font(p3.add_run(item["cap"]), 8, color=DIM)
            _table_setup(table, [w] * len(b["items"]))
            trPr = table.rows[0]._tr.get_or_add_trPr()
            trPr.append(_el("w:trHeight", **{"w:val": "1500", "w:hRule": "atLeast"}))
            trPr.append(_el("w:cantSplit"))
            sp = doc.add_paragraph()
            _spacing(sp, 0, 8, 1.0)

    p = doc.add_paragraph()
    _spacing(p, 12, 0, 1.5)
    _pborder(p, "top", sz=4, color=LINE, space=6)
    _font(p.add_run(C.FOOTER), 8.5, color=DIM)

    doc.save(out_path)
    return out_path


if __name__ == "__main__":
    print(build(os.path.join(ROOT, "星宠语-作品介绍.docx")))
