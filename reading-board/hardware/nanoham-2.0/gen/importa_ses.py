#!/usr/bin/env python3
"""Legge il risultato di freerouting (.ses) e salva piste e via in piste.json.

Uso: /usr/bin/python3 gen/importa_ses.py scheda-per-router.kicad_pcb risultato.ses piste.json
"""
import re
import sys

import pcbnew

import tracks

PCB, SES, OUT = sys.argv[1:4]
b=pcbnew.LoadBoard(PCB)
s=open(SES).read(); s=s[s.index('(network_out'):]
tok=re.findall(r'"[^"]*"|[()]|[^\s()]+',s)
def rd(i):
    r=[]
    while tok[i]!=')':
        if tok[i]=='(':
            x,i=rd(i+1); r.append(x)
        else: r.append(tok[i].strip('"')); i+=1
    return r,i+1
tree,_=rd(1)
# risoluzione del .ses: 0,1 um = 100 nm
nn={str(k):v for k,v in b.GetNetsByName().items()}
def V(x,y): return pcbnew.VECTOR2I(int(float(x)*100),int(-float(y)*100))
for net in tree:
    if not isinstance(net,list) or net[0]!='net': continue
    n=nn[net[1]]
    for w in net[2:]:
        if w[0]=='wire':
            p=w[1]; lay,wd=p[1],float(p[2]); c=p[3:]
            pts=[V(c[i],c[i+1]) for i in range(0,len(c),2)]
            for a,q in zip(pts,pts[1:]):
                t=pcbnew.PCB_TRACK(b); t.SetStart(a);t.SetEnd(q);t.SetWidth(int(wd*100));t.SetLayer(b.GetLayerID(lay));t.SetNet(n);b.Add(t)
        elif w[0]=='via':
            m=re.search(r'_(\d+):(\d+)_um',w[1]); v=pcbnew.PCB_VIA(b); v.SetPosition(V(w[2],w[3])); v.SetWidth(int(m[1])*1000); v.SetDrill(int(m[2])*1000); v.SetNet(n); b.Add(v)
b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(b.Zones())
tracks.dump(b,OUT,100,60)
