# SPDX-License-Identifier: GPL-3.0-or-later
import csv
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nanoham_pc import link, settings  # noqa: E402


def test_parse_line():
    assert link.parse_line(b"CH1,7.532\n") == (1, 7.532)
    assert link.parse_line("CH4,0.000\r\n") == (4, 0.0)
    assert link.parse_line("CH12,-1.5") == (12, -1.5)
    for bad in ("", "CH1", "CH,1.0", "CH1;2.0", "Modulo 0x48 trovato", "CH1=7.5", "CH1,abc", "CH1,nan"):
        assert link.parse_line(bad) is None


class _Quiet:
    def readline(self):
        time.sleep(0.05)
        return b""

    def close(self):
        pass


def _rd():
    return link.Reader("TEST", opener=lambda p, b: _Quiet())


def test_port_error_status():
    r = link.Reader("COM_NONE", opener=lambda p, b: (_ for _ in ()).throw(OSError("no port")))
    time.sleep(0.1)
    r.stop()
    assert r.status() == "ERRORE" and "no port" in r.error


def test_reader_latest_and_stale():
    r = _rd()
    r.stop()
    t = 1000.0
    assert r.feed("CH1,5.000", t)
    assert not r.feed("garbage", t)
    assert r.raw(1, t + 0.5) == 5.0
    assert r.raw(1, t + 1.5) is None                  # no data for > 1 s → NO DATA
    assert r.lines_ok == 1 and r.lines_bad == 1
    assert r.status(t + 0.5) == "LINK"


def test_scale_and_alarms():
    c = link.Channel(2, "V Master", "V", scale=10.0, offset=0.5, decimals=2, alarm_min=10, alarm_max=30)
    assert c.value(1.2) == 12.5
    assert link.alarm_of(c, 12.5) is None
    assert "> 30.00" in link.alarm_of(c, 31)
    assert "< 10.00" in link.alarm_of(c, 9)
    assert link.alarm_of(c, None) == "NO DATA"
    c.alarm_nodata = False
    assert link.alarm_of(c, None) is None


def test_logic_channel():
    c = link.Channel(7, "PTT", kind="logic", on_text="TX", off_text="RX", alarm_state="ON")
    assert c.value(0.9) == 1.0 and c.value(0.1) == 0.0
    assert c.fmt(1.0) == "TX" and c.fmt(0.0) == "RX"
    assert link.alarm_of(c, 1.0) == "TX"
    assert link.alarm_of(c, 0.0) is None
    c.alarm_state = ""
    assert link.alarm_of(c, 1.0) is None


def test_board_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("NANOHAM_PC_HOME", str(tmp_path))
    d = settings.load()
    assert d["board"].port == "" and "graphs" not in d
    assert [c.name for c in d["board"].channels][:4] == ["V Helix", "V Master", "V Slave", "V Aux"]
    d["board"].channels[1].alarm_max = 15.0
    d["board"].channels[1].name = "Tensione rete"
    d["board"].outputs[0].name = "Relè TX"
    d["board"].port = "COM9"
    d["graphs"] = [{"title": "V", "series": [2, 3], "height": 300}]
    settings.save(d)
    e = settings.load()
    assert e["board"].port == "COM9"
    assert e["board"].channels[1].alarm_max == 15.0 and e["board"].channels[1].name == "Tensione rete"
    assert e["board"].outputs[0].name == "Relè TX"
    assert e["graphs"] == [{"title": "V", "series": [2, 3], "height": 300}]


def test_old_settings_with_boards(tmp_path, monkeypatch):
    """0.1.0 saved a list of boards and graph series as «board|n»: the first board becomes the NanoHam."""
    monkeypatch.setenv("NANOHAM_PC_HOME", str(tmp_path))
    old = {"boards": [link.Board(name="10 GHz", port="COM5").to_dict(), link.Board(name="24 GHz").to_dict()],
           "graphs": [{"title": "kV", "series": ["10 GHz|1", "24 GHz|1", "10 GHz|2"], "height": 320}]}
    (settings.config_dir() / "settings.json").write_text(__import__("json").dumps(old), encoding="utf-8")
    e = settings.load()
    assert e["board"].name == "10 GHz" and e["board"].port == "COM5" and "boards" not in e
    assert e["graphs"][0]["series"] == [1, 2]


def test_outputs_command_and_demo():
    assert link.out_command(1, True) == b"OUT1,1\n"
    assert link.out_command(2, False) == b"OUT2,0\n"
    r = link.Reader(link.DEMO_PORT + "7")
    time.sleep(0.3)
    assert r.raw(21) == 0.0 and r.raw(22) == 0.0
    assert r.set_output(2, True)
    time.sleep(0.4)
    assert r.raw(22) == 1.0 and r.raw(21) == 0.0
    r.stop()


def test_output_retried_until_confirmed():
    sent = []

    class Lossy:
        """Drops the first two commands, as a disturbed fiber would."""
        def readline(self):
            time.sleep(0.05)
            return b""

        def write(self, d):
            sent.append(d)
            if len(sent) >= 3:
                r.feed(f"CH21,1.000")
            return len(d)

        def close(self):
            pass

    r = link.Reader("X", opener=lambda p, b: Lossy())
    time.sleep(0.1)
    assert r.set_output(1, True, tries=5, wait_s=0.1)
    time.sleep(0.8)
    r.stop()
    assert sent == [b"OUT1,1\n"] * 3


def test_send_without_port():
    r = link.Reader("COM_DOES_NOT_EXIST_99")
    time.sleep(0.2)
    assert not r.set_output(1, True)
    r.stop()


def test_csv_log(tmp_path):
    r = _rd()
    r.stop()
    now = time.time()
    r.feed("CH1,7.000", now)
    r.feed("CH2,25.000", now)
    b = link.Board(name="10 GHz")
    b.channels[1].alarm_max = 24.0
    log = link.CsvLog(tmp_path)
    p = log.write(b, r, 1.0, now)
    assert log.write(b, r, 1.0, now + 0.2) is None          # too soon
    rows = list(csv.reader(open(p, encoding="utf-8"), delimiter=";"))
    assert rows[0][:3] == ["UTC", "V Helix (kV)", "V Master (V)"]
    assert rows[1][1:3] == ["7.000", "25.000"]
    assert "V Master" in rows[1][-1] and "V Slave: NO DATA" in rows[1][-1]


def test_demo_reader():
    r = link.Reader(link.DEMO_PORT)
    time.sleep(0.5)
    r.stop()
    assert r.status() == "LINK"
    assert 6.5 < r.raw(1) < 7.5
    assert r.raw(8) == 0.0
    assert r.raw(10) is not None and r.raw(14) is not None


def test_gui_helpers():
    import pytest
    gui = pytest.importorskip("nanoham_pc.gui")              # needs tkinter
    c = link.Channel(2, "V Master", "V")
    assert gui.set_cell(c, "alarm_max", "15,5") is None and c.alarm_max == 15.5
    assert gui.set_cell(c, "alarm_max", "") is None and c.alarm_max is None
    assert gui.set_cell(c, "scale", "abc") is not None and c.scale == 1.0
    assert gui.set_cell(c, "decimals", "1") is None and c.decimals == 1
    assert gui.set_cell(c, "enabled", "no") is None and c.enabled is False
    assert gui.set_cell(c, "kind", "boh") is not None
    assert gui.cell_text(c, "enabled") == "no" and gui.cell_text(c, "alarm_min") == ""
    g = gui.default_graphs(link.Board())
    assert [x["title"] for x in g] == ["kV", "V", "°C", "stati", "A"]
    assert gui.nice_range(5, 5)[0] < 5 < gui.nice_range(5, 5)[1]
    lo, hi = gui.nice_range(0, 0)
    assert lo == 0 and hi > 0                                  # steady 0 V: no negative axis
    lo, hi = gui.nice_range(2.995, 3.005, 0.02)
    assert hi - lo >= 0.02
    labels = [gui.tick_fmt(lo, hi).format(lo + (hi - lo) * k / 4) for k in range(5)]
    assert len(set(labels)) == 5                               # no more «3, 3, 3, 3, 3»
