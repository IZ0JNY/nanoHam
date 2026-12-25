# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""nanoHam Console: one NanoHam over the optical fiber, in a normal desktop window (Tkinter, part of Python).
No web server and no Streamlit: the only package needed besides Python is pyserial. Italian or English.

    python -m nanoham_pc            (or double click «Avvia nanoHam Console.bat»)

Pages: Misure (link state, one tile per channel, the outputs), Controlli (outputs, relays, DAC, inputs), Grafici,
Configurazione, Calibrazione (with a reference multimeter), Log, Analisi.
The core (link.py) has no GUI code: EMELab's nanoHam tab uses the same one."""
from __future__ import annotations

import dataclasses
import math
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk

import nanoham_pc
from nanoham_pc import i18n, link, settings
from nanoham_pc.i18n import T

OK, WARN, BAD, OFF = "#2f9e44", "#f08c00", "#e03131", "#868e96"
DEMO_COLOR = "#e8590c"            # as in EMELab: values that are not real measurements
BG, CARD, TEXT, MUTED = "#ffffff", "#ffffff", "#31333f", "#6c7280"
SIDE = "#f0f2f6"                  # sidebar, as EMELab (Streamlit light theme)
ACCENT = "#ff4b4b"                # selected tab, primary buttons
LINE = "#e6e9ef"                  # thin borders and rules
GROUP = "#1c7ed6"                 # rule under the NanoHam name above the tiles
FONT = "Segoe UI"
ALARM_BG = "#ffe3e3"              # tile background while its measurement is in alarm
LINK_COLOR = {"LINK": OK, "NO DATA": WARN, "ERRORE": BAD, "NO PORTA": OFF, "SPENTA": OFF}
LINK_TEXT = {"LINK": "dati in arrivo dalla fibra",
             "NO DATA": "porta aperta ma nessun dato da più di 1 s: controlla fibra, moduli TEL0153 e NanoHam",
             "ERRORE": "porta COM non aperta",
             "NO PORTA": "scegli la porta COM in Configurazione",
             "SPENTA": "lettura spenta in Configurazione"}
LINK_TEXT_WIFI = {"LINK": "dati in arrivo dal Wi-Fi",
                  "NO DATA": "collegata ma nessun dato da più di 1 s",
                  "ERRORE": "NanoHam non raggiungibile in Wi-Fi",
                  "NO PORTA": "scrivi l'indirizzo della NanoHam in Configurazione",
                  "SPENTA": "lettura spenta in Configurazione"}
WIFI_STATE_TEXT = {"OFF": "spento", "NOSSID": "manca la rete", "CONNECTING": "si sta collegando",
                   "OK": "collegata"}
MODE_TEXT = {"FIBER": "Solo fibra", "WIFI": "Solo Wi-Fi", "BOTH": "Fibra e Wi-Fi"}
TAB_MEAS, TAB_CTRL, TAB_GRAPH, TAB_CFG, TAB_CAL, TAB_LOG, TAB_AN = range(7)       # order of the pages
DAC_MODE_TEXT = {"MAN": "Manuale", "PROP": "Proporzionale", "THR": "Soglia"}
DAC_FIELDS = {"PROP": ("Ingresso da", "Ingresso a", "Uscita da (V)", "Uscita a (V)"),
              "THR": ("Soglia", "Isteresi", "Uscita sotto (V)", "Uscita sopra (V)")}
CAL_WHERE = {"1": "ADC di precisione, AIN1", "2": "READ2 (A1)", "3": "READ3 (A2)", "4": "READ4 (A3)",
             "5": "temperatura, sonda LM35", "6": "temperatura, sonda LM35", "C": "corrente, sensore ACS712",
             "9": "READ1 (A0)", "A": "DAC A", "B": "DAC B"}
A0_AMP_NAME, A0_VOLT_NAME = "I A0 (ACS712)", "READ1 (A0)"
GRAPH_MIN = [1, 5, 15, 30, 60]
# chart types that suit time series of measurements (pie charts and the like make no sense here)
GRAPH_TYPES = [("line", "Linee"), ("step", "Gradini"), ("points", "Punti"), ("area", "Area"), ("bars", "Barre")]
GRAPH_TYPE_NAME = dict(GRAPH_TYPES)
BAR_BINS = 40                      # «Barre»: the time window split in this many columns (mean of each)


def tint(color: str, f: float = 0.78) -> str:
    """The colour mixed with white (Tk canvases have no transparency): for filled areas."""
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(int(c + (255 - c) * f) for c in (r, g, b))


def bins_of(pts: list[tuple[float, float]], t0: float, t1: float, n: int = BAR_BINS) -> list[float | None]:
    """Mean value in each of n equal time slices of [t0, t1] (None where there is no data)."""
    sums, cnt = [0.0] * n, [0] * n
    span = (t1 - t0) or 1.0
    for t, v in pts:
        k = int((t - t0) / span * n)
        if 0 <= k < n:
            sums[k] += v
            cnt[k] += 1
    return [sums[k] / cnt[k] if cnt[k] else None for k in range(n)]


PALETTE = ["#1971c2", "#e03131", "#2f9e44", "#f08c00", "#7048e8", "#0c8599", "#c2255c", "#5c940d"]

# channel editor: field, header, entry width (characters); "check" / "combo" are not text entries
CH_FIELDS = [("n", "CH", 4), ("name", "Nome", 15), ("kind", "Tipo", 7), ("unit", "Unità", 5),
             ("scale", "Rapporto", 8), ("offset", "Offset", 7), ("decimals", "Decimali", 4),
             ("full_scale", "Fondo scala", 7), ("alarm_min", "Allarme sotto", 7), ("alarm_max", "Allarme sopra", 7),
             ("alarm_nodata", "Allarme NO DATA", 0), ("on_text", "Testo ON", 6), ("off_text", "Testo OFF", 6),
             ("alarm_state", "Allarme se", 5), ("tag", "Etichetta", 7), ("enabled", "Attivo", 0),
             ("color", "Colore", 0)]
CHECKS = ("alarm_nodata", "enabled")
COMBOS = {"kind": ["analog", "logic"], "alarm_state": ["", "ON", "OFF"]}


# ---------------------------------------------------------------- pure helpers (tested)
def cell_text(ch: link.Channel, k: str) -> str:
    v = getattr(ch, k)
    if isinstance(v, bool):
        return "sì" if v else "no"
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


def set_cell(ch: link.Channel, k: str, text: str) -> str | None:
    """Writes the text typed in a field into the channel; returns an error message or None."""
    t = str(text).strip()
    cur = getattr(link.Channel(ch.n), k)
    try:
        if k in ("alarm_min", "alarm_max"):
            setattr(ch, k, None if t == "" else float(t.replace(",", ".")))
        elif k in CHECKS:
            setattr(ch, k, t.lower() in ("sì", "si", "s", "yes", "y", "1", "true", "x", "on"))
        elif k == "kind":
            if t not in ("analog", "logic"):
                return "Tipo: «analog» o «logic»"
            ch.kind = t
        elif k == "alarm_state":
            ch.alarm_state = t.upper() if t.upper() in ("ON", "OFF") else ""
        elif k == "n":
            n = int(t)
            if not 1 <= n <= 99:
                return T("CH da 1 a 99")
            ch.n = n
        elif isinstance(cur, int):
            setattr(ch, k, int(t))
        elif isinstance(cur, float):
            setattr(ch, k, float(t.replace(",", ".")))
        else:
            setattr(ch, k, t)
    except ValueError:
        return f"«{text}» {T('non è un numero')}"
    if k == "name" and not ch.name:
        ch.name = f"CH{ch.n}"
    return None


def dac_to_board(d: link.DacSet, c: link.Channel | None) -> link.DacSet:
    """From what the user types (units shown for the channel) to the board's units (what the channel sends)."""
    if d.mode == "MAN" or c is None or c.logic:
        return d
    if not c.scale or (c.scale < 0 and d.mode == "THR"):
        raise ValueError("il rapporto di questo canale deve essere positivo")
    a, b, lo, hi = d.p
    b = (b - c.offset) / c.scale if d.mode == "PROP" else b / c.scale
    return dataclasses.replace(d, p=((a - c.offset) / c.scale, b, lo, hi))


def dac_to_shown(d: link.DacSet, c: link.Channel | None) -> link.DacSet:
    if d.mode == "MAN" or c is None or c.logic:
        return d
    a, b, lo, hi = d.p
    return dataclasses.replace(d, p=(a * c.scale + c.offset, b * c.scale + (c.offset if d.mode == "PROP" else 0), lo, hi))


def dac_text(d: link.DacSet, c: link.Channel | None) -> str:
    """One line that says what a DAC output is doing, in the channel's shown units."""
    if d.mode == "MAN":
        return f"{T('Manuale')} · {d.value:.3f} V"
    a, b, lo, hi = dac_to_shown(d, c).p
    name = c.name if c else f"CH{d.ch}"
    u = f" {c.unit}" if c and c.unit and not c.logic else ""
    if d.mode == "PROP":
        return f"{T('Proporzionale')} · {name} {a:g} … {b:g}{u} → {lo:g} … {hi:g} V"
    return f"{T('Soglia')} · {name} > {a:g}{u} → {hi:g} V, ≤ {a - b:g}{u} → {lo:g} V"


def default_graphs(b: link.Board) -> list[dict]:
    """One graph per unit (kV, V, °C, A, states) with the active channels."""
    groups: dict[str, list] = {}
    for c in b.channels:
        if c.enabled:
            groups.setdefault("stati" if c.logic else (c.unit or "valore"), []).append(c.n)
    return [{"title": u, "series": ser, "height": 200 if u == "stati" else 260} for u, ser in groups.items()]


def nice_range(lo: float, hi: float, min_span: float = 0.0) -> tuple[float, float]:
    """Y range with a margin; at least min_span wide (so the last digit of a steady value does not fill the
    chart); never below zero when all values are ≥ 0."""
    span = max(hi - lo, min_span)
    if span <= 0:
        span = abs(lo) * 0.1 or 1.0
    mid = (lo + hi) / 2
    a, b = mid - span / 2 * 1.16, mid + span / 2 * 1.16
    if lo >= 0 > a:
        a, b = 0.0, b - a
    return a, b


def tick_fmt(lo: float, hi: float) -> str:
    """Format of the Y labels with enough decimals to tell the 5 ticks apart (2.995, 3.030… not 3, 3, 3)."""
    step = (hi - lo) / 4
    dec = 0 if step >= 10 else max(0, min(6, int(-math.floor(math.log10(step))) + 1)) if step > 0 else 0
    return f"{{:.{dec}f}}"


def round_rect(cv: tk.Canvas, x1, y1, x2, y2, r=8, **kw):
    """A rectangle with rounded corners on a canvas (a smoothed polygon)."""
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2, x1, y2,
           x1, y2 - r, x1, y1 + r, x1, y1]
    return cv.create_polygon(pts, smooth=True, **kw)


def link_label(on_wifi: bool, w: dict | None) -> str:
    """«LINK OPTICAL», «LINK Wi-Fi», or «LINK OPTICAL + Wi-Fi» when read on the fiber while the NanoHam is also
    connected to the Wi-Fi network (so another PC can read it there)."""
    if on_wifi:
        return "LINK Wi-Fi"
    if w and w["mode"] == "BOTH" and w["state"] == "OK":
        return "LINK OPTICAL + Wi-Fi"
    return "LINK OPTICAL"


def signal_look(rssi: int) -> tuple[int, str, str]:
    """dBm → (bars 0..4, colour, word) as in the network list."""
    bars = link.signal_bars(rssi)
    col = OK if bars >= 3 else (WARN if bars == 2 else BAD)
    word = ("molto debole", "debole", "discreto", "buono", "ottimo")[bars]
    return bars, col, word


def draw_bars(cv: tk.Canvas, rssi: int | None):
    """Four signal bars, as on a phone (grey when unknown)."""
    cv.delete("all")
    bars, col, _ = signal_look(rssi) if rssi is not None else (0, OFF, "")
    for i in range(4):
        h = 5 + i * 4
        cv.create_rectangle(3 + i * 6, 18 - h, 7 + i * 6, 18, outline="", fill=col if i < bars else "#dee2e6")


class Btn(tk.Frame):
    """A flat button as in EMELab: red with white text for the main action, white with a thin grey border
    otherwise. The border is a 1-pixel frame around the button: on Windows a tk.Button draws no coloured border."""

    def __init__(self, master, text: str, command=None, width: int = 0, primary: bool = False):
        bg, fg, act = (ACCENT, "#fff", "#e03e3e") if primary else ("#fff", TEXT, "#f1f3f6")
        super().__init__(master, bg=ACCENT if primary else "#c9cdd6", padx=1, pady=1)
        self.btn = tk.Button(self, text=text, command=command, bg=bg, fg=fg, activebackground=act,
                             activeforeground=fg, relief="flat", bd=0, highlightthickness=0,
                             font=(FONT, 10, "bold" if primary else "normal"), padx=12, pady=3, cursor="hand2")
        if width:
            self.btn.configure(width=width)
        self.btn.pack(fill="both", expand=True)

    def configure(self, cnf=None, **kw):
        if "state" in kw:                                    # state goes to the button, the rest to the frame
            self.btn.configure(state=kw.pop("state"))
        return super().configure(cnf, **kw) if (cnf or kw) else None

    config = configure


class TabBar(tk.Frame):
    """Tabs as in EMELab: a symbol and a word, the selected one in red and underlined; a thin rule below.
    select(i) and index("current") as in ttk.Notebook."""

    def __init__(self, master, body: tk.Frame, on_change=None):
        super().__init__(master, bg=BG)
        self.body, self.on_change = body, on_change
        self.row = tk.Frame(self, bg=BG)
        self.row.pack(anchor="w")
        tk.Frame(self, bg=LINE, height=1).pack(fill="x")
        self.tabs, self.pages, self.cur = [], [], 0

    def add(self, page: tk.Widget, text: str, icon: str, icon_color: str):
        i = len(self.tabs)
        f = tk.Frame(self.row, bg=BG, cursor="hand2")
        f.pack(side="left", padx=(0, 22))
        ic = tk.Label(f, text=icon, bg=BG, fg=icon_color, font=(FONT, 11))
        ic.pack(side="left")
        lb = tk.Label(f, text=text, bg=BG, fg=TEXT, font=(FONT, 11))
        lb.pack(side="left", padx=(4, 0), pady=(6, 6))
        bar = tk.Frame(f, bg=BG, height=2)
        bar.place(relx=0, rely=1.0, relwidth=1.0, anchor="sw")
        for w in (f, ic, lb):
            w.bind("<Button-1>", lambda e, i=i: self.select(i))
        self.tabs.append((lb, bar))
        self.pages.append(page)
        if i == 0:
            self.select(0)

    def select(self, i: int):
        self.cur = i
        for k, ((lb, bar), pg) in enumerate(zip(self.tabs, self.pages)):
            lb.configure(fg=ACCENT if k == i else TEXT)
            bar.configure(bg=ACCENT if k == i else BG)
            if k == i:
                pg.pack(in_=self.body, fill="both", expand=True)
            else:
                pg.pack_forget()
        if self.on_change:
            self.on_change(i)

    def index(self, _what="current") -> int:
        return self.cur


class Tile(tk.Canvas):
    """One measurement as in EMELab: rounded card with a coloured border, big coloured value with a smaller unit,
    a bar towards full scale, a line of notes. A logic state is a pill: filled when ON, outlined when OFF."""

    H = 112

    def __init__(self, master, title: str, tag: str = ""):
        super().__init__(master, height=self.H, width=170, bg=BG, highlightthickness=0)
        self.title, self.tag = title, tag
        self.st = dict(value="—", unit="", color=OFF, pct=None, note="", note_color=MUTED, alarm=False,
                       pill=None, lit=False)
        self.bind("<Configure>", lambda e: self.draw())

    def show(self, **kw):
        if any(self.st.get(k) != v for k, v in kw.items()):
            self.st.update(kw)
            self.draw()

    def draw(self):
        self.delete("all")
        st, w, h = self.st, max(60, self.winfo_width()), self.H
        col = st["color"]
        fill = ALARM_BG if st["alarm"] else CARD
        bw = 3 if st["alarm"] else 2
        round_rect(self, bw / 2 + 1, bw / 2 + 1, w - bw / 2 - 1, h - bw / 2 - 1, 9, fill=fill, outline=col, width=bw)
        x = 13
        right = w - 10
        if self.tag:                                          # e.g. «15 bit» on the I2C precision ADC channels
            t = self.create_text(right - 5, 15, anchor="ne", text=self.tag, font=(FONT, 8, "bold"), fill="#1864ab")
            bx = self.bbox(t)
            round_rect(self, bx[0] - 5, bx[1] - 2, bx[2] + 5, bx[3] + 2, 4, fill="#e7f5ff", outline="")
            self.tag_raise(t)
            right = bx[0] - 10
        self.create_text(x, 16, anchor="w", text=self._fit(self.title, right - x, (FONT, 9)), font=(FONT, 9),
                         fill=MUTED)
        if st["pill"] is not None:                           # logic state
            t = self.create_text(x + 12, 50, anchor="w", text=st["pill"], font=(FONT, 16, "bold"),
                                 fill="#fff" if st["lit"] else col)
            bx = self.bbox(t)
            round_rect(self, bx[0] - 12, 32, bx[2] + 12, 68, 9, fill=col if st["lit"] else fill, outline=col, width=2)
            self.tag_raise(t)
        else:
            t = self.create_text(x, 50, anchor="w", text=st["value"], font=(FONT, 21, "bold"), fill=col)
            if st["unit"]:
                self.create_text(self.bbox(t)[2] + 5, 55, anchor="w", text=st["unit"], font=(FONT, 11, "bold"),
                                 fill=col)
            if st["pct"] is not None:
                round_rect(self, x, 76, w - 13, 81, 2, fill="#eceef2", outline="")
                if st["pct"] > 0:
                    round_rect(self, x, 76, x + max(5, (w - 13 - x) * st["pct"]), 81, 2, fill=col, outline="")
        self.create_text(x, h - 17, anchor="w", text=self._fit(st["note"], w - 2 * x, (FONT, 8)), font=(FONT, 8),
                         fill=st["note_color"])

    def _fit(self, text: str, width: float, font) -> str:
        """The text cut with «…» so it stays inside the card."""
        t = self.create_text(-1000, -1000, text=text, font=font, anchor="w")
        while text and self.bbox(t)[2] - self.bbox(t)[0] > width:
            text = text[:-2] + "…" if len(text) > 2 else ""
            self.itemconfigure(t, text=text)
        self.delete(t)
        return text


class LinkCard(tk.Canvas):
    """The link state as in EMELab: rounded card with a coloured outline and a thick coloured left edge."""

    def __init__(self, master):
        super().__init__(master, height=96, width=500, bg=BG, highlightthickness=0)
        self.lines: list[tuple[str, str, tuple]] = []
        self.head = ("", "", OFF)
        self.color = OFF
        self.bind("<Configure>", lambda e: self.draw())

    def show(self, name: str, state: str, color: str, lines: list[tuple[str, str, tuple]]):
        new = ((name, state, color), lines)
        if new != (self.head, self.lines):
            self.head, self.lines, self.color = (name, state, color), lines, color
            self.draw()

    def draw(self):
        self.delete("all")
        w = max(200, self.winfo_width())
        h = 44 + 19 * len(self.lines)
        self.configure(height=h + 4)
        round_rect(self, 2, 2, w - 2, h, 9, fill=CARD, outline=self.color, width=2)
        round_rect(self, 2, 2, 12, h, 6, fill=self.color, outline="")
        self.create_rectangle(8, 3, 13, h - 1, fill=CARD, outline="")
        name, state, col = self.head
        t = self.create_text(22, 22, anchor="w", text=name, font=(FONT, 13, "bold"), fill=TEXT)
        self.create_text(self.bbox(t)[2] + 8, 22, anchor="w", text=f"● {state}", font=(FONT, 12, "bold"), fill=col)
        y = 46
        for text, color, font in self.lines:
            self.create_text(22, y, anchor="w", text=text, font=font, fill=color)
            y += 19


class Scrollable(tk.Frame):
    """A frame with a vertical scrollbar (for the long Settings page)."""

    def __init__(self, master):
        super().__init__(master, bg=BG)
        self.cv = tk.Canvas(self, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.cv.yview)
        self.inner = tk.Frame(self.cv, bg=BG)
        self.inner.bind("<Configure>", lambda e: self.cv.configure(scrollregion=self.cv.bbox("all")))
        self.cv.create_window((0, 0), window=self.inner, anchor="nw")
        self.cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.cv.pack(side="left", fill="both", expand=True)


# ---------------------------------------------------------------- the window
class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.cfg = settings.load()
        i18n.LANG = self.cfg.get("lang") if self.cfg.get("lang") in i18n.LANGS else "it"
        if "graphs" not in self.cfg:
            self.cfg["graphs"] = default_graphs(self.cfg["board"])
        self.alarms_on: dict[int, bool] = {}
        self._g_bound: set[str] = set()                # chart header tags already bound to a click
        self.alarm_arm = link.AlarmArm()               # no alarms at start-up until the link is steady
        self._armed_link = None
        self._renaming = False
        root.geometry("1600x900")
        root.minsize(900, 600)
        root.configure(bg=BG)
        self._style()
        self._auto_port()
        self._build()
        self.apply()
        self._tick()
        self._tick_graphs()
        root.protocol("WM_DELETE_WINDOW", self.close)

    # ---- settings / readers
    @property
    def board(self) -> link.Board:
        return self.cfg["board"]

    def rd(self):
        b = self.board
        return link.reader(b.link, b.baud) if b.enabled and b.configured else None

    def apply(self):
        b = self.board
        want = {b.link} if b.enabled and b.configured else set()
        if b.link != self._armed_link:                   # another port/host: quiet alarms again until it is steady
            self._armed_link = b.link
            self.alarm_arm.reset()
        for p in link.active_ports():
            if p not in want:
                link.stop_reader(p)
        if want:
            link.reader(b.link, b.baud)
        link.logger().configure([b], self.cfg["log_dir"] if self.cfg["log_on"] else None, self.cfg["log_every_s"])

    def save(self):
        try:
            settings.save(self.cfg)
        except Exception as e:
            messagebox.showwarning("nanoHam Console", f"{T('Impostazioni non salvate')}: {e}")
        self.apply()

    def close(self):
        for p in link.active_ports():
            link.stop_reader(p)
        self.root.destroy()

    # ---- look
    def _style(self):
        s = ttk.Style(self.root)
        try:
            s.theme_use("vista" if sys.platform == "win32" else "clam")
        except tk.TclError:
            pass
        s.configure("H.TLabel", font=(FONT, 15, "bold"), background=BG, foreground=TEXT)
        s.configure("Muted.TLabel", foreground=MUTED, background=BG)
        s.configure("TCheckbutton", background=BG)

    def _build(self):
        """The whole window; called again when the language changes."""
        for w in self.root.winfo_children():
            w.destroy()
        self._tiles_sig = None
        self._build_sidebar()
        main = tk.Frame(self.root, bg=BG)
        main.pack(side="left", fill="both", expand=True, padx=(28, 20), pady=(18, 10))
        tk.Label(main, bg=BG, fg=MUTED, font=(FONT, 10), anchor="w",
                 text=T("Le misure della NanoHam in fibra ottica o in Wi-Fi: tensioni, correnti, temperature, PTT e "
                        "altri stati logici, uscite, relè e DAC.")).pack(fill="x", pady=(0, 10))
        body = tk.Frame(main, bg=BG)
        self.nb = TabBar(main, body)
        self.nb.pack(fill="x")
        body.pack(fill="both", expand=True, pady=(10, 0))
        self.p_meas = tk.Frame(body, bg=BG)
        self.p_graph = tk.Frame(body, bg=BG)
        self.p_cfg = Scrollable(body)
        self.p_ctrl = Scrollable(body)
        self.p_cal = tk.Frame(body, bg=BG)
        self.p_log = tk.Frame(body, bg=BG)
        self.p_an = tk.Frame(body, bg=BG)
        for p, t, ic, col in ((self.p_meas, "Misure", "●", BAD), (self.p_ctrl, "Controlli", "◉", OK),
                              (self.p_graph, "Grafici", "∿", GROUP), (self.p_cfg, "Configurazione", "⚙", MUTED),
                              (self.p_cal, "Calibrazione", "◎", "#0c8599"), (self.p_log, "Log", "▤", WARN),
                              (self.p_an, "Analisi", "◑", "#7048e8")):
            self.nb.add(p, T(t), ic, col)
        self._build_measures()
        self._build_controls()
        self._build_graphs()
        self._fill_config()
        self._build_cal()
        self._build_log()
        self._build_analysis()
        self._update_head()

    def _build_sidebar(self):
        """Left column as in EMELab: logo and name, who made it, the NanoHam read, version and language."""
        sd = tk.Frame(self.root, bg=SIDE, width=280)
        sd.pack(side="left", fill="y")
        sd.pack_propagate(False)
        top = tk.Frame(sd, bg=SIDE)
        top.pack(fill="x", padx=20, pady=(34, 0))
        logo = tk.Canvas(top, width=30, height=30, bg=SIDE, highlightthickness=0)
        logo.pack(side="left")
        logo.create_oval(1, 1, 29, 29, fill=ACCENT, outline="")
        logo.create_text(15, 15, text="nH", fill="#fff", font=(FONT, 10, "bold"))
        tk.Label(top, text="nanoHam Console", bg=SIDE, fg=TEXT, font=(FONT, 15, "bold")).pack(side="left", padx=(10, 0))
        tk.Label(sd, text=T("Misure della NanoHam in fibra ottica e Wi-Fi"), bg=SIDE, fg=TEXT, font=(FONT, 12, "bold"),
                 wraplength=240, justify="left", anchor="w").pack(fill="x", padx=20, pady=(22, 0))
        tk.Label(sd, text=T("software progettato da Ivan IZ0JNY"), bg=SIDE, fg=MUTED, font=(FONT, 9), anchor="w") \
            .pack(fill="x", padx=20, pady=(10, 0))
        self.side_board = tk.Label(sd, bg=SIDE, fg=TEXT, font=(FONT, 11, "bold"), anchor="w")
        self.side_board.pack(fill="x", padx=20, pady=(22, 0))
        self.side_state = tk.Label(sd, bg=SIDE, fg=MUTED, font=(FONT, 10, "bold"), anchor="w")
        self.side_state.pack(fill="x", padx=20, pady=(2, 0))
        self.side_id = tk.Label(sd, bg=SIDE, fg=MUTED, font=(FONT, 9), anchor="w")
        self.side_id.pack(fill="x", padx=20, pady=(2, 0))
        bottom = tk.Frame(sd, bg=SIDE)
        bottom.pack(side="bottom", fill="x", padx=20, pady=20)
        tk.Frame(bottom, bg="#dadde3", height=1).pack(fill="x", pady=(0, 14))
        tk.Label(bottom, text=f"{T('Versione')} {nanoham_pc.__version__} · © Ivan De Cesaris IZ0JNY", bg=SIDE,
                 fg=MUTED, font=(FONT, 9), anchor="w", wraplength=240, justify="left").pack(fill="x")
        tk.Label(bottom, text=T("Lingua"), bg=SIDE, fg=TEXT, font=(FONT, 10), anchor="w").pack(fill="x", pady=(14, 2))
        self.v_lang = tk.StringVar(value=i18n.LANGS[i18n.LANG])
        cb = ttk.Combobox(bottom, textvariable=self.v_lang, values=list(i18n.LANGS.values()), state="readonly")
        cb.pack(fill="x")
        cb.bind("<<ComboboxSelected>>", self._set_lang)

    def _update_head(self):
        self.side_board.configure(text=self.board.name)

    # ---------------------------------------------------------------- Misure
    def _build_measures(self):
        f = self.p_meas
        tk.Label(f, text=T("Stato del link"), font=(FONT, 17, "bold"), bg=BG, fg=TEXT) \
            .pack(anchor="w", pady=(4, 8))
        self.link_card = LinkCard(f)
        self.link_card.pack(anchor="w")
        gh = tk.Frame(f, bg=BG)
        gh.pack(fill="x", pady=(18, 0))
        self.group_name = tk.Label(gh, bg=BG, fg=TEXT, font=(FONT, 11, "bold"), anchor="w")
        self.group_name.pack(fill="x")
        tk.Frame(gh, bg=GROUP, height=3).pack(fill="x", pady=(2, 0))
        self.tiles_box = tk.Frame(f, bg=BG)
        self.tiles_box.pack(fill="x", pady=(8, 0))
        self.out_box = tk.Frame(f, bg=BG)
        self.out_box.pack(fill="x", pady=(14, 0))
        self.meas_msg = tk.Label(f, bg=BG, fg=MUTED, font=(FONT, 10))
        self.meas_msg.pack(anchor="w", pady=8)
        self.tiles, self.out_tiles = {}, []

    def _make_tiles(self):
        """(Re)creates the tiles when the channels or the outputs change."""
        for w in list(self.tiles_box.winfo_children()) + list(self.out_box.winfo_children()):
            w.destroy()
        b = self.board
        per_row = int(self.cfg.get("per_row") or 8)
        self.tiles = {}
        for i, c in enumerate([c for c in b.channels if c.enabled]):
            t = Tile(self.tiles_box, f"CH{c.n} · {c.name}", c.tag)
            t.grid(row=i // per_row, column=i % per_row, padx=(0, 14), pady=(0, 12), sticky="ew")
            self.tiles[c.n] = (t, c)
        for k in range(per_row):
            self.tiles_box.grid_columnconfigure(k, weight=1, uniform="t")
        self.out_tiles = []
        self._output_tiles(self.out_box, max(4, per_row // 2))
        self._fill_controls()

    def _output_tiles(self, box, ncol: int):
        """The outputs with their buttons, on Misure and on Controlli: both show the state the board confirms."""
        outs = self.board.active_outputs
        if not outs:
            return
        tk.Label(box, text=T("Uscite e relè") if self.board.v2 else T("Uscite"), font=(FONT, 11, "bold"), bg=BG,
                 fg=TEXT, anchor="w").grid(row=0, column=0, sticky="ew", columnspan=ncol)
        tk.Frame(box, bg=GROUP, height=3).grid(row=1, column=0, sticky="ew", columnspan=ncol, pady=(2, 8))
        for i, o in enumerate(outs):
            cell = tk.Frame(box, bg=BG)
            cell.grid(row=2, column=i, padx=(0, 14), sticky="ew")
            t = Tile(cell, o.name, T("relè") if o.relay else "")
            t.pack(fill="x")
            bb = tk.Frame(cell, bg=BG)
            bb.pack(fill="x", pady=(6, 0))
            Btn(bb, o.on_text, lambda n=o.n: self.set_output(n, True)).pack(side="left", expand=True, fill="x")
            Btn(bb, o.off_text, lambda n=o.n: self.set_output(n, False)).pack(side="left", expand=True, fill="x",
                                                                              padx=(6, 0))
            self.out_tiles.append((t, o))
        for k in range(ncol):
            box.grid_columnconfigure(k, weight=1, uniform="t")

    def set_output(self, n: int, on: bool):
        rd = self.rd()
        if rd is None or not rd.set_output(n, on):
            messagebox.showwarning("nanoHam Console", T("Comando non mandato: la porta COM non è aperta."))

    def _update_measures(self, now: float):
        b = self.board
        rd = self.rd()
        stt = link.link_state(b, rd, now)
        color = LINK_COLOR.get(stt, BAD)
        info = T((LINK_TEXT_WIFI if b.wifi else LINK_TEXT).get(stt, ""))
        if rd is not None and stt == "ERRORE" and rd.error:
            info += f": {rd.error} · {T('riprovo ogni 2 s')}"
        elif rd is not None and stt == "LINK":
            info = f"{rd.lines_per_s(now):.0f} {T('righe/s')} · {rd.lines_ok} ok · {rd.lines_bad} {T('scartate')}"
        lines = [((f"Wi-Fi · {b.link_label or '—'}" if b.wifi else f"{T('Fibra ottica')} · {b.port or '—'}"),
                  MUTED, (FONT, 9)), (info, TEXT, (FONT, 9))]
        w = rd.wifi() if rd is not None and stt == "LINK" else None
        if w and w["mode"] != "FIBER":
            lines.append((f"Wi-Fi NanoHam: {T(WIFI_STATE_TEXT.get(w['state'], w['state']))}" +
                          (f" · {w['ip']} · {w['rssi']} dBm" if w["ip"] else ""), MUTED, (FONT, 9)))
        if b.demo and b.enabled:
            lines.append(("⚠ " + T("DEMO: dati simulati, non sono misure vere"), DEMO_COLOR, (FONT, 9, "bold")))
        shown = T(stt) if stt != "LINK" else link_label(b.wifi, w)        # which link is in use
        self.link_card.show(b.name, shown, color, lines)
        self.side_state.configure(text=f"● {shown}", fg=color)
        self.group_name.configure(text=b.name)
        sig = (tuple((c.n, c.name, c.enabled, c.tag) for c in b.channels),
               tuple((o.n, o.name, o.on_text, o.off_text, o.enabled) for o in b.outputs), self.cfg.get("per_row"), b.hw)
        if sig != self._tiles_sig:
            self._tiles_sig = sig
            self._make_tiles()
        self.meas_msg.configure(text="" if rd else T("La NanoHam non viene letta: scegli la porta COM in Configurazione "
                                                     "(«DEMO» simula una NanoHam per provare il programma)."))
        alarms, new_alarms = [], []
        armed = self.alarm_arm.update(stt, now)
        for n, (tile, c) in self.tiles.items():
            r = rd.raw(c.n, now) if rd else None
            v = None if r is None else c.value(r)
            a = link.alarm_of(c, v) if rd and armed else None
            col = OFF if v is None else (BAD if a else (DEMO_COLOR if b.demo else OK))
            if c.logic:
                lit = v is not None and v >= 0.5
                txt = (f"{T('ALLARME')}: {a}") if a else (
                    f"{T('allarme se')} " + (c.on_text if c.alarm_state == "ON" else c.off_text)
                    if c.alarm_state else T("nessun allarme"))
                tile.show(pill=c.fmt(v), lit=lit, color=col, alarm=bool(a), note=txt, note_color=BAD if a else MUTED)
            else:
                pct = 0.0 if v is None or not c.full_scale else max(0.0, min(1.0, v / c.full_scale))
                lim = " · ".join(x for x in ((f"min {c.fmt(c.alarm_min)}" if c.alarm_min is not None else ""),
                                             (f"max {c.fmt(c.alarm_max)}" if c.alarm_max is not None else "")) if x)
                txt = (f"{T('ALLARME')}: {a}") if a else (lim or T("nessuna soglia"))
                tile.show(value=c.fmt(v), unit=c.unit if v is not None else "", pct=pct, color=col, alarm=bool(a),
                          note=txt, note_color=BAD if a else MUTED)
            if a and not self.alarms_on.get(n):
                new_alarms.append(f"CH{c.n} · {c.name}: {a}")
            self.alarms_on[n] = bool(a)
            if a:
                alarms.append(f"{c.name}: {a}")
        for tile, o in self.out_tiles:
            s = rd.raw(o.state_ch, now, stale_s=3.0) if rd else None
            if s is None:
                tile.show(pill="?", lit=False, color=OFF,
                          note=f"{o.pin} · {T('nessuna conferma')} (CH{o.state_ch})")
            else:
                lit = s >= 0.5
                col = (DEMO_COLOR if b.demo else OK) if lit else OFF
                tile.show(pill=o.on_text if lit else o.off_text, lit=lit, color=col,
                          note=f"{o.pin} · {T('confermato dalla NanoHam')}")
        if new_alarms:
            self.root.bell()
            if self.cfg.get("alarm_popup", True):
                self._alarm_popup(new_alarms)
        title = f"{b.name} — {'nanoHam Console'}"
        self.root.title((f"{T('ALLARME')} " + " | ".join(alarms) + " — " + title) if alarms and not b.demo else title)

    def _alarm_popup(self, lines: list[str]):
        """A warning window in front of everything when a measurement goes over its threshold. It does not stop
        the reading (not a modal message box); a new alarm is added to the open window."""
        w = getattr(self, "_popup", None)
        if w is None or not w.winfo_exists():
            w = self._popup = tk.Toplevel(self.root)
            w.title(f"{T('ALLARME')} — {self.board.name}")
            w.configure(bg=ALARM_BG)
            w.attributes("-topmost", True)
            w.resizable(False, False)
            tk.Label(w, text=f"⚠  {T('ALLARME')}  ⚠", font=(FONT, 18, "bold"), bg=BAD, fg="#fff") \
                .pack(fill="x", ipady=6)
            self._popup_list = tk.Label(w, font=(FONT, 12), bg=ALARM_BG, fg=TEXT, justify="left")
            self._popup_list.pack(padx=20, pady=12, anchor="w")
            self._popup_lines = []
            Btn(w, "OK", w.destroy, primary=True).pack(pady=(0, 12))
            w.update_idletasks()
            x = self.root.winfo_rootx() + self.root.winfo_width() // 2 - w.winfo_reqwidth() // 2
            y = self.root.winfo_rooty() + 120
            w.geometry(f"+{max(0, x)}+{max(0, y)}")
        stamp = time.strftime("%H:%M:%S")
        self._popup_lines = (self._popup_lines + [f"{stamp}  {x}" for x in lines])[-12:]
        self._popup_list.configure(text="\n".join(self._popup_lines))
        w.deiconify()
        w.lift()

    # ---------------------------------------------------------------- Grafici
    def _build_graphs(self):
        f = self.p_graph
        bar = tk.Frame(f, bg=BG)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Label(bar, text=T("Ultimi minuti"), bg=BG, fg=TEXT).pack(side="left")
        self.graph_min = tk.StringVar(value=str(self.cfg["graph_min"] if self.cfg["graph_min"] in GRAPH_MIN else 5))
        cb = ttk.Combobox(bar, textvariable=self.graph_min, values=[str(m) for m in GRAPH_MIN], width=5,
                          state="readonly")
        cb.pack(side="left", padx=6)
        cb.bind("<<ComboboxSelected>>", lambda e: (self.cfg.update(graph_min=int(self.graph_min.get())), self.save()))
        tk.Label(bar, text="  " + T("orari in UTC · grafici, titoli e canali in Configurazione"), bg=BG, fg=MUTED) \
            .pack(side="left")
        outer = tk.Frame(f, bg=BG)
        outer.pack(fill="both", expand=True)
        self.g_canvas = tk.Canvas(outer, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=self.g_canvas.yview)
        self.g_canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.g_canvas.pack(side="left", fill="both", expand=True)
        self.root.bind_all("<MouseWheel>", self._wheel)

    def _wheel(self, e):
        try:
            tab = self.nb.index("current")
        except tk.TclError:
            return
        cv = {TAB_GRAPH: self.g_canvas, TAB_CFG: self.p_cfg.cv, TAB_CTRL: self.p_ctrl.cv}.get(tab)
        if cv is not None:
            cv.yview_scroll(-int(e.delta / 120), "units")

    def _draw_graphs(self, now: float):
        cv = self.g_canvas
        cv.delete("all")
        b = self.board
        rd = self.rd()
        W = max(400, cv.winfo_width())
        if rd is None or not self.cfg["graphs"]:
            cv.create_text(20, 20, anchor="nw", fill=MUTED, font=(FONT, 11),
                           text=T("Nessun grafico: la NanoHam non viene letta.") if rd is None
                           else T("Nessun grafico: aggiungilo in Configurazione."))
            return
        minutes = int(self.cfg["graph_min"])
        cols = 2 if W >= 900 else 1
        gw = (W - 20) // cols
        y0 = row_h = 0
        for i, g in enumerate(self.cfg["graphs"]):
            col = i % cols
            if col == 0:
                y0 += row_h
                row_h = 0
            h = int(g.get("height") or 260)
            row_h = max(row_h, h + 20)
            self._draw_one(cv, 10 + col * gw, y0 + 10, gw - 10, h, g, b, rd, minutes, now, gi=i)
        cv.configure(scrollregion=(0, 0, W, y0 + row_h + 10))

    def _graph_header(self, cv, gi: int, xr: float, y: float, kind: str):
        """Right side of a chart's header: the chart types (one click changes it) and a button to its settings."""
        items = [(f"gc_{gi}", "⚙ " + T("Impostazioni"), False)] + \
                [(f"gt_{gi}_{k}", T(name), k == kind) for k, name in reversed(GRAPH_TYPES)]
        x = xr
        for tag, text, sel in items:
            tid = cv.create_text(x - 8, y + 10, anchor="e", text=text, font=(FONT, 9, "bold" if sel else "normal"),
                                 fill="#fff" if sel else (GROUP if tag.startswith("gc") else TEXT), tags=(tag,))
            x1, y1, x2, y2 = cv.bbox(tid)
            bg = round_rect(cv, x1 - 7, y1 - 2, x2 + 7, y2 + 2, 7, fill=ACCENT if sel else "#fff",
                            outline=ACCENT if sel else "#c9cdd6", tags=(tag,))
            cv.tag_lower(bg, tid)
            x = x1 - 7 - (14 if tag.startswith("gc") else 4)
            if tag not in self._g_bound:                     # tag bindings outlive the redraw: bind once
                self._g_bound.add(tag)
                if tag.startswith("gc"):
                    cv.tag_bind(tag, "<Button-1>", lambda e, i=gi: self._goto_graph_cfg(i))
                else:
                    cv.tag_bind(tag, "<Button-1>", lambda e, i=gi, k=tag.split("_", 2)[2]: self._set_graph_type(i, k))
                cv.tag_bind(tag, "<Enter>", lambda e: cv.configure(cursor="hand2"))
                cv.tag_bind(tag, "<Leave>", lambda e: cv.configure(cursor=""))

    def _set_graph_type(self, i: int, kind: str):
        if 0 <= i < len(self.cfg["graphs"]):
            if kind == "line":
                self.cfg["graphs"][i].pop("type", None)
            else:
                self.cfg["graphs"][i]["type"] = kind
            self.save()
            if 0 <= i < len(getattr(self, "graphs_edit", [])):
                self.graphs_edit[i]["type"] = kind
                if i < len(self.g_vars):
                    self.g_vars[i][3].set(T(GRAPH_TYPE_NAME[kind]))
            self._draw_graphs(time.time())

    def _goto_graph_cfg(self, i: int):
        """Opens Configurazione at this chart's row and makes it blink."""
        self.nb.select(TAB_CFG)
        rows = getattr(self, "g_rows", [])
        if not 0 <= i < len(rows):
            return
        fr = rows[i]
        self.root.update_idletasks()
        inner, cv = self.p_cfg.inner, self.p_cfg.cv
        total = max(1, inner.winfo_height())
        cv.yview_moveto(max(0.0, (fr.winfo_rooty() - inner.winfo_rooty() - 40) / total))

        def blink(k=0):
            if fr.winfo_exists():
                fr.configure(highlightthickness=2 if k < 6 else 1,
                             highlightbackground=(ACCENT if k % 2 == 0 else "#ffc9c9") if k < 6 else "#dee2e6")
                if k < 6:
                    self.root.after(350, blink, k + 1)
        blink()

    def _draw_one(self, cv, x, y, w, h, g, b, rd, minutes, now, gi=0):
        round_rect(cv, x, y, x + w, y + h, 9, outline=LINE, fill="#fff", width=1)
        title = g.get("title") or ""
        cv.create_text(x + 10, y + 8, anchor="nw", text=T(title) if title in ("stati", "valore") else title,
                       font=(FONT, 11, "bold"), fill=TEXT)
        kind = g.get("type") if g.get("type") in GRAPH_TYPE_NAME else "line"
        self._graph_header(cv, gi, x + w - 10, y + 7, kind)
        L, R, T_, B = x + 56, x + w - 12, y + 34, y + h - 44
        t0 = now - minutes * 60
        series, lo, hi, logic, min_span = [], None, None, False, 0.0
        for k, n in enumerate(g.get("series") or []):
            c = b.channel(int(n))
            if not c or not c.enabled:
                continue
            pts = [(t, c.value(v)) for t, v in rd.series(c.n, minutes * 60, now)]
            logic = logic or c.logic
            if not c.logic:                                  # a steady value spans at least 20 last digits
                min_span = max(min_span, 20 * 10 ** -max(0, int(c.decimals)))
            series.append((c, pts, c.color or PALETTE[k % len(PALETTE)]))
            for _, v in pts:
                lo = v if lo is None or v < lo else lo
                hi = v if hi is None or v > hi else hi
        if lo is None:
            lo, hi = 0.0, 1.0
        lo, hi = (-0.15, 1.15) if logic and lo >= 0 and hi <= 1 else nice_range(lo, hi, min_span)
        fmt = tick_fmt(lo, hi)

        def X(t):
            return L + (t - t0) / (now - t0) * (R - L)

        def Y(v):
            return B - (v - lo) / (hi - lo) * (B - T_)
        ticks = [0.0, 1.0] if logic and lo < 0 < 1 < hi else [lo + (hi - lo) * k / 4 for k in range(5)]
        if ticks == [0.0, 1.0]:
            fmt = "{:.0f}"
        for v in ticks:                                      # grid and labels
            cv.create_line(L, Y(v), R, Y(v), fill="#f1f3f5")
            cv.create_text(L - 4, Y(v), anchor="e", text=fmt.format(v), font=(FONT, 8), fill=MUTED)
        for k in range(5):
            t = t0 + (now - t0) * k / 4
            cv.create_text(X(t), B + 4, anchor="nw" if k == 0 else ("ne" if k == 4 else "n"),
                           text=time.strftime("%H:%M:%S", time.gmtime(t)), font=(FONT, 8), fill=MUTED)
        cv.create_line(L, B, R, B, fill="#ced4da")
        nlog = sum(1 for c, _, _ in series if c.logic)
        klog = 0
        base = Y(min(max(0.0, lo), hi))                      # bars and areas start from 0 (or the bottom)
        if kind == "bars":                                   # columns: mean of each time slice, series side by side
            ns = max(1, len(series))
            slot = (R - L) / BAR_BINS
            bw = max(1.0, slot * 0.8 / ns)
            for k, (c, pts, color) in enumerate(series):
                for j, v in enumerate(bins_of(pts, t0, now)):
                    if v is None:
                        continue
                    bx = L + j * slot + slot * 0.1 + k * bw
                    cv.create_rectangle(bx, min(base, Y(v)), bx + bw - (1 if bw > 3 else 0), max(base, Y(v)),
                                        fill=color, outline="")
        lines = []
        for c, pts, color in (series if kind != "bars" else []):
            dy = 0.0
            if c.logic and nlog > 1:                         # logic traces side by side, not one on the other
                dy = (klog - (nlog - 1) / 2) * 0.04
                klog += 1
            if len(pts) < 2:
                continue
            per_px = 1 if kind != "points" else 3            # points: at most one every 3 pixels
            step = max(1, len(pts) // max(50, int((R - L) / per_px)))
            if kind == "points":
                for t, v in pts[::step]:
                    px, py = X(t), Y(v + dy)
                    cv.create_oval(px - 2, py - 2, px + 2, py + 2, fill=color, outline="")
                continue
            xy, prev = [], None
            stepped = c.logic or kind == "step"
            for t, v in pts[::step]:
                if stepped and prev is not None:
                    xy += [X(t), Y(prev + dy)]              # steps: the value holds until the next one
                xy += [X(t), Y(v + dy)]
                prev = v
            lines.append((xy, color))
        if kind == "area":                                   # the highest area behind, so the lower ones show
            for xy, color in sorted(lines, key=lambda l: min(l[0][1::2])):
                cv.create_polygon(xy[0], base, *xy, xy[-2], base, fill=tint(color), outline="")
        for xy, color in lines:                              # lines over all the areas
            cv.create_line(*xy, fill=color, width=2)
        lx, ly = x + 12, B + 28
        for c, pts, color in series:                         # legend; a channel with no data is greyed out
            label = f"CH{c.n} · {c.name}" + (f" ({c.unit})" if c.unit and not c.logic else "")
            if not pts:
                label += f" · {T('nessun dato')}"
            if lx > x + 12 and lx + 20 + 7 * len(label) > x + w:
                lx, ly = x + 12, ly + 14                     # legend on a second line
            cv.create_line(lx, ly, lx + 16, ly, fill=color if pts else "#ced4da", width=3)
            tid = cv.create_text(lx + 20, ly, anchor="w", text=label, font=(FONT, 8),
                                 fill=TEXT if pts else MUTED)
            lx = cv.bbox(tid)[2] + 14

    # ---------------------------------------------------------------- Configurazione
    def _fill_config(self):
        f = self.p_cfg.inner
        for w in f.winfo_children():
            w.destroy()
        b = self.board
        pad = dict(sticky="w", padx=10)

        ttk.Label(f, text="NanoHam", style="H.TLabel").grid(row=1, column=0, pady=(4, 2), **pad)
        ttk.Label(f, style="Muted.TLabel", wraplength=980, justify="left",
                  text=T("In fibra: NanoHam → TEL0153 → fibra → TEL0153 → cavo USB-TTL 3,3 V → PC (115200 baud, fisso). "
                         "In Wi-Fi: la NanoHam entra nella tua rete. Chiudi EMELab se usa la stessa porta COM.")) \
            .grid(row=2, column=0, **pad)
        box3 = tk.Frame(f, bg=BG)
        box3.grid(row=3, column=0, pady=8, **pad)
        row = tk.Frame(box3, bg=BG)
        row.pack(anchor="w")
        tk.Label(row, text=T("Nome"), bg=BG).pack(side="left")
        self.v_name = tk.StringVar(value=b.name)
        ttk.Entry(row, textvariable=self.v_name, width=24).pack(side="left", padx=(4, 16))
        self.v_en = tk.BooleanVar(value=b.enabled)
        ttk.Checkbutton(row, text=T("Accesa"), variable=self.v_en).pack(side="left")
        self.id_lbl = tk.Label(row, bg=BG, fg=MUTED, font=(FONT, 9))
        self.id_lbl.pack(side="left", padx=(20, 0))
        tk.Label(box3, bg=BG, fg=MUTED, font=(FONT, 9), anchor="w",
                 text=T("Il nome si salva anche nella NanoHam (es. 10GHz, 47GHz): così la riconosci su ogni PC. "
                        "Il codice di fabbrica viene dal chip ed è il suo numero di serie.")).pack(anchor="w", pady=(2, 0))

        # the link: one place for fiber / Wi-Fi / both
        lk = tk.Frame(box3, bg=CARD, highlightthickness=1, highlightbackground=LINE)
        lk.pack(anchor="w", fill="x", pady=(14, 0), ipadx=10, ipady=8)
        tk.Label(lk, text=T("Scheda"), font=(FONT, 12, "bold"), bg=CARD, fg=TEXT).pack(anchor="w", padx=10)
        hr = tk.Frame(lk, bg=CARD)
        hr.pack(anchor="w", padx=10, pady=(6, 2))
        self.v_hw = tk.StringVar(value=b.hw)
        for hw in link.HW_TYPES:
            tk.Radiobutton(hr, text=f"NanoHam {hw}", value=hw, variable=self.v_hw, bg=CARD, activebackground=CARD,
                           font=(FONT, 11), selectcolor="#fff", highlightthickness=0,
                           command=lambda: self._pick_hw(self.v_hw.get())).pack(side="left", padx=(0, 22))
        self.hw_msg = tk.Label(hr, bg=CARD, fg=MUTED, font=(FONT, 9))
        self.hw_msg.pack(side="left")
        tk.Label(lk, bg=CARD, fg=MUTED, font=(FONT, 9), anchor="w", justify="left", wraplength=980,
                 text=T("La 2.0 ha in più due relè, due uscite DAC 0-5 V e le sonde LM35 leggibili anche in Wi-Fi. La scelta "
                        "si salva anche nella NanoHam; passando alla 1.1 relè e DAC si spengono.")) \
            .pack(anchor="w", padx=10, pady=(0, 10))
        tk.Label(lk, text=T("Collegamento"), font=(FONT, 12, "bold"), bg=CARD, fg=TEXT).pack(anchor="w", padx=10)
        rr = tk.Frame(lk, bg=CARD)
        rr.pack(anchor="w", padx=10, pady=(6, 4))
        self.v_mode = tk.StringVar(value=b.mode)
        for code, text in (("FIBER", T("Fibra ottica")), ("WIFI", T("Wi-Fi")), ("BOTH", T("Fibra e Wi-Fi"))):
            tk.Radiobutton(rr, text=text, value=code, variable=self.v_mode, bg=CARD, activebackground=CARD,
                           font=(FONT, 11), selectcolor="#fff", highlightthickness=0, command=self._mode_picked) \
                .pack(side="left", padx=(0, 22))
        self.link_help = tk.Label(lk, bg=CARD, fg=MUTED, font=(FONT, 9), anchor="w", justify="left", wraplength=980)
        self.link_help.pack(anchor="w", padx=10)
        self.fiber_row = tk.Frame(lk, bg=CARD)
        tk.Label(self.fiber_row, text=T("Porta COM"), bg=CARD).pack(side="left")
        self.v_port = tk.StringVar()
        self.cb_port = ttk.Combobox(self.fiber_row, textvariable=self.v_port, width=36, state="readonly")
        self.cb_port.pack(side="left", padx=4)
        self._refresh_ports()
        Btn(self.fiber_row, T("Connetti"), self._connect, primary=True).pack(side="left", padx=(4, 6))
        Btn(self.fiber_row, T("Aggiorna"), self._refresh_ports).pack(side="left", padx=(0, 16))
        self.wifi_rows = tk.Frame(lk, bg=CARD)
        self.v_ssid = tk.StringVar(value=b.wifi_ssid)
        self.v_pass = tk.StringVar()
        self.v_wname = tk.StringVar(value=b.wifi_name)
        auto = f"{b.wifi_name}.local"
        self.v_host = tk.StringVar(value="" if b.host in (auto, link.WIFI_HOST) else b.host)
        ssid_box = tk.Frame(self.wifi_rows, bg=CARD)
        self.e_ssid = ttk.Entry(ssid_box, textvariable=self.v_ssid, width=22)
        self.e_ssid.pack(side="left")
        self.scan_btn = Btn(ssid_box, T("Cerca reti"), self._scan_wifi)
        self.scan_btn.pack(side="left", padx=(6, 0))
        self.e_pass = ttk.Entry(self.wifi_rows, textvariable=self.v_pass, width=22, show="•")
        for j, (lab, w) in enumerate(((T("Rete (SSID)"), ssid_box),
                                      (T("Password"), self.e_pass),
                                      (T("Nome in rete"), ttk.Entry(self.wifi_rows, textvariable=self.v_wname, width=16)),
                                      (T("Indirizzo IP (facoltativo)"), ttk.Entry(self.wifi_rows, textvariable=self.v_host, width=18)))):
            lb = tk.Label(self.wifi_rows, text=lab, bg=CARD, fg=MUTED, font=(FONT, 9))
            lb.grid(row=0, column=j, sticky="w", padx=(0, 12))
            if j == 1:
                self.pass_lbl = lb
            w.grid(row=1, column=j, sticky="w", padx=(0, 12))
        tk.Label(self.wifi_rows, bg=CARD, fg=MUTED, font=(FONT, 9), anchor="w", justify="left", wraplength=980,
                 text=T("Password vuota = resta quella già salvata nella NanoHam. Il PC la cerca come <nome in rete>.local; "
                        "se non la trova, scrivi l'IP che vedi qui sotto.")).grid(row=2, column=0, columnspan=4,
                                                                              sticky="w", pady=(4, 0))
        self.scan_box = tk.Frame(self.wifi_rows, bg=CARD)               # networks found by the NanoHam
        self.scan_box.grid(row=3, column=0, columnspan=4, sticky="w", pady=(6, 0))
        self.scan_box.grid_remove()                                       # shown only after «Cerca reti»
        self.state_box = tk.Frame(lk, bg=CARD)
        self.wifi_conn = tk.Frame(self.state_box, bg=CARD, highlightthickness=1, highlightbackground=LINE)
        self.conn_cv = tk.Canvas(self.wifi_conn, width=30, height=20, bg=CARD, highlightthickness=0)
        self.conn_cv.pack(side="left", padx=(10, 8), pady=6)
        self.conn_main = tk.Label(self.wifi_conn, bg=CARD, fg=TEXT, font=(FONT, 11, "bold"), anchor="w")
        self.conn_main.pack(side="left")
        self.conn_sig = tk.Label(self.wifi_conn, bg=CARD, fg=OK, font=(FONT, 10, "bold"), anchor="w")
        self.conn_sig.pack(side="left", padx=(14, 0))
        self.conn_sub = tk.Label(self.wifi_conn, bg=CARD, fg=MUTED, font=(FONT, 9), anchor="w")
        self.conn_sub.pack(side="left", padx=(14, 10))
        self.wifi_state = tk.Label(self.state_box, bg=CARD, fg=MUTED, font=(FONT, 9), anchor="w", justify="left")
        self.wifi_state.pack(anchor="w")
        bb = tk.Frame(lk, bg=CARD)
        self.link_bb = bb
        self.wifi_btn = Btn(bb, T("Salva e manda alla NanoHam"), self._apply_link, primary=True)
        self.wifi_btn.pack(side="left")
        self.wifi_msg = tk.Label(bb, bg=CARD, fg=OK, font=(FONT, 9))
        self.wifi_msg.pack(side="left", padx=10)
        self._show_link_fields()
        self._wifi_filled = False

        # channels
        ttk.Label(f, text=T("Canali"), style="H.TLabel").grid(row=4, column=0, pady=(14, 2), **pad)
        ttk.Label(f, style="Muted.TLabel", wraplength=980, justify="left",
                  text=T("Per ogni canale: il numero CH che manda la NanoHam, il nome della misura e la sua unità. "
                         "Valore mostrato = valore ricevuto × rapporto + offset: con un partitore 1:10 davanti "
                         "all'ingresso metti rapporto 10. Soglie vuote = spente. Tipo «logic»: ricevuto ≥ 0,5 = ON, "
                         "con i tuoi testi (es. TX / RX) e l'allarme nello stato scelto.")).grid(row=5, column=0, **pad)
        self.ch_box = tk.Frame(f, bg=BG)
        self.ch_box.grid(row=6, column=0, pady=4, **pad)
        self.chans_edit = [link.Channel(**vars(c)) for c in b.channels]
        self._fill_channels()
        btn = tk.Frame(f, bg=BG)
        btn.grid(row=7, column=0, pady=4, **pad)
        Btn(btn, T("Salva"), self._save_board, primary=True).pack(side="left")
        Btn(btn, T("Aggiungi canale"), self._add_ch).pack(side="left", padx=6)
        Btn(btn, T("Canali NanoHam"), self._reset_ch).pack(side="left")
        tk.Label(btn, text="   " + T("Tessere per riga"), bg=BG).pack(side="left")
        self.v_per_row = tk.StringVar(value=str(self.cfg.get("per_row") or 8))
        ttk.Combobox(btn, textvariable=self.v_per_row, values=["2", "3", "4", "5", "6", "7", "8", "10"], width=4,
                     state="readonly").pack(side="left", padx=4)
        self.v_popup = tk.BooleanVar(value=self.cfg.get("alarm_popup", True))
        ttk.Checkbutton(btn, text=T("Finestra di allarme"), variable=self.v_popup).pack(side="left", padx=(12, 0))
        self.save_msg = tk.Label(btn, bg=BG, fg=OK)
        self.save_msg.pack(side="left", padx=10)

        # outputs
        ttk.Label(f, text=T("Uscite"), style="H.TLabel").grid(row=8, column=0, pady=(18, 2), **pad)
        ttk.Label(f, style="Muted.TLabel", wraplength=980, justify="left",
                  text=T("OUT1 = D4, OUT2 = D5; sulla 2.0 anche i relè RL1 = D8 e RL2 = D9. Tutte spente all'accensione della "
                         "NanoHam, che conferma lo stato di ognuna in CH21 … CH24.")) \
            .grid(row=9, column=0, **pad)
        of = tk.Frame(f, bg=BG)
        of.grid(row=10, column=0, pady=4, **pad)
        self.out_vars, self.relay_rows = [], []
        for j, h in enumerate(("OUT", "Nome", "Testo acceso", "Testo spento", "Mostra")):
            tk.Label(of, text=T(h), bg=BG, fg=MUTED).grid(row=0, column=j, sticky="w", padx=4)
        for i, o in enumerate(b.outputs):
            vs = (tk.StringVar(value=o.name), tk.StringVar(value=o.on_text), tk.StringVar(value=o.off_text),
                  tk.BooleanVar(value=o.enabled))
            row_w = (tk.Label(of, text=f"RL{o.n - 2}" if o.relay else f"OUT{o.n}", bg=BG),
                     ttk.Entry(of, textvariable=vs[0], width=24), ttk.Entry(of, textvariable=vs[1], width=12),
                     ttk.Entry(of, textvariable=vs[2], width=12), ttk.Checkbutton(of, variable=vs[3]))
            for j, w in enumerate(row_w):
                w.grid(row=i + 1, column=j, padx=4, pady=2)
            self.out_vars.append((o.n, vs))
            if o.relay:
                self.relay_rows.append(row_w)
        self._show_relay_rows()
        Btn(f, T("Salva uscite"), self._save_outputs, primary=True).grid(row=11, column=0, pady=4, **pad)

        # graphs
        ttk.Label(f, text=T("Grafici"), style="H.TLabel").grid(row=12, column=0, pady=(18, 2), **pad)
        ttk.Label(f, style="Muted.TLabel", text=T("Spunta i canali di ogni grafico (ci sono solo quelli attivi). Il tipo "
                                                  "si cambia anche dalla pagina Grafici. Il colore di ogni linea si "
                                                  "sceglie nella colonna Colore dei canali.")).grid(row=13, column=0, **pad)
        self.g_box = tk.Frame(f, bg=BG)
        self.g_box.grid(row=14, column=0, pady=4, **pad)
        self.graphs_edit = [dict(g, series=list(g["series"])) for g in self.cfg["graphs"]]
        self._fill_graph_editor()
        gb = tk.Frame(f, bg=BG)
        gb.grid(row=15, column=0, pady=(4, 24), **pad)
        Btn(gb, T("Salva grafici"), self._save_graphs, primary=True).pack(side="left")
        Btn(gb, T("Aggiungi grafico"), self._add_graph).pack(side="left", padx=6)
        Btn(gb, T("Grafici predefiniti"), self._reset_graphs).pack(side="left")
        self.g_msg = tk.Label(gb, bg=BG, fg=OK)
        self.g_msg.pack(side="left", padx=10)

    def _set_lang(self, _=None):
        code = next(k for k, v in i18n.LANGS.items() if v == self.v_lang.get())
        if code != i18n.LANG:
            i18n.LANG = code
            self.cfg["lang"] = code
            self.save()
            self._build()
            self.nb.select(TAB_CFG)

    # ports
    def _refresh_ports(self):
        """The COM ports of this PC; the fiber cable (Waveshare FT232RNL) is marked and chosen if none is set."""
        no_port, demo = T("— nessuna —"), T("DEMO · NanoHam simulata")
        self._port_map = {no_port: "", demo: link.DEMO_PORT}
        fiber = link.guess_fiber_port()
        for p, d in link.serial_ports():
            label = f"{p} · {d}" if d else p
            if p == fiber:
                label += f" · {T('cavo della fibra')}"
            self._port_map[label] = p
        cur = self.board.port or fiber
        if cur and cur not in self._port_map.values():
            self._port_map[cur] = cur
        self.cb_port.configure(values=list(self._port_map))
        self.v_port.set(next((k for k, v in self._port_map.items() if v == cur), no_port))

    def _connect(self):
        """Opens the COM port chosen now, without touching the rest of the settings."""
        port = self._port_map.get(self.v_port.get(), "")
        if not port:
            messagebox.showwarning("nanoHam Console", T("Scegli la porta COM della fibra."))
            return
        b = self.board
        b.port, b.enabled = port, True
        chosen = self.v_mode.get()                           # the link chosen above counts, also without «Salva»:
        if chosen == "BOTH" and (b.wifi_ssid or self.v_ssid.get().strip()):   # the board gets it over the fiber
            b.mode = "BOTH"
            b.wifi_ssid = b.wifi_ssid or self.v_ssid.get().strip()
        elif chosen == "FIBER":
            b.mode = "FIBER"
        if b.mode == "WIFI":                                 # reading the fiber: the board must transmit on it too,
            b.mode = "BOTH"                                  # and the Wi-Fi stays as it is
            self.v_mode.set("BOTH")
            self._show_link_fields()
            rd = self.rd()
            if rd is not None and rd.status() == "LINK" and b.wifi:
                rd.send(b"WIFIMODE,BOTH\n")                 # told over the Wi-Fi, which works now
        b.source = "fiber"
        self._fb = {"since": None, "retry_at": 0.0}
        link.stop_reader(port)                               # a fresh try now, not in 2 s
        self.alarm_arm.reset()
        self.save()
        self.wifi_msg.configure(text=f"{T('Collegamento a')} {port}…", fg=MUTED)
        self.nb.select(TAB_MEAS)

    def _auto_port(self):
        """First start (no port chosen): if the fiber cable is plugged in, use it."""
        b = self.board
        if not b.port and b.mode != "WIFI":
            p = link.guess_fiber_port()
            if p:
                b.port = p
                self.save()

    # channel editor: one row of fields per channel
    def _fill_channels(self):
        box = self.ch_box
        for w in box.winfo_children():
            w.destroy()
        for j, (k, h, _) in enumerate(CH_FIELDS):
            tk.Label(box, text=T(h), bg=BG, fg=MUTED, font=(FONT, 9)).grid(row=0, column=j, sticky="w", padx=2)
        self.ch_vars = []
        for i, c in enumerate(self.chans_edit):
            vs = {}
            for j, (k, _, w) in enumerate(CH_FIELDS):
                if k in CHECKS:
                    v = tk.BooleanVar(value=getattr(c, k))
                    ttk.Checkbutton(box, variable=v).grid(row=i + 1, column=j, padx=2)
                elif k == "color":
                    v = tk.StringVar(value=c.color)
                    b = tk.Button(box, width=4, relief="groove", bg=c.color or "#f1f3f5",
                                  text="" if c.color else "auto")
                    b.configure(command=lambda v=v, b=b, n=c.n: self._pick_color(v, b, n))
                    b.grid(row=i + 1, column=j, padx=2)
                elif k in COMBOS:
                    v = tk.StringVar(value=getattr(c, k))
                    ttk.Combobox(box, textvariable=v, values=COMBOS[k], width=w, state="readonly") \
                        .grid(row=i + 1, column=j, padx=2, pady=1)
                else:
                    v = tk.StringVar(value=cell_text(c, k))
                    ttk.Entry(box, textvariable=v, width=w).grid(row=i + 1, column=j, padx=2, pady=1)
                vs[k] = v
            Btn(box, T("Togli"), lambda i=i: self._del_ch(i)) \
                .grid(row=i + 1, column=len(CH_FIELDS), padx=4)
            self.ch_vars.append(vs)

    def _pick_color(self, v: tk.StringVar, b: tk.Button, n: int):
        """Colour of a channel's line; Cancel puts it back to automatic."""
        rgb, hx = colorchooser.askcolor(color=v.get() or None, title=f"CH{n} · {T('Colore')}")
        v.set(hx or "")
        b.configure(bg=hx or "#f1f3f5", text="" if hx else "auto")

    def _read_channels(self) -> list[link.Channel] | None:
        """The channels as typed in the fields; None (with a message) if a field is wrong."""
        out = []
        for c, vs in zip(self.chans_edit, self.ch_vars):
            d = link.Channel(**vars(c))
            for k, v in vs.items():
                val = v.get()
                if k == "color":
                    d.color = val
                    continue
                err = set_cell(d, k, ("sì" if val else "no") if k in CHECKS else val)
                if err:
                    messagebox.showwarning("nanoHam Console", f"CH{c.n} · {T(dict((a, b) for a, b, _ in CH_FIELDS)[k])}: {err}")
                    return None
            out.append(d)
        return out

    def _add_ch(self):
        cur = self._read_channels()
        if cur is None:
            return
        used = {c.n for c in cur}
        n = next(k for k in range(1, 100) if k not in used)
        self.chans_edit = cur + [link.Channel(n, f"CH{n}")]
        self._fill_channels()

    def _del_ch(self, i: int):
        cur = self._read_channels()
        if cur is None:
            return
        del cur[i]
        self.chans_edit = cur
        self._fill_channels()

    def _reset_ch(self):
        if messagebox.askyesno("nanoHam Console", T("Rimettere i canali predefiniti della NanoHam?")):
            self.chans_edit = link.nanoham_channels(self.board.hw) + (link.dac_channels() if self.board.v2 else [])
            self._fill_channels()

    def _save_board(self):
        chans = self._read_channels()
        if chans is None:
            return
        seen = set()
        for c in chans:
            if c.n in seen:
                messagebox.showwarning("nanoHam Console", f"CH{c.n} {T('compare due volte.')}")
                return
            seen.add(c.n)
        chans.sort(key=lambda c: c.n)
        old = self.board
        new = dataclasses.replace(old, channels=chans, baud=link.BAUD)
        if self.cfg["graphs"] == default_graphs(old):
            self.cfg["graphs"] = default_graphs(new)        # charts never touched: they follow the channels
        self.cfg["board"] = new
        self.cfg["per_row"] = int(self.v_per_row.get())
        self.cfg["alarm_popup"] = self.v_popup.get()
        self.save()
        self.chans_edit = [link.Channel(**vars(c)) for c in chans]
        self._fill_channels()
        self.graphs_edit = [dict(g, series=list(g["series"])) for g in self.cfg["graphs"]]
        self._fill_graph_editor()
        self._update_head()
        self.save_msg.configure(text=T("Salvato."))
        self.root.after(3000, lambda: self.save_msg.winfo_exists() and self.save_msg.configure(text=""))

    def _save_outputs(self):
        self.board.outputs = [link.Output(n=n, name=vs[0].get().strip() or (f"Out {n}" if n < 3 else f"RL{n - 2}"), on_text=vs[1].get() or "ON",
                                          off_text=vs[2].get() or "OFF", enabled=vs[3].get())
                              for n, vs in self.out_vars]
        self.save()

    # chart editor: title, height and a tick box per channel
    def _fill_graph_editor(self):
        box = self.g_box
        for w in box.winfo_children():
            w.destroy()
        chans = self.board.channels
        rd = self.rd()
        self.g_vars, self.g_rows = [], []
        for i, g in enumerate(self.graphs_edit):
            fr = tk.Frame(box, bg=BG, highlightthickness=1, highlightbackground="#dee2e6")
            fr.grid(row=i, column=0, sticky="w", pady=3)
            self.g_rows.append(fr)
            top = tk.Frame(fr, bg=BG)
            top.pack(anchor="w", padx=6, pady=(4, 0))
            tk.Label(top, text=T("Titolo"), bg=BG).pack(side="left")
            vt = tk.StringVar(value=g["title"])
            ttk.Entry(top, textvariable=vt, width=28).pack(side="left", padx=4)
            tk.Label(top, text=T("Altezza"), bg=BG).pack(side="left", padx=(10, 0))
            vh = tk.StringVar(value=str(g["height"]))
            ttk.Spinbox(top, textvariable=vh, from_=120, to=1200, increment=20, width=6).pack(side="left", padx=4)
            tk.Label(top, text=T("Tipo"), bg=BG).pack(side="left", padx=(10, 0))
            vty = tk.StringVar(value=T(GRAPH_TYPE_NAME.get(g.get("type"), "Linee")))
            ttk.Combobox(top, textvariable=vty, values=[T(n) for _, n in GRAPH_TYPES], width=9,
                         state="readonly").pack(side="left", padx=4)
            Btn(top, T("Togli"), lambda i=i: self._del_graph(i)).pack(side="left", padx=10)
            ticks = tk.Frame(fr, bg=BG)
            ticks.pack(anchor="w", padx=6, pady=(0, 4))
            vch = {}
            shown = [c for c in chans if c.enabled or c.n in g["series"]]   # only the active channels
            for j, c in enumerate(shown):
                v = tk.BooleanVar(value=c.n in g["series"])
                live = rd is not None and rd.raw(c.n, stale_s=5.0) is not None
                cb = ttk.Checkbutton(ticks, text=f"CH{c.n} {c.name}" + ("" if live or rd is None else
                                                                         f" · {T('nessun dato')}"), variable=v)
                cb.grid(row=j // 7, column=j % 7, sticky="w", padx=(0, 10))
                vch[c.n] = v
            if not shown:
                tk.Label(ticks, text=T("Nessun canale attivo: attivali nella tabella Canali."), bg=BG,
                         fg=MUTED).grid(row=0, column=0, sticky="w")
            self.g_vars.append((vt, vh, vch, vty))

    def _read_graphs(self) -> list[dict]:
        out = []
        by_name = {T(n): k for k, n in GRAPH_TYPES}
        for vt, vh, vch, vty in self.g_vars:
            try:
                h = max(120, min(1200, int(vh.get())))
            except ValueError:
                h = 260
            kind = by_name.get(vty.get(), "line")
            out.append({"title": vt.get().strip(), "series": [n for n, v in vch.items() if v.get()], "height": h}
                       | ({"type": kind} if kind != "line" else {}))
        return out

    def _save_graphs(self):
        self.graphs_edit = self._read_graphs()
        self.cfg["graphs"] = [dict(g, series=list(g["series"])) for g in self.graphs_edit]
        self.save()
        self.g_msg.configure(text=T("Salvato."))
        self.root.after(3000, lambda: self.g_msg.winfo_exists() and self.g_msg.configure(text=""))

    def _add_graph(self):
        self.graphs_edit = self._read_graphs() + [
            {"title": f"{T('Grafico')} {len(self.g_vars) + 1}", "series": [], "height": 260}]
        self._fill_graph_editor()
        self.root.after(50, self._goto_graph_cfg, len(self.graphs_edit) - 1)   # show the new row

    def _del_graph(self, i: int):
        cur = self._read_graphs()
        del cur[i]
        self.graphs_edit = cur
        self._fill_graph_editor()

    def _reset_graphs(self):
        self.graphs_edit = default_graphs(self.board)
        self._fill_graph_editor()

    # ---------------------------------------------------------------- board type (1.1 / 2.0)
    def _bg(self, work, done):
        """work() in a thread (it waits for the board's answer), then done(result) in the window."""
        def run():
            try:
                res = work()
            except Exception:
                res = False
            self.root.after(0, done, res)
        threading.Thread(target=run, daemon=True, name="nanoham-cmd").start()

    def _live(self):
        """The reader when data are arriving, else None."""
        rd = self.rd()
        return rd if rd is not None and rd.status() == "LINK" else None

    def _set_hw(self, hw: str):
        """The Console for this type of board: channels, outputs, charts and pages follow."""
        b = self.board
        follow = self.cfg["graphs"] == default_graphs(b)
        b.set_hw(hw)
        if follow:
            self.cfg["graphs"] = default_graphs(b)
        self.save()
        self.v_hw.set(hw)
        self.chans_edit = [link.Channel(**vars(c)) for c in b.channels]
        self._fill_channels()
        self._show_relay_rows()
        self.graphs_edit = [dict(g, series=list(g["series"])) for g in self.cfg["graphs"]]
        self._fill_graph_editor()
        self._fill_cal_list()

    def _pick_hw(self, hw: str):
        if hw == self.board.hw:
            return
        self.board.hw_send = True                            # the board gets it now, or as soon as it answers
        self._hw_sent_at = 0.0
        self._set_hw(hw)

    def _show_relay_rows(self):
        for row in self.relay_rows:
            for w in row:
                w.grid() if self.board.v2 else w.grid_remove()

    def _sync_hw(self, now: float):
        """Same type of board here and in the NanoHam: a choice made here goes to it, otherwise the board's own wins
        (so a 2.0 is recognised by itself on another PC)."""
        b, rd = self.board, self._live()
        h = rd.hw() if rd else None
        if rd and b.set_ina(rd.ina()):
            self._set_hw(b.hw)                               # channels and charts shown again with the new names
        if rd is None:
            self.hw_msg.configure(text=T("si manda alla NanoHam appena collegata") if b.hw_send else "", fg=MUTED)
        elif h is None:
            self.hw_msg.configure(text=T("firmware senza scelta della scheda: aggiornalo alla 0.7.0") if b.v2 else "",
                                  fg=WARN)
        elif h["hw"] == b.hw:
            if b.hw_send:
                b.hw_send = False
                self.save()
            self.hw_msg.configure(text=f"✓ firmware {h['fw']}" + (
                f" · {T('il DAC non risponde')}" if b.v2 and not h["dac"] else ""),
                fg=WARN if b.v2 and not h["dac"] else OK)
        elif b.hw_send or b.demo:
            if now - getattr(self, "_hw_sent_at", 0.0) > 6.0:
                self._hw_sent_at = now
                self._bg(lambda: rd.set_hw(b.hw), lambda ok: None)
        else:
            self._set_hw(h["hw"])

    # ---------------------------------------------------------------- Controlli
    def _build_controls(self):
        self.ctrl = tk.Frame(self.p_ctrl.inner, bg=BG)
        self.ctrl.pack(anchor="w", fill="x", padx=2, pady=(4, 20))
        self.dac_ui, self.in_ui = {}, {}

    def _card(self, master, title: str) -> tk.Frame:
        f = tk.Frame(master, bg=CARD, highlightthickness=1, highlightbackground="#c9cdd6")
        tk.Label(f, text=title, font=(FONT, 12, "bold"), bg=CARD, fg=TEXT).pack(anchor="w", padx=14, pady=(10, 2))
        return f

    def _radio(self, master, text, value, var, cmd):
        return tk.Radiobutton(master, text=text, value=value, variable=var, command=cmd, bg=CARD, activebackground=CARD,
                              font=(FONT, 10), selectcolor="#fff", highlightthickness=0)

    def _fill_controls(self):
        """Rebuilt with the tiles, when channels, outputs or type of board change."""
        b = self.board
        for w in self.ctrl.winfo_children():
            w.destroy()
        self.dac_ui, self.in_ui = {}, {}
        self.ctrl_msg = tk.Label(self.ctrl, bg=BG, fg=MUTED, font=(FONT, 10), anchor="w", justify="left")
        self.ctrl_msg.pack(fill="x", pady=(0, 8))
        outs = tk.Frame(self.ctrl, bg=BG)
        outs.pack(fill="x")
        self._output_tiles(outs, 4)
        if b.v2:
            tk.Label(self.ctrl, text=T("Uscite DAC 0-5 V"), font=(FONT, 11, "bold"), bg=BG, fg=TEXT, anchor="w") \
                .pack(fill="x", pady=(20, 0))
            tk.Frame(self.ctrl, bg=GROUP, height=3).pack(fill="x", pady=(2, 8))
            row = tk.Frame(self.ctrl, bg=BG)
            row.pack(anchor="w")
            for k in "AB":
                self._dac_card(row, k).pack(side="left", padx=(0, 14), anchor="n")
        tk.Label(self.ctrl, text=T("Ingressi"), font=(FONT, 11, "bold"), bg=BG, fg=TEXT, anchor="w") \
            .pack(fill="x", pady=(20, 0))
        tk.Frame(self.ctrl, bg=GROUP, height=3).pack(fill="x", pady=(2, 8))
        row = tk.Frame(self.ctrl, bg=BG)
        row.pack(anchor="w")
        low, high = ((T("contatto chiuso (ponticello inserito)"), T("tensione presente, 3,3-24 V (ponticello tolto)"))
                     if b.v2 else (T("ingresso basso (0 V)"), T("ingresso alto (3,3 V)")))
        for i in (1, 2):
            c = b.channel(6 + i)
            f = self._card(row, f"IN{i} · {c.name if c else f'CH{6 + i}'}")
            f.pack(side="left", padx=(0, 14), anchor="n")
            st = tk.Label(f, bg=CARD, font=(FONT, 16, "bold"))
            st.pack(anchor="w", padx=14)
            tk.Label(f, text=T("Attivo quando:"), bg=CARD, fg=MUTED, font=(FONT, 9)).pack(anchor="w", padx=14)
            v = tk.StringVar()
            for val, text in (("L", low), ("H", high)):
                self._radio(f, text, val, v, lambda i=i, v=v: self._set_input(i, v.get())).pack(anchor="w", padx=10)
            tk.Frame(f, bg=CARD, height=8).pack()
            self.in_ui[i] = (st, v)
        f = self._card(row, "READ1 (A0)")
        f.pack(side="left", padx=(0, 14), anchor="n")
        self.a0_lbl = tk.Label(f, bg=CARD, font=(FONT, 16, "bold"))
        self.a0_lbl.pack(anchor="w", padx=14)
        tk.Label(f, text=T("Si legge come:"), bg=CARD, fg=MUTED, font=(FONT, 9)).pack(anchor="w", padx=14)
        self.v_a0 = tk.StringVar()
        for val, text in (("A", T("corrente, sensore ACS712-30A")), ("V", T("tensione, 0-5 V"))):
            self._radio(f, text, val, self.v_a0, lambda: self._set_a0(self.v_a0.get())).pack(anchor="w", padx=10)
        tk.Frame(f, bg=CARD, height=8).pack()

    def _dac_card(self, master, k: str) -> tk.Frame:
        b = self.board
        c = b.channel(link.DAC_CH[k])
        name = c.name if c else f"DAC {k}"
        f = self._card(master, f"DAC {k}" + (f" · {name}" if name != f"DAC {k}" else ""))
        ui = {"seen": None, "vars": [tk.StringVar() for _ in range(4)], "mode": tk.StringVar(value="MAN"),
              "val": tk.StringVar(value="0.000"), "src": tk.StringVar()}
        self.dac_ui[k] = ui
        top = tk.Frame(f, bg=CARD)
        top.pack(fill="x", padx=14)
        ui["big"] = tk.Label(top, text="—", bg=CARD, fg=OFF, font=(FONT, 24, "bold"), width=9, anchor="w")
        ui["big"].pack(side="left")
        ui["cv"] = tk.Canvas(top, width=190, height=74, bg=CARD, highlightthickness=0)
        ui["cv"].pack(side="right")
        ui["now"] = tk.Label(f, bg=CARD, fg=MUTED, font=(FONT, 9), anchor="w", width=68)
        ui["now"].pack(fill="x", padx=14)
        rr = tk.Frame(f, bg=CARD)
        rr.pack(anchor="w", padx=10, pady=(6, 0))
        for m, text in DAC_MODE_TEXT.items():
            self._radio(rr, T(text), m, ui["mode"], lambda: self._show_dac_mode(k)).pack(side="left", padx=(0, 14))
        ui["form"] = tk.Frame(f, bg=CARD, height=96)
        ui["form"].pack(fill="x", padx=14, pady=(4, 0))
        ui["form"].pack_propagate(False)
        man = ui["MAN"] = tk.Frame(ui["form"], bg=CARD)
        ui["scale"] = tk.Scale(man, from_=0, to=link.DAC_MAX_V, resolution=0.01, orient="horizontal", length=300,
                               showvalue=False, bg=CARD, troughcolor="#eceef2", highlightthickness=0, bd=0,
                               activebackground=ACCENT, command=lambda v: ui["val"].set(f"{float(v):.3f}"))
        ui["scale"].grid(row=0, column=0, padx=(0, 10), pady=(12, 0))
        ui["scale"].bind("<ButtonRelease-1>", lambda e: self._send_dac(k))
        e = ttk.Entry(man, textvariable=ui["val"], width=8)
        e.grid(row=0, column=1, pady=(12, 0))
        e.bind("<Return>", lambda e: self._send_dac(k))
        tk.Label(man, text="V", bg=CARD).grid(row=0, column=2, pady=(12, 0))
        auto = ui["AUTO"] = tk.Frame(ui["form"], bg=CARD)
        srcs = [x for x in b.channels if x.enabled and x.n <= 20]
        ui["map"] = {f"CH{x.n} · {x.name}" + (f" ({x.unit})" if x.unit and not x.logic else ""): x.n for x in srcs}
        tk.Label(auto, text=T("Segue il canale"), bg=CARD, fg=MUTED, font=(FONT, 9)).grid(row=0, column=0, columnspan=2,
                                                                                       sticky="w")
        ttk.Combobox(auto, textvariable=ui["src"], values=list(ui["map"]), width=30, state="readonly") \
            .grid(row=0, column=1, columnspan=3, sticky="w", padx=(30, 0))
        ui["labels"] = []
        for j, v in enumerate(ui["vars"]):
            lb = tk.Label(auto, bg=CARD, fg=MUTED, font=(FONT, 9))
            lb.grid(row=1, column=j, sticky="w", pady=(6, 0))
            ui["labels"].append(lb)
            ttk.Entry(auto, textvariable=v, width=10).grid(row=2, column=j, sticky="w", padx=(0, 12))
        bb = tk.Frame(f, bg=CARD)
        bb.pack(anchor="w", padx=14, pady=(6, 12))
        Btn(bb, T("Applica"), lambda: self._send_dac(k), primary=True).pack(side="left")
        Btn(bb, T("Metti a 0 V"), lambda: self._send_dac(k, link.DacSet())).pack(side="left", padx=8)
        ui["msg"] = tk.Label(bb, bg=CARD, fg=OK, font=(FONT, 9))
        ui["msg"].pack(side="left", padx=4)
        self._show_dac_mode(k)
        return f

    def _show_dac_mode(self, k: str):
        ui = self.dac_ui[k]
        m = ui["mode"].get()
        ui["MAN"].pack_forget()
        ui["AUTO"].pack_forget()
        ui["MAN" if m == "MAN" else "AUTO"].pack(anchor="w")
        if m != "MAN":
            for lb, t in zip(ui["labels"], DAC_FIELDS[m]):
                lb.configure(text=T(t))
            if not ui["src"].get() and ui["map"]:
                ui["src"].set(next(iter(ui["map"])))
            if ui.get("filled") != m:                        # sensible start: the channel's full scale, half of it
                ui["filled"] = m
                c = self.board.channel(ui["map"].get(ui["src"].get(), 1))
                fs = c.full_scale if c and not c.logic else 1.0
                for v, x in zip(ui["vars"], (0, fs, 0, 5) if m == "PROP" else (fs / 2, fs * 0.02, 0, 5)):
                    v.set(f"{x:g}")

    def _dac_form(self, k: str) -> link.DacSet:
        """The form as a setting for the board; ValueError with the reason when something is wrong."""
        ui = self.dac_ui[k]
        m = ui["mode"].get()

        def num(v):
            try:
                return float(v.get().replace(",", "."))
            except ValueError:
                raise ValueError(f"«{v.get()}» {T('non è un numero')}") from None
        if m == "MAN":
            d = link.DacSet("MAN", num(ui["val"]))
        else:
            n = ui["map"].get(ui["src"].get())
            if n is None:
                raise ValueError(T("scegli il canale da seguire"))
            d = dac_to_board(link.DacSet(m, 0.0, n, tuple(num(v) for v in ui["vars"])), self.board.channel(n))
        err = d.error()
        if err:
            raise ValueError(T(err))
        return d

    def _send_dac(self, k: str, d: link.DacSet | None = None):
        ui, rd = self.dac_ui[k], self._live()
        try:
            d = d or self._dac_form(k)
        except ValueError as e:
            ui["msg"].configure(text=T(str(e)), fg=BAD)
            return
        if rd is None:
            ui["msg"].configure(text=T("la NanoHam non è collegata"), fg=BAD)
            return
        ui["msg"].configure(text=T("Invio…"), fg=MUTED)

        def done(ok):
            if ui["msg"].winfo_exists():
                ui["msg"].configure(text=f"✓ {T('confermato dalla NanoHam')}" if ok else T("nessuna conferma"),
                                    fg=OK if ok else BAD)
        self._bg(lambda: rd.set_dac(k, d), done)

    def _set_input(self, i: int, level: str):
        rd = self._live()
        if rd:
            self._bg(lambda: rd.set_input_level(i, level), self._ctrl_done)

    def _set_a0(self, kind: str):
        rd = self._live()
        if not rd:
            return

        def done(ok):
            self._ctrl_done(ok)
            c = self.board.channel(9)
            if ok and c and c.unit == ("A" if kind == "V" else "V"):   # the channel follows, unless already changed by hand
                c.unit, c.full_scale, c.decimals = ("V", 5.0, 3) if kind == "V" else ("A", 30.0, 2)
                if c.name in (A0_AMP_NAME, A0_VOLT_NAME):
                    c.name = A0_VOLT_NAME if kind == "V" else A0_AMP_NAME
                self._set_hw(self.board.hw)
        self._bg(lambda: rd.set_a0(kind), done)

    def _ctrl_done(self, ok):
        self._ctrl_err_until = 0.0 if ok else time.time() + 6.0

    def _update_controls(self, now: float):
        if self.nb.index("current") != TAB_CTRL or not self.in_ui:
            return
        b, rd = self.board, self._live()
        h = rd.hw() if rd else None
        if rd is None:
            msg = T("La NanoHam non è collegata: i comandi partono solo con il link attivo."), MUTED
        elif h is None:
            msg = T("Questa NanoHam ha un firmware vecchio: DAC, relè e verso degli ingressi richiedono la 0.7.0."), WARN
        elif now < getattr(self, "_ctrl_err_until", 0.0):
            msg = T("La NanoHam non ha confermato: riprova."), BAD
        elif b.v2 and not h["dac"]:
            msg = T("Il DAC (0x60) non risponde: controlla la scheda."), BAD
        else:
            msg = f"NanoHam {h['hw']} · firmware {h['fw']}", MUTED
        self.ctrl_msg.configure(text=msg[0], fg=msg[1])
        live_col = DEMO_COLOR if b.demo else OK
        for i, (st, v) in self.in_ui.items():
            c = b.channel(6 + i)
            r = rd.raw(6 + i, now) if rd else None
            st.configure(text="—" if r is None else (c.fmt(c.value(r)) if c else f"{r:.0f}"),
                         fg=live_col if r is not None and r >= 0.5 else OFF)
            v.set(h[f"in{i}"] if h else "")
        c = b.channel(9)
        r = rd.raw(9, now) if rd else None
        self.a0_lbl.configure(text="—" if r is None or c is None else f"{c.fmt(c.value(r))} {c.unit}",
                              fg=OFF if r is None else live_col)
        self.v_a0.set(h["a0"] if h else "")
        for k, ui in self.dac_ui.items():
            d = rd.dac(k) if rd else None
            out = rd.raw(link.DAC_CH[k], now) if rd else None
            ui["big"].configure(text="—" if out is None else f"{out:.3f} V", fg=OFF if out is None else live_col)
            src = b.channel(d.ch) if d else None
            ui["now"].configure(text=f"{T('Sulla scheda')}: {dac_text(d, src)}" if d else
                                T("Sulla scheda: nessuna risposta"))
            if d and d != ui["seen"]:                        # changed on the board: the form follows
                ui["seen"] = d
                self._fill_dac_form(k, d)
            self._draw_dac(ui["cv"], d, rd.raw(d.ch, now) if d and d.mode != "MAN" else None, out, live_col)

    def _fill_dac_form(self, k: str, d: link.DacSet):
        ui = self.dac_ui[k]
        ui["mode"].set(d.mode)
        if d.mode == "MAN":
            ui["scale"].set(d.value)
            ui["val"].set(f"{d.value:.3f}")
        else:
            ui["filled"] = d.mode
            lab = next((t for t, n in ui["map"].items() if n == d.ch), "")
            ui["src"].set(lab)
            for v, x in zip(ui["vars"], dac_to_shown(d, self.board.channel(d.ch)).p):
                v.set(f"{x:.6g}")
        self._show_dac_mode(k)

    @staticmethod
    def _draw_dac(cv: tk.Canvas, d: link.DacSet | None, x: float | None, out: float | None, col: str):
        """The output against the channel it follows, with a dot where it is now."""
        cv.delete("all")
        if d is None or d.mode == "MAN":
            return
        L, R, T_, B = 26, 182, 8, 62
        a, b, lo, hi = d.p
        if d.mode == "PROP":
            m = abs(b - a) * 0.2
            x0, x1 = min(a, b) - m, max(a, b) + m
            first, last = (lo, hi) if a < b else (hi, lo)
            pts = [(x0, first), (min(a, b), first), (max(a, b), last), (x1, last)]
        else:
            m = max(abs(a) * 0.5, b * 2, 0.5)
            x0, x1 = a - m, a + m
            pts = [(x0, lo), (a, lo), (a, hi), (x1, hi)]

        def X(v):
            return L + (min(max(v, x0), x1) - x0) / (x1 - x0) * (R - L)

        def Y(v):
            return B - v / link.DAC_MAX_V * (B - T_)
        for v in (0, 5):
            cv.create_line(L, Y(v), R, Y(v), fill="#e6e9ef")
            cv.create_text(L - 5, Y(v), anchor="e", text=f"{v} V", font=(FONT, 7), fill=MUTED)
        if d.mode == "THR" and b > 0:
            cv.create_line(X(a), Y(hi), X(a - b), Y(hi), X(a - b), Y(lo), fill="#a5b4c4", dash=(3, 2))
        cv.create_line(*[z for px, py in pts for z in (X(px), Y(py))], fill=GROUP, width=2)
        if x is not None and out is not None:
            cv.create_oval(X(x) - 5, Y(out) - 5, X(x) + 5, Y(out) + 5, fill=col, outline="#fff", width=2)

    # ---------------------------------------------------------------- Calibrazione
    def _build_cal(self):
        """Calibration by hand with a reference multimeter (Fluke): some points per channel, least squares, saved in
        the board. Inputs: known voltage at the terminal. DAC: known setting, voltage read at the output."""
        f = self.p_cal
        ttk.Label(f, text=T("Calibrazione con il multimetro"), style="H.TLabel").pack(anchor="w", padx=10, pady=(4, 2))
        ttk.Label(f, style="Muted.TLabel", wraplength=1100, justify="left",
                  text=T("Compensa la tolleranza di partitori, sensori e DAC. Per tensioni e DAC servono da 2 a 5 punti letti "
                         "con il Fluke, per temperature e corrente ne basta uno. La Console calcola guadagno e offset e li "
                         "salva nella NanoHam.")).pack(anchor="w", padx=10)
        row = tk.Frame(f, bg=BG)
        row.pack(anchor="w", padx=10, pady=12)
        left = self._card(row, T("Cosa calibrare"))
        left.pack(side="left", anchor="n", padx=(0, 14))
        self.cal_list = tk.Frame(left, bg=CARD)
        self.cal_list.pack(anchor="w", padx=10, pady=(0, 10))
        right = tk.Frame(row, bg=CARD, highlightthickness=1, highlightbackground="#c9cdd6")
        right.pack(side="left", anchor="n")
        self.cal_title = tk.Label(right, bg=CARD, fg=TEXT, font=(FONT, 12, "bold"))
        self.cal_title.pack(anchor="w", padx=14, pady=(10, 4))
        self.cal_help = tk.Label(right, bg=CARD, fg=TEXT, font=(FONT, 10), justify="left", anchor="w", wraplength=700)
        self.cal_help.pack(anchor="w", padx=14)
        self.cal_warn = tk.Label(right, bg=CARD, fg=WARN, font=(FONT, 10, "bold"), justify="left", anchor="w", wraplength=700)
        self.cal_warn.pack(anchor="w", padx=14)
        live = tk.Frame(right, bg=CARD)
        live.pack(anchor="w", padx=14, pady=(8, 4))
        self.cal_live = tk.Label(live, bg=CARD, fg=OFF, font=(FONT, 24, "bold"), width=11, anchor="w")
        self.cal_live.pack(side="left")
        self.cal_stab = tk.Label(live, bg=CARD, fg=MUTED, font=(FONT, 11, "bold"), width=26, anchor="w")
        self.cal_stab.pack(side="left")
        self.cal_set_row = tk.Frame(right, bg=CARD)          # DAC only: the voltage to put out
        self.cal_set_row.pack(anchor="w", padx=14)
        er = tk.Frame(right, bg=CARD)
        er.pack(anchor="w", padx=14, pady=(6, 6))
        self.cal_entry_lbl = tk.Label(er, bg=CARD, font=(FONT, 10))
        self.cal_entry_lbl.pack(side="left")
        self.v_fluke = tk.StringVar()
        e = ttk.Entry(er, textvariable=self.v_fluke, width=10)
        e.pack(side="left", padx=8)
        e.bind("<Return>", lambda e: self._cal_add())
        Btn(er, T("Aggiungi punto"), self._cal_add, primary=True).pack(side="left")
        Btn(er, T("Togli ultimo"), self._cal_drop).pack(side="left", padx=8)
        self.cal_tv = ttk.Treeview(right, columns=("n", "f", "r", "e"), show="headings", height=5)
        self.cal_tv.heading("n", text=T("Punto"))
        for c, w in (("n", 70), ("f", 150), ("r", 250), ("e", 230)):      # the other headings have the unit: _cal_select
            self.cal_tv.column(c, width=w, anchor="center", stretch=False)
        self.cal_tv.pack(padx=14, pady=(2, 4))
        self.cal_res = tk.Label(right, bg=CARD, fg=TEXT, font=(FONT, 10), anchor="w", justify="left")
        self.cal_res.pack(anchor="w", padx=14)
        bb = tk.Frame(right, bg=CARD)
        bb.pack(anchor="w", padx=14, pady=(8, 14))
        self.cal_save = Btn(bb, T("Salva nella NanoHam"), self._cal_store, primary=True)
        self.cal_save.pack(side="left")
        Btn(bb, T("Togli la calibrazione"), self._cal_reset).pack(side="left", padx=8)
        self.cal_msg = tk.Label(bb, bg=CARD, fg=OK, font=(FONT, 9))
        self.cal_msg.pack(side="left", padx=4)
        self.v_cal = tk.StringVar(value="2")
        self.cal_pts: list[tuple[float, float]] = []         # x, y of the fit (see _cal_add)
        self.cal_out: float | None = None                    # DAC: the voltage set for the point in progress
        self._cal_asked = self._cal_get_at = 0.0
        self._cal_sig = None
        self._fill_cal_list()

    def _cal_ids(self) -> list[str]:
        rd = self._live()
        h = rd.hw() if rd else None
        c9 = self.board.channel(9)
        volts = h["a0"] == "V" if h else bool(c9 and c9.unit == "V")
        return [i for i in link.CAL_IDS if i != ("C" if volts else "9")] + (["A", "B"] if self.board.v2 else [])

    def _fill_cal_list(self):
        if not hasattr(self, "cal_list"):
            return
        for w in self.cal_list.winfo_children():
            w.destroy()
        ids = self._cal_ids()
        if self.v_cal.get() not in ids:
            self.v_cal.set("2")
        self.cal_lbl = {}
        for i in ids:
            n = link.cal_ch(i)
            c = self.board.channel(n)
            text = f"CH{n} · {c.name if c else ''} · {T(CAL_WHERE[i])}" if n else CAL_WHERE[i]
            self._radio(self.cal_list, text, i, self.v_cal, self._cal_select).pack(anchor="w")
            lb = tk.Label(self.cal_list, bg=CARD, fg=MUTED, font=(FONT, 9))
            lb.pack(anchor="w", padx=(26, 0), pady=(0, 4))
            self.cal_lbl[i] = lb
        self._cal_select()

    def _cal_select(self):
        i = self.v_cal.get()
        self._cal_dac_off()
        self.cal_pts = []
        self.cal_msg.configure(text="")
        self._cal_asked = 0.0                                # raw values of the new choice at once
        n, unit = link.cal_ch(i), link.cal_unit(i)
        self.cal_title.configure(text=f"CH{n} · {T(CAL_WHERE[i])}" if i in link.CAL_SENSOR else T(CAL_WHERE[i]))
        self.cal_entry_lbl.configure(text=f"{T('Valore letto sul Fluke')} ({unit})")
        self.cal_tv.heading("f", text=f"Fluke ({unit})")
        self.cal_tv.heading("r", text=f"{T('NanoHam senza calibrazione')} ({unit})")
        self.cal_tv.heading("e", text=f"{T('Errore dopo la calibrazione')} ({'mV' if unit == 'V' else unit})")
        for w in self.cal_set_row.winfo_children():
            w.destroy()
        full = link.CAL_FULL_V.get(i)
        if unit == "°C":
            self.cal_help.configure(text=T("1. Metti la termocoppia del Fluke a contatto con la sonda LM35 e aspetta che siano alla stessa temperatura.") + "\n"
                                    + T("2. Quando compare STABILE scrivi i gradi del Fluke e premi Aggiungi punto.") + "\n"
                                    + T("3. Un punto corregge lo scostamento. Un secondo punto, almeno 10 °C più caldo, corregge anche il guadagno."))
        elif unit == "A":
            self.cal_help.configure(text=T("1. Metti il Fluke in serie al sensore, sull'ingresso 10 A. Non superare 10 A.") + "\n"
                                    + T("2. Senza corrente aspetta STABILE, scrivi 0 e premi Aggiungi punto: corregge lo zero.") + "\n"
                                    + T("3. Ripeti con una corrente di almeno 2 A, meglio vicino a quella che usi: corregge anche il guadagno."))
        elif n:
            vs = " · ".join(f"{full * k:.3g} V" for k in (0.1, 0.5, 0.9))
            self.cal_help.configure(text=T("1. Collega l'alimentatore da banco all'ingresso, con il Fluke in parallelo.") + "\n"
                                    + T("2. Imposta una tensione e aspetta STABILE. Tensioni consigliate:") + f" {vs}\n"
                                    + T("3. Scrivi il valore del Fluke e premi Aggiungi punto. Ripeti con le altre."))
        else:
            self.cal_help.configure(text=T("1. Scollega il carico e metti il Fluke sull'uscita.") + "\n"
                                    + T("2. Premi una tensione: la NanoHam la mette in uscita e lascia il modo automatico.") + "\n"
                                    + T("3. Scrivi il valore del Fluke e premi Aggiungi punto. Ripeti con le altre."))
            for v in (0.5, 1.5, 2.5, 3.5, 4.5):
                Btn(self.cal_set_row, f"{v:g} V", lambda v=v: self._cal_dac(v)).pack(side="left", padx=(0, 6))
        self._cal_table()

    def _cal_dac_off(self):
        """The DAC output being calibrated goes back to 0 V when the page or the choice changes."""
        on, self.cal_out = self.cal_out, None
        rd = self._live()
        if on is not None and rd is not None:
            self._bg(lambda i=self.cal_dac: rd.set_dac(i, link.DacSet()), lambda ok: None)

    def _cal_dac(self, v: float):
        i, rd = self.v_cal.get(), self._live()
        if rd is None:
            return
        self.cal_out, self.cal_dac = None, i

        def done(ok):
            if self.v_cal.get() == i:
                self.cal_out = v                             # also without an answer: it may be out, _cal_dac_off
                if not ok:
                    self._cal_dac_off()
                    self.cal_msg.configure(text=T("nessuna conferma"), fg=BAD)
        self._bg(lambda: rd.set_dac(i, link.DacSet("MAN", v)), done)

    def _cal_reading(self) -> tuple[float, bool] | None:
        """(volts the board works with before calibration, steady?) for the selected channel; None = not known."""
        i, rd = self.v_cal.get(), self._live()
        if rd is None:
            return None
        if i in link.CAL_SENSOR:
            _, move, secs, _ = link.CAL_SENSOR[i]
            m = rd.raw_mean(i, secs) or rd.raw_mean(i)       # shown at once, steady only over the whole time
            return (m[0], m[1] <= move and rd.raw_mean(i, secs) is not None) if m else None
        if link.cal_ch(i):
            m = rd.raw_mean(i)
            return (m[0], m[1] <= max(0.01, link.CAL_FULL_V[i] * 0.003)) if m else None
        c = rd.calibration(i)
        if self.cal_out is None or c is None:
            return None
        lsb = 5.12 / 4096                                    # what was really written in the DAC
        return round((self.cal_out * c["gain"] + c["offset"]) / lsb) * lsb, True

    def _cal_add(self):
        r = self._cal_reading()
        try:
            f = float(self.v_fluke.get().replace(",", "."))
        except ValueError:
            self.cal_msg.configure(text=T("scrivi il valore letto sul Fluke"), fg=BAD)
            return
        if r is None or not r[1]:
            self.cal_msg.configure(text=T("aspetta che la lettura sia stabile"), fg=BAD)
            return
        self.cal_pts.append((r[0], f) if link.cal_ch(self.v_cal.get()) else (f, r[0]))   # DAC: from wanted to written
        self.v_fluke.set("")
        self.cal_msg.configure(text="")
        self._cal_table()

    def _cal_drop(self):
        self.cal_pts = self.cal_pts[:-1]
        self._cal_table()

    def _cal_fit(self) -> tuple[float, float] | str:
        """(gain, offset) from the points taken so far, or why there is none yet."""
        i, rd = self.v_cal.get(), self._live()
        if i in link.CAL_SENSOR:
            c = rd.calibration(i) if rd else None
            return link.sensor_fit(i, self.cal_pts, c["gain"] if c else 1.0)
        return link.cal_check(self.cal_pts, link.CAL_FULL_V[i]) or link.fit_line(self.cal_pts)

    def _cal_offset(self, i: str, o: float) -> str:
        return f"{o * 1000:+.1f} mV" if link.cal_unit(i) == "V" else f"{o:+.2f} {link.cal_unit(i)}"

    def _cal_table(self):
        self.cal_tv.delete(*self.cal_tv.get_children())
        i = self.v_cal.get()
        fit = self._cal_fit()
        err = fit if isinstance(fit, str) else None
        g, o = (1.0, 0.0) if err else fit
        volts = link.cal_unit(i) == "V"
        dec = 4 if volts else 2
        for k, (x, y) in enumerate(self.cal_pts):
            f, r = (y, x) if link.cal_ch(i) else (x, y)
            self.cal_tv.insert("", "end", values=(k + 1, f"{f:.{dec}f}", f"{r:.{dec}f}", "" if err else
                                                  f"{(g * x + o - y) * 1000:+.1f}" if volts else f"{g * x + o - y:+.2f}"))
        self.cal_res.configure(text=T(err) if err else f"{T('Guadagno')} {g:.5f} · offset {self._cal_offset(i, o)}",
                               fg=MUTED if err else TEXT)
        self.cal_save.configure(state="disabled" if err else "normal")

    def _cal_send(self, gain: float, offset: float, date: str, text: str):
        i, rd = self.v_cal.get(), self._live()
        if rd is None:
            self.cal_msg.configure(text=T("la NanoHam non è collegata"), fg=BAD)
            return
        self.cal_msg.configure(text=T("Invio…"), fg=MUTED)

        def work():
            ok = rd.set_calibration(i, gain, offset, date)
            if ok and not link.cal_ch(i):
                rd.set_dac(i, link.DacSet())                 # the output back to 0 V
            return ok

        def done(ok):
            if self.v_cal.get() != i:
                return
            if ok:
                self._cal_select()
            self.cal_msg.configure(text=f"✓ {T(text)}" if ok else T("La NanoHam non ha confermato: riprova."),
                                   fg=OK if ok else BAD)
        self._bg(work, done)

    def _cal_store(self):
        fit = self._cal_fit()
        if not isinstance(fit, str):
            self._cal_send(*fit, time.strftime("%Y%m%d"), "Calibrazione salvata.")

    def _cal_reset(self):
        if messagebox.askyesno("nanoHam Console", T("Togliere la calibrazione di questo canale e tornare ai valori nominali?")):
            self._cal_send(1.0, 0.0, "0", "Calibrazione tolta.")

    def _update_cal(self, now: float):
        if self.nb.index("current") != TAB_CAL:
            if self.cal_out is not None:
                self._cal_dac_off()
            return
        rd = self._live()
        h = rd.hw() if rd else None
        sig = (tuple(self._cal_ids()), tuple((c.n, c.name) for c in self.board.channels))
        if sig != self._cal_sig:
            self._cal_sig = sig
            self._fill_cal_list()
        i = self.v_cal.get()
        n, unit, new_fw = link.cal_ch(i), link.cal_unit(i), link.cal_firmware(i)
        if h and not link.fw_ok(h["fw"], new_fw):
            h = None                                         # this firmware does not calibrate it: say so below
        if h and any(rd.calibration(k) is None for k in self.cal_lbl) and now - self._cal_get_at > 2.0:
            self._cal_get_at = now
            rd.send(link.with_checksum("CALGET"))
        if h and n and now - self._cal_asked > 3.0:
            self._cal_asked = now                            # the board sends the raw values for 10 s each time
            rd.send(link.with_checksum(f"CALRAW,{n}"))
        for k, lb in self.cal_lbl.items():
            c = rd.calibration(k) if rd else None
            if c is None:
                t = "—"
            elif c["gain"] == 1 and c["offset"] == 0:
                t = T("valori nominali")
            else:
                t = f"{T('guadagno')} {c['gain']:.5f} · offset {self._cal_offset(k, c['offset'])}" + (
                    f" · {T('del')} {c['date']}" if c["date"] else "")
            lb.configure(text=t)
        w = rd.wifi() if rd else None
        ch = self.board.channel(n)
        warn = []
        if unit == "°C" and not self.board.v2 and w and w["mode"] != "FIBER":
            warn.append(T("Il Wi-Fi è acceso: sulla NanoHam 1.1 disturba le sonde LM35. Per calibrarle passa a «Fibra ottica» in Configurazione."))
        if i in link.CAL_SENSOR and ch and (ch.scale != 1 or ch.offset != 0):
            warn.append(T("Questo canale ha già Rapporto o Offset in Configurazione, che si aggiungono alla calibrazione: di solito vanno rimessi a 1 e 0."))
        self.cal_warn.configure(text="\n".join(warn))
        r = self._cal_reading() if h else None
        if r is None:
            self.cal_live.configure(text="—", fg=OFF)
            self.cal_stab.configure(fg=MUTED, text=T("NanoHam non collegata") if rd is None else
                                    (f"{T('serve il firmware')} {new_fw}" if h is None else
                                     (T("aspetta…") if n else T("scegli una tensione"))))
        else:
            v = r[0] if n else self.cal_out
            self.cal_live.configure(text=f"{v:.3f} V" if unit == "V" else f"{v:.2f} {unit}", fg=DEMO_COLOR if self.board.demo else OK)
            self.cal_stab.configure(text=("● " + (T("STABILE") if n else T("in uscita"))) if r[1] else
                                    T("in movimento…"), fg=OK if r[1] else WARN)

    # ---------------------------------------------------------------- Log
    def _build_log(self):
        f = self.p_log
        ttk.Label(f, text=T("Registrazione su file CSV"), style="H.TLabel").pack(anchor="w", padx=10, pady=(10, 2))
        ttk.Label(f, style="Muted.TLabel", text=T("Un file per giorno (UTC), separatore «;», valori già scalati, con gli "
                                                  "allarmi attivi. Si apre con Excel o LibreOffice. Registra anche con "
                                                  "la finestra ridotta a icona.")).pack(anchor="w", padx=10)
        row = tk.Frame(f, bg=BG)
        row.pack(anchor="w", padx=10, pady=10)
        self.v_log_on = tk.BooleanVar(value=self.cfg["log_on"])
        ttk.Checkbutton(row, text=T("Registra"), variable=self.v_log_on, command=self._save_log).pack(side="left")
        tk.Label(row, text="   " + T("Cartella"), bg=BG).pack(side="left")
        self.v_log_dir = tk.StringVar(value=self.cfg["log_dir"])
        ttk.Entry(row, textvariable=self.v_log_dir, width=60).pack(side="left", padx=4)
        Btn(row, "…", self._pick_dir).pack(side="left")
        tk.Label(row, text="   " + T("Ogni (s)"), bg=BG).pack(side="left")
        self.v_log_every = tk.StringVar(value=f"{self.cfg['log_every_s']:g}")
        ttk.Spinbox(row, textvariable=self.v_log_every, from_=0.1, to=3600, increment=0.5, width=6) \
            .pack(side="left", padx=4)
        Btn(row, T("Salva"), self._save_log, primary=True).pack(side="left", padx=8)
        Btn(row, T("Apri cartella"), self._open_dir).pack(side="left")
        self.log_status = tk.Label(f, bg=BG, fg=MUTED, font=(FONT, 10))
        self.log_status.pack(anchor="w", padx=10)

    def _pick_dir(self):
        d = filedialog.askdirectory(initialdir=self.v_log_dir.get() or None)
        if d:
            self.v_log_dir.set(d)
            self._save_log()

    def _open_dir(self):
        d = self.v_log_dir.get()
        os.makedirs(d, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(d)                                   # noqa: S606 (opens Explorer)
        else:
            subprocess.Popen(["xdg-open", d])

    def _save_log(self):
        try:
            every = max(0.1, float(self.v_log_every.get().replace(",", ".")))
        except ValueError:
            every = 1.0
        self.cfg.update(log_on=self.v_log_on.get(), log_dir=self.v_log_dir.get(), log_every_s=every)
        self.save()

    def _update_log(self):
        lg = link.logger()
        if lg.error:
            self.log_status.configure(text=f"{T('Errore di scrittura')}: {lg.error}", fg=BAD)
        elif self.cfg["log_on"] and lg.last_path:
            self.log_status.configure(text=f"{T('Sto scrivendo in')} {lg.last_path}", fg=OK)
        else:
            self.log_status.configure(text=T("Registrazione spenta.") if not self.cfg["log_on"]
                                      else T("In attesa di dati…"), fg=MUTED)

    # ---------------------------------------------------------------- timers
    LINK_HELP = {
        "FIBER": "La NanoHam trasmette solo in fibra, Wi-Fi spento. Il PC la legge dalla porta COM. Immune alla RF.",
        "WIFI": "La NanoHam trasmette solo in Wi-Fi (la fibra resta muta, ma accetta ancora i comandi). Il PC la "
                "legge in rete. Il cambio si manda dalla fibra: poi il PC passa da solo al Wi-Fi.",
        "BOTH": "La NanoHam trasmette in fibra e in Wi-Fi. Questo PC la legge dalla fibra; in Wi-Fi la può leggere "
                "un altro PC con nanoHam Console."}

    def _mode_picked(self):
        """«Fibra ottica» or «Fibra e Wi-Fi» picked while the PC reads the fiber: it counts at once (the fiber keeps
        talking either way), the NanoHam gets it over the fiber within seconds. «Wi-Fi» still needs «Salva»."""
        self._show_link_fields()
        b, m = self.board, self.v_mode.get()
        if not b.wifi and m != b.mode and (m == "FIBER" or (m == "BOTH" and b.wifi_ssid)):
            b.mode = m
            self.save()

    def _show_link_fields(self):
        """Only the fields the chosen link needs: COM port for the fiber, network for the Wi-Fi."""
        m = self.v_mode.get()
        self.link_help.configure(text=T(self.LINK_HELP[m]))
        for w in (self.fiber_row, self.wifi_rows, self.state_box, self.link_bb):
            w.pack_forget()
        if m in ("FIBER", "BOTH"):
            self.fiber_row.pack(anchor="w", padx=10, pady=(8, 0))
        if m in ("WIFI", "BOTH"):
            self.wifi_rows.pack(anchor="w", padx=10, pady=(8, 0))
        self.state_box.pack(anchor="w", padx=10, pady=(8, 0))
        self.link_bb.pack(anchor="w", padx=10, pady=(10, 0))

    def _update_wifi(self):
        """The board's identity and Wi-Fi state; its name, if it has one, becomes the name shown here."""
        if not getattr(self, "wifi_state", None) or not self.wifi_state.winfo_exists():
            return
        rd = self.rd()
        bid = rd.board_id() if rd else None
        b = self.board
        if bid:
            self.id_lbl.configure(text=f"{T('Codice di fabbrica')}: {bid['chip']}")
            self.side_id.configure(text=f"NanoHam {b.hw} · S/N {bid['chip']}")
            if bid["label"] and bid["label"] != b.name and not self._renaming:
                b.name = bid["label"]                        # the name saved in the board wins
                self.v_name.set(b.name)
                self.save()
                self._update_head()
        w = rd.wifi() if rd else None
        conn = bool(w and w["state"] == "OK" and w["ip"])
        if conn:                                             # the network in use and its signal, in plain sight
            try:
                rssi = int(w["rssi"])
            except ValueError:
                rssi = None
            draw_bars(self.conn_cv, rssi)
            self.conn_main.configure(text=f"{T('Collegata a')} «{w['ssid']}»")
            if rssi is not None:
                _, col, word = signal_look(rssi)
                self.conn_sig.configure(text=f"{rssi} dBm · {T('segnale')} {T(word)}", fg=col)
            else:
                self.conn_sig.configure(text="")
            self.conn_sub.configure(text=f"IP {w['ip']} · {w['name']}.local")
            if not self.wifi_conn.winfo_ismapped():
                self.wifi_conn.pack(anchor="w", pady=(0, 6), before=self.wifi_state)
        elif self.wifi_conn.winfo_ismapped():
            self.wifi_conn.pack_forget()
        if not w:
            self.wifi_state.configure(text=T("Stato del Wi-Fi: nessuna risposta (NanoHam non letta, o firmware senza Wi-Fi)."),
                                      fg=MUTED)
            return
        txt = f"NanoHam: {T(MODE_TEXT.get(w['mode'], w['mode']))} · Wi-Fi {T(WIFI_STATE_TEXT.get(w['state'], w['state']))}"
        if conn:                                             # network and signal are in the box above
            txt = f"NanoHam: {T(MODE_TEXT.get(w['mode'], w['mode']))}"
        elif w["ssid"]:
            txt += f" · {T('rete')} «{w['ssid']}»"
        self.wifi_state.configure(text=txt, fg=MUTED if conn else TEXT)
        self.pass_lbl.configure(text=T("Password (già salvata: lascia vuoto)") if w["ssid"] else T("Password"))
        if not self._wifi_filled:                            # first answer: the board's own values in the fields
            self._wifi_filled = True
            if w["ssid"] and not self.v_ssid.get():
                self.v_ssid.set(w["ssid"])
            if w["name"]:
                self.v_wname.set(w["name"])

    def _scan_wifi(self):
        """The NanoHam looks for the Wi-Fi networks around it: the list shows what it receives, strongest first."""
        rd = self.rd()
        if rd is None or rd.status() != "LINK":
            messagebox.showwarning("nanoHam Console", T("Per cercare le reti la NanoHam deve essere collegata "
                                                         "(stato LINK): le reti le cerca lei, col suo segnale."))
            return
        self.scan_btn.configure(state="disabled")
        self.scan_btn.btn.configure(text=T("Cerco…"))
        for w in self.scan_box.winfo_children():
            w.destroy()
        self.scan_box.grid()
        tk.Label(self.scan_box, text=T("La NanoHam sta cercando le reti (qualche secondo)…"), bg=CARD, fg=MUTED,
                 font=(FONT, 9)).pack(anchor="w")

        def work():
            try:
                nets = rd.scan_wifi()
            except Exception:
                nets = None
            self.root.after(0, done, nets)

        def done(nets):
            if not self.scan_btn.winfo_exists():
                return
            self.scan_btn.configure(state="normal")
            self.scan_btn.btn.configure(text=T("Cerca reti"))
            self._show_networks(nets)
        threading.Thread(target=work, daemon=True, name="nanoham-scan").start()

    def _show_networks(self, nets):
        for w in self.scan_box.winfo_children():
            w.destroy()
        self.scan_box.grid()
        if nets is None:
            tk.Label(self.scan_box, bg=CARD, fg=BAD, font=(FONT, 9),
                     text=T("Nessuna risposta: aggiorna il firmware della NanoHam (serve la ricerca reti) e riprova.")) \
                .pack(anchor="w")
            return
        if not nets:
            tk.Label(self.scan_box, text=T("La NanoHam non vede nessuna rete Wi-Fi (solo 2,4 GHz)."), bg=CARD, fg=TEXT,
                     font=(FONT, 9)).pack(anchor="w")
            return
        tk.Label(self.scan_box, bg=CARD, fg=MUTED, font=(FONT, 9),
                 text=T("Reti viste dalla NanoHam, la più forte in alto. Clicca per sceglierla:")).pack(anchor="w")
        lst = tk.Frame(self.scan_box, bg=CARD, highlightthickness=1, highlightbackground=LINE)
        lst.pack(anchor="w", pady=(4, 0))
        for n in nets[:12]:
            bars, col, word = signal_look(n["rssi"])
            row = tk.Frame(lst, bg=CARD, cursor="hand2")
            row.pack(fill="x")
            cv = tk.Canvas(row, width=30, height=20, bg=CARD, highlightthickness=0)
            draw_bars(cv, n["rssi"])
            cv.pack(side="left", padx=(8, 6), pady=3)
            q = T(word)
            a = tk.Label(row, text=f"{n['rssi']} dBm", width=8, anchor="e", bg=CARD, fg=col, font=(FONT, 10, "bold"))
            a.pack(side="left")
            b2 = tk.Label(row, text=q, width=11, anchor="w", bg=CARD, fg=MUTED, font=(FONT, 9))
            b2.pack(side="left", padx=(6, 0))
            c = tk.Label(row, text=n["ssid"], width=30, anchor="w", bg=CARD, fg=TEXT, font=(FONT, 10))
            c.pack(side="left")
            d = tk.Label(row, text=T("protetta") if n["secure"] else T("aperta"), width=9, anchor="w", bg=CARD, fg=MUTED,
                         font=(FONT, 9))
            d.pack(side="left", padx=(0, 8))
            parts = (row, cv, a, b2, c, d)

            def pick(_e, ssid=n["ssid"]):
                self.v_ssid.set(ssid)
                for w in self.scan_box.winfo_children():
                    w.destroy()
                self.scan_box.grid_remove()
                self.e_pass.focus_set()

            def hover(_e, ps=parts, on=True):
                for w in ps:
                    w.configure(bg="#f1f3f6" if on else CARD)
            for w in parts:
                w.bind("<Button-1>", pick)
                w.bind("<Enter>", hover)
                w.bind("<Leave>", lambda e, ps=parts: hover(e, ps, False))

    def _apply_link(self):
        """Saves the link on this PC and sends name, mode and Wi-Fi to the NanoHam (if it is being read)."""
        mode = self.v_mode.get()
        name = self.v_name.get().strip() or "NanoHam"
        ssid, pw, wname = self.v_ssid.get().strip(), self.v_pass.get(), self.v_wname.get().strip() or "nanoham"
        port = self._port_map.get(self.v_port.get(), "")
        if not link.label_ok(name):
            messagebox.showwarning("nanoHam Console", T("Nome: al massimo 24 caratteri, senza virgole."))
            return
        if mode != "FIBER":
            if not ssid:
                messagebox.showwarning("nanoHam Console", T("Scrivi il nome della rete Wi-Fi (SSID)."))
                return
            if not link.wifi_value_ok("NAME", wname):
                messagebox.showwarning("nanoHam Console", T("Nome in rete: solo lettere, cifre e «-», al massimo 24."))
                return
        if mode != "WIFI" and not port:
            messagebox.showwarning("nanoHam Console", T("Scegli la porta COM della fibra."))
            return
        rd = self.rd()
        live = rd is not None and rd.status() == "LINK"
        w = rd.wifi() if live else None
        bid = rd.board_id() if live else None
        send_wifi = live and w is not None and (pw or w["mode"] != mode or (mode != "FIBER" and (w["ssid"] != ssid or w["name"] != wname)))
        send_name = live and bid is not None and bid["label"] != name
        if mode == "WIFI" and send_wifi and not self.board.wifi and not messagebox.askyesno(
                "nanoHam Console", T("La NanoHam smetterà di trasmettere in fibra e il PC passerà al Wi-Fi. Continuare?")):
            return
        self._renaming = True
        self.wifi_btn.configure(state="disabled")
        self.wifi_msg.configure(text=T("Invio…"), fg=MUTED)

        def work():
            ok, what = True, ""
            try:
                if send_name and not rd.set_label(name):
                    ok, what = False, "NAME"
                if ok and send_wifi:
                    ok, what = rd.configure_wifi(mode, ssid, pw or None, wname)
            except Exception as e:
                ok, what = False, str(e)
            self.root.after(0, done, ok, what)

        def done(ok, what):
            self._renaming = False
            if not self.wifi_btn.winfo_exists():
                return
            self.wifi_btn.configure(state="normal")
            if not ok:
                field = {"SSID": T("Rete (SSID)"), "PASS": T("Password"), "NAME": T("Nome"),
                         "MODE": T("Collegamento"), "PORT": T("porta COM non aperta")}.get(what, what)
                self.wifi_msg.configure(text=f"{T('La NanoHam non ha confermato')}: {field}. {T('Riprova.')}", fg=BAD)
                return
            b = self.board
            b.name, b.enabled, b.mode, b.port = name, self.v_en.get(), mode, port
            b.wifi_ssid, b.wifi_name = ssid, wname
            b.host = self.v_host.get().strip() or f"{wname}.local"
            b.source = "wifi" if mode == "WIFI" else "fiber"
            self.save()
            self._update_head()
            self.v_pass.set("")
            self.wifi_msg.configure(fg=OK, text=T("Salvato e mandato alla NanoHam.") if (send_wifi or send_name) else
                                    (T("Salvato.") if live else
                                     T("Salvato sul PC. La NanoHam non è collegata: premi di nuovo quando arrivano i dati.")))
        threading.Thread(target=work, daemon=True, name="nanoham-link").start()

    def _link_guard(self, now: float):
        """Fiber read but silent, and the NanoHam has a Wi-Fi: the PC reads the Wi-Fi instead; there it checks that
        the NanoHam transmits on the fiber as chosen here (asks for it: «Fibra e Wi-Fi» or «Solo fibra»), then
        tries the fiber again. So a NanoHam left on «Solo Wi-Fi» comes back by itself."""
        b = self.board
        fb = self.__dict__.setdefault("_fb", {"since": None, "retry_at": 0.0, "sync_at": 0.0})
        if not b.wifi and b.enabled and b.mode in ("BOTH", "FIBER") and getattr(self, "v_mode", None) is not None \
                and self.v_mode.get() == b.mode:        # reading the fiber: the NanoHam must have the Wi-Fi on or off
            rd = self.rd()                              # as chosen here (not while another choice waits for «Salva»)
            w = rd.wifi() if rd is not None and link.link_state(b, rd, now) == "LINK" else None
            if (w and w["mode"] != b.mode and (b.mode == "FIBER" or b.wifi_ssid or w["ssid"])
                    and now - fb.get("sync_at", 0.0) > 10.0):
                fb["sync_at"] = now
                rd.send(f"WIFIMODE,{b.mode}\n".encode())        # safe on the fiber: it keeps transmitting there
        has_wifi = bool(b.host.strip()) and (b.mode == "BOTH" or bool(b.wifi_ssid))
        if b.mode not in ("BOTH", "FIBER") or not b.enabled or not has_wifi or not b.port:
            fb["since"] = None
            return
        rd = self.rd()
        stt = link.link_state(b, rd, now)
        if not b.wifi:                                       # reading the fiber
            if stt in ("NO DATA", "ERRORE") and now >= fb.get("next_try", 0.0):
                fb["since"] = fb["since"] or now
                if now - fb["since"] > 6.0:                  # silent fiber: go to the Wi-Fi
                    fb["since"] = None
                    fb["retry_at"] = now + 300.0
                    self._guard_switch("wifi")
            else:
                fb["since"] = None
            return
        if stt != "LINK" or rd is None:                     # on the Wi-Fi as a fallback, and that is silent too:
            fb["wsince"] = fb.get("wsince") or now           # back to the fiber after 10 s
            if b.port and now - fb["wsince"] > 10.0:
                fb["wsince"] = None
                fb["next_try"] = now + 300.0                 # no Wi-Fi either: stay on the fiber (and its alarms)
                self._guard_switch("fiber")
            return
        fb["wsince"] = None
        w = rd.wifi()
        if w and w["mode"] != b.mode and now - fb.get("sync_at", 0.0) > 10.0:
            fb["sync_at"] = now
            rd.send(f"WIFIMODE,{b.mode}\n".encode())        # the board was left on «Wi-Fi only»
            fb["retry_at"] = now + 5.0
        elif w and w["mode"] == b.mode and now >= fb["retry_at"]:
            fb["retry_at"] = now + 300.0                     # the fiber should talk now: try it again
            self._guard_switch("fiber")

    def _guard_switch(self, source: str):
        """Changes the link without starting the quiet time of the alarms again (a real fault must still ring)."""
        self.board.source = source
        armed = self.alarm_arm.armed
        self._armed_link = self.board.link if armed else self._armed_link
        self.save()

    def _tick(self):
        try:
            self._link_guard(time.time())
            self._update_measures(time.time())
            self._update_wifi()
            self._sync_hw(time.time())
            self._update_controls(time.time())
            self._update_cal(time.time())
            self._update_log()
        finally:
            self.root.after(250, self._tick)

    # ---------------------------------------------------------------- Analisi
    def _build_analysis(self):
        """Saved CSV logs (many days at once): a chart of the whole period, statistics and a written summary.
        Everything is computed here, on this PC."""
        f = self.p_an
        ttk.Label(f, text=T("Analisi dei log salvati"), style="H.TLabel").pack(anchor="w", padx=10, pady=(10, 2))
        ttk.Label(f, style="Muted.TLabel", text=T("Apri uno o più file CSV (anche di giorni diversi): il programma li "
                                                  "unisce e cerca tendenze, salti, buchi nei dati, il comportamento in "
                                                  "TX e RX e gli allarmi. Tutto sul PC, senza internet.")) \
            .pack(anchor="w", padx=10)
        bar = tk.Frame(f, bg=BG)
        bar.pack(anchor="w", padx=10, pady=8)
        self.an_open = Btn(bar, T("Apri file CSV…"), self._an_pick_files, primary=True)
        self.an_open.pack(side="left")
        Btn(bar, T("Tutti i log della cartella"), self._an_pick_folder).pack(side="left", padx=6)
        Btn(bar, T("Esporta riassunto…"), self._an_export).pack(side="left")
        self.an_msg = tk.Label(bar, bg=BG, fg=MUTED, font=(FONT, 9))
        self.an_msg.pack(side="left", padx=12)
        cb = tk.Frame(f, bg=BG)
        cb.pack(fill="x", padx=10)
        tk.Label(cb, text=T("Canale"), bg=BG).pack(side="left")
        self.an_ch = tk.StringVar()
        self.an_cb = ttk.Combobox(cb, textvariable=self.an_ch, width=36, state="readonly")
        self.an_cb.pack(side="left", padx=6)
        self.an_cb.bind("<<ComboboxSelected>>", lambda e: (self.__dict__.update(an_zoom=None), self._an_draw()))
        tk.Label(cb, text=T("trascina sul grafico per ingrandire · doppio clic per tornare a tutto il periodo · "
                            "in rosa le trasmissioni (TX)"), bg=BG, fg=MUTED, font=(FONT, 9)).pack(side="left", padx=8)
        self.an_cv = tk.Canvas(f, bg="#fff", height=300, highlightthickness=1, highlightbackground=LINE)
        self.an_cv.pack(fill="x", padx=10, pady=(6, 8))
        self.an_cv.bind("<Configure>", lambda e: self._an_draw())
        self.an_cv.bind("<ButtonPress-1>", self._an_press)
        self.an_cv.bind("<B1-Motion>", self._an_drag)
        self.an_cv.bind("<ButtonRelease-1>", self._an_release)
        self.an_cv.bind("<Double-Button-1>", lambda e: (self.__dict__.update(an_zoom=None), self._an_draw()))
        low = tk.Frame(f, bg=BG)
        low.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        low.columnconfigure(0, weight=3)
        low.columnconfigure(1, weight=2)
        low.rowconfigure(0, weight=1)
        cols = ("ch", "min", "max", "mean", "std", "trend", "spk", "miss")
        heads = (T("Canale"), "Min", "Max", T("Media"), T("Dev. std"), T("Tendenza/giorno"), T("Salti"), T("Senza dati"))
        tv = ttk.Treeview(low, columns=cols, show="headings", height=12)
        for c, h, w in zip(cols, heads, (170, 90, 90, 90, 80, 125, 55, 80)):
            tv.heading(c, text=h)
            tv.column(c, width=w, anchor="w" if c == "ch" else "e", stretch=c == "ch")
        tv.grid(row=0, column=0, sticky="nsew")
        tv.bind("<<TreeviewSelect>>", self._an_row)
        self.an_tv = tv
        txt = tk.Text(low, wrap="word", font=(FONT, 10), relief="flat", bg="#fff", fg=TEXT, padx=10, pady=8,
                      highlightthickness=1, highlightbackground=LINE)
        txt.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        tsb = ttk.Scrollbar(low, orient="vertical", command=txt.yview)
        tsb.grid(row=0, column=2, sticky="ns")
        txt.configure(yscrollcommand=tsb.set)
        low.columnconfigure(2, weight=0)
        txt.insert("1.0", T("Apri i file CSV salvati dal Log per vedere qui il riassunto."))
        txt.configure(state="disabled")
        self.an_txt = txt
        self.an_data = self.an_res = self.an_zoom = None
        self._an_keys: list[str] = []

    def _an_pick_files(self):
        paths = filedialog.askopenfilenames(title=T("File CSV di nanoHam Console"), initialdir=self.cfg["log_dir"],
                                            filetypes=[("CSV", "*.csv"), (T("Tutti i file"), "*.*")])
        if paths:
            self._an_load(list(paths))

    def _an_pick_folder(self):
        d = filedialog.askdirectory(title=T("Cartella dei log"), initialdir=self.cfg["log_dir"])
        if d:
            paths = sorted(str(p) for p in __import__("pathlib").Path(d).glob("*.csv"))
            if not paths:
                messagebox.showinfo("nanoHam Console", T("Nella cartella non ci sono file CSV."))
                return
            self._an_load(paths)

    def _an_load(self, paths: list[str]):
        from nanoham_pc import analysis
        self.an_open.configure(state="disabled")
        self.an_msg.configure(text=T("Leggo i file…"), fg=MUTED)

        def prog(k, n):
            self.root.after(0, lambda: self.an_msg.configure(text=f"{T('Leggo i file…')} {k}/{n}"))

        def work():
            try:
                data = analysis.load_csv(paths, prog)
                self.root.after(0, lambda: self.an_msg.configure(text=T("Analizzo…")))
                res = analysis.analyze(data)
                txt = analysis.summary(res, i18n.LANG)
                err = None
            except Exception as e:                          # a broken file must not stop the program
                data = res = txt = None
                err = str(e)
            self.root.after(0, done, data, res, txt, err)

        def done(data, res, txt, err):
            self.an_open.configure(state="normal")
            if err:
                self.an_msg.configure(text=f"{T('Errore')}: {err}", fg=BAD)
                return
            self.an_data, self.an_res, self.an_zoom = data, res, None
            self.an_msg.configure(text=f"{len(res['files'])} {T('file')} · {res['rows']} {T('righe')}", fg=OK)
            self.an_txt.configure(state="normal")
            self.an_txt.delete("1.0", "end")
            self.an_txt.insert("1.0", txt)
            self.an_txt.configure(state="disabled")
            self._an_fill_table()
            self._an_keys = [k for k, s in data.series.items() if len(s.v)]
            self.an_cb.configure(values=[data.series[k].name + (f" ({data.series[k].unit})" if data.series[k].unit
                                                                else "") for k in self._an_keys])
            if self._an_keys:
                self.an_cb.current(0)
            self._an_draw()
        threading.Thread(target=work, daemon=True, name="nanoham-analysis").start()

    def _an_fill_table(self):
        from nanoham_pc.analysis import _f
        tv = self.an_tv
        tv.delete(*tv.get_children())
        r = self.an_res
        for c in r["channels"]:
            u = c["unit"]
            if not c["n"]:
                tv.insert("", "end", iid=c["key"], values=(c["name"], "—", "—", "—", "—", "—", "—", "100%"))
                continue
            tr = _f(c["slope_day"], u) + (" ⚠" if c["drift"] else "")
            tv.insert("", "end", iid=c["key"], values=(c["name"], _f(c["min"], u), _f(c["max"], u), _f(c["mean"], u),
                                                       _f(c["std"], u), tr, c["spikes"] or "",
                                                       f"{c['missing_pct']:.0f}%"))
        for l in r["logic"]:
            tv.insert("", "end", iid=l["key"], values=(l["name"], l["off_text"], l["on_text"],
                                                       f"{l['on_text']} {l['duty']:.1f}%", "",
                                                       f"{l['count']} × {l['on_text']}", "", f"{l['missing_pct']:.0f}%"))

    def _an_row(self, _e=None):
        sel = self.an_tv.selection()
        if sel and sel[0] in self._an_keys:
            self.an_cb.current(self._an_keys.index(sel[0]))
            self.an_zoom = None
            self._an_draw()

    def _an_export(self):
        if not self.an_res:
            messagebox.showinfo("nanoHam Console", T("Prima apri i file CSV da analizzare."))
            return
        p = filedialog.asksaveasfilename(title=T("Esporta riassunto"), defaultextension=".txt",
                                         initialfile="nanoham-analisi.txt", initialdir=self.cfg["log_dir"],
                                         filetypes=[(T("Testo"), "*.txt"), ("Markdown", "*.md")])
        if p:
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(self.an_txt.get("1.0", "end"))
            self.an_msg.configure(text=f"{T('Salvato')}: {p}", fg=OK)

    # chart of the whole period: min/max of each pixel column, so no spike is lost
    def _an_draw(self):
        cv = self.an_cv
        cv.delete("all")
        W, H = max(300, cv.winfo_width()), max(200, cv.winfo_height())
        d = self.an_data
        k = self.an_cb.current() if self._an_keys else -1
        if not d or k < 0:
            cv.create_text(20, 20, anchor="nw", text=T("Nessun file aperto."), fill=MUTED, font=(FONT, 11))
            return
        s = d.series[self._an_keys[k]]
        t0, t1 = self.an_zoom or (d.times[0], d.times[-1])
        if t1 <= t0:
            t1 = t0 + 1
        import bisect
        i0, i1 = bisect.bisect_left(s.t, t0), bisect.bisect_right(s.t, t1)
        L, R, T_, B = 64, W - 16, 14, H - 30
        self._an_axes = (L, R, t0, t1)
        vals = s.v[i0:i1]
        if not len(vals):
            cv.create_text(L, T_, anchor="nw", text=T("Nessun dato in questo intervallo."), fill=MUTED)
            return
        lo, hi = (-0.1, 1.1) if s.logic else nice_range(min(vals), max(vals))
        X = lambda t: L + (t - t0) / (t1 - t0) * (R - L)
        Y = lambda v: B - (v - lo) / (hi - lo) * (B - T_)
        p = (self.an_res or {}).get("ptt")
        if p and not s.logic:                                # TX periods in pink behind the trace
            for l in self.an_res["logic"]:
                if l["name"] == p["name"]:
                    for a, b in l["periods"]:
                        if b >= t0 and a <= t1:
                            cv.create_rectangle(X(max(a, t0)), T_, X(min(b, t1)), B, fill="#ffe3e3", outline="")
        fmt = tick_fmt(lo, hi)
        for j in range(5):
            v = lo + (hi - lo) * j / 4
            cv.create_line(L, Y(v), R, Y(v), fill="#f1f3f5")
            cv.create_text(L - 4, Y(v), anchor="e", text=(s.on_text if v > 0.5 else s.off_text) if s.logic and j in (1, 3)
                           else ("" if s.logic else fmt.format(v)), font=(FONT, 8), fill=MUTED)
        span = t1 - t0
        tf = "%d/%m %H:%M" if span > 86400 else "%H:%M:%S" if span < 600 else "%d/%m %H:%M"
        for j in range(6):
            t = t0 + span * j / 5
            cv.create_text(X(t), B + 6, anchor="nw" if j == 0 else ("ne" if j == 5 else "n"),
                           text=time.strftime(tf, time.gmtime(t)), font=(FONT, 8), fill=MUTED)
        cv.create_line(L, B, R, B, fill="#ced4da")
        npx = int(R - L)
        cols: dict[int, list[float]] = {}
        ts = s.t
        gap = max(10 * (self.an_res or {}).get("step", 1.0), 60.0)
        segs, cur, last_t = [], [], None
        for j in range(i0, i1):                              # one min/max pair per pixel, broken at data gaps
            px = int((ts[j] - t0) / span * npx)
            if last_t is not None and ts[j] - last_t > gap:
                segs.append(cur)
                cur = []
            last_t = ts[j]
            v = s.v[j]
            if cur and cur[-1][0] == px:
                c = cur[-1]
                c[1], c[2] = min(c[1], v), max(c[2], v)
            else:
                cur.append([px, v, v])
        segs.append(cur)
        col = GROUP
        for seg in segs:
            if not seg:
                continue
            xy = []
            for px, a, b in seg:
                xy += [L + px, Y(a), L + px, Y(b)] if a != b else [L + px, Y(a)]
            if len(xy) >= 4:
                cv.create_line(*xy, fill=col, width=1.5)
            else:
                cv.create_oval(xy[0] - 1, xy[1] - 1, xy[0] + 1, xy[1] + 1, fill=col, outline=col)
        cv.create_text(L + 6, T_ + 2, anchor="nw", text=f"{s.name}" + (f" ({s.unit})" if s.unit else ""),
                       font=(FONT, 10, "bold"), fill=TEXT)

    def _an_press(self, e):
        self._an_drag0 = e.x
        self.an_cv.delete("sel")

    def _an_drag(self, e):
        if getattr(self, "_an_drag0", None) is None:
            return
        self.an_cv.delete("sel")
        self.an_cv.create_rectangle(self._an_drag0, 14, e.x, self.an_cv.winfo_height() - 30, outline=ACCENT,
                                    dash=(3, 2), tags="sel")

    def _an_release(self, e):
        x0, self._an_drag0 = getattr(self, "_an_drag0", None), None
        self.an_cv.delete("sel")
        if x0 is None or abs(e.x - x0) < 6 or not getattr(self, "_an_axes", None):
            return
        L, R, t0, t1 = self._an_axes
        f = lambda x: t0 + (min(max(x, L), R) - L) / (R - L) * (t1 - t0)
        a, b = sorted((f(x0), f(e.x)))
        if b - a > 2:
            self.an_zoom = (a, b)
            self._an_draw()

    def _tick_graphs(self):
        try:
            if self.nb.index("current") == TAB_GRAPH:
                self._draw_graphs(time.time())
        finally:
            self.root.after(1000, self._tick_graphs)


def set_icon(root: tk.Tk):
    """The small populated PCB as window/taskbar icon (assets/, also inside the PyInstaller exe)."""
    base = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                        "nanoham_pc", "assets")
    try:
        if sys.platform == "win32":
            root.iconbitmap(default=os.path.join(base, "nanoham.ico"))
        imgs = [tk.PhotoImage(file=os.path.join(base, f"icon-{s}.png")) for s in (256, 48, 32, 16)]
        root.iconphoto(True, *imgs)
        root._icons = imgs                                    # keep a reference, or Tk drops the images
    except Exception:
        pass


def main():
    if sys.platform == "win32":
        try:                                                  # sharp text on high-DPI screens
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    log = settings.config_dir() / "error.log"

    def report(*exc):                                         # pythonw has no console: errors go to error.log
        import traceback
        with open(log, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + "".join(traceback.format_exception(*exc)) + "\n")
    if sys.platform == "win32":
        try:                                                  # own taskbar button and icon, not Python's
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("IZ0JNY.nanoHamConsole")
        except Exception:
            pass
    root = tk.Tk()
    root.report_callback_exception = report
    set_icon(root)
    try:
        App(root)
        root.mainloop()
    except Exception:
        report(*sys.exc_info())
        raise


if __name__ == "__main__":
    main()
