#!/usr/bin/env python3
"""Crea il QR code del retro come footprint di sola serigrafia: fondo bianco stampato, moduli scuri lasciati al colore della scheda.

Uso: /usr/bin/python3 gen/qr.py https://dc-lab.it/ lib/NanoHam.pretty   (serve il pacchetto Python segno)
"""
import sys

import pcbnew
import segno

URL, OUT = sys.argv[1:3]
MOD, QUIET = 0.5, 4                                            # lato del modulo in mm, moduli di margine bianco
qr = segno.make(URL, error="m", micro=False)
m = [[bool(v) for v in row] for row in qr.matrix_iter(border=QUIET)]
n = len(m)
s = pcbnew.SHAPE_POLY_SET()
u = pcbnew.FromMM(MOD)
o = n * u // 2
for y, row in enumerate(m):
    for x, dark in enumerate(row):
        if not dark:
            s.NewOutline()
            for a, b in ((x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1)):
                s.Append(o - a * u, b * u - o)                 # specchiato: si legge guardando il retro
s.Simplify(pcbnew.SHAPE_POLY_SET.PM_FAST)
s.Fracture(pcbnew.SHAPE_POLY_SET.PM_FAST)
t = ['(footprint "QR_sito_retro" (version 20221018) (generator nanoham_gen) (layer "F.Cu")', f'(descr "QR code: {URL}")',
     '(attr board_only exclude_from_pos_files exclude_from_bom)',
     '(fp_text reference "REF**" (at 0 0) (layer "B.Fab") hide (effects (font (size 1 1) (thickness 0.15))))',
     '(fp_text value "QR_sito_retro" (at 0 2) (layer "B.Fab") hide (effects (font (size 1 1) (thickness 0.15))))']
for i in range(s.OutlineCount()):
    c = s.COutline(i)
    t.append("(fp_poly (pts " + " ".join(f"(xy {pcbnew.ToMM(c.CPoint(j).x):.4f} {pcbnew.ToMM(c.CPoint(j).y):.4f})" for j in range(c.PointCount())) +
             ') (stroke (width 0) (type solid)) (fill solid) (layer "B.SilkS"))')
open(f"{OUT}/QR_sito_retro.kicad_mod", "w").write("\n  ".join(t) + ")\n")
print(qr.designator, f"{n * MOD} mm")
