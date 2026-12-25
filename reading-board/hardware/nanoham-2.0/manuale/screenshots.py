"""Windows of nanoHam Console for the manual: the real program, reading an emulated NanoHam 2.0 (example values).

    xvfb-run -a -s "-screen 0 1700x1300x24" python3 screenshots.py it|en <pc-app folder, 0.7.0 or later> <output folder>
Needs tkinter, Pillow and ImageMagick (import)."""
import math
import os
import subprocess
import sys
import tempfile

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
settings.save(cfg)
app = gui.App(root); root.geometry("1680x1250+0+0")
def run(s):
    root.after(int(s * 1000), root.quit); root.mainloop()
def shot(name, widgets, pad=8, box=None):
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
