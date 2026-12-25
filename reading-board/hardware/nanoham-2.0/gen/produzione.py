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
# Il Nano non si monta: JLCPCB salda i suoi due zoccoli, uno per fila di piazzole. Sulla scheda c'e' solo la sigla A1.
ZOCCOLI = {"A1A": range(1, 16), "A1B": range(16, 31)}
ZOCCOLO = ("Socket 1x15 2.54 mm", "PinSocket_1x15_P2.54mm_Vertical", "C25503121")
# Rotazione da aggiungere a quella di KiCad: confronto piazzola per piazzola con i footprint della libreria JLCPCB/EasyEDA
ROTAZIONI = {"SOIC-8_3.9x4.9mm_P1.27mm": 270, "TSOT-23-6": 270, "SOT-223-3_TabPin2": 180, "PinHeader_": 270, "PinSocket_": 270,
             "Relay_DPDT_Omron_G6K-2F-Y": 270, "SOT-23": 180, "KF128": 180}
os.makedirs(OUT, exist_ok=True)

with tempfile.TemporaryDirectory() as t:
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
    subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "--subtract-soldermask", "-l", layers, "-o", t + "/", PCB], check=True)
    subprocess.run(["kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "-o", t + "/", PCB], check=True)
    shutil.make_archive(f"{OUT}/NanoHam-2.0-gerber", "zip", t)



def centro(pads):
    return (min(p.x for p in pads) + max(p.x for p in pads)) / 2e6, (min(p.y for p in pads) + max(p.y for p in pads)) / 2e6


board = pcbnew.LoadBoard(PCB)
rows, groups = [], defaultdict(list)
for fp in board.GetFootprints():
    ref = fp.GetReference()
    if ref[0] == "H" or not fp.GetPadCount():        # fori e loghi
        continue
    if ref == "A1":
        for nome, piedini in ZOCCOLI.items():
            cx, cy = centro([p.GetPosition() for p in fp.Pads() if p.GetNumber() in map(str, piedini)])
            rows.append([nome, f"{cx:.3f}mm", f"{-cy:.3f}mm", "Top", "90"])        # fila verticale; pezzo simmetrico
            groups[ZOCCOLO[2], ZOCCOLO[1], ZOCCOLO[2]].append((nome, ZOCCOLO[0]))
        continue
    cx, cy = centro([p.GetPosition() for p in fp.Pads()])
    name = fp.GetFPIDAsString().split(":")[1]
    rot = fp.GetOrientationDegrees() + next((r for n, r in ROTAZIONI.items() if name.startswith(n)), 0)
    rows.append([ref, f"{cx:.3f}mm", f"{-cy:.3f}mm", "Top", f"{rot % 360:g}"])
    code = fp.GetProperties().get("LCSC", "")
    groups[fp.GetValue() if not code else code, name, code].append((ref, fp.GetValue()))
with open(f"{OUT}/NanoHam-2.0-posizioni.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    w.writerows(sorted(rows))
with open(f"{OUT}/NanoHam-2.0-BOM.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for (_, fpn, code), refs in sorted(groups.items(), key=lambda g: g[1]):
        w.writerow([refs[0][1], ",".join(sorted(r for r, _ in refs)), fpn, code])
# Pezzi che si inseriscono a mano, senza saldare: si comprano a parte
SCHEDE = 2                                                  # prototipo
A_PARTE = [("Arduino Nano ESP32 con pin", "", 1, "A1"),
           ("Fusibile 5x20 mm 1,6 A ritardato", "", 1, "F1"),
           ("Ponticello passo 2,54 mm", "", 2, "JP1 e JP2")]
with open(f"{OUT}/NanoHam-2.0-da-comprare-a-parte.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Pezzo", "Codice LCSC", "Per scheda", f"Per {SCHEDE} schede", "Uso"])
    w.writerows((n, c, q, q * SCHEDE, u) for n, c, q, u in A_PARTE)
