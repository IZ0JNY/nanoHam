#!/usr/bin/env python3
"""Genera NanoHam-2.0.kicad_pcb dalla netlist dello schema: contorno, piazzamento, zone, serigrafia.

Uso: /usr/bin/python3 gen/pcb.py netlist.net uscita.kicad_pcb [--per-router]
Con --per-router il reset remoto e' una zona vietata: l'autorouter tocca solo il lato GND.
"""
import math
import re
import sys

import pcbnew
from pcbnew import F_Cu, B_Cu, In1_Cu, In2_Cu, F_SilkS, Edge_Cuts, VECTOR2I, FromMM

netfile, out = sys.argv[1:3]
ROUTER = "--per-router" in sys.argv
W, H = 100.0, 80.0
OX, OY = 100.0, 60.0                       # origine della scheda sul foglio
FPDIR = "/usr/share/kicad/footprints"
LOCAL = __file__.rsplit("/", 2)[0] + "/lib"
VIN_RAW, VIN_F, VIN = "Net-(J10-Pin_2)", "Net-(F1-Pad1)", "Net-(D11-K)"      # morsetto, dopo Q3, dopo il fusibile
SW, BST = "Net-(U7-SW)", "Net-(U7-BST)"
RELE = ("Net-(D14-A1)", "Net-(D14-A2)", "Net-(D15-A1)", "Net-(D15-A2)")      # contatti puliti dei rele', fino a 30 V
RESET = {"Net-(J18-Pin_1)", "Net-(J18-Pin_2)", "Net-(D8-K)", "Net-(D8-A)"}   # isolato dal resto della scheda


# rif: (x, y, angolo). Connettori tutti sui bordi: morsetti a vite con l'ingresso dei fili verso l'esterno, gli altri pettini verticali.
# I componenti di IN1 e IN2 stanno sotto il Nano, che e' su zoccoli
POS = {
    "H1": (3.65, 3.65, 0), "H2": (96.35, 3.65, 0), "H3": (3.65, 76.35, 0), "H4": (96.35, 76.35, 0),
    # bordo alto: letture, uscite delle letture, USB del Nano. Bordo sinistro: sonde di temperatura, lontane da cio' che scalda
    "J1": (13.6, 5.7, 0), "J2": (25.05, 5.7, 0), "J3": (36.5, 5.7, 0), "J4": (47.95, 5.7, 0), "J13": (57.8, 2.3, 0),
    "A1": (84, 41.6, 180), "U2": (2.5, 12.1, 0), "U3": (2.5, 22.4, 0),
    # bordo destro
    "J19": (94.3, 14.4, 270), "J20": (94.3, 26.2, 270), "J7": (91.2, 39.4, 0), "J11": (97.9, 39.4, 0),
    "J8": (91.2, 55, 0), "J14": (97.9, 55, 0), "J15": (97.9, 63, 0), "J5": (86.5, 74.5, 0),
    # bordo basso: alimentazione, reset, DAC, contatti dei rele'
    "J10": (18.2, 74.3, 180), "J18": (35.47, 77.2, 270), "J16": (48, 74.3, 180), "J21": (62.9, 74.4, 180), "J22": (74.4, 74.4, 180),
    "RL1": (60.2, 59.9, 90), "RL2": (71.7, 59.9, 90), "D14": (62.9, 67.2, 0), "D15": (74.4, 67.2, 0),
    # comando dei rele', sotto il Nano vicino a D8 e D9
    "R45": (80.4, 11.1, 180), "R47": (76.3, 11.1, 0), "Q1": (79.9, 8.6, 180), "D12": (75.2, 8.6, 0),
    "R46": (80.4, 6.1, 180), "R48": (76.3, 6.1, 0), "Q2": (79.9, 3.6, 180), "D13": (75.2, 3.6, 0),
    # ingresso e switching (disposizione del datasheet AP63205)
    "F1": (5.3, 59.5, 90), "D11": (13, 35.9, 90), "C9": (13.9, 44.9, 270), "U7": (19.8, 36.3, 0), "C28": (19.8, 39.1, 0), "C10": (19.8, 41.3, 0),
    "C26": (22.65, 33.3, 90), "L1": (26.2, 36.1, 0), "C13": (26.4, 40.6, 180), "C11": (26.4, 43, 180), "R44": (18.4, 33.7, 0),
    "U8": (41.8, 36, 0), "C12": (41.5, 28.5, 180), "R4": (40, 19, 0), "D0": (43.8, 19, 0),
    # protezione da polarita' invertita: J10, Q3, F1
    "Q3": (15.4, 54.0, 0), "R53": (14.2, 57.9, 0), "R54": (14.2, 59.6, 180), "Q4": (14.2, 62.7, 180), "R55": (18.3, 64.0, 0), "R56": (18.3, 60.9, 0),
    # resistenze in serie alle uscite digitali
    "R57": (86.0, 70.2, 0), "R58": (91.6, 70.2, 0),
    # reset remoto isolato
    "U12": (34.2, 57.4, 90), "C23": (25.1, 46.2, 90), "R49": (35.5, 45.0, 0), "R50": (35.5, 46.7, 0), "R36": (31.35, 66.7, 90), "R37": (37.05, 66.7, 90), "D8": (34.2, 65.9, 270),
    # letture
    "U4": (18.6, 18.2, 0), "U1": (18.6, 26.6, 0), "C21": (18.6, 14.4, 0), "C22": (18.6, 22.8, 0),
    # DAC
    "U10": (41.6, 47, 0), "C14": (43, 43.6, 0), "C15": (43, 41.2, 0), "R29": (41.6, 50.4, 0),
    "U11": (49.9, 49, 0), "C16": (50.2, 45.4, 0), "FB1": (47.4, 43.2, 0), "R30": (46.6, 53.2, 0), "R31": (46.6, 54.9, 0),
    "R33": (53.4, 53.2, 0), "R34": (53.4, 54.9, 0), "R32": (43.75, 57, 0), "R35": (49.95, 57, 0), "D6": (43.75, 59.1, 0), "D7": (49.95, 59.1, 0),
    # sotto il Nano: filtri delle sonde, protezioni di IN1 e IN2
    "R18": (72.6, 30.0, 0), "C8": (72.6, 31.7, 0), "R17": (72.6, 33.4, 0), "C7": (72.6, 35.1, 0),
    "D18": (62.4, 43.0, 180), "D19": (62.4, 40.6, 180),
    # ponticelli dei 3,3 V agli ingressi
    "JP1": (71.2, 47.9, 90), "JP2": (71.2, 51.5, 90),
}
for i, (a, b, c, s, k) in enumerate((("R15", "R16", "C17", "R19", "C5"), ("R20", "R21", "C18", "R22", "C6"),
                                     ("R7", "R8", "C19", "R9", "C3"), ("R10", "R11", "C20", "R12", "C4"))):
    x, y = (12.6 if i % 2 == 0 else 24.6), 16.4 + 8.4 * (i // 2)
    for j, r in enumerate((a, b, c)):
        POS[r] = (x, y + 1.7 * j, 0)
    POS[s], POS[k] = (31.0, 14.6 + 3.6 * i, 0), (31.0, 16.3 + 3.6 * i, 0)
for r, (x, y) in {"D9": (79.6, 14.2), "R38": (73.6, 14.2), "D20": (79.9, 18.2), "R39": (75.9, 17.4), "R41": (75.9, 19.1), "C24": (72.3, 17.4), "R59": (72.3, 19.1)}.items():
    POS[r] = (x, y, 0)                                          # ingressi digitali: IN1, e IN2 8 mm piu' in basso
    POS[{"D9": "D10", "R38": "R43", "D20": "D21", "R39": "R40", "R41": "R42", "C24": "C25", "R59": "R60"}[r]] = (x, y + 8, 0)
SPIE = (("D3", "R25"), ("D4", "R26"), ("D1", "R23"), ("D2", "R24"), ("D16", "R51"), ("D17", "R52"))      # IN1, IN2, OUT1, OUT2, RL1, RL2
for i, (d, r) in enumerate(SPIE):
    y = 49.8 + 2.7 * i + 1.6 * (i // 2)                        # a coppie
    POS[d], POS[r] = (82.0, y, 180), (84.97, y, 0)


def P(x, y):
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))


txt = open(netfile).read()
comps = {}
for b in re.split(r'\n    \(comp ', txt[txt.index("(components"):txt.index("(libparts")])[1:]:
    g = lambda k: (re.search(r'\(%s "([^"]*)"\)' % k, b) or [0, ""])[1]
    comps[g("ref")] = dict(value=g("value"), fp=g("footprint"),
                           uuid=re.findall(r'\(tstamps "([^"]+)"\)', b)[-1].split()[0],
                           lcsc=(re.search(r'\(name "LCSC"\) "([^"]*)"', b) or [0, ""])[1])
pads = {}
nets = []
for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]*)"\)(.*?)(?=\n    \(net |\Z)', txt, re.S):
    name = m.group(1)
    nets.append(name)
    for r, p in re.findall(r'\(ref "([^"]+)"\) \(pin "([^"]+)"', m.group(2)):
        pads[r, p] = name
assert set(comps) == set(POS), set(comps) ^ set(POS)

board = pcbnew.NewBoard(out)
board.SetCopperLayerCount(4)               # F segnali, In1 massa intera, In2 +5 V, B segnali; massa anche negli spazi liberi di F e B
board.SetLayerType(In1_Cu, pcbnew.LT_POWER); board.SetLayerType(In2_Cu, pcbnew.LT_POWER)       # i due piani restano interi: segnali solo su F e B
RAME = (F_Cu, In1_Cu, In2_Cu, B_Cu)
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = FromMM(0.15)
ds.m_CopperEdgeClearance = FromMM(0.4)
ds.m_SolderMaskMinWidth = 0
ns = ds.m_NetSettings
d = ns.m_DefaultNetClass
d.SetClearance(FromMM(0.15)); d.SetTrackWidth(FromMM(0.25)); d.SetViaDiameter(FromMM(0.7)); d.SetViaDrill(FromMM(0.35))
for cname, width in (("Alim5V", 0.5), ("Alim3V3", 0.4)):
    c = pcbnew.NETCLASS(cname)
    c.SetClearance(FromMM(0.15)); c.SetTrackWidth(FromMM(width)); c.SetViaDiameter(FromMM(0.8)); c.SetViaDrill(FromMM(0.4))
    ns.m_NetClasses[cname] = c

netobj = {}
for n in nets:
    if ROUTER and n in RESET | set(RELE):
        continue
    netobj[n] = pcbnew.NETINFO_ITEM(board, n)
    board.Add(netobj[n])

for ref, c in sorted(comps.items()):
    lib, name = c["fp"].split(":")
    fp = pcbnew.FootprintLoad(f"{LOCAL}/{lib}.pretty" if lib == "NanoHam" else f"{FPDIR}/{lib}.pretty", name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref); fp.SetValue(c["value"])
    fp.SetPath(pcbnew.KIID_PATH("/" + c["uuid"]))
    if c["lcsc"]:
        fp.SetProperty("LCSC", c["lcsc"])
    fp.SetLocalClearance(0)                # vale la distanza della classe, non quella della libreria
    if ref in ("JP1", "JP2"):                # il riquadro intorno ai due piedini lo disegna silk.py
        for g in [g for g in fp.GraphicalItems() if g.GetLayer() == F_SilkS]:
            fp.Remove(g)
    x, y, a = POS[ref]
    fp.SetPosition(P(x, y)); fp.SetOrientationDegrees(a)
    for p in fp.Pads():
        n = pads.get((ref, p.GetNumber()))
        if n in netobj:
            p.SetNet(netobj[n])
    r = fp.Reference()
    r.SetTextSize(VECTOR2I(FromMM(0.8), FromMM(0.8))); r.SetTextThickness(FromMM(0.13))
    board.Add(fp)


def hide(ref):
    board.FindFootprintByReference(ref).Reference().SetVisible(False)


def moveref(ref, x, y, a=0, size=0.8):
    r = board.FindFootprintByReference(ref).Reference()
    r.SetPosition(P(x, y)); r.SetTextAngleDegrees(a - board.FindFootprintByReference(ref).GetOrientationDegrees()); r.SetKeepUpright(True)
    r.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); r.SetTextThickness(FromMM(max(0.15, size * 0.16)))


for r in ("H1", "H2", "H3", "H4"):
    hide(r)


def seg(x1, y1, x2, y2, layer, w):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(x1, y1)); s.SetEnd(P(x2, y2)); s.SetLayer(layer); s.SetWidth(FromMM(w)); board.Add(s)


R = 2.0                                    # contorno con angoli raggiati
for a, b in (((R, 0), (W - R, 0)), ((W, R), (W, H - R)), ((W - R, H), (R, H)), ((0, H - R), (0, R))):
    seg(*a, *b, Edge_Cuts, 0.1)
k = R * (1 - 2 ** -0.5)
for s, m, e in (((0, R), (k, k), (R, 0)), ((W - R, 0), (W - k, k), (W, R)),
                ((W, H - R), (W - k, H - k), (W - R, H)), ((R, H), (k, H - k), (0, H - R))):
    c = pcbnew.PCB_SHAPE(board); c.SetShape(pcbnew.SHAPE_T_ARC)
    c.SetArcGeometry(P(*s), P(*m), P(*e)); c.SetLayer(Edge_Cuts); c.SetWidth(FromMM(0.1)); board.Add(c)


def zone(pts, layers, net=None, prio=0, clr=0.25, keep=None, name="", solid=False):
    z = pcbnew.ZONE(board)
    ls = pcbnew.LSET()
    for l in layers:
        ls.AddLayer(l)
    z.SetLayerSet(ls)
    o = z.Outline(); o.NewOutline()
    for x, y in pts:
        o.Append(P(x, y))
    z.SetZoneName(name)
    if keep:
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks("t" in keep); z.SetDoNotAllowVias("v" in keep)
        z.SetDoNotAllowCopperPour("c" in keep); z.SetDoNotAllowPads("p" in keep); z.SetDoNotAllowFootprints(False)
    else:
        z.SetNet(netobj[net]); z.SetAssignedPriority(prio)
        z.SetLocalClearance(FromMM(clr)); z.SetMinThickness(FromMM(0.25))
        z.SetThermalReliefGap(FromMM(0.3)); z.SetThermalReliefSpokeWidth(FromMM(0.6 if prio == 0 else 1.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)
    return z


def box(x1, y1, x2, y2):
    return [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]


# Il reset remoto e' isolato: intorno al suo rame c'e' una barriera di almeno 2,8 mm
E = 0.5
RS = (30.1, 61.1, 38.3)                                        # rame del reset: x1, y1, x2 (fino al bordo basso)
G = 2.9
SCHEDA = [(E, E), (W - E, E), (W - E, H - E), (RS[2] + G, H - E), (RS[2] + G, RS[1] - G), (RS[0] - G, RS[1] - G), (RS[0] - G, H - E), (E, H - E)]


def track(net, lay, wd, *path, lock=False):
    for a, b in zip(path, path[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(*a)); t.SetEnd(P(*b)); t.SetWidth(FromMM(wd)); t.SetLayer(lay); t.SetNet(netobj[net]); t.SetLocked(lock); board.Add(t)


def via(net, x, y, d=0.8, h=0.4, lock=False):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(P(x, y)); v.SetWidth(FromMM(d)); v.SetDrill(FromMM(h)); v.SetNet(netobj[net]); v.SetLocked(lock); board.Add(v)


def pad(ref, n):
    q = board.FindFootprintByReference(ref).FindPadByNumber(n).GetPosition()
    return pcbnew.ToMM(q.x) - OX, pcbnew.ToMM(q.y) - OY


zone(box(69.9, 40.3, 82.9, 45.6), RAME, keep="tvc", name="ANTENNA")
for h in ("H3", "H4"):                                         # le teste delle viti non devono toccare il rame
    x, y = POS[h][:2]
    zone([(x + 3.6 * math.cos(math.pi * i / 12), y + 3.6 * math.sin(math.pi * i / 12)) for i in range(24)], RAME, keep="tvc", name=f"VITE {h}")
QR = (16.5, 60.0)                                              # QR code sul retro: 16,5 mm senza via ne' piazzole passanti
zone(box(QR[0] - 8.4, QR[1] - 8.4, QR[0] + 8.4, QR[1] + 8.4), RAME if not ROUTER else (B_Cu,), keep="v", name="QR")
if ROUTER:                                                     # e senza piste: dietro al QR il fondo deve essere uniforme
    zone(box(QR[0] - 8.4, QR[1] - 8.4, QR[0] + 8.4, QR[1] + 8.4), (B_Cu,), keep="tv", name="QR piste")
for T in (POS["D14"][0], POS["D15"][0]):                       # niente masse e piste della scheda vicino ai contatti
    zone([(T - 2.5, 61.7), (T + 2.9, 61.7), (T + 2.9, 66.3), (T + 5.2, 66.3), (T + 5.2, H), (T - 5.2, H), (T - 5.2, 66.3), (T - 2.5, 66.3)],
         RAME, keep="tvc" if ROUTER else "c", name="CONTATTI RELE")
if ROUTER:
    zone(box(99.3, 3, 100, 77), RAME, keep="v", name="BORDO")
    zone([(RS[0] - G, H), (RS[0] - G, RS[1] - G), (RS[2] + G, RS[1] - G), (RS[2] + G, H)], RAME, keep="tvc", name="RESET")
    k = dict(lock=True)
    # ingresso e nodo di commutazione: corti e larghi, tutti sul lato F
    a, b = pad("Q3", "5"), pad("Q3", "8")
    track(VIN_RAW, F_Cu, 1.5, a, b, **k)
    track(VIN_RAW, F_Cu, 2.5, (a[0] + 0.4, 54.0), (21.6, 57.0), (21.6, 66.5), pad("J10", "2"), **k)
    a, b = pad("Q3", "1"), pad("Q3", "3")
    track(VIN_F, F_Cu, 1.5, a, b, **k)
    track(VIN_F, F_Cu, 2.5, (a[0] - 0.4, a[1] + 1.2), (9.6, a[1] + 1.2), pad("F1", "1"), **k)
    x, y = pad("U7", "3")
    track(VIN, F_Cu, 3, pad("F1", "2"), (13.0, 38.4), (13.0, 40.6), (16.6, 40.6), **k)
    track(VIN, F_Cu, 1.6, (13.0, 39.0), (17.4, 39.0), (17.4, 41.3), **k)
    track(VIN, F_Cu, 0.6, (x, y), (x, 39.1), (18.35, 41.3), **k)
    track(SW, F_Cu, 0.6, pad("U7", "5"), (22.4, 36.3), pad("L1", "1"), **k)
    track(SW, F_Cu, 1.6, (23.0, 36.3), pad("L1", "1"), **k)
    track(SW, F_Cu, 0.4, pad("C26", "1"), (22.4, 36.3), **k)
    track(BST, F_Cu, 0.4, pad("U7", "6"), (21.3, 35.0), (21.3, 32.825), pad("C26", "2"), **k)
    # +5 V: da L1 e dai condensatori d'uscita al regolatore, poi dal piano In2 al resto della scheda
    track("+5V", F_Cu, 2.2, (28.2, 34.8), (28.2, 43.0), **k)
    track("+5V", F_Cu, 1.8, (28.2, 38.3), pad("U8", "3"), **k)
    for x, y in ((30.2, 34.6), (31.4, 34.6), (30.2, 35.8), (31.4, 35.8)):
        via("+5V", x, y, **k)
    track("+5V", F_Cu, 2.2, (28.2, 35.2), (31.0, 35.2), **k)
    track("+5V", F_Cu, 0.6, pad("RL2", "1"), (pad("RL2", "1")[0] - 1.0, 61.1), (56.4, 61.1), pad("RL1", "1"), **k)          # bobina di K2: niente via dietro al QR
    for n, p in (("+3.3V", "2"), ("Net-(A1-SCL{slash}A5)", "4"), ("Net-(A1-SDA{slash}A4)", "5")):       # i due connettori I2C sono in parallelo
        track(n, B_Cu, 0.4 if n == "+3.3V" else 0.25, pad("J7", p), pad("J11", p), **k)
    x, y = pad("R20", "1")                                     # READ2: passa sul retro sotto le altre letture
    track("Net-(J2-Pin_1)", B_Cu, 0.25, pad("J2", "1"), (pad("J2", "1")[0], y - 2.7), (x - 0.6, y - 1.26), **k)
    via("Net-(J2-Pin_1)", x - 0.6, y - 1.26, 0.7, 0.35, **k)
    track("Net-(J2-Pin_1)", F_Cu, 0.25, (x - 0.6, y - 1.26), (x, y), **k)
    for d, r in SPIE:                                          # LED e resistenza, uno accanto all'altra
        track(f"Net-({d}-K)", F_Cu, 0.25, pad(d, "1"), pad(r, "1"), **k)
    # massa dello switching: tante via vicino a U7 e ai condensatori (calore e correnti impulsive)
    for x, y in ((22.9, 39.7), (22.9, 41.0), (22.9, 42.3), (20.6, 43.9), (21.9, 43.9)):
        via("GND", x, y, 0.6, 0.3, **k)
    track("GND", F_Cu, 0.6, pad("C10", "2"), (22.9, 41.3), pad("C13", "2"), **k)
    track("+3.3V", F_Cu, 2, pad("U8", "2"), (44.95, 36.0), (44.95, 28.5), pad("C12", "1"), **k)
else:
    zone([(RS[0] - G, H), (RS[0] - G, RS[1] - G), (RS[2] + G, RS[1] - G), (RS[2] + G, H), (RS[2], H), (RS[2], RS[1]), (RS[0], RS[1]), (RS[0], H)],
         RAME, keep="tvc", name="BARRIERA")
    track("Net-(J18-Pin_2)", F_Cu, 0.4, pad("J18", "2"), pad("R36", "1"))
    track("Net-(J18-Pin_1)", F_Cu, 0.4, pad("J18", "1"), pad("R37", "1"))
    track("Net-(D8-K)", F_Cu, 0.4, pad("R36", "2"), (31.35, 63.75), pad("U12", "1"))
    track("Net-(D8-K)", F_Cu, 0.4, pad("D8", "1"), pad("U12", "1"))
    track("Net-(D8-A)", F_Cu, 0.4, pad("R37", "2"), (37.05, 63.75), pad("U12", "2"))
    track("Net-(D8-A)", F_Cu, 0.4, pad("D8", "2"), pad("R37", "2"))
    for i, n in enumerate("12"):                               # comune e aperto: rele', TVS, morsetto
        for net, p, q, t in ((RELE[2 * i], "3", "1", "2"), (RELE[2 * i + 1], "4", "2", "1")):
            track(net, F_Cu, 1.2, pad("RL" + n, p), pad(f"D{14 + i}", q), pad("J2" + n, t))
    zone(box(39.6, 32.6, 47.0, 39.4), (F_Cu,), "+3.3V", 1, 0.3, name="+3V3 U8")     # rame per il calore di U8
    zone(box(27.0, 33.6, 32.2, 44.4), (F_Cu,), "+5V", 2, 0.3, name="+5V uscita", solid=True)
    zone([(3.8, 36.0), (15.0, 36.0), (15.0, 37.0), (19.1, 37.0), (19.1, 42.3), (3.8, 42.3)], (F_Cu,), VIN, 3, 0.2, name="VIN", solid=True)
if ROUTER:                                 # ogni piazzola SMD di massa e di +5 V scende subito al suo piano interno
    import tracks
    tracks.fanout(board, P, netobj, {"GND": 0.3, "+5V": 0.4}, skip={("U8", "3"), ("L1", "2"), ("C11", "1"), ("C13", "1"), ("RL2", "1")})
zone(SCHEDA, (F_Cu, In1_Cu, B_Cu), "GND", name="GND")
zone(SCHEDA, (In2_Cu,), "+5V", name="+5V piano")


def label(t, x, y, s=1.0, a=0, just=0, th=None, back=False, w=1.0):
    q = pcbnew.PCB_TEXT(board); q.SetText(t); q.SetPosition(P(x, y)); q.SetLayer(pcbnew.B_SilkS if back else F_SilkS); q.SetMirrored(back)
    q.SetTextSize(VECTOR2I(FromMM(s * w), FromMM(s))); q.SetTextThickness(FromMM(th or max(0.15, s * 0.16))); q.SetTextAngleDegrees(a)
    q.SetHorizJustify({-1: pcbnew.GR_TEXT_H_ALIGN_LEFT, 0: pcbnew.GR_TEXT_H_ALIGN_CENTER, 1: pcbnew.GR_TEXT_H_ALIGN_RIGHT}[just])
    board.Add(q)


if not ROUTER:
    import silk
    silk.draw(label, seg, moveref, hide, F_SilkS)
    for n, x, y in (("Logo_DC-Lab_retro", 32.0, 26.0), ("Logo_DC-Lab_fronte", 55.4, 26.0), ("QR_sito_retro", *QR)):
        fp = pcbnew.FootprintLoad(f"{LOCAL}/NanoHam.pretty", n)
        fp.SetFPID(pcbnew.LIB_ID("NanoHam", n)); fp.SetPosition(P(x, y)); board.Add(fp)
    if len(sys.argv) > 3 and sys.argv[3].endswith(".json"):
        import tracks
        tracks.restore(board, sys.argv[3], P, netobj)
        tracks.stitch(board, P, netobj, W, H)

board.BuildConnectivity()
if not ROUTER:
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(out, board)
if ROUTER:
    print("DSN", pcbnew.ExportSpecctraDSN(board, out.replace(".kicad_pcb", ".dsn")))
