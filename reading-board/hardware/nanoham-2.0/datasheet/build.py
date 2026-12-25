#!/usr/bin/env python3
"""NanoHam 2.0 datasheet, English and Italian, from one source.

Usage: python3 build.py [output_dir]
Needs Chrome or Chromium (CHROME sets another path) and the Inter font. Edit the values here, then rebuild both PDFs.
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
REV, DATE = "0.20", {"en": "25 December 2026", "it": "25 dicembre 2026"}
LOGO = (HERE / "logo.svg").read_text()
BOARD = "data:image/png;base64," + base64.b64encode((HERE / "board-front.png").read_bytes()).decode()
LANG = "en"
NANO = '<a href="https://store.arduino.cc/products/nano-esp32-with-headers">store.arduino.cc/products/nano-esp32-with-headers</a>'


def shot(name):
    """Screenshot of nanoHam Console in the language of the document."""
    return "data:image/png;base64," + base64.b64encode((HERE / f"console-{name}-{LANG}.png").read_bytes()).decode()


def t(en, it):
    return en if LANG == "en" else it


def table(head, rows, widths=None, cls=""):
    cols = "".join(f'<col style="width:{w}%">' for w in widths) if widths else ""
    h = "".join(f"<th>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><colgroup>{cols}</colgroup><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def ul(items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


# ---------------------------------------------------------------- drawings
def svg(w, h, body):
    return (f'<svg class="dwg" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg"><defs>'
            '<marker id="a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
            '<path d="M0 0L8 4L0 8z" fill="#33475b"/></marker></defs>' + body + "</svg>")


def box(x, y, w, h, title, sub=(), cls="b"):
    n = 1 + len(sub)
    y0 = y + h / 2 - (n - 1) * 6 + 3.5
    s = f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="3"/>'
    s += f'<text class="t {cls}t" x="{x + w / 2}" y="{y0}">{title}</text>'
    for i, u in enumerate(sub):
        s += f'<text class="s {cls}t" x="{x + w / 2}" y="{y0 + 12 * (i + 1)}">{u}</text>'
    return s


def line(*p, start=False, end=False, cls="w"):
    d = "M" + "L".join(f"{x} {y}" for x, y in p)
    return f'<path class="{cls}" d="{d}"' + (' marker-start="url(#a)"' if start else "") + (' marker-end="url(#a)"' if end else "") + "/>"


def txt(x, y, s, a="middle", cls="s"):
    return f'<text class="{cls}" x="{x}" y="{y}" style="text-anchor:{a}">{s}</text>'


def block_diagram():
    b = ""
    left = [("READ1", t("0-5 V", "0-5 V"), "A0"), ("READ2", "0-30 V", "A1"), ("READ3", "0-15 V", "A2"), ("READ4", "0-15 V", "A3")]
    for i, (n, r, p) in enumerate(left):
        y = 14 + 34 * i
        b += box(6, y, 82, 26, n, (r,)) + line((88, y + 13), (112, y + 13), end=True)
        b += line((214, y + 13), (258, y + 13), end=True) + txt(236, y + 9, p)
    b += box(112, 14, 102, 128, t("Divider", "Partitore"), (t("+ MCP6002 buffer", "+ buffer MCP6002"), t("+ two-pole filter", "+ filtro a due poli")))
    b += box(6, 156, 82, 30, "T1, T2", (t("LM35 probes", "sonde LM35"),)) + line((88, 171), (112, 171), end=True)
    b += box(112, 156, 102, 30, t("10 kΩ, 1 µF filter", "Filtro 10 kΩ, 1 µF")) + line((214, 171), (258, 171), end=True) + txt(236, 167, "A6 A7")
    b += box(6, 200, 82, 30, "IN1, IN2", (t("jumper JP1, JP2", "ponticelli JP1, JP2"),)) + line((88, 215), (112, 215), end=True)
    b += box(112, 200, 102, 30, t("24 V protection", "Protezione 24 V"), (t("filter, LED", "filtro, LED"),)) + line((214, 215), (258, 215), end=True) + txt(236, 211, "D6 D7")
    b += box(258, 14, 104, 216, "Arduino", ("Nano ESP32", "", "Wi-Fi", "Bluetooth LE", "USB-C"), "n")
    right = [(14, "MCP4728 + MCP6002", (t("12-bit DAC, gain 2.5", "DAC a 12 bit, guad. 2,5"),), "DAC A, DAC B", "0-5 V", "I²C", 34),
             (62, t("MOSFET + relay", "MOSFET + relè"), ("G6K-2F-Y",), "RL1, RL2", "30 V 1 A", "D8 D9", 34),
             (110, t("220 Ω in series", "220 Ω in serie"), (t("status LEDs", "LED di stato"),), "OUT1, OUT2", "3,3 V" if LANG == "it" else "3.3 V", "D4 D5", 34)]
    for y, a, s, c, d, p, h in right:
        m = y + h / 2
        b += line((362, m), (406, m), end=True) + txt(384, m - 4, p)
        b += box(406, y, 116, h, a, s) + line((522, m), (546, m), end=True) + box(546, y, 84, h, c, (d,))
    b += line((362, 175), (546, 175), start=True, end=True) + txt(454, 171, t("I²C bus, 4.7 kΩ pull-ups on board", "bus I²C, pull-up da 4,7 kΩ a bordo"))
    b += box(546, 156, 84, 34, "I2C 1, I2C 2", ("Optional",), "o")
    b += line((362, 215), (546, 215), start=True, end=True) + txt(454, 211, "UART D0 D1, 3,3 V" if LANG == "it" else "UART D0 D1, 3.3 V")
    b += box(546, 198, 84, 34, "UART", (t("Optional: fiber", "Optional: fibra"),), "o")
    y = 262
    b += box(6, y, 82, 34, "VIN", ("9-15 V DC",)) + line((88, y + 17), (112, y + 17), end=True)
    b += box(112, y, 102, 34, t("Polarity MOSFET", "MOSFET polarità"), (t("fuse 1.6 A, TVS", "fusibile 1,6 A, TVS"),)) + line((214, y + 17), (258, y + 17), end=True)
    b += box(258, y, 104, 34, "AP63205", (t("switching, 5 V", "switching, 5 V"),)) + line((362, y + 17), (406, y + 17), end=True) + txt(384, y + 13, "5 V")
    b += box(406, y, 116, 34, "AMS1117-3.3", (t("linear, 3.3 V", "lineare, 3,3 V"),)) + line((522, y + 17), (546, y + 17), end=True)
    b += box(546, y, 84, 34, "POWER", (t("5 V and 3.3 V pins", "pin 5 V e 3,3 V"),))
    b += box(112, 312, 102, 30, "RESET", (t("5-24 V, isolated", "5-24 V, isolato"),)) + line((214, 327), (310, 327), (310, 296), end=True)
    b += txt(318, 324, t("optocoupler: command present = board off", "fotoaccoppiatore: comando presente = scheda spenta"), "start")
    return svg(636, 348, b)


def mech():
    s, ox, oy = 3.4, 46, 26
    X, Y = (lambda x: ox + x * s), (lambda y: oy + y * s)
    b = f'<rect class="pcb" x="{X(0)}" y="{Y(0)}" width="{100 * s}" height="{80 * s}"/>'

    def r(cx, cy, w, h, n, cls="k"):
        return (f'<rect class="{cls}" x="{X(cx - w / 2)}" y="{Y(cy - h / 2)}" width="{w * s}" height="{h * s}"/>'
                + (txt(X(cx), Y(cy) + 3, n) if n else ""))
    for i in range(4):
        b += r(13.6 + 11.45 * i, 5.7, 10.6, 10.4, f"READ{i + 1}")
    b += r(94.3, 14.4, 10.4, 10.6, "IN1") + r(94.3, 26.2, 10.4, 10.6, "IN2")
    b += r(18.2, 74.3, 10.6, 10.4, "VIN") + r(48, 74.3, 15.7, 10.4, "DAC") + r(62.9, 74.4, 10.6, 10.4, "RL1") + r(74.4, 74.4, 10.6, 10.4, "RL2")
    b += r(76.5, 23.2, 17.4, 44.6, "Nano ESP32", "k2")
    b += r(5.3, 48.5, 9.6, 28.6, "F1", "k2")
    b += r(2.5, 14.64, 2.6, 7.7, "") + txt(X(4.6), Y(15.6), "T1", "start") + r(2.5, 24.94, 2.6, 7.7, "") + txt(X(4.6), Y(25.9), "T2", "start")
    b += r(59.07, 6.11, 5.1, 10.2, "") + txt(X(59.07), Y(14), "TEST")
    b += r(91.2, 44.48, 2.6, 12.7, "") + r(97.9, 44.48, 2.6, 12.7, "") + txt(X(94.55), Y(45.2), "I2C", cls="xs")
    b += r(91.2, 56.27, 2.6, 5.1, "") + r(97.9, 56.27, 2.6, 5.1, "") + txt(X(94.55), Y(56.9), "PWR", cls="xs")
    b += r(97.9, 64.27, 2.6, 5.1, "") + txt(X(96), Y(65.2), "UART", "end")
    b += r(87.77, 75.77, 5.1, 5.1, "") + txt(X(87.77), Y(72.4), "OUT") + r(34.2, 77.2, 5.1, 2.6, "") + txt(X(34.2), Y(75), "RESET")
    for x, y in ((3.65, 3.65), (96.35, 3.65), (3.65, 76.35), (96.35, 76.35)):
        b += f'<circle class="hole" cx="{X(x)}" cy="{Y(y)}" r="{1.6 * s}"/>'

    def dim(x1, y1, x2, y2, label, vert=False):
        o = line((x1, y1), (x2, y2), start=True, end=True, cls="d")
        if vert:
            return o + f'<text class="s" transform="translate({x1 - 4} {(y1 + y2) / 2}) rotate(-90)" style="text-anchor:middle">{label}</text>'
        return o + txt((x1 + x2) / 2, y1 - 4, label)
    c = (lambda v: v.replace(".", ",")) if LANG == "it" else (lambda v: v)
    b += dim(X(3.65), 14, X(96.35), 14, c("92.70"))
    b += dim(X(0), Y(80) + 18, X(100), Y(80) + 18, c("100.00"))
    b += dim(16, Y(0), 16, Y(80), c("80.00"), True)
    b += dim(34, Y(3.65), 34, Y(76.35), c("72.70"), True)
    for x in (3.65, 96.35):
        b += line((X(x), 10), (X(x), Y(3.65)), cls="d")
    for y in (3.65, 76.35):
        b += line((30, Y(y)), (X(3.65), Y(y)), cls="d")
    for x in (0, 100):
        b += line((X(x), Y(80)), (X(x), Y(80) + 22), cls="d")
    for y in (0, 80):
        b += line((12, Y(y)), (X(0), Y(y)), cls="d")
    return svg(400, 324, b)


def pins(x, y, title, names, w=52):
    """Connector block with pins on its right edge."""
    h = 16 * len(names) + 8
    b = box(x, y, w, h, title, (), "n")
    return b + "".join(f'<rect class="p" x="{x + w}" y="{y + 7 + 16 * i}" width="26" height="12"/>' + txt(x + w + 13, y + 16 + 16 * i, n) for i, n in enumerate(names))


def modpins(x, y, w, title, names, sub=()):
    """Module block with pins on its left edge."""
    h = 16 * len(names) + 8
    b = box(x, y, w, h, title, sub, "o")
    return b + "".join(f'<rect class="p" x="{x - 34}" y="{y + 7 + 16 * i}" width="34" height="12"/>' + txt(x - 17, y + 16 + 16 * i, n) for i, n in enumerate(names))


def app_read():
    b = ""
    for i, m in enumerate((5, 30, 15, 15)):
        x, y = 4 + 340 * (i % 2), 14 + 60 * (i // 2)
        b += pins(x, y, f"READ{i + 1}", ("+", "-")) + line((x + 78, y + 13), (x + 186, y + 13)) + line((x + 78, y + 29), (x + 186, y + 29))
        b += box(x + 186, y - 1, 102, 42, t(f"Voltage {i + 1}", f"Tensione {i + 1}"), (f"0-{m} V, max {m} V",))
    return svg(636, 122, b)


def app_supply():
    b = pins(4, 14, "VIN", ("+", "-")) + line((82, 27), (190, 27)) + line((82, 43), (190, 43))
    b += box(190, 14, 100, 42, t("Power supply", "Alimentatore"), ("9-15 V DC",))
    b += pins(4, 72, "DAC", ("A", "B", "GND"))
    b += line((82, 85), (190, 85), end=True) + line((82, 101), (190, 101), end=True) + line((82, 117), (190, 117))
    b += box(190, 72, 100, 56, t("Controlled device", "Apparato comandato"), (t("two 0-5 V inputs", "due ingressi 0-5 V"),))
    return svg(296, 132, b)


def app_in():
    b = pins(4, 14, "IN1", ("IN", "GND")) + line((82, 27), (190, 27)) + line((82, 43), (190, 43))
    b += box(190, 14, 100, 42, t("Dry contact", "Contatto pulito"), (t("JP1 fitted", "JP1 inserito"),))
    b += pins(4, 76, "IN2", ("IN", "GND")) + line((82, 89), (190, 89), start=True) + line((82, 105), (190, 105))
    b += box(190, 76, 100, 42, t("3.3-24 V signal", "Segnale 3,3-24 V"), (t("JP2 removed", "JP2 tolto"),))
    return svg(296, 124, b)


def app_relay():
    b = pins(4, 34, "RL1", ("1", "2"))
    b += line((82, 47), (112, 47), (112, 24), (190, 24)) + line((82, 63), (112, 63), (112, 98), (190, 98))
    b += box(190, 10, 100, 28, t("+ supply, max 30 V", "+ alim., max 30 V")) + box(190, 84, 100, 28, t("Load, max 1 A", "Carico, max 1 A"))
    b += line((290, 98), (294, 98), (294, 118), (230, 118)) + txt(226, 121, t("to supply -", "al - dell'alim."), "end")
    return svg(296, 124, b)


def app_lm35():
    b = pins(4, 14, "LM35 T1", ("5V", "GND", "OUT"))
    b += modpins(200, 14, 90, "LM35", ("+Vs", "GND", "Vout"), ("TO-92",))
    b += "".join(line((82, 27 + 16 * i), (166, 27 + 16 * i)) for i in range(3))
    b += txt(148, 92, t("Follow the names: the TO-92 body has OUT in the", "Segui i nomi: il contenitore TO-92 ha OUT al")) + txt(148, 104, t("middle and does not match the header order.", "centro e non segue l'ordine del pettine."))
    return svg(296, 124, b)


def opt_adc():
    n = ("3V3", "GND", "SCL", "SDA")
    b = pins(4, 14, "I2C 1", ("5V",) + n, 40) + pins(4, 114, "I2C 2", ("5V",) + n, 40)
    for k, (y, a) in enumerate(((22, "0x48"), (122, "0x49"))):
        b += modpins(142, y + 8, 74, "DFR1184", ("VCC", "GND", "C/R", "D/T"), (a, "Optional"))
        b += "".join(line((70, y + 21 + 16 * i), (108, y + 21 + 16 * i)) for i in range(4))
        for i in range(2):
            m = y + 28 + 32 * i
            b += f'<rect class="p" x="216" y="{m - 6}" width="30" height="12"/>' + txt(231, m + 3, f"AIN{i + 1}")
            b += line((262, m), (246, m), end=True) + box(262, m - 13, 62, 26, t(f"Channel {2 * k + i + 1}", f"Canale {2 * k + i + 1}"), ("0-10 V",))
    return svg(328, 208, b)


def opt_fiber():
    b = pins(4, 10, "POWER", ("3V3", "GND"), 46) + pins(4, 58, "UART", ("TX", "RX"), 46)
    b += modpins(176, 16, 80, "TEL0153", ("VCC", "GND", "RX", "TX"), (t("at the board", "lato scheda"), "Optional"))
    b += line((76, 23), (142, 29)) + line((76, 39), (142, 45)) + line((76, 71), (142, 61), end=True) + line((76, 87), (142, 77), start=True)
    b += line((256, 38), (396, 38), end=True, cls="f") + line((256, 62), (396, 62), start=True, cls="f")
    b += txt(326, 32, t("SC duplex, single mode", "SC duplex, monomodale")) + txt(326, 76, t("TX to RX, crossed", "TX su RX, incrociate"))
    b += box(396, 16, 80, 72, "TEL0153", (t("at the PC", "lato PC"), "Optional"), "o")
    b += line((476, 52), (512, 52), start=True, end=True)
    b += box(512, 16, 118, 72, t("USB-serial, 3.3 V", "USB-seriale, 3,3 V"), (t("then PC", "poi PC"),))
    return svg(636, 100, b)


def opt_ina():
    b = pins(4, 14, "I2C 1/2", ("5V", "3V3", "GND", "SCL", "SDA"), 46)
    b += modpins(150, 22, 66, "INA219", ("VCC", "GND", "SCL", "SDA"), ("0x40", "Optional"))
    b += "".join(line((76, 43 + 16 * i), (116, 35 + 16 * i)) for i in range(4))
    for y, n, l, u in ((40, "VIN+", t("Supply +", "Alim. +"), "max 26 V"), (76, "VIN-", t("Load +", "Carico +"), "max 3.2 A" if LANG == "en" else "max 3,2 A")):
        b += f'<rect class="p" x="216" y="{y - 6}" width="28" height="12"/>' + txt(230, y + 3, n) + line((244, y), (256, y)) + box(256, y - 14, 62, 28, l, (u,))
    return svg(322, 106, b)


def opt_ina260():
    b = pins(4, 14, "I2C 1/2", ("5V", "3V3", "GND", "SCL", "SDA"), 46)
    b += modpins(150, 22, 66, "INA260", ("VCC", "GND", "SCL", "SDA"), ("0x40", "Optional"))
    b += "".join(line((76, 43 + 16 * i), (116, 35 + 16 * i)) for i in range(4))
    for y, n, l, u in ((36, "VIN+", t("Supply", "Alimentatore"), "max 36 V DC"), (80, "VIN-", t("Load", "Carico"), "max 15 A")):
        b += f'<rect class="p" x="216" y="{y - 6}" width="28" height="12"/>' + txt(230, y + 3, n) + line((244, y), (262, y)) + txt(253, y - 4, "+")
        b += box(262, y - 15, 74, 30, l, (u,)) + line((336, y), (350, y)) + txt(343, y - 4, "-")
    b += line((350, 36), (350, 128), (50, 128)) + box(4, 117, 46, 22, "GND", (), "n")
    b += txt(200, 123, t("thin wire, no load current", "filo sottile, senza la corrente del carico"))
    return svg(356, 142, b)


def opt_acs():
    b = pins(4, 10, "POWER", ("5V", "GND"), 46) + pins(4, 64, "READ1", ("+", "-"), 46)
    b += modpins(150, 22, 66, "ACS712", ("VCC", "GND", "OUT"), ("30 A", "Optional"))
    b += line((76, 23), (116, 35)) + line((76, 39), (116, 51)) + line((116, 67), (76, 77), end=True)
    for y, n, l in ((36, "IP+", t("From supply", "Dall'alim.")), (66, "IP-", t("To the load", "Al carico"))):
        b += f'<rect class="p" x="216" y="{y - 6}" width="28" height="12"/>' + txt(230, y + 3, n) + line((244, y), (256, y)) + box(256, y - 12, 62, 24, l)
    return svg(322, 106, b)


# ---------------------------------------------------------------- pages
def pages():
    v = (lambda s: s.replace(".", ",")) if LANG == "it" else (lambda s: s)
    P = []
    P.append(f"""
<div class="hero"><div><h1>NanoHam 2.0</h1>
<p class="lead">{t("Remote monitoring board, with display, control and configuration software",
                   "Scheda di monitoraggio remoto, con software di visualizzazione, controllo e configurazione")}</p></div>
<div class="pill">{t("PRELIMINARY", "PRELIMINARE")}</div></div>
<div class="note">{t("<b>Preliminary document.</b> The board has not been built yet. All electrical values come from the design and from component datasheets: they are simulated or calculated, not measured, and may change after the prototype.",
 "<b>Documento preliminare.</b> La scheda non è ancora stata costruita. Tutti i valori elettrici vengono dal progetto e dai datasheet dei componenti: sono simulati o calcolati, non misurati, e possono cambiare dopo il prototipo.")}</div>
<h2>{t("Description", "Descrizione")}</h2>
<p>{t("NanoHam 2.0 reads voltages, temperatures and contacts, drives relays and analog outputs, and sends the data to a PC over Wi-Fi or a fiber link (Optional). It carries an original Arduino® Nano ESP32 (ABX00083) on sockets, so the processor can be replaced without soldering.</p><p><b>Modular architecture</b>: a complete base board, plus Optional modules that you add on the I²C, UART and READ1 connectors according to use.",
 "La NanoHam 2.0 legge tensioni, temperature e contatti, comanda relè e uscite analogiche e invia i dati al PC via Wi-Fi o con un collegamento in fibra ottica (Optional). Monta un Arduino® Nano ESP32 originale (ABX00083) su zoccoli, quindi il processore si sostituisce senza saldare.</p><p><b>Architettura modulare</b>: una scheda base completa, più moduli Optional che si aggiungono sui connettori I²C, UART e READ1 secondo l'uso.")}</p>
<div class="note"><b>nanoHam Console</b>: {t("the Windows program that comes with NanoHam, free of charge. It shows the measurements, sends alarms, drives relays and analog outputs, and guides the calibration. See page 7.",
 "il programma per Windows che fa parte della NanoHam, gratuito. Mostra le misure, dà gli allarmi, comanda relè e uscite analogiche e guida la calibrazione. Vedi pagina 7.")}</div>
<div class="two"><div><h2>{t("Features", "Caratteristiche")}</h2>{ul([
 t("Modular: base board plus Optional modules", "Modulare: scheda base più moduli Optional"),
 t("4 analog input channels, READ1 to READ4: 5, 30, 15 and 15 V, filtered", "4 canali di ingresso analogici, da READ1 a READ4: 5, 30, 15 e 15 V, filtrati"),
 t("2 analog outputs, 0-5 V, 12 bit", "2 uscite analogiche 0-5 V a 12 bit"),
 t("2 relays with dry contact, 30 V 1 A", "2 relè con contatto pulito, 30 V 1 A"),
 t("2 digital inputs, dry contact or 3.3-24 V", "2 ingressi digitali, contatto pulito o 3,3-24 V"),
 t("2 digital outputs, 3.3 V, short-circuit protected", "2 uscite digitali 3,3 V, protette dal corto"),
 t("2 inputs for LM35 probes, 2-150 °C", "2 ingressi per sonde LM35, 2-150 °C"),
 t("2 I²C connectors and 1 UART for expansion", "2 connettori I²C e 1 UART per espansioni"),
 t("Isolated remote reset, 5-24 V", "Reset remoto isolato, 5-24 V"),
 t("9-15 V supply, reverse polarity protection, fuse", "9-15 V, protetta da inversione, fusibile"),
 t("Screw terminals, labels on every pin", "Morsetti a vite, scritta su ogni pin"),
])}</div><div><h2>Optional</h2>{ul([
 t("Precision ADC, 15 bit, 0-10 V: 2 channels per module, up to 4 more channels", "ADC di precisione a 15 bit, 0-10 V: 2 canali per modulo, fino a 4 canali in più"),
 t("Optical fiber link up to 10 km (module rating), no metal connection to the PC", "Collegamento in fibra ottica fino a 10 km (dato del modulo), senza conduttori verso il PC"),
 t("INA260 current and voltage module, 15 A, 36 V (recommended)", "Modulo INA260 per corrente e tensione, 15 A, 36 V (consigliato)"),
 t("Also INA219 (3.2 A) and ACS712 (30 A)", "Anche INA219 (3,2 A) e ACS712 (30 A)"),
])}<h2>{t("Applications", "Applicazioni")}</h2>{ul([
 t("Remote monitoring and control over Wi-Fi or optical fiber (Optional)", "Monitoraggio e controllo remoto su Wi-Fi o fibra ottica (Optional)"),
 t("Bench supplies and test equipment", "Alimentatori da banco e strumenti di prova"),
])}</div></div>
<figure><img src="{BOARD}" style="width:88mm"><figcaption>{t("Front side, design view. Labels match the printing on the board.", "Lato superiore, vista di progetto. Le scritte sono quelle stampate sulla scheda.")}</figcaption></figure>""")

    P.append(f"""<h2>{t("Block diagram", "Schema a blocchi")}</h2><figure>{block_diagram()}<figcaption>{t("Orange blocks: connectors for the external modules listed under Optional.", "In arancione: connettori per i moduli esterni elencati in Optional.")}</figcaption></figure>
<h2>{t("How it works", "Funzionamento")}</h2>
<h3>{t("Analog inputs", "Ingressi analogici")}</h3><p>{t("Each input has a high-value divider, an MCP6002 buffer and a two-pole low-pass filter, so it loads the measured circuit very little and attenuates mains ripple. The 12-bit converter is the one inside the Nano ESP32.",
 "Ogni ingresso ha un partitore ad alta resistenza, un buffer MCP6002 e un filtro passa basso a due poli: carica pochissimo il circuito misurato e attenua il ronzio di rete. Il convertitore a 12 bit è quello interno al Nano ESP32.")}</p>
<h3>{t("Analog outputs", "Uscite analogiche")}</h3><p>{t("An MCP4728 converter with its internal 2.048 V reference drives two MCP6002 op amps with a gain of 2.5. Each output has a 100 Ω series resistor and an ESD diode.",
 "Un convertitore MCP4728 con riferimento interno da 2,048 V pilota due operazionali MCP6002 con guadagno 2,5. Ogni uscita ha 100 Ω in serie e un diodo ESD.")}</p>
<h3>{t("Relays and digital I/O", "Relè e ingressi/uscite digitali")}</h3><p>{t("The two relays offer one normally open contact each. The digital inputs are protected and filtered, and a jumper selects a dry contact or an external 3.3-24 V signal. OUT1 and OUT2 have 220 Ω in series and suit an LED, an optocoupler or a logic input, not a load.",
 "I due relè offrono un contatto normalmente aperto ciascuno. Gli ingressi digitali sono protetti e filtrati; un ponticello sceglie fra contatto pulito e segnale esterno da 3,3 a 24 V. OUT1 e OUT2 hanno 220 Ω in serie: vanno bene per un LED, un fotoaccoppiatore o un ingresso logico, non per un carico.")}</p>
<h3>{t("Remote reset", "Reset remoto")}</h3><p>{t("A 5-24 V command on RESET switches off the 5 V regulator through an optocoupler. The board stays off while the command is present and restarts when it is removed. If the Nano is also connected to USB, it stays powered.",
 "Un comando da 5-24 V su RESET spegne il regolatore a 5 V attraverso un fotoaccoppiatore. La scheda resta spenta finché il comando è presente e riparte quando si toglie. Se il Nano è collegato anche via USB, resta alimentato.")}</p>
<h3>{t("Processor", "Processore")}</h3><p>{t("Original Arduino Nano ESP32 with headers (ABX00083): u-blox NORA-W106 module with ESP32-S3, up to 240 MHz, 16 MB flash, 8 MB PSRAM, Wi-Fi 4 (802.11 b/g/n, 2.4 GHz), Bluetooth LE 5.0, USB-C.",
 "Arduino Nano ESP32 originale, versione con i pin (ABX00083): modulo u-blox NORA-W106 con ESP32-S3, fino a 240 MHz, 16 MB di flash, 8 MB di PSRAM, Wi-Fi 4 (802.11 b/g/n, 2,4 GHz), Bluetooth LE 5.0, USB-C.")} {t("Official page:", "Pagina ufficiale:")} {NANO}</p>""")

    calc = t("Simulated or calculated values, not measured, with 5.0 V and 3.3 V rails.", "Valori simulati o calcolati, non misurati, con 5,0 V e 3,3 V interni.")
    H = [t("Parameter", "Parametro"), t("Value", "Valore"), t("Notes", "Note")]
    P.append(f"""<h2>{t("Electrical characteristics", "Caratteristiche elettriche")}</h2><p class="small">{calc}</p>
<h3>{t("Power supply", "Alimentazione")}</h3>{table(H, [
 [t("Input voltage, VIN", "Tensione di ingresso, VIN"), "9-15 V DC", t("Not isolated. Reverse polarity: board off, no damage", "Non isolata. Se invertita: scheda spenta, nessun danno")],
 [t("Input current, full load", "Corrente di ingresso, max"), t("1.3 A at 9 V", "1,3 A a 9 V"), t("0.8 A at 15 V. With 2 A on the 5 V rail", "0,8 A a 15 V. Con 2 A sulla linea a 5 V")],
 [t("Input fuse, F1", "Fusibile di ingresso, F1"), v("1.6 A T"), t("5 × 20 mm, slow, in holder", "5 × 20 mm, ritardato, in portafusibile")],
 [t("5 V rail", "Linea a 5 V"), t("1.5 A continuous", "1,5 A in continuo"), t("Recommended, board and modules together. 2 A max", "Consigliati, scheda e moduli insieme. Massimo 2 A")],
 [t("3.3 V rail", "Linea a 3,3 V"), "AMS1117-3.3", t("From 5 V, for small modules. Limit to be set on the prototype", "Dai 5 V, per piccoli moduli. Limite da definire sul prototipo")],
], (30, 20, 50))}
<h3>{t("Analog inputs", "Ingressi analogici")}</h3>{table(
 [t("Input", "Ingresso"), t("Range", "Campo"), t("Divider", "Partitore"), t("Scale factor", "Fattore di scala"), t("Load on source", "Carico su sorgente"), t("Filter poles", "Poli del filtro"), "50 Hz", "100 Hz", t("Settling, 1%", "Assestam., 1%")], [
 ["READ1", "0-5 V", "75k / 100k", v("× 1.75"), "175 kΩ", "37, 16 Hz", "-15 dB", "-25 dB", "52 ms"],
 ["READ2", "0-30 V", "1M / 100k", "× 11", v("1.1 MΩ"), "18, 16 Hz", "-20 dB", "-31 dB", "63 ms"],
 ["READ3", "0-15 V", "470k / 100k", v("× 5.7"), "570 kΩ", "19, 16 Hz", "-19 dB", "-30 dB", "61 ms"],
 ["READ4", "0-15 V", "470k / 100k", v("× 5.7"), "570 kΩ", "19, 16 Hz", "-19 dB", "-30 dB", "61 ms"]], (10, 9.5, 13.5, 10.5, 12, 12.5, 9, 10, 13))}
<p class="small">{t("Input voltage = converter voltage × scale factor. Resolution 12 bit. Readings are not reliable below 0.05 V on READ1, 0.3 V on READ2, 0.15 V on READ3 and READ4. Inputs share the board ground and read positive voltages only.",
 "Tensione di ingresso = tensione al convertitore × fattore di scala. Risoluzione 12 bit. Letture non attendibili sotto 0,05 V su READ1, 0,3 V su READ2, 0,15 V su READ3 e READ4. Gli ingressi hanno la massa in comune con la scheda e leggono solo tensioni positive.")}</p>
{table([t("Error before calibration (the two rows add up)", "Errore prima della calibrazione (da sommare)"), "READ1", "READ2", "READ3, READ4"], [
 [t("Resistors, op amp, temperature", "Resistenze, operazionale, temperatura"), v("±1.0%"), v("±2.3%"), v("±2.0%")],
 [t("Nano converter, ±50 mV at its input", "Convertitore del Nano, ±50 mV al suo ingresso"), v("±0.09 V"), v("±0.55 V"), v("±0.29 V")]], (49, 15, 15, 21))}
<h3>{t("Analog outputs, DAC A and DAC B", "Uscite analogiche, DAC A e DAC B")}</h3>{table(H, [
 [t("Output range", "Campo di uscita"), v("0-4.95 V"), t("About; nominal 0-5 V. The top follows the 5 V rail", "Circa; nominale 0-5 V. Il massimo segue la linea a 5 V")],
 [t("Resolution", "Risoluzione"), t("12 bit, 1.25 mV", "12 bit, 1,25 mV"), t("2.048 V reference × 2.5 / 4096", "Riferimento 2,048 V × 2,5 / 4096")],
 [t("Series resistance", "Resistenza in serie"), "100 Ω", t("Voltage drops by 1% with a 10 kΩ load, 9% with 1 kΩ", "Cala dell'1% con carico da 10 kΩ, del 9% con 1 kΩ")],
 [t("Error before calibration", "Errore prima della calibrazione"), t("about ±5%", "circa ±5%"), t("Worst case at 4 V, light load", "Caso peggiore a 4 V, carico leggero")],
], (30, 20, 50))}
<h3>{t("Digital inputs, outputs, relays, reset", "Ingressi e uscite digitali, relè, reset")}</h3>{table(H, [
 [t("IN1, IN2, jumper fitted", "IN1, IN2, ponticello inserito"), v("1.2 mA"), t("Contact current. Dry contact between IN and GND", "Corrente nel contatto. Contatto pulito fra IN e GND")],
 [t("IN1, IN2, jumper removed", "IN1, IN2, ponticello tolto"), v("3.3-24 V"), t("<b>24 V maximum</b>, 30 V peak. 0.7 mA at 24 V", "<b>Massimo 24 V</b>, 30 V di picco. 0,7 mA a 24 V")],
 ["OUT1, OUT2", v("3.3 V"), t("220 Ω in series. 2.1 V at 5 mA, 14 mA if shorted to GND", "220 Ω in serie. 2,1 V a 5 mA, 14 mA in corto a GND")],
 [t("RL1, RL2 contact", "Contatto RL1, RL2"), "30 V, 1 A", t("Normally open, resistive load, TVS across contact. Coil max 70 °C (60 °C on USB only). <b>Never mains voltage</b>", "Normalmente aperto, carico resistivo, TVS sul contatto. Bobina max 70 °C (60 °C solo USB). <b>Mai tensione di rete</b>")],
 ["RESET", "5-24 V DC", t("1.9 mA at 5 V, 11.4 mA at 24 V. Optocoupler input", "1,9 mA a 5 V, 11,4 mA a 24 V. Fotoaccoppiatore")],
 [t("LM35 inputs", "Ingressi LM35"), t("2-150 °C, 10 mV/°C", "2-150 °C, 10 mV/°C"), t("LM35C to 110 °C, LM35D to 100 °C. Nano error ±5 °C", "LM35C fino a 110 °C, LM35D a 100 °C. Errore Nano ±5 °C")],
 [t("I²C and UART levels", "Livelli I²C e UART"), v("3.3 V"), t("<b>Not 5 V tolerant.</b> I²C pull-ups 4.7 kΩ on board", "<b>Non tollerano 5 V.</b> Pull-up I²C da 4,7 kΩ a bordo")],
], (30, 20, 50))}
<p class="small">{t("Board operating temperature, typical consumption and accuracy after calibration will be added after the prototype tests.", "Temperatura di esercizio, consumo tipico e precisione dopo la calibrazione: dopo le prove sul prototipo.")}</p>""")

    term, head = t("Screw", "Morsetto"), t("Header", "Pettine")
    P.append(f"""<h2>{t("Connectors and pinout", "Connettori e piedinatura")}</h2>
<p class="small">{t("Screw terminals have 5.08 mm pitch, headers 2.54 mm. Pins are listed in board order: left to right, or top to bottom, with the USB connector at the top.",
 "Morsetti a vite a passo 5,08 mm, pettini a passo 2,54 mm. I pin sono nell'ordine in cui si vedono sulla scheda: da sinistra a destra, o dall'alto in basso, con il connettore USB in alto.")}</p>
{table([t("Label", "Scritta"), "Ref.", t("Type", "Tipo"), t("Pins", "Pin"), t("Function", "Funzione")], [
 ["VIN 9-15V", "J10", term, "+, -", t("Main supply", "Alimentazione principale")],
 ["READ1", "J1", term, "+, -", t("Analog input, max 5 V", "Ingresso analogico, max 5 V")],
 ["READ2", "J2", term, "+, -", t("Analog input, max 30 V", "Ingresso analogico, max 30 V")],
 ["READ3", "J3", term, "+, -", t("Analog input, max 15 V", "Ingresso analogico, max 15 V")],
 ["READ4", "J4", term, "+, -", t("Analog input, max 15 V", "Ingresso analogico, max 15 V")],
 ["IN1", "J19", term, "IN1, GND", t("Digital input 1", "Ingresso digitale 1")],
 ["IN2", "J20", term, "IN2, GND", t("Digital input 2", "Ingresso digitale 2")],
 ["DAC 0-5V", "J16", term, "DAC A, DAC B, GND", t("Analog outputs", "Uscite analogiche")],
 ["RL1", "J21", term, t("contact, contact", "contatto, contatto"), t("Relay 1, normally open, no polarity", "Relè 1, normalmente aperto, senza polarità")],
 ["RL2", "J22", term, t("contact, contact", "contatto, contatto"), t("Relay 2, normally open, no polarity", "Relè 2, normalmente aperto, senza polarità")],
 ["RESET 5-24V", "J18", head, "+, -", t("Isolated remote reset", "Reset remoto isolato")],
 ["LM35 T1", "U2", head, "5V, GND, OUT", t("Temperature probe 1: LM35, 2-150 °C (LM35D: 2-100 °C)", "Sonda di temperatura 1: LM35, 2-150 °C (LM35D: 2-100 °C)")],
 ["LM35 T2", "U3", head, "5V, GND, OUT", t("Temperature probe 2: LM35, 2-150 °C (LM35D: 2-100 °C)", "Sonda di temperatura 2: LM35, 2-150 °C (LM35D: 2-100 °C)")],
 ["I2C 1", "J7", head, "5V, 3V3, GND, SCL, SDA", t("For DFR1184, INA260 and INA219 modules (Optional)", "Per i moduli DFR1184, INA260 e INA219 (Optional)")],
 ["I2C 2", "J11", head, "5V, 3V3, GND, SCL, SDA", t("Same bus as I2C 1", "Stesso bus di I2C 1")],
 ["POWER 5V", "J8", head, "5V, GND", t("5 V supply for Optional modules", "Alimentazione 5 V per moduli Optional")],
 ["POWER 3V3", "J14", head, "3V3, GND", t("3.3 V supply for Optional modules", "Alimentazione 3,3 V per moduli Optional")],
 ["UART", "J15", head, "TX, RX", t("For the optical fiber module TEL0153 (Optional). TX is the board output", "Per il modulo in fibra ottica TEL0153 (Optional). TX è l'uscita della scheda")],
 ["DIGI OUT 3.3V", "J5", head, "OUT1, GND / OUT2, GND", t("Logic outputs, 2 × 2 pins", "Uscite logiche, 2 × 2 pin")],
 ["TEST ADC", "J13", head, "A0-A3, GND", t("Test points at the converter inputs, 2 × 4 pins", "Test point agli ingressi del convertitore, 2&nbsp;×&nbsp;4&nbsp;pin")],
], (15, 7, 11, 27, 40), "dense")}
<div class="warn">{t("The LM35 header order is 5V, GND, OUT. An LM35 in the TO-92 package has OUT in the middle: wire it by name, do not plug it in directly.",
 "Il pettine LM35 ha l'ordine 5V, GND, OUT. L'LM35 in contenitore TO-92 ha OUT al centro: collegalo seguendo i nomi, non infilarlo direttamente.")}</div>
<h2>{t("Processor pin use", "Uso dei pin del processore")}</h2>
{table([t("Pin", "Pin"), t("Function", "Funzione"), t("Pin", "Pin"), t("Function", "Funzione")], [
 ["A0, A1, A2, A3", "READ1, READ2, READ3, READ4", "D4, D5", "OUT1, OUT2"],
 ["A4, A5", "I²C SDA, SCL", "D6, D7", "IN1, IN2"],
 ["A6, D2", t("LM35 T1, same signal on both pins", "LM35 T1, stesso segnale sui due pin"), "D8, D9", "RL1, RL2"],
 ["A7, D3", t("LM35 T2, same signal on both pins", "LM35 T2, stesso segnale sui due pin"), "D0, D1", "UART RX, TX"],
], (17, 41, 13, 29))}
<p class="small">{t("Firmware 0.7.0 reads the probes on D2 and D3, also with Wi-Fi on; on A6 and A7 the converter is shared with Wi-Fi. D10-D13, B0 and B1 are not used.",
 "Il firmware 0.7.0 legge le sonde su D2 e D3, anche con il Wi-Fi acceso; su A6 e A7 il convertitore è condiviso con il Wi-Fi. D10-D13, B0 e B1 non sono usati.")}</p>""")

    P.append(f"""<h2>{t("Jumpers", "Ponticelli")}</h2>
{table([t("JP1 (IN1), JP2 (IN2)", "JP1 (IN1), JP2 (IN2)"), t("Connect between IN and GND", "Da collegare fra IN e GND"), t("Active level", "Livello attivo"), t("Idle level", "Livello a riposo"), "LED"], [
 [t("Fitted: internal 3.3 V", "Inserito: 3,3 V interni"), t("Dry contact, no polarity", "Contatto pulito, senza polarità"), t("Closed = low (0 V)", "Chiuso = basso (0 V)"), t("Open = high (about 3.1 V)", "Aperto = alto (circa 3,1 V)"), t("On when closed", "Acceso se chiuso")],
 [t("Removed: external", "Tolto: esterno"), t("3.3-24 V signal, <b>24 V max</b>", "Segnale 3,3-24 V, <b>max 24 V</b>"), t("Voltage present = high", "Tensione presente = alto"), t("Absent = low", "Assente = basso"), t("Always off", "Sempre spento")],
], (22, 25, 20, 19, 14))}
<p class="small">{t("The active level is opposite in the two modes: set it for each input on the Controls page of nanoHam Console. With an external signal the input reads high from 2.5 V and low below 0.8 V. It follows the signal in 7-8 ms, which absorbs contact bounce.", "Il livello attivo è opposto nei due modi: si imposta per ogni ingresso nella pagina Controlli di nanoHam Console. Con un segnale esterno l'ingresso è alto da 2,5 V e basso sotto 0,8 V. Segue il segnale in 7-8 ms e assorbe così i rimbalzi di un contatto.")}</p>
<h2>{t("LEDs", "LED")}</h2>{table(["LED", t("On when", "Acceso quando")], [
 ["5V ON", t("the 5 V rail is present", "è presente la linea a 5 V")],
 ["IN1, IN2", t("the contact is closed (jumper fitted only)", "il contatto è chiuso (solo con ponticello inserito)")],
 ["OUT1, OUT2", t("the logic output is high", "l'uscita logica è alta")],
 ["RL1, RL2", t("the relay coil is powered, contact closed", "la bobina del relè è alimentata, contatto chiuso")],
], (25, 75))}
<h2>{t("I²C addresses", "Indirizzi I²C")}</h2>{table([t("Address", "Indirizzo"), t("Device", "Dispositivo"), ""], [
 ["0x60", "MCP4728", t("On board", "A bordo")],
 ["0x40", t("INA260 or INA219", "INA260 o INA219"), t("Optional, external", "Optional, esterno")],
 ["0x41", "INA260", t("Optional, with the module jumper A0 soldered", "Optional, con il ponticello A0 del modulo saldato")],
 ["0x48, 0x49", "DFR1184", t("Optional, external, one or two modules", "Optional, esterno, uno o due moduli")],
], (25, 25, 50))}
<h2>{t("Mechanical data", "Dati meccanici")}</h2><div class="mech"><figure>{mech()}</figure><div>{ul([
 t("Board 100 × 80 mm, 4 layers, inner ground and 5 V planes", "Scheda 100 × 80 mm, 4 strati, piani interni di massa e 5 V"),
 t("4 holes, 3.2 mm, for M3 screws, centers 3.65 mm from the edges", "4 fori da 3,2 mm per viti M3, centri a 3,65 mm dai bordi"),
 t("The two top holes are connected to GND, the two bottom ones are not", "I due fori in alto sono collegati a GND, i due in basso no"),
 t("The Nano USB connector faces the top edge", "Il connettore USB del Nano guarda il bordo in alto"),
])}<p class="small">{t("Dimensions in mm. Connector outlines are indicative.", "Quote in mm. Gli ingombri dei connettori sono indicativi.")}</p></div></div>""")

    P.append(f"""<h2>{t("Typical connections", "Collegamenti tipici")}</h2>
<figure>{app_read()}<figcaption>{t("The four analog channels on the board. They can all be used together", "I quattro canali analogici della scheda. Si usano anche tutti insieme")}</figcaption></figure>
<div class="grid"><figure>{app_supply()}<figcaption>{t("Supply and analog outputs", "Alimentazione e uscite analogiche")}</figcaption></figure>
<figure>{app_in()}<figcaption>{t("Digital inputs in the two modes", "Ingressi digitali nei due modi")}</figcaption></figure>
<figure>{app_relay()}<figcaption>{t("Load switched by a relay", "Carico comandato da un relè")}</figcaption></figure>
<figure>{app_lm35()}<figcaption>{t("LM35 probe in TO-92. LM35C: 2-110 °C, LM35D: 2-100 °C", "Sonda LM35 in TO-92. LM35C: 2-110 °C, LM35D: 2-100 °C")}</figcaption></figure></div>
<h2>{t("Resolution, linearity and calibration", "Risoluzione, linearità e calibrazione")}</h2>
{table([t("Channel", "Canale"), t("Range", "Campo"), "Bit", t("Resolution", "Risoluzione"), t("Linearity", "Linearità"), t("Max error, uncalibrated", "Errore max, non calibrato")], [
 ["READ1", "0-5 V", "12", v("1.3 mV"), "±11 mV", "±140 mV"],
 ["READ2", "0-30 V", "12", v("8.3 mV"), "±67 mV", "±1240 mV"],
 ["READ3, READ4", "0-15 V", "12", v("4.3 mV"), "±35 mV", "±590 mV"],
 ["DAC A, DAC B", "0-5 V", "12", v("1.25 mV"), t("±16 mV (typical ±2.5)", "±16 mV (tipica ±2,5)"), t("about ±200 mV at 4 V", "circa ±200 mV a 4 V")],
 ["DFR1184 (Optional)", "0-10 V", "15", v("0.3125 mV"), t("not specified", "non specificata"), t("±2 mV, module rating", "±2 mV, dato del modulo")]], (20, 10, 7, 15, 21, 27))}
<p class="small">{t("mV at the terminal, not measured. READ and DAC: calculated from the Espressif (±8 LSB, ±50 mV) and Microchip (±13 LSB) datasheets and from the dividers; error at full scale for READ. DFR1184: DFRobot data.",
 "mV al morsetto, non misurati. READ e DAC: calcolati dai datasheet Espressif (±8 LSB, ±50 mV) e Microchip (±13 LSB) e dai partitori; per i READ l'errore è a fondo scala. DFR1184: dati DFRobot.")}</p>
<p class="small">{t("Calibration corrects gain and offset, not linearity or resolution. READ and DAC are calibrated with a multimeter, using the guided procedure of nanoHam Console: see the <b>NanoHam 2.0 user manual</b>.",
 "La calibrazione corregge guadagno e offset, non linearità e risoluzione. READ e DAC si calibrano con un multimetro, con la procedura guidata di nanoHam Console: vedi il <b>manuale d'uso della NanoHam 2.0</b>.")}</p>""")

    P.append(f"""<h2>nanoHam Console</h2>
<p>{t("Board and nanoHam Console work together as one product. The Console runs on Windows, in English and Italian, and is free. It connects to the board by optical fiber, by Wi-Fi or by both, and shows at once if the link is lost.",
 "La scheda e nanoHam Console lavorano insieme, come un prodotto solo. La Console funziona su Windows, in italiano e in inglese, ed è gratuita. Si collega alla scheda in fibra ottica, in Wi-Fi o con entrambi, e mostra subito se il collegamento cade.")}</p>
<div class="two"><div>{ul([
 t("<b>Measurements</b>: every channel with name, unit, full scale and thresholds of your choice", "<b>Misure</b>: ogni canale con nome, unità, fondo scala e soglie a scelta"),
 t("<b>Alarms</b>: color, sound and warning window", "<b>Allarmi</b>: colore, suono e finestra di avviso"),
 t("<b>Controls</b>: OUT1, OUT2, RL1, RL2, with confirmation from the board", "<b>Controlli</b>: OUT1, OUT2, RL1, RL2, con conferma dalla scheda"),
 t("<b>DAC A and B</b>: manual, proportional to a channel, or threshold with hysteresis", "<b>DAC A e B</b>: a mano, proporzionali a un canale, o a soglia con isteresi"),
])}</div><div>{ul([
 t("<b>Calibration</b>: guided, with a multimeter, 2 to 5 points per channel; the result is stored in the board", "<b>Calibrazione</b>: guidata, con il multimetro, da 2 a 5 punti per canale; il risultato si salva nella scheda"),
 t("<b>Charts</b> in real time", "<b>Grafici</b> in tempo reale"),
 t("<b>Log</b> to CSV files, and <b>Analysis</b> of many days", "<b>Log</b> in file CSV e <b>Analisi</b> di molti giorni"),
 t("<b>Settings</b>: board 1.1 or 2.0, link, Wi-Fi network", "<b>Configurazione</b>: scheda 1.1 o 2.0, collegamento, rete Wi-Fi"),
])}</div></div>
<figure><img class="shot" src="{shot("measurements")}" style="width:158mm"><figcaption>{t("Measurements page: channels, outputs and relays. Example values.", "Pagina Misure: canali, uscite e relè. Valori di esempio.")}</figcaption></figure>
<figure><img class="shot" src="{shot("controls")}" style="width:128mm"><figcaption>{t("Controls page: relays, analog outputs and input polarity. Example values.", "Pagina Controlli: relè, uscite analogiche e verso degli ingressi. Valori di esempio.")}</figcaption></figure>
<h3>{t("Support for board 2.0", "Supporto della scheda 2.0")}</h3>
<p class="small">{t("Relays, analog outputs, input polarity, calibration and the 2.0 scale factors need Console and firmware <b>0.7.0, a test version not yet checked on a real board</b>. Select NanoHam 2.0 in Settings: earlier firmware reads the READ inputs with the wrong scale. At power-up relays are off and manual DAC outputs are at 0 V; if the link is lost they keep their state. Proportional and threshold DAC modes run on the board: they resume at power-up and work without the PC.",
 "Relè, uscite analogiche, verso degli ingressi, calibrazione e fattori di scala della 2.0 richiedono Console e firmware <b>0.7.0, versione di prova non ancora verificata su una scheda vera</b>. In Configurazione scegli NanoHam 2.0: i firmware precedenti leggono gli ingressi READ con la scala sbagliata. All'accensione i relè sono spenti e i DAC in manuale a 0 V; se cade il collegamento restano come sono. I modi DAC proporzionale e a soglia lavorano sulla scheda, anche senza PC, e riprendono all'accensione.")}</p>
<p class="small">{t("Installation and use of board and Console: see the <b>NanoHam 2.0 user manual</b>.", "Installazione e uso di scheda e Console: vedi il <b>manuale d'uso della NanoHam 2.0</b>.")}</p>""")

    link = lambda u: f'<a href="https://{u}">{u}</a>'
    P.append(f"""<h2>{t("Optional modules", "Moduli Optional")}</h2>
<p>{t("NanoHam 2.0 is modular. The base board is complete and works by itself; each Optional module adds one function and plugs into the I²C or UART connectors, or into READ1 for the ACS712. Fit only what you need, now or later.",
 "La NanoHam 2.0 è modulare. La scheda base è completa e lavora da sola; ogni modulo Optional aggiunge una funzione e si collega ai connettori I²C o UART, oppure a READ1 per l'ACS712. Monti solo quello che ti serve, subito o in seguito.")}</p>
<h3>{t("Precision ADC, 15 bit: DFRobot DFR1184", "ADC di precisione a 15 bit: DFRobot DFR1184")}</h3>
<p>{t("A two-channel voltage converter with 0-10 V inputs, based on the TI ADS1115. On NanoHam it adds inputs for the measurements that need more precision than the READ channels. It connects to I2C 1 or I2C 2.",
 "Un convertitore di tensione a due canali con ingressi 0-10 V, basato sul TI ADS1115. Sulla NanoHam aggiunge ingressi per le misure che chiedono più precisione dei canali READ. Si collega a I2C 1 o I2C 2.")}</p>
<div class="opt"><div>{table([t("Parameter", "Parametro"), t("Value", "Valore")], [
 [t("Inputs", "Ingressi"), t("2 per module, 0-10 V", "2 per modulo, 0-10 V")],
 [t("Resolution", "Risoluzione"), t("15 bit, 0.3125 mV", "15 bit, 0,3125 mV")],
 [t("Measurement error", "Errore di misura"), "±2 mV"],
 [t("Supply", "Alimentazione"), t("3.3-5 V; <b>use 3.3 V here</b>", "3,3-5 V; <b>qui usa 3,3 V</b>")],
 [t("Supported modules", "Moduli supportati"), t("2: 4 channels, plus the 4 READ inputs on the board", "2: 4 canali, oltre ai 4 ingressi READ della scheda")],
], (45, 55))}<p class="small">{t("Set the module selector to I²C, and the addresses to 0x48 and 0x49, with the power off: the module reads them only at power-on.",
 "Metti il selettore del modulo su I²C e gli indirizzi su 0x48 e 0x49 a scheda spenta: il modulo li legge solo all'accensione.")}</p><p class="small">{t("Manufacturer", "Produttore")}: {link("www.dfrobot.com/product-2917.html")}</p></div><figure>{opt_adc()}</figure></div>
<h3>{t("Current and voltage, recommended: Adafruit INA260 (4226)", "Corrente e tensione, consigliato: Adafruit INA260 (4226)")}</h3>
<div class="opt"><div>{table([t("Parameter", "Parametro"), t("Value", "Valore")], [
 [t("Current", "Corrente"), t("15 A continuous, in both directions", "15 A continui, nei due versi")],
 [t("Voltage", "Tensione"), t("0-36 V DC", "0-36 V in continua")],
 [t("Resolution", "Risoluzione"), t("1.25 mA, 1.25 mV", "1,25 mA, 1,25 mV")],
 [t("Current error, max", "Errore di corrente, max"), t("0.15% + 5 mA (chip data, TI)", "0,15% + 5 mA (dato del chip, TI)")],
 [t("Shunt", "Shunt"), t("2 mΩ, inside the chip", "2 mΩ, interno al chip")],
 [t("Supply", "Alimentazione"), t("<b>3.3 V, never 5 V here</b>", "<b>3,3 V, qui mai 5 V</b>")],
], (42, 58))}</div><figure>{opt_ina260()}</figure></div>
<p class="small">{t("Connects to I2C 1 or I2C 2 and is recognized automatically: current on CH10, voltage on CH14. It needs firmware and Console 0.7.0. The load return goes straight to the supply minus, not through NanoHam. Not isolated: never use it on high voltage. If an INA219 is also fitted, solder jumper A0 (address 0x41): only the INA260 is read.",
 "Si collega a I2C 1 o I2C 2 e viene riconosciuto da solo: corrente su CH10, tensione su CH14. Richiede firmware e Console 0.7.0. Il ritorno del carico va diretto al meno dell'alimentatore, non attraverso la NanoHam. Non è isolato: mai sull'alta tensione. Se c'è anche un INA219, salda il ponticello A0 (indirizzo 0x41): si legge solo l'INA260.")} {t("Manufacturer", "Produttore")}: <a href="https://www.adafruit.com/product/4226">www.adafruit.com/product/4226</a></p>
<div class="two"><div><h3>{t("Low currents: INA219", "Correnti basse: INA219")}</h3><figure>{opt_ina()}</figure>
<p class="small">{t("Measures the current through a shunt, and the voltage, of a DC line. It connects to I²C at address 0x40, with 3.3 V supply. Up to 26 V, and up to 3.2 A with the 0.1 Ω shunt; 12 bit.",
 "Misura la corrente su uno shunt, e la tensione, di una linea in continua. Si collega all'I²C con indirizzo 0x40, alimentato a 3,3 V. Fino a 26 V, e fino a 3,2 A con lo shunt da 0,1 Ω; 12 bit.")}</p>
<p class="small">{t("Chip manufacturer", "Produttore del chip")}: {link("www.ti.com/product/INA219")}</p></div>
<div><h3>{t("Higher currents: ACS712, 30 A", "Correnti più alte: ACS712, 30 A")}</h3><figure>{opt_acs()}</figure>
<p class="small">{t("A Hall-effect sensor: the measured current stays isolated from the output. Use it for lines above 15 A. The output goes to READ1, the supply comes from POWER 5V. Range ±30 A, 66 mV/A, 2.5 V at zero current, error ±1.5% at 25 °C.",
 "Un sensore a effetto Hall: la corrente misurata resta isolata dall'uscita. Serve per le linee sopra i 15 A. L'uscita va su READ1, l'alimentazione arriva da POWER 5V. Campo ±30 A, 66 mV/A, 2,5 V a corrente zero, errore ±1,5% a 25 °C.")}</p>
<p class="small">{t("Chip manufacturer", "Produttore del chip")}: <a href="https://www.allegromicro.com/en/products/sense/current-sensor-ics/integrated-current-sensors/acs712">www.allegromicro.com, ACS712</a></p></div></div>""")

    P.append(f"""<h2>{t("Optional modules: optical fiber", "Moduli Optional: fibra ottica")}</h2>
<h3>{t("Optical fiber link: DFRobot TEL0153, one per side", "Collegamento in fibra ottica: DFRobot TEL0153, uno per lato")}</h3>
<p>{t("A transceiver that turns a serial port into light and back. On NanoHam it carries measurements and commands between the board and the PC over a long distance, free from electrical interference. It connects to the UART header and to POWER 3V3; a second module sits at the PC.",
 "Un ricetrasmettitore che trasforma una porta seriale in luce e viceversa. Sulla NanoHam porta misure e comandi fra la scheda e il PC a grande distanza, senza disturbi elettrici. Si collega al pettine UART e a POWER 3V3; un secondo modulo sta dal lato PC.")}</p>
<figure>{opt_fiber()}</figure>
{table([t("Parameter", "Parametro"), t("Value", "Valore"), t("Notes", "Note")], [
 [t("Fiber", "Fibra"), t("Single mode, 1310 nm, SC", "Monomodale, 1310 nm, SC"), t("Duplex patch cord SC/UPC, 9/125 µm (OS2)", "Bretella duplex SC/UPC, 9/125 µm (OS2)")],
 [t("Distance", "Distanza"), "10 km", t("Module rating", "Dato del modulo")],
 [t("Speed", "Velocità"), "2 Mbaud max", t("NanoHam uses 115200 baud, 8N1", "La NanoHam usa 115200 baud, 8N1")],
 [t("Supply and signals", "Alimentazione e segnali"), v("3.3-5 V"), t("<b>Use 3.3 V here</b>", "<b>Qui usa 3,3 V</b>")],
 [t("Operating temperature", "Temperatura di esercizio"), "0-70 °C", t("Module rating", "Dato del modulo")],
 [t("LEDs on the module", "LED sul modulo"), "PWR, TX, RX, SD", t("SD on = fiber disconnected", "SD acceso = fibra scollegata")],
], (28, 32, 40))}
<p class="small">{t("The fiber carries no current, so it leaves no electrical path between the board and the PC. The PC side needs a second module and a USB-serial adapter with 3.3 V levels.",
 "La fibra non conduce corrente, quindi non c'è alcun percorso elettrico fra la scheda e il PC. Dal lato PC servono un secondo modulo e un adattatore USB-seriale con livelli a 3,3 V.")}</p>
<p class="small">{t("Manufacturer", "Produttore")}: {link("www.dfrobot.com/product-2588.html")}</p>
<p class="warn">{t("The module emits invisible infrared laser light (1310 nm). Never look into the SC connector or into the end of a connected fiber.",
 "Il modulo emette luce laser infrarossa invisibile (1310 nm). Non guardare mai dentro il connettore SC o nell'estremità di una fibra collegata.")}</p>
<h2>{t("Installation notes and limits", "Note di installazione e limiti")}</h2>{ul([
 t("The supply is not isolated: VIN minus, READ minus and GND are the same node. For high-voltage equipment use an isolated supply for the board.", "L'alimentazione non è isolata: il meno di VIN, il meno di READ e GND sono lo stesso punto. Con apparati ad alta tensione usa un alimentatore isolato per la scheda."),
 t("Never connect high voltage to the READ inputs, to an ADC module or to an INA module. Use a divider rated for the voltage, with a protected output.", "Non collegare mai l'alta tensione agli ingressi READ, a un modulo ADC o a un modulo INA. Usa un partitore adatto alla tensione, con uscita protetta."),
 t("With an inductive DC load on a relay, fit a diode across the load.", "Con un carico induttivo in continua su un relè, metti un diodo in parallelo al carico."),
 t("Do not use the relay contacts on mains voltage.", "Non usare i contatti dei relè sulla tensione di rete."),
 t("Power off before moving jumpers or connecting modules.", "Togli l'alimentazione prima di spostare i ponticelli o collegare moduli."),
 t("If VIN is reversed the board stays off without damage, also with USB connected.", "Se VIN è invertita la scheda resta spenta e non si rovina, anche con la USB collegata."),
 t("24 V on IN1 or IN2 with the jumper fitted by mistake does no damage.", "24 V su IN1 o IN2 con il ponticello inserito per errore non fanno danni."),
 t("OUT1 and OUT2 withstand a short circuit to GND, not external voltages: do not connect 5, 12 or 24 V to them.", "OUT1 e OUT2 sopportano un corto verso GND, non tensioni esterne: non collegarci 5, 12 o 24 V."),
 t("With USB only, the Nano powers the whole board at about 4.6 V. If VIN is removed while USB is connected, about 4 V can remain on its terminals.", "Con la sola USB il Nano alimenta tutta la scheda a circa 4,6 V. Se togli VIN con la USB collegata, sui morsetti possono restare circa 4 V."),
 t("SDA and SCL must stay at 3.3 V. Do not connect a module with pull-ups to 5 V.", "SDA e SCL devono restare a 3,3 V. Non collegare un modulo con pull-up verso 5 V."),
])}
<p class="legal"><b>{t("Trademarks.", "Marchi.")}</b> {t("Arduino® is a trademark of Arduino S.r.l. NanoHam uses an original Arduino board but is not an Arduino product, and is not made or endorsed by Arduino. All other names and trademarks belong to their respective owners.",
 "Arduino® è un marchio di Arduino S.r.l. La NanoHam usa una scheda Arduino originale ma non è un prodotto Arduino, e non è realizzata né approvata da Arduino. Tutti gli altri nomi e marchi appartengono ai rispettivi proprietari.")}</p>""")
    return P


CSS = """
@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;font:9.9pt/1.45 Inter,sans-serif;color:#1d2733}
.page{width:210mm;height:297mm;padding:27mm 16mm 17mm;position:relative;overflow:hidden;break-after:page}
.page:last-child{break-after:auto}
.top{position:absolute;left:0;right:0;top:0;height:18mm;background:#262c38;color:#fff;display:flex;align-items:center;justify-content:space-between;padding:0 16mm}
.logo{height:9.5mm;width:auto}.top span{font-size:8.5pt;color:#d5dbe3}
.foot{position:absolute;left:16mm;right:16mm;bottom:7mm;border-top:.3mm solid #c5ced8;padding-top:1.8mm;display:flex;justify-content:space-between;font-size:7.4pt;color:#51606f}
h1{font-size:27pt;line-height:1.1;margin:0;letter-spacing:-.4pt}.lead{font-size:11.5pt;color:#44525f;margin:1.5mm 0 0;max-width:125mm}
.hero{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:4mm}
.pill{background:#d9822b;color:#fff;font-weight:700;font-size:9pt;padding:1.6mm 3.5mm;border-radius:1mm}
h2{font-size:12.5pt;margin:4.6mm 0 1.6mm;color:#1f6b3a;line-height:1.2}h3{font-size:9.8pt;margin:3.2mm 0 1mm}
.page>h2:first-of-type{margin-top:0}.hero~h2:first-of-type{margin-top:4mm}
p{margin:0 0 1.6mm}ul{margin:0;padding-left:4.2mm}li{margin:0 0 .75mm}.small{font-size:8.5pt;color:#44525f;margin-top:1.2mm}
.two{display:grid;grid-template-columns:1fr 1fr;gap:9mm}
table{width:100%;border-collapse:collapse;font-size:8.9pt;line-height:1.35;table-layout:fixed}
th{text-align:left;background:#e8edf2;font-weight:650;padding:1.1mm 1.7mm;vertical-align:bottom}
td{padding:1mm 1.7mm;border-bottom:.2mm solid #d3dae1;vertical-align:top}td:first-child{font-weight:600}
.dense td{padding:.95mm 1.7mm}
.note,.warn{background:#eef3f8;padding:2.2mm 3mm;border-radius:1mm;font-size:9.2pt}.warn{background:#fdf0e0;margin-top:2.6mm}
figure{margin:2.5mm 0 0;text-align:center}figcaption{font-size:8pt;color:#44525f;margin-top:1mm}
.dwg{width:100%;display:block}.grid{display:grid;grid-template-columns:1fr 1fr;gap:3mm 9mm}
a{color:#1f4e79}.legal{font-size:8pt;color:#44525f;margin-top:6mm;border-top:.2mm solid #d3dae1;padding-top:2mm}.shot{border:.2mm solid #c5ced8}.mech{display:grid;grid-template-columns:113mm 1fr;gap:6mm;align-items:center}.mech figure{margin:0}
.opt{display:grid;grid-template-columns:1fr 88mm;gap:5mm;align-items:start}.opt figure{margin:0}
svg text{font-family:Inter,sans-serif;text-anchor:middle;fill:#1d2733}.t{font-size:9px;font-weight:650}.s{font-size:8px}
.b{fill:#eef2f6;stroke:#51606f;stroke-width:.8}.n{fill:#1f4e79;stroke:#1f4e79}svg text.nt{fill:#fff}
.o{fill:#fde8cf;stroke:#c8761f;stroke-width:.9}.w{fill:none;stroke:#33475b;stroke-width:1}.f{fill:none;stroke:#d9a400;stroke-width:1.5}.xs{font-size:6.3px}
.p{fill:#fff;stroke:#51606f;stroke-width:.7}.pcb{fill:#f7f9fb;stroke:#1d2733;stroke-width:1.2}
.k{fill:#cfe6d5;stroke:#2f7d47;stroke-width:.7}.k2{fill:#dde6ef;stroke:#51606f;stroke-width:.7}
.hole{fill:#fff;stroke:#1d2733;stroke-width:1}.d{fill:none;stroke:#7a8896;stroke-width:.6}
"""


def html():
    ps = pages()
    out = ""
    for i, p in enumerate(ps, 1):
        out += (f'<section class="page"><div class="top">{LOGO}<span>NanoHam 2.0 &nbsp;·&nbsp; {t("Preliminary datasheet", "Datasheet preliminare")}</span></div>{p}'
                f'<div class="foot"><span>DC-Lab &nbsp;·&nbsp; dc-lab.it</span><span>{t("Preliminary, revision", "Preliminare, revisione")} {REV} &nbsp;·&nbsp; {DATE[LANG]}</span>'
                f'<span>{i} / {len(ps)}</span></div></section>')
    return (f'<!doctype html><html lang="{LANG}"><meta charset="utf-8"><title>NanoHam 2.0 {t("preliminary datasheet", "datasheet preliminare")}</title>'
            f"<style>{CSS}</style>{out}</html>")


CHECK = """<script>document.documentElement.dataset.room=[...document.querySelectorAll('.page')].map(p=>{
const f=p.querySelector('.foot').getBoundingClientRect().top,b=Math.max(...[...p.children].filter(e=>e.className!='foot').map(e=>e.getBoundingClientRect().bottom));
return Math.round((f-b)/3.78)}).join(' ')</script>"""
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")


def chrome(*args):
    return subprocess.run([CHROME, "--headless", "--no-sandbox", "--disable-gpu", *args], check=True, capture_output=True, text=True).stdout


for LANG in ("en", "it"):
    pdf = OUT.resolve() / f"NanoHam-2.0-Datasheet-{LANG.upper()}.pdf"
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp) / "datasheet.html"
        src.write_text(html() + CHECK)
        room = [int(n) for n in re.search(r'data-room="([^"]*)"', chrome("--dump-dom", src.as_uri())).group(1).split()]
        print(pdf.name, "free mm above the footer, per page:", room)
        chrome("--no-pdf-header-footer", f"--print-to-pdf={pdf}", src.as_uri())
    if min(room) < 0:
        sys.exit("A page overflows its footer: shorten it.")
