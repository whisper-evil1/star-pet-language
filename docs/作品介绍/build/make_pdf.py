# -*- coding: utf-8 -*-
"""作品介绍 · PDF 版（淡黄底 + 红褐强调）。

从 content.py 取内容生成 HTML，用本机 Chrome 打印成 PDF，再用 PyMuPDF 盖页码。
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import content as C  # noqa: E402

ROOT = os.path.dirname(HERE)
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
CONTENT_CM = 17.8          # A4 宽 21cm 减去左右各 1.6cm

HL = ["168 项", "十只宠物", "八个场景", "四个网页端", "0.35 秒",
      "不联网", "不登录", "22px", "34px", "306×306"]


def esc(t):
    return (t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def hl(t):
    out = esc(t)
    for w in HL:
        out = out.replace(esc(w), '<b class="hl">%s</b>' % esc(w))
    return out


def pct(w):
    return "%.2f%%" % (w / CONTENT_CM * 100)


def cover_html():
    return """
<section class="cover">
  <div class="kicker">%s</div>
  <h1>%s</h1>
  <div class="sub">%s</div>
  <div class="rule"></div>
  <figure class="covfig"><img src="../%s" alt=""></figure>
  <div class="covcap">%s</div>
  <div class="stats">%s</div>
  <div class="team">
    <div class="tline"></div>
    <div class="tname">%s</div>
    <div class="tmem">%s</div>
    <div class="tmeta">%s</div>
  </div>
</section>
""" % (esc(C.META["event"]), esc(C.META["title"]), esc(C.META["subtitle"]),
       C.FIG["cover_ai"], esc(C.META["cover_cap"]), hl(C.META["stats"]),
       esc(C.META["team"]), esc(C.META["members_line"]),
       esc("%s　·　%s" % (C.META["date"], C.META["repo"])))


def toc_html(page_map=None):
    heads = [b["x"] for b in C.BLOCKS if b["t"] == "h1"]
    items = "".join(
        '<li><span class="tt">%s</span><span class="tdots"></span>'
        '<span class="tp">%s</span></li>'
        % (esc(h), (page_map or {}).get(h, "0")) for h in heads)
    return """
<section class="toc">
  <div class="tochead">目　录</div>
  <div class="tocrule"></div>
  <ul class="toclist">%s</ul>
  <div class="tocnote">正文共 5 页，含 4 张表、5 处插图</div>
</section>
""" % items


def body_html():
    out = []
    for i, b in enumerate(C.BLOCKS):
        k = b["t"]
        nxt = C.BLOCKS[i + 1]["t"] if i + 1 < len(C.BLOCKS) else None
        if k == "h1":
            out.append("<h2>%s</h2>" % esc(b["x"]))
        elif k == "p":
            cls = ' class="keeptable"' if nxt == "table" else ""
            out.append("<p%s>%s</p>" % (cls, hl(b["x"])))
        elif k == "lead":
            out.append('<p class="lead">%s</p>' % hl(b["x"]))
        elif k == "bullets":
            out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % hl(i) for i in b["items"]))
        elif k == "note":
            out.append('<p class="note">%s</p>' % hl(b["x"]))
        elif k == "table":
            cols = "".join('<col style="width:%s">' % pct(w) for w in b["widths"])
            head = "".join("<th>%s</th>" % esc(h) for h in b["head"])
            rows = "".join(
                "<tr>%s</tr>" % "".join("<td>%s</td>" % hl(c) for c in r)
                for r in b["rows"])
            out.append('<table><colgroup>%s</colgroup>'
                       "<thead><tr>%s</tr></thead><tbody>%s</tbody></table>" % (cols, head, rows))
        elif k == "fig":
            if nxt in (None, "h1"):          # 最后一张图：与尾节一起做封底
                out.append('<div class="closing">')
            out.append('<figure><img src="../%s" alt=""><figcaption>%s</figcaption></figure>'
                       % (b["src"], esc(b["cap"])))
        elif k == "slots":
            items = "".join(
                '<div class="slot"><div class="hint">［ 图位 ］</div>'
                '<div class="tip">把截图拖到这里替换</div>'
                '<div class="cap">%s</div></div>' % esc(i["cap"]) for i in b["items"])
            out.append('<div class="slots">%s</div>' % items)
    out.append('<div class="end">%s</div>' % esc(C.FOOTER))
    out.append("</div>")
    return "\n".join(out)


CSS = """
@page { size: A4; margin: 17mm 16mm 17mm; }
html, body { background: #FBF6E9; }
* { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body {
  margin: 0; color: #2B2622; font-size: 10.5pt; line-height: 2.0;
  font-family: "SimSun", "宋体", serif;
}
.cover { height: 256mm; display: flex; flex-direction: column;
         page-break-after: always; }
.kicker { font-family: "Microsoft YaHei", sans-serif; font-size: 9pt; color: #8A7566;
          letter-spacing: .04em; margin: 3mm 0 5mm; }
h1 { font-family: "Microsoft YaHei", sans-serif; font-size: 30pt; color: #8C3B2C;
     margin: 0 0 4mm; font-weight: 700; letter-spacing: .02em; }
.sub { font-size: 11.5pt; color: #4A3F36; margin-bottom: 5mm; }
.rule { height: 1.4pt; background: #8C3B2C; margin-bottom: 5mm; }
.covfig { margin: 0; text-align: center; page-break-inside: avoid; }
.covfig img { width: 100%; display: block; }
.covcap { font-size: 8pt; color: #A08A76; text-align: center; margin-top: 2.2mm; }
.stats { text-align: center; font-family: "Microsoft YaHei", sans-serif; font-size: 10pt;
         color: #8C3B2C; margin-top: 5mm; letter-spacing: .05em; }
.team { margin-top: auto; }
.team .tline { height: .8pt; background: #DCC6B0; margin-bottom: 5mm; }
.team .tname { font-family: "Microsoft YaHei", sans-serif; font-size: 19pt; font-weight: 700;
               color: #8C3B2C; letter-spacing: .04em; margin-bottom: 2mm; }
.team .tmem { font-size: 11pt; color: #3B322B; margin-bottom: 2.2mm; }
.team .tmeta { font-size: 8.5pt; color: #857260; }

.toc { page-break-after: always; padding-top: 2mm; }
.tochead { font-family: "Microsoft YaHei", sans-serif; font-size: 20pt; color: #8C3B2C;
           font-weight: 700; letter-spacing: .28em; }
.tocrule { height: 1pt; background: #8C3B2C; margin: 4mm 0 9mm; }
.toclist { list-style: none; margin: 0; padding: 0; }
.toclist li { display: flex; align-items: baseline; font-size: 12pt;
              margin-bottom: 8.6mm; }
.toclist .tt { white-space: nowrap; color: #2B2622; }
.toclist .tdots { flex: 1; border-bottom: 1.2px dotted #C9A98F; margin: 0 3mm;
                  align-self: flex-end; transform: translateY(-1.2mm); }
.toclist .tp { color: #8C3B2C; font-family: "Microsoft YaHei", sans-serif; }
.tocnote { margin-top: 20mm; text-align: center; font-size: 8.5pt; color: #A08A76; }
figcaption { font-size: 8.5pt; color: #857260; margin-top: 2.5mm; line-height: 1.6; }

p.keeptable { break-after: avoid; page-break-after: avoid; }
h2 { font-family: "Microsoft YaHei", sans-serif; font-size: 15pt; color: #8C3B2C;
     border-left: 4pt solid #8C3B2C; padding-left: 7pt; margin: 7mm 0 2.5mm;
     page-break-after: avoid; }
p { margin: 0 0 3.2mm; text-align: justify; }
p.lead { font-size: 11.5pt; color: #3B322B; line-height: 1.7; }
ul { margin: 0 0 3mm; padding-left: 5.2mm; }
li { margin-bottom: 1.7mm; text-align: justify; }
.note { font-size: 9pt; color: #6F6055; border-left: 2pt solid #DCC6B0;
        padding-left: 6pt; margin: 2mm 0 3mm; }
b.hl { color: #A0442F; font-weight: 700; }

table { break-before: avoid; page-break-before: avoid; width: 100%; border-collapse: collapse; font-size: 9pt; margin: 3mm 0 4.5mm;
        page-break-inside: avoid; }
th { background: #F3E1D3; color: #8C3B2C; font-family: "Microsoft YaHei", sans-serif;
     font-weight: 700; text-align: left; padding: 2.2mm 2.4mm;
     border-top: 1.2pt solid #8C3B2C; border-bottom: .6pt solid #C99B84; }
td { padding: 2.2mm 2.4mm; border-bottom: .5pt solid #E2CDBA; vertical-align: top;
     line-height: 1.65; }
tbody tr:last-child td { border-bottom: 1.2pt solid #8C3B2C; }

figure { margin: 3mm 0 4mm; text-align: center; page-break-inside: avoid; }
figure img { width: 100%; border: .5pt solid #E4D1BE; }
.closing { break-before: page; page-break-before: always; height: 250mm;
          display: flex; flex-direction: column; justify-content: center; }
figcaption { font-size: 8.5pt; color: #857260; margin-top: 2mm; line-height: 1.6; }

.slots { display: flex; gap: 3mm; margin: 4mm 0 3mm; page-break-inside: avoid; }
.slot { flex: 1; height: 32mm; border: .6pt dashed #C9A98F; color: #B08A6E;
        display: flex; flex-direction: column; align-items: center; justify-content: center;
        font-size: 9pt; }
.slot .tip { font-size: 8pt; color: #C0A18A; margin-top: 1mm; }
.slot .cap { font-size: 8pt; color: #7A6A5E; margin-top: 2.5mm; padding: 0 2mm;
             text-align: center; line-height: 1.5; }

.end { margin-top: 8mm; padding-top: 2.5mm; border-top: .6pt solid #DCC6B0;
       font-size: 8.5pt; color: #857260; line-height: 1.7; }
"""


def build_html(path, page_map=None):
    html = ('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">'
            "<title>%s</title><style>%s</style></head><body>%s%s%s</body></html>"
            % (esc(C.META["title"]), CSS, cover_html(), toc_html(page_map), body_html()))
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path


def to_pdf(html_path, pdf_path):
    if os.path.exists(pdf_path):
        os.remove(pdf_path)
    cmd = [CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
           "--virtual-time-budget=6000",
           "--print-to-pdf=" + pdf_path,
           "file:///" + html_path.replace("\\", "/")]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return pdf_path


def paint_bg(pdf_path, rgb=(0.984, 0.965, 0.914)):
    """Chrome 只填版心，页边是白的。给每页先铺满幅底色，再把原内容叠上去。"""
    import pymupdf
    src = pymupdf.open(pdf_path)
    out = pymupdf.open()
    for page in src:
        w, h = page.rect.width, page.rect.height
        new_page = out.new_page(width=w, height=h)
        new_page.draw_rect(pymupdf.Rect(0, 0, w, h), color=None, fill=rgb, width=0)
        new_page.show_pdf_page(pymupdf.Rect(0, 0, w, h), src, page.number)
    tmp = pdf_path + ".bg"
    out.save(tmp, garbage=4, deflate=True)
    out.close()
    src.close()
    os.replace(tmp, pdf_path)
    return pdf_path


def stamp_pages(pdf_path):
    """在每页底部盖红褐色页码（封面除外）。Chrome 的打印不支持 CSS 页码计数器。"""
    import pymupdf
    doc = pymupdf.open(pdf_path)
    total = doc.page_count
    for i in range(1, total):
        page = doc[i]
        w, h = page.rect.width, page.rect.height
        text = "第 %d 页 / 共 %d 页" % (i + 1, total)
        page.insert_text((w / 2 - len(text) * 3.1, h - 26), text,
                         fontsize=8.5, fontname="china-s",
                         color=(0.55, 0.23, 0.17))
    doc.save(pdf_path + ".tmp", garbage=4, deflate=True)
    doc.close()
    os.replace(pdf_path + ".tmp", pdf_path)
    return total


def measure(pdf_path):
    """第一遍打印后，从正文页里找出每个一级标题落在第几页。"""
    import pymupdf
    doc = pymupdf.open(pdf_path)
    out = {}
    for b in C.BLOCKS:
        if b["t"] != "h1":
            continue
        key = b["x"].replace(" ", "")
        for i in range(2, doc.page_count):        # 跳过封面与目录
            if key in doc[i].get_text().replace(" ", "").replace("\n", ""):
                out[b["x"]] = i + 1
                break
    doc.close()
    return out


if __name__ == "__main__":
    html_path = os.path.join(HERE, "_preview.html")
    pdf_path = os.path.join(ROOT, "星宠语-作品介绍.pdf")
    build_html(html_path)                 # 第一遍：目录页码占位
    to_pdf(html_path, pdf_path)
    pm = measure(pdf_path)
    build_html(html_path, pm)             # 第二遍：回填真实页码，页数不变
    to_pdf(html_path, pdf_path)
    paint_bg(pdf_path)
    n = stamp_pages(pdf_path)
    print("页码:", pm)
    print(pdf_path, "pages=%d" % n, "%.1f KB" % (os.path.getsize(pdf_path) / 1024))
