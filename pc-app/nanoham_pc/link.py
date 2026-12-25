# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""NanoHam link on the PC: reads the NanoHam's lines from a serial (COM) port, keeps the latest values and a short
history, checks the alarm thresholds and writes a CSV log. To the board it sends the commands of its outputs,
«OUT<n>,<0|1>» (n = 1 → D4, 2 → D5; NanoHam 2.0 also 3 = relay RL1, 4 = RL2), confirmed in CH21..CH24, and the
board's own settings (type of board, input polarity, DAC, calibration: see «NanoHam 2.0» below).

No GUI code here. Same code as EMELab's nanoHam tab (emelab/nanoham.py), without setups and bands: nanoHam Console
reads one generic NanoHam, whose channels (number, name, unit, scale, thresholds) are chosen by the user.

Protocol (nanoHam repo, control-board/GigaMeasureDisplay/PROTOCOLLO.md): UART 115200 8N1, one ASCII line per
measurement «CH<n>,<value>\\n» (a «\\r» is ignored), value with a decimal point, e.g. «CH1,7.532». Each channel
arrives every 100 ms or more often; a channel with no data for 1 s is shown as «NO DATA».

On the PC the fiber goes into a TEL0153 module and a 3.3 V USB-TTL cable (e.g. Waveshare FT232RNL): Windows sees
a COM port. Over Wi-Fi the NanoHam is a TCP server (port 4000, name «nanoham.local») that sends the same lines and
takes the same commands; the reader's port is then «TCP:<host>:<port>». Lines starting with «#» are information,
not measurements: «#WIFI,<mode>,<state>,<ip>,<rssi>,<name>,<ssid>» every 5 s. The Wi-Fi is configured by sending
«WIFISSID,<ssid>», «WIFIPASS,<password>», «WIFINAME,<name>», «WIFIMODE,<FIBER|WIFI|BOTH>».

Every channel is generic: name, unit, value shown = value received × scale + offset, decimals, alarm thresholds.
Two kinds: «analog» (voltages, currents, temperatures in °C…) and «logic» (a state: received ≥ 0.5 = ON, shown
with the user's words, e.g. «TX» / «RX», alarm when it is in the state chosen as alarm).
The defaults are the NanoHam channels: CH1..CH4 voltages, CH5/CH6 temperatures (LM35), CH7/CH8 logic inputs."""
from __future__ import annotations

import collections
import csv
import math
import os
import re
import threading
import time
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path

BAUD = 115200
STALE_S = 1.0                     # no data for this long → NO DATA (as the GIGA display)
HISTORY_S = 3600                  # seconds of history kept in memory for the graphs
DEMO_PORT = "DEMO"                # pseudo port: a simulated NanoHam, to try the program without hardware
TCP_PREFIX = "TCP:"               # reader port «TCP:<host>:<port>»: the NanoHam over Wi-Fi
TCP_PORT = 4000                   # the NanoHam's TCP server
WIFI_HOST = "nanoham.local"       # its mDNS name (WIFINAME changes it)
WIFI_MODES = ("FIBER", "WIFI", "BOTH")
TCP_SILENT_S = 8.0                # nothing for this long on Wi-Fi → reconnect (the board talks every 100 ms)

LINE_RE = re.compile(r"^\s*CH(\d{1,2})\s*,\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*$")


def parse_line(line: bytes | str) -> tuple[int, float] | None:
    """«CH1,7.532» → (1, 7.532); anything else (noise on the fiber, debug text, a broken line) → None."""
    if isinstance(line, bytes):
        line = line.decode("ascii", "ignore")
    m = LINE_RE.match(line.replace("\r", ""))
    if not m:
        return None
    v = float(m.group(2))
    if not math.isfinite(v):
        return None
    return int(m.group(1)), v


@dataclass
class Channel:
    n: int                                 # number in «CH<n>»
    name: str = ""
    unit: str = "V"
    scale: float = 1.0                     # shown = received × scale + offset
    offset: float = 0.0
    decimals: int = 3
    full_scale: float = 10.0               # top of the bar, in shown units
    alarm_min: float | None = None         # alarm below this (shown units); None = off
    alarm_max: float | None = None         # alarm above this; None = off
    alarm_nodata: bool = True              # alarm when the channel goes silent
    enabled: bool = True
    kind: str = "analog"                   # "analog" or "logic"
    on_text: str = "ON"                    # logic: words for the two states
    off_text: str = "OFF"
    alarm_state: str = ""                  # logic: "ON" / "OFF" = alarm in that state, "" = no alarm
    color: str = ""                        # line colour in the charts, «#rrggbb»; "" = automatic
    tag: str = ""                          # short label on the tile, e.g. «15 bit» for the I2C precision ADC

    @property
    def logic(self) -> bool:
        return self.kind == "logic"

    def value(self, raw: float) -> float:
        if self.logic:
            return 1.0 if raw >= 0.5 else 0.0
        return raw * self.scale + self.offset

    def fmt(self, v: float | None) -> str:
        if v is None:
            return "-----"
        if self.logic:
            return self.on_text if v >= 0.5 else self.off_text
        return f"{v:.{max(0, int(self.decimals))}f}"


# Starting names on a NanoHam 2.0, neutral: the 1.1 keeps those of the setup it was made for.
V2_CHANNELS = {1: {"name": "ADC 1", "unit": "V"}, 2: {"name": "READ2"}, 3: {"name": "READ3"}, 4: {"name": "READ4"},
               7: {"name": "In 1", "on_text": "ON", "off_text": "OFF"}}


def nanoham_channels(hw: str = "1.1") -> list[Channel]:
    """What the NanoHam sends over the fiber (reading-board/ReadingBoardADC.ino): 4 ADC channels, 2 temperatures,
    2 logic inputs, 2 currents, the precision ADC (DFR1184, one or two modules) and the current sensor on I2C (INA219, or INA260: see INA_CHANNELS)."""
    chans = [
        Channel(1, "V Helix", "kV", full_scale=10.0, tag="15 bit"),                   # DFR1184 0x48 AIN1: 0..10 V = 0..10 kV
        Channel(2, "V Master", "V", full_scale=24.0),                   # A1, real volts (divider applied)
        Channel(3, "V Slave", "V", full_scale=24.0),                    # A2
        Channel(4, "V Aux", "V", full_scale=24.0),                      # A3
        Channel(5, "T box", "°C", decimals=1, full_scale=100.0, alarm_max=60.0),      # LM35 on A6
        Channel(6, "T heatsink", "°C", decimals=1, full_scale=100.0, alarm_max=70.0), # LM35 on A7
        Channel(7, "PTT (In 1)", "", kind="logic", on_text="TX", off_text="RX"),     # GPIO 6
        Channel(8, "In 2", "", kind="logic"),                                       # GPIO 7
        Channel(9, "I A0 (ACS712)", "A", decimals=2, full_scale=30.0),               # ACS712-30A on A0
        Channel(10, "I INA219", "A", decimals=3, full_scale=3.2),                    # INA219 0x40
        Channel(11, "ADC A · AIN2", "V", full_scale=10.0, tag="15 bit"),                           # DFR1184 0x48 AIN2
        # second DFR1184 (0x49) is optional: switched off until it is mounted
        Channel(12, "ADC B · AIN1", "V", full_scale=10.0, enabled=False, tag="15 bit"),
        Channel(13, "ADC B · AIN2", "V", full_scale=10.0, enabled=False, tag="15 bit"),
        Channel(14, "V INA219", "V", decimals=2, full_scale=26.0),                   # INA219 bus voltage
    ]
    return [replace(c, **V2_CHANNELS.get(c.n, {})) for c in chans] if hw == "2.0" else chans


# Starting CH10 and CH14 for the current sensor that the board finds on I2C (INA219 is the default of nanoham_channels).
INA_CHANNELS = {219: {10: {"name": "I INA219", "full_scale": 3.2}, 14: {"name": "V INA219", "full_scale": 26.0}},
                260: {10: {"name": "I INA260", "full_scale": 15.0}, 14: {"name": "V INA260", "full_scale": 36.0}}}


@dataclass
class Output:
    """A NanoHam output driven from the PC: «OUT<n>,<0|1>» over the fiber, state read back in CH<state_ch>."""
    n: int                                 # 1 = D4, 2 = D5; NanoHam 2.0: 3 = relay RL1 (D8), 4 = relay RL2 (D9)
    name: str = ""
    on_text: str = "ON"
    off_text: str = "OFF"
    enabled: bool = True

    @property
    def state_ch(self) -> int:
        return OUT_STATE_CH + self.n

    @property
    def pin(self) -> str:
        return OUT_PIN[self.n]

    @property
    def relay(self) -> bool:
        return self.n > 2


OUT_STATE_CH = 20                          # Out 1 → CH21, Out 2 → CH22, RL1 → CH23, RL2 → CH24
OUT_PIN = {1: "D4", 2: "D5", 3: "D8", 4: "D9"}


def nanoham_outputs() -> list[Output]:
    """All the outputs; a NanoHam 1.1 has only the first two (Board.active_outputs)."""
    return [Output(1, "Out 1"), Output(2, "Out 2"), Output(3, "RL1"), Output(4, "RL2")]


# ---------------------------------------------------------------- NanoHam 2.0
HW_TYPES = ("1.1", "2.0")
HW_CODE = {"1.1": "11", "2.0": "20"}       # as in «HW,<11|20>»
DAC_CH = {"A": 25, "B": 26}                # the voltage set on each DAC output comes back in these channels
DAC_MAX_V = 5.0
DAC_MODES = ("MAN", "PROP", "THR")
CAL_IDS = ("1", "2", "3", "4", "5", "6", "9", "C")   # inputs with calibration coefficients: 9 = CH9 (A0) read in
                                                     # volts, C = CH9 read in amps
CAL_FULL_V = {"1": 10.0, "2": 24.0, "3": 15.0, "4": 15.0, "9": 5.0, "A": 4.8, "B": 4.8}   # volts at the terminal
# Temperatures and current: unit, most the value may move to be «steady», over how many seconds, least distance between
# two points. One point is enough for these (it moves the offset): firmware 0.7.1.
CAL_SENSOR = {"5": ("°C", 0.3, 10.0, 10.0), "6": ("°C", 0.3, 10.0, 10.0), "C": ("A", 0.1, 2.0, 2.0)}


def cal_ch(cal_id: str) -> int:
    """Channel of a calibration id; 0 = a DAC output."""
    return 9 if cal_id == "C" else int(cal_id) if cal_id.isdigit() else 0


def cal_unit(cal_id: str) -> str:
    return CAL_SENSOR[cal_id][0] if cal_id in CAL_SENSOR else "V"


def cal_firmware(cal_id: str) -> str:
    """Oldest firmware that calibrates it."""
    return "0.7.1" if cal_id in CAL_SENSOR else "0.7.0"


def fw_ok(fw: str, need: str) -> bool:
    """«0.7.1» is at least «0.7.0»; anything that is not a version («DEMO») passes."""
    try:
        return [int(x) for x in fw.split(".")] >= [int(x) for x in need.split(".")]
    except ValueError:
        return True


def dac_channels() -> list[Channel]:
    return [Channel(DAC_CH["A"], "DAC A", "V", full_scale=DAC_MAX_V), Channel(DAC_CH["B"], "DAC B", "V", full_scale=DAC_MAX_V)]


def with_checksum(body: str) -> bytes:
    """«DACA,MAN,2.500» → «DACA,MAN,2.500*HH\\n», HH = XOR of the bytes: a line disturbed on the fiber is dropped by
    the board instead of moving an output to a wrong value."""
    x = 0
    for c in body.encode("ascii"):
        x ^= c
    return f"{body}*{x:02X}\n".encode("ascii")


def hw_status(line: str) -> dict | None:
    """«#HW,20,0.7.0,1,L,H,A» → {hw, fw, dac, in1, in2, a0}: board type, firmware, DAC found, level that means
    «active» on IN1 / IN2 (H or L), A0 read as amps (A) or volts (V)."""
    p = line.strip().split(",")
    if len(p) != 7 or p[0] != "#HW" or p[1] not in HW_CODE.values():
        return None
    return {"hw": "2.0" if p[1] == "20" else "1.1", "fw": p[2], "dac": p[3] == "1", "in1": p[4], "in2": p[5], "a0": p[6]}


@dataclass
class DacSet:
    """How a DAC output works, in the board's own units (what the channel sends, before scale and offset).
    MAN: value. PROP: ch from in0 to in1 → out0 to out1, held at the ends. THR: «high» when ch goes over thr, «low»
    when it comes back to thr - hyst."""
    mode: str = "MAN"
    value: float = 0.0
    ch: int = 1
    p: tuple = (0.0, 10.0, 0.0, 5.0)       # PROP: in0, in1, out0, out1 · THR: thr, hyst, low, high

    def error(self) -> str | None:
        """The same checks as the firmware; None = fine."""
        outs = [self.value] if self.mode == "MAN" else list(self.p[2:])
        if any(not math.isfinite(x) for x in [*outs, *self.p]):
            return "non è un numero"
        if any(not 0 <= x <= DAC_MAX_V for x in outs):
            return "le uscite vanno da 0 a 5 V"
        if self.mode == "PROP" and round(self.p[0], 3) == round(self.p[1], 3):
            return "i due estremi dell'ingresso sono uguali"
        if self.mode == "THR" and self.p[1] < 0:
            return "l'isteresi non può essere negativa"
        return None

    def body(self) -> str:
        if self.mode == "MAN":
            return f"MAN,{self.value:.3f}"
        return f"{self.mode},{int(self.ch)}," + ",".join(f"{x:.3f}" for x in self.p)

    @classmethod
    def parse(cls, line: str) -> "DacSet | None":
        """«#DACA,PROP,1,0.000,10.000,0.000,5.000» → DacSet."""
        f = line.strip().split(",")
        try:
            if len(f) == 3 and f[1] == "MAN":
                return cls("MAN", float(f[2]))
            if len(f) == 7 and f[1] in ("PROP", "THR"):
                return cls(f[1], 0.0, int(f[2]), tuple(float(x) for x in f[3:]))
        except ValueError:
            pass
        return None


def cal_line(line: str) -> dict | None:
    """«#CAL2,1.012000,-0.010000,20261225» → {id, gain, offset, date}; date "" = never calibrated from the PC."""
    f = line.strip().split(",")
    if len(f) != 4 or not f[0].startswith("#CAL"):
        return None
    try:
        return {"id": f[0][4:], "gain": float(f[1]), "offset": float(f[2]),
                "date": f"{f[3][6:8]}/{f[3][4:6]}/{f[3][:4]}" if len(f[3]) == 8 else ""}
    except ValueError:
        return None


def fit_line(pts: list[tuple[float, float]]) -> tuple[float, float]:
    """Least squares y = gain·x + offset through the calibration points (at least two different x)."""
    n = len(pts)
    mx, my = sum(x for x, _ in pts) / n, sum(y for _, y in pts) / n
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    if n < 2 or sxx <= 0:
        raise ValueError("points")
    g = sum((x - mx) * (y - my) for x, y in pts) / sxx
    return g, my - g * mx


def cal_check(pts: list[tuple[float, float]], full: float) -> str | None:
    """Why these points cannot make a calibration (None = fine): the firmware takes a gain from 0.1 to 10 and an
    offset within 10 V."""
    if len(pts) < 2:
        return "servono almeno due punti"
    xs = [x for x, _ in pts]
    if max(xs) - min(xs) < full * 0.1:
        return "i punti sono troppo vicini: usa tensioni più distanti"
    g, o = fit_line(pts)
    if not 0.1 < g < 10 or abs(o) >= 10:
        return "valori impossibili: controlla le tensioni scritte"
    return None


def sensor_fit(cal_id: str, pts: list[tuple[float, float]], gain: float = 1.0) -> tuple[float, float] | str:
    """(gain, offset) for a temperature or the current, or why the points cannot make one. One point moves only the
    offset and keeps the gain the board has now; two or more make the line."""
    if not pts:
        return "serve almeno un punto"
    if len(pts) == 1:
        g, o = gain, pts[0][1] - gain * pts[0][0]
    else:
        xs = [x for x, _ in pts]
        if max(xs) - min(xs) < CAL_SENSOR[cal_id][3]:
            return "i punti sono troppo vicini: usa valori più distanti"
        g, o = fit_line(pts)
    return (g, o) if 0.1 < g < 10 and abs(o) < 10 else "valori impossibili: controlla i valori scritti"


def out_command(n: int, on: bool) -> bytes:
    return f"OUT{int(n)},{1 if on else 0}\n".encode("ascii")


@dataclass
class Board:
    name: str = "NanoHam"                  # user label
    port: str = ""                         # "" = no COM port chosen yet (nothing is opened)
    baud: int = BAUD
    enabled: bool = True
    channels: list[Channel] = field(default_factory=nanoham_channels)
    outputs: list[Output] = field(default_factory=nanoham_outputs)
    source: str = "fiber"                  # "fiber" (COM port) or "wifi" (TCP to host:tcp_port)
    host: str = WIFI_HOST
    tcp_port: int = TCP_PORT
    mode: str = "FIBER"                    # what the NanoHam sends on: FIBER, WIFI or BOTH (the PC reads the fiber
    wifi_ssid: str = ""                    # unless WIFI); network and name last sent to it (never the password)
    wifi_name: str = "nanoham"
    hw: str = "1.1"                        # NanoHam 1.1 or 2.0 (relays, DAC)
    hw_send: bool = False                  # chosen here with the board not connected: sent at the first contact

    @property
    def v2(self) -> bool:
        return self.hw == "2.0"

    @property
    def active_outputs(self) -> list[Output]:
        return [o for o in self.outputs if o.enabled and (self.v2 or not o.relay)]

    def set_hw(self, hw: str):
        """Type of board; the first time on a 2.0 the two DAC channels are added (then they are as any other). On a
        1.1 they are switched off, with their settings kept. The starting names follow the board only in the channels
        never changed by the user."""
        old = {c.n: c for c in nanoham_channels(self.hw)}
        new = {c.n: c for c in nanoham_channels(hw)}
        for c in self.channels:
            if c.n in V2_CHANNELS and c == replace(old[c.n], enabled=c.enabled):
                for k in V2_CHANNELS[c.n]:
                    setattr(c, k, getattr(new[c.n], k))
        self.hw = hw
        for d in dac_channels():
            c = self.channel(d.n)
            if c is None and self.v2:
                self.channels.append(d)
            elif c is not None:
                c.enabled = self.v2

    def set_ina(self, kind: int) -> bool:
        """Current sensor found by the board, 219 or 260: name and full scale of CH10 and CH14 follow it, only in the
        channels never changed by the user. True = something changed."""
        base = {c.n: c for c in nanoham_channels(self.hw)}
        changed = False
        for n, new in INA_CHANNELS.get(kind, {}).items():
            c = self.channel(n)
            for other, chans in INA_CHANNELS.items():
                if c and other != kind and c == replace(base[n], **chans[n], enabled=c.enabled):
                    c.name, c.full_scale = new["name"], new["full_scale"]
                    changed = True
        return changed

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Board":
        tags = {c.n: c.tag for c in nanoham_channels()}         # settings saved before «tag»: default labels
        chans = [Channel(**({"tag": tags.get(c.get("n"), "")} | {k: v for k, v in c.items()
                                                                 if k in Channel.__dataclass_fields__}))
                 for c in d.get("channels") or []] or nanoham_channels(d.get("hw") or "1.1")
        outs = [Output(**{k: v for k, v in o.items() if k in Output.__dataclass_fields__})
                for o in d.get("outputs") or [] if isinstance(o, dict) and o.get("n") in OUT_PIN]
        outs = sorted(outs + [o for o in nanoham_outputs() if o.n not in {x.n for x in outs}], key=lambda o: o.n)
        try:
            tcp = int(d.get("tcp_port") or TCP_PORT)
        except (TypeError, ValueError):
            tcp = TCP_PORT
        return cls(name=str(d.get("name") or "NanoHam"), port=str(d.get("port") or ""),
                   baud=int(d.get("baud") or BAUD), enabled=bool(d.get("enabled", True)), channels=chans,
                   outputs=outs, source="wifi" if d.get("source") == "wifi" else "fiber",
                   host=str(d.get("host") or WIFI_HOST).strip(), tcp_port=tcp,
                   mode=d.get("mode") if d.get("mode") in WIFI_MODES else ("WIFI" if d.get("source") == "wifi" else "FIBER"),
                   wifi_ssid=str(d.get("wifi_ssid") or ""), wifi_name=str(d.get("wifi_name") or "nanoham"),
                   hw=d.get("hw") if d.get("hw") in HW_TYPES else "1.1", hw_send=bool(d.get("hw_send")))

    def channel(self, n: int) -> Channel | None:
        return next((c for c in self.channels if c.n == n), None)

    @property
    def wifi(self) -> bool:
        return self.source == "wifi"

    @property
    def link(self) -> str:
        """The reader's port: the COM port, or «TCP:host:port» over Wi-Fi ("" = nothing chosen)."""
        if self.wifi:
            return f"{TCP_PREFIX}{self.host.strip()}:{int(self.tcp_port)}" if self.host.strip() else ""
        return self.port.strip()

    @property
    def link_label(self) -> str:
        return f"{self.host.strip()}:{int(self.tcp_port)}" if self.wifi else self.port.strip()

    @property
    def configured(self) -> bool:
        return bool(self.link)

    @property
    def demo(self) -> bool:
        return not self.wifi and self.port.strip().upper().startswith(DEMO_PORT)


ALARM_GRACE_S = 5.0               # alarms stay quiet until the link has been up this long after start/connect


class AlarmArm:
    """Keeps the alarms quiet at start-up: no bell, popup or red tile until the link has been LINK for
    ALARM_GRACE_S seconds. Once armed it stays armed, so a link lost later still raises NO DATA alarms.
    reset() starts the quiet time again (a new port or a «Connetti»)."""

    def __init__(self, grace_s: float = ALARM_GRACE_S):
        self.grace_s = grace_s
        self.reset()

    def reset(self):
        self.armed = False
        self._since: float | None = None

    def update(self, state: str, now: float) -> bool:
        if not self.armed:
            if state != "LINK":
                self._since = None
            else:
                if self._since is None:
                    self._since = now
                self.armed = now - self._since >= self.grace_s
        return self.armed


def link_state(board: Board, rd: "Reader | None", now: float | None = None) -> str:
    """State of the fiber link of one board: SPENTA (switched off), NO PORTA (no COM port chosen), ERRORE (port
    not opened), NO DATA (port open, nothing for 1 s: fiber, module or board), LINK (data arriving)."""
    if not board.enabled:
        return "SPENTA"
    if not board.configured:
        return "NO PORTA"
    return rd.status(now) if rd else "NO DATA"


def alarm_of(ch: Channel, value: float | None) -> str | None:
    """Alarm text for one channel, or None when all is fine."""
    if not ch.enabled:
        return None
    if value is None:
        return "NO DATA" if ch.alarm_nodata else None
    if ch.logic:
        return ch.fmt(value) if ch.alarm_state and (value >= 0.5) == (ch.alarm_state == "ON") else None
    if ch.alarm_max is not None and value > ch.alarm_max:
        return f"{ch.fmt(value)} {ch.unit} > {ch.fmt(ch.alarm_max)}"
    if ch.alarm_min is not None and value < ch.alarm_min:
        return f"{ch.fmt(value)} {ch.unit} < {ch.fmt(ch.alarm_min)}"
    return None


FIBER_VIDS = {0x0403, 0x10C4, 0x1A86, 0x067B}     # USB-serial chips: FTDI (Waveshare FT232RNL), CP210x, CH340, PL2303
BOARD_VIDS = {0x2341, 0x303A}                     # Arduino / Espressif: the NanoHam's own USB, never the fiber


def serial_ports() -> list[tuple[str, str]]:
    """[(port, description)] of this PC (needs pyserial; empty without it)."""
    return [(d, desc) for d, desc, _ in _ports()]


def _ports() -> list[tuple[str, str, int | None]]:
    try:
        from serial.tools import list_ports
    except ImportError:
        return []
    return [(p.device, p.description or "", p.vid) for p in sorted(list_ports.comports(), key=lambda p: p.device)]


def guess_fiber_port(ports: list[tuple[str, str, int | None]] | None = None) -> str:
    """The COM port of the USB-serial cable of the fiber (Waveshare FT232RNL = FTDI): the first USB-serial chip,
    never the NanoHam's own USB (Arduino / Espressif). "" if none."""
    ports = _ports() if ports is None else ports
    for dev, desc, vid in ports:
        if vid in FIBER_VIDS:
            return dev
    for dev, desc, vid in ports:                           # no VID (rare drivers): go by the name
        if vid not in BOARD_VIDS and any(k in desc.upper() for k in ("FT232", "FTDI", "USB SERIAL PORT", "CH340", "CP210")):
            return dev
    return ""


class _DemoSerial:
    """A NanoHam that is not there: every channel each 100 ms, slowly moving, CH1 near 7 kV, In 1 toggling every
    20 s; it obeys «OUT<n>,<0|1>» as the real one does and sends the state back in CH21/CH22."""

    def __init__(self, seed: float = 0.0):
        self._t0 = time.time() - seed * 37
        self._buf: list[bytes] = []
        self._next = time.time()
        self.out = [0.0, 0.0, 0.0, 0.0]
        self.hw, self.in_level, self.a0, self.ina = "11", ["", ""], "A", 219
        self.dac = {"A": DacSet(), "B": DacSet()}
        self._high = {"A": False, "B": False}
        self.cal = {i: (1.0, 0.0, "0") for i in (*CAL_IDS, "A", "B")}
        self._raw_id, self._raw_end = "", 0.0
        self.wifi = {"MODE": "FIBER", "SSID": "", "PASS": "", "NAME": "nanoham"}
        self.label = ""
        self._status_at = 0.0

    def readline(self) -> bytes:
        if not self._buf:
            now = time.time()
            if now < self._next:
                time.sleep(self._next - now)
            self._next = max(self._next + 0.1, time.time() - 0.5)
            t = time.time() - self._t0
            vals = {1: 7.0 + 0.15 * math.sin(t / 7), 2: 12.0 + 0.2 * math.sin(t / 3), 3: 12.0 + 0.1 * math.cos(t / 5),
                    4: 5.0 + 0.05 * math.sin(t), 5: 31.0 + 2 * math.sin(t / 120), 6: 45.0 + 5 * math.sin(t / 300),
                    7: float(int(t / 20) % 2), 8: 0.0, 9: 4.0 + 0.5 * math.sin(t / 9), 10: 1.2 + 0.1 * math.sin(t / 4),
                    11: 2.5 + 0.02 * math.sin(t / 2), 14: 13.8 + 0.05 * math.sin(t / 11),
                    21: self.out[0], 22: self.out[1]}
            if self.a0 == "V":
                vals[9] = 2.5 + 0.02 * math.sin(t / 9)
            for i in CAL_IDS:                                  # what the ADC reads, then the saved calibration
                n = cal_ch(i)
                if n != 9 or i == ("9" if self.a0 == "V" else "C"):
                    if str(n) == self._raw_id and now < self._raw_end:
                        self._buf.append(f"#RAW{n},{vals[n]:.5f}\n".encode())
                    vals[n] = max(0.0, vals[n] * self.cal[i][0] + self.cal[i][1])
            if self.hw == "20":
                vals |= {23: self.out[2], 24: self.out[3]} | {DAC_CH[k]: self._dac_v(k, vals) for k in "AB"}
            self._buf.extend(f"CH{i},{v:.3f}\n".encode() for i, v in vals.items())   # extend: write() may have added
            if now - self._status_at >= 5.0:
                self._buf.append(self._status())
                self._buf.append(f"#ID,DEMO00000001,{self.label}\n".encode())
                self._buf.extend(self._hw_lines())
        return self._buf.pop(0)

    def _level(self, i: int) -> str:
        return self.in_level[i] or ("L" if self.hw == "20" else "H")

    def _hw_lines(self) -> list[bytes]:
        v2 = self.hw == "20"
        return [f"#HW,{self.hw},DEMO,{int(v2)},{self._level(0)},{self._level(1)},{self.a0}\n".encode(), f"#INA,{self.ina}\n".encode()] + \
               ([f"#DAC{k},{self.dac[k].body()}\n".encode() for k in "AB"] if v2 else [])

    def _dac_v(self, k: str, vals: dict) -> float:
        d = self.dac[k]
        if d.mode == "MAN":
            return d.value
        v = vals.get(d.ch)
        if v is None:
            return 0.0
        if d.mode == "PROP":
            return d.p[2] + min(1.0, max(0.0, (v - d.p[0]) / (d.p[1] - d.p[0]))) * (d.p[3] - d.p[2])
        self._high[k] = v > d.p[0] or (self._high[k] and v > d.p[0] - d.p[1])
        return d.p[3] if self._high[k] else d.p[2]

    def _command(self, s: str):
        """The board's commands with a checksum, as in the firmware (boardCommand)."""
        f = s.split(",")
        if f[0] == "HW" and f[1] in HW_CODE.values():
            if f[1] != self.hw:
                self.hw, self.out[2:], self.dac = f[1], [0.0, 0.0], {"A": DacSet(), "B": DacSet()}
        elif f[0] == "INPOL":
            self.in_level[int(f[1]) - 1] = f[2]
        elif f[0] == "A0":
            self.a0 = f[1]
        elif f[0] in ("DACA", "DACB") and self.hw == "20":
            d = DacSet.parse("#" + s)
            if d is None or d.error():
                return
            self.dac[f[0][3]] = d
        elif f[0] == "CALGET":
            self._buf.extend(f"#CAL{i},{g:.6f},{o:.6f},{d}\n".encode() for i, (g, o, d) in self.cal.items())
            return
        elif f[0] == "CALRAW":
            self._raw_id, self._raw_end = f[1], time.time() + 10
            return
        elif f[0] == "CALSET":
            self.cal[f[1]] = (float(f[2]), float(f[3]), f[4])
            self._buf.append(f"#CAL{f[1]},{float(f[2]):.6f},{float(f[3]):.6f},{f[4]}\n".encode())
            return
        else:
            return
        self._buf.extend(self._hw_lines())

    def _status(self) -> bytes:
        self._status_at = time.time()
        w = self.wifi
        st = "OFF" if w["MODE"] == "FIBER" else ("NOSSID" if not w["SSID"] else "OK")
        ok = st == "OK"
        return (f"#WIFI,{w['MODE']},{st},{'192.168.1.77' if ok else ''},{-58 if ok else ''},"
                f"{w['NAME']},{w['SSID']}\n").encode()

    def write(self, data: bytes) -> int:
        m = re.fullmatch(rb"(.+)\*[0-9A-F]{2}\n", data)
        if m and with_checksum(m.group(1).decode("ascii", "replace")) == data:
            self._command(m.group(1).decode())
        m = re.fullmatch(rb"OUT([1-4]),([01])\n", data)
        if m and (self.hw == "20" or m.group(1) in b"12"):
            self.out[int(m.group(1)) - 1] = float(m.group(2))
            self._buf.append(f"CH{OUT_STATE_CH + int(m.group(1))},{self.out[int(m.group(1)) - 1]:.3f}\n".encode())
        m = re.fullmatch(rb"LABEL,(.*)\n", data)
        if m and label_ok(m.group(1).decode("utf-8", "replace")):
            self.label = m.group(1).decode("utf-8", "replace")
            self._buf.append(f"#ID,DEMO00000001,{self.label}\n".encode())
        if data == b"WIFISCAN\n":
            nets = [(-48, 1, "Casa-IZ0JNY"), (-63, 1, "Shack 2.4"), (-71, 1, "TIM-28391745"), (-80, 0, "Ospiti"),
                    (-88, 1, "Vodafone-A1B2C3")]
            self._buf.append(f"#SCAN,{len(nets)}\n".encode())
            self._buf.extend(f"#NET,{r},{e},{n}\n".encode() for r, e, n in nets)
            self._buf.append(f"#SCANEND,{len(nets)}\n".encode())
        m = re.fullmatch(rb"WIFI(SSID|PASS|NAME|MODE),(.+)\n", data)
        if m and wifi_value_ok(m.group(1).decode(), m.group(2).decode("utf-8", "replace")):
            self.wifi[m.group(1).decode()] = m.group(2).decode("utf-8", "replace")
            self._buf.append(self._status())
        return len(data)

    def close(self):
        pass


def wifi_value_ok(key: str, val: str) -> bool:
    """The same checks as the firmware (wifiSet): what the NanoHam would refuse is not sent."""
    if key == "SSID":
        return 1 <= len(val.encode()) <= 32
    if key == "PASS":
        return len(val.encode()) <= 63
    if key == "NAME":
        return bool(re.fullmatch(r"[A-Za-z0-9-]{1,24}", val))
    if key == "MODE":
        return val in WIFI_MODES
    return False


def board_id(line: str) -> dict | None:
    """«#ID,3C84279A1B2C,10GHz» → {chip, label}: the chip's own code (from the ESP32, never changes: it is the
    serial number) and the name the user gave the board (saved in it, may be empty)."""
    p = line.strip().split(",", 2)
    if len(p) < 2 or p[0] != "#ID":
        return None
    return {"chip": p[1], "label": p[2] if len(p) > 2 else ""}


def label_ok(val: str) -> bool:
    """A board name: up to 24 characters, no comma (the line separator)."""
    return len(val) <= 24 and "," not in val and val.isprintable()


def wifi_status(line: str) -> dict | None:
    """«#WIFI,BOTH,OK,192.168.1.77,-58,nanoham,casa» → {mode, state, ip, rssi, name, ssid}; None if not that."""
    p = line.strip().split(",", 6)
    if len(p) < 7 or p[0] != "#WIFI":
        return None
    return {"mode": p[1], "state": p[2], "ip": p[3], "rssi": p[4], "name": p[5], "ssid": p[6]}


def wifi_net(line: str) -> dict | None:
    """«#NET,-58,1,casa» (scan result) → {rssi, secure, ssid}; None if not that."""
    p = line.strip().split(",", 3)
    if len(p) < 4 or p[0] != "#NET" or not p[3]:
        return None
    try:
        return {"rssi": int(p[1]), "secure": p[2] != "0", "ssid": p[3]}
    except ValueError:
        return None


def signal_bars(rssi: int) -> int:
    """dBm → 0..4 bars, as a phone shows them."""
    return sum(rssi >= t for t in (-85, -75, -67, -55))


class _TcpLink:
    """The NanoHam over Wi-Fi, with the same readline / write / close as a serial port."""

    def __init__(self, host: str, port: int, timeout: float = 4.0):
        import socket
        self._sock = socket.create_connection((host, port), timeout=timeout)
        self._sock.settimeout(0.5)
        self._buf = b""
        self._last = time.time()

    def readline(self) -> bytes:
        import socket
        while b"\n" not in self._buf:
            try:
                chunk = self._sock.recv(4096)
            except socket.timeout:
                if time.time() - self._last > TCP_SILENT_S:
                    raise ConnectionError(f"Wi-Fi: nessun dato da {TCP_SILENT_S:.0f} s")
                return b""
            if not chunk:
                raise ConnectionError("Wi-Fi: la NanoHam ha chiuso il collegamento")
            self._last = time.time()
            self._buf += chunk
        line, _, self._buf = self._buf.partition(b"\n")
        return line + b"\n"

    def write(self, data: bytes) -> int:
        self._sock.sendall(data)
        return len(data)

    def close(self):
        self._sock.close()


class Reader:
    """Reads one board in a background thread; reconnects by itself if the port goes away (USB cable pulled)."""

    def __init__(self, port: str, baud: int = BAUD, history_s: float = HISTORY_S, opener=None):
        self.port, self.baud = port, int(baud)
        self._opener = opener
        self._lock = threading.Lock()
        self.latest: dict[int, tuple[float, float]] = {}            # n → (time, raw value)
        self.history: dict[int, collections.deque] = {}             # n → deque[(time, raw)]
        self._history_s = history_s
        self.lines_ok = 0
        self.lines_bad = 0
        self.error: str | None = None
        self.connected = False
        self._stop = threading.Event()
        self._ser = None                                             # open port, for send()
        self._rate = collections.deque(maxlen=200)                   # arrival times, for lines/s
        self.info: dict[str, tuple[float, str]] = {}                 # «#WIFI,…» → "WIFI": (time, line)
        self.raws: collections.deque = collections.deque(maxlen=400)  # «#RAW<id>,…»: (time, id, value)
        self._scan: list[dict] = []                                  # «#NET,…» lines of the scan in progress
        self._scan_end: tuple[float, int] | None = None              # «#SCANEND,<n>»: (time, n)
        self._thread = threading.Thread(target=self._run, daemon=True, name=f"nanoham-{port}")
        self._thread.start()

    # --- reading
    def _open(self):
        if self._opener:
            return self._opener(self.port, self.baud)
        if self.port.upper().startswith(TCP_PREFIX):
            host, _, port = self.port[len(TCP_PREFIX):].rpartition(":")
            return _TcpLink(host, int(port))
        if self.port.upper().startswith(DEMO_PORT):                   # DEMO, DEMO2…: each its own simulated board
            sfx = self.port[len(DEMO_PORT):]
            return _DemoSerial(float(sfx) if sfx.isdigit() else 0.0)
        import serial
        return serial.Serial(self.port, self.baud, timeout=0.5)

    def feed(self, line: bytes | str, t: float | None = None) -> bool:
        """One received line (also used by the tests)."""
        p = parse_line(line)
        t = time.time() if t is None else t
        with self._lock:
            if p is None:
                txt = line.decode("utf-8", "replace") if isinstance(line, bytes) else line
                txt = txt.strip()
                if txt.startswith("#") and "," in txt:                 # information from the board, not a measurement
                    key = txt[1:].split(",", 1)[0]
                    if key == "SCAN":
                        self._scan = []
                    elif key == "NET":
                        net = wifi_net(txt)
                        if net:
                            self._scan.append(net)
                    elif key == "SCANEND":
                        try:
                            self._scan_end = (t, int(txt.split(",")[1]))
                        except ValueError:
                            self._scan_end = (t, -1)
                    elif key.startswith("RAW"):
                        try:
                            self.raws.append((t, key[3:], float(txt.split(",")[1])))
                        except ValueError:
                            pass
                    else:
                        self.info[key] = (t, txt)
                elif txt:
                    self.lines_bad += 1
                return False
            n, v = p
            self.lines_ok += 1
            self.latest[n] = (t, v)
            h = self.history.setdefault(n, collections.deque())
            h.append((t, v))
            while h and h[0][0] < t - self._history_s:
                h.popleft()
            self._rate.append(t)
        return True

    def _run(self):
        while not self._stop.is_set():
            s = None
            try:
                s = self._open()
                self._ser = s
                self.connected, self.error = True, None
                while not self._stop.is_set():
                    ln = s.readline()
                    if ln:
                        self.feed(ln)
            except Exception as e:                                   # port busy, missing, cable pulled…
                self.connected, self.error = False, str(e)
            finally:
                self._ser = None
                try:
                    if s:
                        s.close()
                except Exception:
                    pass
            self.connected = False
            self._stop.wait(2.0)

    def stop(self):
        self._stop.set()

    def send(self, data: bytes) -> bool:
        """Writes to the board (the fiber is duplex); False when the port is not open."""
        s = self._ser
        if s is None or not self.connected:
            return False
        try:
            s.write(data)
            return True
        except Exception as e:
            self.error = str(e)
            return False

    def set_output(self, n: int, on: bool, tries: int = 5, wait_s: float = 0.3) -> bool:
        """Sends «OUT<n>,<0|1>» and sends it again (up to «tries» times, every wait_s) until the board confirms it
        in CH21/CH22: on the fiber a disturbed byte makes the board drop the whole line. False = port not open."""
        if not self.send(out_command(n, on)):
            return False
        want = 1.0 if on else 0.0
        t0 = time.time()

        def retry():
            for _ in range(tries - 1):
                self._stop.wait(wait_s)
                with self._lock:
                    x = self.latest.get(OUT_STATE_CH + int(n))
                if self._stop.is_set() or (x and x[0] > t0 and x[1] == want):
                    return
                self.send(out_command(n, on))
        threading.Thread(target=retry, daemon=True, name=f"nanoham-out{n}").start()
        return True

    def wifi(self, max_age_s: float = 12.0) -> dict | None:
        """The board's last Wi-Fi state (from «#WIFI,…», sent every 5 s), None if nothing recent."""
        with self._lock:
            x = self.info.get("WIFI")
        if not x or time.time() - x[0] > max_age_s:
            return None
        return wifi_status(x[1])

    def board_id(self, max_age_s: float = 12.0) -> dict | None:
        with self._lock:
            x = self.info.get("ID")
        if not x or time.time() - x[0] > max_age_s:
            return None
        return board_id(x[1])

    # --- NanoHam 2.0 (and 1.1 with the 0.7 firmware)
    def _info(self, key: str, max_age_s: float) -> str | None:
        with self._lock:
            x = self.info.get(key)
        return x[1] if x and time.time() - x[0] <= max_age_s else None

    def hw(self, max_age_s: float = 12.0) -> dict | None:
        """Board type and firmware from «#HW»; None = nothing recent, or a firmware older than 0.7."""
        ln = self._info("HW", max_age_s)
        return hw_status(ln) if ln else None

    def ina(self, max_age_s: float = 12.0) -> int:
        """Current sensor that the board reads for CH10 / CH14: 219, 260, or 0 = none (or not known)."""
        ln = self._info("INA", max_age_s) or ""
        v = ln.partition(",")[2]
        return int(v) if v in ("219", "260") else 0

    def dac(self, which: str, max_age_s: float = 12.0) -> DacSet | None:
        """How the board is driving DAC «A» or «B» now."""
        ln = self._info(f"DAC{which}", max_age_s)
        return DacSet.parse(ln) if ln else None

    def calibration(self, cal_id: str) -> dict | None:
        ln = self._info(f"CAL{cal_id}", 1e9)
        return cal_line(ln) if ln else None

    def raw_mean(self, cal_id: str, seconds: float = 2.0) -> tuple[float, float] | None:
        """(mean, max - min) of the raw values of the last seconds; None until they cover that time."""
        cal_id = str(cal_ch(cal_id))                         # the board marks them with the channel
        now = time.time()
        with self._lock:
            pts = [(t, v) for t, i, v in self.raws if i == cal_id and now - t <= seconds]
        if len(pts) < 5 or pts[-1][0] - pts[0][0] < seconds * 0.75:
            return None
        vs = [v for _, v in pts]
        return sum(vs) / len(vs), max(vs) - min(vs)

    def request(self, body: str, key: str, ok, tries: int = 5, wait_s: float = 0.5) -> bool:
        """Sends a command with its checksum until the board answers «#<key>,…» with what was asked (ok(line) true).
        Blocking: call it from a thread. False = port closed, no answer, or refused."""
        for _ in range(tries):
            t0 = time.time()
            if not self.send(with_checksum(body)):
                return False
            while time.time() < t0 + wait_s and not self._stop.is_set():
                with self._lock:
                    x = self.info.get(key)
                if x and x[0] > t0 and ok(x[1]):
                    return True
                time.sleep(0.02)
        return False

    def set_hw(self, hw: str) -> bool:
        return self.request(f"HW,{HW_CODE[hw]}", "HW", lambda l: (hw_status(l) or {}).get("hw") == hw)

    def set_input_level(self, n: int, level: str) -> bool:
        return self.request(f"INPOL,{n},{level}", "HW", lambda l: (hw_status(l) or {}).get(f"in{n}") == level)

    def set_a0(self, kind: str) -> bool:
        return self.request(f"A0,{kind}", "HW", lambda l: (hw_status(l) or {}).get("a0") == kind)

    def set_dac(self, which: str, d: DacSet) -> bool:
        return self.request(f"DAC{which},{d.body()}", f"DAC{which}",
                            lambda l: (x := DacSet.parse(l)) is not None and x.body() == d.body())

    def set_calibration(self, cal_id: str, gain: float, offset: float, date: str) -> bool:
        return self.request(f"CALSET,{cal_id},{gain:.6f},{offset:.6f},{date}", f"CAL{cal_id}",
                            lambda l: l == f"#CAL{cal_id},{gain:.6f},{offset:.6f},{date}")

    def set_label(self, label: str, tries: int = 5, wait_s: float = 0.4) -> bool:
        """Writes the board's name into it («LABEL,<text>») and waits for its «#ID» answer."""
        if not label_ok(label):
            return False
        for _ in range(tries):
            t0 = time.time()
            if not self.send(f"LABEL,{label}\n".encode("utf-8")):
                return False
            end = t0 + wait_s
            while time.time() < end:
                with self._lock:
                    x = self.info.get("ID")
                if x and x[0] > t0 and (board_id(x[1]) or {}).get("label") == label:
                    return True
                time.sleep(0.02)
        return False

    def scan_wifi(self, timeout_s: float = 15.0) -> list[dict] | None:
        """Asks the board for the Wi-Fi networks it sees («WIFISCAN») and waits for the list (blocking: call it
        from a thread). Strongest first, one entry per name. None = no answer (port closed, old firmware, or the
        search failed on the board)."""
        t0 = time.time()
        if not self.send(b"WIFISCAN\n"):
            return None
        resent = False
        while time.time() - t0 < timeout_s and not self._stop.is_set():
            with self._lock:
                end, nets = self._scan_end, list(self._scan)
            if end and end[0] >= t0:
                if end[1] < 0:
                    return None
                best: dict[str, dict] = {}
                for n in nets:
                    if n["ssid"] not in best or n["rssi"] > best[n["ssid"]]["rssi"]:
                        best[n["ssid"]] = n
                return sorted(best.values(), key=lambda n: -n["rssi"])
            if not resent and time.time() - t0 > 7.0:                  # the command may have been lost on the fiber
                resent = True
                self.send(b"WIFISCAN\n")
            time.sleep(0.05)
        return None

    def configure_wifi(self, mode: str, ssid: str, password: str | None, name: str, tries: int = 5,
                       wait_s: float = 0.4) -> tuple[bool, str]:
        """Sends the Wi-Fi settings to the board and waits for its «#WIFI» answer after each one (blocking: call it
        from a thread). password None = leave the saved one. The mode goes last: switching to «WIFI» from the fiber
        silences the fiber, so nothing can be confirmed after it."""
        if mode not in WIFI_MODES:
            return False, "MODE"
        if mode != "FIBER":
            for key, val in (("SSID", ssid), ("NAME", name)):
                if not wifi_value_ok(key, val):
                    return False, key
            if password is not None and not wifi_value_ok("PASS", password):
                return False, "PASS"
            steps = ([("PASS", password)] if password is not None else []) + [("SSID", ssid), ("NAME", name),
                                                                              ("MODE", mode)]
        else:
            steps = [("MODE", mode)]                             # Wi-Fi off: network and name stay saved
        cur = self.wifi()                                    # what the board has already: not sent again
        if cur and mode != "FIBER" and password is None:
            steps = [(k, v) for k, v in steps if k == "MODE" or (k == "SSID" and cur["ssid"] != v)
                     or (k == "NAME" and cur["name"] != v)]
        over_tcp = self.port.upper().startswith(TCP_PREFIX)
        field_of = {"SSID": "ssid", "NAME": "name", "MODE": "mode"}
        for key, val in steps:
            ok = False
            for _ in range(tries):
                t0 = time.time()
                if not self.send(f"WIFI{key},{val}\n".encode("utf-8")):
                    return False, "PORT"
                end = t0 + wait_s
                while time.time() < end and not self._stop.is_set():
                    with self._lock:
                        x = self.info.get("WIFI")
                    st = wifi_status(x[1]) if x and x[0] > t0 else None
                    if st and (key == "PASS" or st[field_of[key]] == val):
                        ok = True
                        break
                    time.sleep(0.02)
                if ok:
                    break
            if not ok:
                if key == "MODE" and ((mode == "WIFI" and not over_tcp) or (mode == "FIBER" and over_tcp)):
                    return True, ""                                  # the link we use went silent: expected
                return False, key
        return True, ""

    # --- what the UI reads
    def raw(self, n: int, now: float | None = None, stale_s: float = STALE_S) -> float | None:
        now = time.time() if now is None else now
        with self._lock:
            x = self.latest.get(n)
        return None if x is None or now - x[0] > stale_s else x[1]

    def series(self, n: int, since_s: float, now: float | None = None) -> list[tuple[float, float]]:
        now = time.time() if now is None else now
        with self._lock:
            return [p for p in self.history.get(n, ()) if p[0] >= now - since_s]

    def lines_per_s(self, now: float | None = None) -> float:
        now = time.time() if now is None else now
        with self._lock:
            r = [t for t in self._rate if t >= now - 2.0]
        return len(r) / 2.0

    def status(self, now: float | None = None) -> str:
        """LINK / NO DATA / ERRORE (as the GIGA display: LINK when something arrived in the last second)."""
        if self.error and not self.connected:
            return "ERRORE"
        now = time.time() if now is None else now
        with self._lock:
            last = max((t for t, _ in self.latest.values()), default=0.0)
        return "LINK" if now - last <= STALE_S else "NO DATA"


_READERS: dict[str, Reader] = {}
_READERS_LOCK = threading.Lock()


def reader(port: str, baud: int = BAUD) -> Reader:
    """One Reader per port, kept across the app's reruns; a new baud rate restarts it."""
    with _READERS_LOCK:
        r = _READERS.get(port)
        if r and r.baud != int(baud):
            r.stop()
            r = None
        if r is None:
            r = _READERS[port] = Reader(port, baud)
        return r


def stop_reader(port: str):
    with _READERS_LOCK:
        r = _READERS.pop(port, None)
    if r:
        r.stop()


def active_ports() -> list[str]:
    with _READERS_LOCK:
        return list(_READERS)


class CsvLog:
    """One CSV per board per UTC day: time, then every enabled channel in shown units, plus the alarms."""

    def __init__(self, folder: str | os.PathLike):
        self.folder = Path(folder)
        self._last: dict[str, float] = {}
        self._lock = threading.Lock()

    def path(self, board: Board, when: datetime | None = None) -> Path:
        when = when or datetime.now(timezone.utc)
        safe = re.sub(r"[^\w.-]+", "_", board.name).strip("_") or "nanoham"
        return self.folder / f"nanoham_{safe}_{when:%Y%m%d}.csv"

    def write(self, board: Board, rd: Reader, every_s: float = 1.0, now: float | None = None) -> Path | None:
        """Adds a row if at least every_s seconds passed since the last one of this board."""
        now = time.time() if now is None else now
        with self._lock:
            if now - self._last.get(board.name, 0.0) < every_s:
                return None
            self._last[board.name] = now
        chans = [c for c in board.channels if c.enabled]
        when = datetime.fromtimestamp(now, timezone.utc)
        p = self.path(board, when)
        p.parent.mkdir(parents=True, exist_ok=True)
        new = not p.exists()
        vals, alarms = [], []
        for c in chans:
            r = rd.raw(c.n, now)
            v = None if r is None else c.value(r)
            vals.append("" if v is None else c.fmt(v))
            a = alarm_of(c, v)
            if a:
                alarms.append(f"{c.name}: {a}")
        with open(p, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f, delimiter=";")
            if new:
                w.writerow(["UTC"] + [f"{c.name} ({c.unit})" for c in chans] + ["Allarmi"])
            w.writerow([when.strftime("%Y-%m-%d %H:%M:%S")] + vals + [" | ".join(alarms)])
        return p


class Logger:
    """Writes the CSV in the background, also while the window is minimised or on another page."""

    def __init__(self):
        self.boards: list[Board] = []
        self.folder: str | None = None
        self.every_s = 1.0
        self.last_path: Path | None = None
        self.error: str | None = None
        self._log: CsvLog | None = None
        self._lock = threading.Lock()
        threading.Thread(target=self._run, daemon=True, name="nanoham-log").start()

    def configure(self, boards: list[Board], folder: str | None, every_s: float = 1.0):
        """folder None = logging off."""
        with self._lock:
            self.boards = [b for b in boards if b.enabled]
            if folder != self.folder:
                self._log = CsvLog(folder) if folder else None
            self.folder, self.every_s = folder, max(0.1, float(every_s))

    def _run(self):
        while True:
            with self._lock:
                log, boards, every = self._log, list(self.boards), self.every_s
            if log:
                for b in (x for x in boards if x.configured):
                    try:
                        p = log.write(b, reader(b.link, b.baud), every)
                        if p:
                            self.last_path, self.error = p, None
                    except Exception as e:                       # disk full, file open in Excel…
                        self.error = str(e)
            time.sleep(min(every, 0.5))


_LOGGER: Logger | None = None


def logger() -> Logger:
    global _LOGGER
    with _READERS_LOCK:
        if _LOGGER is None:
            _LOGGER = Logger()
        return _LOGGER
