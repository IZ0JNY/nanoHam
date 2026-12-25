#!/usr/bin/env python3
"""NanoHam 2.0 user manual, English and Italian, from one source.

Usage: python3 build.py [output_dir]
Needs Chrome or Chromium (CHROME sets another path) and the Inter font. Edit the text here, then rebuild both PDFs.
Values must match the board README and the datasheet. img/: board front view and nanoHam Console 0.7.0 windows
(screenshots.py makes them again).
"""
import base64
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
REV, DATE = "0.9", {"en": "25 December 2026", "it": "25 dicembre 2026"}
LOGO = (HERE / "logo.svg").read_text()
RELEASES = "https://github.com/IZ0JNY/nanoHam/releases"
NANO = "https://store.arduino.cc/products/nano-esp32-with-headers"
SKETCH = "https://github.com/IZ0JNY/nanoHam/tree/HEAD/reading-board/ReadingBoardADC"
INA260 = "https://www.adafruit.com/product/4226"
LANG = "en"


def t(en, it):
    return en if LANG == "en" else it


def n(s):
    """Decimal comma in Italian."""
    return re.sub(r"(?<=\d)\.(?=\d)", ",", s) if LANG == "it" else s


def table(head, rows, widths, cls=""):
    cols = "".join(f'<col style="width:{w}%">' for w in widths)
    h = "".join(f"<th>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><colgroup>{cols}</colgroup><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def ul(items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def ol(items, start=1):
    return f'<ol start="{start}">' + "".join(f"<li>{i}</li>" for i in items) + "</ol>"


def warn(s):
    return f'<div class="warn">{s}</div>'


def note(s):
    return f'<div class="note">{s}</div>'


def use(en, it):
    return f'<p><b class="k">{t("What it is for", "A cosa serve")}:</b> {t(en, it)}</p>'


def how(en, it):
    return f'<p><b class="k">{t("How to connect it", "Come si collega")}:</b> {t(en, it)}</p>'


def lim(en, it):
    return f'<p><b class="k">{t("Limits", "Limiti")}:</b> {t(en, it)}</p>'


def img(name, width, caption="", lang=True):
    f = HERE / "img" / (f"{name}-{LANG}.png" if lang else f"{name}.png")
    data = base64.b64encode(f.read_bytes()).decode()
    cap = f"<figcaption>{caption}</figcaption>" if caption else ""
    return f'<figure class="shot"><img src="data:image/png;base64,{data}" style="width:{width}mm" alt="{name}">{cap}</figure>'


# ---------------------------------------------------------------- drawings
def svg(w, h, body, width=None):
    st = f' style="width:{width}mm;margin:0 auto"' if width else ""
    return (f'<svg class="dwg"{st} viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg"><defs>'
            '<marker id="a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
            '<path d="M0 0L8 4L0 8z" fill="#33475b"/></marker></defs>' + body + "</svg>")


def box(x, y, w, h, title, sub=(), cls="b"):
    y0 = y + h / 2 - len(sub) * 6 + 3.5
    s = f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="3"/>'
    s += f'<text class="t {cls}t" x="{x + w / 2}" y="{y0}">{title}</text>'
    return s + "".join(f'<text class="s {cls}t" x="{x + w / 2}" y="{y0 + 12 * (i + 1)}">{u}</text>' for i, u in enumerate(sub))


def line(*p, start=False, end=False, cls="w"):
    d = "M" + "L".join(f"{x} {y}" for x, y in p)
    return f'<path class="{cls}" d="{d}"' + (' marker-start="url(#a)"' if start else "") + (' marker-end="url(#a)"' if end else "") + "/>"


def txt(x, y, s, a="middle", cls="s"):
    return f'<text class="{cls}" x="{x}" y="{y}" style="text-anchor:{a}">{s}</text>'


def pin(x, y, w, s):
    return f'<rect class="p" x="{x}" y="{y}" width="{w}" height="12"/>' + txt(x + w / 2, y + 9, s)


def pins(x, y, title, names, w=52, sub=(), pw=26):
    """Board connector, pins on its right edge. Pin i is at height y + 13 + 16 i."""
    return box(x, y, w, 16 * len(names) + 8, title, sub, "n") + "".join(pin(x + w, y + 7 + 16 * i, pw, s) for i, s in enumerate(names))


def mod(x, y, w, title, names, sub=(), cls="b", pw=34):
    """External device, pins on its left edge."""
    return box(x, y, w, 16 * len(names) + 8, title, sub, cls) + "".join(pin(x - pw, y + 7 + 16 * i, pw, s) for i, s in enumerate(names))


def wires(x1, x2, y, k):
    return "".join(line((x1, y + 13 + 16 * i), (x2, y + 13 + 16 * i)) for i in range(k))


def d_reads():
    b = ""
    rows = [("READ1", t("max 5 V, or ACS712 sensor", "max 5 V, o sensore ACS712"), "CH9"), ("READ2", "max 30 V", "CH2"),
            ("READ3", "max 15 V", "CH3"), ("READ4", "max 15 V", "CH4")]
    for i, (r, m, ch) in enumerate(rows):
        x, y = 4 + 322 * (i % 2), 6 + 52 * (i // 2)
        b += pins(x, y, r, ("+", "-"), 56, (ch,)) + wires(x + 82, x + 164, y, 2)
        b += mod(x + 190, y, 116, t(f"Voltage {i + 1}", f"Tensione {i + 1}"), ("+", "-"), (m,), pw=26)
    return svg(636, 104, b)


def d_adc():
    b = ""
    for i, (a, sw, chs) in enumerate((("0x48", "A1 = 0, A0 = 0", ("CH1", "CH11")), ("0x49", "A1 = 0, A0 = 1", ("CH12", "CH13")))):
        y = 6 + 104 * i
        b += pins(4, y, f"I2C {i + 1}", ("5V", "3V3", "GND", "SCL", "SDA"), 52)
        b += box(216, y, 130, 88, f"DFR1184 {'AB'[i]}", (t(f"address {a}", f"indirizzo {a}"), sw), "o")
        for k, s in enumerate(("VCC", "GND", "C/R", "D/T")):
            b += pin(182, y + 23 + 16 * k, 34, s) + line((82, y + 29 + 16 * k), (182, y + 29 + 16 * k))
        for k, s in enumerate(("AIN1", "GND", "AIN2", "GND")):
            b += pin(346, y + 7 + 20 * k, 34, s) + line((380, y + 13 + 20 * k), (470, y + 13 + 20 * k))
        for k in range(2):
            b += box(470, y + 3 + 42 * k, 162, 34, t(f"Voltage 0-10 V, channel {chs[k]}", f"Tensione 0-10 V, canale {chs[k]}"),
                     (t("+ on AIN, - on GND", "+ su AIN, - su GND"),))
    return svg(636, 202, b)


def d_ina260():
    b = pins(4, 6, "I2C 1", ("5V", "3V3", "GND", "SCL", "SDA"), 52, (t("or I2C 2", "o I2C 2"),)) + box(216, 6, 130, 88, "INA260", (t("address 0x40", "indirizzo 0x40"),), "o")
    for k, s in enumerate(("VCC", "GND", "SCL", "SDA")):
        b += pin(182, 29 + 16 * k, 34, s) + line((82, 35 + 16 * k), (182, 35 + 16 * k))
    b += pin(346, 17, 34, "VIN+") + line((380, 23), (456, 23)) + pin(346, 71, 34, "VIN-") + line((380, 77), (456, 77))
    b += pin(456, 17, 22, "+") + box(478, 6, 112, 34, t("DC supply", "Alimentatore DC"), ("max 36 V",)) + pin(590, 17, 22, "-")
    b += pin(456, 71, 22, "+") + box(478, 60, 112, 34, t("Load", "Carico"), ("max 15 A",)) + pin(590, 71, 22, "-")
    b += line((612, 77), (626, 77), (626, 23), (612, 23)) + pins(4, 106, "POWER", ("GND",), 52)
    b += line((82, 119), (632, 119), (632, 17), (612, 17)) + txt(350, 115, t("thin wire, common ground", "filo sottile, massa in comune"))
    return svg(636, 136, b)


def d_lm35():
    b = ""
    for i, ch in enumerate(("CH5", "CH6")):
        x = 4 + 322 * i
        b += pins(x, 6, f"LM35 T{i + 1}", ("5V", "GND", "OUT"), 60, (ch,)) + wires(x + 86, x + 176, 6, 3)
        b += mod(x + 210, 6, 96, "LM35", ("+Vs", "GND", "Vout"), (t("probe ", "sonda ") + str(i + 1),))
    return svg(636, 66, b)


def d_inputs():
    b = pins(4, 6, "IN1", ("IN", "GND"), 52, ("CH7",)) + wires(82, 176, 6, 2)
    b += box(176, 6, 126, 40, t("Dry contact", "Contatto pulito"), (t("JP1 fitted", "JP1 inserito"),))
    b += pins(326, 6, "IN2", ("IN", "GND"), 52, ("CH8",)) + wires(404, 498, 6, 2)
    b += box(498, 6, 134, 40, t("Signal 3.3-24 V", "Segnale 3,3-24 V"), (t("JP2 removed", "JP2 tolto"),))
    return svg(636, 52, b)


def d_relays():
    b = ""
    for i in range(2):
        x = 4 + 322 * i
        b += pins(x, 24, f"RL{i + 1}", ("1", "2"), 52)
        b += line((x + 78, 37), (x + 106, 37), (x + 106, 20), (x + 176, 20)) + line((x + 78, 53), (x + 106, 53), (x + 106, 84), (x + 176, 84))
        b += box(x + 176, 6, 130, 28, t("+ of the DC supply, max 30 V", "+ dell'alim. DC, max 30 V"))
        b += box(x + 176, 70, 130, 28, t(f"Load {i + 1}, max 1 A", f"Carico {i + 1}, max 1 A"))
        b += line((x + 241, 98), (x + 241, 110), (x + 160, 110), end=True) + txt(x + 156, 113, t("to the - of the supply", "al - dell'alimentatore"), "end")
    return svg(636, 118, b)


def d_dac():
    b = pins(4, 6, "DAC 0-5V", ("DAC A", "DAC B", "GND"), 66, (), 40)
    b += line((110, 19), (250, 19), end=True) + line((110, 35), (222, 35), (222, 61), (250, 61), end=True)
    b += box(250, 6, 150, 28, t("Input of device A", "Ingresso apparato A")) + box(250, 48, 150, 28, t("Input of device B", "Ingresso apparato B"))
    b += line((110, 51), (180, 51), (180, 92), (424, 92), (424, 20), (400, 20)) + line((424, 62), (400, 62)) + txt(300, 88, t("common GND", "GND in comune"))
    return svg(636, 98, b)


def d_out():
    b = pins(4, 6, "OUT1", ("OUT1", "GND"), 46, (), 36) + pins(326, 6, "OUT2", ("OUT2", "GND"), 46, (), 36)
    b += wires(86, 176, 6, 2) + wires(408, 498, 6, 2)
    b += box(176, 6, 126, 40, t("Warning LED", "LED di avviso"), (t("long lead to OUT1", "gambo lungo su OUT1"),))
    b += box(498, 6, 134, 40, t("Module input", "Ingresso di un modulo"), (t("3.3 V logic", "logica a 3,3 V"),))
    return svg(636, 52, b)


def d_reset():
    b = pins(4, 20, "RESET", ("+", "-"), 56)
    b += line((86, 33), (180, 33)) + box(180, 6, 120, 40, t("Push button", "Pulsante"), (t("pressed = off", "premuto = spenta"),))
    b += line((300, 26), (400, 26)) + txt(350, 21, "+") + line((86, 49), (120, 49), (120, 62), (400, 62)) + txt(350, 57, "-")
    b += box(400, 14, 150, 60, t("Supply 5-24 V DC", "Alimentatore 5-24 V DC"), (t("separate from the board", "separato dalla scheda"),))
    return svg(636, 80, b)


def d_fiber():
    b = pins(4, 10, "POWER", ("3V3", "GND"), 50) + pins(4, 58, "UART", ("TX", "RX"), 50)
    b += mod(182, 16, 80, "TEL0153", ("VCC", "GND", "RX", "TX"), (t("at the board", "lato scheda"),), "o")
    b += line((80, 23), (148, 29)) + line((80, 39), (148, 45)) + line((80, 71), (148, 61), end=True) + line((80, 87), (148, 77), start=True)
    b += line((262, 38), (398, 38), end=True, cls="f") + line((262, 62), (398, 62), start=True, cls="f")
    b += txt(330, 32, t("SC duplex, single mode", "SC duplex, monomodale")) + txt(330, 76, t("TX to RX, crossed", "TX su RX, incrociate"))
    b += box(398, 16, 78, 72, "TEL0153", (t("at the PC", "lato PC"),), "o") + line((476, 52), (510, 52), start=True, end=True)
    b += box(510, 16, 122, 72, t("USB-serial cable", "Cavo USB-seriale"), (t("3.3 V, then PC", "3,3 V, poi PC"),), "o")
    return svg(636, 102, b)


# number: position in mm on the board image (0,0 = top left corner of the board)
BADGES = {1: (18.2, 84.5), 2: (-4.5, 48.5), 3: (30.8, -4.5), 4: (-4.5, 19.8), 5: (59, -4.5), 6: (76.5, -4.5), 7: (104.5, 20), 8: (104.5, 44.5),
          9: (104.5, 56.3), 10: (104.5, 64.3), 11: (88, 84.5), 12: (68.6, 84.5), 13: (48, 84.5), 14: (34.2, 84.5), 15: (52.3, 49.7),
          16: (77.3, 43.8), 17: (54.5, 19)}


def board_map():
    data = base64.b64encode((HERE / "img" / "board.png").read_bytes()).decode()
    b = f'<image href="data:image/png;base64,{data}" x="0" y="-0.4" width="100" height="80.33"/>'
    for k, (x, y) in BADGES.items():
        b += f'<circle cx="{x}" cy="{y}" r="2.9" fill="#d9822b" stroke="#fff" stroke-width=".5"/><text class="bd" x="{x}" y="{y + 1.2}">{k}</text>'
    return f'<svg class="dwg" style="width:136mm;margin:0 auto" viewBox="-9 -8.5 118 97.5" xmlns="http://www.w3.org/2000/svg">{b}</svg>'


# ---------------------------------------------------------------- pages
def chapters():
    """[(title, [page html, …])]"""
    C = []
    C.append((t("Before you start", "Prima di cominciare"), [f"""
<p>{t("NanoHam 2.0 reads voltages, temperatures and contacts, switches two relays, drives two 0-5 V outputs and sends everything to a PC over optical fiber or Wi-Fi. On the PC, nanoHam Console shows the measurements, raises alarms, records them and controls the outputs.",
 "La NanoHam 2.0 legge tensioni, temperature e contatti, comanda due relè, pilota due uscite 0-5 V e manda tutto al PC in fibra ottica o in Wi-Fi. Sul PC, nanoHam Console mostra le misure, dà gli allarmi, le registra e comanda le uscite.")}</p>
<h3>{t("Safety", "Sicurezza")}</h3>
<div class="warn"><ul>
<li>{t("<b>Never connect high voltage</b> to the READ inputs or to an ADC module. Use a divider rated for that voltage, with a protected output.", "<b>Non collegare mai l'alta tensione</b> agli ingressi READ o a un modulo ADC. Usa un partitore adatto a quella tensione, con l'uscita protetta.")}</li>
<li>{t("<b>Never put mains voltage</b> on the relay contacts: 30 V DC and 1 A at most.", "<b>Mai la tensione di rete</b> sui contatti dei relè: al massimo 30 V in continua e 1 A.")}</li>
<li>{t("The supply is not isolated: the minus of VIN, the minus of the READ inputs and GND are the same point. Near high-voltage equipment use an isolated supply for the board, and the fiber.", "L'alimentazione non è isolata: il meno di VIN, il meno dei READ e GND sono lo stesso punto. Vicino ad apparati ad alta tensione usa un alimentatore isolato per la scheda, e la fibra.")}</li>
<li>{t("Power off before wiring, moving jumpers or connecting modules.", "Togli l'alimentazione prima di cablare, spostare i ponticelli o collegare moduli.")}</li>
<li>{t("Do not use relays, DAC or alarms as the only protection of equipment or of people: if the PC link drops, relays and outputs stay as they are.", "Non usare relè, DAC o allarmi come unica protezione di apparati o persone: se cade il collegamento con il PC, relè e uscite restano come sono.")}</li>
</ul></div>
<h3>{t("What you need", "Cosa serve")}</h3>
{table([t("Item", "Pezzo"), t("Notes", "Note")], [
 [t("NanoHam 2.0 board", "Scheda NanoHam 2.0"), t("With the two 15-pin sockets for the Nano soldered", "Con i due zoccoli a 15 poli per il Nano saldati")],
 [t(f"<a href='{NANO}'>Arduino® Nano ESP32</a>, original", f"<a href='{NANO}'>Arduino® Nano ESP32</a> originale"), t("Code ABX00083, the version with the pins already soldered", "Codice ABX00083, la versione con i pin già saldati")],
 [t("Fuse 5 × 20 mm, 1.6 A slow (T)", "Fusibile 5 × 20 mm, 1,6 A ritardato (T)"), t("Goes in holder F1", "Va nel portafusibile F1")],
 [t("2 jumpers, 2.54 mm pitch", "2 ponticelli a passo 2,54 mm"), t("For JP1 and JP2", "Per JP1 e JP2")],
 [t("DC supply, 9-15 V", "Alimentatore in continua, 9-15 V"), t("The board draws up to 1.3 A at 9 V with 2 A on the 5 V line; much less without modules", "La scheda assorbe fino a 1,3 A a 9 V con 2 A sulla linea a 5 V; molto meno senza moduli")],
 [t("PC with Windows 10 or 11, 64 bit", "PC con Windows 10 o 11 a 64 bit"), t("For nanoHam Console 0.7.0 or later", "Per nanoHam Console 0.7.0 o successiva")],
 [t("Multimeter", "Multimetro"), t("For the first power-up and for calibration (for example a Fluke)", "Per la prima accensione e per la calibrazione (per esempio un Fluke)")],
 [t("For the fiber (Optional)", "Per la fibra (Optional)"), t("Two DFRobot TEL0153 modules, one SC duplex single-mode patch cord, one 3.3 V USB-serial cable", "Due moduli DFRobot TEL0153, una bretella SC duplex monomodale, un cavo USB-seriale a 3,3 V")],
 [t("Temperature probes", "Sonde di temperatura"), t("One or two LM35", "Una o due LM35")],
 [t("Optional modules", "Moduli Optional"), t("One or two DFR1184 precision ADC modules; INA260 (recommended), INA219 or ACS712-30A for the current", "Uno o due moduli ADC di precisione DFR1184; INA260 (consigliato), INA219 o ACS712-30A per la corrente")],
], (36, 64))}"""]))

    C.append((t("Parts of the board", "Le parti della scheda"), [f"""
<figure>{board_map()}</figure>
{table(["N.", t("Label", "Scritta"), t("What it is", "Cos'è"), "N.", t("Label", "Scritta"), t("What it is", "Cos'è")], [
 ["1", "VIN 9-15V", t("supply", "alimentazione"), "10", "UART", t("serial port, for the fiber", "porta seriale, per la fibra")],
 ["2", "F1 FUSE", t("fuse", "fusibile"), "11", "DIGI OUT 3.3V", t("OUT1, OUT2, 3.3 V logic", "OUT1, OUT2, logica 3,3 V")],
 ["3", "READ1 … READ4", t("voltage inputs", "ingressi di tensione"), "12", "RL1, RL2", t("relay contacts", "contatti dei relè")],
 ["4", "LM35 T1, T2", t("temperature probes", "sonde di temperatura"), "13", "DAC 0-5V", t("analog outputs A and B", "uscite analogiche A e B")],
 ["5", "TEST ADC", t("test points, do not feed", "test point, non alimentare"), "14", "RESET 5-24V", t("isolated remote switch-off", "spegnimento remoto isolato")],
 ["6", "Nano ESP32", t("processor, USB at the edge", "processore, USB verso il bordo"), "15", "JP1, JP2", t("jumpers for IN1 and IN2", "ponticelli di IN1 e IN2")],
 ["7", "IN1, IN2", t("contacts or 3.3-24 V signals", "contatti o segnali 3,3-24 V"), "16", "LED", t("state of inputs, outputs, relays", "stato di ingressi, uscite, relè")],
 ["8", "I2C 1, I2C 2", t("precision ADC, INA260", "ADC di precisione, INA260"), "17", "5V ON", t("LED: 5 V present", "LED: 5 V presenti")],
 ["9", "POWER 5V, 3V3", t("supply for Optional modules", "alimentazione per moduli Optional"), "", "", ""],
], (5, 17, 29, 5, 17, 27), "dense")}""", f"""
<h3 class="first">{t("What do I use for…", "Cosa uso per…")}</h3>
<p>{t("Chapter 5 explains each connector: what it is for, how to connect it and its limits.", "Il capitolo 5 spiega ogni connettore: a cosa serve, come si collega e i limiti.")}</p>
{table([t("I want to…", "Voglio…"), t("I use", "Uso"), t("For example", "Per esempio")], [
 [t("measure a voltage", "misurare una tensione"), "READ1, READ2, READ3, READ4", t("a battery, the output of a power supply", "una batteria, l'uscita di un alimentatore")],
 [t("measure a voltage with more precision", "misurare una tensione con più precisione"), t("I2C with a DFR1184 (Optional)", "I2C con un DFR1184 (Optional)"), t("a reference, a sensor with a 0-10 V output", "un riferimento, un sensore con uscita 0-10 V")],
 [t("measure a current", "misurare una corrente"), t("I2C with an INA260 (Optional)", "I2C con un INA260 (Optional)"), t("how much a fan or a motor draws", "quanto assorbe una ventola o un motore")],
 [t("measure a temperature", "misurare una temperatura"), "LM35 T1, LM35 T2", t("a case, a heatsink", "un contenitore, un dissipatore")],
 [t("know if something is open, closed or on", "sapere se qualcosa è aperto, chiuso o acceso"), t("IN1, IN2 with jumpers JP1, JP2", "IN1, IN2 con i ponticelli JP1, JP2"), t("a door, a push button, a supply that is on", "una porta, un pulsante, un alimentatore acceso")],
 [t("switch a load on and off", "accendere e spegnere un carico"), "RL1, RL2", t("a fan, a 12 V lamp, a solenoid valve", "una ventola, una lampada a 12 V, un'elettrovalvola")],
 [t("adjust a device", "regolare un apparecchio"), "DAC A, DAC B", t("the speed of a fan, an adjustable supply", "la velocità di una ventola, un alimentatore regolabile")],
 [t("give a small on/off signal", "dare un piccolo segnale acceso/spento"), "OUT1, OUT2", t("a warning LED, the input of a module", "un LED di avviso, l'ingresso di un modulo")],
 [t("restart the board from a distance", "riavviare la scheda a distanza"), "RESET 5-24V", t("a push button at the end of a cable", "un pulsante in fondo a un cavo")],
 [t("see everything on the PC", "vedere tutto sul PC"), t("Wi-Fi, or UART with the fiber (Optional)", "Wi-Fi, o UART con la fibra (Optional)"), t("nanoHam Console in another room", "la nanoHam Console in un'altra stanza")],
 [t("supply a module", "alimentare un modulo"), "POWER 5V, POWER 3V3", t("ACS712 from 5V, fiber module from 3V3", "ACS712 dai 5V, modulo della fibra dai 3V3")],
 [t("look for a fault", "cercare un guasto"), t("TEST ADC, LEDs", "TEST ADC, LED"), t("a READ input that shows a strange value", "un ingresso READ che dà un valore strano")],
], (32, 32, 36))}"""]))

    C.append((t("Assembly", "Montaggio"), [f"""
{ol([
 t("<b>Fuse.</b> Put the 1.6 A slow fuse in holder F1.", "<b>Fusibile.</b> Metti il fusibile da 1,6 A ritardato nel portafusibile F1."),
 t("<b>Jumpers.</b> JP1 is for IN1, JP2 for IN2. Fitted (ON) = dry contact. Removed (OFF) = external signal, 3.3 to 24 V. If in doubt leave both fitted.", "<b>Ponticelli.</b> JP1 è per IN1, JP2 per IN2. Inserito (ON) = contatto pulito. Tolto (OFF) = segnale esterno da 3,3 a 24 V. Nel dubbio lasciali inseriti tutti e due."),
 t("<b>Mounting.</b> Four 3.2 mm holes for M3 screws, centers 92.70 × 72.70 mm apart. The two holes at the top are connected to GND, the two at the bottom are not: with metal spacers on a metal case the board ground is joined to the case. Use plastic spacers and screws if you do not want that.", "<b>Fissaggio.</b> Quattro fori da 3,2 mm per viti M3, con centri a 92,70 × 72,70 mm. I due fori in alto sono collegati a GND, i due in basso no: con distanziali di metallo su un contenitore metallico la massa della scheda si unisce al contenitore. Se non lo vuoi, usa distanziali e viti di plastica."),
 t("<b>Space.</b> Leave room at the edges for the wires and for the USB plug of the Nano, and some air around the board.", "<b>Spazio.</b> Lascia posto sui bordi per i fili e per la spina USB del Nano, e un po' d'aria intorno alla scheda."),
 t("<b>Nano.</b> Do not fit it yet: first check the voltages, as in the next chapter. When you do, the USB connector faces the top edge and all 30 pins go into the sockets.", "<b>Nano.</b> Non montarlo ancora: prima si controllano le tensioni, come nel capitolo seguente. Quando lo monti, il connettore USB guarda il bordo in alto e tutti i 30 pin entrano negli zoccoli."),
])}
{warn(t("A Nano fitted the wrong way round can be destroyed. Look at the outline printed on the board and at the USB position in the figure in chapter 2.", "Un Nano montato al contrario si può rovinare. Guarda la sagoma stampata sulla scheda e la posizione della USB nella figura del capitolo 2."))}
<h2 id="c4">4. {t("First power-up", "Prima accensione")}</h2>
<p>{t("Do it with nothing else connected to the terminals.", "Si fa senza altro collegato ai morsetti.")}</p>
{ol([
 t("With the Nano <b>not</b> fitted, connect the 9-15 V supply to VIN. Check the polarity: <b>+</b> on the left, <b>-</b> on the right, as printed. If your supply has a current limit, set it to 0.5 A.", "Con il Nano <b>non</b> montato, collega l'alimentatore da 9-15 V a VIN. Controlla la polarità: <b>+</b> a sinistra, <b>-</b> a destra, come stampato. Se l'alimentatore ha il limite di corrente, mettilo a 0,5 A."),
 t("Switch on. LED <b>5V ON</b> lights up.", "Accendi. Si accende il LED <b>5V ON</b>."),
 t("With the multimeter check the POWER headers: about 5 V between 5V and GND, about 3.3 V between 3V3 and GND. If they are not there, switch off and go to chapter 13.", "Con il multimetro controlla i pettini POWER: circa 5 V fra 5V e GND, circa 3,3 V fra 3V3 e GND. Se non ci sono, spegni e vai al capitolo 13."),
 t("Switch off, wait a few seconds and fit the Nano.", "Spegni, aspetta qualche secondo e monta il Nano."),
 t(f"Load the firmware. Connect the Nano USB to the PC, open the sketch <a href='{SKETCH}'>ReadingBoardADC</a> in the Arduino IDE, choose the board <b>Arduino Nano ESP32</b> with pin numbering <b>By Arduino pin (default)</b>, then press Upload. Firmware <b>0.7.0</b> or later is needed.", f"Carica il firmware. Collega la USB del Nano al PC, apri lo sketch <a href='{SKETCH}'>ReadingBoardADC</a> nell'IDE Arduino, scegli la scheda <b>Arduino Nano ESP32</b> con numerazione dei pin <b>By Arduino pin (default)</b> e premi Carica. Serve il firmware <b>0.7.0</b> o successivo."),
 t("Disconnect the USB and switch the supply on. If the board sends nothing, press the reset button of the Nano <b>once</b>: after an upload it may stay in loading mode.", "Stacca la USB e accendi l'alimentatore. Se la scheda non trasmette, premi <b>una volta</b> il tasto reset del Nano: dopo un caricamento può restare in modalità caricamento."),
 t("Connect the PC (chapter 6), choose <b>NanoHam 2.0</b> in nanoHam Console (chapter 7), and only then wire the inputs and the loads (chapter 5).", "Collega il PC (capitolo 6), scegli <b>NanoHam 2.0</b> nella nanoHam Console (capitolo 7) e solo dopo collega ingressi e carichi (capitolo 5)."),
])}
{note(t("<b>If VIN is connected the wrong way round</b> the board does not switch on and is not damaged. The protection also works with the USB connected. Swap the two wires.", "<b>Se colleghi VIN al contrario</b> la scheda non si accende e non si rovina. La protezione vale anche con la USB collegata. Scambia i due fili."))}
{warn(t("<b>A new NanoHam thinks it is a 1.1.</b> Until you choose 2.0 in the Console, relays and DAC do not work and the READ inputs show wrong values.", "<b>Una NanoHam nuova si crede una 1.1.</b> Finché non scegli 2.0 nella Console, relè e DAC non funzionano e gli ingressi READ danno valori sbagliati."))}"""]))
    C.append((t("First power-up", "Prima accensione"), []))

    C.append((t("Connections", "Collegamenti"), [f"""
<p>{t("Every pin has its name printed on the board: always follow the printing. <b>CH</b> is the channel number shown by nanoHam Console.", "Ogni pin ha il suo nome stampato sulla scheda: segui sempre le scritte. <b>CH</b> è il numero del canale che mostra la nanoHam Console.")}</p>
<h3>{t("Supply and fuse: VIN 9-15V, F1", "Alimentazione e fusibile: VIN 9-15V, F1")}</h3>
{use("VIN powers the board and the modules connected to it. Fuse F1 cuts the supply off if there is a short circuit on the board or in a module.", "VIN alimenta la scheda e i moduli collegati. Il fusibile F1 stacca l'alimentazione se c'è un corto sulla scheda o in un modulo.")}
{how("a DC supply, for example 12 V, 1.5 A: + on the left, - on the right.", "un alimentatore in continua, per esempio da 12 V, 1,5 A: + a sinistra, - a destra.")}
{lim("9-15 V. The supply is not isolated. A reversed connection does no damage. Replace F1 only with a 5 × 20 mm, 1.6 A slow fuse.", "9-15 V. L'alimentazione non è isolata. Un collegamento al contrario non fa danni. Sostituisci F1 solo con un fusibile 5 × 20 mm da 1,6 A ritardato.")}
<h3>{t("Four voltage inputs: READ1, READ2, READ3, READ4", "Quattro ingressi di tensione: READ1, READ2, READ3, READ4")}</h3>
{use("they measure <b>how many volts</b> there are, and you see the value from a distance. For example the voltage of a battery, the output of a power supply, a sensor with a 0-5 V output.", "misurano <b>quanti volt</b> ci sono, e il valore lo vedi a distanza. Per esempio la tensione di una batteria, l'uscita di un alimentatore, un sensore con uscita 0-5 V.")}
<figure>{d_reads()}</figure>
{how("+ to the point to measure, - to its negative. Choose the input with the range just above your voltage: a 12 V battery, which can go above 14 V, goes well on READ3 or READ4, a 24 V supply on READ2.", "+ sul punto da misurare, - sul suo negativo. Scegli l'ingresso con il campo appena sopra la tua tensione: una batteria da 12 V, che può superare i 14 V, va bene su READ3 o READ4, un alimentatore da 24 V su READ2.")}
{table([t("Input", "Ingresso"), t("Range", "Campo"), t("Channel", "Canale"), t("Not reliable below", "Non attendibile sotto"), t("Load on the source", "Carico sulla sorgente")], [
 ["READ1", "0-5 V", "CH9", n("0.05 V"), "175 kΩ"], ["READ2", "0-30 V", "CH2", n("0.3 V"), n("1.1 MΩ")],
 ["READ3", "0-15 V", "CH3", n("0.15 V"), "570 kΩ"], ["READ4", "0-15 V", "CH4", n("0.15 V"), "570 kΩ"]], (16, 16, 16, 26, 26))}
{lim("positive DC voltages only, within the range. All the minus terminals are joined together and to the board ground. READ1 starts as the input of an ACS712-30A current sensor: to read a voltage choose it in Controls (chapter 9).", "solo tensioni continue positive, entro il campo. Tutti i morsetti meno sono uniti fra loro e alla massa della scheda. READ1 parte come ingresso di un sensore di corrente ACS712-30A: per leggere una tensione lo scegli in Controlli (capitolo 9).")}""", f"""
<h3 class="first">{t("Module connectors: I2C 1 and I2C 2", "Connettori per i moduli: I2C 1 e I2C 2")}</h3>
{use("they add Optional modules that measure: the DFR1184 precision ADC and the INA260 or INA219 current sensor. They are the same bus, so either connector works for either module.", "aggiungono i moduli Optional che misurano: l'ADC di precisione DFR1184 e il sensore di corrente INA260 o INA219. Sono lo stesso bus, quindi ogni modulo va bene su uno qualsiasi dei due.")}
{lim("SDA and SCL work at 3.3 V: do not connect directly a module that pulls these lines up to 5 V. The firmware reads only the modules listed here; other I²C modules do not appear in the Console.", "SDA e SCL lavorano a 3,3 V: non collegare direttamente un modulo con le resistenze di pull-up verso i 5 V. Il firmware legge solo i moduli indicati qui; altri moduli I²C non compaiono nella Console.")}
<h3>{t("Precision ADC (Optional): up to two DFR1184 modules, four channels", "ADC di precisione (Optional): fino a due moduli DFR1184, quattro canali")}</h3>
{use("it measures voltages from 0 to 10 V when the READ inputs are not precise enough. For example a reference voltage, or a sensor with a 0-10 V output.", "misura tensioni da 0 a 10 V quando gli ingressi READ non sono abbastanza precisi. Per esempio una tensione di riferimento, o un sensore con uscita 0-10 V.")}
<figure>{d_adc()}</figure>
{ul([
 t("Each module has <b>two inputs</b>, 0-10 V, 15 bit. Module A gives CH1 and CH11, module B gives CH12 and CH13. One module alone works: use address 0x48.", "Ogni modulo ha <b>due ingressi</b> 0-10 V a 15 bit. Il modulo A dà CH1 e CH11, il modulo B dà CH12 e CH13. Ne basta anche uno solo: usa l'indirizzo 0x48."),
 t("Supply them from <b>3V3, never from 5V</b>. Pin 5V stays free.", "Alimentali da <b>3V3, mai da 5V</b>. Il pin 5V resta libero."),
 t("On the module set the selector to I²C and the address switches as in the figure, <b>with the power off</b>: it reads them only at power-on.", "Sul modulo metti il selettore su I²C e gli indirizzi come in figura, <b>a scheda spenta</b>: li legge solo all'accensione."),
])}""", f"""
<h3>{t("Current: INA260 (Optional), the recommended module", "Corrente: INA260 (Optional), il modulo consigliato")}</h3>
{use(f"it measures <b>how many amperes</b> a device draws, up to 15 A, and also the voltage of its supply. For example a motor, a battery that charges and discharges, a group of 12 V lamps. It is the <a href='{INA260}'>Adafruit INA260</a> module, code 4226: the measuring resistor is already inside.", f"misura <b>quanti ampere</b> assorbe un apparecchio, fino a 15 A, e anche la tensione del suo alimentatore. Per esempio un motore, una batteria che si carica e si scarica, un gruppo di lampade a 12 V. È il modulo <a href='{INA260}'>Adafruit INA260</a>, codice 4226: la resistenza di misura è già dentro.")}
{d_ina260()}
{how("four wires to I2C 1 or I2C 2, with <b>VCC on 3V3, never on 5V</b>. The current goes in at VIN+ and out at VIN-, towards the load.", "quattro fili su I2C 1 o I2C 2, con <b>VCC a 3V3, mai a 5V</b>. La corrente entra da VIN+ ed esce da VIN-, verso il carico.")}
{ul([t("The minus of the load goes straight back to the minus of the supply, <b>not through NanoHam</b>. A thin wire between that minus and a GND of the board is enough.", "Il meno del carico torna direttamente al meno dell'alimentatore, <b>non attraverso la NanoHam</b>. Fra quel meno e un GND della scheda basta un filo sottile."),
 t("For VIN+, VIN- and the load use wires suited to the current.", "Per VIN+, VIN- e il carico usa fili adatti alla corrente."),
 t("The terminal block and the pins come with the module: they have to be soldered.", "Il morsetto e i pin sono forniti con il modulo: vanno saldati."),
 t("NanoHam finds it by itself, without calibration: CH10 is the current, CH14 the voltage. The Console sets their names and full scale, if you have not changed them.", "La NanoHam lo riconosce da sola, senza calibrazione: CH10 è la corrente, CH14 la tensione. La Console ne imposta nome e fondo scala, se non li hai cambiati."),
 t("With VIN+ and VIN- swapped the current is negative. With a battery the sign tells whether it charges or discharges.", "Con VIN+ e VIN- scambiati la corrente è negativa. Con una batteria il segno dice se si carica o si scarica.")])}
{lim("15 A continuous, 0-36 V DC. It reads in steps of 1.25 mA and 1.25 mV; current error at room temperature up to 0.15% plus 5 mA (chip datasheet). With a motor or a coil as the load, put a diode across it, cathode to the +.", "15 A continui, 0-36 V in continua. Legge a passi di 1,25 mA e 1,25 mV; errore sulla corrente a temperatura ambiente fino a 0,15% più 5 mA (datasheet del chip). Se il carico è un motore o una bobina, metti un diodo in parallelo, con il catodo verso il +.")}
{warn(t("The module is not isolated from the board: never use it on high voltage or on the mains.", "Il modulo non è isolato dalla scheda: non usarlo mai su alta tensione o sulla rete elettrica."))}
<h3>{t("Other current modules: INA219 and ACS712 (Optional)", "Altri moduli di corrente: INA219 e ACS712 (Optional)")}</h3>
{use("they work too, if you already have them. The INA219 is for small loads, for example a fan or a router. The ACS712-30A goes above 15 A but is much less precise.", "vanno bene anche questi, se li hai già. L'INA219 è per i carichi piccoli, per esempio una ventola o un router. L'ACS712-30A va oltre i 15 A, ma è molto meno preciso.")}
{table([t("Module", "Modulo"), t("To the board", "Verso la scheda"), t("On the line to measure", "Sulla linea da misurare"), t("Channel", "Canale")], [
 ["INA219", t("VCC to 3V3, GND to GND, SCL to SCL, SDA to SDA. Address 0x40", "VCC a 3V3, GND a GND, SCL a SCL, SDA a SDA. Indirizzo 0x40"), t("VIN+ to the + of the supply, VIN- to the + of the load, common GND. Max 26 V and 3.2 A, with a 0.1 Ω shunt", "VIN+ al + dell'alimentatore, VIN- al + del carico, GND in comune. Max 26 V e 3,2 A, con shunt da 0,1 Ω"), t("CH10 current, CH14 voltage", "CH10 corrente, CH14 tensione")],
 ["ACS712-30A", t("VCC to POWER 5V, GND to GND, OUT to READ1 +", "VCC a POWER 5V, GND a GND, OUT a READ1 +"), t("IP+ from the supply, IP- to the load. Range ±30 A", "IP+ dall'alimentatore, IP- al carico. Campo ±30 A"), t("CH9 current", "CH9 corrente")]], (15, 30, 36, 19), "dense")}
<p class="small">{t("With the ACS712 fitted, READ1 cannot measure a voltage. INA260 and INA219 have the same address: to connect both, solder jumper A0 of the INA260 (0x41). Then only the INA260 is read.", "Con l'ACS712 montato, READ1 non può misurare una tensione. INA260 e INA219 hanno lo stesso indirizzo: per collegarli insieme salda il ponticello A0 dell'INA260 (0x41). In quel caso si legge solo l'INA260.")}</p>""", f"""
<h3 class="first">{t("Temperature: LM35 T1 and LM35 T2", "Temperatura: LM35 T1 e LM35 T2")}</h3>
{use("two LM35 probes measure the temperature in two points. For example inside a case and on a heatsink, to raise an alarm or to start a fan when it gets too hot.", "due sonde LM35 misurano la temperatura in due punti. Per esempio dentro un contenitore e su un dissipatore, per avere un allarme o far partire una ventola quando scalda troppo.")}
<figure>{d_lm35()}</figure>
{lim("on NanoHam the LM35 reads from 2 to 150 °C, the LM35C up to 110 °C and the LM35D up to 100 °C. The converter of the Nano can add an error of ±5 °C.", "sulla NanoHam l'LM35 legge da 2 a 150 °C, l'LM35C fino a 110 °C e l'LM35D fino a 100 °C. Il convertitore del Nano può aggiungere un errore di ±5 °C.")}
{warn(t("The order on the board is 5V, GND, OUT. The LM35 in the TO-92 package has OUT in the middle: wire it by name, do not plug it in directly.", "L'ordine sulla scheda è 5V, GND, OUT. L'LM35 in contenitore TO-92 ha OUT al centro: collegalo seguendo i nomi, non infilarlo direttamente."))}
<h3>{t("Digital inputs: IN1 and IN2, jumpers JP1 and JP2", "Ingressi digitali: IN1 e IN2, ponticelli JP1 e JP2")}</h3>
{use("they read only <b>on or off</b>, not a voltage, and you see the state from a distance. The Console can also raise an alarm in the state you choose. To know how many volts there are use the READ inputs.", "leggono solo <b>acceso o spento</b>, non una tensione, e lo stato lo vedi a distanza. La Console può anche dare un allarme nello stato che scegli. Per sapere quanti volt ci sono usa gli ingressi READ.")}
{ul([
 t("<b>With the jumper</b> you connect a dry contact: a push button, a limit switch, a door contact, the contact of a relay.", "<b>Con il ponticello</b> ci colleghi un contatto pulito: un pulsante, un finecorsa, il contatto di una porta, quello di un relè."),
 t("<b>Without the jumper</b> they detect whether there is a voltage from 3.3 to 24 V: for example whether a power supply is on, or whether another device is giving an alarm.", "<b>Senza ponticello</b> rilevano se c'è una tensione da 3,3 a 24 V: per esempio se un alimentatore è acceso, o se un altro apparecchio dà un allarme."),
])}
<figure>{d_inputs()}</figure>
{table([t("Jumper", "Ponticello"), t("Between IN and GND", "Fra IN e GND"), t("LED", "LED"), t("In Controls choose", "In Controlli scegli")], [
 [t("Fitted", "Inserito"), t("Dry contact, no polarity, 1.2 mA", "Contatto pulito, senza polarità, 1,2 mA"), t("on with the contact closed", "acceso a contatto chiuso"), t("contact closed (jumper fitted)", "contatto chiuso (ponticello inserito)")],
 [t("Removed", "Tolto"), t("Signal 3.3-24 V, <b>24 V max</b>, + on IN", "Segnale 3,3-24 V, <b>max 24 V</b>, + su IN"), t("always off", "sempre spento"), t("voltage present, 3.3-24 V (jumper removed)", "tensione presente, 3,3-24 V (ponticello tolto)")]], (14, 28, 24, 34))}
<p>{t("JP1 is for IN1, JP2 for IN2: each input has its own choice. The figure shows one mode on IN1 and the other on IN2, but both inputs accept both.", "JP1 è per IN1, JP2 per IN2: ogni ingresso ha la sua scelta. La figura mostra un modo su IN1 e l'altro su IN2, ma tutti e due gli ingressi accettano entrambi.")}</p>
{lim("with the jumper removed the input is high from 2.5 V up and low below 0.8 V; it draws 0.7 mA at 24 V and withstands peaks of 30 V. A 24 V signal with the jumper fitted by mistake does no damage. The input follows the signal in 7-8 ms: it is not for fast pulses.", "con il ponticello tolto l'ingresso è alto da 2,5 V in su e basso sotto 0,8 V; a 24 V assorbe 0,7 mA e sopporta picchi di 30 V. Un segnale a 24 V con il ponticello inserito per errore non fa danni. L'ingresso segue il segnale in 7-8 ms: non è per impulsi veloci.")}""", f"""
<h3 class="first">{t("Relays: RL1 and RL2", "Relè: RL1 e RL2")}</h3>
{use("they switch something on and off from a distance. For example a fan, a 12 V lamp, a 24 V solenoid valve, or the on/off input of another device.", "accendono e spengono qualcosa a distanza. Per esempio una ventola, una lampada a 12 V, un'elettrovalvola a 24 V, o l'ingresso di accensione di un altro apparecchio.")}
<figure>{d_relays()}</figure>
{how("each relay is a switch in series with the load, without polarity. It is open with the board off, closed when the relay is ON and its LED is lit. With a relay, a motor or another coil as the load, put a diode across it, cathode to the +.", "ogni relè è un interruttore in serie al carico, senza polarità. È aperto a scheda spenta, chiuso quando il relè è ON e il suo LED è acceso. Se il carico è un relè, un motore o un'altra bobina, metti un diodo in parallelo, con il catodo verso il +.")}
{lim("30 V DC and 1 A, up to 70 °C (60 °C when only the USB supplies the board). <b>Never mains voltage.</b> For a bigger load let RL1 or RL2 drive the coil of an external relay suited to that load.", "30 V in continua e 1 A, fino a 70 °C (60 °C se alimenta solo la USB). <b>Mai la tensione di rete.</b> Per un carico più grande fai comandare a RL1 o RL2 la bobina di un relè esterno adatto a quel carico.")}
<h3>{t("Analog outputs: DAC A and DAC B", "Uscite analogiche: DAC A e DAC B")}</h3>
{use("they give a <b>voltage that you choose</b>, from 0 to 5 V, to adjust another device from a distance. For example the speed of a fan with a 0-5 V input, the brightness of a lamp, the output of an adjustable power supply. They can also work by themselves, following a measurement (chapter 9).", "danno una <b>tensione che scegli tu</b>, da 0 a 5 V, per regolare a distanza un altro apparecchio. Per esempio la velocità di una ventola con ingresso 0-5 V, la luminosità di una lampada, l'uscita di un alimentatore regolabile. Possono anche lavorare da sole, seguendo una misura (capitolo 9).")}
<figure>{d_dac()}</figure>
{lim("about 4.95 V at the top. They drive inputs, not loads: with 10 kΩ the voltage drops by 1%, with 1 kΩ by 9%.", "circa 4,95 V al massimo. Pilotano ingressi, non carichi: con 10 kΩ la tensione cala dell'1%, con 1 kΩ del 9%.")}
<h3>{t("Logic outputs: OUT1 and OUT2", "Uscite logiche: OUT1 e OUT2")}</h3>
{use("they give an <b>on or off signal</b> at 3.3 V, for things that need very little current. For example a warning LED, an optocoupler, the enable input of a module. To switch a load use the relays.", "danno un <b>segnale acceso o spento</b> a 3,3 V, per cose che vogliono pochissima corrente. Per esempio un LED di avviso, un fotoaccoppiatore, l'ingresso di abilitazione di un modulo. Per accendere un carico usa i relè.")}
<figure>{d_out()}</figure>
{lim("header DIGI OUT 3.3V, 220 Ω in series on each output: about 3.1 V at 1 mA, 2.1 V at 5 mA. A short circuit to GND does no damage (14 mA). <b>Never connect an external voltage</b> to OUT1 or OUT2, not even 5 V.", "pettine DIGI OUT 3.3V, 220 Ω in serie su ogni uscita: circa 3,1 V a 1 mA, 2,1 V a 5 mA. Un corto verso GND non fa danni (14 mA). <b>Non collegare mai una tensione esterna</b> a OUT1 o OUT2, nemmeno 5 V.")}""", f"""
<h3 class="first">{t("Remote reset: RESET 5-24V", "Reset remoto: RESET 5-24V")}</h3>
{use("it switches the board off and restarts it <b>without going there</b>, even if the program of the Nano is stuck or the link is lost. For example with a push button and a 12 V supply at the end of a cable, or with the output of another controller.", "spegne la scheda e la fa ripartire <b>senza andare sul posto</b>, anche se il programma del Nano è bloccato o il collegamento è caduto. Per esempio con un pulsante e un alimentatore da 12 V in fondo a un cavo, o con l'uscita di un altro controllore.")}
<figure>{d_reset()}</figure>
{how("give 5-24 V DC between + and -. An optocoupler switches off the 5 V supply and the board goes off; it stays off as long as the voltage is there. Remove it and the board starts again from the beginning: a short pulse, 0.1 s, is enough to restart it.", "dai 5-24 V in continua fra + e -. Un fotoaccoppiatore spegne l'alimentazione a 5 V e la scheda si spegne; resta spenta finché c'è tensione. Quando la togli, la scheda riparte da zero: per riavviarla basta un impulso breve, da 0,1 s.")}
{lim("the optocoupler is only for this command, and keeps it isolated from the board. It draws 1.9 mA at 5 V and 11.4 mA at 24 V; reversed, it does nothing. While the board is off the relay contacts are open; at the restart relays and outputs are off and a DAC in manual is at 0 V.", "il fotoaccoppiatore serve solo per questo comando, e lo tiene isolato dalla scheda. Assorbe 1,9 mA a 5 V e 11,4 mA a 24 V; al contrario non fa nulla. A scheda spenta i contatti dei relè sono aperti; alla ripartenza relè e uscite sono spenti e un DAC in manuale è a 0 V.")}
{warn(t("If the Nano is also connected to a USB port it stays on, and the remote reset has no effect.", "Se il Nano è collegato anche a una porta USB resta acceso, e il reset remoto non ha effetto."))}
<h3>{t("Power for modules: POWER 5V and POWER 3V3", "Alimentazione per i moduli: POWER 5V e POWER 3V3")}</h3>
{use("they are <b>outputs</b>: they supply the Optional modules, so you do not need another supply. 5V is for the ACS712, 3V3 for the fiber module.", "sono <b>uscite</b>: alimentano i moduli Optional, così non serve un altro alimentatore. 5V è per l'ACS712, 3V3 per il modulo della fibra.")}
{lim("the 5 V line carries up to 1.5 A continuous, board and modules together. The 3.3 V line comes from the 5 V one and is for small modules. Do not connect a supply here.", "la linea a 5 V porta fino a 1,5 A in continuo, scheda e moduli insieme. Quella a 3,3 V viene dai 5 V ed è per piccoli moduli. Non collegarci un alimentatore.")}
<h3>{t("Serial port: UART", "Porta seriale: UART")}</h3>
{use("it carries measurements and commands between the board and the PC, through the fiber module (Optional) or a 3.3 V USB-serial cable. With Wi-Fi alone it stays free. The wiring is in chapter 6.", "porta misure e comandi fra la scheda e il PC, con il modulo della fibra (Optional) o con un cavo USB-seriale a 3,3 V. Con il solo Wi-Fi resta libera. Il collegamento è nel capitolo 6.")}
<h3>{t("USB connector of the Nano", "Connettore USB del Nano")}</h3>
{use("it loads the firmware and accepts typed commands (chapter 12). The Console does not read the measurements from there.", "serve per caricare il firmware e per i comandi scritti (capitolo 12). La Console non legge le misure da lì.")}
{lim("<b>with only the USB connected</b> the Nano supplies the whole board, at about 4.6 V instead of 5 V. If you remove VIN while the USB is connected, about 4 V can remain on the VIN terminals: do not short them.", "<b>con la sola USB collegata</b> il Nano alimenta tutta la scheda, a circa 4,6 V invece di 5 V. Se togli VIN con la USB collegata, sui morsetti VIN possono restare circa 4 V: non metterli in corto.")}""", f"""
<h3 class="first">{t("Test points: TEST ADC", "Test point: TEST ADC")}</h3>
{use("they are for checking with a multimeter what reaches the Nano from the READ inputs. If a reading looks wrong, here you see whether the fault is before or after the Nano. In normal use you leave them free.", "servono per controllare con il multimetro quello che arriva al Nano dagli ingressi READ. Se una lettura sembra sbagliata, qui vedi se il guasto è prima o dopo il Nano. Nell'uso normale restano liberi.")}
{how("multimeter between the pin and GND. The voltage at the input is the one you measure here times the factor.", "multimetro fra il pin e GND. La tensione all'ingresso è quella che misuri qui per il fattore.")}
{table([t("Pin", "Pin"), "A0", "A1", "A2", "A3"], [[t("Input", "Ingresso"), "READ1", "READ2", "READ3", "READ4"], [t("Factor", "Fattore"), n("× 1.75"), "× 11", n("× 5.7"), n("× 5.7")]], (28, 18, 18, 18, 18))}
{lim("only for measuring. Do not connect supplies or signals here.", "solo per misurare. Non collegarci alimentazioni o segnali.")}
<h3>{t("LEDs", "LED")}</h3>
{use("they show the state directly on the board, without the PC. They are handy during wiring: close a contact on IN1 and its LED lights up at once.", "mostrano lo stato direttamente sulla scheda, senza il PC. Sono comodi durante il cablaggio: chiudi un contatto su IN1 e il suo LED si accende subito.")}
{table(["LED", t("On when", "Acceso quando")], [
 ["5V ON", t("the 5 V line is present", "ci sono i 5 V")],
 ["IN1, IN2", t("the contact is closed. Always off with the jumper removed", "il contatto è chiuso. Sempre spento con il ponticello tolto")],
 ["OUT1, OUT2", t("the logic output is ON", "l'uscita logica è ON")],
 ["RL1, RL2", t("the relay is ON, contact closed", "il relè è ON, contatto chiuso")]], (22, 78))}
<h3>{t("Example: a cabinet watched from a distance", "Esempio: un armadio tenuto d'occhio a distanza")}</h3>
{table([t("What you want", "Cosa vuoi"), t("What you connect", "Cosa colleghi"), t("What you set in the Console", "Cosa imposti nella Console")], [
 [t("Know if the 24 V supply is right", "Sapere se i 24 V sono giusti"), t("The supply to READ2", "L'alimentatore a READ2"), t("CH2: Alarm below 22, Alarm above 26", "CH2: Allarme sotto 22, Allarme sopra 26")],
 [t("Know if the door is open", "Sapere se la porta è aperta"), t("A door contact, closed with the door closed, to IN1, JP1 fitted", "Un contatto, chiuso a porta chiusa, a IN1, JP1 inserito"), t("Controls: contact closed. CH7: Alarm if OFF", "Controlli: contatto chiuso. CH7: Allarme se OFF")],
 [t("Cool only when needed", "Raffreddare solo quando serve"), t("An LM35 to T1, a fan with a 0-5 V input to DAC A", "Un LM35 a T1, una ventola con ingresso 0-5 V a DAC A"), t("DAC A: Proportional on CH5, for example 25-45 °C, 0-5 V", "DAC A: Proporzionale su CH5, per esempio 25-45 °C, 0-5 V")],
 [t("Switch a lamp on", "Accendere una lampada"), t("A 12 V lamp and its supply to RL1", "Una lampada a 12 V e il suo alimentatore a RL1"), t("Controls: RL1 ON", "Controlli: RL1 ON")],
 [t("Restart the board from the office", "Riavviare la scheda dall'ufficio"), t("A button and a 12 V supply to RESET", "Un pulsante e un alimentatore da 12 V a RESET"), t("Nothing", "Niente")],
], (28, 36, 36), "dense")}"""]))

    C.append((t("Connecting the PC", "Collegare il PC"), [f"""
<table class="cmp"><thead><tr><th></th><th>{t("Optical fiber", "Fibra ottica")}</th><th>Wi-Fi</th><th>{t("3.3 V USB-serial cable", "Cavo USB-seriale a 3,3 V")}</th></tr></thead><tbody>
<tr><td>{t("Good for", "Adatto a")}</td><td>{t("near electrical noise and high voltage", "vicino a disturbi elettrici e alta tensione")}</td><td>{t("PC in another room", "PC in un'altra stanza")}</td><td>{t("bench, first setup", "banco, prima configurazione")}</td></tr>
<tr><td>{t("Isolation", "Isolamento")}</td><td>{t("yes, no metal between board and PC", "sì, niente metallo fra scheda e PC")}</td><td>{t("yes", "sì")}</td><td>{t("no, common ground", "no, massa in comune")}</td></tr>
<tr><td>{t("Needs", "Serve")}</td><td>{t("two TEL0153, fiber, USB-serial cable", "due TEL0153, fibra, cavo USB-seriale")}</td><td>{t("2.4 GHz network", "rete a 2,4 GHz")}</td><td>{t("only the cable", "solo il cavo")}</td></tr></tbody></table>
<h3>{t("Optical fiber", "Fibra ottica")}</h3>
<figure>{d_fiber()}</figure>
{ul([
 t("Supply the module from POWER <b>3V3</b>, not from 5V: the pins of the Nano do not accept 5 V.", "Alimenta il modulo da POWER <b>3V3</b>, non da 5V: i pin del Nano non reggono i 5 V."),
 t("Board TX goes to RX of the module, board RX to TX of the module. The two fibers are crossed too: TX of one module to RX of the other.", "TX della scheda va su RX del modulo, RX della scheda su TX del modulo. Anche le due fibre si incrociano: TX di un modulo su RX dell'altro."),
 t("Use an SC duplex, single-mode 9/125 patch cord, for example OS2. The modules are rated for up to 10 km.", "Usa una bretella SC duplex, monomodale 9/125, per esempio OS2. I moduli sono dati per 10 km al massimo."),
 t("On the PC side a second TEL0153 and a USB-serial cable <b>set to 3.3 V</b>, for example the Waveshare USB TO TTL (D).", "Dal lato PC servono un secondo TEL0153 e un cavo USB-seriale <b>impostato a 3,3 V</b>, per esempio il Waveshare USB TO TTL (D)."),
 t("Do not look into the end of a fiber or of a module that is on.", "Non guardare dentro una fibra o un modulo acceso."),
])}
<h3>{t("USB-serial cable without fiber", "Cavo USB-seriale senza fibra")}</h3>
{table([t("Cable", "Cavo"), "NanoHam", ""], [
 ["GND", "GND", t("on a POWER header", "su un pettine POWER")],
 ["TXD", "UART RX", t("crossed", "incrociato")], ["RXD", "UART TX", t("crossed", "incrociato")],
 ["VCC", t("not connected", "non collegato"), t("the board has its own supply", "la scheda ha la sua alimentazione")]], (22, 30, 48))}
<p class="small">{t("Selector of the cable on 3V3, and the TEL0153 disconnected: two devices on the same pins do not work. For nanoHam Console it is the same as the fiber, and the state is LINK OPTICAL.", "Selettore del cavo su 3V3, e TEL0153 staccato: due dispositivi sugli stessi pin non funzionano. Per la nanoHam Console è uguale alla fibra, e lo stato è LINK OPTICAL.")}</p>
{note(t("The USB connector of the Nano is for loading the firmware and for typed commands. The Console does not read the measurements from there.", "Il connettore USB del Nano serve per caricare il firmware e per i comandi scritti. La Console non legge le misure da lì."))}"""]))

    C.append((t("nanoHam Console: board and link", "nanoHam Console: scheda e collegamento"), [f"""
<p>{t(f"Download the installer, version 0.7.0 or later, from the <a href='{RELEASES}'>nanoHam releases page</a>. Windows may say it protected the PC, because the program is not signed: press More info, then Run anyway. The language is at the bottom left.",
 f"Scarica l'installazione, versione 0.7.0 o successiva, dalla <a href='{RELEASES}'>pagina delle versioni di nanoHam</a>. Windows può dire che ha protetto il PC, perché il programma non è firmato: premi Ulteriori informazioni, poi Esegui comunque. La lingua si sceglie in basso a sinistra.")}</p>
<h3>{t("With the fiber or the USB-serial cable", "Con la fibra o il cavo USB-seriale")}</h3>
{ol([
 t("Open the Console. It looks for the cable by itself and after a few seconds the state on the left is <b>LINK OPTICAL</b>. If not: <b>Settings</b>, choose the <b>COM port</b>, press <b>Connect</b>.", "Apri la Console. Cerca da sola il cavo e dopo qualche secondo a sinistra lo stato è <b>LINK OPTICAL</b>. Se no: <b>Configurazione</b>, scegli la <b>Porta COM</b>, premi <b>Connetti</b>."),
 t("In <b>Settings</b>, under <b>Board</b>, click <b>NanoHam 2.0</b>. The green tick with the firmware version means that the board has accepted it. It stays saved in the board.", "In <b>Configurazione</b>, sotto <b>Scheda</b>, clicca <b>NanoHam 2.0</b>. La spunta verde con la versione del firmware dice che la scheda l'ha accettato. Resta salvato nella scheda."),
 t("Under <b>Link</b> leave <b>Optical fiber</b>.", "Sotto <b>Collegamento</b> lascia <b>Fibra ottica</b>."),
])}
{img("board", 165)}
<h3>{t("Wi-Fi, set from the fiber or from the cable", "Wi-Fi, impostato dalla fibra o dal cavo")}</h3>
{ol([
 t("Under <b>Link</b> click <b>Fiber and Wi-Fi</b>, then <b>Find networks</b>: the list shows what the NanoHam receives. Choose yours, 2.4 GHz only.", "Sotto <b>Collegamento</b> clicca <b>Fibra e Wi-Fi</b>, poi <b>Cerca reti</b>: l'elenco mostra quello che riceve la NanoHam. Scegli la tua, solo a 2,4 GHz."),
 t("Type the <b>Password</b> and a <b>Network name</b>, for example nanoham-lab. Press <b>Save and send to the NanoHam</b>.", "Scrivi la <b>Password</b> e un <b>Nome in rete</b>, per esempio nanoham-lab. Premi <b>Salva e manda alla NanoHam</b>."),
 t("After about ten seconds the state is <b>LINK OPTICAL + Wi-Fi</b>. To remain on Wi-Fi only, click <b>Wi-Fi</b>, save again and confirm: the state becomes <b>LINK Wi-Fi</b> and the cable can go.", "Dopo una decina di secondi lo stato è <b>LINK OPTICAL + Wi-Fi</b>. Per restare solo in Wi-Fi clicca <b>Wi-Fi</b>, salva di nuovo e conferma: lo stato diventa <b>LINK Wi-Fi</b> e il cavo si può togliere."),
])}
<h3>{t("What each page is for", "A cosa serve ogni pagina")}</h3>
{table([t("Page", "Pagina"), t("What it is for", "A cosa serve"), t("Chapter", "Capitolo")], [
 [t("Measurements", "Misure"), t("see all the values now, and which ones are in alarm", "vedere tutti i valori adesso, e quali sono in allarme"), "8"],
 [t("Controls", "Controlli"), t("switch relays and outputs, adjust the DAC, choose how the inputs work", "comandare relè e uscite, regolare i DAC, scegliere come lavorano gli ingressi"), "9"],
 [t("Charts", "Grafici"), t("see how the values have moved in the last hour", "vedere come si sono mossi i valori nell'ultima ora"), "11"],
 [t("Settings", "Configurazione"), t("board, link, names, units, alarm thresholds", "scheda, collegamento, nomi, unità, soglie di allarme"), "7, 8, 11"],
 [t("Calibration", "Calibrazione"), t("make the readings match your multimeter", "far coincidere le letture con il tuo multimetro"), "10"],
 ["Log", t("save the values to a file, day after day", "salvare i valori in un file, giorno dopo giorno"), "11"],
 [t("Analysis", "Analisi"), t("read the saved files again and find what has changed", "rileggere i file salvati e trovare cosa è cambiato"), "11"],
], (22, 62, 16), "dense")}""", f"""
{img("wifi", 150, t("Fiber and Wi-Fi, with the networks found by the NanoHam.", "Fibra e Wi-Fi, con le reti trovate dalla NanoHam."))}
<h3>{t("Wi-Fi without fiber and without cable: from the Nano USB", "Wi-Fi senza fibra e senza cavo: dalla USB del Nano")}</h3>
{ol([
 t("Connect the Nano USB and open the serial monitor of the Arduino IDE: 115200 baud, line ending New Line.", "Collega la USB del Nano e apri il monitor seriale dell'IDE Arduino: 115200 baud, fine riga «A capo (NL)»."),
 t("Send these lines one at a time, with your own data:", "Manda queste righe una alla volta, con i tuoi dati:") + "<pre>HW,20\nWIFI SSID " + t("my-network", "mia-rete") + "\nWIFI PASS " + t("my-password", "mia-password") + "\nWIFI NAME nanoham-lab\nWIFI MODE WIFI\nWIFI</pre>" + t("The last one shows the state: after a few seconds it must say OK and the IP address.", "L'ultima mostra lo stato: dopo qualche secondo deve dire OK e l'indirizzo IP."),
 t("Close the monitor and unplug the USB. If the board no longer transmits, press the Nano reset button once.", "Chiudi il monitor e stacca la USB. Se la scheda non trasmette più, premi una volta il tasto reset del Nano."),
 t("In the Console, <b>Settings</b>: choose <b>NanoHam 2.0</b> and <b>Wi-Fi</b>, type the same network and the same network name, leave the password empty, press <b>Save and send to the NanoHam</b>.", "Nella Console, <b>Configurazione</b>: scegli <b>NanoHam 2.0</b> e <b>Wi-Fi</b>, scrivi la stessa rete e lo stesso nome in rete, lascia vuota la password, premi <b>Salva e manda alla NanoHam</b>."),
])}
<h3>{t("State of the link", "Stato del collegamento")}</h3>
{table([t("State", "Stato"), t("Meaning", "Significato")], [
 ["LINK OPTICAL", t("data from the fiber or from the USB-serial cable", "dati dalla fibra o dal cavo USB-seriale")],
 ["LINK OPTICAL + Wi-Fi", t("as above, and the board is on the Wi-Fi network too: another PC can read it", "come sopra, e la scheda è anche nella rete Wi-Fi: la può leggere un altro PC")],
 ["LINK Wi-Fi", t("data from the network, one PC at a time", "dati dalla rete, un PC alla volta")],
 ["NO DATA", t("port open, but nothing for more than 1 s", "porta aperta, ma niente da più di 1 s")],
 [t("ERROR", "ERRORE"), t("COM port in use or missing, or board not reachable on the network", "porta COM occupata o assente, o scheda non raggiungibile in rete")],
 [t("NO PORT", "NO PORTA"), t("no port or address chosen", "nessuna porta o indirizzo scelto")],
], (30, 70))}
<p class="small">{t("If the PC does not find nanoham-lab.local, type the IP address of the board in IP address (optional). With several NanoHams give each one a different network name.", "Se il PC non trova nanoham-lab.local, scrivi l'indirizzo IP della scheda in Indirizzo IP (facoltativo). Con più NanoHam dai a ognuna un nome in rete diverso.")}</p>"""]))

    C.append((t("Measurements and channels", "Misure e canali"), [f"""
{img("measures", 176, t("The Measurements page, with example values.", "La pagina Misure, con valori d'esempio."))}
{table(["CH", t("Starting name", "Nome iniziale"), t("Comes from", "Arriva da")], [
 ["1", "ADC 1", t("precision ADC module A, AIN1, 0-10 V", "ADC di precisione, modulo A, AIN1, 0-10 V")],
 ["2, 3, 4", "READ2, READ3, READ4", "READ2, READ3, READ4"],
 ["5, 6", "T box, T heatsink", "LM35 T1, LM35 T2"],
 ["7, 8", "In 1, In 2", "IN1, IN2"],
 ["9", "I A0 (ACS712)", t("READ1, as a current or as a voltage", "READ1, come corrente o come tensione")],
 ["10, 14", "I INA219, V INA219", t("current and voltage. With an INA260 they become I INA260, V INA260", "corrente e tensione. Con un INA260 diventano I INA260, V INA260")],
 ["11", "ADC A · AIN2", t("precision ADC module A, AIN2", "ADC di precisione, modulo A, AIN2")],
 ["12, 13", "ADC B · AIN1, AIN2", t("precision ADC module B. Off at the start: tick Active", "ADC di precisione, modulo B. All'inizio spenti: spunta Attivo")],
 ["25, 26", "DAC A, DAC B", t("voltage set on the output, not measured", "tensione impostata sull'uscita, non misurata")],
], (11, 30, 59), "dense")}
<p>{t("The names are only a starting point. In <b>Settings</b>, table <b>Channels</b>, you change name, unit, full scale, decimals and alarm thresholds, then press <b>Save</b>. Shown value = received value × <b>Ratio</b> + <b>Offset</b>. Example: with an external 1:10 divider in front of READ2, set Ratio 10.",
 "I nomi sono solo una partenza. In <b>Configurazione</b>, tabella <b>Canali</b>, cambi nome, unità, fondo scala, decimali e soglie di allarme, poi premi <b>Salva</b>. Valore mostrato = valore ricevuto × <b>Rapporto</b> + <b>Offset</b>. Esempio: con un partitore esterno 1:10 davanti a READ2, metti Rapporto 10.")}</p>
<p>{t("Remove the tick on <b>Active</b> for what you have not connected. Otherwise the channels of missing modules go into the NO DATA alarm, and a READ input or an LM35 left open shows a meaningless value.",
 "Togli la spunta <b>Attivo</b> a quello che non hai collegato. Se no i canali dei moduli assenti vanno in allarme NO DATA, e un READ o un LM35 lasciato aperto mostra un valore senza senso.")}</p>
<p>{t("Alarms, charts, CSV log and analysis are in chapter 11.", "Allarmi, grafici, log CSV e analisi sono nel capitolo 11.")}</p>"""]))

    C.append((t("Controls: inputs, outputs, relays, DAC", "Controlli: ingressi, uscite, relè, DAC"), [f"""
<h3 class="first">{t("Inputs", "Ingressi")}</h3>
{img("inputs", 168)}
<p>{t("For IN1 and IN2 choose the line that matches the jumper: ON then always means active. For READ1 choose <b>current</b> with an ACS712-30A, or <b>voltage, 0-5 V</b>. The choices are saved in the board.", "Per IN1 e IN2 scegli la riga che corrisponde al ponticello: così ON vuol dire sempre attivo. Per READ1 scegli <b>corrente</b> con un ACS712-30A, oppure <b>tensione, 0-5 V</b>. Le scelte si salvano nella scheda.")}</p>
<h3>{t("Outputs and relays", "Uscite e relè")}</h3>
{img("outputs", 172)}
<p>{t("ON and OFF switch the output. The state is the one confirmed by the board; a <b>?</b> means that no confirmation came. You can change names and texts in Settings, Outputs.", "ON e OFF comandano l'uscita. Lo stato è quello confermato dalla scheda; un <b>?</b> vuol dire che la conferma non è arrivata. Nomi e testi si cambiano in Configurazione, Uscite.")}</p>
<h3>{t("DAC outputs", "Uscite DAC")}</h3>
{img("dac", 178)}
{table([t("Mode", "Modo"), t("What the output does", "Cosa fa l'uscita")], [
 [t("Manual", "Manuale"), t("stays at the voltage you set, 0 to 5 V. To adjust something by hand", "resta alla tensione che imposti, da 0 a 5 V. Per regolare qualcosa a mano")],
 [t("Proportional", "Proporzionale"), t("follows a channel. For example a fan that speeds up with the temperature. Figure, DAC A: from 0 to 10 V on CH1 it goes from 0 to 5 V, and stops at the two ends", "segue un canale. Per esempio una ventola che accelera con la temperatura. In figura, DAC A: da 0 a 10 V su CH1 va da 0 a 5 V, e si ferma ai due estremi")],
 [t("Threshold", "Soglia"), t("has two values. For example a fan that starts only above a temperature. Figure, DAC B: 5 V when CH6 goes above 42 °C, back to 0 V when it comes down to 39 °C (42 minus the hysteresis, 3)", "ha due valori. Per esempio una ventola che parte solo sopra una temperatura. In figura, DAC B: 5 V quando CH6 supera 42 °C, di nuovo 0 V quando scende a 39 °C (42 meno l'isteresi, 3)")],
], (18, 82))}
<p>{t("Press <b>Apply</b> to send the setting. <b>Set to 0 V</b> goes back to manual at 0 V.", "Premi <b>Applica</b> per mandare l'impostazione. <b>Metti a 0 V</b> torna in manuale a 0 V.")}</p>""", f"""
<h3 class="first">{t("What happens when something changes", "Cosa succede quando cambia qualcosa")}</h3>
{table([t("Event", "Evento"), t("Relays, OUT1, OUT2", "Relè, OUT1, OUT2"), t("DAC in manual", "DAC in manuale"), t("DAC in proportional or threshold", "DAC in proporzionale o soglia")], [
 [t("Board switched on or restarted", "Scheda accesa o riavviata"), t("off", "spenti"), "0 V", t("the mode resumes by itself", "il modo riprende da solo")],
 [t("PC link lost, Console closed", "Collegamento perso, Console chiusa"), t("stay as they are", "restano come sono"), t("stays as it is", "resta com'è"), t("goes on working", "continua a lavorare")],
 [t("Followed channel missing for 1 s", "Canale seguito assente da 1 s"), t("no change", "non cambiano"), t("no change", "non cambia"), t("goes to 0 V", "va a 0 V")],
 [t("Board type changed to 1.1", "Tipo di scheda cambiato in 1.1"), t("relays off, OUT unchanged", "relè spenti, OUT invariate"), "0 V", "0 V"],
], (30, 21, 19, 30))}
{warn(t("The automatic DAC modes run in the board, without the PC: at the next power-up they start again. If this is dangerous for what you have connected, press Set to 0 V before switching off.", "I modi automatici del DAC girano nella scheda, senza il PC: alla prossima accensione ripartono. Se per quello che hai collegato è un pericolo, premi Metti a 0 V prima di spegnere."))}
<h2 id="c10">10. {t("Calibration with a multimeter", "Calibrazione con il multimetro")}</h2>
<p>{t("Calibration corrects the tolerance of resistors, converter and DAC. Before it the error, calculated, can reach 1% plus 0.09 V on READ1, 2.3% plus 0.55 V on READ2, 2% plus 0.29 V on READ3 and READ4, and about 5% on the DAC outputs. You need a good multimeter, called Fluke in the Console, and for the inputs an adjustable supply. Let the board warm up first. Page <b>Calibration</b>.",
 "La calibrazione corregge la tolleranza di resistenze, convertitore e DAC. Prima, l'errore calcolato può arrivare all'1% più 0,09 V su READ1, al 2,3% più 0,55 V su READ2, al 2% più 0,29 V su READ3 e READ4, e a circa il 5% sulle uscite DAC. Servono un buon multimetro, che la Console chiama Fluke, e per gli ingressi un alimentatore regolabile. Prima lascia scaldare la scheda. Pagina <b>Calibrazione</b>.")}</p>
<h3>{t("Inputs", "Ingressi")}</h3>
{ol([
 t("Choose the channel on the left.", "Scegli il canale a sinistra."),
 t("Connect the adjustable supply to the input, with the multimeter in parallel, at the board terminals.", "Collega l'alimentatore regolabile all'ingresso, con il multimetro in parallelo, sui morsetti della scheda."),
 t("Set the first voltage and wait for <b>STEADY</b>.", "Imposta la prima tensione e aspetta <b>STABILE</b>."),
 t("Type what the multimeter shows and press <b>Add point</b>.", "Scrivi quello che segna il multimetro e premi <b>Aggiungi punto</b>."),
 t("Repeat with the other voltages: at least 2 points, better 3, up to 5.", "Ripeti con le altre tensioni: almeno 2 punti, meglio 3, fino a 5."),
 t("Look at the last column: it is the error that remains. If one point is far worse than the others, it was read badly: remove it and repeat it. Then press <b>Save in the NanoHam</b>.", "Guarda l'ultima colonna: è l'errore che resta. Se un punto è molto peggiore degli altri è stato letto male: toglilo e rifallo. Poi premi <b>Salva nella NanoHam</b>."),
])}
{table([t("Channel", "Canale"), t("Suggested voltages", "Tensioni consigliate"), t("Maximum", "Massimo")], [
 [t("READ1 (only if read as a voltage)", "READ1 (solo se letto in tensione)"), n("0.5 · 2.5 · 4.5 V"), "5 V"], ["READ2", n("2.4 · 12 · 21.6 V"), "30 V"],
 ["READ3, READ4", n("1.5 · 7.5 · 13.5 V"), "15 V"], [t("CH1, precision ADC, AIN1", "CH1, ADC di precisione, AIN1"), "1 · 5 · 9 V", "10 V"]], (44, 34, 22))}
<p class="small">{t("CH11, CH12 and CH13 have no calibration page: correct them, if needed, with Ratio and Offset of the channel.", "CH11, CH12 e CH13 non hanno la calibrazione: se serve si correggono con Rapporto e Offset del canale.")}</p>""", f"""
{img("cal-read", 178, t("Calibration of READ2, with example values.", "Calibrazione di READ2, con valori d'esempio."))}
<h3>{t("DAC outputs", "Uscite DAC")}</h3>
{ol([
 t("<b>Disconnect the device</b> from the output: the voltages change during the calibration.", "<b>Scollega l'apparato</b> dall'uscita: durante la calibrazione le tensioni cambiano."),
 t("Put the multimeter between DAC A (or DAC B) and GND.", "Metti il multimetro fra DAC A (o DAC B) e GND."),
 t("Press a voltage, for example 0.5 V, type what the multimeter shows and press <b>Add point</b>. Repeat with 2.5 V and 4.5 V.", "Premi una tensione, per esempio 0,5 V, scrivi quello che segna il multimetro e premi <b>Aggiungi punto</b>. Ripeti con 2,5 V e 4,5 V."),
 t("Press <b>Save in the NanoHam</b>. The output goes back to 0 V, in manual: set the proportional or threshold mode again if you used it.", "Premi <b>Salva nella NanoHam</b>. L'uscita torna a 0 V, in manuale: se usavi il modo proporzionale o a soglia, impostalo di nuovo."),
])}
{img("cal-dac", 118, t("Calibration of DAC A, with example values.", "Calibrazione di DAC A, con valori d'esempio."))}
{note(t("The calibration is saved in the Nano, not in the PC. If you replace the Nano, choose the board type and calibrate again. <b>Remove calibration</b> goes back to the nominal values.", "La calibrazione si salva nel Nano, non nel PC. Se cambi il Nano, scegli di nuovo il tipo di scheda e rifai la calibrazione. <b>Togli la calibrazione</b> torna ai valori nominali."))}"""]))
    C.append((t("Calibration with a multimeter", "Calibrazione con il multimetro"), []))

    C.append((t("Alarms, charts, log and analysis", "Allarmi, grafici, log e analisi"), [f"""
<h3 class="first">{t("Alarms", "Allarmi")}</h3>
{img("alarm", 178, t("CH6 above its threshold, set to 40 °C for this example.", "CH6 sopra la soglia, messa a 40 °C per questo esempio."))}
<p>{t("They warn you when a value is outside the limits you chose, for example a temperature that is too high or a door that opens. They are set for each channel in <b>Settings</b>, table <b>Channels</b>. A channel is in alarm when:", "Ti avvisano quando un valore esce dai limiti che hai scelto, per esempio una temperatura troppo alta o una porta che si apre. Si impostano canale per canale in <b>Configurazione</b>, tabella <b>Canali</b>. Un canale è in allarme quando:")}</p>
{ul([
 t("the value is below <b>Alarm below</b> or above <b>Alarm above</b>. An empty box means no threshold;", "il valore è sotto <b>Allarme sotto</b> o sopra <b>Allarme sopra</b>. Casella vuota vuol dire nessuna soglia;"),
 t("a logic channel is in the state chosen in <b>Alarm if</b>;", "un canale logico è nello stato scelto in <b>Allarme se</b>;"),
 t("no data comes for more than 1 s and <b>NO DATA alarm</b> is ticked.", "non arrivano dati da più di 1 s e c'è la spunta su <b>Allarme NO DATA</b>."),
])}
<p>{t("The tile turns pink with a red border, the PC beeps and the title of the window starts with ALARM. With <b>Alarm window</b> ticked, a window also opens on top of the others. After the start and after Connect the alarms stay silent until the link has been up for 5 s.",
 "Il riquadro diventa rosa con il bordo rosso, il PC suona e il titolo della finestra comincia con ALLARME. Con la spunta su <b>Finestra di allarme</b> si apre anche una finestra davanti alle altre. All'avvio e dopo Connetti gli allarmi tacciono finché il collegamento non è attivo da 5 s.")}</p>
{warn(t("The alarms are in the PC, not in the board: with the Console closed nobody warns you.", "Gli allarmi sono nel PC, non nella scheda: a Console chiusa non avvisa nessuno."))}
<h3>{t("Charts", "Grafici")}</h3>
{img("charts", 178, t("The Charts page, with example values.", "La pagina Grafici, con valori d'esempio."))}
<p>{t("They show the last 1, 5, 15, 30 or 60 minutes, with UTC times. The buttons on each chart choose the type; <b>⚙ Settings</b> takes you to its title, height and channels. The history is kept only while the Console is open: to keep the data use the log.",
 "Mostrano gli ultimi 1, 5, 15, 30 o 60 minuti, con gli orari in UTC. I pulsanti su ogni grafico scelgono il tipo; <b>⚙ Impostazioni</b> porta a titolo, altezza e canali. La storia resta solo finché la Console è aperta: per conservare i dati usa il log.")}</p>
{table([t("Type", "Tipo"), t("Good for", "Adatto a")], [
 [t("Lines", "Linee"), t("voltages and currents", "tensioni e correnti")],
 [t("Steps", "Gradini"), t("states and values that change in jumps", "stati e valori che cambiano a scatti")],
 [t("Points", "Punti"), t("seeing each measurement", "vedere ogni singola misura")],
 [t("Area", "Area"), t("temperatures", "temperature")],
 [t("Bars", "Barre"), t("averages: 40 columns over the whole time shown", "medie: 40 colonne su tutto il tempo mostrato")],
], (18, 82), "dense")}""", f"""
<h3 class="first">{t("Log on file", "Log su file")}</h3>
<p>{t("It saves the values to a file, to know what happened when you were not there.", "Salva i valori in un file, per sapere cosa è successo quando non c'eri.")}</p>
{img("log", 165)}
{ul([
 t("Page <b>Log</b>: tick <b>Log</b>, choose the folder and how often to write a row, from 0.1 to 3600 s, then <b>Save</b>. It goes on with the window minimised, not with the Console closed.", "Pagina <b>Log</b>: spunta <b>Registra</b>, scegli la cartella e ogni quanto scrivere una riga, da 0,1 a 3600 s, poi <b>Salva</b>. Continua con la finestra ridotta a icona, non a Console chiusa."),
 t("One CSV file per day, in UTC, for example <code>nanoham_Lab_20261224.csv</code>. If you do not change it, the folder is <code>Documents\\NanoHam log</code>.", "Un file CSV al giorno, in UTC, per esempio <code>nanoham_Lab_20261224.csv</code>. Se non la cambi, la cartella è <code>Documenti\\NanoHam log</code>."),
 t("Columns separated by a semicolon: date and time, one for each active channel, and last <b>Allarmi</b> with the alarms of that moment. Decimals have a point; a channel without data leaves the cell empty.", "Colonne separate da punto e virgola: data e ora, una per ogni canale attivo, e per ultima <b>Allarmi</b> con gli allarmi di quel momento. I decimali hanno il punto; un canale senza dati lascia la cella vuota."),
])}
<h3>{t("Analysis of the logs", "Analisi dei log")}</h3>
{img("analysis", 178, t("The Analysis page: chart, table and summary of three days, zoomed on the last one. Example values.", "La pagina Analisi: grafico, tabella e riassunto di tre giorni, con lo zoom sull'ultimo. Valori d'esempio."))}
{ul([
 t("<b>Open CSV files…</b> takes one or more files, also of different days; <b>All logs in a folder</b> takes them all.", "<b>Apri file CSV…</b> prende uno o più file, anche di giorni diversi; <b>Tutti i log della cartella</b> li prende tutti."),
 t("Choose the channel, or click its row in the table. Drag on the chart to zoom, double click to go back.", "Scegli il canale, o clicca la sua riga nella tabella. Trascina sul grafico per ingrandire, doppio clic per tornare indietro."),
 t("The table gives minimum, maximum, mean, standard deviation, trend per day, sudden jumps and time without data.", "La tabella dà minimo, massimo, media, deviazione standard, tendenza al giorno, salti improvvisi e tempo senza dati."),
 t("The text on the right sums up the period and points out what is unusual. <b>Export summary…</b> saves it to a file. All the work is done on the PC, without internet.", "Il testo a destra riassume il periodo e segnala le cose insolite. <b>Esporta riassunto…</b> lo salva in un file. Tutto il lavoro si fa sul PC, senza internet."),
])}
<h3>{t("Name and serial number", "Nome e numero di serie")}</h3>
<p>{t("In <b>Settings</b> give the NanoHam a <b>name</b>, for example Lab: it is saved in the board, so every PC shows it. The <b>factory code</b>, S/N in the left column, comes from the Nano and is the serial number: it changes only if you replace the Nano.",
 "In <b>Configurazione</b> dai un <b>nome</b> alla NanoHam, per esempio Lab: si salva nella scheda, così lo mostra ogni PC. Il <b>codice di fabbrica</b>, S/N nella colonna a sinistra, viene dal Nano ed è il numero di serie: cambia solo se sostituisci il Nano.")}</p>
<h3>{t("Where the data are", "Dove sono i dati")}</h3>
<p>{t("The settings of the program are in <code>%APPDATA%\\nanoHamConsole</code>, the logs in the folder you chose. Updating or uninstalling the program touches neither. Board type, Wi-Fi, name, DAC modes and calibration are in the board.",
 "Le impostazioni del programma sono in <code>%APPDATA%\\nanoHamConsole</code>, i log nella cartella scelta. Aggiornare o disinstallare il programma non li tocca. Tipo di scheda, Wi-Fi, nome, modi del DAC e calibrazione sono nella scheda.")}</p>"""]))

    C.append((t("Commands from the Nano USB", "Comandi dalla USB del Nano"), [f"""
<p>{t("Serial monitor of the Arduino IDE, 115200 baud, line ending New Line. In normal use you do not need them.", "Monitor seriale dell'IDE Arduino, 115200 baud, fine riga «A capo (NL)». Nell'uso normale non servono.")}</p>
{table([t("Command", "Comando"), t("What it does", "Cosa fa")], [
 ["<code>HW</code>, &nbsp;<code>HW,20</code>", t("shows the board type and the settings; chooses the 2.0", "mostra il tipo di scheda e le impostazioni; sceglie la 2.0")],
 ["<code>OUT 1 1</code>, &nbsp;<code>OUT 3 0</code>", t("switches an output on or off: 1 = OUT1, 2 = OUT2, 3 = RL1, 4 = RL2", "accende o spegne un'uscita: 1 = OUT1, 2 = OUT2, 3 = RL1, 4 = RL2")],
 ["<code>DACA,MAN,2.5</code>", t("puts DAC A at 2.5 V; DACB for the other output", "mette DAC A a 2,5 V; DACB per l'altra uscita")],
 ["<code>WIFI</code>, &nbsp;<code>WIFI SCAN</code>", t("shows the Wi-Fi state; looks for networks", "mostra lo stato del Wi-Fi; cerca le reti")],
 ["<code>WIFI MODE BOTH</code>", t("fiber and Wi-Fi; FIBER or WIFI for one only", "fibra e Wi-Fi; FIBER o WIFI per uno solo")],
 ["<code>LABEL Lab</code>", t("gives the board a name", "dà un nome alla scheda")],
], (34, 66), "dense")}
<h2 id="c13">13. {t("Troubleshooting", "Problemi comuni")}</h2>
{table([t("What you see", "Cosa vedi"), t("What to do", "Cosa fare")], [
 [t("5V ON does not light", "5V ON non si accende"), t("Check polarity and voltage at VIN, then fuse F1. Remove any voltage from RESET. If the fuse blows again, disconnect the modules and look for a short circuit", "Controlla polarità e tensione su VIN, poi il fusibile F1. Togli l'eventuale tensione da RESET. Se il fusibile salta di nuovo, scollega i moduli e cerca un corto")],
 [t("NO DATA with the fiber", "NO DATA in fibra"), t("Is the board on? Swap the two fibers at one end only. Check TX and RX, 3.3 V on the modules, and press the Nano reset button once", "La scheda è accesa? Scambia le due fibre da un lato solo. Controlla TX e RX, i 3,3 V sui moduli, e premi una volta il reset del Nano")],
 [t("ERROR on the COM port", "ERRORE sulla porta COM"), t("Another program is using it: close the serial monitor or a second copy of the Console", "La usa un altro programma: chiudi il monitor seriale o un'altra copia della Console")],
 [t("Not found over Wi-Fi", "Non si trova in Wi-Fi"), t("The network must be 2.4 GHz. Check the password, then type the IP address in Settings", "La rete deve essere a 2,4 GHz. Controlla la password, poi scrivi l'indirizzo IP in Configurazione")],
 [t("No relays or DAC in the Console, or READ values wrong by a lot", "Nella Console mancano relè e DAC, o i READ sono molto sbagliati"), t("The board type is still 1.1: Settings, Board, NanoHam 2.0. If the Console asks for firmware 0.7.0, load it", "Il tipo di scheda è ancora 1.1: Configurazione, Scheda, NanoHam 2.0. Se la Console chiede il firmware 0.7.0, caricalo")],
 [t("The DAC (0x60) does not answer", "Il DAC (0x60) non risponde"), t("Disconnect the modules from I2C 1 and I2C 2: a badly wired module blocks the bus. If it goes on, the fault is on the board", "Scollega i moduli da I2C 1 e I2C 2: un modulo cablato male blocca il bus. Se continua, il guasto è sulla scheda")],
 [t("DAC lower than expected", "DAC più basso del previsto"), t("The connected input draws too much: see chapter 5. Above about 4.95 V it cannot go", "L'ingresso collegato assorbe troppo: vedi il capitolo 5. Oltre circa 4,95 V non va")],
 [t("CH1, CH11, CH12 or CH13 without data", "CH1, CH11, CH12 o CH13 senza dati"), t("Module selector on I²C, right address, then switch the power off and on. For CH12 and CH13 tick Active", "Selettore del modulo su I²C, indirizzo giusto, poi togli e ridai l'alimentazione. Per CH12 e CH13 spunta Attivo")],
 [t("CH10 and CH14 without data", "CH10 e CH14 senza dati"), t("Check VCC on 3V3, GND, SCL and SDA of the INA260 or INA219. The INA260 needs firmware 0.7.0", "Controlla VCC a 3V3, GND, SCL e SDA dell'INA260 o INA219. L'INA260 richiede il firmware 0.7.0")],
 [t("Negative current on CH10", "Corrente negativa su CH10"), t("Swap VIN+ and VIN-, with the power off", "Scambia VIN+ e VIN-, ad alimentazione spenta")],
 [t("IN1 or IN2 reversed", "IN1 o IN2 al contrario"), t("Jumper and choice in Controls do not match: see chapter 5", "Ponticello e scelta in Controlli non corrispondono: vedi il capitolo 5")],
 [t("Temperature clearly wrong", "Temperatura assurda"), t("Check the order of the LM35 wires: 5V, GND, OUT", "Controlla l'ordine dei fili dell'LM35: 5V, GND, OUT")],
 [t("A READ input is wrong", "Un ingresso READ è sbagliato"), t("Measure the matching TEST ADC pin (A0 = READ1 … A3 = READ4) against GND. That voltage × 1.75 (READ1), × 11 (READ2) or × 5.7 (READ3, READ4) must give the input voltage", "Misura il pin TEST ADC corrispondente (A0 = READ1 … A3 = READ4) rispetto a GND. Quella tensione × 1,75 (READ1), × 11 (READ2) o × 5,7 (READ3, READ4) deve dare la tensione all'ingresso")],
 [t("RESET does not switch the board off", "RESET non spegne la scheda"), t("Unplug the Nano USB. Check + and -: reversed, it does nothing", "Stacca la USB del Nano. Controlla + e -: al contrario non fa nulla")],
], (31, 69), "dense")}"""]))
    C.append((t("Troubleshooting", "Problemi comuni"), []))
    return C


CSS = """
@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;font:10.3pt/1.43 Inter,sans-serif;color:#1d2733}
.page{width:210mm;height:297mm;padding:25mm 16mm 17mm;position:relative;overflow:hidden;break-after:page}
.page:last-child{break-after:auto}a{color:#1c5f9e}
.top{position:absolute;left:0;right:0;top:0;height:17mm;background:#262c38;color:#fff;display:flex;align-items:center;justify-content:space-between;padding:0 16mm}
.logo{height:9.5mm;width:auto}.top span{font-size:8.5pt;color:#d5dbe3}
.foot{position:absolute;left:16mm;right:16mm;bottom:7mm;border-top:.3mm solid #c5ced8;padding-top:1.8mm;display:flex;justify-content:space-between;font-size:7.4pt;color:#51606f}
h1{font-size:29pt;line-height:1.1;margin:0;letter-spacing:-.4pt}.lead{font-size:12pt;color:#44525f;margin:1.5mm 0 0;max-width:135mm}
.hero{display:flex;justify-content:space-between;align-items:flex-start;margin:3mm 0 6mm}
.pill{background:#d9822b;color:#fff;font-weight:700;font-size:9pt;padding:1.6mm 3.5mm;border-radius:1mm}
h2{font-size:15pt;margin:7mm 0 2.5mm;color:#1f6b3a;line-height:1.2}h3{font-size:10.6pt;margin:4mm 0 1.4mm}
.top+h2{margin-top:0}h3.first{margin-top:0}
p{margin:0 0 1.8mm}ul,ol{margin:0;padding-left:5mm}li{margin:0 0 1mm}.small{font-size:9.1pt;color:#44525f;margin-top:1.4mm}
table{width:100%;border-collapse:collapse;font-size:9.5pt;line-height:1.36;table-layout:fixed;margin:1.5mm 0 2mm}
th{text-align:left;background:#e8edf2;font-weight:650;padding:1.1mm 1.7mm;vertical-align:bottom}
td{padding:1.1mm 1.7mm;border-bottom:.2mm solid #d3dae1;vertical-align:top}td:first-child{font-weight:600}
.k{color:#1f6b3a}.dense{font-size:9.1pt}.dense td{padding:.9mm 1.5mm}
.note,.warn{background:#eef3f8;padding:2.2mm 3mm;border-radius:1mm;font-size:9.8pt;margin:2mm 0}.warn{background:#fdf0e0}.warn li:last-child{margin:0}
figure{margin:2mm 0;text-align:center}figcaption{font-size:8pt;color:#44525f;margin-top:.8mm}.shot img{display:block;margin:0 auto}
.dwg{width:100%;display:block}pre,code{font-family:"DejaVu Sans Mono",monospace;font-size:8.3pt}pre{background:#f1f4f7;padding:2mm 3mm;margin:1.2mm 0;line-height:1.4}
.toc{list-style:none;padding:0;margin:0}.toc li{display:flex;align-items:baseline;padding:1.5mm 0;border-bottom:.2mm solid #d3dae1;margin:0}
.toc a{color:#1d2733;text-decoration:none;flex:1;font-weight:600}.toc i{font-style:normal;color:#51606f}
svg text{font-family:Inter,sans-serif;text-anchor:middle;fill:#1d2733}.t{font-size:9px;font-weight:650}.s{font-size:8px}
.b{fill:#eef2f6;stroke:#51606f;stroke-width:.8}.n{fill:#1f4e79;stroke:#1f4e79}svg text.nt{fill:#fff}
.o{fill:#fde8cf;stroke:#c8761f;stroke-width:.9}.w{fill:none;stroke:#33475b;stroke-width:1}.f{fill:none;stroke:#d9a400;stroke-width:1.5}
.p{fill:#fff;stroke:#51606f;stroke-width:.7}svg text.bd{font-size:3.4px;font-weight:700;fill:#fff}
"""


def html():
    ch = chapters()
    body, toc, page = [], [], 1
    for i, (title, pages) in enumerate(ch, 1):
        first = page + 1
        for k, p in enumerate(pages):
            body.append((f'<h2 id="c{i}">{i}. {title}</h2>' if k == 0 else "") + p)
            page += 1
        # a chapter without pages of its own starts inside the pages of the one before
        if not pages:
            first = next(j for j, b in enumerate(body, 2) if f'id="c{i}"' in b)
        toc.append(f'<li><a href="#c{i}">{i}. {title}</a><i>{first}</i></li>')
    cover = f"""<div class="hero"><div><h1>NanoHam 2.0</h1><p class="lead"><b>{t("User manual", "Manuale d'uso")}</b></p><p class="lead">{t("Remote monitoring board with display, control and configuration software", "Scheda di monitoraggio remoto, con software di visualizzazione, controllo e configurazione")}</p></div><div class="pill">{t("PRELIMINARY", "PRELIMINARE")}</div></div>
{note(t("<b>Preliminary document.</b> The board has not been built yet, and firmware 0.7.0 has not been tried on a real 2.0 board. The electrical values are simulated or calculated, not measured. The numbers in the program windows are examples. Text and values may change after the prototype.",
 "<b>Documento preliminare.</b> La scheda non è ancora stata costruita e il firmware 0.7.0 non è stato provato su una 2.0 vera. I valori elettrici sono simulati o calcolati, non misurati. I numeri nelle finestre del programma sono esempi. Testi e valori possono cambiare dopo il prototipo."))}
<h2 class="ct">{t("Contents", "Indice")}</h2><ul class="toc">{"".join(toc)}</ul>
<h3>{t("Which version", "Per quale versione")}</h3><p>{t("Board NanoHam 2.0, firmware 0.7.0 and nanoHam Console 0.7.0. The technical data are in the NanoHam 2.0 datasheet.", "Scheda NanoHam 2.0, firmware 0.7.0 e nanoHam Console 0.7.0. I dati tecnici sono nel datasheet della NanoHam 2.0.")}</p>
<p class="small">{t("Arduino® is a trademark of Arduino S.r.l. The other names belong to their owners. NanoHam is a DC-Lab project: it is not an Arduino product.", "Arduino® è un marchio di Arduino S.r.l. Gli altri nomi appartengono ai rispettivi proprietari. La NanoHam è un progetto DC-Lab: non è un prodotto Arduino.")}</p>"""
    body.insert(0, cover)
    out = ""
    for i, p in enumerate(body, 1):
        out += (f'<section class="page"><div class="top">{LOGO}<span>NanoHam 2.0 &nbsp;·&nbsp; {t("User manual", "Manuale d&#39;uso")}</span></div>{p}'
                f'<div class="foot"><span>DC-Lab &nbsp;·&nbsp; dc-lab.it</span><span>{t("Preliminary, revision", "Preliminare, revisione")} {REV} &nbsp;·&nbsp; {DATE[LANG]}</span>'
                f'<span>{i} / {len(body)}</span></div></section>')
    return (f'<!doctype html><html lang="{LANG}"><meta charset="utf-8"><title>NanoHam 2.0 {t("user manual", "manuale d&#39;uso")}</title>'
            f"<style>{CSS}</style>{out}</html>")


CHECK = """<script>document.documentElement.dataset.room=[...document.querySelectorAll('.page')].map(p=>{
const f=p.querySelector('.foot').getBoundingClientRect().top,b=Math.max(...[...p.children].filter(e=>e.className!='foot').map(e=>e.getBoundingClientRect().bottom));
return Math.round((f-b)/3.78)}).join(' ')</script>"""
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")


def chrome(*args):
    return subprocess.run([CHROME, "--headless", "--no-sandbox", "--disable-gpu", *args], check=True, capture_output=True, text=True).stdout


bad = False
for LANG, name in (("en", "NanoHam-2.0-User-Manual-EN.pdf"), ("it", "NanoHam-2.0-Manuale-IT.pdf")):
    pdf = OUT.resolve() / name
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp) / "manual.html"
        # no line break between a number and its unit
        src.write_text(re.sub(r"(?<=\d) (?=(?:V|mA|A|s|mm|km|k?Ω|MΩ|°C|GHz|kV|bit)(?!\w))", "\u00a0", html()) + CHECK, encoding="utf-8")
        room = [int(x) for x in re.search(r'data-room="([^"]*)"', chrome("--dump-dom", src.as_uri())).group(1).split()]
        print(pdf.name, "free mm above the footer, per page:", room)
        chrome("--no-pdf-header-footer", "--generate-pdf-document-outline", f"--print-to-pdf={pdf}", src.as_uri())
    bad |= min(room) < 0
if bad:
    sys.exit("A page overflows its footer: shorten it.")
