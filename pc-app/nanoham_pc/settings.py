# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Settings of nanoHam Console in %APPDATA%\\nanoHamConsole\\settings.json (~/.config/nanoHamConsole elsewhere): the NanoHam (port,
baud, channels), the graphs, the CSV log folder and interval."""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from nanoham_pc.link import Board


def config_dir() -> Path:
    base = os.environ.get("NANOHAM_PC_HOME") or os.environ.get("APPDATA") or str(Path.home() / ".config")
    p = Path(base) / "nanoHamConsole"
    old = Path(base) / "NanoHamPC"                    # up to 0.4.0 the program was called «NanoHam PC»
    if not p.exists() and (old / "settings.json").exists():
        try:
            shutil.copytree(old, p)
        except OSError:
            pass
    p.mkdir(parents=True, exist_ok=True)
    return p


def default_log_dir() -> str:
    return str(Path.home() / "Documents" / "NanoHam log")


GRAPH_KINDS = ("line", "step", "points", "area", "bars")    # chart types (gui.GRAPH_TYPES)


def _graphs(raw) -> list[dict] | None:
    """Graphs as {title, series: [channel numbers], height, type}; series saved by 0.1.0 as «board|n» become n."""
    if not isinstance(raw, list):
        return None
    out = []
    for g in raw:
        if not isinstance(g, dict):
            continue
        ser = []
        for s in g.get("series") or []:
            s = str(s).rpartition("|")[2]
            if s.isdigit() and int(s) not in ser:
                ser.append(int(s))
        kind = g.get("type") if g.get("type") in GRAPH_KINDS else "line"
        out.append({"title": str(g.get("title") or ""), "series": ser, "height": int(g.get("height") or 320)}
                   | ({"type": kind} if kind != "line" else {}))  # «line» is the default: not written
    return out


def load() -> dict:
    try:
        d = json.loads((config_dir() / "settings.json").read_text(encoding="utf-8"))
    except Exception:
        d = {}
    b = d.pop("boards", None)                         # 0.1.0 kept a list of boards: the first one is the NanoHam
    raw = d.get("board") or (b[0] if isinstance(b, list) and b and isinstance(b[0], dict) else None)
    d["board"] = Board.from_dict(raw) if isinstance(raw, dict) else Board()
    g = _graphs(d.get("graphs"))
    if g is None:
        d.pop("graphs", None)                         # the app makes the default ones
    else:
        d["graphs"] = g
    d.setdefault("log_on", False)
    d.setdefault("log_dir", default_log_dir())
    d.setdefault("log_every_s", 1.0)
    d.setdefault("graph_min", 5)
    return d


def save(d: dict):
    out = {**d, "board": d["board"].to_dict() if isinstance(d.get("board"), Board) else d.get("board")}
    p = config_dir() / "settings.json"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)
