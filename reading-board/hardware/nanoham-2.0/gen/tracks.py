"""Piste e via dell'autorouter salvate in JSON, per rigenerare la scheda senza rifare lo sbroglio."""
import json
import math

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


def fanout(board, P, netobj, widths, skip=(), size=0.6, drill=0.3, clr=0.18):
    """Via con un breve tratto di pista accanto a ogni piazzola SMD delle reti con un piano interno; tutto bloccato per il router."""
    F = pcbnew.F_Cu
    items = [(i.GetEffectiveShape(), i.GetNetname(), i.HasHole() if i.Type() == pcbnew.PCB_PAD_T else i.Type() == pcbnew.PCB_VIA_T)
             for f in board.GetFootprints() for i in f.Pads()] + [(t.GetEffectiveShape(), t.GetNetname(), t.Type() == pcbnew.PCB_VIA_T) for t in board.GetTracks()]
    keep = [z.Outline() for z in board.Zones() if z.GetIsRuleArea()]
    edge = P(0, 0), board.GetBoardEdgesBoundingBox()
    c = pcbnew.FromMM(clr)
    missing = []
    for f in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        for p in f.Pads():
            n = p.GetNetname()
            if n not in widths or p.HasHole() or (f.GetReference(), p.GetNumber()) in skip:
                continue
            a, box = p.GetPosition(), p.GetBoundingBox()
            away = a - f.GetPosition()
            best = None
            for d in range(8, 30):
                for k in range(24):
                    q = pcbnew.VECTOR2I(int(a.x + 1e5 * d * math.cos(math.pi * k / 12)), int(a.y + 1e5 * d * math.sin(math.pi * k / 12)))
                    via = pcbnew.SHAPE_CIRCLE(q, pcbnew.FromMM(size / 2))
                    if p.GetEffectiveShape().Collide(q, pcbnew.FromMM(size / 2 + 0.05)) or not edge[1].Contains(q):
                        continue
                    seg = pcbnew.SHAPE_SEGMENT(a, q, pcbnew.FromMM(widths[n]))
                    if any(s.Collide(via, c if m != n or not h else pcbnew.FromMM(0.25)) if (m != n or h) else s.Collide(via, pcbnew.FromMM(0.05)) for s, m, h in items) \
                            or any(m != n and s.Collide(seg, c) for s, m, h in items) or any(z.Collide(via, c) for z in keep):
                        continue
                    v = q - a                                  # meglio vicino e verso l'esterno del componente
                    cost = d - 3 * (v.x * away.x + v.y * away.y) / (v.EuclideanNorm() * away.EuclideanNorm() + 1)
                    if best is None or cost < best[0]:
                        best = cost, q
                if best and d > best[0] + 4:
                    break
            if not best:
                missing.append(f"{f.GetReference()}.{p.GetNumber()}")
                continue
            q = best[1]
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(a); t.SetEnd(q); t.SetWidth(pcbnew.FromMM(widths[n])); t.SetLayer(F)
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(q); v.SetWidth(pcbnew.FromMM(size)); v.SetDrill(pcbnew.FromMM(drill))
            for o in (t, v):
                o.SetNet(netobj[n]); o.SetLocked(True); board.Add(o)
                items.append((o.GetEffectiveShape(), n, o is v))
    print("piazzole senza via propria:", missing)


def stitch(board, P, netobj, W, H, step=0.5, dist=3.0, size=0.6, drill=0.3, clr=0.25):
    """Via di massa ovunque ci sia posto sui due lati, distanti almeno `dist` fra loro."""
    items = [i.GetEffectiveShape() for f in board.GetFootprints() for i in f.Pads()] + [t.GetEffectiveShape() for t in board.GetTracks()]
    done = [t.GetPosition() for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND"]
    plane = next(z for z in board.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND").Outline()
    others = [z.Outline() for z in board.Zones() if z.GetIsRuleArea() or z.GetNetname() != "GND" and not z.IsOnLayer(pcbnew.In2_Cu)]
    r = pcbnew.FromMM(size / 2 + clr)
    for j in range(int(H / step)):
        for i in range(int(W / step)):
            p = P(i * step, j * step)
            if any((p - q).EuclideanNorm() < pcbnew.FromMM(dist) for q in done) or not plane.Contains(p) or plane.COutline(0).Collide(p, r) \
                    or any(s.Collide(p, r) for s in items) or any(z.Collide(p, r) for z in others):
                continue
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(p); v.SetWidth(pcbnew.FromMM(size)); v.SetDrill(pcbnew.FromMM(drill)); v.SetNet(netobj["GND"])
            board.Add(v); done.append(p)
