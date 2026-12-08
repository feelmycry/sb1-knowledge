# -*- coding: utf-8 -*-
"""Собирает PDF из index.html (его правит админка). Запускается в GitHub Actions."""
import os
import re
import sys

from bs4 import BeautifulSoup
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, HRFlowable, KeepTogether,
                                PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "index.html")
OUT = os.path.join(ROOT, "sb1-knowledge-base.pdf")

FONT_CANDIDATES = [
    (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\segoeuii.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf"),
    ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
     "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
     "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf"),
]


def register_fonts():
    for reg, bold, ital in FONT_CANDIDATES:
        if os.path.exists(reg) and os.path.exists(bold):
            pdfmetrics.registerFont(TTFont("SB", reg))
            pdfmetrics.registerFont(TTFont("SB-B", bold))
            pdfmetrics.registerFont(TTFont("SB-I", ital if os.path.exists(ital) else reg))
            pdfmetrics.registerFontFamily("SB", normal="SB", bold="SB-B", italic="SB-I", boldItalic="SB-B")
            return True
    return False


if not register_fonts():
    sys.exit("Не найден шрифт с поддержкой кириллицы")

GREEN = colors.HexColor("#0b6b3a")
GREEN_SOFT = colors.HexColor("#eef6f0")
INK = colors.HexColor("#16211b")
INK_2 = colors.HexColor("#44544b")
INK_3 = colors.HexColor("#7b8a81")
LINE = colors.HexColor("#d7e0d9")
AMBER = colors.HexColor("#8a5a00")

S = {}
S["h1"] = ParagraphStyle("h1", fontName="SB-B", fontSize=25, leading=30, textColor=INK, spaceAfter=6)
S["sub"] = ParagraphStyle("sub", fontName="SB", fontSize=11, leading=15, textColor=INK_2, spaceAfter=4)
S["h2"] = ParagraphStyle("h2", fontName="SB-B", fontSize=16, leading=20, textColor=GREEN, spaceAfter=5)
S["h2n"] = ParagraphStyle("h2n", fontName="SB-B", fontSize=16, leading=20, textColor=GREEN, spaceAfter=5)
S["h3"] = ParagraphStyle("h3", fontName="SB-B", fontSize=12, leading=15.5, textColor=INK,
                         spaceBefore=6, spaceAfter=4)
S["sum"] = ParagraphStyle("sum", fontName="SB", fontSize=9.5, leading=13.6, textColor=INK_2, spaceAfter=6)
S["q"] = ParagraphStyle("q", fontName="SB-B", fontSize=10, leading=14, textColor=INK, spaceBefore=5, spaceAfter=2.5)
S["a"] = ParagraphStyle("a", fontName="SB", fontSize=9.6, leading=14, textColor=INK, spaceAfter=2)
S["src"] = ParagraphStyle("src", fontName="SB-I", fontSize=8, leading=11, textColor=AMBER, spaceAfter=6)
S["k"] = ParagraphStyle("k", fontName="SB-B", fontSize=8.7, leading=12, textColor=INK)
S["v"] = ParagraphStyle("v", fontName="SB", fontSize=8.7, leading=12.2, textColor=INK_2)
S["foot"] = ParagraphStyle("foot", fontName="SB", fontSize=7.8, leading=10.6, textColor=INK_3)


def esc(t):
    return (t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def txt(node):
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True)).strip() if node else ""


class Doc(BaseDocTemplate):
    def __init__(self, filename):
        BaseDocTemplate.__init__(self, filename, pagesize=A4, leftMargin=17 * mm, rightMargin=17 * mm,
                                 topMargin=16 * mm, bottomMargin=16 * mm,
                                 title="Продукты СБ1 — база знаний", author="СБСЖ · СБ1")
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="n",
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([
            PageTemplate(id="cover", frames=[frame], onPage=self.cover),
            PageTemplate(id="body", frames=[frame], onPage=self.page),
        ])

    def cover(self, canv, doc):
        canv.saveState()
        canv.setFillColor(GREEN)
        canv.rect(0, A4[1] - 12 * mm, A4[0], 12 * mm, stroke=0, fill=1)
        canv.restoreState()

    def page(self, canv, doc):
        canv.saveState()
        canv.setFont("SB", 7.5)
        canv.setFillColor(INK_3)
        canv.drawString(17 * mm, A4[1] - 10 * mm, "Продукты СБ1 · база знаний")
        canv.setStrokeColor(LINE)
        canv.line(17 * mm, A4[1] - 12 * mm, A4[0] - 17 * mm, A4[1] - 12 * mm)
        canv.line(17 * mm, 11 * mm, A4[0] - 17 * mm, 11 * mm)
        canv.drawRightString(A4[0] - 17 * mm, 7.5 * mm, "стр. %d" % doc.page)
        canv.setFillColor(GREEN)
        canv.rect(0, 0, 3 * mm, A4[1], stroke=0, fill=1)
        canv.restoreState()

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ("h2", "h3"):
            level = 0 if flowable.style.name == "h2" else 1
            key = "k%d" % id(flowable)
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(flowable.getPlainText()[:90], key, level=level, closed=(level == 0))
            self.notify("TOCEntry", (level, flowable.getPlainText(), self.page, key))


def params_table(rows):
    data = [[Paragraph(esc(k), S["k"]), Paragraph(esc(v), S["v"])] for k, v in rows]
    t = Table(data, colWidths=[44 * mm, 128 * mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LINEBELOW", (0, 0), (-1, -2), 0.35, LINE),
        ("LINEBELOW", (0, -1), (-1, -1), 0.6, LINE),
    ]))
    return t


def build():
    html = open(SRC, encoding="utf-8").read()
    soup = BeautifulSoup(html, "lxml")
    sections = soup.select("section.sec[data-sec]")

    doc = Doc(OUT)
    story = []
    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph("СберСтрахование жизни · СБ1", S["sub"]))
    story.append(Paragraph("Продукты СБ1:<br/>база знаний", S["h1"]))
    story.append(Spacer(1, 3 * mm))
    n_topics = len(soup.select("details.q"))
    story.append(Paragraph("Разделов: %d · вопросов: %d · собрано автоматически из рабочей версии сайта."
                           % (len(sections), n_topics), S["sub"]))
    story.append(Spacer(1, 5 * mm))
    story.append(Paragraph("Материал справочный, не является инвестиционной или налоговой рекомендацией. "
                           "Договор страхования не является банковским вкладом и не подлежит страхованию в АСВ.",
                           S["sum"]))
    story.append(PageBreak())

    story.append(Paragraph("Содержание", S["h2n"]))
    story.append(HRFlowable(width="100%", thickness=1.2, color=GREEN, spaceAfter=8))
    toc = TableOfContents()
    toc.levelStyles = [
        ParagraphStyle(name="T0", fontName="SB-B", fontSize=10, leading=16, textColor=INK),
        ParagraphStyle(name="T1", fontName="SB", fontSize=8.7, leading=13, textColor=INK_2, leftIndent=12),
    ]
    story.append(toc)
    story.append(PageBreak())

    first = True
    for idx, sec in enumerate(sections, 1):
        if not first:
            story.append(PageBreak())
        first = False
        h2 = sec.select_one(".sec-head h2")
        story.append(Paragraph('<font color="#12924f" size="10">%02d</font>&nbsp;&nbsp;%s'
                               % (idx, esc(txt(h2))), S["h2"]))
        story.append(HRFlowable(width="100%", thickness=0.8, color=LINE, spaceAfter=5))

        for prod in sec.select("article.prod"):
            pt = prod.select_one(".prod-head .pt")
            story.append(KeepTogether([Paragraph(esc(txt(pt)), S["h3"])]))
            summ = prod.select_one(".prod-body > p.sum")
            if summ and txt(summ):
                story.append(Paragraph(esc(txt(summ)), S["sum"]))
            rows = []
            for row in prod.select(".params .prow"):
                dt, dd = row.select_one("dt"), row.select_one("dd")
                if dt and dd:
                    rows.append((txt(dt), txt(dd)))
            if rows:
                story.append(params_table(rows))
                story.append(Spacer(1, 2.5 * mm))

            for q in prod.select("details.q"):
                qt = q.select_one(".qt")
                flow = [Paragraph('<font color="#12924f">\u2022</font>&nbsp;&nbsp;' + esc(txt(qt)), S["q"])]
                for p in q.select(".ans > p"):
                    if txt(p):
                        flow.append(Paragraph(esc(txt(p)), S["a"]))
                src = q.select_one(".ans .src")
                if src:
                    label = txt(src).replace("ИСТОЧНИК", "").strip(" ·—-")
                    if label:
                        flow.append(Paragraph("Источник: " + esc(label), S["src"]))
                story.append(KeepTogether(flow))

            docs = []
            for a in prod.select(".docs .doc"):
                dn = a.select_one(".dn")
                label = txt(dn if dn else a)
                if label:
                    docs.append(label)
            if docs:
                story.append(Spacer(1, 1 * mm))
                story.append(Paragraph("Документы: " + "; ".join(esc(d) for d in docs), S["foot"]))
            story.append(HRFlowable(width="100%", thickness=0.3, color=LINE, spaceBefore=4, spaceAfter=2))

    story.append(PageBreak())
    story.append(Paragraph("Как пользоваться", S["h2"]))
    story.append(HRFlowable(width="100%", thickness=0.8, color=LINE, spaceAfter=6))
    for line in [
        "Этот PDF собирается автоматически из веб-версии при каждом обновлении базы.",
        "Актуальная версия с поиском и деревом продуктов: https://feelmycry.github.io/sb1-knowledge/",
        "Ставки, лимиты и комиссии перед разговором с клиентом сверяйте в АС «Следопыт».",
    ]:
        story.append(Paragraph("• " + line, S["a"]))
        story.append(Spacer(1, 1.6 * mm))

    doc.multiBuild(story)
    print("PDF:", OUT, round(os.path.getsize(OUT) / 1024, 1), "KB")


if __name__ == "__main__":
    build()
