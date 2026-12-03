#!/usr/bin/env python3
"""Builds assets/before-after.png for the tools page.

One artwork file on the left, the five print files PrintPacker makes on the
right, named exactly as the tool names them (SK.slugify(name, 'artwork') + '_'
+ r.id + '_' + r.tag + '_300dpi.jpg', see sellerkit-global/parts/05_tools_a.js).
Everything is drawn here, so the picture can be rebuilt or recoloured without a
design tool. Rendered at 3x and downsampled, then written as a palette PNG to
stay small.

The five names are laid out to fill the right card, because the longest one
(artwork_iso_a2_420x594mm_300dpi.jpg) has to stay on a single line and still be
readable when the picture is shown at 390 px wide on a phone. The size is fitted
to the measured text width, and the printed line reports it.

    python3 test/make_before_after.py
"""

import math
import os

from PIL import Image, ImageDraw, ImageFont

W, H = 1000, 640
S = 3  # supersample factor
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "assets", "before-after.png")

PAPER = (252, 251, 247)
CARD = (255, 255, 255)
LINE = (228, 223, 212)
LINE_SOFT = (236, 232, 222)
ROW = (252, 251, 247)
INK = (25, 27, 28)
MUTED = (107, 112, 117)
ACCENT = (29, 75, 68)
ACCENT_SOFT = (238, 242, 236)

ART_PAPER = (247, 240, 227)
ART_ARCH = (239, 227, 206)
ART_GROUND = (233, 217, 190)
ART_SUN = (227, 190, 142)
STEM = (47, 71, 60)
LEAF_DARK = (58, 86, 70)
LEAF_LIGHT = (110, 134, 110)

FONTS = "/usr/share/fonts/truetype/liberation/"
F_SERIF = FONTS + "LiberationSerif-Regular.ttf"
F_SANS = FONTS + "LiberationSans-Regular.ttf"
F_SANS_B = FONTS + "LiberationSans-Bold.ttf"
F_MONO = FONTS + "LiberationMono-Regular.ttf"
F_MONO_B = FONTS + "LiberationMono-Bold.ttf"

# The names PrintPacker writes for an unnamed upload (slug falls back to
# "artwork"). id / tag come from RATIOS in parts/05_tools_a.js.
PRINT_NAMES = [
    "artwork_2x3_24x36in_300dpi.jpg",
    "artwork_3x4_18x24in_300dpi.jpg",
    "artwork_4x5_16x20in_300dpi.jpg",
    "artwork_iso_a2_420x594mm_300dpi.jpg",
    "artwork_11x14_11x14in_300dpi.jpg",
]
ZIP_NAME = "artwork_printpack_300dpi.zip"

_cache = {}


def font(path, size):
    key = (path, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(path, int(round(size * S)))
    return _cache[key]


def text_w(text, path, size):
    return font(path, size).getlength(text) / S


def fit_size(text, path, max_w, start, floor):
    """Largest whole-pixel size that keeps text inside max_w."""
    for size in range(start, floor - 1, -1):
        if text_w(text, path, size) <= max_w:
            return size
    return floor


def px(*vals):
    return [v * S for v in vals]


def tracked(draw, xy, text, fnt, fill, tracking=0.0):
    """Draw text with extra letter spacing, in final-image units."""
    x, y = xy[0] * S, xy[1] * S
    track = tracking * S
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += draw.textlength(ch, font=fnt) + track


def leaf(draw, base, angle, length, width, fill):
    """Almond leaf springing from base along angle (degrees, 0 = right)."""
    bx, by = base[0] * S, base[1] * S
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)
    n = 26
    upper, lower = [], []
    for i in range(n + 1):
        t = i / n
        x = t * length * S
        hh = (width * S / 2) * math.sin(math.pi * t) ** 0.85
        upper.append((bx + x * ca + hh * sa, by + x * sa - hh * ca))
        lower.append((bx + x * ca - hh * sa, by + x * sa + hh * ca))
    draw.polygon(upper + lower[::-1], fill=fill)


def point_on(p0, p1, p2, t):
    u = 1 - t
    return (u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
            u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1])


def stem(draw, p0, p1, p2, width):
    """Quadratic bezier stem."""
    pts = [point_on(p0, p1, p2, i / 40) for i in range(41)]
    draw.line([(x * S, y * S) for x, y in pts], fill=STEM,
              width=int(width * S), joint="curve")


def artwork(draw, x, y, w, h):
    """A small botanical print, in the same ivory and deep green as the site."""
    draw.rectangle(px(x, y, x + w, y + h), fill=ART_PAPER)

    ax0, ax1 = x + w * 0.13, x + w * 0.87
    ay0, ay1 = y + h * 0.14, y + h * 0.90
    radius = (ax1 - ax0) / 2
    draw.rectangle(px(ax0, ay0 + radius, ax1, ay1), fill=ART_ARCH)
    draw.pieslice(px(ax0, ay0, ax1, ay0 + radius * 2), 180, 360, fill=ART_ARCH)

    cx, cy, r = x + w * 0.5, y + h * 0.36, w * 0.085
    draw.pieslice(px(cx - r, cy - r, cx + r, cy + r), 0, 360, fill=ART_SUN)

    draw.rectangle(px(ax0, y + h * 0.705, ax1, ay1), fill=ART_GROUND)

    specs = [
        # base, control, tip, in fractions of the print
        ((0.455, 0.885), (0.405, 0.68), (0.315, 0.495)),
        ((0.520, 0.885), (0.530, 0.66), (0.530, 0.440)),
        ((0.575, 0.885), (0.645, 0.72), (0.715, 0.520)),
    ]
    for b, c, tp in specs:
        p0 = (x + w * b[0], y + h * b[1])
        p1 = (x + w * c[0], y + h * c[1])
        p2 = (x + w * tp[0], y + h * tp[1])
        stem(draw, p0, p1, p2, 0.8)
        for i, t in enumerate((0.16, 0.30, 0.44, 0.58, 0.72, 0.85)):
            bx, by = point_on(p0, p1, p2, t)
            ln = w * (0.135 - i * 0.012)
            lean = 40 + 9 * (i % 3)
            if i % 2 == 0:
                ang, fill = -lean, LEAF_DARK
            else:
                ang, fill = 180 + lean, LEAF_LIGHT
            leaf(draw, (bx, by), ang, ln, ln * 0.44, fill)


def file_icon(draw, x, y, color=(168, 163, 150)):
    w, h = 10, 13
    draw.rounded_rectangle(px(x, y, x + w, y + h), radius=2 * S, outline=color,
                           width=int(1.1 * S))
    draw.line(px(x + w - 4, y, x + w, y + 4), fill=color, width=int(1.1 * S))
    draw.line(px(x + w - 4, y, x + w - 4, y + 4), fill=color,
              width=int(1.1 * S))
    draw.line(px(x + w - 4, y + 4, x + w, y + 4), fill=color,
              width=int(1.1 * S))


def folder_icon(draw, x, y, color=ACCENT):
    draw.line(px(x + 1, y + 1, x + 6, y + 1), fill=color, width=int(1.3 * S))
    draw.line(px(x + 6, y + 1, x + 7.5, y + 4), fill=color, width=int(1.3 * S))
    draw.line(px(x + 6, y + 4, x + 1, y + 4), fill=color, width=int(1.3 * S))
    draw.rounded_rectangle(px(x, y + 4, x + 15, y + 14), radius=2 * S,
                           outline=color, width=int(1.3 * S))


def main():
    img = Image.new("RGB", (W * S, H * S), PAPER)
    d = ImageDraw.Draw(img)

    top, bottom = 60, 580
    left = (18, top, 236, bottom)
    right = (300, top, 982, bottom)
    pad_x = 22

    # Left card: the original file, framed. Kept narrow so the file names on
    # the right get every pixel they can.
    d.rounded_rectangle(px(*left), radius=14 * S, fill=CARD, outline=LINE,
                        width=int(1.2 * S))
    aw, ah = 170, 227
    ax = left[0] + (left[2] - left[0] - aw) / 2
    block = ah + 14 + 30 + 4 + 20
    ay = top + (bottom - top - block) / 2
    d.rectangle(px(ax - 6, ay - 6, ax + aw + 6, ay + ah + 6), fill=CARD,
                outline=LINE_SOFT, width=int(1 * S))
    artwork(d, ax, ay, aw, ah)
    cx_left = (left[0] + left[2]) / 2
    d.text((cx_left * S, (ay + ah + 16) * S), "artwork.png",
           font=font(F_SANS_B, 27), fill=INK, anchor="mt")
    d.text((cx_left * S, (ay + ah + 50) * S), "one JPG or PNG",
           font=font(F_SANS, 15), fill=MUTED, anchor="mt")

    # Arrow between the two cards.
    ax0, ax1, acy = left[2] + 10, right[0] - 8, ay + ah * 0.46
    d.line(px(ax0, acy, ax1 - 9, acy), fill=ACCENT, width=int(2.8 * S))
    d.polygon(px(ax1, acy, ax1 - 14, acy - 8, ax1 - 14, acy + 8),
              fill=ACCENT)

    # Right card: the folder PrintPacker writes out.
    d.rounded_rectangle(px(*right), radius=14 * S, fill=CARD, outline=LINE,
                        width=int(1.2 * S))
    ix = right[0] + pad_x
    iy = top + 26
    folder_icon(d, ix, iy + 6)
    d.text(px(ix + 24, iy - 1), "your-artwork", font=font(F_MONO_B, 24),
           fill=ACCENT)
    d.text(px(ix + 24, iy + 32), "one file in", font=font(F_SANS, 15),
           fill=MUTED)
    d.line(px(ix, iy + 64, right[2] - pad_x, iy + 64), fill=LINE,
           width=int(1 * S))

    # Rows: one line per file, the whole name, sized to fit the widest one.
    row_x0, row_x1 = right[0] + 12, right[2] - 12
    icon_x = row_x0 + 16
    name_x = icon_x + 10 + 9
    name_max = row_x1 - 14 - name_x
    name_px = fit_size(max(PRINT_NAMES, key=lambda n: text_w(n, F_SANS, 60)),
                       F_SANS, name_max, start=36, floor=26)
    f_name = font(F_SANS, name_px)

    row_h = 68
    rect_h = row_h - 12
    ry = iy + 82
    for i, name in enumerate(PRINT_NAMES):
        y = ry + i * row_h
        d.rounded_rectangle(px(row_x0, y, row_x1, y + rect_h), radius=8 * S,
                            fill=ROW)
        cy = y + rect_h / 2
        file_icon(d, icon_x, cy - 6.5)
        d.text(px(name_x, cy), name, font=f_name, fill=INK, anchor="lm")

    zy = ry + len(PRINT_NAMES) * row_h + 6
    d.rounded_rectangle(px(row_x0, zy, row_x1, zy + 46), radius=8 * S,
                        fill=ACCENT_SOFT)
    chip_w = 46
    d.rounded_rectangle(px(ix - 2, zy + 11, ix - 2 + chip_w, zy + 35),
                        radius=5 * S, fill=ACCENT)
    d.text(px(ix - 2 + chip_w / 2, zy + 23), "ZIP", font=font(F_MONO_B, 14),
           fill=(255, 255, 255), anchor="mm")
    zip_px = fit_size(ZIP_NAME, F_MONO, row_x1 - 14 - (ix + 54), 19, 13)
    d.text(px(ix + 54, zy + 23), ZIP_NAME, font=font(F_MONO, zip_px),
           fill=(30, 52, 46), anchor="lm")

    full = img.resize((W, H), Image.LANCZOS)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    full.save(OUT, "PNG", optimize=True)
    kb = os.path.getsize(OUT) / 1024
    print(f"wrote {OUT} {full.size[0]}x{full.size[1]} {kb:.1f} KB")
    print(f"file names at {name_px}px, widest "
          f"{text_w(max(PRINT_NAMES, key=lambda n: text_w(n, F_SANS, 60)), F_SANS, name_px):.0f}"
          f" of {name_max:.0f}px available; at 390px wide that is "
          f"{name_px * 358 / W:.1f} CSS px")

    if os.path.getsize(OUT) > 100 * 1024:
        for colors in (128, 96, 64):
            full.convert("P", palette=Image.ADAPTIVE, colors=colors).save(
                OUT, "PNG", optimize=True)
            kb = os.path.getsize(OUT) / 1024
            print(f"re-saved as palette PNG ({colors} colours), {kb:.1f} KB")
            if kb <= 100:
                break


if __name__ == "__main__":
    main()
