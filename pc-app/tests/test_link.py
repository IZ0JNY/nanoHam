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


# ---------------------------------------------------------------- NanoHam 2.0
def _demo():
    r = link.Reader("DEMO")
    t0 = time.time()
    while r.status() != "LINK" and time.time() - t0 < 5:
        time.sleep(0.02)
    return r


def _wait(cond, s=2.0):
    t0 = time.time()
    while not cond() and time.time() - t0 < s:
        time.sleep(0.02)
    return cond()


def test_old_settings_are_a_1_1():
    b = link.Board.from_dict({"port": "COM9", "outputs": [{"n": 1, "name": "PA"}, {"n": 2, "name": "Fan"}]})
    assert b.hw == "1.1" and [o.name for o in b.active_outputs] == ["PA", "Fan"]
    assert b.channel(25) is None
    b.set_hw("2.0")
    assert [o.n for o in b.active_outputs] == [1, 2, 3, 4] and b.channel(25).enabled and b.channel(26).enabled
    b.channel(25).name = "Drive"
    b.set_hw("1.1")
    assert not b.channel(25).enabled and len(b.active_outputs) == 2
    b = link.Board.from_dict(b.to_dict())
    b.set_hw("2.0")
    assert b.channel(25).name == "Drive" and b.channel(25).enabled


def test_checksum_and_status_lines():
    assert link.with_checksum("HW,20") == b"HW,20*31\n"
    assert link.hw_status("#HW,20,0.7.0,1,L,H,A") == {"hw": "2.0", "fw": "0.7.0", "dac": True, "in1": "L", "in2": "H",
                                                       "a0": "A"}
    assert link.hw_status("#HW,33,x,1,L,H,A") is None
    d = link.DacSet.parse("#DACB,THR,2,13.000,1.000,0.000,4.500")
    assert d == link.DacSet("THR", 0.0, 2, (13.0, 1.0, 0.0, 4.5)) and d.body() == "THR,2,13.000,1.000,0.000,4.500"
    assert link.DacSet.parse("#DACA,PROP,1,2") is None
    assert link.DacSet("MAN", 5.1).error() and link.DacSet("PROP", p=(3, 3, 0, 5)).error()
    assert link.DacSet("THR", p=(3, -1, 0, 5)).error() and link.DacSet("MAN", 5.0).error() is None
    assert link.cal_line("#CAL2,1.012000,-0.010000,20261225") == {"id": "2", "gain": 1.012, "offset": -0.01,
                                                                 "date": "25/12/2026"}


def test_board_2_0_on_demo():
    r = _demo()
    try:
        assert _wait(lambda: r.hw() is not None) and r.hw()["hw"] == "1.1"
        assert not r.set_dac("A", link.DacSet("MAN", 1.0)) and r.raw(23) is None      # a 1.1 has no DAC, no relays
        assert r.set_hw("2.0") and r.hw()["in1"] == "L"
        assert r.set_dac("A", link.DacSet("MAN", 2.5)) and _wait(lambda: r.raw(25) == 2.5)
        assert r.set_dac("B", link.DacSet("PROP", 0.0, 2, (0.0, 24.0, 0.0, 5.0)))
        assert _wait(lambda: (r.raw(26) or 0) > 1) and abs(r.raw(26) - r.raw(2) / 24 * 5) < 0.05
        assert r.set_output(4, True) and _wait(lambda: r.raw(24) == 1.0)
        assert r.set_input_level(1, "H") and r.hw()["in1"] == "H"
        assert r.set_hw("1.1") and _wait(lambda: r.raw(25) is None)
    finally:
        r.stop()


def test_calibration_fit_and_demo():
    g, o = link.fit_line([(1.0, 1.12), (6.0, 6.17), (11.0, 11.22)])
    assert abs(g - 1.01) < 1e-9 and abs(o - 0.11) < 1e-9
    assert link.cal_check([(1.0, 1.0)], 24) and link.cal_check([(1.0, 1.0), (1.5, 1.5)], 24)
    assert link.cal_check([(1.0, 1.0), (12.0, 500.0)], 24) and link.cal_check([(1.0, 1.0), (12.0, 12.1)], 24) is None
    r = _demo()
    try:
        r.send(link.with_checksum("CALRAW,3"))
        assert _wait(lambda: r.raw_mean("3", 1.0) is not None, 4)
        assert abs(r.raw_mean("3", 1.0)[0] - 12) < 0.2
        assert r.set_calibration("3", 1.1, 0.05, "20261225") and r.calibration("3")["gain"] == 1.1
        assert _wait(lambda: r.raw(3) > 13)
    finally:
        r.stop()


def test_sensor_calibration_on_demo():
    assert link.sensor_fit("5", []) == "serve almeno un punto"
    assert link.sensor_fit("5", [(27.0, 25.0)]) == (1.0, -2.0)                 # one point: offset only
    g, o = link.sensor_fit("C", [(5.0, 5.5)], gain=1.2)                         # …and the saved gain stays
    assert g == 1.2 and abs(g * 5.0 + o - 5.5) < 1e-9
    g, o = link.sensor_fit("C", [(-0.4, 0.0), (4.6, 5.5)])                      # zero below 0 A counts too
    assert abs(g - 1.1) < 1e-9 and abs(o - 0.44) < 1e-9
    assert "vicini" in link.sensor_fit("6", [(25.0, 24.0), (30.0, 29.0)])
    assert "impossibili" in link.sensor_fit("6", [(25.0, 60.0)])
    assert link.fw_ok("0.7.1", "0.7.1") and link.fw_ok("0.10.0", "0.7.1") and link.fw_ok("DEMO", "0.7.1")
    assert not link.fw_ok("0.7.0", "0.7.1")
    r = _demo()
    try:
        for i, ch in (("5", 5), ("C", 9)):
            r.send(link.with_checksum(f"CALRAW,{ch}"))
            assert _wait(lambda: r.raw_mean(i, 1.0) is not None, 4)
            raw = r.raw_mean(i, 1.0)[0]
            assert r.set_calibration(i, 1.0, 2.0, "20261225")
            assert _wait(lambda: r.raw(ch) > raw + 1.5)
        assert r.set_a0("V") and _wait(lambda: abs(r.raw(9) - 2.5) < 0.1)       # volts: the amps calibration stays out
    finally:
        r.stop()


def test_dac_units_shown_and_board():
    import pytest
    gui = pytest.importorskip("nanoham_pc.gui")
    c = link.Channel(5, "T", "°F", scale=1.8, offset=32.0)
    d = link.DacSet("THR", 0.0, 5, (140.0, 9.0, 0.0, 5.0))
    b = gui.dac_to_board(d, c)
    assert [round(x, 6) for x in b.p] == [60.0, 5.0, 0.0, 5.0]            # 140 °F = 60 °C, 9 °F of hysteresis = 5 °C
    assert [round(x, 6) for x in gui.dac_to_shown(b, c).p] == [140.0, 9.0, 0.0, 5.0]
    c.scale = 0.0
    with pytest.raises(ValueError):
        gui.dac_to_board(d, c)


def test_all_texts_have_english():
    import ast
    from pathlib import Path
    from nanoham_pc import i18n
    src = (Path(link.__file__).parent / "gui.py").read_text(encoding="utf-8")
    missing = [n.args[0].value for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
               and getattr(n.func, "id", "") == "T" and n.args and isinstance(n.args[0], ast.Constant)
               and n.args[0].value not in i18n.EN and n.args[0].value != "Wi-Fi"]
    assert not missing


def test_starting_names_follow_the_board_only_if_untouched():
    b = link.Board()
    b.set_hw("2.0")
    assert [(c.name, c.unit) for c in b.channels][:4] == [("ADC 1", "V"), ("READ2", "V"), ("READ3", "V"), ("READ4", "V")]
    assert (b.channel(7).name, b.channel(7).fmt(1), b.channel(7).fmt(0)) == ("In 1", "ON", "OFF")
    b.set_hw("1.1")
    assert b.channels[:14] == link.nanoham_channels()
    b.channel(1).scale = 2.0                                  # changed by the user, even if not in the name
    b.channel(2).name = "Alimentatore"
    b.set_hw("2.0")
    assert [c.name for c in b.channels][:4] == ["V Helix", "Alimentatore", "READ3", "READ4"] and b.channel(1).unit == "kV"
    d = b.to_dict()                                           # names already saved on a 2.0 stay
    d["channels"][2]["name"] = "V Slave"
    c = link.Board.from_dict(d)
    c.set_hw("2.0")
    assert c.channel(3).name == "V Slave" and link.Board.from_dict({"hw": "2.0"}).channel(1).name == "ADC 1"


def test_current_sensor_names_follow_the_chip():
    b = link.Board()
    assert not b.set_ina(0) and not b.set_ina(219)
    assert b.set_ina(260) and not b.set_ina(260)
    assert [(b.channel(n).name, b.channel(n).full_scale) for n in (10, 14)] == [("I INA260", 15.0), ("V INA260", 36.0)]
    b.set_hw("2.0")
    assert b.channel(10).name == "I INA260"
    b.channel(10).alarm_max = 12.0                             # changed by the user: it stays
    assert b.set_ina(219) and b.channel(10).name == "I INA260" and b.channel(14).name == "V INA219"
    r = _demo()
    try:
        assert _wait(lambda: r.ina() == 219)
        r.feed("#INA,260")
        assert r.ina() == 260
        r.feed("#INA,0")
        assert r.ina() == 0
    finally:
        r.stop()
