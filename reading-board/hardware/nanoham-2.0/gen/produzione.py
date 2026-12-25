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
A_MANO = {"A1"}                            # zoccoli del Nano (2 strip da 15 poli, C25503121): si saldano a mano
# Rotazione da aggiungere a quella di KiCad: confronto piazzola per piazzola con i footprint della libreria JLCPCB/EasyEDA
ROTAZIONI = {"SOIC-8_3.9x4.9mm_P1.27mm": 270, "TSOT-23-6": 270, "SOT-223-3_TabPin2": 180, "PinHeader_": 270, "PinSocket_": 270,
             "Relay_DPDT_Omron_G6K-2F-Y": 270, "SOT-23": 180}
os.makedirs(OUT, exist_ok=True)

with tempfile.TemporaryDirectory() as t:
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
    subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "--subtract-soldermask", "-l", layers, "-o", t + "/", PCB], check=True)
    subprocess.run(["kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "-o", t + "/", PCB], check=True)
    shutil.make_archive(f"{OUT}/NanoHam-2.0-gerber", "zip", t)

board = pcbnew.LoadBoard(PCB)
rows, groups = [], defaultdict(list)
for fp in board.GetFootprints():
    ref = fp.GetReference()
    if ref in A_MANO or ref[0] == "H" or not fp.GetPadCount():        # fori e loghi
        continue
    pads = [p.GetPosition() for p in fp.Pads()]
    cx = (min(p.x for p in pads) + max(p.x for p in pads)) / 2e6
    cy = (min(p.y for p in pads) + max(p.y for p in pads)) / 2e6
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
# Pezzi che JLCPCB non monta: si ordinano a parte su LCSC (Nano, sonde e fusibili dove si vuole)
SCHEDE = 2                                                  # prototipo
A_PARTE = [("Spina estraibile 5,08 mm 2 poli (KF2EDGK-5.08-2P)", "C440880", 7, "READ1-4, reset, relè 1 e 2"),
           ("Spina estraibile 5,08 mm 3 poli (KF2EDGK-5.08-3P)", "C440881", 2, "UART, uscite digitali"),
           ("Spina estraibile 5,08 mm 4 poli (KF2EDGK-5.08-4P)", "C440882", 1, "Vin"),
           ("Spina estraibile 5,08 mm 5 poli (KF2EDGK-5.08-5P)", "C440883", 3, "ingressi, test A0-A3, uscite DAC"),
           ("Spina estraibile 5,08 mm 6 poli (KF2EDGK-5.08-6P)", "C440884", 1, "sonde T1 e T2"),
           ("Spina estraibile 5,08 mm 8 poli (KF2EDGK-5.08-8P)", "C440886", 1, "I2C, 5 V e 3,3 V"),
           ("Zoccolo femmina 1x15 passo 2,54 mm", "C25503121", 2, "Arduino Nano ESP32, da saldare a mano"),
           ("Arduino Nano ESP32 con pin", "", 1, "A1"),
           ("Fusibile 5x20 mm 1,6 A ritardato", "", 1, "F1"),
           ("Ponticello passo 2,54 mm", "", 2, "JP1 e JP2")]
with open(f"{OUT}/NanoHam-2.0-da-comprare-a-parte.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Pezzo", "Codice LCSC", "Per scheda", f"Per {SCHEDE} schede", "Uso"])
    w.writerows((n, c, q, q * SCHEDE, u) for n, c, q, u in A_PARTE)
