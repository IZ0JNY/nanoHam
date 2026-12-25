#!/usr/bin/env python3
"""Crea in produzione/ i file per JLCPCB: Gerber + fori (zip), BOM e posizioni. Uso: /usr/bin/python3 gen/produzione.py"""
import csv
import os
import shutil
import subprocess
import tempfile
from collections import defaultdict

import pcbnew

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = f"{HERE}/NanoHam-2.0.kicad_pcb"
OUT = f"{HERE}/produzione"
A_MANO = {"U7", "A1"}                      # TRACO e zoccoli del Nano (2 strip da 15 poli, C25503121): si saldano a mano
os.makedirs(OUT, exist_ok=True)

with tempfile.TemporaryDirectory() as t:
    layers = "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
    subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "--subtract-soldermask", "-l", layers, "-o", t + "/", PCB], check=True)
    subprocess.run(["kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "-o", t + "/", PCB], check=True)
    shutil.make_archive(f"{OUT}/NanoHam-2.0-gerber", "zip", t)

board = pcbnew.LoadBoard(PCB)
rows, groups = [], defaultdict(list)
for fp in board.GetFootprints():
    ref = fp.GetReference()
    if ref in A_MANO or ref[0] == "H":
        continue
    pads = [p.GetPosition() for p in fp.Pads()]
    cx = (min(p.x for p in pads) + max(p.x for p in pads)) / 2e6
    cy = (min(p.y for p in pads) + max(p.y for p in pads)) / 2e6
    rows.append([ref, f"{cx:.3f}mm", f"{-cy:.3f}mm", "Top", f"{fp.GetOrientationDegrees() % 360:g}"])
    code = fp.GetProperties().get("LCSC", "")
    groups[fp.GetValue() if not code else code, fp.GetFPIDAsString().split(":")[1], code].append((ref, fp.GetValue()))
with open(f"{OUT}/NanoHam-2.0-posizioni.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    w.writerows(sorted(rows))
with open(f"{OUT}/NanoHam-2.0-BOM.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for (_, fpn, code), refs in sorted(groups.items(), key=lambda g: g[1]):
        w.writerow([refs[0][1], ",".join(sorted(r for r, _ in refs)), fpn, code])
