# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""NanoHam PC: one NanoHam over the optical fiber, in a normal desktop window (Tkinter, part of Python).
No web server and no Streamlit: the only package needed besides Python is pyserial.

    python -m nanoham_pc            (or double click «Avvia NanoHam PC.bat»)

Pages: Misure (link state, one tile per channel, the two outputs), Grafici, Configurazione, Log.
The core (link.py) has no GUI code: EMELab's nanoHam tab uses the same one."""
from __future__ import annotations

import os
import subprocess
import sys
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import nanoham_pc
from nanoham_pc import link, settings

OK, WARN, BAD, OFF = "#2f9e44", "#f08c00", "#e03131", "#868e96"
DEMO_COLOR = "#e8590c"            # as in EMELab: values that are not real measurements
BG, CARD, TEXT, MUTED = "#ffffff", "#ffffff", "#212529", "#6c757d"
LINK_COLOR = {"LINK": OK, "NO DATA": WARN, "ERRORE": BAD, "NO PORTA": OFF, "SPENTA": OFF}
LINK_TEXT = {"LINK": "dati in arrivo dalla fibra",
             "NO DATA": "porta aperta ma nessun dato da più di 1 s: controlla fibra, moduli TEL0153 e NanoHam",
             "ERRORE": "porta COM non aperta",
             "NO PORTA": "scegli la porta COM in Configurazione",
             "SPENTA": "lettura spenta in Configurazione"}
BAUDS = [115200, 57600, 38400, 19200, 9600]
GRAPH_MIN = [1, 5, 15, 30, 60]
PALETTE = ["#1971c2", "#e03131", "#2f9e44", "#f08c00", "#7048e8", "#0c8599", "#c2255c", "#5c940d"]
NO_PORT = "— nessuna —"
DEMO_LABEL = "DEMO · NanoHam simulata"

# channel table: field, header, width
CH_COLS = [("n", "CH", 40), ("name", "Nome", 140), ("kind", "Tipo", 60), ("unit", "Unità", 50),
           ("scale", "Rapporto", 80), ("offset", "Offset", 60), ("decimals", "Decimali", 70),
           ("full_scale", "Fondo scala", 90), ("alarm_min", "Allarme sotto", 100), ("alarm_max", "Allarme sopra", 100),
           ("alarm_nodata", "Allarme NO DATA", 120), ("on_text", "Testo ON", 80), ("off_text", "Testo OFF", 80),
           ("alarm_state", "Allarme se (logico)", 130), ("enabled", "Attivo", 60)]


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
    """Writes the text typed in a cell into the channel; returns an error message or None."""
    t = text.strip()
    cur = getattr(link.Channel(ch.n), k)
    try:
        if k in ("alarm_min", "alarm_max"):
            setattr(ch, k, None if t == "" else float(t.replace(",", ".")))
        elif k in ("alarm_nodata", "enabled"):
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
                return "CH da 1 a 99"
            ch.n = n
        elif isinstance(cur, int):
            ch.__setattr__(k, int(t))
        elif isinstance(cur, float):
            ch.__setattr__(k, float(t.replace(",", ".")))
        else:
            ch.__setattr__(k, t)
    except ValueError:
        return f"«{text}» non è un numero"
    if k == "name" and not ch.name:
        ch.name = f"CH{ch.n}"
    return None


def default_graphs(b: link.Board) -> list[dict]:
    """One graph per unit (kV, V, °C, A, states) with the active channels."""
    groups: dict[str, list] = {}
    for c in b.channels:
        if c.enabled:
            groups.setdefault("stati" if c.logic else (c.unit or "valore"), []).append(c.n)
    return [{"title": u, "series": ser, "height": 200 if u == "stati" else 260} for u, ser in groups.items()]


def nice_range(lo: float, hi: float) -> tuple[float, float]:
    if lo == hi:
        d = abs(lo) * 0.05 or 1.0
        return lo - d, hi + d
    d = (hi - lo) * 0.08
    return lo - d, hi + d


# ---------------------------------------------------------------- the window
class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.cfg = settings.load()
        if "graphs" not in self.cfg:
            self.cfg["graphs"] = default_graphs(self.cfg["board"])
        self.alarms_on: dict[int, bool] = {}
        root.title("NanoHam PC — misure in fibra ottica")
        root.geometry("1400x860")
        root.minsize(900, 600)
        root.configure(bg=BG)
        self._style()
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
        return link.reader(b.port, b.baud) if b.enabled and b.configured else None

    def apply(self):
        b = self.board
        want = {b.port} if b.enabled and b.configured else set()
        for p in link.active_ports():
            if p not in want:
                link.stop_reader(p)
        if want:
            link.reader(b.port, b.baud)
        link.logger().configure([b], self.cfg["log_dir"] if self.cfg["log_on"] else None, self.cfg["log_every_s"])

    def save(self):
        try:
            settings.save(self.cfg)
        except Exception as e:
            messagebox.showwarning("NanoHam PC", f"Impostazioni non salvate: {e}")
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
        s.configure("TNotebook.Tab", padding=(14, 6), font=("Segoe UI", 11))
        s.configure("H.TLabel", font=("Segoe UI", 15, "bold"), background=BG)
        s.configure("Muted.TLabel", foreground=MUTED, background=BG)
        s.configure("TCheckbutton", background=BG)

    def _build(self):
        top = tk.Frame(self.root, bg=BG)
        top.pack(fill="x", padx=16, pady=(10, 0))
        tk.Label(top, text="NanoHam PC", font=("Segoe UI", 18, "bold"), bg=BG, fg=TEXT).pack(side="left")
        tk.Label(top, text="  misure in fibra ottica · software progettato da Ivan IZ0JNY · versione "
                 f"{nanoham_pc.__version__}", font=("Segoe UI", 10), bg=BG, fg=MUTED).pack(side="left", pady=(6, 0))
        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill="both", expand=True, padx=12, pady=10)
        self.p_meas = tk.Frame(self.nb, bg=BG)
        self.p_graph = tk.Frame(self.nb, bg=BG)
        self.p_cfg = tk.Frame(self.nb, bg=BG)
        self.p_log = tk.Frame(self.nb, bg=BG)
        for p, t in ((self.p_meas, "Misure"), (self.p_graph, "Grafici"), (self.p_cfg, "Configurazione"),
                     (self.p_log, "Log")):
            self.nb.add(p, text=t)
        self._build_measures()
        self._build_graphs()
        self._build_config()
        self._build_log()

    # ---------------------------------------------------------------- Misure
    def _build_measures(self):
        f = self.p_meas
        tk.Label(f, text="Stato del link in fibra", font=("Segoe UI", 14, "bold"), bg=BG, fg=TEXT) \
            .pack(anchor="w", padx=10, pady=(10, 4))
        self.link_frame = tk.Frame(f, bg=CARD, highlightthickness=3, highlightbackground=OFF)
        self.link_frame.pack(anchor="w", padx=10, ipadx=10, ipady=4)
        self.link_title = tk.Label(self.link_frame, font=("Segoe UI", 13, "bold"), bg=CARD, fg=TEXT)
        self.link_title.pack(anchor="w")
        self.link_port = tk.Label(self.link_frame, font=("Segoe UI", 9), bg=CARD, fg=MUTED)
        self.link_port.pack(anchor="w")
        self.link_info = tk.Label(self.link_frame, font=("Segoe UI", 9), bg=CARD, fg=TEXT, wraplength=520,
                                  justify="left")
        self.link_info.pack(anchor="w")
        self.link_demo = tk.Label(self.link_frame, font=("Segoe UI", 9, "bold"), bg=CARD, fg=DEMO_COLOR)
        self.link_demo.pack(anchor="w")
        self.tiles_box = tk.Frame(f, bg=BG)
        self.tiles_box.pack(fill="x", padx=10, pady=(12, 0))
        self.out_box = tk.Frame(f, bg=BG)
        self.out_box.pack(fill="x", padx=10, pady=(12, 0))
        self.meas_msg = tk.Label(f, bg=BG, fg=MUTED, font=("Segoe UI", 10))
        self.meas_msg.pack(anchor="w", padx=10, pady=8)
        self._tiles_sig = None

    def _make_tiles(self):
        """(Re)creates the tiles when the channels or the outputs change."""
        for w in list(self.tiles_box.winfo_children()) + list(self.out_box.winfo_children()):
            w.destroy()
        b = self.board
        per_row = int(self.cfg.get("per_row") or 8)
        self.tiles = {}
        chans = [c for c in b.channels if c.enabled]
        for i, c in enumerate(chans):
            fr = tk.Frame(self.tiles_box, bg=CARD, highlightthickness=2, highlightbackground=OFF, width=160, height=104)
            fr.grid(row=i // per_row, column=i % per_row, padx=4, pady=4, sticky="nsew")
            fr.grid_propagate(False)
            tk.Label(fr, text=f"CH{c.n} · {c.name}", font=("Segoe UI", 9), bg=CARD, fg=MUTED, anchor="w") \
                .place(x=8, y=4, relwidth=0.92)
            val = tk.Label(fr, font=("Segoe UI", 20, "bold"), bg=CARD, fg=OFF, anchor="w")
            val.place(x=8, y=22)
            bar = tk.Canvas(fr, height=6, bg="#e9ecef", highlightthickness=0)
            bar.place(x=8, y=64, relwidth=0.9)
            note = tk.Label(fr, font=("Segoe UI", 8), bg=CARD, fg=MUTED, anchor="w")
            note.place(x=8, y=76, relwidth=0.92)
            self.tiles[c.n] = (fr, val, bar, note, c)
        for k in range(per_row):
            self.tiles_box.grid_columnconfigure(k, weight=1, uniform="t")
        outs = [o for o in b.outputs if o.enabled]
        self.out_tiles = {}
        if outs:
            tk.Label(self.out_box, text="Uscite", font=("Segoe UI", 12, "bold"), bg=BG, fg=TEXT) \
                .grid(row=0, column=0, sticky="w", columnspan=4, pady=(0, 4))
            for i, o in enumerate(outs):
                fr = tk.Frame(self.out_box, bg=CARD, highlightthickness=2, highlightbackground=OFF, width=200,
                              height=118)
                fr.grid(row=1, column=i, padx=4, pady=4, sticky="nw")
                fr.grid_propagate(False)
                tk.Label(fr, text=f"{o.name}", font=("Segoe UI", 9), bg=CARD, fg=MUTED, anchor="w") \
                    .place(x=8, y=4, relwidth=0.92)
                val = tk.Label(fr, font=("Segoe UI", 16, "bold"), bg=CARD, fg=OFF, padx=10)
                val.place(x=8, y=24)
                note = tk.Label(fr, font=("Segoe UI", 8), bg=CARD, fg=MUTED, anchor="w")
                note.place(x=8, y=60, relwidth=0.92)
                ttk.Button(fr, text=o.on_text, command=lambda n=o.n: self.set_output(n, True)) \
                    .place(x=8, y=82, width=88)
                ttk.Button(fr, text=o.off_text, command=lambda n=o.n: self.set_output(n, False)) \
                    .place(x=102, y=82, width=88)
                self.out_tiles[o.n] = (fr, val, note, o)

    def set_output(self, n: int, on: bool):
        rd = self.rd()
        if rd is None or not rd.set_output(n, on):
            messagebox.showwarning("NanoHam PC", "Comando non mandato: la porta COM non è aperta.")

    def _update_measures(self, now: float):
        b = self.board
        rd = self.rd()
        stt = link.link_state(b, rd, now)
        color = LINK_COLOR.get(stt, BAD)
        info = LINK_TEXT.get(stt, "")
        if rd is not None and stt == "ERRORE" and rd.error:
            info += f": {rd.error} · riprovo ogni 2 s"
        elif rd is not None and stt == "LINK":
            info = f"{rd.lines_per_s(now):.0f} righe/s · {rd.lines_ok} ok · {rd.lines_bad} scartate"
        self.link_frame.configure(highlightbackground=color)
        self.link_title.configure(text=f"{b.name}   ● {stt}", fg=color if stt != "LINK" else TEXT)
        self.link_port.configure(text=f"Fibra ottica · {b.port or '—'}" + (f" · {b.baud} baud" if b.configured else ""))
        self.link_info.configure(text=info)
        self.link_demo.configure(text="DEMO: dati simulati, non sono misure vere" if b.demo and b.enabled else "")
        sig = (tuple((c.n, c.name, c.enabled) for c in b.channels),
               tuple((o.n, o.name, o.on_text, o.off_text, o.enabled) for o in b.outputs), self.cfg.get("per_row"))
        if sig != self._tiles_sig:
            self._tiles_sig = sig
            self._make_tiles()
        self.meas_msg.configure(text="" if rd else "La NanoHam non viene letta: scegli la porta COM in Configurazione "
                                                   "(«DEMO» simula una NanoHam per provare il programma).")
        alarms = []
        for n, (fr, val, bar, note, c) in self.tiles.items():
            r = rd.raw(c.n, now) if rd else None
            v = None if r is None else c.value(r)
            a = link.alarm_of(c, v) if rd else None
            col = OFF if v is None else (BAD if a else (DEMO_COLOR if b.demo else OK))
            fr.configure(highlightbackground=col)
            if c.logic:
                lit = v is not None and v >= 0.5
                val.configure(text=f" {c.fmt(v)} ", fg="#fff" if lit else col, bg=col if lit else CARD,
                              font=("Segoe UI", 16, "bold"))
                bar.place_forget()
                txt = ("ALLARME: " + a) if a else ("allarme se " + (c.on_text if c.alarm_state == "ON" else c.off_text)
                                            if c.alarm_state else "nessun allarme")
            else:
                val.configure(text=f"{c.fmt(v)} {c.unit}", fg=col, bg=CARD)
                pct = 0 if v is None or not c.full_scale else max(0.0, min(1.0, v / c.full_scale))
                bar.delete("all")
                w = max(1, bar.winfo_width())
                bar.create_rectangle(0, 0, w * pct, 6, fill=col, width=0)
                lim = " · ".join(x for x in ((f"min {c.fmt(c.alarm_min)}" if c.alarm_min is not None else ""),
                                             (f"max {c.fmt(c.alarm_max)}" if c.alarm_max is not None else "")) if x)
                txt = ("ALLARME: " + a) if a else (lim or "nessuna soglia")
            note.configure(text=txt, fg=BAD if a else MUTED)
            if a and not self.alarms_on.get(n) and not b.demo:
                self.root.bell()
            self.alarms_on[n] = bool(a)
            if a:
                alarms.append(f"{c.name}: {a}")
        for n, (fr, val, note, o) in self.out_tiles.items():
            s = rd.raw(o.state_ch, now, stale_s=3.0) if rd else None
            if s is None:
                fr.configure(highlightbackground=OFF)
                val.configure(text="?", fg=OFF, bg=CARD)
                note.configure(text=f"GPIO {3 + o.n} · nessuna conferma (CH{o.state_ch})")
            else:
                lit = s >= 0.5
                col = (DEMO_COLOR if b.demo else OK) if lit else OFF
                fr.configure(highlightbackground=col)
                val.configure(text=o.on_text if lit else o.off_text, fg="#fff" if lit else col, bg=col if lit else CARD)
                note.configure(text=f"GPIO {3 + o.n} · confermato dalla NanoHam")
        title = "NanoHam PC — misure in fibra ottica"
        self.root.title(("ALLARME " + " | ".join(alarms) + " — " + title) if alarms and not b.demo else title)

    # ---------------------------------------------------------------- Grafici
    def _build_graphs(self):
        f = self.p_graph
        bar = tk.Frame(f, bg=BG)
        bar.pack(fill="x", padx=10, pady=8)
        tk.Label(bar, text="Ultimi minuti", bg=BG, fg=TEXT).pack(side="left")
        self.graph_min = tk.StringVar(value=str(self.cfg["graph_min"] if self.cfg["graph_min"] in GRAPH_MIN else 5))
        cb = ttk.Combobox(bar, textvariable=self.graph_min, values=[str(m) for m in GRAPH_MIN], width=5,
                          state="readonly")
        cb.pack(side="left", padx=6)
        cb.bind("<<ComboboxSelected>>", lambda e: (self.cfg.update(graph_min=int(self.graph_min.get())), self.save()))
        tk.Label(bar, text="  orari in UTC · titoli e canali dei grafici in Configurazione", bg=BG, fg=MUTED) \
            .pack(side="left")
        outer = tk.Frame(f, bg=BG)
        outer.pack(fill="both", expand=True)
        self.g_canvas = tk.Canvas(outer, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=self.g_canvas.yview)
        self.g_canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.g_canvas.pack(side="left", fill="both", expand=True)
        self.g_canvas.bind_all("<MouseWheel>", lambda e: self.g_canvas.yview_scroll(-int(e.delta / 120), "units")
                               if self.nb.index("current") == 1 else None)

    def _draw_graphs(self, now: float):
        cv = self.g_canvas
        cv.delete("all")
        b = self.board
        rd = self.rd()
        W = max(400, cv.winfo_width())
        if rd is None or not self.cfg["graphs"]:
            cv.create_text(20, 20, anchor="nw", fill=MUTED, font=("Segoe UI", 11),
                           text="Nessun grafico: la NanoHam non viene letta." if rd is None
                           else "Nessun grafico: aggiungilo in Configurazione.")
            return
        minutes = int(self.cfg["graph_min"])
        cols = 2 if W >= 900 else 1
        gw = (W - 20) // cols
        y0 = 0
        row_h = 0
        for i, g in enumerate(self.cfg["graphs"]):
            col = i % cols
            if col == 0:
                y0 += row_h
                row_h = 0
            h = int(g.get("height") or 260)
            row_h = max(row_h, h + 20)
            self._draw_one(cv, 10 + col * gw, y0 + 10, gw - 10, h, g, b, rd, minutes, now)
        cv.configure(scrollregion=(0, 0, W, y0 + row_h + 10))

    def _draw_one(self, cv, x, y, w, h, g, b, rd, minutes, now):
        cv.create_rectangle(x, y, x + w, y + h, outline="#dee2e6", fill="#fff")
        cv.create_text(x + 10, y + 8, anchor="nw", text=g.get("title") or "", font=("Segoe UI", 11, "bold"), fill=TEXT)
        L, R, T, B = x + 56, x + w - 12, y + 34, y + h - 44
        t0 = now - minutes * 60
        series, lo, hi, logic = [], None, None, False
        for k, n in enumerate(g.get("series") or []):
            c = b.channel(int(n))
            if not c or not c.enabled:
                continue
            pts = [(t, c.value(v)) for t, v in rd.series(c.n, minutes * 60, now)]
            logic = logic or c.logic
            series.append((c, pts, PALETTE[k % len(PALETTE)]))
            for _, v in pts:
                lo = v if lo is None or v < lo else lo
                hi = v if hi is None or v > hi else hi
        if lo is None:
            lo, hi = 0.0, 1.0
        lo, hi = (-0.1, 1.1) if logic and lo >= 0 and hi <= 1 else nice_range(lo, hi)
        def X(t):
            return L + (t - t0) / (now - t0) * (R - L)
        def Y(v):
            return B - (v - lo) / (hi - lo) * (B - T)
        for k in range(5):                                   # grid and labels
            v = lo + (hi - lo) * k / 4
            cv.create_line(L, Y(v), R, Y(v), fill="#f1f3f5")
            cv.create_text(L - 4, Y(v), anchor="e", text=f"{v:.3g}", font=("Segoe UI", 8), fill=MUTED)
        for k in range(5):
            t = t0 + (now - t0) * k / 4
            cv.create_text(X(t), B + 4, anchor="nw" if k == 0 else ("ne" if k == 4 else "n"), text=time.strftime("%H:%M:%S", time.gmtime(t)),
                           font=("Segoe UI", 8), fill=MUTED)
        cv.create_rectangle(L, T, R, B, outline="#ced4da")
        for c, pts, color in series:
            if len(pts) < 2:
                continue
            step = max(1, len(pts) // max(50, int(R - L)))  # at most ~1 point per pixel
            xy = []
            prev = None
            for t, v in pts[::step]:
                if c.logic and prev is not None:
                    xy += [X(t), Y(prev)]                   # steps for logic states
                xy += [X(t), Y(v)]
                prev = v
            cv.create_line(*xy, fill=color, width=2)
        lx = x + 12
        for c, _, color in series:                           # legend
            label = f"CH{c.n} · {c.name}" + (f" ({c.unit})" if c.unit and not c.logic else "")
            cv.create_line(lx, B + 28, lx + 16, B + 28, fill=color, width=3)
            tid = cv.create_text(lx + 20, B + 28, anchor="w", text=label, font=("Segoe UI", 8), fill=TEXT)
            lx = cv.bbox(tid)[2] + 14

    # ---------------------------------------------------------------- Configurazione
    def _build_config(self):
        outer = tk.Frame(self.p_cfg, bg=BG)
        outer.pack(fill="both", expand=True)
        cv = tk.Canvas(outer, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=cv.yview)
        f = tk.Frame(cv, bg=BG)
        f.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0, 0), window=f, anchor="nw")
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(side="left", fill="both", expand=True)
        self.cfg_frame = f
        self._fill_config()

    def _fill_config(self):
        f = self.cfg_frame
        for w in f.winfo_children():
            w.destroy()
        b = self.board
        ttk.Label(f, text="NanoHam", style="H.TLabel").grid(row=0, column=0, sticky="w", padx=10, pady=(10, 2))
        ttk.Label(f, style="Muted.TLabel", wraplength=1100, justify="left",
                  text="NanoHam → TEL0153 → fibra → TEL0153 → cavo USB-TTL 3,3 V (es. Waveshare FT232RNL) → PC. "
                       "Protocollo: righe «CH<n>,<valore>» a 115200 baud. Il programma manda alla NanoHam solo il "
                       "comando delle due uscite. Chiudi EMELab se usa la stessa porta.") \
            .grid(row=1, column=0, sticky="w", padx=10)
        row = tk.Frame(f, bg=BG)
        row.grid(row=2, column=0, sticky="w", padx=10, pady=8)
        tk.Label(row, text="Nome", bg=BG).pack(side="left")
        self.v_name = tk.StringVar(value=b.name)
        ttk.Entry(row, textvariable=self.v_name, width=18).pack(side="left", padx=(4, 16))
        tk.Label(row, text="Porta COM", bg=BG).pack(side="left")
        self.v_port = tk.StringVar(value=self._port_label(b.port))
        self.cb_port = ttk.Combobox(row, textvariable=self.v_port, width=40, state="readonly")
        self.cb_port.pack(side="left", padx=4)
        self._refresh_ports()
        ttk.Button(row, text="Aggiorna", command=self._refresh_ports).pack(side="left", padx=(0, 16))
        tk.Label(row, text="Baud", bg=BG).pack(side="left")
        self.v_baud = tk.StringVar(value=str(b.baud))
        ttk.Combobox(row, textvariable=self.v_baud, values=[str(x) for x in BAUDS], width=8, state="readonly") \
            .pack(side="left", padx=(4, 16))
        self.v_en = tk.BooleanVar(value=b.enabled)
        ttk.Checkbutton(row, text="Accesa", variable=self.v_en).pack(side="left")

        ttk.Label(f, text="Canali", style="H.TLabel").grid(row=3, column=0, sticky="w", padx=10, pady=(10, 2))
        ttk.Label(f, style="Muted.TLabel", wraplength=1100, justify="left",
                  text="Doppio clic su una cella per cambiarla. Per ogni canale: il numero CH che manda la NanoHam, "
                       "il nome della misura e la sua unità. Valore mostrato = valore ricevuto × rapporto + offset "
                       "(rapporto = partitore, es. 10 per 1:10). Soglie vuote = spente. Tipo «logic»: ricevuto ≥ 0,5 "
                       "= ON, con i tuoi testi (es. TX / RX) e l'allarme nello stato scelto (ON / OFF).") \
            .grid(row=4, column=0, sticky="w", padx=10)
        self.chans_edit = [link.Channel(**vars(c)) for c in b.channels]
        tv = ttk.Treeview(f, columns=[k for k, _, _ in CH_COLS], show="headings", height=min(16, len(b.channels) + 2))
        for k, h, w in CH_COLS:
            tv.heading(k, text=h)
            tv.column(k, width=w, anchor="w" if k in ("name", "unit", "on_text", "off_text") else "center")
        tv.grid(row=5, column=0, sticky="w", padx=10, pady=4)
        tv.bind("<Double-1>", self._edit_cell)
        self.tv = tv
        self._fill_tv()
        btn = tk.Frame(f, bg=BG)
        btn.grid(row=6, column=0, sticky="w", padx=10, pady=4)
        ttk.Button(btn, text="Salva", command=self._save_board).pack(side="left")
        ttk.Button(btn, text="Aggiungi canale", command=self._add_ch).pack(side="left", padx=6)
        ttk.Button(btn, text="Togli canale", command=self._del_ch).pack(side="left")
        ttk.Button(btn, text="Canali NanoHam", command=self._reset_ch).pack(side="left", padx=6)
        tk.Label(btn, text="   Tessere per riga", bg=BG).pack(side="left")
        self.v_per_row = tk.StringVar(value=str(self.cfg.get("per_row") or 8))
        ttk.Combobox(btn, textvariable=self.v_per_row, values=["2", "3", "4", "5", "6", "8", "10"], width=4,
                     state="readonly").pack(side="left", padx=4)

        ttk.Label(f, text="Uscite", style="H.TLabel").grid(row=7, column=0, sticky="w", padx=10, pady=(16, 2))
        ttk.Label(f, style="Muted.TLabel", wraplength=1100, justify="left",
                  text="OUT1 = GPIO 4, OUT2 = GPIO 5 (HIGH = acceso, spente all'accensione della NanoHam). Il PC "
                       "manda «OUT<n>,<0|1>» nella fibra; la NanoHam conferma lo stato in CH21 / CH22.") \
            .grid(row=8, column=0, sticky="w", padx=10)
        of = tk.Frame(f, bg=BG)
        of.grid(row=9, column=0, sticky="w", padx=10, pady=4)
        self.out_vars = []
        for j, h in enumerate(("OUT", "Nome", "Testo acceso", "Testo spento", "Mostra")):
            tk.Label(of, text=h, bg=BG, fg=MUTED).grid(row=0, column=j, sticky="w", padx=4)
        for i, o in enumerate(b.outputs):
            vs = (tk.StringVar(value=o.name), tk.StringVar(value=o.on_text), tk.StringVar(value=o.off_text),
                  tk.BooleanVar(value=o.enabled))
            tk.Label(of, text=f"OUT{o.n}", bg=BG).grid(row=i + 1, column=0, padx=4)
            ttk.Entry(of, textvariable=vs[0], width=24).grid(row=i + 1, column=1, padx=4, pady=2)
            ttk.Entry(of, textvariable=vs[1], width=12).grid(row=i + 1, column=2, padx=4)
            ttk.Entry(of, textvariable=vs[2], width=12).grid(row=i + 1, column=3, padx=4)
            ttk.Checkbutton(of, variable=vs[3]).grid(row=i + 1, column=4, padx=4)
            self.out_vars.append((o.n, vs))
        ttk.Button(f, text="Salva uscite", command=self._save_outputs).grid(row=10, column=0, sticky="w",
                                                                              padx=10, pady=4)

        ttk.Label(f, text="Grafici", style="H.TLabel").grid(row=11, column=0, sticky="w", padx=10, pady=(16, 2))
        ttk.Label(f, style="Muted.TLabel", text="Un grafico per riga: titolo, canali (numeri CH separati da virgola), "
                                                "altezza in pixel. Doppio clic per cambiare.") \
            .grid(row=12, column=0, sticky="w", padx=10)
        gv = ttk.Treeview(f, columns=("title", "series", "height"), show="headings", height=6)
        for k, h, w in (("title", "Titolo", 200), ("series", "Canali (CH)", 300), ("height", "Altezza", 80)):
            gv.heading(k, text=h)
            gv.column(k, width=w)
        gv.grid(row=13, column=0, sticky="w", padx=10, pady=4)
        gv.bind("<Double-1>", self._edit_graph)
        self.gv = gv
        self._fill_gv()
        gb = tk.Frame(f, bg=BG)
        gb.grid(row=14, column=0, sticky="w", padx=10, pady=(4, 20))
        ttk.Button(gb, text="Aggiungi grafico", command=self._add_graph).pack(side="left")
        ttk.Button(gb, text="Togli grafico", command=self._del_graph).pack(side="left", padx=6)
        ttk.Button(gb, text="Grafici predefiniti", command=self._reset_graphs).pack(side="left")

    # ports
    def _port_label(self, port: str) -> str:
        if not port:
            return NO_PORT
        if port == link.DEMO_PORT:
            return DEMO_LABEL
        return port

    def _refresh_ports(self):
        ports = link.serial_ports()
        self._port_map = {NO_PORT: "", DEMO_LABEL: link.DEMO_PORT}
        for p, d in ports:
            self._port_map[f"{p} · {d}" if d else p] = p
        cur = self.board.port
        if cur and cur not in self._port_map.values():
            self._port_map[cur] = cur
        self.cb_port.configure(values=list(self._port_map))
        self.v_port.set(next((k for k, v in self._port_map.items() if v == cur), NO_PORT))

    # channel table
    def _fill_tv(self):
        self.tv.delete(*self.tv.get_children())
        for i, c in enumerate(self.chans_edit):
            self.tv.insert("", "end", iid=str(i), values=[cell_text(c, k) for k, _, _ in CH_COLS])

    def _edit_cell(self, ev):
        tv = self.tv
        iid, col = tv.identify_row(ev.y), tv.identify_column(ev.x)
        if not iid or not col:
            return
        k = CH_COLS[int(col[1:]) - 1][0]
        c = self.chans_edit[int(iid)]
        if k in ("alarm_nodata", "enabled"):                  # checkboxes: a click flips them
            setattr(c, k, not getattr(c, k))
            self._fill_tv()
            return
        if k in ("kind", "alarm_state"):                      # two or three choices: cycle
            opts = ["analog", "logic"] if k == "kind" else ["", "ON", "OFF"]
            setattr(c, k, opts[(opts.index(getattr(c, k)) + 1) % len(opts)] if getattr(c, k) in opts else opts[0])
            self._fill_tv()
            return
        x, y, w, h = tv.bbox(iid, col)
        e = ttk.Entry(tv)
        e.insert(0, cell_text(c, k))
        e.select_range(0, "end")
        e.place(x=x, y=y, width=max(w, 60), height=h)
        e.focus_set()

        def done(_=None):
            err = set_cell(c, k, e.get())
            e.destroy()
            if err:
                messagebox.showwarning("NanoHam PC", err)
            self._fill_tv()
        e.bind("<Return>", done)
        e.bind("<FocusOut>", done)
        e.bind("<Escape>", lambda _: e.destroy())

    def _add_ch(self):
        used = {c.n for c in self.chans_edit}
        n = next(k for k in range(1, 100) if k not in used)
        self.chans_edit.append(link.Channel(n, f"CH{n}"))
        self._fill_tv()

    def _del_ch(self):
        sel = self.tv.selection()
        if sel:
            del self.chans_edit[int(sel[0])]
            self._fill_tv()

    def _reset_ch(self):
        if messagebox.askyesno("NanoHam PC", "Rimettere i canali predefiniti della NanoHam?"):
            self.chans_edit = link.nanoham_channels()
            self._fill_tv()

    def _save_board(self):
        seen, chans = set(), []
        for c in sorted(self.chans_edit, key=lambda c: c.n):
            if c.n in seen:
                messagebox.showwarning("NanoHam PC", f"CH{c.n} compare due volte.")
                return
            seen.add(c.n)
            chans.append(c)
        old = self.board
        new = link.Board(name=self.v_name.get().strip() or "NanoHam", port=self._port_map.get(self.v_port.get(), ""),
                         baud=int(self.v_baud.get()), enabled=self.v_en.get(),
                         channels=[link.Channel(**vars(c)) for c in chans], outputs=old.outputs)
        if self.cfg["graphs"] == default_graphs(old):
            self.cfg["graphs"] = default_graphs(new)        # graphs never touched: they follow the channels
        self.cfg["board"] = new
        self.cfg["per_row"] = int(self.v_per_row.get())
        self.save()
        self._fill_gv()

    def _save_outputs(self):
        self.board.outputs = [link.Output(n=n, name=vs[0].get().strip() or f"Out {n}", on_text=vs[1].get() or "ON",
                                          off_text=vs[2].get() or "OFF", enabled=vs[3].get())
                              for n, vs in self.out_vars]
        self.save()

    # graphs table
    def _fill_gv(self):
        self.gv.delete(*self.gv.get_children())
        for i, g in enumerate(self.cfg["graphs"]):
            self.gv.insert("", "end", iid=str(i), values=(g["title"], ", ".join(str(n) for n in g["series"]),
                                                          g["height"]))

    def _edit_graph(self, ev):
        gv = self.gv
        iid, col = gv.identify_row(ev.y), gv.identify_column(ev.x)
        if not iid or not col:
            return
        k = ("title", "series", "height")[int(col[1:]) - 1]
        g = self.cfg["graphs"][int(iid)]
        x, y, w, h = gv.bbox(iid, col)
        e = ttk.Entry(gv)
        e.insert(0, ", ".join(str(n) for n in g["series"]) if k == "series" else str(g[k]))
        e.place(x=x, y=y, width=w, height=h)
        e.focus_set()

        def done(_=None):
            t = e.get()
            e.destroy()
            try:
                if k == "series":
                    g["series"] = [int(s) for s in t.replace(";", ",").split(",") if s.strip()]
                elif k == "height":
                    g["height"] = max(120, min(1200, int(t)))
                else:
                    g["title"] = t
            except ValueError:
                messagebox.showwarning("NanoHam PC", f"«{t}» non va bene qui")
            self.save()
            self._fill_gv()
        e.bind("<Return>", done)
        e.bind("<FocusOut>", done)
        e.bind("<Escape>", lambda _: e.destroy())

    def _add_graph(self):
        self.cfg["graphs"].append({"title": f"Grafico {len(self.cfg['graphs']) + 1}", "series": [], "height": 260})
        self.save()
        self._fill_gv()

    def _del_graph(self):
        sel = self.gv.selection()
        if sel:
            del self.cfg["graphs"][int(sel[0])]
            self.save()
            self._fill_gv()

    def _reset_graphs(self):
        self.cfg["graphs"] = default_graphs(self.board)
        self.save()
        self._fill_gv()

    # ---------------------------------------------------------------- Log
    def _build_log(self):
        f = self.p_log
        ttk.Label(f, text="Registrazione su file CSV", style="H.TLabel").pack(anchor="w", padx=10, pady=(10, 2))
        ttk.Label(f, style="Muted.TLabel", text="Un file per giorno (UTC), separatore «;», valori già scalati, con gli "
                                                "allarmi attivi. Si apre con Excel o LibreOffice. Registra anche con "
                                                "la finestra ridotta a icona.").pack(anchor="w", padx=10)
        row = tk.Frame(f, bg=BG)
        row.pack(anchor="w", padx=10, pady=10)
        self.v_log_on = tk.BooleanVar(value=self.cfg["log_on"])
        ttk.Checkbutton(row, text="Registra", variable=self.v_log_on, command=self._save_log).pack(side="left")
        tk.Label(row, text="   Cartella", bg=BG).pack(side="left")
        self.v_log_dir = tk.StringVar(value=self.cfg["log_dir"])
        ttk.Entry(row, textvariable=self.v_log_dir, width=60).pack(side="left", padx=4)
        ttk.Button(row, text="…", width=3, command=self._pick_dir).pack(side="left")
        tk.Label(row, text="   Ogni (s)", bg=BG).pack(side="left")
        self.v_log_every = tk.StringVar(value=f"{self.cfg['log_every_s']:g}")
        ttk.Spinbox(row, textvariable=self.v_log_every, from_=0.1, to=3600, increment=0.5, width=6) \
            .pack(side="left", padx=4)
        ttk.Button(row, text="Salva", command=self._save_log).pack(side="left", padx=8)
        ttk.Button(row, text="Apri cartella", command=self._open_dir).pack(side="left")
        self.log_status = tk.Label(f, bg=BG, fg=MUTED, font=("Segoe UI", 10))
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
            self.log_status.configure(text=f"Errore di scrittura: {lg.error}", fg=BAD)
        elif self.cfg["log_on"] and lg.last_path:
            self.log_status.configure(text=f"Sto scrivendo in {lg.last_path}", fg=OK)
        else:
            self.log_status.configure(text="Registrazione spenta." if not self.cfg["log_on"] else "In attesa di dati…",
                                      fg=MUTED)

    # ---------------------------------------------------------------- timers
    def _tick(self):
        try:
            self._update_measures(time.time())
            self._update_log()
        finally:
            self.root.after(250, self._tick)

    def _tick_graphs(self):
        try:
            if self.nb.index("current") == 1:
                self._draw_graphs(time.time())
        finally:
            self.root.after(1000, self._tick_graphs)


def main():
    root = tk.Tk()
    if sys.platform == "win32":
        try:                                                  # sharp text on high-DPI screens
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
