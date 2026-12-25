#!/usr/bin/env python3
"""Converte il logo DC-Lab (PNG nero su bianco) nei due footprint di sola serigrafia della libreria NanoHam.

Uso: /usr/bin/python3 -I gen/logo.py logo.png lib/NanoHam.pretty
- Logo_DC-Lab_retro: logo intero, largo 36,4 mm: le linee piu' sottili vengono 0,15 mm, il minimo di JLCPCB.
- Logo_DC-Lab_fronte: logo intero, largo 21,5 mm; qui le linee sottili del cerchio sono ingrossate fino a 0,15 mm, il disegno non cambia.
"""
import sys

import numpy as np
import pcbnew
from PIL import Image

SRC, OUT = sys.argv[1:3]
img = np.asarray(Image.open(SRC).convert("L")) < 128


def disk(m, r, grow):
    """Dilatazione (grow) o erosione con un disco di raggio r pixel."""
    a = m if grow else ~m
    p = np.pad(a, r)
    q = np.zeros_like(a)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                q |= p[r + dy:r + dy + a.shape[0], r + dx:r + dx + a.shape[1]]
    return q if grow else ~q


def simplify(pts, eps):
    """Douglas-Peucker su un contorno chiuso."""
    pts = np.asarray(pts, float)
    far = int(np.argmax(((pts - pts[0]) ** 2).sum(1)))

    def dp(a):
        keep, stack = {0, len(a) - 1}, [(0, len(a) - 1)]
        while stack:
            i, j = stack.pop()
            if j - i < 2:
                continue
            d = a[j] - a[i]
            n = np.hypot(*d) or 1
            e = abs(d[0] * (a[i + 1:j, 1] - a[i, 1]) - d[1] * (a[i + 1:j, 0] - a[i, 0])) / n
            k = int(np.argmax(e))
            if e[k] > eps:
                keep.add(i + 1 + k)
                stack += [(i, i + 1 + k), (i + 1 + k, j)]
        return a[sorted(keep)]
    return np.vstack([dp(pts[:far + 1])[:-1], dp(np.vstack([pts[far:], pts[:1]]))[:-1]])


def footprint(name, m, width, layer, mirror, descr):
    ys, xs = np.where(m)
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = m.shape
    mm = width / w
    if mirror:
        m = m[:, ::-1]
    U = 1000                                                   # unita' intere per pixel
    rows = [pcbnew.SHAPE_POLY_SET()]
    s = rows[0]
    for y in range(h):
        d = np.diff(np.concatenate(([0], m[y].astype(np.int8), [0])))
        for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0]):
            s.NewOutline()
            for px, py in ((a, y), (b, y), (b, y + 1), (a, y + 1)):
                s.Append(int(px * U), int(py * U))
    s.Simplify(pcbnew.SHAPE_POLY_SET.PM_FAST)
    out = pcbnew.SHAPE_POLY_SET()

    def chain(c):
        p = [(c.CPoint(i).x / U, c.CPoint(i).y / U) for i in range(c.PointCount())]
        return [(float(x - w / 2) * mm, float(y - h / 2) * mm) for x, y in simplify(p, 1.0)]
    for i in range(s.OutlineCount()):
        out.NewOutline()
        for x, y in chain(s.COutline(i)):
            out.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
        for k in range(s.HoleCount(i)):
            q = chain(s.CHole(i, k))
            if len(q) > 2:
                n = out.NewHole()
                for x, y in q:
                    out.Append(pcbnew.FromMM(x), pcbnew.FromMM(y), -1, n)
    out.Fracture(pcbnew.SHAPE_POLY_SET.PM_FAST)
    side = layer[0]
    t = [f'(footprint "{name}" (version 20221018) (generator nanoham_gen) (layer "F.Cu")', f'(descr "{descr}")',
         '(attr board_only exclude_from_pos_files exclude_from_bom)',
         f'(fp_text reference "REF**" (at 0 0) (layer "{side}.Fab") hide (effects (font (size 1 1) (thickness 0.15))))',
         f'(fp_text value "{name}" (at 0 2) (layer "{side}.Fab") hide (effects (font (size 1 1) (thickness 0.15))))']
    for i in range(out.OutlineCount()):
        c = out.COutline(i)
        t.append("(fp_poly (pts " + " ".join(f"(xy {pcbnew.ToMM(c.CPoint(j).x):.4f} {pcbnew.ToMM(c.CPoint(j).y):.4f})" for j in range(c.PointCount())) +
                 f') (stroke (width 0) (type solid)) (fill solid) (layer "{layer}"))')
    open(f"{OUT}/{name}.kicad_mod", "w").write("\n  ".join(t) + ")\n")
    print(name, f"{width} x {h * mm:.1f} mm, linea sottile {11 * mm:.3f} mm, poligoni {out.OutlineCount()}")


footprint("Logo_DC-Lab_retro", img, 36.4, "B.SilkS", True, "Logo DC-Lab per il lato saldature")
c = np.zeros_like(img)
c[:, :970] = img[:, :970]                                      # solo il cerchio: ingrossa le linee sottili
thick = disk(disk(c, 8, False), 8, True)
footprint("Logo_DC-Lab_fronte", img | disk(c & ~thick, 4, True), 21.5, "F.SilkS", False, "Logo DC-Lab per il lato componenti, linee sottili ingrossate")
