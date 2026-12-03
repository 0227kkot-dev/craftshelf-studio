#!/usr/bin/env python3
"""Draws the two Gumroad cover images for the setup packages.

    python3 test/make_covers.py

Writes 1280x720 PNGs into assets/:
    craftshelf-starter-cover.png   Starter Storefront Setup, $149
    craftshelf-full-cover.png      Full Storefront Setup, $349
The colours and type match the site (style.css).
"""

import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")

W, H = 1280, 720
S = 2  # draw at 2x, save at 1x for clean edges

PAPER = (252, 251, 247)
INK = (25, 27, 28)
MUTED = (91, 97, 105)
LINE = (228, 223, 212)
ACCENT = (29, 75, 68)
ACCENT_SOFT = (238, 242, 236)
WARM = (162, 84, 47)

FONTS = "/usr/share/fonts/truetype/liberation/"
F_SERIF = FONTS + "LiberationSerif-Regular.ttf"
F_SANS = FONTS + "LiberationSans-Regular.ttf"
F_SANS_B = FONTS + "LiberationSans-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, int(round(size * S)))


def text(draw, xy, s, fnt, fill, anchor="la"):
    draw.text((xy[0] * S, xy[1] * S), s, font=fnt, fill=fill, anchor=anchor)


def width(s, fnt):
    return fnt.getlength(s) / S


def marker(draw, x, y, color):
    r = 5
    draw.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=color)


def cover(name, label, title, price, bullets, accent, badge=None):
    im = Image.new("RGB", (W * S, H * S), PAPER)
    d = ImageDraw.Draw(im)

    # Header band with the wordmark
    d.rectangle([0, 0, W * S, 92 * S], fill=accent)
    f_word = font(F_SERIF, 30)
    text(d, (72, 46), "CraftShelf", f_word, PAPER, anchor="lm")
    off = 72 + width("CraftShelf", f_word) + 8
    text(d, (off, 46), "Studio", font(F_SANS, 27), (223, 233, 228), anchor="lm")
    text(d, (W - 72, 46), label.upper(), font(F_SANS_B, 17), (223, 233, 228), anchor="rm")

    # Title
    text(d, (72, 158), title, font(F_SERIF, 66), INK)

    # Short accent rule
    d.rectangle([72 * S, 258 * S, (72 + 132) * S, 262 * S], fill=accent)

    # Bullets
    y = 306
    f_b = font(F_SANS, 25)
    for line in bullets:
        marker(d, 79, y + 16, accent)
        text(d, (102, y), line, f_b, INK)
        y += 46

    # Price block
    py = 548
    d.rectangle([72 * S, py * S, 318 * S, (py + 86) * S], fill=ACCENT_SOFT)
    text(d, (96, py + 43), price, font(F_SERIF, 46), accent, anchor="lm")
    text(d, (338, py + 45), "one time", font(F_SANS, 19), MUTED, anchor="lm")

    # Footer line and note
    d.rectangle([72 * S, 664 * S, (W - 72) * S, 665 * S], fill=LINE)
    text(d, (72, 684), "Your Etsy shop is not touched. No passwords shared.",
         font(F_SANS, 18), MUTED)
    if badge:
        bw = width(badge, font(F_SANS_B, 17)) + 40
        d.rounded_rectangle([(W - 72 - bw) * S, 674 * S, (W - 72) * S, 704 * S],
                            radius=6 * S, fill=WARM)
        text(d, (W - 72 - bw / 2, 689), badge, font(F_SANS_B, 17), PAPER, anchor="mm")

    path = os.path.join(OUT, name)
    im.resize((W, H), Image.LANCZOS).save(path, optimize=True)
    print(f"{path}  {os.path.getsize(path) / 1024:.0f} KB")


def main():
    cover(
        "craftshelf-starter-cover.png",
        "Starter package",
        "Starter Storefront Setup",
        "$149",
        [
            "A Gumroad or Payhip store, built from your pattern files",
            "10 products listed with the pages written for you",
            "Pinterest business account, boards and 10 pins",
            "Delivered in 48 hours. The 5-tool pass is included.",
        ],
        ACCENT,
    )
    cover(
        "craftshelf-full-cover.png",
        "Full package",
        "Full Storefront Setup",
        "$349",
        [
            "Everything in Starter, with the store built wider",
            "30 products uploaded and organised",
            "30 pins and a keyword board structure",
            "14 days of support after handover",
        ],
        ACCENT,
        badge="5 business days",
    )


if __name__ == "__main__":
    main()


def thumb(name, big, sub, price):
    """Square 600x600 thumbnail for the Gumroad library and profile."""
    size = 600
    im = Image.new("RGB", (size * S, size * S), ACCENT)
    d = ImageDraw.Draw(im)
    text(d, (48, 56), "CRAFTSHELF STUDIO", font(F_SANS_B, 16), (223, 233, 228))
    text(d, (46, 150), big, font(F_SERIF, 96), PAPER)
    d.rectangle([48 * S, 286 * S, 180 * S, 290 * S], fill=(223, 233, 228))
    text(d, (48, 318), sub, font(F_SANS, 30), (223, 233, 228))
    d.rounded_rectangle([48 * S, 470 * S, 232 * S, 542 * S], radius=8 * S, fill=PAPER)
    text(d, (140, 507), price, font(F_SERIF, 40), ACCENT, anchor="mm")
    path = os.path.join(OUT, name)
    im.resize((size, size), Image.LANCZOS).save(path, optimize=True)
    print(f"{path}  {os.path.getsize(path) / 1024:.0f} KB")
