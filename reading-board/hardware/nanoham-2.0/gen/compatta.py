#!/usr/bin/env python3
"""Studio di piazzamento compatto (senza piste): stessi componenti e isolamenti, fori e connettori non compatibili con la v1.1.

Tutti i connettori stanno sui bordi con l'imbocco verso l'esterno: morsetti a vite e connettori a 90 gradi. Quelli piccoli della
v1.1 sono riuniti in file doppie (UNITI). I due ingressi digitali (NUOVI) stanno su un morsetto a 5 poli, 3,3 V - IN1 - GND - IN2 - 3,3 V:
contatto pulito tra 3,3 V e IN, oppure 3,3 V esterni tra IN e GND; chiuso = 1, aperto = 0.
JP1 e JP2 (uno per ingresso) danno o tolgono i 3,3 V sul polo accanto a IN. I 10k in serie limitano la corrente nel
Nano spento se la tensione esterna resta presente. I loro componenti stanno sotto il Nano, che è su zoccoli.

Uso: /usr/bin/python3 gen/compatta.py netlist.net uscita.kicad_pcb
Segnala ingombri sovrapposti o fuori scheda e la distanza minima tra i piedini dei tre lati isolati.
"""
import os
import re
import sys

import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

W, H, OX, OY = 80.0, 82.0, 100.0, 60.0
LIBS = "/usr/share/kicad/footprints"
LOCAL = __file__.rsplit("/", 2)[0] + "/lib"
SO8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
R06, C06 = "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric"
FP = {"U1": SO8, "U4": SO8, "C11": C06, "C12": "Capacitor_SMD:CP_Elec_6.3x7.7", "R4": R06, "D0": "LED_SMD:LED_0603_1608Metric"}
FP.update({f"R{n}": R06 for n in (7, 8, 9, 10, 11, 12, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26)})
FP.update({f"C{n}": C06 for n in range(3, 9)})
FP.update({f"D{n}": "LED_SMD:LED_0603_1608Metric" for n in range(1, 5)})

HDR = "Connector_PinHeader_2.54mm:PinHeader_%s_P2.54mm_Horizontal"
FP.update({"J15": HDR % "1x02", "J17": HDR % "1x03"})
UNITI = {"J5": ("OUT", HDR % "2x02", {"J5", "J6"}), "J13": ("Vout", HDR % "2x04", {"J9", "J12", "J13"}),
         "J11": ("I2C", HDR % "2x05", {"J7", "J11"}), "J8": ("5V 3V3", HDR % "2x02", {"J8", "J14"}),
         "U2": ("Sonde", HDR % "2x03", {"U2", "U3"})}
ESD, JP = "Diode_SMD:D_SOD-323", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical"
NUOVI = {"J19": ("3V3 IN1 GND IN2 3V3", "NanoHam:TB_XY302V-3.5-5P"), "R38": ("100", R06), "R39": ("2.2k", R06), "R40": ("2.2k", R06), "R41": ("10k", R06),
         "R42": ("10k", R06), "C24": ("100n", C06), "C25": ("100n", C06), "D9": ("ESD3Z5V0", ESD), "D10": ("ESD3Z5V0", ESD),
         "JP1": ("3V3 IN1", JP), "JP2": ("3V3 IN2", JP)}
SOTTO_NANO = {"R38", "R39", "R40", "R41", "R42", "C24", "C25", "D9", "D10"}

POS = {
    "H1": (3.65, 3.65, 0), "H2": (76.35, 3.65, 0), "H5": (3.65, 78.35, 0), "H6": (76.35, 78.35, 0),
    # alimentazione, tutta sul lato sinistro e in basso
    "U7": (16.19, 44.75, 180), "F1": (4.6, 66.2, 0), "J10": (9.7, 78.3, 0), "C9": (22.3, 77.0, 180), "C10": (30.6, 76.0, 90),
    "U12": (36.6, 67.3, 180), "C23": (31.6, 71.6, 0), "J18": (41.6, 78.3, 0), "R36": (45.4, 64.6, 0), "R37": (45.4, 71.4, 0),
    "D8": (45.4, 68.0, 0),
    "C13": (32.6, 31.4, 0), "U8": (32.8, 39.4, 0), "C11": (38.9, 43.0, 90), "C12": (43.8, 39.4, 0), "R4": (30.0, 45.6, 0), "D0": (33.6, 45.6, 0),
    # ingressi: morsetti sul bordo alto, partitori e operazionali subito sotto
    "J1": (14.2, 3.7, 180), "J2": (21.8, 3.7, 180), "J3": (29.4, 3.7, 180), "J4": (37.0, 3.7, 180), "J13": (42.0, 6.7, 90),
    "U4": (36.2, 14.2, 0), "U1": (36.2, 22.6, 0), "C21": (36.2, 10.4, 0), "C22": (36.2, 18.8, 0),
    "A1": (69.0, 41.6, 180),
    # connettori sul bordo destro
    "J15": (75.8, 8.97, 0), "J5": (73.3, 15.14, 0), "J19": (76.3, 35.57, 90),
    "J11": (73.3, 39.43, 0), "J8": (73.3, 53.2, 0), "U2": (73.3, 59.37, 0), "J17": (75.8, 68.04, 0),
    "R38": (61.4, 28.2, 0), "D9": (65.8, 22.6, 0), "R39": (65.8, 24.6, 0), "R41": (61.4, 22.6, 0), "C24": (61.4, 24.6, 0),
    "D10": (65.8, 31.8, 0), "R40": (65.8, 33.8, 0), "R42": (61.4, 31.8, 0), "C25": (61.4, 33.8, 0),
    "JP1": (60.5, 48.6, 90), "JP2": (66.9, 48.6, 90),
    # DAC sopra il suo morsetto
    "J16": (55.2, 76.8, 0), "U10": (56.8, 58.0, 0), "C14": (56.8, 54.6, 0), "C15": (56.8, 52.2, 0), "R29": (56.8, 61.4, 0),
    "U11": (65.4, 60.0, 0), "C16": (65.4, 56.4, 0), "FB1": (62.6, 54.2, 0), "R30": (61.8, 64.2, 0), "R31": (61.8, 65.9, 0),
    "R33": (68.6, 64.2, 0), "R34": (68.6, 65.9, 0), "R32": (57.4, 68.0, 0), "R35": (63.6, 68.0, 0), "D6": (57.4, 70.1, 0), "D7": (63.6, 70.1, 0),
}
for i, (a, b, c, s, k) in enumerate((("R15", "R16", "C17", "R19", "C5"), ("R20", "R21", "C18", "R22", "C6"),
                                     ("R7", "R8", "C19", "R9", "C3"), ("R10", "R11", "C20", "R12", "C4"))):
    x, y = (30.2 if i % 2 == 0 else 42.2), 12.4 + 8.4 * (i // 2)
    for j, r in enumerate((a, b, c)):
        POS[r] = (x, y + 1.7 * j, 0)
    POS[s], POS[k] = (48.6, 10.6 + 3.6 * i, 0), (48.6, 12.3 + 3.6 * i, 0)
for i, (r, c) in enumerate((("R18", "C8"), ("R17", "C7"))):
    POS[r], POS[c] = (48.6, 28.6 + 3.6 * i, 0), (48.6, 30.3 + 3.6 * i, 0)
for i in range(4):
    POS[f"D{i + 1}"], POS[f"R{23 + i}"] = (32.0 + 4.2 * i, 52.6, 90), (32.0 + 4.2 * i, 56.2, 90)

txt = open(sys.argv[1]).read()
comps = {}
for b in re.split(r'\n    \(comp ', txt[txt.index("(components"):txt.index("(libparts")])[1:]:
    g = lambda k: (re.search(r'\(%s "([^"]*)"\)' % k, b) or [0, ""])[1]
    comps[g("ref")] = (g("value"), g("footprint"))
net = {(r, p): m.group(1) for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]*)"\)(.*?)(?=\n    \(net |\Z)', txt, re.S)
       for r, p in re.findall(r'\(ref "([^"]+)"\) \(pin "([^"]+)"', m.group(2))}
for k, (v, q) in NUOVI.items():
    comps[k] = (v, q)
for k, (v, q, _) in UNITI.items():
    comps[k], FP[k] = (v, q), q
SKIP = {"H3", "H4"}.union(*(u[2] for u in UNITI.values())) - set(UNITI)     # bastano quattro fori
FUORI = {"A1", "J15", "J17"} | set(UNITI)                                   # USB e pin a 90 gradi sporgono dal bordo
TB5 = f"{LOCAL}/NanoHam.pretty/TB_XY302V-3.5-5P.kicad_mod"
if not os.path.exists(TB5):         # provvisorio: ricavato dal 2 poli della stessa serie, da confrontare con il pezzo vero
    t = open(TB5.replace("5P", "2P")).read().replace("3.5-2P", "3.5-5P").replace("2 poli", "5 poli").replace(" (LCSC C784940), misure dai", ", misure ricavate dal 2 poli dei")
    t = t.replace("(end 5.25", "(end 15.75").replace("(end 5.37", "(end 15.87").replace("(end 5.55", "(end 16.05").rstrip()[:-1]
    for n in (3, 4, 5):
        t += f'\n  (pad "{n}" thru_hole circle (at {3.5 * (n - 1):g} 0) (size 2 2) (drill 1.1) (layers "*.Cu" "*.Mask"))'
    open(TB5, "w").write(t + "\n)\n")
assert set(comps) - SKIP == set(POS), (set(comps) - SKIP) ^ set(POS)

board = pcbnew.NewBoard(sys.argv[2])
nets = {n: pcbnew.NETINFO_ITEM(board, n) for n in sorted(set(net.values()))}
for n in nets.values():
    board.Add(n)
for ref, (x, y, a) in POS.items():
    lib, name = FP.get(ref, comps[ref][1]).split(":")
    f = pcbnew.FootprintLoad(f"{LOCAL}/{lib}.pretty" if lib == "NanoHam" else f"{LIBS}/{lib}.pretty", name)
    f.SetReference(ref); f.SetValue(comps[ref][0])
    f.SetPosition(VECTOR2I(FromMM(OX + x), FromMM(OY + y))); f.SetOrientationDegrees(a)
    f.Reference().SetVisible(False)
    for p in f.Pads():
        if (ref, p.GetNumber()) in net and ref not in UNITI:
            p.SetNet(nets[net[ref, p.GetNumber()]])
    board.Add(f)
for a, b in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FromMM(0.1))
    s.SetStart(VECTOR2I(FromMM(OX + a[0]), FromMM(OY + a[1]))); s.SetEnd(VECTOR2I(FromMM(OX + b[0]), FromMM(OY + b[1]))); board.Add(s)

fps = list(board.GetFootprints())
yard = {}
for f in fps:
    f.BuildCourtyardCaches()
    q = f.GetCourtyard(pcbnew.F_CrtYd)
    yard[f.GetReference()] = q
    bb = q.BBox()
    r = [ToMM(bb.GetLeft()) - OX, ToMM(bb.GetTop()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY]
    if f.GetReference() not in FUORI and (r[0] < 0 or r[1] < 0 or r[2] > W or r[3] > H):
        print("fuori scheda", f.GetReference(), [round(v, 2) for v in r])
refs = sorted(yard)
for i, a in enumerate(refs):
    for b in refs[i + 1:]:
        if not ("A1" in (a, b) and {a, b} & SOTTO_NANO) and yard[a].Collide(yard[b], 0):
            q, z = yard[a].BBox(), yard[b].BBox()
            print("sovrapposti", a, b, *[[round(ToMM(v) - o, 1) for v, o in ((k.GetLeft(), OX), (k.GetTop(), OY), (k.GetRight(), OX), (k.GetBottom(), OY))] for k in (q, z)])
RES = {net["J18", "1"], net["J18", "2"], net["D8", "1"], net["D8", "2"]}
PRI = {net["U7", "1"], net["U7", "2"], net["U7", "6"], net["J10", "1"]}
side = {"reset": [], "ingresso": [], "scheda": []}
for f in fps:
    for p in f.Pads():
        n = p.GetNetname() or ("libero" if f.GetReference() in {**UNITI, **NUOVI} else "")
        if n:
            side["reset" if n in RES else "ingresso" if n in PRI else "scheda"].append((p.GetEffectiveShape(), f.GetReference()))
for a, b in (("reset", "ingresso"), ("reset", "scheda"), ("ingresso", "scheda")):
    d = 0
    while d < 12 and not any(s.Collide(t, FromMM(d + 0.5)) for s, _ in side[a] for t, _ in side[b]):
        d += 0.5
    print(f"{a} / {b}: piedini distanti almeno {d} mm", [(r, q) for s, r in side[a] for t, q in side[b] if s.Collide(t, FromMM(d + 0.5))][:3])
pcbnew.SaveBoard(sys.argv[2], board)
