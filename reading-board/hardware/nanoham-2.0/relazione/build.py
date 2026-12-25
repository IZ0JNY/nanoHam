#!/usr/bin/env python3
"""Relazione di progetto NanoHam 2.0, in PDF.

Uso: python3 build.py [cartella_di_uscita]
Servono Chrome o Chromium (CHROME indica un altro percorso) e il font Inter.
img/ contiene ritagli dello schema e dell'immagine della scheda: ritagli.py li rifà se cambiano.
"""
import base64
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
REV, DATE = "1.2", "25 dicembre 2026"
LOGO = (HERE / "logo.svg").read_text()
LANG = "it"


def t(_en, it):
    return it


def img(name, width="100%", cls="sch"):
    data = base64.b64encode((HERE / "img" / f"{name}.png").read_bytes()).decode()
    return f'<img class="{cls}" src="data:image/png;base64,{data}" style="width:{width}">'


def table(head, rows, widths=None, cls=""):
    cols = "".join(f'<col style="width:{w}%">' for w in widths) if widths else ""
    h = "".join(f"<th>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><colgroup>{cols}</colgroup><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def ul(items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def it(x, n=1):
    return f"{x:.{n}f}".replace(".", ",")


D = '<b class="k kd">D</b>'     # dato del costruttore
C = '<b class="k kc">C</b>'     # calcolato
S = '<b class="k ks">S</b>'     # simulato
M = '<b class="k km">M</b>'     # da misurare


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
    b += box(112, 14, 102, 128, t("Divider", "Partitore"), (t("+ buffer MCP6002", "+ buffer MCP6002"), t("+ two-pole filter", "+ filtro a due poli")))
    b += box(6, 156, 82, 30, "T1, T2", (t("LM35 probes", "sonde LM35"),)) + line((88, 171), (112, 171), end=True)
    b += box(112, 156, 102, 30, t("10 kΩ, 1 µF filter", "Filtro 10 kΩ, 1 µF")) + line((214, 171), (258, 171), end=True) + txt(236, 167, "A6 A7")
    b += box(6, 200, 82, 30, "IN1, IN2", (t("jumper JP1, JP2", "ponticelli JP1, JP2"),)) + line((88, 215), (112, 215), end=True)
    b += box(112, 200, 102, 30, t("ESD, filter, LED", "ESD, filtro, LED")) + line((214, 215), (258, 215), end=True) + txt(236, 211, "D6 D7")
    b += box(258, 14, 104, 216, "Arduino", ("Nano ESP32", "", "Wi-Fi", "Bluetooth LE", "USB-C"), "n")
    right = [(14, "MCP4728 + MCP6002", (t("12-bit DAC, gain 2.5", "DAC a 12 bit, guad. 2,5"),), "DAC A, DAC B", "0-5 V", "I²C", 34),
             (62, t("MOSFET + relay", "MOSFET + relè"), ("G6K-2F-Y",), "RL1, RL2", "30 V 1 A", "D8 D9", 34),
             (110, t("Status LEDs", "LED di stato"), (), "OUT1, OUT2", "3,3 V" if LANG == "it" else "3.3 V", "D4 D5", 34)]
    for y, a, s, c, d, p, h in right:
        m = y + h / 2
        b += line((362, m), (406, m), end=True) + txt(384, m - 4, p)
        b += box(406, y, 116, h, a, s) + line((522, m), (546, m), end=True) + box(546, y, 84, h, c, (d,))
    b += line((362, 175), (546, 175), start=True, end=True) + txt(454, 171, t("I²C bus, 4.7 kΩ pull-ups on board", "bus I²C, pull-up da 4,7 kΩ a bordo"))
    b += box(546, 156, 84, 34, "I2C 1, I2C 2", (t("optional modules", "moduli opzionali"),), "o")
    b += line((362, 215), (546, 215), start=True, end=True) + txt(454, 211, "UART D0 D1, 3,3 V" if LANG == "it" else "UART D0 D1, 3.3 V")
    b += box(546, 198, 84, 34, "UART", (t("optional fiber", "fibra opzionale"),), "o")
    y = 262
    b += box(6, y, 82, 34, "VIN", ("9-15 V DC",)) + line((88, y + 17), (112, y + 17), end=True)
    b += box(112, y, 102, 34, t("Fuse 1.6 A + TVS", "Fusibile 1,6 A + TVS")) + line((214, y + 17), (258, y + 17), end=True)
    b += box(258, y, 104, 34, "AP63205", (t("switching, 5 V", "switching, 5 V"),)) + line((362, y + 17), (406, y + 17), end=True) + txt(384, y + 13, "5 V")
    b += box(406, y, 116, 34, "AMS1117-3.3", (t("linear, 3.3 V", "lineare, 3,3 V"),)) + line((522, y + 17), (546, y + 17), end=True)
    b += box(546, y, 84, 34, "POWER", (t("5 V and 3.3 V pins", "pin 5 V e 3,3 V"),))
    b += box(112, 312, 102, 30, "RESET", (t("5-24 V, isolated", "5-24 V, isolato"),)) + line((214, 327), (310, 327), (310, 296), end=True)
    b += txt(318, 324, t("optocoupler: command present = board off", "fotoaccoppiatore: comando presente = scheda spenta"), "start")
    return svg(636, 348, b)


# ---------------------------------------------------------------- calcoli
RB, C1, R2F, C2F = 100e3, 100e-9, 10e3, 1e-6
INGRESSI = [("READ1", 75e3, 5), ("READ2", 1e6, 30), ("READ3, READ4", 470e3, 15)]
F2 = 1 / (2 * math.pi * R2F * C2F)


def filtro(ra):
    r = ra * RB / (ra + RB)
    return r, 1 / (2 * math.pi * r * C1)


def att(ra, f):
    f1 = filtro(ra)[1]
    return -10 * math.log10((1 + (f / f1) ** 2) * (1 + (f / F2) ** 2))


def assestamento(ra, err=0.01):
    a, b, x = filtro(ra)[0] * C1, R2F * C2F, 0.0
    while (a * math.exp(-x / a) - b * math.exp(-x / b)) / (a - b) > err:
        x += 1e-5
    return x * 1e3


def grafico():
    """Risposta in frequenza dei tre tipi di ingresso, calcolata."""
    x0, y0, w, h = 42, 12, 560, 176
    X = lambda f: x0 + w * math.log10(f) / 3
    Y = lambda d: y0 - h * d / 60
    b = ""
    for d in range(0, -61, -10):
        b += f'<path class="grid" d="M{x0} {Y(d)}H{x0 + w}"/>' + txt(x0 - 6, Y(d) + 3, str(d).replace("-", "−"), "end")
    for f in (1, 10, 100, 1000):
        b += txt(X(f), y0 + h + 13, f"{f} Hz")
    for f in (50, 100):
        b += f'<path class="mark" d="M{X(f)} {y0}V{y0 + h}"/>'
    b += txt(X(50) - 4, y0 + h - 6, "50 Hz", "end") + txt(X(100) + 4, y0 + 10, "100 Hz", "start")
    for (n, ra, _), col in zip(INGRESSI, ("#257de0", "#f47230", "#00b894")):
        pts = [10 ** (i / 60) for i in range(181)]
        b += f'<path fill="none" stroke="{col}" stroke-width="1.8" d="M' + "L".join(f"{X(f):.1f} {Y(att(ra, f)):.1f}" for f in pts if att(ra, f) > -60) + '"/>'
    for i, ((n, _, _), col) in enumerate(zip(INGRESSI, ("#257de0", "#f47230", "#00b894"))):
        b += f'<path stroke="{col}" stroke-width="2.4" d="M{x0 + 14} {y0 + h - 44 + 14 * i}h18"/>' + txt(x0 + 38, y0 + h - 41 + 14 * i, n, "start")
    b += txt(x0 + 6, y0 + 10, "dB", "start")
    return svg(626, 206, b)


# ---------------------------------------------------------------- pagine
def pages():
    P = []
    P.append(f"""
<div class="hero"><div><h1>NanoHam 2.0</h1><p class="lead">Scheda di monitoraggio remoto, con software di visualizzazione, controllo e configurazione</p><p class="kind">Relazione di progetto</p></div><div class="pill">PROTOTIPO DA COSTRUIRE</div></div>
<h2>In sintesi</h2>
<p>La NanoHam 2.0 legge tensioni, temperature e contatti a distanza, comanda relè e uscite analogiche e manda i dati al PC via Wi-Fi o fibra ottica. Rispetto alla v1.1 ha due uscite analogiche, due relè, un reset remoto isolato e un'alimentazione che scalda molto meno. Schema e circuito stampato sono finiti e i file di produzione sono pronti.</p>
<p>Le verifiche fatte finora sono calcoli, simulazioni e controlli sui file. <b>La scheda non è ancora stata costruita, quindi nessun valore di questa relazione è misurato.</b> Le simulazioni hanno fatto emergere un solo errore di schema, sui partitori degli ingressi, già corretto. I controlli del circuito stampato, ripetuti dopo le ultime modifiche, non hanno trovato altri errori elettrici.</p>
<p class="small"><b>Revisione 1.2:</b> montaggio completo da JLCPCB e costi aggiornati. <b>Revisione 1.1:</b> controlli ripetuti, componenti esauriti sostituiti, alimentazione del Nano verificata, errore delle uscite analogiche ricalcolato, limiti d'uso aggiunti.</p>
{table(["Grandezza", "Valore di progetto", "Origine"], [
 ["Alimentazione", "9-15 V DC, 5 V interni fino a 2 A, consigliati 1,5 A continui", D + C],
 ["Ingressi analogici", "4, fondo scala 5, 30, 15 e 15 V, disturbo a 50 Hz ridotto di 15-20 dB", C + S],
 ["Uscite analogiche", "2, da 0 a circa 4,95 V, passo 1,25 mV", C + S],
 ["Relè", "2 contatti puliti, 30 V 1 A, scatto garantito fino a 70 °C di bobina", D + S],
 ["Ingressi e uscite digitali", "2 ingressi, contatto pulito o 3,3 V; 2 uscite logiche a 3,3 V", C + S],
 ["Reset remoto", "5-24 V, isolato, distanza sul circuito 2,9 mm", C + S],
 ["Scheda", "100 × 80 mm, 4 strati, processore Arduino Nano ESP32 su zoccoli", "Progetto"],
 ["Costo stimato", "circa 110 dollari, al massimo 130, per 2 schede montate, senza spedizione, IVA e Nano", "Stima"],
], (24, 62, 14))}
<h2>Come leggere i valori</h2>
<div class="keys"><div>{D} <b>Dato del costruttore</b>, preso dal datasheet del componente.</div>
<div>{C} <b>Calcolato</b> con le formule riportate nella relazione.</div>
<div>{S} <b>Simulato</b> con ngspice. I circuiti integrati hanno modelli semplificati.</div>
<div>{M} <b>Da misurare</b> sul prototipo. Oggi non c'è un valore.</div></div>
<h2>Contenuto</h2>
<div class="two toc"><div>1. Scopo e requisiti<br>2. Scelte di progetto<br>3. Architettura<br>4. Alimentazione e reset<br>5. Ingressi analogici e sonde</div>
<div>6. Uscite analogiche<br>7. Ingressi digitali e relè<br>8. Circuito stampato<br>9. Simulazioni e controlli<br>10. Costi, limiti e prove sul prototipo</div></div>""")

    P.append(f"""<h2>1. Scopo e requisiti</h2>
<p>La scheda serve a sorvegliare e comandare apparati elettronici a distanza. Il software sul PC mostra le misure, comanda le uscite e configura la scheda. Il progetto parte dalla v1.1, già in uso, e ne mantiene il processore, i pin delle funzioni esistenti e i moduli esterni.</p>
{table(["Requisito", "Come è soddisfatto"], [
 ["Leggere quattro tensioni senza caricare la sorgente", "Partitori ad alta resistenza seguiti da un operazionale a ingresso CMOS"],
 ["Comandare altri apparati con una tensione", "Due uscite 0-5 V, pilotabili dal programma"],
 ["Accendere piccoli carichi, per esempio una ventola", "Due relè meccanici con contatto pulito, 30 V 1 A"],
 ["Riavviare la scheda da lontano", "Comando isolato 5-24 V che toglie l'alimentazione"],
 ["Ridurre il calore della v1.1", "Regolatore switching al posto del lineare"],
 ["Cablare con comodità", "Morsetti a vite a passo 5,08 mm e una scritta per ogni pin"],
 ["Farla montare in fabbrica", "Componenti scelti dal catalogo JLCPCB/LCSC"],
 ["Sostituire il processore senza saldare", "Arduino Nano ESP32 su zoccoli"],
], (42, 58))}
<h2>Differenze rispetto alla v1.1</h2>
{table(["Parte", "v1.1", "2.0"], [
 ["Regolatore a 5 V", "LM1085, lineare", "AP63205, switching a 1,1 MHz"],
 ["Uscite analogiche", "Nessuna", "2 × 0-5 V, MCP4728 e MCP6002"],
 ["Relè", "Nessuno", "2 × Omron G6K-2F-Y"],
 ["Reset remoto", "Nessuno", "Con fotoaccoppiatore"],
 ["Operazionali di ingresso", "LM358", "MCP6002, stessa piedinatura"],
 ["Carico sulla sorgente, READ1", "15,1 kΩ", "175 kΩ"],
 ["Fattori READ1 / READ2 / READ3-4", "1,51 / 9,87 / 5,02", "1,75 / 11 / 5,7"],
 ["Sonde LM35", "A6 e A7", "A6 e A7, più D2 e D3 leggibili con il Wi-Fi acceso"],
 ["Pull-up I²C", "Sui moduli esterni", "Sulla scheda, 4,7 kΩ"],
 ["Dimensioni", "91 × 58 mm", "100 × 80 mm, 4 strati"],
], (32, 28, 40))}
<div class="note"><b>Difetto trovato nella v1.1.</b> Nei file Gerber della v1.1 il lato di massa dei condensatori da C3 a C8 non è collegato: i filtri degli ingressi e delle sonde quindi non lavorano. Nella 2.0 sono collegati.</div>
<div class="warn"><b>Conseguenza per il programma.</b> I fattori di lettura sono diversi da quelli della v1.1. Firmware e nanoHam Console devono usare quelli della versione di scheda collegata.</div>""")

    P.append(f"""<h2>2. Scelte di progetto</h2>
<p>La tabella riporta le decisioni principali e le alternative scartate.</p>
{table(["Scelta", "Alternativa scartata", "Motivo"], [
 ["Switching AP63205 da 5 V 2 A, non isolato", "Modulo isolato TRACO da 15 W sulla scheda", "Senza il modulo la scheda è più piccola ed economica. L'isolamento, dove serve, lo dà un alimentatore esterno isolato, per esempio un TRACO da 9 V 3 A"],
 ["Ingresso 9-15 V", "10-24 V della prima specifica", "Copre gli alimentatori comuni da 12 V e i 9 V dell'alimentatore isolato"],
 ["DAC MCP4728 a 3,3 V con riferimento interno, più operazionale", "DAC alimentato a 5 V con traslatore di livello", "Si collega al bus I²C a 3,3 V senza altri componenti e non dipende dalla precisione dell'alimentazione"],
 ["Relè meccanici Omron G6K", "Relè allo stato solido (PhotoMOS)", "Contatto pulito senza polarità e scatto udibile"],
 ["Due uscite DAC", "Quattro uscite", "I canali C e D non servivano: il connettore è stato tolto"],
 ["Convertitore interno del Nano per READ1-4", "Convertitore di precisione ADS1115 sulla scheda", "Per le misure precise restano i moduli esterni DFR1184 sul bus I²C"],
 ["Taratura guidata con multimetro", "Riferimento di precisione e taratura automatica a bordo", "Corregge anche i partitori e non aggiunge componenti"],
 ["Morsetti a vite fissi da 5,08 mm", "Morsetti da 3,5 mm; morsetti estraibili", "I primi hanno viti troppo piccole. Con gli estraibili bisognava evitare lo scambio delle spine"],
 ["100 × 80 mm a 4 strati", "Versione compatta 70 × 65 mm", "Spazio per morsetti comodi e scritte leggibili, restando entro 100 × 100 mm"],
 ["Un ponticello per ogni ingresso digitale", "Morsetti a tre poli con uscita 3,3 V", "Due soli fili per ingresso, IN e GND, in entrambi i modi"],
], (27, 27, 46))}
<h2>Componenti sostituiti</h2>
<p>Due codici erano esauriti da JLCPCB. C9 è cambiato perché il codice precedente non era ammesso dal servizio Economic. I sostituti sono equivalenti e hanno la stessa impronta: la disposizione della scheda non cambia.</p>
{table(["Posizione", "Prima", "Ora", "Funzione"], [
 ["D6, D7, D9, D10", "ESD3Z5V0, C727159", "CESD5V0D3, C22643", "Protezione di uscite DAC e ingressi IN1, IN2"],
 ["U12", "EL817S1(C)(TU), C183800", "EL817S1(C)(TU)-F, C2912100", "Fotoaccoppiatore del reset"],
 ["C9", "47 µF 35 V, C72522", "47 µF 35 V, C2895270", "Condensatore di ingresso"],
], (19, 25, 27, 29))}
<h2>Fuori dal progetto</h2>
<p>Non fanno parte della scheda il modulo in fibra ottica TEL0153, i convertitori di precisione DFR1184 e i sensori di corrente INA219 e ACS712. Si collegano ai connettori UART, I²C e READ1. Firmware e nanoHam Console per la 2.0 sono descritti a parte.</p>""")

    P.append(f"""<h2>3. Architettura</h2><figure>{block_diagram()}<figcaption>Schema a blocchi. In arancione i connettori per moduli esterni opzionali.</figcaption></figure>
<p style="margin-top:4mm">Il Nano ESP32 legge gli ingressi, comanda le uscite e parla con il PC. Il bus I²C collega il DAC a bordo (indirizzo 0x60) e gli eventuali moduli esterni: INA219 a 0x40, DFR1184 a 0x48 e 0x49. Gli indirizzi non si sovrappongono.</p>
<h2>Uso dei pin del processore</h2>
{table(["Pin", "Funzione", "Pin", "Funzione"], [
 ["A0, A1, A2, A3", "READ1, READ2, READ3, READ4", "D4, D5", "OUT1, OUT2"],
 ["A4, A5", "I²C SDA, SCL", "D6, D7", "IN1, IN2"],
 ["A6 e D2", "Sonda LM35 T1", "D8, D9", "Relè RL1, RL2"],
 ["A7 e D3", "Sonda LM35 T2", "D0, D1", "UART RX, TX"],
], (17, 40, 13, 30))}
<p class="small">Sul Nano ESP32 i pin A6 e A7 usano il secondo convertitore, condiviso con il Wi-Fi. D2 e D3 usano il primo: collegando le sonde a entrambi, il nuovo firmware le può leggere con il Wi-Fi acceso e quello attuale continua a funzionare. D10-D13, B0 e B1 restano liberi.</p>
<h2>Masse e isolamento</h2>
<p>Il meno di VIN, il meno dei READ e GND sono lo stesso punto. Sono separati dalla massa solo i contatti dei relè e il comando di reset. Verso il PC, la separazione elettrica si ottiene con il collegamento in fibra o in Wi-Fi, non con il cavo USB.</p>""")

    P.append(f"""<h2>4. Alimentazione e reset</h2><figure>{img("alimentazione")}<figcaption>Alimentazione e reset remoto. Lo schema completo è nell'ultima pagina.</figcaption></figure>
<h3>Protezione di ingresso</h3>
<p>Il fusibile F1 da 1,6 A ritardato protegge da corto circuito. Il diodo D11 (SMBJ18A) limita le sovratensioni a circa 29 V {D}, sotto i 32 V massimi di lavoro di U7 {D}. Con la polarità invertita D11 conduce e fa intervenire il fusibile, ma non subito: con un alimentatore che limita a circa 3 A può servire un minuto o più {C}, e intanto D11 scalda. Protegge da un errore breve.</p>
<h3>Regolatore a 5 V</h3>
<p>Ondulazione di corrente nella bobina a 12 V, con L = 4,7 µH e f = 1,1 MHz:</p>
<div class="eq">ΔI = 5 V × (1 − 5/12) / (4,7 µH × 1,1 MHz) = {it(5 * (1 - 5 / 12) / (4.7e-6 * 1.1e6), 2)} A &nbsp; quindi a 2 A il picco è {it(2 + 5 * (1 - 5 / 12) / (4.7e-6 * 1.1e6) / 2, 2)} A {C}</div>
<p>Il picco simulato è 2,29 A, sotto il limite minimo di 2,5 A del regolatore. Un regolatore lineare, da 12 V e con 1 A, dissiperebbe (12 − 5) × 1 = 7 W; l'AP63205 ne dissipa circa 0,24 W {C}.</p>
{table(["Carico sui 5 V", "Assorbimento a 9 V " + S, "A 12 V " + S, "A 15 V " + S, "Calore in U7, a 12 V " + C, "Aumento di temperatura " + C], [
 ["1,0 A", "0,64 A", "0,48 A", "0,38 A", "0,24 W", "+21 °C"],
 ["1,5 A", "–", "–", "–", "0,43 W", "+39 °C"],
 ["2,0 A", "1,29 A", "0,96 A", "0,76 A", "0,69 W", "+61 °C"]], (15, 18, 13, 13, 20, 21))}
<p class="small">Il trattino indica un caso non simulato. Aumento calcolato con 89 °C/W {D}, senza contare il rame della scheda. A 9 V e 2 A il fusibile lavora all'{round(129 / 1.6)} % del suo valore nominale. Per questi due motivi si consigliano 1,5 A in continuo.</p>
<h3>Linea a 3,3 V</h3>
<p>U8 (AMS1117) ricava i 3,3 V dai 5 V e dissipa (5 − 3,3) × I: 0,17 W con 0,1 A e 0,51 W con 0,3 A, cioè da 31 a 46 °C in più {C}. U8 alimenta solo operazionali, DAC, ingressi e moduli esterni, perché il Nano ha il proprio regolatore.</p>
<h3>Nano ESP32 alimentato a 5 V</h3>
<p>Il Nano riceve i 5 V sul pin VIN, come nella v1.1. Arduino consiglia 6-21 V, ma il regolatore a bordo del Nano è un MP2322, che lavora da 3 a 22 V {D}. Per dare 3,3 V a 0,5 A gli bastano circa 3,7 V: a 4,95 V resta oltre 1 V di margine {C}. La scheda non va modificata; il Wi-Fi a piena potenza va provato {M}.</p>
<h3>Reset remoto</h3>
<p>Una tensione su J18 accende il fotoaccoppiatore U12, che porta a massa il piedino EN di U7 e spegne la scheda. Tolto il comando, la scheda riparte. Corrente di comando, con R36 + R37 = 2 kΩ e 1,2 V sul LED:</p>
<div class="eq">I = (5 − 1,2) / 2000 = {it(3.8 / 2)} mA &nbsp;&nbsp;&nbsp; I = (24 − 1,2) / 2000 = {it(22.8 / 2)} mA {C}</div>
<p>Se il Nano è collegato anche via USB resta acceso, perché riceve i 5 V dal PC. Con la sola USB il Nano alimenta tutta la scheda a circa 4,6 V, e sul morsetto VIN possono comparire circa 4 V.</p>""")

    righe = []
    sim = {"READ1": ("−14,9", "−25,2", "52"), "READ2": ("−20,0", "−31,3", "63"), "READ3, READ4": ("−19,2", "−30,5", "61")}
    for n, ra, fs in INGRESSI:
        r, f1 = filtro(ra)
        s = sim[n]
        righe.append([n, f"{fs} V", ("1M" if ra == 1e6 else f"{it(ra / 1e3, 0)}k") + " / 100k", it((ra + RB) / RB, 2).rstrip("0").rstrip(","), it(fs * RB / (ra + RB), 2) + " V",
                      f"{it(f1, 0)} e {it(F2, 0)} Hz", f"{it(att(ra, 50)).replace('-', '−')} / {s[0]}", f"{it(att(ra, 100)).replace('-', '−')} / {s[1]}", f"{it(assestamento(ra), 0)} / {s[2]}"])
    P.append(f"""<h2>5. Ingressi analogici e sonde</h2>
<div class="side"><figure>{img("ingresso")}<figcaption>READ1. Gli altri tre ingressi differiscono solo per la resistenza in alto.</figcaption></figure>
<div><p>Il partitore riduce la tensione, l'MCP6002 la ripete senza assorbire corrente e due filtri tolgono il disturbo. L'operazionale è alimentato a 3,3 V: anche con una tensione troppo alta in ingresso, la sua uscita non supera quella tensione.</p>
<div class="eq">fattore = (Ra + 100k) / 100k<br>f1 = 1 / (2π × (Ra ∥ 100k) × 100 nF)<br>f2 = 1 / (2π × 10 kΩ × 1 µF) = {it(F2)} Hz</div></div></div>
{table(["Ingresso", "Fondo scala", "Partitore", "Fattore", "Tensione all'ADC", "Tagli del filtro", "50 Hz, dB<br>" + C + " / " + S, "100 Hz, dB<br>" + C + " / " + S, "Tempo all'1 %, ms<br>" + C + " / " + S], righe, (10, 8.5, 12, 8, 10, 11.5, 14, 14, 12), "dense inp")}
<figure>{grafico()}<figcaption>Attenuazione calcolata in funzione della frequenza. READ2 e READ3-4 sono quasi sovrapposti.</figcaption></figure>
<h3>L'errore trovato e corretto</h3>
<p>Espressif dichiara valida la misura dell'ESP32-S3 fino a 2,9 V {D}. Con i partitori della v1.1 all'ADC arrivavano 3,31 V su READ1, 3,04 V su READ2 e 2,99 V su READ3 e READ4: READ1, per esempio, era affidabile solo fino a circa 4,4 V. Cambiate quattro resistenze, tutti i fondo scala rientrano nel limite.</p>
<h3>Precisione prima della taratura</h3>
{table(["Contributo", "READ1", "READ2", "READ3, READ4"], [
 ["Resistenze all'1 %, operazionale e temperatura, 300 schede simulate " + S, "±1,0 %", "±2,3 %", "±2,0 %"],
 ["Convertitore del Nano: ±50 mV al suo ingresso " + D + ", riportati al morsetto " + C, "±0,09 V", "±0,55 V", "±0,29 V"],
], (55, 15, 15, 15))}
<p class="small">I due contributi si sommano. La taratura con il multimetro corregge guadagno e scostamento, non la curvatura del convertitore: l'errore che resta è {M}. Sotto 0,05 V su READ1, 0,3 V su READ2 e 0,15 V su READ3-4 la lettura non è attendibile, perché l'uscita dell'operazionale non scende sotto circa 25 mV.</p>""")

    P.append(f"""<h3 style="margin-top:0">Sovratensione</h3>
<p>Con 24 V su READ1, READ3 o READ4 e 48 V su READ2 la corrente resta sotto 0,3 mA e al Nano arrivano 3,27 V {S}: la lettura è sbagliata ma non ci sono danni previsti. Lo stesso vale per una tensione rovesciata pari al fondo scala.</p>
<h3>Sonde di temperatura LM35</h3>
<p>Ogni sonda dà 10 mV per grado e passa da un filtro da 10 kΩ e 1 µF, con taglio a {it(F2)} Hz {C}. In simulazione un passaggio da 25 a 60 °C si legge come 59,9 °C dopo 48 ms {S}. Texas Instruments dichiara la stabilità della LM35 con al massimo 50 pF sull'uscita {D}: con cavi lunghi il comportamento va provato {M}.</p>
<h2 style="margin-top:5mm">6. Uscite analogiche</h2><figure>{img("dac", "88%")}<figcaption>Convertitore MCP4728 e i due operazionali di uscita.</figcaption></figure>
<div class="eq">Vout = codice / 4096 × 2,048 V × (1 + 15k / 10k) = codice × 1,25 mV &nbsp;&nbsp; codice 4000 = 5,00 V nominali {C}</div>
<p>L'operazionale è alimentato a 5,0 V e si ferma a circa 4,95 V {S}. La resistenza da 100 Ω protegge l'uscita, ma con un carico forma un partitore:</p>
{table(["Carico collegato", "Perdita calcolata " + C, "Uscita con 4 V richiesti " + S, "Uscita massima " + S], [
 ["1 MΩ", it(100 * 100 / 1000100, 2) + " %", "4,000 V", "4,954 V"], ["100 kΩ", it(100 * 100 / 100100, 1) + " %", "3,996 V", "4,945 V"],
 ["10 kΩ", it(100 * 100 / 10100, 1) + " %", "3,960 V", "4,858 V"], ["1 kΩ", it(100 * 100 / 1100, 1) + " %", "3,636 V", "4,131 V"]], (22, 24, 30, 24))}
<p style="margin-top:2mm">Le uscite vanno quindi collegate a ingressi ad alta impedenza. Restano stabili anche con 1 µF di capacità {S}, ma il modello usato non dice quanto sono veloci.</p>
<h3>Precisione prima della taratura</h3>
<p>Con 4 V richiesti, la simulazione su 300 casi dà un errore da −3,8 a +4,3 % {S}. Considera il riferimento interno del DAC (2,007-2,089 V {D}), il suo guadagno (±1,25 % {D}), lo scostamento (fino a 20 mV {D}, cioè 50 mV in uscita), la non linearità, l'operazionale e le resistenze. Con tutti gli errori al massimo e nello stesso verso si arriva a circa ±5 % {C}. La taratura corregge guadagno e scostamento.</p>
<p>All'accensione le uscite partono dal valore salvato nella memoria del DAC, che di fabbrica è zero {D}.</p>""")

    P.append(f"""<h2>7. Ingressi digitali e relè</h2>
<div class="side"><figure>{img("in1")}<figcaption>Ingresso IN1. IN2 è uguale.</figcaption></figure><div>
<p><b>Ponticello inserito.</b> Un contatto pulito fra IN e GND chiude l'ingresso a livello basso e accende il LED. Corrente nel contatto:</p>
<div class="eq">3,3 / 2,2k + (3,3 − 1,6) / 5,1k ≈ {it(3.3 / 2.2 + 1.7 / 5.1, 1)} mA {C}</div>
<p><b>Ponticello tolto.</b> L'ingresso accetta un segnale esterno da 0 a 3,3 V. R39 lo tiene basso quando non è collegato nulla. Il LED resta spento.</p>
<p>Il livello attivo è opposto nei due modi, quindi il verso si sceglie per ogni ingresso nel programma.</p></div></div>
{table(["Condizione simulata " + S, "Tensione al Nano", "Lettura"], [
 ["Ponticello, contatto aperto", "3,23 V", "Alto"], ["Ponticello, contatto chiuso con 100 Ω di resistenza", "0,17 V", "Basso"],
 ["Ponticello, contatto umido da 100 kΩ", "3,16 V", "Alto"], ["Senza ponticello, scollegato", "0,00 V", "Basso"],
 ["Senza ponticello, 5 V per errore", "3,90 V, limitati a 0,11 mA", "Alto"],
], (52, 30, 18), "dense")}
<p class="small">Le soglie del Nano sono 0,83 e 2,48 V. Un errore a 12 V scalda il diodo di protezione D9 e va evitato. Dopo rimbalzi di 1,2 ms il livello è stabile entro circa 2 ms.</p>
<p>OUT1 e OUT2 escono direttamente dal Nano, con un LED ciascuna che assorbe 0,33 mA {S}. Possono pilotare un LED o un ingresso logico, non un carico.</p>
<h3>Relè RL1 e RL2</h3>
<div class="side"><figure>{img("rele")}<figcaption>Pilotaggio di RL1. RL2 è uguale.</figcaption></figure><div>
<p>Il MOSFET Q1 comanda la bobina da 237 Ω e 21,1 mA {D}. D12 assorbe la sovratensione allo spegnimento, R47 tiene il relè aperto mentre il Nano si avvia. D14 protegge il contatto dai carichi induttivi.</p>
<p>Il contatto porta 1 A a 30 V {D} con carico resistivo. Non va usato con la tensione di rete.</p></div></div>
<p style="margin-top:3mm">Il relè scatta con almeno l'80 % di 5 V, cioè 4,0 V a 23 °C {D}. Quando la bobina si scalda la sua resistenza cresce e serve più tensione:</p>
{table(["Temperatura della bobina", "Tensione necessaria " + C, "Con alimentazione, 4,95 V", "Solo USB, 4,6 V"], [
 ["25 °C", "4,03 V", "Garantito", "Garantito"], ["60 °C", "4,58 V", "Garantito", "Garantito, al limite"],
 ["70 °C", "4,73 V", "Garantito", "Non garantito"], ["85 °C", "4,97 V", "Non garantito", "Non garantito"]], (25, 25, 27, 23), "dense")}
<p style="margin-top:2mm">Una bobina rimasta accesa a lungo è più calda dell'ambiente: per riaccenderla subito il margine è minore {M}. Un disturbo di 60 µs all'accensione porta nella bobina 2 mA, contro i circa 17 necessari: il relè non scatta {S}. Lo scatto richiede circa 1 ms in simulazione, al massimo 3 ms da datasheet {D}.</p>""")

    P.append(f"""<h2>8. Circuito stampato</h2>
<figure>{img("fronte", "128mm", "")}<figcaption>Lato superiore, vista di progetto. Le scritte sono quelle stampate. Con il servizio Economic il circuito stampato è verde.</figcaption></figure>
<div class="side" style="margin-top:3mm"><figure>{img("retro", "100%", "")}<figcaption>Lato inferiore, con logo e QR code.</figcaption></figure><div>
{table(["Strato", "Uso"], [["1, sopra", "Componenti, segnali, massa"], ["2, interno", "Massa, intero"], ["3, interno", "+5 V, intero"], ["4, sotto", "Segnali, massa"]], (35, 65), "dense")}
{ul(["Connettori verticali, tutti lungo i bordi.", "Quattro fori da 3,2 mm per viti M3.", "Zona senza rame sotto l'antenna del Nano."])}</div></div>
<h3>Correnti e distanze</h3>
{table(["Percorso", "Realizzato", "Corrente ammessa " + C, "Corrente prevista"], [
 ["Ingresso VIN", "Pista da 2,5 mm", "4,6 A", "1,3 A a 9 V con 2 A sui 5 V"],
 ["Contatti dei relè", "Pista da 1,2 mm", "2,7 A", "1 A"],
 ["Reset, lato comando verso scheda", "Almeno 2,9 mm", "–", "Comando fino a 24 V"],
 ["Contatti dei relè verso massa", "Almeno 0,5 mm", "–", "Contatti fino a 30 V"],
], (32, 22, 20, 26), "dense")}
<p class="small">Il condensatore di ingresso è a 2,8 mm dal regolatore, per tenere corto il percorso della corrente di commutazione.</p>""")

    P.append(f"""<h2>9. Simulazioni e controlli</h2>
<p>I circuiti sono stati simulati con ngspice il 25 dicembre 2026. Script e risultati completi sono nella cartella <i>sim</i> del progetto e si possono ripetere.</p>
{table(["Blocco", "Condizioni provate", "Esito " + S], [
 ["Ingressi READ", "Da zero a fondo scala, sovratensione, tensione rovesciata, disturbo a 50 Hz, 300 schede con tolleranze fra 25 e 85 °C", "Partitori corretti. Sovratensioni senza danno"],
 ["Sonde LM35", "Gradino da 25 a 60 °C", "Letti 59,9 °C, assestamento 48 ms"],
 ["Uscite DAC", "Carichi da 1 kΩ a 1 MΩ, fino a 1 µF, tolleranze", "Massimo 4,95 V, stabili. Errore fino a circa ±5 % a 4 V prima della taratura"],
 ["IN1, IN2", "Due modi, contatto sporco, rimbalzi, 5 e 12 V per errore", "Livelli validi, 1,8 mA nel contatto. 12 V da evitare"],
 ["Relè e LED", "Da 0 a 85 °C, 5 V e solo USB, disturbo all'accensione", "Garantiti fino a 70 °C di bobina, 60 °C con sola USB"],
 ["Reset", "Da 3,3 a 24 V, rovesciato, impulso di 100 ms", "Spegne già a 3,3 V, riparte da solo"],
 ["Alimentazione", "9, 12 e 15 V, da 0,3 a 2 A, avvio e gradino di carico", "Ondulazione sotto 10 mV. 5 V pronti in circa 4 ms, valore indicativo"],
], (16, 47, 37), "dense")}
<h3>Quanto valgono le simulazioni</h3>
{ul(["<b>Valori reali:</b> resistenze, condensatori, partitori e filtri.",
 "<b>Modelli semplificati</b>, costruiti sui datasheet: operazionali, diodi, transistor, fotoaccoppiatore, bobina dei relè e switching.",
 "<b>Stimati:</b> compensazione interna dell'AP63205 e induttanza della bobina dei relè. Tempo di avvio e risposta al carico sono quindi indicativi.",
 "<b>Non simulati:</b> Nano e Wi-Fi, disturbi a radiofrequenza, cavi lunghi delle LM35, calore reale."])}
<h2>Controlli sul circuito stampato, ripetuti sulla versione finale</h2>
{table(["Controllo", "Esito"], [
 ["Regole elettriche e di disegno (ERC e DRC, KiCad 9)", "Nessun errore elettrico. Restano avvisi di serigrafia e di libreria"],
 ["Limiti di fabbricazione JLCPCB per 4 strati", "Piste, via, fori, bordo e serigrafia: nessun errore"],
 ["Gerber riletti e confrontati con lo schema", "90 reti: nessuna interrotta, nessuna in corto"],
 ["Collegamento dei piedini", "338 piedini, tutti sulla stessa rete dello schema"],
 ["Impronte, piedinature e polarità", "Coincidono con la libreria JLCPCB, tranne C9, da confrontare. Relè e AP63205 confrontati anche con il datasheet"],
 ["Correnti, calore e isolamento", "Piste sufficienti, reset separato di 2,9 mm"],
 ["Serigrafia, fori, distinta e posizioni", "Coerenti. Fori ad almeno 1,6 mm dal bordo, QR code leggibile. Scritte dei connettori alte almeno 1 mm"],
 ["Verso dei morsetti a vite", "Dal modello 3D i fili entrano dal lato del bordo in tutti e dieci"],
 ["Pin, indirizzi I²C e fattori di lettura", "Coincidono con il firmware 0.7.0, scritto per questa scheda e non ancora provato"],
], (36, 64), "dense")}
<div class="note" style="margin-top:3mm">Questi controlli dicono che il circuito stampato corrisponde allo schema. Non dimostrano che la scheda funzioni: per quello servono le prove sul prototipo del capitolo 10.</div>""")

    P.append(f"""<h2>10. Costi, limiti e prove sul prototipo</h2>
<h3 style="margin-top:0">Costi stimati</h3>
{table(["Voce", "Stima"], [
 ["2 schede montate completamente da JLCPCB, servizio Economic", "circa 110 dollari, al massimo 130"],
], (64, 36))}
<p style="margin-top:2mm">JLCPCB salda tutti i componenti, compresi morsetti, pettini, portafusibile e zoccoli del Nano. A mano si inseriscono solo il Nano, il fusibile e i due ponticelli, senza saldare.</p>
<p class="small">Sono stime, non preventivi. Restano esclusi spedizione, IVA, i due Arduino Nano ESP32, i fusibili e i ponticelli. JLCPCB produce almeno 5 circuiti stampati, quindi ne avanzano 3 vuoti. Nella stima dettagliata fatta su una versione precedente, la voce maggiore era il supplemento per i tipi di componente fuori dal magazzino base, circa 3 dollari per tipo: con poche schede pesa più dei componenti stessi. Il prezzo vero si vede caricando i file.</p>
<h3>Limiti noti</h3>
{ul(["L'alimentazione non è isolata. VIN non va lasciata collegata al contrario. Con apparati ad alta tensione serve un alimentatore isolato.",
 "Gli ingressi READ hanno la massa in comune e leggono solo tensioni positive. L'alta tensione non va mai collegata direttamente: serve un partitore esterno adatto.",
 "Le uscite DAC non raggiungono i 5,00 V e non sono adatte a carichi sotto 10 kΩ.",
 "I 2 A sui 5 V comprendono Nano, relè e tutti i moduli esterni. In continuo si consigliano 1,5 A.",
 "I connettori I²C e UART lavorano a 3,3 V. Un modulo I²C con pull-up verso 5 V non va collegato direttamente.",
 "Il pettine delle LM35 ha l'ordine 5V, GND, OUT, diverso dall'LM35 in contenitore TO-92."])}
<h3>Prima dell'ordine</h3>
{ul(["Anteprima JLCPCB: rotazione di integrati, relè, transistor e diodi, e un'occhiata al verso dei morsetti.",
 "C9 nell'anteprima: il segno + va verso il bordo alto. Il suo codice è nuovo e il disegno JLCPCB non è ancora stato confrontato.",
 "Prezzo del circuito a 4 strati, e disponibilità dei componenti. Il 25 dicembre 2026 JLCPCB aveva tutti i 44 codici, ma va ricontrollata il giorno dell'ordine.",
 "Portafusibile C3131 confrontato con il pezzo vero."])}
<h3>Valori da fissare dopo le prove</h3>
<p>Con il prototipo in mano restano da fissare la precisione dopo la taratura, la corrente disponibile per i moduli esterni e la temperatura massima di lavoro. Le prove della pagina seguente servono a questo.</p>""")

    vuoto = ""
    P.append(f"""<h2>Scheda di prova del prototipo</h2>
<p>Le prove vanno fatte in quest'ordine. Le prime tre senza il Nano negli zoccoli, con alimentatore da banco limitato a 0,3 A. I valori attesi sono calcolati o simulati.</p>
{table(["N.", "Prova", "Atteso", "Misurato " + M], [
 ["1", "Controllo a vista e resistenza fra VIN, 5 V, 3,3 V e GND a scheda spenta", "Nessun corto", vuoto],
 ["2", "Tensione dei 5 V a 9, 12 e 15 V di ingresso, senza carico", "4,95-5,05 V", vuoto],
 ["3", "Tensione dei 3,3 V", "Circa 3,3 V", vuoto],
 ["4", "Consumo con il Nano e il Wi-Fi a piena potenza, alimentatore a 1,6 A", "Nessun riavvio; consumo da rilevare", vuoto],
 ["5", "5 V con carico di 1 A e poi 1,5 A per 30 minuti, stesso limite", "Stabile; U7 circa +21 e +39 °C", vuoto],
 ["6", "Ondulazione dei 5 V a 1,5 A, con oscilloscopio", "Sotto 10 mV", vuoto],
 ["7", "Reset con 5, 12 e 24 V, senza USB", "Spenta con il comando, poi riparte", vuoto],
 ["8", "READ1-4 a 10, 50 e 100 % del fondo scala, prima della taratura", "Entro gli errori del capitolo 5", vuoto],
 ["9", "READ1-4 dopo la taratura con multimetro, da 3 a 5 punti", "Da stabilire", vuoto],
 ["10", "READ1-4 con disturbo a 50 Hz sovrapposto", "−15, −20, −19, −19 dB", vuoto],
 ["11", "DAC A e B a 0, 1, 2,5 e 4 V e al massimo, a vuoto e con 10 kΩ", "Massimo 4,95 V; −1 % con 10 kΩ", vuoto],
 ["12", "IN1 e IN2 con ponticello e contatto, poi senza e con 3,3 V", "3,2 V aperto, 0 V chiuso; 3,3 V", vuoto],
 ["13", "RL1 e RL2: scatto, LED e 20 accensioni della scheda", "Nessuno scatto all'accensione", vuoto],
 ["14", "RL1 e RL2 con un carico di 1 A a 24 V", "Contatto freddo", vuoto],
 ["15", "Sonde LM35 con il cavo vero, Wi-Fi spento e acceso", "Lettura stabile, uguale nei due casi", vuoto],
 ["16", "Moduli I²C e fibra ottica collegati insieme", "Tutti presenti, nessun errore", vuoto],
 ["17", "Un'ora di funzionamento accanto all'apparato da sorvegliare, acceso", "Nessun riavvio, letture stabili", vuoto],
], (6, 45, 28, 21), "dense prove")}
<div class="two" style="margin-top:4mm"><div>Scheda n.: ____________________</div><div>Data e firma: ____________________</div></div>
<h2>Fonti</h2>
<p class="small">Progetto KiCad, distinta e simulazioni della NanoHam 2.0, DC-Lab, stato del 25 dicembre 2026. Datasheet: Diodes AP63205; Omron G6K; MPS MP2322; Microchip MCP4728 (DS22187E) e MCP6002; Espressif ESP32-S3 (tabella di calibrazione dell'ADC); Texas Instruments LM35. Per MCP6002, MP2322, LM35 e diodi i valori vengono dalla documentazione di progetto. Lo schema elettrico completo è nella pagina seguente.</p>""")
    return P


CSS = """
@page{size:A4;margin:0}@page wide{size:A4 landscape;margin:0}*{box-sizing:border-box}body{margin:0;font:9.8pt/1.45 Inter,sans-serif;color:#1d2733}
.page{width:210mm;height:297mm;padding:26mm 16mm 17mm;position:relative;overflow:hidden;break-after:page}
.page:last-child{break-after:auto}.wide{page:wide;width:297mm;height:210mm;padding:22mm 12mm 14mm;text-align:center}
.top{position:absolute;left:0;right:0;top:0;height:17mm;background:#262c38;color:#fff;display:flex;align-items:center;justify-content:space-between;padding:0 16mm}
.logo{height:9.5mm;width:auto}.top span{font-size:8.5pt;color:#d5dbe3}
.foot{position:absolute;left:16mm;right:16mm;bottom:7mm;border-top:.3mm solid #c5ced8;padding-top:1.8mm;display:flex;justify-content:space-between;font-size:7.6pt;color:#51606f}
h1{font-size:27pt;line-height:1.1;margin:0;letter-spacing:-.4pt}.lead{font-size:11.5pt;color:#44525f;margin:1.5mm 0 0}
.hero>div:first-child{max-width:122mm}.kind{font-weight:650;margin:2mm 0 0}.hero{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:5mm}
.pill{background:#a85a10;color:#fff;font-weight:700;font-size:8.5pt;padding:1.6mm 3.5mm;border-radius:1mm;white-space:nowrap}
h2{font-size:13pt;margin:5mm 0 1.8mm;color:#1f6b3a;line-height:1.2}h3{font-size:10pt;margin:3.4mm 0 1mm}
.page>h2:first-of-type{margin-top:0}.hero~h2:first-of-type{margin-top:4mm}
p{margin:0 0 1.7mm}ul{margin:0;padding-left:4.2mm}li{margin:0 0 .8mm}.small{font-size:8.6pt;color:#44525f;margin-top:1.4mm}
.two{display:grid;grid-template-columns:1fr 1fr;gap:9mm}.toc{line-height:1.7}
.keys{display:grid;grid-template-columns:1fr 1fr;gap:1.6mm 8mm;font-size:9pt}
.k{display:inline-block;font-size:7pt;line-height:3.5mm;width:3.7mm;text-align:center;border-radius:.7mm;color:#fff;font-weight:700;margin:0 .3mm;vertical-align:.25mm}
.kd{background:#51606f}.kc{background:#1757ac}.ks{background:#1f6b3a}.km{background:#a85a10}
table{width:100%;border-collapse:collapse;font-size:8.9pt;line-height:1.35;table-layout:fixed}
th{text-align:left;background:#e8edf2;font-weight:650;padding:1.1mm 1.6mm;vertical-align:bottom}
td{padding:1.15mm 1.6mm;border-bottom:.2mm solid #d3dae1;vertical-align:top}td:first-child{font-weight:600}
.inp td{white-space:nowrap}.inp td:first-child{white-space:normal}.dense td{padding:.9mm 1.6mm}.prove td{padding:1.35mm 1.6mm;border:.2mm solid #b9c4cf}.prove td:nth-child(2){font-weight:400}
.note,.warn{background:#eef3f8;padding:2.2mm 3mm;border-radius:1mm;font-size:9.2pt;margin-top:3mm}.warn{background:#fdf0e0;margin-top:2.6mm}
.eq{background:#f4f6f8;border-radius:1mm;padding:1.6mm 3mm;margin:1mm 0 2mm;font-size:9pt}
figure{margin:2mm 0 0;text-align:center}figcaption{font-size:8pt;color:#44525f;margin-top:1mm}.sch{border:.2mm solid #d3dae1;border-radius:1mm}
.side{display:grid;grid-template-columns:1fr 1fr;gap:6mm;align-items:start;margin-bottom:2mm}.side figure{margin:0}
.dwg{width:100%;display:block}
svg text{font-family:Inter,sans-serif;text-anchor:middle;fill:#1d2733}.t{font-size:9px;font-weight:650}.s{font-size:8px}
.b{fill:#eef2f6;stroke:#51606f;stroke-width:.8}.n{fill:#1f4e79;stroke:#1f4e79}svg text.nt{fill:#fff}
.o{fill:#fde8cf;stroke:#c8761f;stroke-width:.9}.w{fill:none;stroke:#33475b;stroke-width:1}
.grid{stroke:#dfe4ea;stroke-width:.6}.mark{stroke:#7a8896;stroke-width:.7;stroke-dasharray:3 2}
"""


def html():
    ps = [("", p) for p in pages()]
    ps.append(("wide", f'<figure style="margin:0">{img("schema", "239mm")}</figure>'))
    out = ""
    for i, (cls, p) in enumerate(ps, 1):
        out += (f'<section class="page {cls}"><div class="top">{LOGO}<span>NanoHam 2.0 &nbsp;·&nbsp; {"Schema elettrico" if cls else "Relazione di progetto"}</span></div>{p}'
                f'<div class="foot"><span>DC-Lab &nbsp;·&nbsp; dc-lab.it</span><span>Revisione {REV} &nbsp;·&nbsp; {DATE} &nbsp;·&nbsp; valori non misurati</span><span>{i} / {len(ps)}</span></div></section>')
    return f'<!doctype html><html lang="it"><meta charset="utf-8"><title>NanoHam 2.0, relazione di progetto</title><style>{CSS}</style>{out}</html>'


CHECK = """<script>onload=()=>{document.documentElement.dataset.room=[...document.querySelectorAll('.page')].map(p=>{
const f=p.querySelector('.foot').getBoundingClientRect().top,b=Math.max(...[...p.children].filter(e=>e.className!='foot').map(e=>e.getBoundingClientRect().bottom));
return Math.round((f-b)/3.78)}).join(' ')}</script>"""
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")


def chrome(*args):
    return subprocess.run([CHROME, "--headless", "--no-sandbox", "--disable-gpu", *args], check=True, capture_output=True, text=True).stdout


if __name__ == "__main__":
    pdf = OUT.resolve() / "NanoHam-2.0-Relazione-di-progetto.pdf"
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp) / "relazione.html"
        src.write_text(html() + CHECK)
        room = [int(n) for n in re.search(r'data-room="([^"]*)"', chrome("--dump-dom", src.as_uri())).group(1).split()]
        print(pdf.name, "mm liberi sopra il piede, pagina per pagina:", room)
        chrome("--no-pdf-header-footer", f"--print-to-pdf={pdf}", src.as_uri())
    if min(room) < 0:
        sys.exit("Una pagina esce dal piede: va accorciata.")
