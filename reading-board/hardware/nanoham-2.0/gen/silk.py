"""Serigrafia: etichette dei connettori leggibili da fuori, riferimenti, barriera del reset, nome della scheda."""

SIZE = 0.8          # sigle dei componenti; le scritte per chi usa la scheda sono almeno 1 mm con tratto 0,15 mm (limiti JLCPCB)
# riferimenti accanto ai componenti; i 0603 in colonna hanno il testo di lato
REFS = {
    "C21": (15.9, 14.75, 0), "C22": (15.9, 22.8, 0), "U4": (18.6, 18.2, 90), "U1": (18.6, 26.6, 90),
    "C12": (41.5, 26.2, 0), "R4": (40, 20.3, 0), "D0": (43.8, 20.45, 0), "U8": (41.8, 36, 90), "L1": (26.2, 32.3, 0),
    "D11": (13, 35.9, 0), "C9": (13.9, 44.9, 0), "R44": (18.4, 32.5, 0), "U7": (16.6, 35.7, 90), "C28": (22.2, 39.4, 0), "C10": (19.8, 43.1, 0),
    "C26": (21.3, 32.3, 90), "C13": (23.1, 40.4, 0), "C11": (23.1, 42.9, 0),
    "U12": (34.2, 57.4, 0), "C23": (25.1, 48.4, 0), "R36": (29.85, 66.7, 90), "R37": (38.55, 66.7, 90), "D8": (34.2, 65.9, 90), "R49": (32.6, 45.0, 0), "R50": (32.6, 46.7, 0),
    "U10": (41.6, 47, 90), "C14": (40.6, 43.7, 0), "C15": (45.8, 41.2, 0), "R29": (41.6, 51.6, 0), "U11": (49.9, 49, 90), "C16": (47.8, 45.4, 0),
    "FB1": (50, 43.2, 0), "R30": (44, 53.2, 0), "R31": (44, 54.9, 0), "R33": (50.8, 53.2, 0), "R34": (50.8, 54.9, 0),
    "R32": (46.1, 57, 0), "R35": (52.4, 57, 0), "D6": (46.4, 59.1, 0), "D7": (52.6, 59.1, 0),
    "R18": (75.1, 30.0, 0), "C8": (75.0, 31.7, 0), "R17": (75.1, 33.4, 0), "C7": (75.0, 35.1, 0), "D18": (62.4, 43.0, 0), "D19": (62.4, 40.6, 0),
    "Q3": (15.4, 54.0, 90), "R53": (11.8, 57.9, 0), "R54": (11.8, 59.6, 0), "Q4": (11.6, 62.7, 90), "R55": (18.3, 62.7, 0), "R56": (18.3, 59.6, 0),
    "R57": (83.4, 70.2, 0), "R58": (89.0, 70.2, 0),
    "RL1": (60.2, 59.9, 0), "RL2": (71.7, 59.9, 0),
    "R45": (80.4, 12.35, 0), "R47": (73.4, 11.1, 0), "Q1": (82, 8.6, 90), "D12": (75.2, 8.6, 0),
    "Q2": (82, 3.6, 90), "D13": (75.2, 3.6, 0),
    "A1": (76.2, 37.6, 0),
}
for a, x in ((("R15", "R16", "C17"), 9.9), (("R20", "R21", "C18"), 27.3)):
    REFS.update({r: (x, 16.4 + 1.7 * j, 0) for j, r in enumerate(a)})
for a, x in ((("R7", "R8", "C19"), 9.9), (("R10", "R11", "C20"), 27.3)):
    REFS.update({r: (x, 24.8 + 1.7 * j, 0) for j, r in enumerate(a)})
for i, (a, b) in enumerate((("R19", "C5"), ("R22", "C6"), ("R9", "C3"), ("R12", "C4"))):
    REFS[a], REFS[b] = (33.6, 14.6 + 3.6 * i, 0), (33.6, 16.3 + 3.6 * i, 0)
for r, x, y, a in (("D9", 79.6, 14.2, 0), ("R38", 73.6, 14.2, 0), ("D20", 79.9, 20.35, 0), ("R39", 75.9, 16.15, 0), ("R41", 75.9, 20.35, 0), ("C24", 72.3, 16.15, 0), ("R59", 72.3, 20.35, 0)):
    REFS[r] = (x, y, a)
    REFS[{"D9": "D10", "R38": "R43", "D20": "D21", "R39": "R40", "R41": "R42", "C24": "C25", "R59": "R60"}[r]] = (x, y + 8, a)
HIDE = ("F1", "D14", "D15", "R48", "R45", "R46", "J1", "J2", "J3", "J4", "J5", "J7", "J8", "J10", "J11", "J13", "J14", "J15", "J16", "J18", "J19", "J20", "J21", "J22", "U2", "U3", "JP1", "JP2",
        "D1", "D2", "D3", "D4", "D16", "D17", "R23", "R24", "R51", "R52", "R25", "R26", "H1", "H2", "H3", "H4")


STRETTO = 0.84        # caratteri stretti dove lo spazio manca, alti sempre 1 mm


def draw(label, seg, moveref, hide, SILK):
    for r, p in REFS.items():
        moveref(r, *p, size=SIZE)
    for r in HIDE:
        hide(r)
    for i in range(4):                                         # ingresso a sinistra, massa a destra
        x = 13.6 + 11.45 * i
        label("+", x - 3.9, 12.0, 1.2); label(f"READ{i + 1}", x, 12.0, 1.0); label("-", x + 3.9, 12.0, 1.2)
        label(f"MAX {(5, 30, 15, 15)[i]}V", x, 13.45, 1.0, w=STRETTO)
    label("TEST ADC", 59.1, 12.8, 1.0)
    for i in range(4):
        label(f"A{i}", 55.2, 2.3 + 2.54 * i, 1.0); label("GND", 63.3, 2.3 + 2.54 * i, 1.0)
    for n, y in ((1, 12.1), (2, 22.4)):                        # sonde LM35, con il termometro
        label(f"LM35 T{n}", 4.4, y - 2.25, 1.0)
        for i, t in enumerate(("5V", "GND", "OUT")):
            label(t, 4.1, y + 2.54 * i, 1.0, just=-1)
        x, y = 8.05, y + 4.6
        seg(x, y, x + 0.01, y, SILK, 1.4)
        seg(x, y, x, y - 2.6, SILK, 0.25)
        for a, b in (((-0.5, -0.5), (-0.5, -3.3)), ((0.5, -0.5), (0.5, -3.3)), ((-0.5, -3.3), (-0.25, -3.65)), ((0.5, -3.3), (0.25, -3.65)), ((-0.25, -3.65), (0.25, -3.65))):
            seg(x + a[0], y + a[1], x + b[0], y + b[1], SILK, 0.15)
    label("F1 FUSE", 5.6, 31.2, 1.0); label("5x20 1.6A T", 5.6, 32.8, 1.0)
    for y, t in ((14.4, "IN1"), (26.2, "IN2")):
        label(t, 87.1, y - 2.54, 1.0); label("GND", 87.1, y + 2.54, 1.0)
        label("MAX", 87.1, y - 0.75, 1.0, w=STRETTO); label("24V", 87.1, y + 0.75, 1.0, w=STRETTO)
    label("DIGI IN MAX 24V", 92.8, 33.7, 1.0)
    # bordo destro: due file di pettini, ogni piedino ha la sua scritta a sinistra e ogni pettine il suo titolo sopra
    for x, y, title, pins in ((91.2, 39.4, "I2C 1", "5V 3V3 GND SCL SDA"), (97.9, 39.4, "I2C 2", "5V 3V3 GND SCL SDA"),
                                  (91.2, 55, "POWER", "5V GND"), (97.9, 55, "POWER", "3V3 GND"),
                                  (97.9, 63, "UART", "TX RX")):
        label(title, x - 1.4, y - 2.2, 1.0)
        for i, t in enumerate(pins.split()):
            label(t, x - 1.5, y + 2.54 * i, 1.0, just=1)
    label("DIGI OUT 3.3V", 87.8, 72.3, 1.0)
    for i in range(2):
        label(f"OUT{i + 1}", 85.0, 74.5 + 2.54 * i, 1.0, just=1); label("GND", 90.5, 74.5 + 2.54 * i, 1.0, just=-1)
    # bordo basso
    label("+", 15.66, 68.0, 1.2); label("-", 20.74, 68.0, 1.2); label("VIN 9-15V", 18.2, 66.3, 1.2)
    label("+", 30.7, 77.2, 1.2); label("-", 37.4, 77.2, 1.2); label("RESET", 34.2, 73.6, 1.0); label("5-24V", 34.2, 75.0, 1.0)
    label("DAC 0-5V", 48.0, 66.2, 1.2)
    for x, t in ((42.9, "DAC A"), (48.0, "DAC B"), (53.1, "GND")):
        label(t, x, 68.0, 1.0, w=STRETTO)
    for i, x in enumerate((57.8, 69.3)):
        label(f"RL{i + 1}", x, 66.0, 1.2); label("30V 1A", x, 67.7, 1.0, w=STRETTO)
    def frame(x1, y1, x2, y2):
        for a, b in (((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))):
            seg(*a, *b, SILK, 0.15)
    frame(77.05, 46.2, 86.5, 68.2); label("LED", 81.8, 47.5, 1.2)
    for i, t in enumerate(("IN1", "IN2", "OUT1", "OUT2", "RL1", "RL2")):
        label(t, 80.55, 49.8 + 2.7 * i + 1.6 * (i // 2), 1.0, just=1, w=STRETTO)
    for y in (54.65, 61.65):                                     # stacco fra le coppie
        seg(77.05, y, 86.5, y, SILK, 0.15)
    # ponticelli: un riquadro per ognuno intorno ai due piedini, la legenda accanto
    label("JUMPERS", 59.2, 45.0, 1.0); frame(55.2, 46.1, 75.6, 53.3)
    for y, *t in ((47.3, "ON =", "INT 3.3V"), (50.6, "OFF = EXT", "3.3-24V")):
        for k in range(2):
            label(t[k], 59.2, y + 1.45 * k, 1.0, w=STRETTO)
    for i, y in enumerate((47.9, 51.5)):
        label(f"JP{i + 1} IN{i + 1}", 69.5, y, 1.0, just=1, w=STRETTO); frame(69.85, y - 1.3, 75.1, y + 1.3)
    label("5V ON", 47.8, 19.0, 1.0)
    label("NanoHam 2.0", 55.4, 33.0, 1.7)
    label("NanoHam 2.0", 32.0, 36.6, 2.6, back=True)
    for x in (28.7, 39.7):                                 # barriera del reset remoto
        for i in range(4):
            seg(x, 59.6 + 2 * i, x, 60.8 + 2 * i, SILK, 0.2)
