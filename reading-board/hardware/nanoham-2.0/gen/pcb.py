#!/usr/bin/env python3
"""Genera NanoHam-2.0.kicad_pcb dalla netlist dello schema: contorno, piazzamento, zone, serigrafia.

Uso: /usr/bin/python3 gen/pcb.py netlist.net uscita.kicad_pcb [--per-router]
Con --per-router il lato isolato e' una zona vietata: l'autorouter tocca solo il lato GND.
"""
import re
import sys

import pcbnew
from pcbnew import F_Cu, B_Cu, F_SilkS, Edge_Cuts, VECTOR2I, FromMM

netfile, out = sys.argv[1:3]
ROUTER = "--per-router" in sys.argv
W, H = 91.0, 100.0
OX, OY = 100.0, 60.0                       # origine della scheda sul foglio
FPDIR = "/usr/share/kicad/footprints"
LOCAL = __file__.rsplit("/", 2)[0] + "/lib"
VIN_RAW, VIN_F = "Net-(J10-Pin_1)", "Net-(U7-VIN+)"      # prima e dopo il fusibile
ONOFF = "Net-(U7-ON{slash}~{OFF})"
RESET = {"Net-(J18-Pin_1)", "Net-(J18-Pin_2)", "Net-(D8-K)", "Net-(D8-A)"}   # terzo potenziale: ne' GND ne' GND_IN
PRIMARY = {VIN_RAW, VIN_F, "GND_IN", ONOFF} | RESET

# rif: (x, y, angolo). Fino a y = 58 la scheda e' la v1.1: stesse posizioni di Gerber e Pick&Place (y = 58 - y EasyEDA)
POS = {
    "J1": (6.223, 13.578, 270), "J2": (6.223, 23.611, 270), "J3": (6.223, 33.263, 270), "J4": (6.223, 42.788, 270),
    "R15": (12.19, 14.69, 270), "R16": (15.62, 14.69, 90), "R20": (12.19, 25.23, 270), "R21": (15.62, 25.23, 90),
    "R7": (12.19, 34.89, 270), "R8": (15.62, 34.89, 90), "R10": (12.19, 44.03, 270), "R11": (15.62, 44.03, 90),
    "U4": (27.682, 15.862, 270), "U1": (27.682, 32.626, 270),
    # 2.0: primo polo dei filtri accanto ai partitori, disaccoppiamento di U4 e U1
    "C17": (17.55, 14.69, 90), "C18": (17.55, 25.23, 90), "C19": (17.55, 34.89, 90), "C20": (17.55, 44.03, 90),
    "C21": (27.0, 25.75, 180), "C22": (30.2, 40.25, 270),
    "R19": (33.78, 9.61, 90), "C5": (38.99, 9.36, 270), "R22": (33.78, 15.71, 90), "C6": (38.99, 15.58, 90),
    "R9": (34.04, 33.23, 90), "C3": (38.99, 33.24, 270), "R12": (34.04, 38.95, 90), "C4": (38.99, 38.95, 90),
    "R18": (22.48, 45.43, 90), "C8": (27.81, 45.68, 270), "C7": (34.04, 45.68, 270), "R17": (38.99, 45.68, 90),
    "J8": (14.605, 4.279, 270), "J11": (19.304, 4.025, 90), "J7": (19.304, 7.575, 90), "J14": (34.544, 4.279, 90),
    "J9": (24.892, 12.026, 270), "J12": (34.417, 21.043, 0), "J13": (38.989, 21.043, 0),
    "U2": (15.24, 52.285, 90), "U3": (33.528, 52.285, 90), "A1": (61.087, 44.792, 180),
    "J15": (65.786, 2.628, 0), "J6": (70.612, 2.12, 90), "J5": (78.359, 5.93, 270),
    "D1": (75.56, 13.58, 90), "D2": (73.02, 13.58, 90), "D3": (70.48, 13.58, 90), "D4": (67.94, 13.58, 90),
    "R23": (75.56, 21.3, 270), "R24": (73.02, 21.3, 270), "R25": (70.48, 21.3, 270), "R26": (67.94, 21.3, 270),
    "U8": (70.35, 36.05, 0), "C12": (81.78, 36.31, 0), "R4": (72.26, 44.94, 0), "D0": (78.87, 44.92, 180),
    "H1": (5.203, 4.051, 0), "H2": (86.228, 3.797, 0), "H3": (5.330, 53.962, 0), "H4": (86.101, 53.708, 0),
    # ---- nuovo: lato isolato
    "J10": (4.2, 82.0, 270), "F1": (19.5, 94.4, 0), "C9": (17.6, 84.0, 180), "C10": (33.0, 88.6, 180), "U7": (39.2, 77.24, 90),
    # ---- nuovo: reset remoto, isolato anche dal lato ingresso
    "J18": (4.2, 66.5, 270), "R36": (11.0, 64.1, 0), "R37": (11.0, 73.6, 0), "D8": (9.8, 69.0, 270), "U12": (17.2, 69.0, 0), "C23": (21.9, 73.6, 0),
    # ---- nuovo: uscita 5 V
    "C13": (78.9, 84.0, 90), "C11": (69.3, 41.4, 0),
    # ---- nuovo: DAC
    "U10": (70.0, 53.7, 0), "C14": (68.6, 50.5, 0), "C15": (69.2, 48.3, 0), "R29": (68.8, 57.2, 0), "J17": (64.2, 54.5, 0),
    "U11": (79.0, 55.6, 90), "R33": (78.85, 50.9, 180), "R34": (81.85, 50.9, 0), "C16": (75.85, 50.9, 180), "FB1": (75.85, 49.2, 180),
    "R30": (77.75, 60.6, 180), "R31": (80.8, 60.6, 0),
    "R32": (77.2, 63.7, 0), "R35": (77.2, 65.4, 0), "D7": (77.2, 68.4, 180), "D6": (77.2, 73.6, 180), "J16": (85.6, 75.3, 90),
    "H5": (5.2, 94.9, 0), "H6": (86.1, 94.9, 0),
}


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
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = FromMM(0.15)
ds.m_CopperEdgeClearance = FromMM(0.4)
ds.m_SolderMaskMinWidth = 0
ns = ds.m_NetSettings
d = ns.m_DefaultNetClass
d.SetClearance(FromMM(0.15)); d.SetTrackWidth(FromMM(0.25)); d.SetViaDiameter(FromMM(0.7)); d.SetViaDrill(FromMM(0.35))
for cname, width in (("Alim5V", 1.0), ("Alim3V3", 0.4)):
    c = pcbnew.NETCLASS(cname)
    c.SetClearance(FromMM(0.15)); c.SetTrackWidth(FromMM(width)); c.SetViaDiameter(FromMM(0.8)); c.SetViaDrill(FromMM(0.4))
    ns.m_NetClasses[cname] = c

netobj = {}
for n in nets:
    if ROUTER and n in PRIMARY:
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


for r in ("H1", "H2", "H3", "H4", "H5", "H6"):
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


BX, BY = 45.0, 61.0                        # bordo del lato isolato
GAP = 3.4                                  # barriera
RX, RY = 17.0, 75.0                        # angolo del reset remoto: rame del LED a x < RX - GAP e y < RY
E = 0.5
if ROUTER:
    zone(box(0, BY - GAP, BX + GAP, H), (F_Cu, B_Cu), keep="tvc", name="ISOLATO")
else:
    zone([(0, BY - GAP), (BX + GAP, BY - GAP), (BX + GAP, H), (BX, H), (BX, BY), (0, BY)], (F_Cu, B_Cu),
         keep="tvcp", name="BARRIERA")
    # lato ingresso: tutto il riquadro tranne l'angolo del reset remoto (RX, RY), che ha la sua barriera
    zone([(0, RY), (RX - GAP, RY), (RX - GAP, BY), (RX, BY), (RX, RY + GAP), (0, RY + GAP)], (F_Cu, B_Cu), keep="tvcp", name="BARRIERA RESET")
    zone([(RX, BY), (BX, BY), (BX, H - E), (E, H - E), (E, RY + GAP), (RX, RY + GAP)], (F_Cu, B_Cu), "GND_IN", clr=0.5, name="GND_IN")
    # VIN_RAW: J10 -> F1; VIN_F: F1 -> C9, C10 e piedino 1 del TRACO, senza altro rame sotto il convertitore
    zone([(2.6, 80.4), (11.0, 80.4), (11.0, 91.6), (20.9, 91.6), (20.9, 97), (8.6, 97), (8.6, 84), (2.6, 84)], (F_Cu,), VIN_RAW, 3, 0.5,
         name="VIN_RAW", solid=True)
    zone([(37.2, 75.4), (41.2, 75.4), (41.2, 87.8), (43.4, 87.8), (43.4, 97), (39.4, 97), (39.4, 91), (19.2, 91),
          (19.2, 82.2), (23.2, 82.2), (23.2, 89.6), (33.2, 89.6), (33.2, 87.8), (37.2, 87.8)], (F_Cu,), VIN_F, 2, 0.5, name="VIN_F", solid=True)

    def wire(net, wd, *path):
        for a, b in zip(path, path[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(P(*a)); t.SetEnd(P(*b)); t.SetWidth(FromMM(wd)); t.SetLayer(F_Cu); t.SetNet(netobj[net]); board.Add(t)

    pad = lambda ref, n: (lambda q: (pcbnew.ToMM(q.x) - OX, pcbnew.ToMM(q.y) - OY))(board.FindFootprintByReference(ref).FindPadByNumber(n).GetPosition())
    wire("Net-(J18-Pin_1)", 0.4, pad("J18", "1"), (6.4, 64.1), pad("R36", "1"))
    wire("Net-(J18-Pin_2)", 0.4, pad("J18", "2"), (7.0, 73.6), pad("R37", "1"))
    wire("Net-(D8-K)", 0.4, pad("R36", "2"), pad("U12", "1"), (11.0, 67.73), pad("D8", "1"))
    wire("Net-(D8-A)", 0.4, pad("R37", "2"), pad("U12", "2"), (11.0, 70.27), pad("D8", "2"))
    wire(ONOFF, 0.3, pad("U7", "6"), (39.2, 61.6), (24.2, 61.6), (23.4, 62.4), (23.4, 66.3), pad("U12", "4"))
    wire(ONOFF, 0.3, pad("U12", "4"), (20.3, 69.4), (20.3, 72.8), pad("C23", "1"))
zone([(E, E), (W - E, E), (W - E, H - E), (BX + GAP, H - E), (BX + GAP, BY - GAP), (E, BY - GAP)], (F_Cu, B_Cu),
     "GND", name="GND")
# +5 V: il datasheet del TRACO chiede di non passare sotto il convertitore. Dal piedino 3 il rame esce verso il bordo
# (oltre 3 mm), arriva a C13 e sale sul lato B, largo 3 mm, fino a U8 / C11.
# Prima dello sbroglio sono piste larghe bloccate, cosi' i segnali le scavalcano
if ROUTER:
    def power(lay, wd, *path):
        for a, b in zip(path, path[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(P(*a)); t.SetEnd(P(*b)); t.SetWidth(FromMM(wd)); t.SetLayer(lay); t.SetNet(netobj["+5V"]); t.SetLocked(True)
            board.Add(t)

    power(F_Cu, 3, (59.52, 84.86), (59.52, 90.2), (80.9, 90.2))
    power(F_Cu, 2, (78.9, 90.2), (78.9, 86.8))
    power(B_Cu, 3, (80.9, 90.2), (80.9, 45.2), (65.2, 45.2))
    power(F_Cu, 3, (65.2, 45.2), (65.2, 39.0))
    power(F_Cu, 1.5, (64.4, 46.0), (62.6, 50.0), (45.85, 50.0), (45.85, 44.79))   # VIN del Nano, girando attorno all'antenna
    for x, y in ((80.2, 89.5), (81.6, 89.5), (80.2, 90.9), (81.6, 90.9), (64.4, 44.6), (66.0, 44.6), (64.4, 46.0), (66.0, 46.0)):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(P(x, y)); v.SetWidth(FromMM(0.8)); v.SetDrill(FromMM(0.4)); v.SetNet(netobj["+5V"]); v.SetLocked(True)
        board.Add(v)
    # massa dove il piano sul lato F resta tagliato: sotto U10 e U11, accanto a C14/C15, fra C3 e C4, fra C5 e C6
    for x, y in ((70.0, 54.2), (78.0, 55.6), (70.7, 49.8), (38.99, 36.1), (38.99, 12.47)):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(P(x, y)); v.SetWidth(FromMM(0.7)); v.SetDrill(FromMM(0.35)); v.SetNet(netobj["GND"]); v.SetLocked(True)
        board.Add(v)
    for a, b in (((67.8, 54.2), (70.0, 54.2)), ((70.0, 54.2), (70.0, 52.7)), ((70.0, 52.7), (72.2, 52.7)),
                 ((38.99, 34.7), (38.99, 37.47)), ((38.99, 10.8), (38.99, 14.1))):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(*a)); t.SetEnd(P(*b)); t.SetWidth(FromMM(0.25)); t.SetLayer(F_Cu); t.SetNet(netobj["GND"]); t.SetLocked(True)
        board.Add(t)
ROUTER or zone([(57.6, 83.0), (61.4, 83.0), (61.4, 88.0), (77.2, 88.0), (77.2, 85.2), (80.6, 85.2), (80.6, 88.0), (82.6, 88.0), (82.6, 92.4),
                (57.6, 92.4)], (F_Cu,), "+5V", 2, 0.3, name="+5V uscita")
ROUTER or zone([(79.4, 92.0), (79.4, 46.8), (63.2, 46.8), (63.2, 43.6), (82.4, 43.6), (82.4, 92.0)], (B_Cu,), "+5V", 2, 0.3, name="+5V dorsale")
ROUTER or zone(box(63.2, 37.2, 68.8, 42.8)[:3] + [(67.2, 42.8), (67.2, 46.8), (63.2, 46.8)], (F_Cu,), "+5V", 2, 0.3, name="+5V U8")
# +3,3 V: rame sotto la linguetta di U8 fino a C12
ROUTER or zone([(71.4, 28.5), (89.5, 28.5), (89.5, 31.5), (81.0, 31.5), (81.0, 42.6), (71.4, 42.6)], (F_Cu,), "+3.3V", 1, 0.3, name="+3V3")
ROUTER or zone(box(47, 43.5, 60, 48.6), (F_Cu, B_Cu), keep="c", name="ANTENNA")


def label(t, x, y, s=1.0, a=0, just=0, th=None, back=False):
    q = pcbnew.PCB_TEXT(board); q.SetText(t); q.SetPosition(P(x, y)); q.SetLayer(pcbnew.B_SilkS if back else F_SilkS); q.SetMirrored(back)
    q.SetTextSize(VECTOR2I(FromMM(s), FromMM(s))); q.SetTextThickness(FromMM(th or s * 0.16)); q.SetTextAngleDegrees(a)
    q.SetHorizJustify({-1: pcbnew.GR_TEXT_H_ALIGN_LEFT, 0: pcbnew.GR_TEXT_H_ALIGN_CENTER, 1: pcbnew.GR_TEXT_H_ALIGN_RIGHT}[just])
    board.Add(q)


if not ROUTER:
    import silk
    silk.draw(label, seg, moveref, hide, F_SilkS, W, H, BX, BY, GAP, RX, RY)
    if len(sys.argv) > 3 and sys.argv[3].endswith(".json"):
        import tracks
        tracks.restore(board, sys.argv[3], P, netobj)
        tracks.stitch(board, P, netobj, W, H, BX, BY, GAP, RX, RY)

board.BuildConnectivity()
if not ROUTER:
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(out, board)
if ROUTER:
    print("DSN", pcbnew.ExportSpecctraDSN(board, out.replace(".kicad_pcb", ".dsn")))
