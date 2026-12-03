#!/usr/bin/env python3
"""Builds the two welcome PDFs buyers receive right after checkout.

    python3 test/make_welcome_pdfs.py

Writes into delivery/:
    craftshelf-starter-welcome.pdf
    craftshelf-full-welcome.pdf
Uploaded to the product's Content tab on Gumroad, so the download page is not empty.
"""

import os

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph,
                                Spacer, KeepTogether)
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "delivery")

F = "/usr/share/fonts/truetype/liberation/"
pdfmetrics.registerFont(TTFont("Serif", F + "LiberationSerif-Regular.ttf"))
pdfmetrics.registerFont(TTFont("SerifB", F + "LiberationSerif-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Sans", F + "LiberationSans-Regular.ttf"))
pdfmetrics.registerFont(TTFont("SansB", F + "LiberationSans-Bold.ttf"))

ACCENT = colors.HexColor("#1d4b44")
INK = colors.HexColor("#191b1c")
MUTED = colors.HexColor("#5b6169")

H1 = ParagraphStyle("h1", fontName="Serif", fontSize=22, leading=27, textColor=INK,
                    spaceAfter=6)
KICK = ParagraphStyle("kick", fontName="SansB", fontSize=8.5, leading=11,
                      textColor=ACCENT, spaceAfter=4)
H2 = ParagraphStyle("h2", fontName="Serif", fontSize=13, leading=16, textColor=INK,
                    spaceBefore=8, spaceAfter=3)
BODY = ParagraphStyle("body", fontName="Sans", fontSize=9.2, leading=13.0, textColor=INK,
                      spaceAfter=6)
SMALL = ParagraphStyle("small", fontName="Sans", fontSize=8.5, leading=12,
                       textColor=MUTED, spaceAfter=4)
ITEM = ParagraphStyle("item", parent=BODY, leftIndent=12, bulletIndent=2, spaceAfter=2)


def frame(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(ACCENT)
    canvas.rect(0, A4[1] - 18 * mm, A4[0], 18 * mm, stroke=0, fill=1)
    canvas.setFillColor(colors.HexColor("#fcfbf7"))
    canvas.setFont("Serif", 12)
    canvas.drawString(20 * mm, A4[1] - 12 * mm, "CraftShelf Studio")
    canvas.setFont("Sans", 8.5)
    canvas.drawRightString(A4[0] - 20 * mm, A4[1] - 12 * mm, doc.package.upper())
    canvas.setFillColor(MUTED)
    canvas.setFont("Sans", 8)
    canvas.drawString(20 * mm, 14 * mm, "paperkit615@gmail.com")
    canvas.drawRightString(A4[0] - 20 * mm, 14 * mm, "Page %d" % doc.page)
    canvas.restoreState()


class Doc(BaseDocTemplate):
    def __init__(self, path, package):
        self.package = package
        BaseDocTemplate.__init__(self, path, pagesize=A4,
                                 leftMargin=20 * mm, rightMargin=20 * mm,
                                 topMargin=24 * mm, bottomMargin=22 * mm,
                                 title="CraftShelf Studio %s setup, what happens next" % package,
                                 author="CraftShelf Studio")
        f = Frame(self.leftMargin, self.bottomMargin, self.width, self.height,
                  id="body")
        self.addPageTemplates([PageTemplate(id="p", frames=[f], onPage=frame)])


def build(path, package, hours, products, pins, extra, support):
    doc = Doc(path, package)
    s = []
    s.append(Paragraph("THANK YOU FOR YOUR ORDER", KICK))
    s.append(Paragraph("Here is what happens next", H1))
    s.append(Paragraph(
        "Your setup is in the queue. This page is the short version of the work, "
        "so you know what to send and when to expect each part.", BODY))
    s.append(Paragraph("1. What to send us", H2))
    s.append(Paragraph(
        "Reply to your Gumroad receipt, or write to paperkit615@gmail.com, with:", BODY))
    for line in [
        "Your pattern files. PDF, ZIP or PNG, whatever you deliver to buyers today.",
        "A link to your shop if you have one, and the platform you sell on.",
        "Brand colours and fonts you already use, if any. No logo file is needed.",
        "The store platform you prefer: Gumroad or Payhip. If you have no preference, we pick the one that fits your files.",
        "Your Pinterest account, or a note that you need one opened.",
    ]:
        s.append(Paragraph(line, ITEM, bulletText="\u2022"))
    s.append(Paragraph("2. How the time runs", H2))
    s.append(Paragraph(
        "The clock starts when your files and notes are complete, not when you pay. "
        "We confirm the scope in writing before any work starts, and we flag anything "
        "unusable in your files at that point.", BODY))
    for line in [
        "Scope note and a collaborator invite for your store: within one working day.",
        "Store, product pages and pins: delivered in %s." % hours,
        "Handover: a checklist, a short walkthrough and one revision round." % (),
    ]:
        s.append(Paragraph(line, ITEM, bulletText="\u2022"))
    s.append(Paragraph("3. What you get", H2))
    for line in [
        "Store profile: name, banner, about page and policy pages.",
        "Up to %s products uploaded from your files, with the pages written for you." % products,
        "Pinterest business account, boards and %s pins with keyword copy." % pins,
        "Delivery and receipt settings for digital files.",
        "The 5-tool Browser Pass: PrintPacker, CSV Bridge, QR Slip, Size & Care Card, "
        "and BatchPhoto Sorter. The license key arrives in a separate Gumroad receipt "
        "and is entered once in each tool.",
    ]:
        s.append(Paragraph(line, ITEM, bulletText="\u2022"))
    if extra:
        s.append(Paragraph("Also in this package: " + extra, BODY))
    s.append(Paragraph("4. What is not included", H2))
    for line in [
        "Revenue, traffic or ranking guarantees.",
        "Any change to your Etsy account, listings, photos or buyers.",
        "Logo design. We work with the brand you already have.",
        "Ongoing pinning after handover, and paid ads.",
    ]:
        s.append(Paragraph(line, ITEM, bulletText="\u2022"))
    s.append(Paragraph("5. Access and ownership", H2))
    s.append(Paragraph(
        "The store, the Pinterest account and every file stay in your name. Work happens "
        "through a collaborator invite or on a shared screen. We never ask for your Etsy "
        "login, and we cannot open your Etsy shop. Access is removed at handover.", BODY))
    if support:
        s.append(Paragraph("6. Support", H2))
        s.append(Paragraph(
            "You have %s of support after handover for anything in the scope. Write to "
            "paperkit615@gmail.com from the address on your order." % support, BODY))
    s.append(KeepTogether([
        Paragraph("Refunds", H2),
        Paragraph(
            "You can cancel for a full refund before we start work. After work starts, we "
            "finish the listed scope and include one round of revisions within 7 days of "
            "delivery. If we can't deliver the listed scope, we refund the package price.", BODY),
        Paragraph(
            "Not affiliated with Etsy, Gumroad, or Pinterest. Product names and trademarks "
            "belong to their owners.", SMALL),
    ]))
    doc.build(s)
    print("%s  %.0f KB" % (path, os.path.getsize(path) / 1024))


def main():
    os.makedirs(OUT, exist_ok=True)
    build(os.path.join(OUT, "craftshelf-starter-welcome.pdf"), "Starter package",
          "48 hours", "10", "10", "", None)
    build(os.path.join(OUT, "craftshelf-full-welcome.pdf"), "Full package",
          "5 business days", "30", "30",
          "one free email sample product, set up in your store.", "14 days")


if __name__ == "__main__":
    main()
