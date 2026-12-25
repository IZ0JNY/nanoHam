"""Piste e via dell'autorouter salvate in JSON, per rigenerare la scheda senza rifare lo sbroglio."""
import json

import pcbnew


def dump(board, path, ox, oy):
    r = []
    for t in board.GetTracks():
        mm = pcbnew.ToMM
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            r.append(["via", t.GetNetname(), mm(p.x) - ox, mm(p.y) - oy, mm(t.GetWidth()), mm(t.GetDrill())])
        else:
            a, b = t.GetStart(), t.GetEnd()
            if (a - b).EuclideanNorm() < pcbnew.FromMM(0.01):       # mozziconi di arrotondamento
                continue
            r.append([t.GetLayerName(), t.GetNetname(), mm(a.x) - ox, mm(a.y) - oy, mm(b.x) - ox, mm(b.y) - oy, mm(t.GetWidth())])
    r = [[round(v, 4) if isinstance(v, float) else v for v in t] for t in r]
    open(path, "w").write("[\n" + ",\n".join(json.dumps(t) for t in sorted(r, key=str)) + "\n]\n")


def restore(board, path, P, netobj):
    for t in json.load(open(path)):
        if t[0] == "via":
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(P(t[2], t[3])); v.SetWidth(pcbnew.FromMM(t[4])); v.SetDrill(pcbnew.FromMM(t[5]))
        else:
            v = pcbnew.PCB_TRACK(board)
            v.SetStart(P(t[2], t[3])); v.SetEnd(P(t[4], t[5])); v.SetWidth(pcbnew.FromMM(t[6]))
            v.SetLayer(board.GetLayerID(t[0]))
        v.SetNet(netobj[t[1]])
        board.Add(v)


def stitch(board, P, netobj, W, H, BX, BY, GAP, RX, RY, step=5.0, size=0.7, drill=0.35, clr=0.3):
    """Via di massa a griglia dove c'e' posto su tutti e due i lati (GND e GND_IN restano separate)."""
    items = [i for f in board.GetFootprints() for i in f.Pads()] + list(board.GetTracks())
    others = [z for z in board.Zones() if not z.GetIsRuleArea() and z.GetNetname() not in ("GND", "GND_IN")]
    holes = []
    y = 2.0
    while y < H - 1:
        x = 2.0
        while x < W - 1:
            inside = x < BX - 0.8 and y > BY + 0.8 and (x > RX + 0.8 or y > RY + GAP + 0.8)
            outside = x > BX + GAP + 0.8 or y < BY - GAP - 0.8
            if 44 < x < 63 and 40 < y < 49.5:              # antenna della Nano
                x += step
                continue
            net = "GND_IN" if inside else "GND" if outside else None
            p = P(x, y)
            r = pcbnew.FromMM(size / 2 + clr)
            if net and not any(i.GetEffectiveShape().Collide(p, r) for i in items) \
                    and not any(z.Outline().Collide(p, r) for z in others):
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(p); v.SetWidth(pcbnew.FromMM(size)); v.SetDrill(pcbnew.FromMM(drill)); v.SetNet(netobj[net])
                board.Add(v); holes.append((x, y))
            x += step
        y += step
    return holes
