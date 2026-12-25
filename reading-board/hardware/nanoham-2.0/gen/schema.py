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
    (property "Footprint" "NanoHam:Arduino_Nano_zoccoli" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "https://docs.arduino.cc/hardware/nano-esp32" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "Arduino_Nano_ESP32_0_1" (rectangle (start -15.24 22.86) (end 15.24 -22.86) (stroke (width 0.254) (type default)) (fill (type background))))
    (symbol "Arduino_Nano_ESP32_1_1" {" ".join(pins)}))'''


CUSTOM = {"Arduino_Nano_ESP32": nano}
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
items, wires, pinpts, comps = [], [], [], []


def f(v):
    return f"{round(v, 4):g}"


def rotpt(px, py, a):
    return {0: (px, -py), 90: (-py, -px), 180: (-px, py), 270: (py, px)}[a]


def eff(size=1.27, just="", hide=False, bold=False):
    j = f" (justify {just})" if just else ""
    return f'(effects (font (size {size} {size}){" bold" if bold else ""}){j}{" hide" if hide else ""})'


def sym(lib_id, ref, val, x, y, a=0, unit=1, fp="", lcsc="", mpn="", rt=None, vt=None, dnp=False, show=True, mir=False):
    """Piazza un simbolo (mir: specchiato in orizzontale); ritorna {numero pin: (x, y)} in unità di griglia."""
    pts = {}
    for num, (px, py) in pins_of(lib_id, unit).items():
        dx, dy = rotpt(px, py, a)
        dx = -dx if mir else dx
        pts[num] = (round(x + dx / G), round(y + dy / G))
        pinpts.append(pts[num])
    power = ref.startswith("#")
    rt = rt or (2, -1, "left")
    vt = vt or (2, 1, "left")
    ta = 90 if a in (90, 270) else 0             # il testo resta orizzontale
    u = uid(f"{ref}.{unit}" if not power else None)

    def prop(k, v, off, hide):
        just = {"left": "right", "right": "left"}.get(off[2], "") if mir else off[2]   # KiCad specchia anche il testo
        return (f'(property "{k}" "{v}" (at {f((x + off[0]) * G)} {f((y + off[1]) * G)} {ta}) '
                f'{eff(just=just, hide=hide)})')

    s = [f'(symbol (lib_id "{lib_id}") (at {f(x * G)} {f(y * G)} {a}) {"(mirror y) " if mir else ""}(unit {unit}) (in_bom {"no" if power or lib_id.startswith("Mechanical:") else "yes"}) '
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
    lib = f"power:{net}"
    up = net != "GND"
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


def nc(p):
    items.append(f'(no_connect (at {f(p[0] * G)} {f(p[1] * G)}) (uuid {uid()}))')


def text(t, x, y, size=1.27, bold=False):
    t = t.replace("\n", "\\n")
    items.append(f'(text "{t}" (at {f(x * G)} {f(y * G)} 0) {eff(size, "left bottom", bold=bold)} (uuid {uid()}))')


def finish_wires():
    def inside(p, s):
        (ax, ay), (bx, by) = s
        return min(ax, bx) <= p[0] <= max(ax, bx) and min(ay, by) <= p[1] <= max(ay, by) and p not in s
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
R12, R06, C06, L06 = ("Resistor_SMD:R_1206_3216Metric", "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric",
                      "LED_SMD:LED_0603_1608Metric")
HV = dict(rt=(0, -3, ""), vt=(0, 3, ""))          # testo per resistenze orizzontali


# 2.0 compatta: passivi 0603 (1206 solo le resistenze del reset remoto)
LC = {"10k": "C25804", "5.1k": "C23186", "2.2k": "C4190", "1k": "C21190", "100R": "C22775", "100k": "C25803", "51k": "C23196",
      "887k": "C23259", "402k": "C23048", "100n": "C14663", "1u": "C15849", "4.7k": "C23162"}
HDR = {2: "C492401", 3: "C2937625", 5: "C492404", (2, 2): "C492419", (2, 4): "C492421"}


def res(ref, val, x, y, h=False, fp=R06, **k):
    if fp == R06 and val in LC:
        k.setdefault("lcsc", LC[val])
    if h:
        k = {**HV, **k}
    return sym("Device:R", ref, val, x, y, 90 if h else 0, fp=fp, **k)


def cap(ref, val, x, y, fp=C06, pol=False, **k):
    if fp == C06 and val in LC:
        k.setdefault("lcsc", LC[val])
    k.setdefault("rt", (3, -1, "left"))
    k.setdefault("vt", (3, 2, "left"))
    return sym("Device:C_Polarized" if pol else "Device:C", ref, val, x, y, fp=fp, **k)


def conn(n, ref, val, x, y, a=0, fp=None, **k):
    k.setdefault("lcsc", TBC.get(fp) or HDR[n])
    fp = fp or f"Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical"
    k.setdefault("rt", (0, -5, ""))
    k.setdefault("vt", (0, -3, ""))
    lib = f"Connector:Conn_01x{n:02d}_Pin"
    d = round(pins_of(lib, 1)["1"][1] / G) * (-1 if a == 180 else 1)
    y += d                                                                 # y e' quella del pin 1
    k["rt"], k["vt"] = [(t[0], t[1] - (d if a == 0 else 0), t[2]) for t in (k["rt"], k["vt"])]
    return sym(lib, ref, val, x, y, a, fp=fp, **k)


def conn2(n, ref, val, x, y, **k):
    """Connettore a due file (pin dispari a sinistra); y e' quella dei pin 1 e 2."""
    lib = f"Connector_Generic:Conn_02x{n:02d}_Odd_Even"
    y += round(pins_of(lib, 1)["1"][1] / G)
    return sym(lib, ref, val, x, y, fp=f"Connector_PinHeader_2.54mm:PinHeader_2x{n:02d}_P2.54mm_Vertical", lcsc=HDR[2, n],
               rt=(1, -n - 3, ""), vt=(1, -n - 1, ""), **k)


# morsetti estraibili passo 5,08 mm: base verticale KF2EDGV sulla scheda, spina KF2EDGK a parte. Le spine si scambiano solo fra morsetti
# con gli stessi poli, dove uno scambio non fa danni: 2 poli tutti adatti a 30 V; 3 poli UART e OUT (100 ohm in serie);
# 5 poli ingressi, prova A0-A3 e DAC (segnali fino a 5 V con resistenza in serie). Vin (4), sonde (6) e I2C (8) sono unici
TBS = (2, 3, 4, 5, 6, 8)
TB2, TB3, TB4, TB5, TB6, TB8 = (f"NanoHam:KF2EDGV-5.08-{n}P" for n in TBS)
TBC = {f"NanoHam:KF2EDGV-5.08-{n}P": f"C{441352 + n}" for n in TBS}


# ---- ingressi analogici: stessi rapporti della v1.1, partitori 10 volte piu' alti per non caricare la sorgente.
# Primo polo sul partitore (prima dell'operazionale), secondo polo 10k/1u sul pin dell'ADC: 1u fa da serbatoio per
# il campionamento. MCP6002 (ingresso ~1 pA) al posto di LM358, a 3,3 V: l'uscita non supera il limite del Nano.
OPA = dict(fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", lcsc="C7377", mpn="MCP6002T-I/SN")
def channel(x, y, j, name, note, r1, v1, r2, u, unit, r3, c, cf, *path):
    p = ("3", "2", "1") if unit == 1 else ("5", "6", "7")
    J = conn(2, j, name, x, y, fp=TB2)
    a = res(r1, v1, x + 12, y + 3)
    b = res(r2, "100k", x + 12, y + 11, rt=(-2, -1, "right"), vt=(-2, 1, "right"))
    q = cap(cf, "100n", x + 18, y + 10)
    o = sym("Amplifier_Operational:MCP6002-xSN", u, "MCP6002T-I/SN", x + 36, y + 9, unit=unit, **OPA,
            rt=(0, -7, ""), vt=(0, -5, ""))
    s = res(r3, "10k", x + 48, y + 9, h=True)
    k = cap(c, "1u", x + 55, y + 12)
    w(J["1"], a["1"])
    w(a["2"], (x + 12, y + 7), b["1"])
    w((x + 12, y + 7), q["1"], o[p[0]])
    w(o[p[2]], (x + 42, y + 15), (x + 28, y + 15), (x + 28, y + 11), o[p[1]])
    w(o[p[2]], s["1"])
    w(s["2"], k["1"])
    m = y + 17                                                             # filo di massa del canale
    for t in (J["2"], b["2"], q["2"], k["2"]):
        w(t, (t[0], m), (k["2"][0], m))
    pwr("GND", k["2"][0], m)
    w(k["1"], *path)
    text(note, x - 6, y + 20)


text("INGRESSI ANALOGICI (rapporti come v1.1, alta impedenza)", 12, 12, 2, True)
channel(20, 22, "J1", "A0 Vin", "5V input, 3.3V output (ACS-712)", "R15", "51k", "R16", "U4", 1, "R19", "C5", "C17", (104, 31), (104, 92), (108, 92))
channel(20, 50, "J2", "A1 Vin", "30V input, 1:10", "R20", "887k", "R21", "U4", 2, "R22", "C6", "C18", (101, 59), (101, 94), (108, 94))
channel(20, 78, "J3", "A2 Vin", "15V input, 1:5", "R7", "402k", "R8", "U1", 1, "R9", "C3", "C19", (98, 87), (98, 96), (108, 96))
channel(20, 106, "J4", "A3 Vin", "15V input, 1:5", "R10", "402k", "R11", "U1", 2, "R12", "C4", "C20", (95, 115), (95, 98), (108, 98))

text("ALIMENTAZIONE OPERAZIONALI", 12, 184, 1.6, True)
for i, (u, c) in enumerate((("U4", "C21"), ("U1", "C22"))):       # C21 accanto a U4, C22 accanto a U1
    q = sym("Amplifier_Operational:MCP6002-xSN", u, "MCP6002T-I/SN", 20 + 16 * i, 200, unit=3, **OPA,
            rt=(1, -1, "left"), vt=(1, 1, "left"))
    k = cap(c, "100n", 54 + 16 * i, 200)
    w(q["8"], (q["8"][0], 192), (k["1"][0], 192), k["1"]); w(q["4"], (q["4"][0], 208), (k["2"][0], 208), k["2"])
pwr("+3.3V", 45, 192); pwr("GND", 45, 208)

# ---- uscite di misura / masse
J = conn(5, "J13", "TEST A0-A3", 84, 63, fp=TB5, rt=(-1, 10, ""), vt=(-1, 12, ""))
for n, x, y in (("1", 104, 63), ("2", 101, 65), ("3", 98, 67), ("4", 95, 69)):
    w(J[n], (x, y))
w((101, 65), (101, 59)); w((98, 67), (98, 87)); w((95, 69), (95, 98))
w(J["5"], (90, 71)); pwr("GND", 90, 71)

# ---- Nano ESP32
text("ARDUINO NANO ESP32", 112, 66, 2, True)
A = sym("NanoHam:Arduino_Nano_ESP32", "A1", "Arduino_Nano_ESP32", 122, 92, fp="NanoHam:Arduino_Nano_zoccoli",
        rt=(-12, -20, "left"), vt=(-7, -20, "left"))
for n in ("17", "27", "3", "18", "28", "13", "14", "15", "16"):
    nc(A[n])
w(A["30"], (140, A["30"][1])); pwr("+5V", 140, A["30"][1])
w(A["4"], (A["4"][0], 114), (A["29"][0], 114), A["29"]); pwr("GND", A["4"][0], 114)

# ---- uscite digitali: OUT1 e OUT2 dritte dal Nano a J5, ognuna con il suo LED
text("USCITE DIGITALI E UART (come v1.1)", 176, 80, 2, True)
# 100 ohm in serie: proteggono il Nano da un corto o da una spina scambiata con quella dell'UART
J = conn(3, "J5", "OUT1 OUT2", 232, 84, fp=TB3, mir=True)
w(J["3"], (226, 88)); pwr("GND", 226, 88)


def led(i, x, y, m):
    """LED con resistenza dal punto (x, y) al filo di massa y = m."""
    d = sym("Device:LED", f"D{i}", "LED", x, y + 11, 90, fp=L06, lcsc="C2286", rt=(4, -1, ""), vt=(4, 1, ""))
    q = res(f"R{22 + i}", "5.1k", x, y + 18)
    w((x, y), d["2"]); w(d["1"], q["1"]); w(q["2"], (x, m))


for i in range(2):
    p, y = J[str(i + 1)], 88 + 2 * i
    x = 178 + 14 * i
    q = res(f"R{51 + i}", "100R", 206 + 6 * i, y, h=True, **({} if i == 0 else dict(rt=(0, 3, ""), vt=(0, 5, ""))))
    w(A[str(7 + i)], (x, y), q["1"]); w(q["2"], (221 + i, y), (221 + i, p[1]), p)
    led(i + 1, x, y, 114)
w((178, 114), (192, 114)); pwr("GND", 185, 114)

# ---- ingressi digitali: posizione di un rele', contatto pulito (3,3 V dal ponticello) oppure 3,3 V esterni fra IN e GND.
# Aperto = 0 per la resistenza verso massa; i 10k limitano la corrente nel Nano spento con la tensione esterna presente
text("INGRESSI DIGITALI: contatto pulito (JP inserito) o 3,3 V esterni (JP tolto)", 240, 77, 1.6, True)
T = conn(5, "J19", "IN1 IN2", 312, 105, fp=TB5, mir=True)                    # 1 3V3, 2 IN1, 3 GND, 4 IN2, 5 3V3
for i, (n, ys, rs, cs, ra, rb, dz) in enumerate((("9", 92, "R41", "C24", "R39", "R38", "D9"), ("10", 130, "R42", "C25", "R40", "R43", "D10"))):
    s = res(rs, "10k", 258, ys, h=True)
    k = cap(cs, "100n", 248, ys + 3)
    a = res(ra, "2.2k", 268, ys + 3)
    z = sym("Device:D_Zener", dz, "ESD3Z5V0", 278, ys + 3, 270, fp="Diode_SMD:D_SOD-323", lcsc="C727159", mpn="ESD3Z5V0")
    m = ys + 22
    w(A[n], (244, A[n][1]), (244, ys), k["1"], s["1"])
    w(s["2"], a["1"], z["1"], (290, ys), (302, ys), (302, T["24"[i]][1]), T["24"[i]])
    led(i + 3, 290, ys, m)
    for t in (k["2"], a["2"], z["2"]):
        w(t, (t[0], m), (290, m))
    pwr("GND", 278, m)
    y = ys - 8                                                             # 3,3 V protetti, poi il ponticello
    b = res(rb, "100R", 276, y, h=True)
    j = sym("Jumper:Jumper_2_Open", f"JP{i + 1}", f"3V3 IN{i + 1}", 292, y, fp="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
            lcsc=HDR[2], rt=(0, -5, ""), vt=(0, -3, ""))
    pwr("+3.3V", 268, y); w((268, y), b["1"]); w(b["2"], j["1"])
    w(j["2"], (305, y), (305, T["15"[i]][1]), T["15"[i]])
w(T["3"], (298, T["3"][1]), (298, 114), (290, 114))
# ---- due rele' con contatto pulito normalmente aperto, comandati da D8 e D9. Senza comando (avvio, reset) il gate resta a massa
text("RELE' 1 E 2: contatti puliti, 30 V 1 A (D8 e D9)", 176, 46.5, 1.6, True)
for i, (n, X) in enumerate((("11", 172), ("12", 244))):
    y = 66
    g = res(f"R{45 + i}", "1k", X + 5, y, h=True, rt=(-2, -2, ""), vt=(3, -2, ""))
    d = res(f"R{47 + i}", "10k", X + 10, y + 3, rt=(-2, 0, "right"), vt=(-2, 2, "right"))
    q = sym("Transistor_FET:AO3400A", f"Q{i + 1}", "AO3400A", X + 16, y, fp="Package_TO_SOT_SMD:SOT-23", lcsc="C20917", mpn="AO3400A",
            rt=(4, 0, "left"), vt=(4, 2, "left"))
    k = sym("Relay:G6K-2", f"K{i + 1}", "G6K-2F-Y 5V", X + 36, y - 10, fp="Relay_SMD:Relay_DPDT_Omron_G6K-2F-Y", lcsc="C47190", mpn="G6K-2F-Y-TR DC5",
            rt=(-4, 8, "left"), vt=(-4, 10, "left"))
    c = sym("Device:D", f"D{12 + i}", "1N4148W", X + 22, y - 10, 270, fp="Diode_SMD:D_SOD-123", lcsc="C81598", rt=(-2, -1, "right"), vt=(-2, 1, "right"))
    z = sym("Device:D_TVS", f"D{14 + i}", "SMF33CA", X + 52, y - 10, 90, fp="Diode_SMD:D_SOD-123F", lcsc="C523841", mpn="SMF33CA",
            rt=(0, 10, ""), vt=(0, 12, ""))
    t = conn(2, f"J{21 + i}", f"RELE {i + 1}", X + 63, y - 11, fp=TB2, mir=True)
    if i == 0:
        w(A[n], (170, A[n][1]), (170, y), g["1"])
    else:
        w(A[n], (172, A[n][1]), (172, 75), (243, 75), (243, y), g["1"])
    w(g["2"], d["1"], q["1"]); w(q["2"], (q["2"][0], y + 6)); w(d["2"], (d["2"][0], y + 6), (q["2"][0], y + 6)); pwr("GND", X + 14, y + 6)
    w(q["3"], (q["3"][0], y - 4), (X + 22, y - 4), c["2"]); w((X + 22, y - 4), k["8"])
    pwr("+5V", X + 22, y - 16); w((X + 22, y - 16), c["1"]); w((X + 22, y - 16), k["1"])
    no, com = k["4"], k["3"]
    top, bot = sorted((z["1"], z["2"]), key=lambda p: p[1])
    w(no, (no[0], y - 18), (X + 52, y - 18), top); w((X + 52, y - 18), (X + 56, y - 18), (X + 56, t["1"][1]), t["1"])
    w(com, (com[0], y - 2), (X + 52, y - 2), bot); w((X + 52, y - 2), (X + 56, y - 2), (X + 56, t["2"][1]), t["2"])
    for m in "2567":
        nc(k[m])
J = conn(3, "J15", "UART TX RX", 152, 82, 180, fp=TB3, rt=(3, 1, "left"), vt=(3, 3, "left"))
w(A["1"], J["1"]); w(A["2"], J["2"])
y = J["3"][1]
w(J["3"], (147, y), (147, y - 3), (160, y - 3)); pwr("GND", 160, y - 3)

# ---- sensori di temperatura: sonde LM35 con cavo su un morsetto da 6 poli (+, massa, segnale, due volte)
text("SONDE DI TEMPERATURA LM35", 160, 118, 2, True)
J20 = conn(6, "J20", "T1 T2 (+ - S)", 224, 144, 180, fp=TB6, rt=(10, -1, ""), vt=(10, 1, ""))
for n, x in (("1", 212), ("4", 210)):
    w(J20[n], (x, J20[n][1])); pwr("+5V", x, J20[n][1])
for n, x in (("2", 208), ("5", 206)):
    w(J20[n], (x, J20[n][1])); pwr("GND", x, J20[n][1])
for p, r, c, n, xb, y in (("6", "R17", "C7", "26", 106, 128), ("3", "R18", "C8", "25", 103, 152)):
    s = res(r, "10k", 204, y, h=True, mir=True)                             # pin 1 verso la sonda
    k = cap(c, "1u", 194, y + 3)
    pwr("GND", 194, y + 6)
    w(A[n], (xb, A[n][1]), (xb, y), k["1"], s["2"]); w(s["1"], (214, y), (214, J20[p][1]), J20[p])
# A6 e A7 sono sull'ADC2, condiviso con il Wi-Fi: le sonde arrivano anche a D2 e D3 (ADC1), il firmware sceglie quale leggere
w(A["5"], (142, A["5"][1]), (142, 152)); w(A["6"], (140, A["6"][1]), (140, 128))
text("Sonde anche su D2 (come A6) e D3 (come A7): ADC1, leggibili con il Wi-Fi acceso", 144, 145, 1.3)

# ---- bus I2C: dal Nano a J11, J7 e al DAC
text("I2C E ALIMENTAZIONE MODULI", 56, 143, 1.6, True)
SDA, SCL = 97, 100                          # colonne dei due fili
J = conn(8, "J7", "EXT I2C 5V 3V3", 60, 152, fp=TB8)
for a, b, x, net in (("1", "2", 68, "+5V"), ("3", "4", 74, "+3.3V"), ("7", "8", 80, "GND")):
    w(J[a], (x, J[a][1]), (x, J[b][1]), J[b]); pwr(net, x, J[b if net == "GND" else a][1])
w(J["5"], (SCL, J["5"][1])); w(J["6"], (SDA, J["6"][1]))
for r, x, p in (("R49", 86, "5"), ("R50", 93, "6")):                        # il DAC a bordo risponde anche senza moduli collegati
    q = res(r, "4.7k", x, 151, rt=(-1, -1, "right"), vt=(-1, 1, "right"))
    w(q["1"], (x, 146)); w(q["2"], (x, J[p][1]))
w((86, 146), (93, 146)); pwr("+3.3V", 90, 146)

# ---- alimentazione 2.0
text("ALIMENTAZIONE 2.0: ingresso 9-15 V, switching a 5 V", 104, 12, 2, True)
Y = 28
M = Y + 14                                  # filo di massa dell'alimentazione
C1206 = "Capacitor_SMD:C_1206_3216Metric"
I = conn(4, "J10", "Vin 9-15V", 105, Y + 6, 180, fp=TB4, mir=True, rt=(0, -10, ""), vt=(0, -8, ""))      # 1 e 2 massa, 3 e 4 positivo
F = sym("Device:Fuse", "F1", "1.6A T 5x20", 115, Y, 90, fp="NanoHam:Portafusibile_5x20_BLX-A", lcsc="C3131", mpn="BLX-A 5x20", **HV)
w(I["4"], F["1"]); w(I["3"], (I["4"][0] + 3, I["3"][1]), (I["4"][0] + 3, Y))
# D11: sovratensioni e polarita' invertita (conduce e fa intervenire il fusibile)
D11 = sym("Device:D_Zener", "D11", "SMBJ18A", 121, Y + 3, 270, fp="Diode_SMD:D_SMB", lcsc="C353379", mpn="SMBJ18A")
C9 = cap("C9", "47u 35V", 131, Y + 3, lcsc="C72522", mpn="RVT1V470M0605", fp="Capacitor_SMD:CP_Elec_6.3x5.4", pol=True)
C10 = cap("C10", "10u 50V", 142, Y + 3, fp=C1206, lcsc="C13585", mpn="CL31A106KBHNNNE")
C28 = cap("C28", "100n", 153, Y + 3)
R44 = res("R44", "100k", 162, Y + 3, rt=(0, -6, ""), vt=(0, -4.4, ""))
U = sym("Regulator_Switching:AP63205WU", "U7", "AP63205WU-7", 175, Y + 2, fp="Package_TO_SOT_SMD:TSOT-23-6", lcsc="C2071056", mpn="AP63205WU-7",
        rt=(0, -7, ""), vt=(0, -5, ""))
w(F["2"], D11["1"], C9["1"], C10["1"], C28["1"], R44["1"], U["3"])
flag(119, Y)
L = sym("Device:L", "L1", "4.7u", 192, U["5"][1], 90, fp="Inductor_SMD:L_Sunlord_SWPA5040S", lcsc="C48496", mpn="SWPA5040S4R7MT", rt=(0, -4, ""), vt=(0, -2, ""))
C26 = cap("C26", "100n", 186, Y + 3, rt=(2, -1, "left"), vt=(2, 2, "left"))
w(U["5"], C26["1"], L["1"]); w(U["6"], (184, U["6"][1]), (184, C26["2"][1]), C26["2"])
w(U["1"], (183, Y + 8), (196, Y + 8), (196, Y))
C13 = cap("C13", "22u 25V", 200, Y + 3, fp=C1206, lcsc="C12891", mpn="CL31A226KAHNNNE")
C11 = cap("C11", "22u 25V", 210, Y + 3, fp=C1206, lcsc="C12891", mpn="CL31A226KAHNNNE")
R4 = res("R4", "1k", 220, Y + 3)
D0 = sym("Device:LED", "D0", "LED ON", 220, Y + 10, 90, fp=L06, lcsc="C2286", rt=(-4, -1, ""), vt=(-5, 1, ""))
U8 = sym("Regulator_Linear:LD1117S33TR_SOT223", "U8", "AMS1117-3.3", 240, Y, fp="Package_TO_SOT_SMD:SOT-223-3_TabPin2", lcsc="C6186",
         rt=(0, -5, ""), vt=(0, -3, ""))
w(L["2"], (196, Y), C13["1"], C11["1"], R4["1"], (231, Y), U8["3"])
pwr("+5V", 215, Y); flag(205, Y)
C12 = cap("C12", "100u 6.3V", 250, Y + 3, lcsc="C16133", mpn="TAJB107K006RNJ", fp="Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B", pol=True)
w(U8["2"], C12["1"], (257, Y)); pwr("+3.3V", 257, Y)
w(R4["2"], D0["2"])
# reset remoto: 5-24 V su J18 accendono l'opto, che porta a massa l'enable dello switching
text("RESET REMOTO ISOLATO: 5-24 V su J18 = spento", 104, 45, 1.6, True)
Q = conn(2, "J18", "RESET 5-24V", 108, 51, 180, fp=TB2, mir=True, rt=(0, 6, ""), vt=(0, 8, ""))   # 2 positivo, 1 negativo
Ra = res("R36", "1k", 122, 49, h=True, fp=R12, lcsc="C4410", rt=(-3, -2, ""), vt=(3, -2, ""))
Rb = res("R37", "1k", 122, 55, h=True, fp=R12, lcsc="C4410", rt=(-3, 2, ""), vt=(3, 2, ""))
D8 = sym("Device:D", "D8", "1N4148W", 128, 52, 270, fp="Diode_SMD:D_SOD-123", lcsc="C81598",
         rt=(-2, -1, "right"), vt=(-2, 1, "right"))
O = sym("Isolator:PC817", "U12", "EL817S(C)", 141, 53, fp="Package_DIP:SMDIP-4_W9.53mm", lcsc="C183800", mpn="EL817S1(C)(TU)",
        rt=(0, 5, ""), vt=(0, 7, ""))
w(Q["2"], Ra["1"]); w(Ra["2"], D8["1"], (O["1"][0], 49), O["1"])
w(Q["1"], (113, 51), (113, 55), Rb["1"]); w(Rb["2"], D8["2"], O["2"])
C23 = cap("C23", "10n", 152, 54, lcsc="C57112")
w(O["4"], C23["1"], (162, 51), R44["2"]); w((162, Y + 8), (166, Y + 8), (166, U["2"][1]), U["2"])
w(O["3"], (O["3"][0], 57), C23["2"]); pwr("GND", 150, 57)
w(I["2"], (I["2"][0] + 2, I["2"][1]), (I["2"][0] + 2, M)); w(I["1"], (I["2"][0] + 2, I["1"][1]))
for t in ((I["2"][0] + 2, M), D11["2"], C9["2"], C10["2"], C28["2"], U["4"], C13["2"], C11["2"], D0["1"], U8["1"], C12["2"]):
    w(t, (t[0], M), (175, M))
pwr("GND", 175, M); flag(180, M)

# ---- fori: H1 e H2 a massa, H3 e H4 (vicini all'ingresso isolato e al DAC) non metallizzati
for i in range(4):
    h = sym("Mechanical:MountingHole" + ("_Pad" if i < 2 else ""), f"H{i + 1}", "M3", 276 + 8 * i, Y,
            fp="MountingHole:MountingHole_3.2mm_M3" + ("_Pad" if i < 2 else ""), rt=(0, -6, ""), vt=(0, -4, ""))
    if i < 2:
        pwr("GND", *h["1"])

# ---- DAC
text("DAC 2.0: due uscite 0-5 V (I2C 0x60)", 110, 158, 2, True)
D = sym("Analog_DAC:MCP4728", "U10", "MCP4728-E/UN", 146, 178, fp="Package_SO:MSOP-10_3x3mm_P0.5mm", lcsc="C108207",
        mpn="MCP4728-E/UN", rt=(4, -8, "left"), vt=(4, -6, "left"))
w(A["24"], (SCL, A["24"][1]), (SCL, D["2"][1]), D["2"])
w(A["23"], (SDA, A["23"][1]), (SDA, D["3"][1]), D["3"])
w(D["4"], (124, D["4"][1]), (124, 194)); pwr("GND", 124, 194)
R = res("R29", "10k", 131, 190)
w(D["5"], (131, D["5"][1]), R["1"])
w(R["2"], (140, 193)); pwr("+3.3V", 140, 193)
w(D["1"], (146, 165), (112, 165)); pwr("+3.3V", 138, 165)
C15 = cap("C15", "10u 25V", 112, 168, fp="Capacitor_SMD:C_0805_2012Metric", lcsc="C15850")
C14 = cap("C14", "100n", 124, 168)
w(C14["2"], C15["2"]); pwr("GND", 118, C14["2"][1]); pwr("GND", *D["10"])

def buf(x, y, unit, rf, rg, rs, d, *path):
    """Amplificatore x2,5 di un'uscita; path: filo dal DAC all'ingresso. Ritorna il punto di uscita."""
    p = ("3", "2", "1") if unit == 1 else ("5", "6", "7")
    o = sym("Amplifier_Operational:MCP6002-xSN", "U11", "MCP6002T-I/SN", x, y, unit=unit, lcsc="C7377",
            fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", rt=(0, -7, ""), vt=(0, -5, ""))
    a = res(rf, "15k 0.1%", x, y + 7, h=True, lcsc="C326733", mpn="RT0603BRD0715KL")
    b = res(rg, "10k 0.1%", x - 8, y + 10, lcsc="C95204", mpn="RT0603BRD0710KL", rt=(-2, -1, "right"), vt=(-2, 1, "right"))
    s = res(rs, "100R", x + 13, y, h=True)
    z = sym("Device:D_Zener", d, "ESD3Z5V0", x + 19, y + 3, 270, fp="Diode_SMD:D_SOD-323", lcsc="C727159", mpn="ESD3Z5V0")
    w(o[p[1]], (x - 8, y + 2), (x - 8, y + 7), a["1"])
    w(a["2"], (x + 8, y + 7), (x + 8, y), s["1"]); w(o[p[2]], (x + 8, y))
    w(s["2"], z["1"])
    w(b["2"], (z["2"][0], b["2"][1]), z["2"]); pwr("GND", x + 5, b["2"][1])
    w(*path, o[p[0]])
    return z["1"]


a = buf(204, 170, 1, "R30", "R31", "R32", "D6", D["6"], (172, D["6"][1]), (172, 168))
b = buf(204, 196, 2, "R33", "R34", "R35", "D7", D["7"], (172, D["7"][1]), (172, 194))
J = conn(5, "J16", "OUT A B VC VD GND", 248, 190, 180, fp=TB5, rt=(12, -1, ""), vt=(12, 1, ""))
w(a, (232, a[1]), (232, J["5"][1]), J["5"]); w(b, (232, b[1]), (232, J["4"][1]), J["4"])
w(D["8"], (166, D["8"][1]), (166, 214), (236, 214), (236, J["3"][1]), J["3"])
w(D["9"], (163, D["9"][1]), (163, 216), (234, 216), (234, J["2"][1]), J["2"])
w(J["1"], (240, J["1"][1])); pwr("GND", 240, J["1"][1])
q = sym("Amplifier_Operational:MCP6002-xSN", "U11", "MCP6002T-I/SN", 286, 178, unit=3, lcsc="C7377",
        fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", rt=(1, -1, "left"), vt=(1, 1, "left"))
fb = sym("Device:FerriteBead", "FB1", "600R@100MHz", 296, 172, 90, fp="Inductor_SMD:L_0603_1608Metric", lcsc="C1002",
         mpn="GZ1608D601TF", **HV)
C16 = cap("C16", "100n", 272, 175)
w(C16["1"], q["8"], fb["1"])
flag(272, 172)
w(fb["2"], (304, 172)); pwr("+5V", 304, 172)
w(C16["2"], (C16["2"][0], q["4"][1]), q["4"]); pwr("GND", 279, q["4"][1])
text("Uscita = codice/4096 x 2,048 V x 2,5 (5,00 V max da firmware). Indirizzo di fabbrica 0x60.", 110, 222)


def main():
    finish_wires()
    libs = []
    for k, b in libsyms.items():
        n = k.split(":")[1]
        libs.append(b.replace(f'(symbol "{n}"', f'(symbol "{k}"', 1))
    sch = f'''(kicad_sch (version 20230121) (generator nanoham_gen)
  (uuid {ROOT})
  (paper "A3")
  (title_block (title "nanoHAM board") (date "2026-12-25") (rev "2.0 bozza") (company "DC-Lab")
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
    for n in TBS:                                                  # origine al centro; il lato con le tacche (y negativo) guarda il bordo
        name, e = f"KF2EDGV-5.08-{n}P", 2.54 * n
        tb = [f'(footprint "{name}" (version 20221018) (generator nanoham_gen) (layer "F.Cu")',
              f'(descr "Morsetto estraibile, base verticale {n} poli passo 5,08 mm Kefa KF2EDGV-5.08-{n}P (LCSC C{441352 + n}), misure da EasyEDA") (attr through_hole)',
              '(fp_text reference "REF**" (at 0 -5) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
              f'(fp_text value "{name}" (at 0 5.6) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
        for layer, m, lw in (("F.SilkS", 0.1, 0.15), ("F.Fab", 0, 0.1), ("F.CrtYd", 0.25, 0.05)):
            tb.append(f'(fp_rect (start {-e - m:g} {-3.85 - m:g}) (end {e + m:g} {4.55 + m:g}) (stroke (width {lw}) (type solid)) (fill none) (layer "{layer}"))')
        tb.append(f'(fp_line (start {-e:g} -2.5) (end {e:g} -2.5) (stroke (width 0.15) (type solid)) (layer "F.SilkS"))')
        for i in range(n):
            tb.append(f'(pad "{i + 1}" thru_hole {"circle" if i else "rect"} (at {5.08 * i - e + 2.54:g} 0) (size 2.6 2.6) (drill 1.7) (layers "*.Cu" "*.Mask"))')
        open(f"{OUT}/lib/NanoHam.pretty/{name}.kicad_mod", "w").write("\n  ".join(tb) + ")\n")
    tb = ['(footprint "Portafusibile_5x20_BLX-A" (version 20221018) (generator nanoham_gen) (layer "F.Cu")',
          '(descr "Portafusibile 5x20 mm con coperchio, Xucheng BLX-A XC-7 (LCSC C3131), misure dalla libreria EasyEDA") (attr through_hole)',
          '(fp_text reference "REF**" (at 11 -6) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
          '(fp_text value "Portafusibile_5x20_BLX-A" (at 11 6) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
    for layer, m, lw in (("F.SilkS", 0.12, 0.15), ("F.Fab", 0, 0.1), ("F.CrtYd", 0.25, 0.05)):
        tb.append(f'(fp_rect (start {-3.2 - m} {-4.75 - m}) (end {25.2 + m} {4.75 + m}) (stroke (width {lw}) (type solid)) (fill none) (layer "{layer}"))')
    for i in range(2):
        tb.append(f'(pad "{i + 1}" thru_hole oval (at {22 * i} 0) (size 2.4 3.4) (drill oval 1 2) (layers "*.Cu" "*.Mask"))')
    open(f"{OUT}/lib/NanoHam.pretty/Portafusibile_5x20_BLX-A.kicad_mod", "w").write("\n  ".join(tb) + ")\n")
    # Nano su due zoccoli da 15 poli: l'ingombro riguarda solo le due file, sotto c'e' posto per componenti bassi
    t = open("/usr/share/kicad/footprints/Module.pretty/Arduino_Nano.kicad_mod").read().replace('"Arduino_Nano"', '"Arduino_Nano_zoccoli"')
    t = "\n".join(q for q in t.splitlines() if "F.CrtYd" not in q).rstrip()[:-1]
    i = t.index('(fp_text user "USB"')                                       # scritta che finirebbe sui componenti sotto il Nano
    t = t[:i] + t[i + len(block(t, i)):]
    for x in (0, 15.24):
        t += f'  (fp_rect (start {x - 1.8:g} -1.8) (end {x + 1.8:g} 37.36) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))\n'
    open(f"{OUT}/lib/NanoHam.pretty/Arduino_Nano_zoccoli.kicad_mod", "w").write(t + ")\n")


if __name__ == "__main__":
    main()
