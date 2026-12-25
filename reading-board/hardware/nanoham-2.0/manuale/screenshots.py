"""Windows of nanoHam Console for the manual: the real program, reading an emulated NanoHam 2.0 (example values).

    xvfb-run -a -s "-screen 0 1700x1300x24" python3 screenshots.py it|en <pc-app folder, 0.7.0 or later> <output folder> [names to redo]
Needs tkinter, Pillow and ImageMagick (import)."""
import math
import os
import random
import subprocess
import sys
import tempfile
import time

lang, app_dir, out = sys.argv[1:4]
os.environ["NANOHAM_PC_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, app_dir)
from nanoham_pc import link, settings, gui
from PIL import Image
class M:                                   # steady signals, a little noise
    def __getattr__(s, k): return getattr(math, k)
    @staticmethod
    def sin(x): return 0.05 * math.sin(x)
    @staticmethod
    def cos(x): return 0.05 * math.cos(x)
link.math = M()
class Nano(link._DemoSerial):
    def readline(self):
        l = super().readline()
        if l.startswith(b"CH11,"): self._buf[:0] = [b"CH12,4.998\n", b"CH13,1.250\n"]
        return l.replace(b"DEMO00000001", b"3C84279A1B2C").replace(b",DEMO,", b",0.7.0,")
    def write(self, d):
        r = super().write(d)
        if d == b"WIFISCAN\n":
            for a, b in ((b"Casa-IZ0JNY", b"Shack"), (b"Shack 2.4", b"Home-2G"), (b"TIM-28391745", b"Garage"), (b"Ospiti", b"Guest"), (b"Vodafone-A1B2C3", b"Garden")):
                self._buf = [x.replace(a, b) for x in self._buf]
        return r
link._ports = lambda: [("COM9", "USB Serial Port (COM9)", 0x0403)]
nano = Nano(); nano.hw = "20"; nano.label = "10GHz"
link.Reader._open = lambda self: nano
root = gui.tk.Tk(); gui.i18n.LANG = lang
cfg = settings.load(); cfg["lang"] = lang; cfg["per_row"] = 4
for c in cfg["board"].channels:
    if c.n in (12, 13): c.enabled = True
    c.name = {1: "ADC 1", 2: "READ2", 3: "READ3", 4: "READ4", 9: "READ1 (ACS712)"}.get(c.n, c.name)
    if c.n == 1: c.unit = "V"
settings.save(cfg)
app = gui.App(root); root.geometry("1680x1250+0+0")
def run(s):
    root.after(int(s * 1000), root.quit); root.mainloop()
def shot(name, widgets, pad=8, box=None):
    if sys.argv[4:] and name not in sys.argv[4:]:
        return
    root.update()
    f = os.path.join(tempfile.gettempdir(), f"nanoham-{lang}.png"); subprocess.run(["import", "-window", "root", f], check=True)
    if box is None:
        box = (min(w.winfo_rootx() for w in widgets), min(w.winfo_rooty() for w in widgets),
               max(w.winfo_rootx() + w.winfo_width() for w in widgets), max(w.winfo_rooty() + w.winfo_height() for w in widgets))
    Image.open(f).convert("RGB").crop((box[0]-pad, box[1]-pad, box[2]+pad, box[3]+pad)).save(f"{out}/{name}-{lang}.png")
run(7)
print("hw", app.board.hw, app.rd().status())
# Settings
app.nb.select(gui.TAB_CFG); run(1)
lk = app.link_bb.master
shot("board", [lk])
app.v_mode.set("BOTH"); app._mode_picked(); run(1)
app.v_ssid.set("Shack"); app.v_pass.set("password12"); app.v_wname.set("nanoham-10g"); app._scan_wifi(); run(6)
shot("wifi", [lk])
# Controls
rd = app.rd()
app.nb.select(gui.TAB_CTRL); run(.5)
rd.set_dac("A", link.DacSet("PROP", 0, 1, (0., 10., 0., 5.)))
rd.set_dac("B", link.DacSet("THR", 0, 6, (42., 3., 0., 5.)))
app.set_output(3, True); rd.set_input_level(2, "H"); run(2)
row = app.dac_ui["A"]["cv"].master.master.master
shot("dac", [row])
shot("inputs", [app.a0_lbl.master.master])
shot("outputs", [t for t, o in app.out_tiles if t.winfo_ismapped()] + [t.master for t, o in app.out_tiles if t.winfo_viewable()])
app.nb.select(gui.TAB_MEAS); run(1.5)
tiles = [t[0] if isinstance(t, tuple) else t for t in app.tiles.values()]
shot("measures", tiles, 6)
# Calibration
app.nb.select(gui.TAB_CAL); run(5)
app.v_cal.set("2"); app._cal_select(); app.cal_pts = [(3.021, 3.002), (11.998, 12.043), (24.012, 24.118)]
app._cal_table(); app.v_fluke.set(""); run(4)
shot("cal-read", [app.cal_list.master, app.cal_title.master])
app.v_cal.set("A"); app._cal_select(); run(.5); app._cal_dac(4.5); run(1.5)
lsb = 5.12/4096; q = lambda v: round(v/lsb)*lsb
app.cal_pts = [(0.507, q(.5)), (2.531, q(2.5)), (4.556, q(4.5))]; app._cal_table(); run(1)
shot("cal-dac", [app.cal_title.master])

# An evening of EME, one minute TX and one minute RX: supply down and heatsink up in TX
def station(t, rnd=random.Random(2)):
    """{channel: value} at the time t (seconds, UTC)"""
    tx = 1.0 if int(t // 60) % 2 == 0 else 0.0
    s, on = t % 60, (t % 86400 - 64800) / 60                 # seconds in this period, minutes since 18:00
    warm = 1 - math.exp(-max(0, on) / 45)
    drift = 0.02 * math.sin(t / 1700) + 0.012 * math.sin(t / 610)
    heat = 9 * ((1 - 0.81 * math.exp(-s / 35)) if tx else 0.855 * math.exp(-s / 40))
    g = lambda d: rnd.gauss(0, d)
    return {1: 7.12 + drift - 0.085 * tx - 0.02 * tx * s / 60 + g(.003), 2: 13.82 - 0.31 * tx + drift + g(.006), 3: 12.04 - 0.05 * tx + g(.004),
            4: 5.03 + g(.002), 5: 22 + 9 * warm + g(.06), 6: 24 + 17 * warm + heat + g(.1), 7: tx, 8: 0.0,
            9: 0.9 + 17.6 * tx + g(.09), 10: 0.41 + 0.05 * tx + g(.004), 11: 2.48 + g(.003), 12: 4.99 + g(.003), 13: 1.25 + g(.002),
            14: 13.78 - 0.29 * tx + g(.01), 25: 0.0, 26: 0.0}
# Alarm on a tile
app.cfg["alarm_popup"] = False
ch = {c.n: c for c in app.board.channels}
ch[6].alarm_max = 40.0; app.nb.select(gui.TAB_MEAS); run(2)
shot("alarm", [app.tiles[n][0] for n in (5, 6, 7, 8)], 6)
ch[6].alarm_max = 70.0
# Charts
now = time.time(); end = now - now % 86400 + 21 * 3600 + 25 * 60 - 86400
hist = {n: [] for n in station(end)}
for k in range(3600):
    for n, v in station(end - 1800 + k * .5).items(): hist[n].append((now - 1800 + k * .5, v))
rd.series = lambda n, since, at=None: [p for p in hist.get(n, ()) if p[0] >= now - since]
draw = app._draw_graphs
app._draw_graphs = lambda at: draw(now)
gmtime = time.gmtime
app.cfg["graph_min"] = 15; app.graph_min.set("15")
app.cfg["graphs"] = [{"title": "ADC 1", "series": [1], "height": 230}, {"title": "PTT", "series": [7], "height": 230, "type": "step"},
                     {"title": "°C", "series": [6, 5], "height": 230, "type": "area"}, {"title": "READ1 (ACS712)", "series": [9], "height": 230, "type": "bars"}]
app.nb.select(gui.TAB_GRAPH); run(1.5)
gui.time.gmtime = lambda t=None: gmtime(None if t is None else t - now + end)   # the evening on the time axis
app._draw_graphs(now); root.update()
x, y = app.g_canvas.winfo_rootx(), app.p_graph.winfo_rooty()
shot("charts", [], 0, (x, y, x + app.g_canvas.winfo_width(), app.g_canvas.winfo_rooty() + 510))
gui.time.gmtime = gmtime
# Log
app.nb.select(gui.TAB_LOG); run(.5)
app.v_log_on.set(True); app.v_log_dir.set("C:\\Users\\Shack\\Documents\\NanoHam log"); root.update()
shot("log", [w for w in app.p_log.winfo_children()[2].winfo_children()], 6)
# Analysis: three evenings written by the program's own logger, one row every 5 s
folder = tempfile.mkdtemp(); log = link.CsvLog(folder)
class Rd:
    def raw(self, n, now=None): return self.v.get(n)
frd = Rd(); day = end - end % 86400
for d in (2, 1, 0):
    for k in range(int(3.5 * 720)):
        t = day - d * 86400 + 64800 + 5 * k
        frd.v = station(t); log.write(app.board, frd, 1, t)
app.nb.select(gui.TAB_AN); run(.5)
app._an_load(sorted(os.path.join(folder, f) for f in os.listdir(folder))); run(8)
app.an_cv.configure(height=250)
last = [i for i in app.an_tv.get_children()][5]
app.an_tv.selection_set(last); run(1)
app.an_zoom = (day + 64800, day + 64800 + 3.5 * 3600); app._an_draw(); run(1)
x, y = app.an_cv.winfo_rootx(), app.an_open.winfo_rooty()
shot("analysis", [], 6, (x, y, x + app.an_cv.winfo_width(), app.an_tv.winfo_rooty() + 356))
