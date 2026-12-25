#!/usr/bin/env python3
"""Genera NanoHam-2.0.kicad_sch (schema v1.1, valori della BOM v1.1 montata, modifiche 2.0) e la libreria simboli del progetto.

Coordinate in unità da 1,27 mm (griglia 50 mil). Uso: python3 gen/schema.py
"""
import json, os, re, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
SYM = "/usr/share/kicad/symbols"
NAME = "NanoHam-2.0"
G = 1.27
NS = uuid.UUID("6f0d1c52-2a00-4a57-9d0e-0a0e5a320000")
ROOT = str(uuid.uuid5(NS, "root"))
_n = 0


def uid(tag=None):
    global _n
    _n += 1
    return str(uuid.uuid5(NS, tag or f"obj{_n}"))


# ---------------------------------------------------------------- librerie
def block(text, start):
    d = 0
    q = False
    i = start
    while True:
        c = text[i]
        if q:
            if c == "\\":
                i += 1
            elif c == '"':
                q = False
        elif c == '"':
            q = True
        elif c == "(":
            d += 1
        elif c == ")":
            d -= 1
            if d == 0:
                return text[start:i + 1]
        i += 1


_cache = {}


def raw(lib, name):
    if lib not in _cache:
        _cache[lib] = open(f"{SYM}/{lib}.kicad_sym").read()
    t = _cache[lib]
    return block(t, t.index(f'(symbol "{name}"'))


def flat(lib, name):
    """Simbolo completo, con l'eventuale `extends` risolto."""
    b = raw(lib, name)
    m = re.search(r'\(extends "([^"]+)"\)', b)
    if not m:
        return b
    base = flat(lib, m.group(1)).replace(f'"{m.group(1)}_', f'"{name}_')
    base = base.replace(f'(symbol "{m.group(1)}"', f'(symbol "{name}"', 1)
    for p in re.finditer(r'\(property "([^"]+)" "((?:[^"\\]|\\.)*)"', b):
        base = re.sub(r'(\(property "%s" )"(?:[^"\\]|\\.)*"' % re.escape(p.group(1)),
                      lambda k, v=p.group(2): f'{k.group(1)}"{v}"', base, count=1)
    return base


def nano():
    left = [("17", "3V3", "power_out"), ("27", "VBUS", "power_out"), None, ("3", "~{RESET}", "input"), None,
            ("18", "B0", "input"), ("28", "B1", "input"), None] + \
           [(str(19 + i), n, "bidirectional") for i, n in
            enumerate(["A0", "A1", "A2", "A3", "SDA/A4", "SCL/A5", "A6", "A7"])]
    right = [("30", "VIN", "power_in"), None, ("2", "D0/RX", "bidirectional"), ("1", "D1/TX", "bidirectional")] + \
            [(str(3 + i), n, "bidirectional") for i, n in
             enumerate(["D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "D10/CS", "D11/COPI", "D12/CIPO", "D13/SCK"], 2)]
    e = "(effects (font (size 1.27 1.27)))"
    pins = []

    def pin(typ, x, y, a, n, num):
        pins.append(f'(pin {typ} line (at {x:g} {y:g} {a}) (length 2.54) (name "{n}" {e}) (number "{num}" {e}))')

    for i, p in enumerate(left):
        if p:
            pin(p[2], -17.78, 20.32 - 2.54 * i, 0, p[1], p[0])
    for i, p in enumerate(right):
        if p:
            pin(p[2], 17.78, 20.32 - 2.54 * i, 180, p[1], p[0])
    pin("power_in", -1.27, -25.4, 90, "GND", "4")
    pin("power_in", 1.27, -25.4, 90, "GND", "29")
    return f'''(symbol "Arduino_Nano_ESP32" (in_bom yes) (on_board yes)
    (property "Reference" "A" (at -15.24 24.13 0) (effects (font (size 1.27 1.27)) (justify left)))
    (property "Value" "Arduino_Nano_ESP32" (at 0 24.13 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "Module:Arduino_Nano" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "https://docs.arduino.cc/hardware/nano-esp32" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "Arduino_Nano_ESP32_0_1" (rectangle (start -15.24 22.86) (end 15.24 -22.86) (stroke (width 0.254) (type default)) (fill (type background))))
    (symbol "Arduino_Nano_ESP32_1_1" {" ".join(pins)}))'''


def ten15():
    b = flat("Converter_DCDC", "TEN20-2411WIN").replace("TEN20-2411WIN", "TEN15-2411WI")
    i = b.index("(pin passive line (at 12.7 0 180)")          # il pin 4 non esiste sulla versione singola
    b = b[:i] + b[i + len(block(b, i)):]
    b = re.sub(r'(\(property "Footprint" )"[^"]*"', r'\1"NanoHam:TRACO_TEN15-24xxWI_THT"', b)
    b = re.sub(r'(\(property "Datasheet" )"[^"]*"', r'\1"https://tracopower.com/ten15wi-datasheet"', b)
    b = re.sub(r'(\(property "ki_description" )"[^"]*"', r'\1"DC-DC isolato 15 W, ingresso 9-36 V, uscita 5,1 V 2,95 A"', b)
    return b


def gnd_in():
    return flat("power", "GNDREF").replace("GNDREF", "GND_IN")


CUSTOM = {"Arduino_Nano_ESP32": nano, "TEN15-2411WI": ten15, "GND_IN": gnd_in}
libsyms = {}


def getsym(lib_id):
    if lib_id not in libsyms:
        lib, name = lib_id.split(":")
        libsyms[lib_id] = CUSTOM[name]() if lib == "NanoHam" else flat(lib, name)
    return libsyms[lib_id]


def pins_of(lib_id, unit):
    name = lib_id.split(":")[1]
    b = getsym(lib_id)
    res = {}
    for m in re.finditer(r'\(symbol "%s_(\d+)_(\d+)"' % re.escape(name), b):
        if int(m.group(1)) not in (0, unit) or int(m.group(2)) > 1:
            continue
        for p in re.finditer(r'\(pin \w+ \w+ \(at (\S+) (\S+) \S+\).*?\(number "([^"]+)"', block(b, m.start()), re.S):
            res[p.group(3)] = (float(p.group(1)), float(p.group(2)))
    return res


# ---------------------------------------------------------------- disegno
items, wires, pinpts, labels, comps = [], [], [], [], []


def f(v):
    return f"{round(v, 4):g}"


def rotpt(px, py, a):
    return {0: (px, -py), 90: (-py, -px), 180: (-px, py), 270: (py, px)}[a]


def eff(size=1.27, just="", hide=False, bold=False):
    j = f" (justify {just})" if just else ""
    return f'(effects (font (size {size} {size}){" bold" if bold else ""}){j}{" hide" if hide else ""})'


def sym(lib_id, ref, val, x, y, a=0, unit=1, fp="", lcsc="", mpn="", rt=None, vt=None, dnp=False, show=True):
    """Piazza un simbolo; ritorna {numero pin: (x, y)} in unità di griglia."""
    pts = {}
    for num, (px, py) in pins_of(lib_id, unit).items():
        dx, dy = rotpt(px, py, a)
        pts[num] = (round(x + dx / G), round(y + dy / G))
        pinpts.append(pts[num])
    power = ref.startswith("#")
    rt = rt or (2, -1, "left")
    vt = vt or (2, 1, "left")
    ta = 90 if a in (90, 270) else 0             # il testo resta orizzontale
    u = uid(f"{ref}.{unit}" if not power else None)

    def prop(k, v, off, hide):
        just = off[2] if ta == 0 else off[2]
        return (f'(property "{k}" "{v}" (at {f((x + off[0]) * G)} {f((y + off[1]) * G)} {ta}) '
                f'{eff(just=just, hide=hide)})')

    s = [f'(symbol (lib_id "{lib_id}") (at {f(x * G)} {f(y * G)} {a}) (unit {unit}) (in_bom {"no" if power or lib_id.startswith("Mechanical:") else "yes"}) '
         f'(on_board yes) (dnp {"yes" if dnp else "no"}) (uuid {u})',
         prop("Reference", ref, rt, power),
         prop("Value", val, vt, not show),
         f'(property "Footprint" "{fp}" (at {f(x * G)} {f(y * G)} 0) {eff(hide=True)})',
         f'(property "Datasheet" "~" (at {f(x * G)} {f(y * G)} 0) {eff(hide=True)})']
    for k, v in (("LCSC", lcsc), ("MPN", mpn)):
        if v:
            s.append(f'(property "{k}" "{v}" (at {f(x * G)} {f(y * G)} 0) {eff(hide=True)})')
    s += [f'(pin "{n}" (uuid {uid()}))' for n in pts]
    s.append(f'(instances (project "{NAME}" (path "/{ROOT}" (reference "{ref}") (unit {unit})))))')
    items.append("\n    ".join(s))
    return pts


_pw = 0


def pwr(net, x, y, a=0):
    global _pw
    _pw += 1
    lib = "NanoHam:GND_IN" if net == "GND_IN" else f"power:{net}"
    up = net not in ("GND", "GND_IN")
    sym(lib, f"#PWR{_pw:03d}", net, x, y, a, vt=(0, -3 if up else 5, ""), show=net != "GND")


def flag(x, y):
    global _pw
    _pw += 1
    sym("power:PWR_FLAG", f"#FLG{_pw:03d}", "PWR_FLAG", x, y, show=False)


def w(*pts):
    for a, b in zip(pts, pts[1:]):
        assert a[0] == b[0] or a[1] == b[1], (a, b)
        if a != b:
            wires.append((a, b))


def label(net, x, y, a=0):
    items.append(f'(label "{net}" (at {f(x * G)} {f(y * G)} {a}) (fields_autoplaced) '
                 f'{eff(just="left bottom" if a in (0, 90) else "right bottom")} (uuid {uid()}))')
    pinpts.append(None)
    labels.append((x, y))


def nc(p):
    items.append(f'(no_connect (at {f(p[0] * G)} {f(p[1] * G)}) (uuid {uid()}))')


def text(t, x, y, size=1.27, bold=False):
    t = t.replace("\n", "\\n")
    items.append(f'(text "{t}" (at {f(x * G)} {f(y * G)} 0) {eff(size, "left bottom", bold=bold)} (uuid {uid()}))')


def finish_wires():
    def inside(p, s):
        (ax, ay), (bx, by) = s
        return min(ax, bx) <= p[0] <= max(ax, bx) and min(ay, by) <= p[1] <= max(ay, by) and p not in s
    # un filo che prosegue a vuoto oltre la sua etichetta finisce sull'etichetta
    fixed = [p for p in pinpts if p]
    for i, s in enumerate(wires):
        for p in s:
            if p in fixed or any(p in t or inside(p, t) for j, t in enumerate(wires) if j != i):
                continue
            on = [q for q in labels if inside(q, s)]
            if on:
                q = min(on, key=lambda q: abs(q[0] - p[0]) + abs(q[1] - p[1]))
                wires[i] = s = tuple(q if e == p else e for e in s)
    # un pin o un capo di filo a meta' di un altro filo si collega solo se il filo e' spezzato li'
    pts = {p for p in pinpts if p} | {p for s in wires for p in s}
    split = []
    for s in wires:
        c = sorted([p for p in pts if inside(p, s)] + list(s))
        split += list(zip(c, c[1:]))
    wires[:] = sorted(set(split))
    for a, b in wires:
        items.append(f'(wire (pts (xy {f(a[0] * G)} {f(a[1] * G)}) (xy {f(b[0] * G)} {f(b[1] * G)})) '
                     f'(stroke (width 0) (type default)) (uuid {uid()}))')
    ends = {}
    for s in wires:
        for p in s:
            ends[p] = ends.get(p, 0) + 1
    for p in pinpts:
        if p:
            ends[p] = ends.get(p, 0) + 1
    for p, n in ends.items():
        if n + 2 * sum(inside(p, s) for s in wires) >= 3:
            items.append(f'(junction (at {f(p[0] * G)} {f(p[1] * G)}) (diameter 0) (color 0 0 0 0) (uuid {uid()}))')


# scorciatoie componenti -------------------------------------------------
R12, C12_, R06, C06 = ("Resistor_SMD:R_1206_3216Metric", "Capacitor_SMD:C_1206_3216Metric",
                       "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric")
HV = dict(rt=(0, -3, ""), vt=(0, 3, ""))          # testo per resistenze orizzontali


# codici della BOM v1.1 (EasyEDA, 2026-11-18)
LC = {"10k": "C17902", "5.1k": "C2907509", "100n": "C24497",
      # 2.0: partitori ad alta impedenza e filtri (stesso formato 1206)
      "887k": "C488997", "402k": "C77784", "100k": "C17900", "51k": "C114947", "1u": "C1848"}
HDR = {2: "C492401", 3: "C2937625", 4: "C2691448", 5: "C492404"}


def res(ref, val, x, y, h=False, fp=R12, **k):
    if fp == R12 and val in LC:
        k.setdefault("lcsc", LC[val])
    if h:
        k = {**HV, **k}
    return sym("Device:R", ref, val, x, y, 90 if h else 0, fp=fp, **k)


def cap(ref, val, x, y, fp=C12_, pol=False, **k):
    if fp == C12_ and val in LC:
        k.setdefault("lcsc", LC[val])
    k.setdefault("rt", (3, -1, "left"))
    k.setdefault("vt", (3, 2, "left"))
    return sym("Device:C_Polarized" if pol else "Device:C", ref, val, x, y, fp=fp, **k)


def conn(n, ref, val, x, y, a=0, fp=None, **k):
    k.setdefault("lcsc", "C784940" if fp == TB2 else HDR[n])
    fp = fp or f"Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical"
    k.setdefault("rt", (0, -5, ""))
    k.setdefault("vt", (0, -3, ""))
    lib = f"Connector:Conn_01x{n:02d}_Pin"
    d = round(pins_of(lib, 1)["1"][1] / G) * (-1 if a == 180 else 1)
    y += d                                                                 # y e' quella del pin 1
    k["rt"], k["vt"] = [(t[0], t[1] - (d if a == 0 else 0), t[2]) for t in (k["rt"], k["vt"])]
    return sym(lib, ref, val, x, y, a, fp=fp, **k)


TB2 = "NanoHam:TB_XY302V-3.5-2P"
TB3 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal"


# ---- ingressi analogici: stessi rapporti della v1.1, partitori 10 volte piu' alti per non caricare la sorgente.
# Primo polo sul partitore (prima dell'operazionale), secondo polo 10k/1u sul pin dell'ADC: 1u fa da serbatoio per
# il campionamento. MCP6002 (ingresso ~1 pA) al posto di LM358, a 3,3 V: l'uscita non supera il limite del Nano.
OPA = dict(fp="Package_DIP:DIP-8_W7.62mm_LongPads", lcsc="C640394", mpn="MCP6002-I/P")
def channel(x, y, j, name, note, r1, v1, r2, u, unit, r3, c, cf, net):
    p = ("3", "2", "1") if unit == 1 else ("5", "6", "7")
    J = conn(2, j, name, x, y, fp=TB2)
    a = res(r1, v1, x + 12, y + 3)
    b = res(r2, "100k", x + 12, y + 11)
    q = cap(cf, "100n 50V", x + 5, y + 11, fp=C06, lcsc="C14663", rt=(-3, -1, "right"), vt=(-3, 2, "right"))
    o = sym("Amplifier_Operational:MCP6002-xP", u, "MCP6002-I/P", x + 26, y + 9, unit=unit, **OPA,
            rt=(0, -7, ""), vt=(0, -5, ""))
    s = res(r3, "10k", x + 38, y + 9, h=True)
    k = cap(c, "1u", x + 45, y + 12)
    w(J["1"], a["1"])
    w(J["2"], (J["2"][0], y + 5)); pwr("GND", J["2"][0], y + 5)
    w(a["2"], (x + 12, y + 7), b["1"])
    w((x + 12, y + 7), o[p[0]])
    w((x + 12, y + 7), (x + 5, y + 7), q["1"])
    pwr("GND", *b["2"]); pwr("GND", *q["2"])
    w(o[p[2]], (x + 32, y + 15), (x + 18, y + 15), (x + 18, y + 11), o[p[1]])
    w(o[p[2]], s["1"])
    w(s["2"], k["1"], (x + 53, y + 9)); label(net, x + 49, y + 9)
    pwr("GND", *k["2"])
    text(note, x - 6, y + 20)


text("INGRESSI ANALOGICI (rapporti come v1.1, alta impedenza)", 12, 12, 2, True)
channel(20, 22, "J1", "A0 Vin", "5V input, 3.3V output\n(ACS-712)", "R15", "51k", "R16", "U4", 1, "R19", "C5", "C17", "A0")
channel(20, 50, "J2", "A1 Vin", "30V input, 1:10", "R20", "887k", "R21", "U4", 2, "R22", "C6", "C18", "A1")
channel(20, 78, "J3", "A2 Vin", "15V input, 1:5", "R7", "402k", "R8", "U1", 1, "R9", "C3", "C19", "A2")
channel(20, 106, "J4", "A3 Vin", "15V input, 1:5", "R10", "402k", "R11", "U1", 2, "R12", "C4", "C20", "A3")

for i, u in enumerate(("U4", "U1")):                 # C21 accanto a U4, C22 accanto a U1
    q = sym("Amplifier_Operational:MCP6002-xP", u, "MCP6002-I/P", 22 + 30 * i, 142, unit=3, **OPA,
            rt=(1, -1, "left"), vt=(1, 1, "left"))
    k = cap(f"C{21 + i}", "100n 50V", 39 + 30 * i, 142, fp=C06, lcsc="C14663")
    pwr("+3.3V", *q["8"]); pwr("GND", *q["4"]); pwr("+3.3V", *k["1"]); pwr("GND", *k["2"])

# ---- sensori di temperatura
SK3 = "Connector_PinSocket_2.54mm:PinSocket_1x03_P2.54mm_Vertical"
text("SENSORI DI TEMPERATURA", 12, 160, 2, True)
for i, (u, r, c, net) in enumerate((("U2", "R18", "C8", "A6"), ("U3", "R17", "C7", "A7"))):
    y = 174 + 24 * i
    q = sym("Sensor_Temperature:LM35-NEB", u, "LM35-NEB", 24, y, fp=SK3, lcsc="C146243", rt=(2, -5, "left"), vt=(2, 6, "left"))
    pwr("+5V", *q["1"]); pwr("GND", *q["2"])
    s = res(r, "10k", 40, y, h=True)
    k = cap(c, "1u", 48, y + 3)
    w(q["3"], s["1"]); w(s["2"], k["1"], (56, y)); label(net, 52, y)
    pwr("GND", *k["2"])

# ---- uscite di misura / masse
J = conn(2, "J9", "A0 Vout", 82, 145)
w(J["1"], (92, 145)); label("A0", 88, 145); pwr("GND", *J["2"])
J = conn(3, "J13", "A1-A3 Vout", 82, 161)
for i in range(3):
    p = J[str(i + 1)]
    w(p, (92, p[1])); label(f"A{i + 1}", 88, p[1])
J = conn(3, "J12", "GND", 82, 179)
w(J["1"], J["2"], J["3"], (86, 185)); pwr("GND", 86, 185)

# ---- Nano ESP32
text("ARDUINO NANO ESP32", 104, 74, 2, True)
A = sym("NanoHam:Arduino_Nano_ESP32", "A1", "Arduino_Nano_ESP32", 122, 104, fp="Module:Arduino_Nano",
        rt=(-12, -20, "left"), vt=(-7, -20, "left"))
for n in ("17", "27", "3", "18", "28", "5", "6", "11", "12", "13", "14", "15", "16"):
    nc(A[n])
for n, net in (("19", "A0"), ("20", "A1"), ("21", "A2"), ("22", "A3"), ("23", "SDA"), ("24", "SCL"), ("25", "A6"), ("26", "A7")):
    w(A[n], (A[n][0] - 7, A[n][1])); label(net, A[n][0] - 7, A[n][1])
w(A["30"], (140, A["30"][1])); pwr("+5V", 140, A["30"][1])
pwr("GND", *A["4"]); pwr("GND", *A["29"])
for n, net in (("2", "RX"), ("1", "TX"), ("7", "OUT1"), ("8", "OUT2"), ("9", "IN1"), ("10", "IN2")):
    w(A[n], (A[n][0] + 4, A[n][1])); label(net, A[n][0] + 1, A[n][1])

# ---- I/O digitali
text("I/O DIGITALI, UART, I2C (come v1.1)", 160, 74, 2, True)
J = conn(4, "J5", "I/O", 164, 84)
K = conn(4, "J6", "GND", 164, 100)
for i, net in enumerate(("OUT1", "OUT2", "IN1", "IN2")):
    p = J[str(i + 1)]
    x = 178 + 10 * i
    w(p, (x, p[1])); label(net, 170, p[1])
    d = sym("Device:LED", f"D{i + 1}", "LED", x, 97, 90, fp="LED_SMD:LED_1206_3216Metric", lcsc="C28310439", rt=(4, -1, ""), vt=(4, 1, ""))
    r = res(f"R{23 + i}", "5.1k", x, 105)
    w((x, p[1]), d["2"]); w(d["1"], r["1"]); pwr("GND", *r["2"])
w(K["1"], K["2"], K["3"], K["4"], (168, 108)); pwr("GND", 168, 108)
J = conn(2, "J15", "UART", 222, 84)
for i, net in (("1", "TX"), ("2", "RX")):
    w(J[i], (232, J[i][1])); label(net, 228, J[i][1])
for ref, y in (("J11", 98), ("J7", 116)):
    J = conn(5, ref, "EXT I2C", 222, y)
    w(J["1"], (230, y)); pwr("+5V", 230, y)
    w(J["2"], (236, y + 2)); pwr("+3.3V", 236, y + 2)
    w(J["3"], (242, y + 4)); pwr("GND", 242, y + 4)
    w(J["4"], (232, y + 6)); label("SCL", 228, y + 6)
    w(J["5"], (232, y + 8)); label("SDA", 228, y + 8)

# ---- alimentazione 2.0
text("ALIMENTAZIONE 2.0: ingresso 10-24 V isolato", 104, 12, 2, True)
Y = 28
J = conn(2, "J10", "Vin 10-24V", 104, Y, fp=TB2)
F = sym("Device:Fuse", "F1", "2A", 121, Y, 90, fp="Fuse:Fuse_1206_3216Metric", lcsc="C3105", **HV)
U = sym("NanoHam:TEN15-2411WI", "U7", "TEN 15-2411WI", 160, Y + 4, fp="NanoHam:TRACO_TEN15-24xxWI_THT",
        mpn="TEN 15-2411WI", rt=(0, -10, ""), vt=(0, -8, ""))
w(J["1"], F["1"]); label("VIN_RAW", 109, Y)
C9 = cap("C9", "100u 50V", 130, Y + 3, lcsc="C82008", mpn="RVT1H101M0810", fp="Capacitor_SMD:CP_Elec_8x10.5", pol=True)
C10 = cap("C10", "100n 50V", 139, Y + 3, fp=C06, lcsc="C14663")
w(F["2"], C9["1"], C10["1"], U["1"]); label("VIN_F", 144, Y)
flag(125, Y)
pwr("GND_IN", *J["2"])
pwr("GND_IN", *C9["2"]); pwr("GND_IN", *C10["2"])
w(U["2"], (150, Y + 10)); pwr("GND_IN", 150, Y + 10)
w((150, Y + 8), (147, Y + 8)); flag(147, Y + 8)
nc(U["6"])
w(U["5"], (170, Y + 10)); pwr("GND", 170, Y + 10)
C11 = cap("C11", "100n", 178, Y + 3)
C13 = cap("C13", "47u 16V", 189, Y + 3, lcsc="C72581", mpn="RVT1C470M0605", fp="Capacitor_SMD:CP_Elec_6.3x5.4", pol=True)
R4 = res("R4", "1k", 202, Y + 3, lcsc="C4410")
D0 = sym("Device:LED", "D0", "LED ON", 202, Y + 10, 90, fp="LED_SMD:LED_0805_2012Metric", lcsc="C84256", rt=(-4, -1, ""), vt=(-5, 1, ""))
U8 = sym("Regulator_Linear:LD1117S33TR_SOT223", "U8", "AMS1117-3.3", 232, Y, fp="Package_TO_SOT_SMD:SOT-223-3_TabPin2", lcsc="C6186",
         rt=(0, -5, ""), vt=(0, -3, ""))
w(U["3"], C11["1"], C13["1"], R4["1"], (218, Y), U8["3"])
w(R4["2"], D0["2"]); pwr("GND", *D0["1"])
pwr("+5V", 184, Y)
J = conn(2, "J8", "5V", 214, Y + 8, rt=(-2, 6, ""), vt=(-2, 8, ""))
w(J["1"], (218, Y)); pwr("GND", *J["2"])
for c in (C11, C13):
    pwr("GND", *c["2"])
pwr("GND", *U8["1"])
C12 = cap("C12", "100u 25V", 244, Y + 3, lcsc="C445471", fp="Capacitor_SMD:CP_Elec_8x10.5", pol=True)
w(U8["2"], C12["1"], (260, Y)); pwr("+3.3V", 249, Y); pwr("GND", *C12["2"])
J = conn(2, "J14", "3.3V", 256, Y + 8, rt=(-2, 6, ""), vt=(-2, 8, ""))
w(J["1"], (260, Y)); pwr("GND", *J["2"])
text("GND_IN e' isolata da GND: barriera >= 2 mm sotto U7. Pin 6 (On/Off) aperto = acceso.", 108, 52)

# ---- fori: H1-H4 nelle posizioni della v1.1, H5-H6 nuovi e non metallizzati
for i in range(4):
    h = sym("Mechanical:MountingHole_Pad", f"H{i + 1}", "M3", 276 + 8 * i, Y, fp="MountingHole:MountingHole_3.2mm_M3_Pad",
            rt=(0, -6, ""), vt=(0, -4, ""))
    pwr("GND", *h["1"])
for i in range(2):
    sym("Mechanical:MountingHole", f"H{i + 5}", "M3", 308 + 8 * i, Y, fp="MountingHole:MountingHole_3.2mm_M3",
        rt=(0, -6, ""), vt=(0, -4, ""))

# ---- DAC
text("DAC 2.0: due uscite 0-5 V (I2C 0x60)", 104, 134, 2, True)
D = sym("Analog_DAC:MCP4728", "U10", "MCP4728-E/UN", 146, 156, fp="Package_SO:MSOP-10_3x3mm_P0.5mm", lcsc="C108207",
        mpn="MCP4728-E/UN", rt=(4, -8, "left"), vt=(4, -6, "left"))
w(D["2"], (128, D["2"][1])); label("SCL", 129, D["2"][1])
w(D["3"], (128, D["3"][1])); label("SDA", 129, D["3"][1])
w(D["4"], (124, D["4"][1]), (124, 172)); pwr("GND", 124, 172)
R = res("R29", "10k", 131, 168, fp=R06, lcsc="C25804")
w(D["5"], (131, D["5"][1]), R["1"])
w(R["2"], (138, 171)); pwr("+3.3V", 138, 171)
w(D["1"], (146, 146), (120, 146)); pwr("+3.3V", 140, 146)
C15 = cap("C15", "10u 25V", 110, 149, fp="Capacitor_SMD:C_0805_2012Metric", lcsc="C15850")
C14 = cap("C14", "100n 50V", 120, 149, fp=C06, lcsc="C14663")
w((120, 146), C15["1"])
pwr("GND", *C14["2"]); pwr("GND", *C15["2"]); pwr("GND", *D["10"])
J17 = conn(3, "J17", "VOUTC VOUTD", 176, 166, 180, rt=(0, 5, ""), vt=(0, 7, ""))
w(D["8"], (164, D["8"][1]), (164, J17["1"][1]), J17["1"])
w(D["9"], (162, D["9"][1]), (162, J17["2"][1]), J17["2"])
w(J17["3"], (168, J17["3"][1])); pwr("GND", 168, J17["3"][1], 270)
label("VOUTC", 165, J17["1"][1]); label("VOUTD", 163, J17["2"][1])


def buf(x, y, unit, rf, rg, rs, d, out, net):
    p = ("3", "2", "1") if unit == 1 else ("5", "6", "7")
    o = sym("Amplifier_Operational:MCP6002-xSN", "U11", "MCP6002T-I/SN", x, y, unit=unit, lcsc="C7377",
            fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", rt=(0, -7, ""), vt=(0, -5, ""))
    a = res(rf, "15k 0.1%", x, y + 7, h=True, fp=R06, lcsc="C326733", mpn="RT0603BRD0715KL")
    b = res(rg, "10k 0.1%", x - 8, y + 10, fp=R06, lcsc="C95204", mpn="RT0603BRD0710KL", rt=(-2, -1, "right"), vt=(-2, 1, "right"))
    s = res(rs, "100R", x + 13, y, h=True, fp=R06, lcsc="C22775")
    z = sym("Device:D_Zener", d, "ESD3Z5V0", x + 19, y + 3, 270, fp="Diode_SMD:D_SOD-323", lcsc="C727159", mpn="ESD3Z5V0")
    w(o[p[1]], (x - 8, y + 2), (x - 8, y + 7), a["1"])
    w(a["2"], (x + 8, y + 7), (x + 8, y), s["1"]); w(o[p[2]], (x + 8, y))
    w(s["2"], z["1"], (x + 28, y)); label(out, x + 23, y)
    pwr("GND", *b["2"]); pwr("GND", *z["2"])
    w((x - 14, o[p[0]][1]), o[p[0]]); label(net, x - 14, o[p[0]][1])


w(D["6"], (166, D["6"][1])); label("VOUTA", 159, D["6"][1])
w(D["7"], (166, D["7"][1])); label("VOUTB", 159, D["7"][1])
buf(198, 146, 1, "R30", "R31", "R32", "D6", "OUT_A", "VOUTA")
buf(198, 176, 2, "R33", "R34", "R35", "D7", "OUT_B", "VOUTB")
J = conn(3, "J16", "OUT A / OUT B / GND", 266, 148, 180, fp=TB3, lcsc="C474953", mpn="KF128-5.08-3P-AA",
         rt=(0, 5, ""), vt=(0, 7, ""))
for i, net in (("1", "OUT_A"), ("2", "OUT_B")):
    w(J[i], (252, J[i][1])); label(net, 253, J[i][1])
w(J["3"], (258, J["3"][1])); pwr("GND", 258, J["3"][1], 270)
q = sym("Amplifier_Operational:MCP6002-xSN", "U11", "MCP6002T-I/SN", 246, 178, unit=3, lcsc="C7377",
        fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", rt=(1, -1, "left"), vt=(1, 1, "left"))
fb = sym("Device:FerriteBead", "FB1", "600R@100MHz", 254, 172, 90, fp="Inductor_SMD:L_0603_1608Metric", lcsc="C1002",
         mpn="GZ1608D601TF", **HV)
C16 = cap("C16", "100n 50V", 232, 175, fp=C06, lcsc="C14663")
w(C16["1"], q["8"], fb["1"]); label("+5V_DAC", 235, 172)
flag(232, 172)
w(fb["2"], (262, 172)); pwr("+5V", 262, 172)
pwr("GND", *C16["2"]); pwr("GND", *q["4"])
text("Uscita = codice/4096 x 2,048 V x 2,5 (5,00 V max da firmware). Indirizzo di fabbrica 0x60.", 108, 196)


def main():
    finish_wires()
    libs = []
    for k, b in libsyms.items():
        n = k.split(":")[1]
        libs.append(b.replace(f'(symbol "{n}"', f'(symbol "{k}"', 1))
    sch = f'''(kicad_sch (version 20230121) (generator nanoham_gen)
  (uuid {ROOT})
  (paper "A3")
  (title_block (title "nanoHAM board") (date "2026-12-25") (rev "2.0 bozza") (company "IZ0JNY")
    (comment 1 "Ricostruito dallo schema v1.1 (2026-11-19) con le modifiche NANOHAM-2.0.md"))
  (lib_symbols {chr(10).join(libs)})
  {chr(10).join("  " + i for i in items)}
  (sheet_instances (path "/" (page "1")))
)
'''
    open(f"{OUT}/{NAME}.kicad_sch", "w").write(sch)
    os.makedirs(f"{OUT}/lib/NanoHam.pretty", exist_ok=True)
    open(f"{OUT}/lib/NanoHam.kicad_sym", "w").write(
        "(kicad_symbol_lib (version 20220914) (generator nanoham_gen)\n" + "\n".join(CUSTOM[n]() for n in CUSTOM) + "\n)\n")
    open(f"{OUT}/sym-lib-table", "w").write(
        '(sym_lib_table (version 7)\n  (lib (name "NanoHam")(type "KiCad")(uri "${KIPRJMOD}/lib/NanoHam.kicad_sym")(options "")(descr ""))\n)\n')
    open(f"{OUT}/fp-lib-table", "w").write(
        '(fp_lib_table (version 7)\n  (lib (name "NanoHam")(type "KiCad")(uri "${KIPRJMOD}/lib/NanoHam.pretty")(options "")(descr ""))\n)\n')
    tb = ['(footprint "TB_XY302V-3.5-2P" (version 20221018) (generator nanoham_gen) (layer "F.Cu")',
          '(descr "Morsetto 2 poli passo 3,5 mm XY302V-3.5-2P (LCSC C784940), misure dai Gerber NanoHam v1.1") (attr through_hole)',
          '(fp_text reference "REF**" (at 1.75 -5) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
          '(fp_text value "TB_XY302V-3.5-2P" (at 1.75 4.6) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
    for layer, m, lw in (("F.SilkS", 0.12, 0.15), ("F.Fab", 0, 0.1), ("F.CrtYd", 0.3, 0.05)):
        tb.append(f'(fp_rect (start {-1.75 - m} {-4 - m}) (end {5.25 + m} {3.4 + m}) (stroke (width {lw}) (type solid)) (fill none) (layer "{layer}"))')
    tb.append('(fp_line (start -1.87 2.5) (end 5.37 2.5) (stroke (width 0.15) (type solid)) (layer "F.SilkS"))')
    tb.append('(pad "1" thru_hole rect (at 0 0) (size 2 2) (drill 1.1) (layers "*.Cu" "*.Mask"))')
    tb.append('(pad "2" thru_hole circle (at 3.5 0) (size 2 2) (drill 1.1) (layers "*.Cu" "*.Mask")))')
    open(f"{OUT}/lib/NanoHam.pretty/TB_XY302V-3.5-2P.kicad_mod", "w").write("\n  ".join(tb) + "\n")
    t = open("/usr/share/kicad/footprints/Converter_DCDC.pretty/Converter_DCDC_TRACO_TEN20-xxxx_THT.kicad_mod").read()
    t = t.replace("Converter_DCDC_TRACO_TEN20-xxxx_THT", "TRACO_TEN15-24xxWI_THT")
    i = t.index('(pad "4"')
    t = t[:i] + t[i + len(block(t, i)):]
    open(f"{OUT}/lib/NanoHam.pretty/TRACO_TEN15-24xxWI_THT.kicad_mod", "w").write(t)


if __name__ == "__main__":
    main()
