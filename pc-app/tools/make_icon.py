# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
# Run: python tools/make_icon.py nanoham_pc/assets  (needs Pillow; only to redraw the icon)
"""nanoHam Console icon: a small populated PCB in isometric 3D. Writes icon.ico (16..256) and icon PNGs."""
import math, sys
from PIL import Image, ImageDraw, ImageFilter

S = 1024
K = 50.0
C30, S30 = math.cos(math.pi / 6), 0.5
OX, OY = S / 2, 205


def P(x, y, z=0.0):
    return (OX + (x - y) * C30 * K, OY + (x + y) * S30 * K - z * K)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + ((c[3],) if len(c) == 4 else ())


def box(d, x0, y0, x1, y1, z0, z1, col, top=None, out=None):
    top = top or col
    d.polygon([P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), P(x1, y0, z1)], fill=shade(col, 0.62))
    d.polygon([P(x0, y1, z0), P(x1, y1, z0), P(x1, y1, z1), P(x0, y1, z1)], fill=shade(col, 0.80))
    d.polygon([P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)], fill=top, outline=out)


def ell(cx, cy, z, r):
    x, y = P(cx, cy, z)
    a, b = r * K * math.sqrt(2) * C30, r * K * math.sqrt(2) * S30
    return [x - a, y - b, x + a, y + b]


def cyl(d, cx, cy, r, z0, z1, col, topcol):
    x, y0 = P(cx, cy, z0)
    _, y1 = P(cx, cy, z1)
    a = r * K * math.sqrt(2) * C30
    d.ellipse(ell(cx, cy, z0, r), fill=shade(col, 0.55))
    n = 60
    for i in range(n):                       # side, lit from the left
        t0, t1 = i / n, (i + 1) / n
        f = 0.55 + 0.6 * math.sin(math.pi * (1 - t0) ** 1.3) * (1 - 0.5 * t0)
        d.rectangle([x - a + 2 * a * t0, y1, x - a + 2 * a * t1 + 1, y0], fill=shade(col, f))
    d.ellipse(ell(cx, cy, z1, r), fill=topcol)


def draw(simple):
    global S30
    S30 = 0.8 if simple else 0.5   # small icons: a steeper view, the board fills more of the square
    GREEN = (22, 128, 70, 255)
    GOLD = (226, 178, 62, 255)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    if not simple:  # soft shadow (too blurry for the 16-32 px icons)
        sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(sh).polygon([P(0.4, 0.6, -0.9), P(10.6, 0.6, -0.9), P(10.6, 10.8, -0.9), P(0.4, 10.8, -0.9)],
                                   fill=(0, 0, 0, 110))
        img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(22)))
    d = ImageDraw.Draw(img)

    T = 0.7  # board thickness
    box(d, 0, 0, 10, 10, 0, T, GREEN, top=(30, 150, 84, 255))
    # gold edge line on top
    d.line([P(0.25, 0.25, T), P(9.75, 0.25, T), P(9.75, 9.75, T), P(0.25, 9.75, T), P(0.25, 0.25, T)],
           fill=(120, 200, 140, 255), width=5)
    # traces
    W = 13
    for pts in [] if simple else ([(2.3, 5.0), (3.0, 5.0)], [(5.0, 7.0), (5.0, 8.4), (7.2, 8.4)], [(7.0, 4.2), (8.4, 4.2)],
                [(4.0, 3.0), (4.0, 1.6), (6.0, 1.6)], [(7.0, 6.0), (8.0, 6.0), (8.0, 7.2)]):
        d.line([P(x, y, T) for x, y in pts], fill=GOLD, width=W, joint="curve")
    # mounting holes
    for hx, hy in () if simple else ((0.9, 0.9), (9.1, 0.9), (0.9, 9.1), (9.1, 9.1)):
        d.ellipse(ell(hx, hy, T, 0.45), fill=GOLD)
        d.ellipse(ell(hx, hy, T, 0.22), fill=(30, 40, 35, 255))

    z = T
    # electrolytic capacitor (back)
    cyl(d, 2.2, 2.4, 1.15, z, z + 2.6, (40, 90, 190, 255), (200, 205, 215, 255))
    d.line([P(2.2 - 0.6, 2.4, z + 2.6), P(2.2 + 0.6, 2.4, z + 2.6)], fill=(130, 135, 145, 255), width=7)
    d.line([P(2.2, 2.4 - 0.6, z + 2.6), P(2.2, 2.4 + 0.6, z + 2.6)], fill=(130, 135, 145, 255), width=7)
    # pin header (right edge)
    box(d, 8.6, 1.6, 9.5, 5.4, z, z + 0.9, (35, 35, 40, 255))
    for i in range(0 if simple else 4):
        py = 2.0 + i * 0.95
        box(d, 8.92, py - 0.13, 9.18, py + 0.13, z + 0.9, z + 2.0, GOLD)
    # main chip (QFP) with pins
    cx0, cy0, cx1, cy1 = 3.0, 3.6, 7.0, 7.6
    PIN = (205, 210, 218, 255)
    for i in range(0 if simple else 6):
        t = cx0 + 0.45 + i * 0.62
        box(d, t - 0.13, cy0 - 0.35, t + 0.13, cy0, z, z + 0.14, PIN)
        box(d, cx0 - 0.35, t - 0.13 + (cy0 - cx0), cx0, t + 0.13 + (cy0 - cx0), z, z + 0.14, PIN)
    box(d, cx0, cy0, cx1, cy1, z, z + 0.6, (38, 40, 46, 255), top=(52, 55, 62, 255))
    for i in range(0 if simple else 6):
        t = cx0 + 0.45 + i * 0.62
        box(d, t - 0.13, cy1, t + 0.13, cy1 + 0.35, z, z + 0.14, PIN)
        box(d, cx1, t - 0.13 + (cy0 - cx0), cx1 + 0.35, t + 0.13 + (cy0 - cx0), z, z + 0.14, PIN)
    d.ellipse(ell(cx0 + 0.6, cy0 + 0.6, z + 0.6, 0.2), fill=(80, 84, 92, 255))
    # SMD parts
    for (x0, y0, x1, y1, c) in () if simple else ((7.6, 6.6, 8.6, 7.1, (150, 110, 70, 255)), (1.3, 4.3, 1.8, 5.3, (30, 30, 30, 255)),
                                (6.6, 2.0, 7.6, 2.5, (150, 110, 70, 255))):
        box(d, x0, y0, x1, y1, z, z + 0.35, c)
        if x1 - x0 > y1 - y0:
            box(d, x0, y0, x0 + 0.2, y1, z, z + 0.37, PIN); box(d, x1 - 0.2, y0, x1, y1, z, z + 0.37, PIN)
        else:
            box(d, x0, y0, x1, y0 + 0.2, z, z + 0.37, PIN); box(d, x0, y1 - 0.2, x1, y1, z, z + 0.37, PIN)
    # red LED with glow (front)
    gl = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gx, gy = P(2.6, 8.2, z + 0.9)
    ImageDraw.Draw(gl).ellipse([gx - 95, gy - 95, gx + 95, gy + 95], fill=(0, 0, 0, 0) if simple else (255, 60, 40, 150))
    img = Image.alpha_composite(img, gl.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(img)
    if not simple:
        box(d, 2.0, 7.7, 3.2, 8.7, z, z + 0.25, (235, 235, 235, 255))
    cyl(d, 2.6, 8.2, 0.75 if simple else 0.42, z + 0.25, z + 1.0, (230, 40, 30, 255), (255, 120, 100, 255))
    simple or d.ellipse(ell(2.5, 8.1, z + 1.0, 0.15), fill=(255, 220, 210, 255))

    return img


def square(img):
    bb = img.getbbox()
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    side = max(w, h) + 8
    sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sq.paste(img.crop(bb), ((side - w) // 2, (side - h) // 2))
    return sq


out = sys.argv[1]
full, simple = square(draw(False)), square(draw(True))
full.resize((512, 512), Image.LANCZOS).save(f"{out}/icon-512.png")
sizes = [256, 128, 64, 48, 32, 24, 16]
ims = [(full if s >= 48 else simple).resize((s, s), Image.LANCZOS) for s in sizes]
ims[0].save(f"{out}/nanoham.ico", sizes=[(s, s) for s in sizes], append_images=ims[1:])
for s, im in zip(sizes, ims):
    im.save(f"{out}/icon-{s}.png")
prev = Image.new("RGBA", (sum(sizes) + 20 * len(sizes), 560), (240, 242, 246, 255))
ImageDraw.Draw(prev).rectangle([0, 280, prev.width, 560], fill=(32, 32, 32, 255))
x = 10
for s, im in zip(sizes, ims):
    prev.alpha_composite(im, (x, 10)); prev.alpha_composite(im, (x, 290)); x += s + 20
prev.save(f"{out}/preview.png")
big = Image.new("RGBA", (16 * 12 + 24 * 12 + 40, 300), (240, 242, 246, 255))
big.paste(ims[-1].resize((192, 192), Image.NEAREST), (10, 10), ims[-1].resize((192, 192), Image.NEAREST))
big.paste(ims[-2].resize((288, 288), Image.NEAREST), (220, 6), ims[-2].resize((288, 288), Image.NEAREST))
big.save(f"{out}/small-zoom.png")
