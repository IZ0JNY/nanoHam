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
W, H = 100.0, 100.0
OX, OY = 100.0, 60.0                       # origine della scheda sul foglio
FPDIR = "/usr/share/kicad/footprints"
LOCAL = __file__.rsplit("/", 2)[0] + "/lib"
VIN_RAW, VIN = "Net-(J10-Pin_3)", "Net-(D11-K)"             # prima e dopo il fusibile
SW, BST = "Net-(U7-SW)", "Net-(U7-BST)"
RELE = ("Net-(D14-A1)", "Net-(D14-A2)", "Net-(D15-A1)", "Net-(D15-A2)")      # contatti puliti dei rele', fino a 30 V
RESET = {"Net-(J18-Pin_1)", "Net-(J18-Pin_2)", "Net-(D8-K)", "Net-(D8-A)"}   # isolato dal resto della scheda


# rif: (x, y, angolo). Connettori tutti sui bordi: morsetti con l'imbocco verso l'esterno, gli altri verticali.
# Fra J1-J4 il passo e' continuo. I componenti di IN1 e IN2 stanno sotto il Nano, che e' su zoccoli
POS = {
    "H1": (3.65, 3.65, 0), "H2": (96.35, 3.65, 0), "H3": (3.65, 96.35, 0), "H4": (96.35, 96.35, 0),
    # bordo sinistro: letture e prova A0-A3. Bordo alto: sonde, uscite digitali, USB del Nano
    "J1": (5, 13, 90), "J2": (5, 23.8, 90), "J3": (5, 34.6, 90), "J4": (5, 45.4, 90), "J13": (5, 64.1, 90),
    "A1": (84, 41.6, 180), 
    # bordo destro
    "J19": (95, 20.9, 270), "J7": (95, 54.6, 270), 
    "J15": (95, 83.3, 270), "J20": (27.5, 5, 0), "J5": (53, 5, 0),
    # bordo basso: alimentazione, reset, DAC, contatti dei rele'
    "J10": (20.1, 95, 180), "J18": (36.1, 95, 180), "J16": (54.5, 95, 180), "J21": (73, 95, 180), "J22": (84, 95, 180),
    "K1": (70.3, 81.5, 90), "K2": (81.3, 81.5, 90), "D14": (73, 88, 0), "D15": (84, 88, 0),
    # comando dei rele', sotto il Nano vicino a D8 e D9
    "R45": (80.4, 11.1, 180), "R47": (76.3, 11.1, 0), "Q1": (79.9, 8.6, 180), "D12": (75.2, 8.6, 0),
    "R46": (80.4, 6.1, 180), "R48": (76.3, 6.1, 0), "Q2": (79.9, 3.6, 180), "D13": (75.2, 3.6, 0),
    # ingresso e switching (disposizione del datasheet AP63205)
    "F1": (18, 85, 90), "D11": (25.7, 61.4, 90), "C9": (26.6, 70.4, 270), "U7": (32.5, 61.8, 0), "C28": (32.5, 64.6, 0), "C10": (32.5, 66.8, 0),
    "C26": (35.35, 58.8, 90), "L1": (38.9, 61.6, 0), "C13": (39.1, 66.1, 180), "C11": (39.1, 68.5, 180), "R44": (31.1, 59.2, 0),
    "U8": (52.8, 61.5, 0), "C12": (53.3, 54, 180), "R4": (50, 14, 0), "D0": (53.8, 14, 0),
    # reset remoto isolato
    "U12": (36.1, 77.4, 90), "C23": (31.2, 73.5, 90), "R36": (33.25, 86.7, 90), "R37": (38.95, 86.7, 90), "D8": (36.1, 85.9, 270),
    # letture
    "U4": (24.1, 27.2, 0), "U1": (24.1, 35.6, 0), "C21": (24.1, 23.4, 0), "C22": (24.1, 31.8, 0),
    # DAC
    "U10": (61.6, 58, 0), "C14": (63, 54.6, 0), "C15": (63, 52.2, 0), "R29": (61.6, 61.4, 0),
    "U11": (69.9, 60, 0), "C16": (70.2, 56.4, 0), "FB1": (67.4, 54.2, 0), "R30": (66.6, 64.2, 0), "R31": (66.6, 65.9, 0),
    "R33": (73.4, 64.2, 0), "R34": (73.4, 65.9, 0), "R32": (63.75, 68, 0), "R35": (69.95, 68, 0), "D6": (63.75, 70.1, 0), "D7": (69.95, 70.1, 0),
    # sotto il Nano: filtri delle sonde, protezioni di IN1 e IN2
    "R18": (73.5, 28.4, 0), "C8": (73.5, 30.1, 0), "R17": (73.5, 31.9, 0), "C7": (73.5, 33.6, 0),
    "D9": (80.4, 14.6, 0), "R39": (80.4, 16.6, 0), "R41": (76.3, 14.6, 0), "C24": (76.3, 16.6, 0),
    "D10": (80.4, 22.6, 0), "R40": (80.4, 24.6, 0), "R42": (76.3, 22.6, 0), "C25": (76.3, 24.6, 0),
    # pull-up del bus I2C, protezione di OUT1 e OUT2
    "R49": (52, 28.4, 0), "R50": (52, 30.1, 0), "R51": (62, 12.4, 90), "R52": (63.7, 12.4, 90),
    # ponticelli dei 3,3 V agli ingressi
    "R38": (72.3, 14.6, 0), "R43": (72.3, 22.6, 0), "JP1": (69.5, 48.2, 0), "JP2": (73.5, 48.2, 0),
}
for i, (a, b, c, s, k) in enumerate((("R15", "R16", "C17", "R19", "C5"), ("R20", "R21", "C18", "R22", "C6"),
                                     ("R7", "R8", "C19", "R9", "C3"), ("R10", "R11", "C20", "R12", "C4"))):
    x, y = (18.1 if i % 2 == 0 else 30.1), 25.4 + 8.4 * (i // 2)
    for j, r in enumerate((a, b, c)):
        POS[r] = (x, y + 1.7 * j, 0)
    POS[s], POS[k] = (36.5, 23.6 + 3.6 * i, 0), (36.5, 25.3 + 3.6 * i, 0)
for i in range(4):
    POS[f"D{i + 1}"], POS[f"R{23 + i}"] = (78.6 + 2.6 * i, 48.4, 90), (78.6 + 2.6 * i, 51.6, 270)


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
    r.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))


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
RS = (32.0, 81.1, 40.2)                                        # rame del reset: x1, y1, x2 (fino al bordo basso)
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
QR = (28.0, 50.0)                                              # QR code sul retro: 16,5 mm senza via ne' piazzole passanti
zone(box(QR[0] - 8.4, QR[1] - 8.4, QR[0] + 8.4, QR[1] + 8.4), RAME if not ROUTER else (B_Cu,), keep="v", name="QR")
if ROUTER:                                                     # e senza piste: dietro al QR il fondo deve essere uniforme
    zone(box(QR[0] - 8.4, QR[1] - 8.4, QR[0] + 8.4, QR[1] + 8.4), (B_Cu,), keep="tv", name="QR piste")
for T in (POS["J21"][0], POS["J22"][0]):                       # niente masse e piste della scheda vicino ai contatti
    zone([(T - 2.5, 83.3), (T + 2.9, 83.3), (T + 2.9, 86.6), (T + 5.2, 86.6), (T + 5.2, H), (T - 5.2, H), (T - 5.2, 86.6), (T - 2.5, 86.6)],
         RAME, keep="tvc" if ROUTER else "c", name="CONTATTI RELE")
if ROUTER:
    zone([(RS[0] - G, H), (RS[0] - G, RS[1] - G), (RS[2] + G, RS[1] - G), (RS[2] + G, H)], RAME, keep="tvc", name="RESET")
    k = dict(lock=True)
    # ingresso e nodo di commutazione: corti e larghi, tutti sul lato F
    track(VIN_RAW, F_Cu, 2.5, pad("F1", "1"), (18, 89.5), (17.56, 89.94), pad("J10", "4"), pad("J10", "3"), **k)
    x, y = pad("U7", "3")
    track(VIN, F_Cu, 3, pad("F1", "2"), (25.7, 63.9), (25.7, 66.1), (29.3, 66.1), **k)
    track(VIN, F_Cu, 1.6, (25.7, 64.5), (30.1, 64.5), (30.1, 66.8), **k)
    track(VIN, F_Cu, 0.6, (x, y), (x, 64.6), (31.05, 66.8), **k)
    track(SW, F_Cu, 0.6, pad("U7", "5"), (35.1, 61.8), pad("L1", "1"), **k)
    track(SW, F_Cu, 1.6, (35.7, 61.8), pad("L1", "1"), **k)
    track(SW, F_Cu, 0.4, pad("C26", "1"), (35.1, 61.8), **k)
    track(BST, F_Cu, 0.4, pad("U7", "6"), (34, 60.5), (34, 58.325), pad("C26", "2"), **k)
    # +5 V: da L1 e dai condensatori d'uscita al regolatore, poi dal piano In2 al resto della scheda
    track("+5V", F_Cu, 2.2, (40.9, 60.3), (40.9, 68.5), **k)
    track("+5V", F_Cu, 1.8, (40.9, 63.8), pad("U8", "3"), **k)
    for x, y in ((42.9, 60.1), (44.1, 60.1), (42.9, 61.3), (44.1, 61.3)):
        via("+5V", x, y, **k)
    track("+5V", F_Cu, 2.2, (40.9, 60.7), (43.7, 60.7), **k)
    track("+5V", F_Cu, 0.6, pad("K2", "1"), (77.5, 82.7), (66.5, 82.7), pad("K1", "1"), **k)        
    for i in range(4):                                         # LED e resistenza, uno sotto l'altra
        track(f"Net-(D{i + 1}-K)", F_Cu, 0.25, pad(f"D{i + 1}", "1"), pad(f"R{23 + i}", "1"), **k)
    # massa dello switching: tante via vicino a U7 e ai condensatori (calore e correnti impulsive)
    for x, y in ((35.6, 65.2), (35.6, 66.5), (35.6, 67.8), (33.3, 69.4), (34.6, 69.4)):
        via("GND", x, y, 0.6, 0.3, **k)
    track("GND", F_Cu, 0.6, pad("C10", "2"), (35.6, 66.8), pad("C13", "2"), **k)
    track("+3.3V", F_Cu, 2, pad("U8", "2"), (55.95, 61.5), (55.95, 54.0), **k)
    track("+3.3V", F_Cu, 1.6, (55.95, 54.0), pad("C12", "1"), **k)
else:
    zone([(RS[0] - G, H), (RS[0] - G, RS[1] - G), (RS[2] + G, RS[1] - G), (RS[2] + G, H), (RS[2], H), (RS[2], RS[1]), (RS[0], RS[1]), (RS[0], H)],
         RAME, keep="tvc", name="BARRIERA")
    track("Net-(J18-Pin_2)", F_Cu, 0.4, pad("J18", "2"), pad("R36", "1"))
    track("Net-(J18-Pin_1)", F_Cu, 0.4, pad("J18", "1"), pad("R37", "1"))
    track("Net-(D8-K)", F_Cu, 0.4, pad("R36", "2"), (33.25, 83.75), pad("U12", "1"))
    track("Net-(D8-K)", F_Cu, 0.4, pad("D8", "1"), pad("U12", "1"))
    track("Net-(D8-A)", F_Cu, 0.4, pad("R37", "2"), (38.95, 83.75), pad("U12", "2"))
    track("Net-(D8-A)", F_Cu, 0.4, pad("D8", "2"), pad("R37", "2"))
    for i, n in enumerate("12"):                               # comune e aperto: rele', TVS, morsetto
        for net, p, q, t in ((RELE[2 * i], "3", "1", "2"), (RELE[2 * i + 1], "4", "2", "1")):
            track(net, F_Cu, 1.2, pad("K" + n, p), pad(f"D{14 + i}", q), pad("J2" + n, t))
    zone(box(50.6, 58.1, 58.0, 64.9), (F_Cu,), "+3.3V", 1, 0.3, name="+3V3 U8")     # rame per il calore di U8
    zone(box(39.7, 59.1, 44.9, 69.9), (F_Cu,), "+5V", 2, 0.3, name="+5V uscita", solid=True)
    zone([(16.5, 61.5), (27.7, 61.5), (27.7, 62.5), (31.8, 62.5), (31.8, 67.8), (16.5, 67.8)], (F_Cu,), VIN, 3, 0.2, name="VIN", solid=True)
if ROUTER:                                 # ogni piazzola SMD di massa e di +5 V scende subito al suo piano interno
    import tracks
    tracks.fanout(board, P, netobj, {"GND": 0.3, "+5V": 0.4}, skip={("U8", "3"), ("L1", "2"), ("C11", "1"), ("C13", "1"), ("K2", "1")})
zone(SCHEDA, (F_Cu, In1_Cu, B_Cu), "GND", name="GND")
zone(SCHEDA, (In2_Cu,), "+5V", name="+5V piano")


def label(t, x, y, s=1.0, a=0, just=0, th=None, back=False):
    q = pcbnew.PCB_TEXT(board); q.SetText(t); q.SetPosition(P(x, y)); q.SetLayer(pcbnew.B_SilkS if back else F_SilkS); q.SetMirrored(back)
    q.SetTextSize(VECTOR2I(FromMM(s), FromMM(s))); q.SetTextThickness(FromMM(th or s * 0.16)); q.SetTextAngleDegrees(a)
    q.SetHorizJustify({-1: pcbnew.GR_TEXT_H_ALIGN_LEFT, 0: pcbnew.GR_TEXT_H_ALIGN_CENTER, 1: pcbnew.GR_TEXT_H_ALIGN_RIGHT}[just])
    board.Add(q)


if not ROUTER:
    import silk
    silk.draw(label, seg, moveref, hide, F_SilkS)
    for n, x, y in (("Logo_DC-Lab_retro", 38.0, 28.0), ("Simbolo_DC-Lab_fronte", 83.0, 63.0), ("QR_sito_retro", *QR)):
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
