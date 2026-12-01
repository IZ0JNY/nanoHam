# SPDX-License-Identifier: GPL-3.0-or-later
import csv
import os
import sys
import threading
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


def test_info_lines_not_bad_and_wifi_status():
    r = link.Reader("X", opener=lambda p, b: (_ for _ in ()).throw(OSError("no")))
    r.stop()
    assert not r.feed("#WIFI,BOTH,OK,192.168.1.77,-58,nanoham,casa, mia")
    assert r.lines_bad == 0
    w = r.wifi()
    assert w == {"mode": "BOTH", "state": "OK", "ip": "192.168.1.77", "rssi": "-58", "name": "nanoham",
                 "ssid": "casa, mia"}
    r.feed("garbage")
    assert r.lines_bad == 1


def test_board_wifi_link_and_roundtrip():
    b = link.Board(port="COM9")
    assert b.link == "COM9" and not b.wifi
    b.source, b.host = "wifi", "192.168.1.77"
    assert b.link == "TCP:192.168.1.77:4000" and b.configured and not b.demo
    b2 = link.Board.from_dict(b.to_dict())
    assert (b2.source, b2.host, b2.tcp_port) == ("wifi", "192.168.1.77", 4000)
    old = link.Board.from_dict({"port": "COM9"})                 # settings from 0.3.x: fiber
    assert old.source == "fiber" and old.link == "COM9"


def test_wifi_value_checks():
    assert link.wifi_value_ok("SSID", "casa")
    assert not link.wifi_value_ok("SSID", "")
    assert not link.wifi_value_ok("SSID", "x" * 33)
    assert link.wifi_value_ok("PASS", "")
    assert not link.wifi_value_ok("NAME", "nano ham")
    assert link.wifi_value_ok("NAME", "nanoham-10g")
    assert not link.wifi_value_ok("MODE", "ALL")


def test_configure_wifi_on_demo():
    r = link.Reader("DEMO")
    try:
        t0 = time.time()
        while not r.connected and time.time() - t0 < 3:
            time.sleep(0.05)
        ok, what = r.configure_wifi("BOTH", "casa", "segreta", "nanoham-10g")
        assert ok, what
        t0 = time.time()
        while time.time() - t0 < 2:
            w = r.wifi()
            if w and w["ssid"] == "casa":
                break
            time.sleep(0.05)
        assert w["mode"] == "BOTH" and w["state"] == "OK" and w["name"] == "nanoham-10g"
        assert r.configure_wifi("BOTH", "casa", None, "bad name") == (False, "NAME")
    finally:
        r.stop()


def test_reader_over_tcp():
    """A fake NanoHam on a local TCP port: lines in, OUT commands out."""
    import socket
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    port = srv.getsockname()[1]
    got = []

    def board():
        c, _ = srv.accept()
        c.settimeout(2)
        c.sendall(b"CH1,7.010\n#WIFI,BOTH,OK,127.0.0.1,-50,nanoham,casa\nCH2,12.0")
        time.sleep(0.1)
        c.sendall(b"00\n")
        try:
            got.append(c.recv(64))
        except OSError:
            pass
        c.sendall(b"CH21,1.000\n")
        time.sleep(0.5)
        c.close()

    th = threading.Thread(target=board, daemon=True)
    th.start()
    b = link.Board(source="wifi", host="127.0.0.1", tcp_port=port)
    r = link.Reader(b.link)
    try:
        t0 = time.time()
        while r.raw(2) is None and time.time() - t0 < 3:
            time.sleep(0.02)
        assert r.raw(1) == 7.01 and r.raw(2) == 12.0
        assert r.wifi()["ip"] == "127.0.0.1"
        assert r.set_output(1, True)
        th.join(3)
        assert got and got[0].startswith(b"OUT1,1\n")
    finally:
        r.stop()
        srv.close()


def test_settings_moved_from_old_name(tmp_path, monkeypatch):
    monkeypatch.setenv("NANOHAM_PC_HOME", str(tmp_path))
    old = tmp_path / "NanoHamPC"
    old.mkdir()
    (old / "settings.json").write_text('{"board": {"name": "Vecchia", "port": "COM9"}}', encoding="utf-8")
    d = settings.load()
    assert d["board"].name == "Vecchia" and (tmp_path / "nanoHamConsole" / "settings.json").exists()


def test_board_id_and_label_on_demo():
    assert link.board_id("#ID,3C84279A1B2C,10GHz") == {"chip": "3C84279A1B2C", "label": "10GHz"}
    assert link.board_id("#ID,3C84279A1B2C") == {"chip": "3C84279A1B2C", "label": ""}
    assert link.label_ok("Pippo 47 GHz") and not link.label_ok("a,b") and not link.label_ok("x" * 25)
    r = link.Reader("DEMO")
    try:
        t0 = time.time()
        while not r.connected and time.time() - t0 < 3:
            time.sleep(0.05)
        assert r.set_label("10GHz")
        assert r.board_id()["label"] == "10GHz" and r.board_id()["chip"]
        ok, what = r.configure_wifi("FIBER", "", None, "")
        assert ok, what
        assert r.wifi()["mode"] == "FIBER"
    finally:
        r.stop()


def test_board_mode_migration():
    assert link.Board.from_dict({"source": "wifi"}).mode == "WIFI"
    assert link.Board.from_dict({"port": "COM9"}).mode == "FIBER"
    b = link.Board.from_dict({"mode": "BOTH", "wifi_ssid": "casa", "wifi_name": "nh10"})
    assert (b.mode, b.wifi_ssid, b.wifi_name, b.source) == ("BOTH", "casa", "nh10", "fiber")


def test_guess_fiber_port():
    ports = [("COM3", "Intel(R) Active Management", None), ("COM7", "Nano ESP32", 0x2341),
             ("COM9", "USB Serial Port", 0x0403)]
    assert link.guess_fiber_port(ports) == "COM9"
    assert link.guess_fiber_port([("COM7", "USB Serial Device", 0x303A)]) == ""
    assert link.guess_fiber_port([("COM5", "USB Serial Port (FTDI)", None)]) == "COM5"


def test_alarm_arm_quiet_at_start():
    a = link.AlarmArm(grace_s=5)
    assert not a.update("NO PORTA", 0)
    assert not a.update("NO DATA", 1)
    assert not a.update("LINK", 2)
    assert not a.update("NO DATA", 4)        # link dropped before steady: start again
    assert not a.update("LINK", 5)
    assert not a.update("LINK", 9.9)
    assert a.update("LINK", 10)
    assert a.update("NO DATA", 11)           # once armed, a lost link is an alarm
    a.reset()
    assert not a.update("LINK", 12)


def test_wifi_scan_demo():
    rd = link.Reader("DEMO")
    try:
        t0 = time.time()
        while rd.status() != "LINK" and time.time() - t0 < 5:
            time.sleep(0.05)
        nets = rd.scan_wifi(timeout_s=5)
        assert nets and nets[0]["ssid"] == "Casa-IZ0JNY" and nets[0]["rssi"] == -48
        assert [n["rssi"] for n in nets] == sorted((n["rssi"] for n in nets), reverse=True)
        assert any(not n["secure"] for n in nets)
    finally:
        rd.stop()


def test_wifi_scan_lines():
    rd = link.Reader("NONE", opener=lambda p, b: (_ for _ in ()).throw(OSError("x")))
    try:
        for l in ("#SCAN,3", "#NET,-70,1,a,b", "#NET,-50,0,c", "#NET,-60,1,a,b", "#SCANEND,3"):
            rd.feed(l)
        assert [n["ssid"] for n in rd._scan] == ["a,b", "c", "a,b"]
        assert rd._scan_end[1] == 3
        assert link.signal_bars(-48) == 4 and link.signal_bars(-90) == 0
    finally:
        rd.stop()


def test_graph_type_saved_and_bins():
    from nanoham_pc import settings
    g = settings._graphs([{"title": "V", "series": [2], "height": 200, "type": "bars"},
                          {"title": "x", "series": [1], "type": "pie"}])
    assert g[0]["type"] == "bars" and "type" not in g[1]
    from nanoham_pc.gui import bins_of, tint
    b = bins_of([(0.5, 1.0), (0.6, 3.0), (9.5, 5.0)], 0, 10, n=10)
    assert b[0] == 2.0 and b[9] == 5.0 and b[5] is None
    assert tint("#000000", 0.5) == "#7f7f7f"


def test_analysis_csv(tmp_path):
    from nanoham_pc import analysis
    rows = ["UTC;V Helix (kV);T heatsink (°C);PTT (In 1) ();Allarmi"]
    for k in range(0, 3600, 5):
        tx = 600 <= k < 1200
        rows.append(f"2026-11-30 10:{k // 60:02d}:{k % 60:02d};7.000;{40 if tx else 30};{'TX' if tx else 'RX'};"
                    + ("T heatsink: > 35" if tx else "") if k < 3600 else "")
    rows = [r for r in rows if not r.startswith("2026-11-30 10:6")]
    (tmp_path / "a.csv").write_text("\n".join(rows[:400]), encoding="utf-8")
    (tmp_path / "b.csv").write_text("\n".join([rows[0]] + rows[300:]), encoding="utf-8")   # overlapping days
    d = analysis.load_csv([tmp_path / "a.csv", tmp_path / "b.csv"])
    r = analysis.analyze(d)
    assert r["rows"] == len(rows) - 1                      # duplicates counted once
    p = r["ptt"]
    assert p and p["count"] == 1 and abs(p["mean_on"] - 595) < 6
    t = next(c for c in p["channels"] if c["name"] == "T heatsink")
    assert t["tx_mean"] == 40 and t["rx_mean"] == 30
    assert "T heatsink: > 35" in r["alarms"]
    txt = analysis.summary(r)
    assert "TRASMISSIONE" in txt and "1 trasmissioni" in txt


def test_link_label_both():
    from nanoham_pc.gui import link_label
    ok = {"mode": "BOTH", "state": "OK", "ip": "1.2.3.4", "rssi": "-60", "name": "n", "ssid": "s"}
    assert link_label(False, ok) == "LINK OPTICAL + Wi-Fi"
    assert link_label(False, dict(ok, state="CONNECTING")) == "LINK OPTICAL"
    assert link_label(False, dict(ok, mode="FIBER", state="OFF")) == "LINK OPTICAL"
    assert link_label(False, None) == "LINK OPTICAL"
    assert link_label(True, ok) == "LINK Wi-Fi"
