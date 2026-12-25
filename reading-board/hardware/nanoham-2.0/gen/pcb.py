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
W, H = 70.0, 65.0
OX, OY = 100.0, 60.0                       # origine della scheda sul foglio
FPDIR = "/usr/share/kicad/footprints"
LOCAL = __file__.rsplit("/", 2)[0] + "/lib"
VIN_RAW, VIN = "Net-(J10-Pin_1)", "Net-(D11-K)"             # prima e dopo il fusibile
SW, BST = "Net-(U7-SW)", "Net-(U7-BST)"
RESET = {"Net-(J18-Pin_1)", "Net-(J18-Pin_2)", "Net-(D8-K)", "Net-(D8-A)"}   # isolato dal resto della scheda


# rif: (x, y, angolo). Connettori tutti sui bordi: morsetti con l'imbocco verso l'esterno, gli altri verticali.
# J1-J4 e J19-J20 sono agganciati fra loro (passo 3,5 mm continuo). I componenti di IN1 e IN2 stanno sotto il Nano, che e' su zoccoli
POS = {
    "H1": (3.65, 3.65, 0), "H2": (66.35, 3.65, 0), "H3": (3.65, 61.35, 0), "H4": (66.35, 61.35, 0),
    # bordo alto: letture, uscite delle letture, USB del Nano. Bordo sinistro: sonde di temperatura, lontane da cio' che scalda
    "J1": (12.4, 3.7, 180), "J2": (19.4, 3.7, 180), "J3": (26.4, 3.7, 180), "J4": (33.4, 3.7, 180), "J13": (37.0, 2.3, 0),
    "A1": (58.7, 41.6, 180), "U2": (2.5, 9.1, 0), "U3": (2.5, 17.8, 0),
    # bordo destro
    "J20": (66.3, 12.65, 90), "J19": (66.3, 23.15, 90), "J7": (62.4, 26.95, 0), "J11": (67.5, 26.95, 0),
    "J8": (62.4, 40.75, 0), "J14": (67.5, 40.75, 0), "J15": (67.5, 46.95, 0), "J5": (64.96, 53.15, 0),
    # bordo basso: alimentazione, reset, DAC
    "J10": (9.0, 61.3, 0), "J18": (19.0, 61.3, 0), "J16": (29.55, 59.8, 0), "J17": (46.0, 62.5, 90),
    # ingresso e switching (disposizione del datasheet AP63205)
    "F1": (5.3, 53.5, 90), "D11": (13.0, 29.9, 90), "C9": (13.9, 38.9, 270), "U7": (19.8, 30.3, 0), "C28": (19.8, 33.1, 0), "C10": (19.8, 35.3, 0),
    "C26": (22.65, 27.3, 90), "L1": (26.2, 30.1, 0), "C13": (26.4, 34.6, 180), "C11": (26.4, 37.0, 180), "R44": (18.4, 27.7, 0),
    "U8": (35.8, 30.0, 0), "C12": (35.5, 22.5, 180), "R4": (33.6, 14.0, 0), "D0": (37.4, 14.0, 0),
    # reset remoto isolato
    "U12": (20.75, 45.3, 90), "C23": (25.1, 40.2, 90), "R36": (17.9, 54.6, 90), "R37": (23.6, 54.6, 90), "D8": (20.75, 52.9, 0),
    # letture
    "U4": (14.6, 14.2, 0), "U1": (14.6, 22.6, 0), "C21": (14.6, 10.4, 0), "C22": (14.6, 18.8, 0),
    # DAC
    "U10": (29.6, 41.0, 0), "C14": (31.0, 37.6, 0), "C15": (31.0, 35.2, 0), "R29": (29.6, 44.4, 0),
    "U11": (37.9, 43.0, 0), "C16": (38.2, 39.4, 0), "FB1": (35.4, 37.2, 0), "R30": (34.6, 47.2, 0), "R31": (34.6, 48.9, 0),
    "R33": (41.4, 47.2, 0), "R34": (41.4, 48.9, 0), "R32": (31.75, 51.0, 0), "R35": (37.95, 51.0, 0), "D6": (31.75, 53.1, 0), "D7": (37.95, 53.1, 0),
    # sotto il Nano: filtri delle sonde, protezioni di IN1 e IN2
    "R18": (48.2, 28.4, 0), "C8": (48.2, 30.1, 0), "R17": (48.2, 31.9, 0), "C7": (48.2, 33.6, 0),
    "D9": (55.1, 22.6, 0), "R39": (55.1, 24.6, 0), "R41": (51.0, 22.6, 0), "C24": (51.0, 24.6, 0),
    "D10": (55.1, 14.6, 0), "R40": (55.1, 16.6, 0), "R42": (51.0, 14.6, 0), "C25": (51.0, 16.6, 0),
    # ponticelli dei 3,3 V agli ingressi
    "R38": (46.0, 47.7, 0), "R43": (46.0, 49.4, 0), "JP1": (50.0, 48.3, 90), "JP2": (56.4, 48.3, 90),
}
for i, (a, b, c, s, k) in enumerate((("R15", "R16", "C17", "R19", "C5"), ("R20", "R21", "C18", "R22", "C6"),
                                     ("R7", "R8", "C19", "R9", "C3"), ("R10", "R11", "C20", "R12", "C4"))):
    x, y = (8.6 if i % 2 == 0 else 20.6), 12.4 + 8.4 * (i // 2)
    for j, r in enumerate((a, b, c)):
        POS[r] = (x, y + 1.7 * j, 0)
    POS[s], POS[k] = (27.0, 10.6 + 3.6 * i, 0), (27.0, 12.3 + 3.6 * i, 0)
for i in range(4):
    POS[f"D{i + 1}"], POS[f"R{23 + i}"] = (45.8 + 2.6 * i, 53.9, 90), (45.8 + 2.6 * i, 57.2, 90)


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
board.SetLayerType(In1_Cu, pcbnew.LT_POWER); board.SetLayerType(In2_Cu, pcbnew.LT_POWER)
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
    if ROUTER and n in RESET:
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
RS = (17.0, 49.0, 24.5)                                        # rame del reset: x1, y1, x2 (fino al bordo basso)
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


zone(box(44.6, 40.3, 57.6, 45.6), RAME, keep="tvc", name="ANTENNA")
for h in ("H3", "H4"):                                         # le teste delle viti non devono toccare il rame
    x, y = POS[h][:2]
    zone([(x + 3.6 * math.cos(math.pi * i / 12), y + 3.6 * math.sin(math.pi * i / 12)) for i in range(24)], RAME, keep="tvc", name=f"VITE {h}")
if ROUTER:
    zone([(RS[0] - G, H), (RS[0] - G, RS[1] - G), (RS[2] + G, RS[1] - G), (RS[2] + G, H)], RAME, keep="tvc", name="RESET")
    k = dict(lock=True)
    # ingresso e nodo di commutazione: corti e larghi, tutti sul lato F
    track(VIN_RAW, F_Cu, 2.5, pad("F1", "1"), (5.3, 55.6), (9.0, 59.3), pad("J10", "1"), **k)
    x, y = pad("U7", "3")
    track(VIN, F_Cu, 3, pad("F1", "2"), (13.0, 32.4), (13.0, 34.6), (16.6, 34.6), **k)
    track(VIN, F_Cu, 1.6, (13.0, 33.0), (17.4, 33.0), (17.4, 35.3), **k)
    track(VIN, F_Cu, 0.6, (x, y), (x, 33.1), (18.35, 35.3), **k)
    track(SW, F_Cu, 0.6, pad("U7", "5"), (22.4, 30.3), pad("L1", "1"), **k)
    track(SW, F_Cu, 1.6, (23.0, 30.3), pad("L1", "1"), **k)
    track(SW, F_Cu, 0.4, pad("C26", "1"), (22.4, 30.3), **k)
    track(BST, F_Cu, 0.4, pad("U7", "6"), (21.3, 29.0), (21.3, 26.825), pad("C26", "2"), **k)
    # +5 V: da L1 e dai condensatori d'uscita al regolatore, poi dal piano In2 al resto della scheda
    track("+5V", F_Cu, 2.2, (28.2, 28.8), (28.2, 37.0), **k)
    track("+5V", F_Cu, 1.8, (28.2, 32.3), pad("U8", "3"), **k)
    for x, y in ((29.6, 29.4), (30.7, 29.4), (29.6, 30.5), (30.7, 30.5)):
        via("+5V", x, y, **k)
    track("+5V", F_Cu, 2.2, (28.2, 30.0), (30.4, 30.0), **k)
    # massa dello switching: tante via vicino a U7 e ai condensatori (calore e correnti impulsive)
    for x, y in ((22.9, 33.7), (22.9, 35.0), (22.9, 36.3), (20.6, 37.9), (21.9, 37.9)):
        via("GND", x, y, 0.6, 0.3, **k)
    track("GND", F_Cu, 0.6, pad("C10", "2"), (22.9, 35.3), pad("C13", "2"), **k)
    track("+3.3V", F_Cu, 2, pad("U8", "2"), (38.95, 30.0), (38.95, 22.5), pad("C12", "1"), **k)
else:
    zone([(RS[0] - G, H), (RS[0] - G, RS[1] - G), (RS[2] + G, RS[1] - G), (RS[2] + G, H), (RS[2], H), (RS[2], RS[1]), (RS[0], RS[1]), (RS[0], H)],
         RAME, keep="tvc", name="BARRIERA")
    track("Net-(J18-Pin_1)", F_Cu, 0.4, pad("J18", "1"), (17.9, 60.2), pad("R36", "1"))
    track("Net-(J18-Pin_2)", F_Cu, 0.4, pad("J18", "2"), (23.6, 60.2), pad("R37", "1"))
    track("Net-(D8-K)", F_Cu, 0.4, pad("R36", "2"), (17.9, 51.65), pad("U12", "1"))
    track("Net-(D8-K)", F_Cu, 0.4, pad("D8", "1"), pad("U12", "1"))
    track("Net-(D8-A)", F_Cu, 0.4, pad("R37", "2"), (23.6, 51.65), pad("U12", "2"))
    track("Net-(D8-A)", F_Cu, 0.4, pad("D8", "2"), pad("U12", "2"))
    zone(box(33.6, 26.6, 41.0, 33.4), (F_Cu,), "+3.3V", 1, 0.3, name="+3V3 U8")     # rame per il calore di U8
    zone(box(27.0, 28.4, 31.4, 38.4), (F_Cu,), "+5V", 2, 0.3, name="+5V uscita", solid=True)
    zone([(3.8, 30.0), (15.0, 30.0), (15.0, 31.0), (19.1, 31.0), (19.1, 36.3), (3.8, 36.3)], (F_Cu,), VIN, 3, 0.2, name="VIN", solid=True)
if ROUTER:                                 # ogni piazzola SMD di massa e di +5 V scende subito al suo piano interno
    import tracks
    tracks.fanout(board, P, netobj, {"GND": 0.3, "+5V": 0.4}, skip={("U8", "3"), ("L1", "2"), ("C11", "1"), ("C13", "1")})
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
    for n, x, y in (("Logo_DC-Lab_retro", 23.5, 19.0), ("Simbolo_DC-Lab_fronte", 58.6, 59.0)):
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
