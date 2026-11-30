# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""NanoHam PC: one NanoHam's measurements on the PC, over the optical fiber, with the look of EMELab's nanoHam tab
(Streamlit). Run with  streamlit run nanoham_main.py  (or  python -m nanoham_pc.desktop  for its own window).

No setups and no bands: one generic NanoHam, every channel chosen by the user (number, name, unit, scale, thresholds).
Pages: 🔴 Misure (link state, one tile per channel), 📈 Grafici, ⚙️ Configurazione, 📒 Log (CSV)."""
from __future__ import annotations

import html
import time
from datetime import datetime, timezone

import streamlit as st

import nanoham_pc
from nanoham_pc import link, settings

S = st.session_state
CFG: dict = {}                    # settings, one copy for the whole program (all windows see the same)
OK, WARN, BAD, OFF = "#2f9e44", "#f08c00", "#e03131", "#868e96"
DEMO_COLOR = "#e8590c"            # as in EMELab: values that are not real measurements
GRAPH_MIN = [1, 5, 15, 30, 60]
BAUDS = [115200, 57600, 38400, 19200, 9600]
PER_ROW = [2, 3, 4, 5, 6, 8]
LINK_COLOR = {"LINK": OK, "NO DATA": WARN, "ERRORE": BAD, "NO PORTA": OFF, "SPENTA": OFF}
LINK_TEXT = {"LINK": "dati in arrivo dalla fibra",
             "NO DATA": "porta aperta ma nessun dato da più di 1 s: controlla fibra, moduli TEL0153 e NanoHam",
             "ERRORE": "porta COM non aperta",
             "NO PORTA": "scegli la porta COM in ⚙️ Configurazione",
             "SPENTA": "lettura spenta in ⚙️ Configurazione"}


def _frag(run_every):
    f = getattr(st, "fragment", None)
    return f(run_every=run_every) if f else (lambda fn: fn)


def _board() -> link.Board:
    return CFG["board"]


def _rd():
    b = _board()
    return link.reader(b.port, b.baud) if b.enabled and b.configured else None


def _save():
    try:
        settings.save(CFG)
    except Exception as e:
        st.warning(f"Impostazioni non salvate: {e}")
    _apply()


def _apply():
    """A reader for the NanoHam when it is on and has a port, none otherwise; the CSV log follows the settings."""
    b = _board()
    want = {b.port} if b.enabled and b.configured else set()
    for p in link.active_ports():
        if p not in want:
            link.stop_reader(p)
    if want:
        link.reader(b.port, b.baud)
    link.logger().configure([b], CFG["log_dir"] if CFG["log_on"] else None, CFG["log_every_s"])


def default_graphs(b: link.Board) -> list[dict]:
    """One graph per unit (kV, V, °C, states…) with the active channels."""
    groups: dict[str, list] = {}
    for c in b.channels:
        if c.enabled:
            groups.setdefault("stati" if c.logic else (c.unit or "valore"), []).append(c.n)
    return [{"title": u, "series": ser, "height": 240 if u == "stati" else 300} for u, ser in groups.items()]


# ---------------------------------------------------------------- sidebar
def _sidebar():
    b = _board()
    with st.sidebar:
        st.title("📟 NanoHam PC")
        st.subheader("Misure in fibra ottica")
        st.caption("Software progettato da Ivan IZ0JNY")
        st.divider()
        stt = link.link_state(b, _rd())
        st.markdown(f"<span style='color:{LINK_COLOR.get(stt, BAD)}'>●</span> **{html.escape(b.name)}** · "
                    f"{html.escape(b.port or '—')} · {stt}", unsafe_allow_html=True)
        st.divider()
        st.caption(f"Versione {nanoham_pc.__version__} · © Ivan De Cesaris IZ0JNY · orari in UTC")


# ---------------------------------------------------------------- 🔴 Misure
def link_box(b: link.Board, rd, now: float) -> str:
    stt = link.link_state(b, rd, now)
    color = LINK_COLOR.get(stt, BAD)
    info = LINK_TEXT.get(stt, "")
    if rd is not None and stt == "ERRORE" and rd.error:
        info += f": {rd.error} · riprovo ogni 2 s"
    elif rd is not None and stt == "LINK":
        info = f"{rd.lines_per_s(now):.0f} righe/s · {rd.lines_ok} ok · {rd.lines_bad} scartate"
    demo = (f"<div style='color:{DEMO_COLOR};font-size:0.8rem;font-weight:600'>⚠️ DEMO: dati simulati, "
            f"non sono misure vere</div>") if b.demo and b.enabled else ""
    port = html.escape(b.port or "—") + (f" · {b.baud} baud" if b.configured else "")
    return (f"<div style='border:2px solid {color};border-left:8px solid {color};border-radius:10px;"
            f"padding:8px 12px;margin-bottom:8px'>"
            f"<div style='font-size:1.15rem;font-weight:700'>{html.escape(b.name)} "
            f"<span style='color:{color};font-size:1rem'>● {html.escape(stt)}</span></div>"
            f"<div style='font-size:0.8rem;opacity:.75'>Fibra ottica · {port}</div>"
            f"<div style='font-size:0.8rem;opacity:.85'>{html.escape(info)}</div>{demo}</div>")


def tile(c: link.Channel, v, alarm, demo: bool) -> str:
    color = OFF if v is None else (BAD if alarm else (DEMO_COLOR if demo else OK))
    head = (f"<div style='font-size:0.8rem;opacity:.8;white-space:nowrap;overflow:hidden'>"
            f"CH{c.n} · {html.escape(c.name)}</div>")
    box = f"<div style='border:2px solid {color};border-radius:10px;padding:6px 10px;margin-bottom:6px'>"
    if c.logic:
        lit = v is not None and v >= 0.5
        bg = color if lit else "transparent"
        note = ("🚨 " + alarm) if alarm else (
            "allarme se " + (c.on_text if c.alarm_state == "ON" else c.off_text) if c.alarm_state else "nessun allarme")
        return (box + head
                + f"<div style='display:inline-block;margin:4px 0;padding:2px 14px;border-radius:14px;font-size:1.4rem;"
                  f"font-weight:700;border:2px solid {color};background:{bg};color:{'#fff' if lit else color}'>"
                  f"{html.escape(c.fmt(v))}</div>"
                + f"<div style='font-size:0.75rem;color:{BAD if alarm else 'inherit'};opacity:.85'>"
                  f"{html.escape(note)}</div></div>")
    pct = 0 if v is None or not c.full_scale else max(0.0, min(100.0, 100 * v / c.full_scale))
    lim = " · ".join(x for x in ((f"min {c.fmt(c.alarm_min)}" if c.alarm_min is not None else ""),
                                 (f"max {c.fmt(c.alarm_max)}" if c.alarm_max is not None else "")) if x)
    note = ("🚨 " + alarm) if alarm else (lim or "nessuna soglia")
    return (box + head
            + f"<div style='font-size:1.8rem;font-weight:700;color:{color};font-variant-numeric:tabular-nums'>"
              f"{c.fmt(v)} <span style='font-size:1rem'>{html.escape(c.unit)}</span></div>"
            + f"<div style='background:#8883;border-radius:4px;height:6px'><div style='width:{pct:.1f}%;height:6px;"
              f"border-radius:4px;background:{color}'></div></div>"
            + f"<div style='font-size:0.75rem;margin-top:3px;color:{BAD if alarm else 'inherit'};opacity:.85'>"
              f"{html.escape(note)}</div></div>")


@_frag(0.5)
def _measures():
    now = time.time()
    b = _board()
    rd = _rd()
    st.markdown("#### 🔗 Stato del link in fibra")
    st.columns(3)[0].markdown(link_box(b, rd, now), unsafe_allow_html=True)
    if rd is None:
        st.info("La NanoHam non viene letta: scegli la porta COM in ⚙️ Configurazione "
                "(«DEMO» simula una NanoHam per provare il programma).")
        return
    chans = [c for c in b.channels if c.enabled]
    if not chans:
        st.info("Nessun canale attivo: attivali in ⚙️ Configurazione.")
        return
    active = S.setdefault("alarms_on", {})
    per_row = int(CFG.get("per_row") or 8)
    st.markdown(f"<div style='border-bottom:3px solid {OK if not b.demo else DEMO_COLOR};font-weight:700;"
                f"margin:6px 0'>{html.escape(b.name)}</div>", unsafe_allow_html=True)
    for i in range(0, len(chans), per_row):
        for col, c in zip(st.columns(per_row), chans[i:i + per_row]):
            r = rd.raw(c.n, now)
            v = None if r is None else c.value(r)
            a = link.alarm_of(c, v)
            if a and not active.get(c.n) and not b.demo:
                st.toast(f"🚨 {b.name} · {c.name}: {a}", icon="🚨")
            active[c.n] = bool(a)
            col.markdown(tile(c, v, a, b.demo), unsafe_allow_html=True)
    _outputs(b, rd, now)


def out_tile(o: link.Output, state, demo: bool) -> str:
    """One output: the state the NanoHam confirms in CH21/CH22 (not the last button pressed)."""
    if state is None:
        color, txt, note = OFF, "?", "nessuna conferma dalla NanoHam (CH%d)" % o.state_ch
    else:
        lit = state >= 0.5
        color = (DEMO_COLOR if demo else OK) if lit else OFF
        txt, note = (o.on_text if lit else o.off_text), f"GPIO {3 + o.n} · confermato"
    lit = state is not None and state >= 0.5
    return (f"<div style='border:2px solid {color};border-radius:10px;padding:6px 10px;margin-bottom:4px'>"
            f"<div style='font-size:0.8rem;opacity:.8;white-space:nowrap;overflow:hidden'>"
            f"{html.escape(o.name)}</div>"
            f"<div style='display:inline-block;margin:4px 0;padding:2px 14px;border-radius:14px;font-size:1.4rem;"
            f"font-weight:700;border:2px solid {color};background:{color if lit else 'transparent'};"
            f"color:{'#fff' if lit else color}'>{html.escape(txt)}</div>"
            f"<div style='font-size:0.75rem;opacity:.85'>{html.escape(note)}</div></div>")


def _outputs(b: link.Board, rd, now: float):
    outs = [o for o in b.outputs if o.enabled]
    if not outs:
        return
    st.markdown("<div style='border-bottom:3px solid #868e96;font-weight:700;margin:10px 0 6px'>🎛️ Uscite</div>",
                unsafe_allow_html=True)
    cols = st.columns(max(4, int(CFG.get("per_row") or 8)))
    for col, o in zip(cols, outs):
        with col:
            st.markdown(out_tile(o, rd.raw(o.state_ch, now, stale_s=3.0), b.demo), unsafe_allow_html=True)
            c = st.columns(2)
            for k, (lab, on) in enumerate(((o.on_text, True), (o.off_text, False))):
                if c[k].button(lab, key=f"out_{o.n}_{int(on)}", width="stretch"):
                    if not rd.set_output(o.n, on):
                        st.toast(f"Comando non mandato: porta {b.port} non aperta", icon="⚠️")


# ---------------------------------------------------------------- 📈 Grafici
def _figure(g: dict, minutes: int, now: float):
    import plotly.graph_objects as go
    b = _board()
    rd = _rd()
    fig = go.Figure()
    units = []
    for n in g.get("series") or []:
        c = b.channel(int(n))
        if not c or not c.enabled:
            continue
        unit = "stato (0/1)" if c.logic else c.unit
        if unit not in units:
            units.append(unit)
        pts = rd.series(c.n, minutes * 60, now) if rd else []
        fig.add_trace(go.Scatter(x=[datetime.fromtimestamp(t, timezone.utc) for t, _ in pts],
                                 y=[c.value(v) for _, v in pts], mode="lines", line_shape="hv" if c.logic else "linear",
                                 name=f"CH{c.n} · {c.name}" + ("" if c.logic or not c.unit else f" ({c.unit})"),
                                 yaxis="y" if units.index(unit) == 0 else "y2"))
    lay = dict(height=int(g.get("height") or 300), margin=dict(l=10, r=10, t=36, b=10), title=g.get("title") or "",
               legend=dict(orientation="h", y=-0.2), uirevision=g.get("title"),
               yaxis=dict(title=units[0] if units else ""))
    if units and units[0] == "stato (0/1)":
        lay["yaxis"].update(range=[-0.1, 1.1], tickvals=[0, 1])
    if len(units) > 1:
        lay["yaxis2"] = dict(title=" / ".join(units[1:]), overlaying="y", side="right", showgrid=False)
    fig.update_layout(**lay)
    return fig


def _graphs():
    m = st.columns([2, 5])[0].select_slider("Ultimi minuti", GRAPH_MIN,
                                            value=CFG["graph_min"] if CFG["graph_min"] in GRAPH_MIN else 5,
                                            key="graph_min_sel")
    if m != CFG["graph_min"]:
        CFG["graph_min"] = m
        _save()

    @_frag(2.0)
    def _plots():
        now = time.time()
        if _rd() is None:
            st.info("Nessun grafico: la NanoHam non viene letta (porta COM in ⚙️ Configurazione).")
            return
        if not CFG["graphs"]:
            st.info("Nessun grafico: aggiungilo in ⚙️ Configurazione.")
            return
        for i in range(0, len(CFG["graphs"]), 2):
            for col, (j, g) in zip(st.columns(2), list(enumerate(CFG["graphs"]))[i:i + 2]):
                col.plotly_chart(_figure(g, m, now), key=f"graph_{j}", width="stretch")

    _plots()


# ---------------------------------------------------------------- ⚙️ Configurazione
CH_COLS = {"n": "CH", "name": "Nome", "kind": "Tipo", "unit": "Unità", "scale": "Rapporto (partitore)", "offset": "Offset",
           "decimals": "Decimali", "full_scale": "Fondo scala", "alarm_min": "Allarme sotto", "alarm_max": "Allarme sopra",
           "alarm_nodata": "Allarme NO DATA", "on_text": "Testo ON", "off_text": "Testo OFF",
           "alarm_state": "Allarme se (logico)", "enabled": "Attivo"}


def channels_from_rows(rows) -> list[link.Channel]:
    """Rows of the channel table → channels (duplicates and rows without CH dropped, empty cells = default)."""
    chans, seen = [], set()
    for r in rows:
        try:
            n = int(r.get("n"))
        except (TypeError, ValueError):
            continue
        if n in seen:
            continue
        seen.add(n)
        d = link.Channel(n)
        for k in CH_COLS:
            x = r.get(k)
            if k == "n" or x is None or x != x or x == "" and k not in ("on_text", "off_text", "alarm_state", "unit"):
                continue
            cur = getattr(d, k)
            if k in ("alarm_min", "alarm_max"):
                try:
                    setattr(d, k, float(str(x).replace(",", ".")))
                except ValueError:
                    pass                                             # not a number: threshold off
            elif k == "alarm_state":
                d.alarm_state = x if x in ("ON", "OFF") else ""
            elif isinstance(cur, bool):
                setattr(d, k, bool(x))
            else:
                setattr(d, k, type(cur)(x))
        d.name = d.name or f"CH{d.n}"
        chans.append(d)
    return sorted(chans, key=lambda c: c.n)


def _board_editor():
    b = _board()
    ports = link.serial_ports()
    names = ["", link.DEMO_PORT] + [p for p, _ in ports]
    if b.port not in names:
        names.append(b.port)
    desc = dict(ports)
    st.markdown("#### 📟 NanoHam")
    st.caption("NanoHam → TEL0153 → fibra → TEL0153 → cavo USB-TTL 3,3 V (es. Waveshare FT232RNL) → PC. "
               "Protocollo: righe «CH<n>,<valore>» a 115200 baud. Il programma legge soltanto, non manda nulla alla "
               "NanoHam, a parte il comando delle due uscite. Chiudi EMELab se usa la stessa porta.")
    c = st.columns([3, 3, 2, 1])
    name = c[0].text_input("Nome", b.name, key="b_name")
    port = c[1].selectbox("Porta COM", names, index=names.index(b.port), key="b_port",
                          format_func=lambda p: "— nessuna —" if not p else (
                              "DEMO · NanoHam simulata" if p == link.DEMO_PORT
                              else (f"{p} · {desc[p]}" if desc.get(p) else p)),
                          help="la porta del cavo USB-TTL collegato al modulo in fibra (TEL0153). "
                               "Se non la vedi, collega il cavo e ricarica la pagina (F5).")
    baud = c[2].selectbox("Baud", BAUDS, index=BAUDS.index(b.baud) if b.baud in BAUDS else 0, key="b_baud")
    en = c[3].checkbox("Accesa", b.enabled, key="b_en")
    st.markdown("##### Canali")
    st.caption("Per ogni canale: il numero CH che manda la NanoHam, il nome della misura e la sua unità. "
               "Valore mostrato = valore ricevuto × rapporto + offset (rapporto = partitore, es. 10 per 1:10). "
               "Lascia vuote le soglie che non usi. Tipo «logic»: ricevuto ≥ 0.5 = ON, con i tuoi testi "
               "(es. TX / RX) e l'allarme nello stato che scegli. Aggiungi una riga per un canale in più.")
    import pandas as pd
    rows = pd.DataFrame([{k: getattr(ch, k) for k in CH_COLS} for ch in b.channels], columns=list(CH_COLS))
    for k in ("alarm_min", "alarm_max"):                             # unused threshold: blank cell, not «None»
        rows[k] = [("" if x is None or x != x else f"{x:g}") for x in rows[k]]
    rows["alarm_state"] = [x or "—" for x in rows["alarm_state"]]
    ed = st.data_editor(rows, key="b_ch", num_rows="dynamic", hide_index=True, width="stretch",
                        column_config={k: st.column_config.Column(v) for k, v in CH_COLS.items()} | {
                            "n": st.column_config.NumberColumn("CH", min_value=1, max_value=99, step=1, required=True),
                            "decimals": st.column_config.NumberColumn("Decimali", min_value=0, max_value=6, step=1),
                            "scale": st.column_config.NumberColumn("Rapporto (partitore)", format="%.4f"),
                            "alarm_nodata": st.column_config.CheckboxColumn("Allarme NO DATA"),
                            "alarm_min": st.column_config.TextColumn("Allarme sotto"),
                            "alarm_max": st.column_config.TextColumn("Allarme sopra"),
                            "kind": st.column_config.SelectboxColumn("Tipo", options=["analog", "logic"], required=True,
                                                                     help="analog: tensioni, correnti, temperature; "
                                                                          "logic: stato ON/OFF (≥ 0.5 = ON)"),
                            "alarm_state": st.column_config.SelectboxColumn("Allarme se (logico)",
                                                                            options=["—", "ON", "OFF"]),
                            "enabled": st.column_config.CheckboxColumn("Attivo")})
    c = st.columns([1, 1, 4])
    if c[0].button("💾 Salva", key="b_save", type="primary"):
        chans = channels_from_rows(ed.to_dict("records") if hasattr(ed, "to_dict") else ed) or link.nanoham_channels()
        old = {ch.n for ch in b.channels if ch.enabled}
        CFG["board"] = link.Board(name=name.strip() or "NanoHam", port=port, baud=int(baud), enabled=en, channels=chans,
                                  outputs=b.outputs)
        if {ch.n for ch in chans if ch.enabled} != old and CFG["graphs"] == default_graphs(b):
            CFG["graphs"] = default_graphs(CFG["board"])            # graphs never touched: they follow the channels
        _save()
        st.rerun()
    if c[1].button("↩️ Canali NanoHam", key="b_reset", help="rimette i canali predefiniti della NanoHam"):
        b.channels = link.nanoham_channels()
        _save()
        st.rerun()
    CFG["per_row"] = CFG.get("per_row") or 8
    pr = st.select_slider("Tessere per riga in 🔴 Misure", PER_ROW,
                          value=CFG["per_row"] if CFG["per_row"] in PER_ROW else 8, key="per_row_sel")
    if pr != CFG["per_row"]:
        CFG["per_row"] = pr
        _save()


def _graph_editor():
    st.markdown("#### 📈 Grafici")
    b = _board()
    all_ch = {c.n: f"CH{c.n} · {c.name}" + (f" ({c.unit})" if c.unit and not c.logic else "") for c in b.channels}
    for i, g in enumerate(CFG["graphs"]):
        with st.expander(f"📈 {g.get('title') or 'Grafico'}"):
            c = st.columns([3, 1])
            title = c[0].text_input("Titolo", g.get("title", ""), key=f"g_t_{i}")
            h = c[1].number_input("Altezza (px)", 150, 1200, int(g.get("height") or 300), 10, key=f"g_h_{i}")
            ser = st.multiselect("Canali nel grafico (unità diverse: secondo asse a destra)", list(all_ch),
                                 [s for s in g.get("series", []) if s in all_ch], format_func=all_ch.get, key=f"g_s_{i}")
            c = st.columns([1, 1, 1, 3])
            if c[0].button("💾 Salva", key=f"g_save_{i}", type="primary"):
                CFG["graphs"][i] = {"title": title, "series": ser, "height": int(h)}
                _save()
                st.rerun()
            if c[1].button("⬆️ Su", key=f"g_up_{i}", disabled=i == 0):
                CFG["graphs"].insert(i - 1, CFG["graphs"].pop(i))
                _save()
                st.rerun()
            if c[2].button("🗑️ Elimina", key=f"g_del_{i}"):
                CFG["graphs"].pop(i)
                _save()
                st.rerun()
    c = st.columns([1, 1, 3])
    if c[0].button("➕ Aggiungi un grafico", key="g_add"):
        CFG["graphs"].append({"title": f"Grafico {len(CFG['graphs']) + 1}", "series": [], "height": 300})
        _save()
        st.rerun()
    if c[1].button("↩️ Grafici predefiniti", key="g_reset", help="un grafico per unità (kV, V, °C, stati)"):
        CFG["graphs"] = default_graphs(b)
        _save()
        st.rerun()


OUT_COLS = {"n": "OUT", "name": "Nome", "on_text": "Testo acceso", "off_text": "Testo spento", "enabled": "Mostra"}


def _outputs_editor():
    b = _board()
    st.markdown("#### 🎛️ Uscite")
    st.caption("Le due uscite della NanoHam: OUT1 = GPIO 4, OUT2 = GPIO 5 (HIGH = acceso, spente all'accensione della "
               "scheda). Il PC manda «OUT<n>,<0|1>» nella fibra; la NanoHam conferma lo stato in CH21 / CH22.")
    import pandas as pd
    rows = pd.DataFrame([{k: getattr(o, k) for k in OUT_COLS} for o in b.outputs], columns=list(OUT_COLS))
    ed = st.data_editor(rows, key="o_tab", hide_index=True, width="stretch", disabled=["n"],
                        column_config={k: st.column_config.Column(v) for k, v in OUT_COLS.items()} | {
                            "enabled": st.column_config.CheckboxColumn("Mostra")})
    if st.button("💾 Salva uscite", key="o_save", type="primary"):
        recs = ed.to_dict("records") if hasattr(ed, "to_dict") else ed
        b.outputs = [link.Output(n=int(r["n"]), name=str(r.get("name") or f"Out {int(r['n'])}"),
                                 on_text=str(r.get("on_text") or "ON"), off_text=str(r.get("off_text") or "OFF"),
                                 enabled=bool(r.get("enabled"))) for r in recs]
        _save()
        st.rerun()


def _config():
    _board_editor()
    st.divider()
    _outputs_editor()
    st.divider()
    _graph_editor()


# ---------------------------------------------------------------- 📒 Log
def _log_page():
    st.markdown("#### 📒 Registrazione su file CSV")
    st.caption("Un file per giorno (UTC), separatore «;», valori già scalati, con gli allarmi attivi. "
               "Si apre con Excel o LibreOffice. Continua a registrare anche se cambi pagina.")
    c = st.columns([1, 4, 1])
    on = c[0].toggle("Registra", CFG["log_on"], key="log_on")
    folder = c[1].text_input("Cartella", CFG["log_dir"], key="log_dir")
    every = c[2].number_input("Ogni (s)", 0.1, 3600.0, float(CFG["log_every_s"]), 0.5, key="log_every")
    if (on, folder, every) != (CFG["log_on"], CFG["log_dir"], CFG["log_every_s"]):
        CFG.update(log_on=on, log_dir=folder, log_every_s=every)
        _save()
    lg = link.logger()
    if lg.error:
        st.error(f"Errore di scrittura: {lg.error}")
    elif on and lg.last_path:
        st.success(f"Sto scrivendo in {lg.last_path}")
    p = link.CsvLog(folder).path(_board())
    if p.exists():
        st.download_button(f"⬇️ {p.name}", p.read_bytes(), p.name, "text/csv", key="dl_csv")


def main():
    """Builds the page; nanoham_main.py calls it at every run (an imported module runs only once)."""
    st.set_page_config(page_title="NanoHam PC — misure in fibra ottica", page_icon="📟", layout="wide")
    if not CFG:
        CFG.update(settings.load())
    if "graphs" not in CFG:
        CFG["graphs"] = default_graphs(_board())
    _apply()
    _sidebar()
    st.caption("Le misure della NanoHam in fibra ottica: tensioni, correnti, temperature, PTT e altri stati logici, "
               "e le sue due uscite.")
    tabs = st.tabs(["🔴 Misure", "📈 Grafici", "⚙️ Configurazione", "📒 Log"])
    with tabs[0]:
        _measures()
    with tabs[1]:
        _graphs()
    with tabs[2]:
        _config()
    with tabs[3]:
        _log_page()
