from comune import *
M=""".model led D(Is=1e-17 N=2 Rs=5)
.model dz D(Is=1e-12 BV={bv} IBV=5m Rs=1 Cjo=100p)
.model d4148 D(Is=2.5n N=1.75 Rs=.6 Cjo=1p TT=5n BV=100)
.model ao3400 NMOS(Level=1 VTO={vto} KP=30 Lambda=0.02 Rd=8m Rs=8m)
"""
def m(vto=1.05,bv=6.5): return M.format(vto=vto,bv=bv)
INP=""".model b5819 D(Is=1.5u N=1.05 Rs=.12 BV=45 IBV=1m Cjo=110p)
.model bav99 D(Is=2.5n N=1.75 Rs=.6 Cjo=1p BV=100)
.model tvs D(Is=1n BV=38 IBV=1m Rs=.5 Cjo=200p)
V3 v33s 0 {v33}
Dv v33s v33 ideale temp=25
.model ideale D(Is=1e-6 N=.05)
Rcar v33 0 {rcar}
Rjp v33 ja {rjp}
Ds ja j b5819
R38 j in 3.3k
Dled j k led
R25 k in 5.1k
R39 in 0 100k
D9a m in tvs
D9b m 0 tvs
R41 in cl 47k
C24 cl 0 100n
Da 0 cl bav99
Db cl v33 bav99
R59 cl pin 10k
Dh pin v33 dc
Dl 0 pin dc
.model dc D(Is=1e-14)
Rpin pin 0 66Meg
Rc in 0 {rc}
Rx ext in {rx}
Vext ext 0 {ve}
"""
BASE=dict(v33=3.3,rcar=330,rjp=1e12,rc=1e12,rx=1e12,ve=0)
ON=dict(rjp=.01)
def ingresso(nome,k,t=25):
    p={**BASE,**k}
    o=run("in",m()+INP.format(**p)+f".temp {t}\n.control\nop\nprint v(pin) v(cl) v(k) v(in) v(j) v(v33) @r41[i]\n.endc")
    q=lambda n:vals(o,n)
    v,j,i=q("v(pin)"),q("v(j)"),q("v(in)")
    print(f"{nome:34} {t:3} C pin {v:6.3f} {'ALTO' if v>=2.475 else 'BASSO' if v<=.825 else 'INCERTO'}  nodo diodi {q('v(cl)'):6.3f} V  LED {(q('v(k)')-i)/5.1:5.2f} mA  contatto/pull-up {(j-i)/3.3+(q('v(k)')-i)/5.1:5.2f} mA  R41 {(i-q('v(cl)'))/47:5.2f} mA  R38 {(j-i)**2/3.3:5.0f} mW  3V3 {q('v(v33)'):.3f} V")
print("== IN1/IN2: alto da 2.475 V, basso fino a 0.825 V (limiti ESP32-S3)")
for nome,k in {"JP on aperto":ON,"JP on chiuso 0 ohm":dict(**ON,rc=.01),"JP on contatto 100 ohm":dict(**ON,rc=100),"JP on contatto umido 100k":dict(**ON,rc=1e5),"JP on, 3.235 V, aperto":dict(**ON,v33=3.235),
 "JP off scollegato":{},"JP off ext 0":dict(ve=0,rx=100),"JP off ext 0.7":dict(ve=.7,rx=100),"JP off ext 2.8 (GPIO)":dict(ve=2.8,rx=100),"JP off ext 3.3":dict(ve=3.3,rx=100),"JP off ext 5":dict(ve=5,rx=10),"JP off ext 12":dict(ve=12,rx=10),"JP off ext 24":dict(ve=24,rx=10),"JP off ext 30":dict(ve=30,rx=10),
 "JP off ext 24 rovesciata":dict(ve=-24,rx=10),"JP off ext 24, scheda spenta":dict(v33=0,ve=24,rx=10),"ERRORE JP on + ext 24":dict(**ON,ve=24,rx=10),"ERRORE JP on + 24, scheda spenta":dict(**ON,v33=0,ve=24,rx=10),"ERRORE JP on + ext 24 rovesciata":dict(**ON,ve=-24,rx=10),"JP on + ext 3.3":dict(**ON,ve=3.3,rx=100),"JP on + ext 0":dict(**ON,ve=0,rx=100)}.items():
    ingresso(nome,k)
for t in (-20,70,85):
    ingresso("JP on aperto",ON,t); ingresso("JP on chiuso",dict(**ON,rc=.01),t); ingresso("JP off scollegato",{},t); ingresso("JP off ext 24",dict(ve=24,rx=10),t); ingresso("ERRORE JP on + ext 24",dict(**ON,ve=24,rx=10),t)
p={**BASE,**ON}
o=run("inb",m()+INP.format(**p)+"S1 in 0 c 0 sw\n.model sw SW(Vt=.5 Ron=.1 Roff=1e9)\nVc c 0 pwl(0 0 40m 0 40.01m 1 40.3m 1 40.31m 0 40.6m 0 40.61m 1 41m 1 41.01m 0 41.2m 0 41.21m 1 100m 1 100.01m 0)\n.tran 10u 160m\n.control\nrun\nlet a=v(pin)-0.825\nlet b=v(pin)-2.475\nmeas tran t1 when a=0 fall=1\nmeas tran t2 when b=0 rise=LAST\nmeas tran nb max v(pin) from=t1 to=99m\n.endc")
print("rimbalzi 1.2 ms: basso dopo %.1f ms, rilascio alto dopo %.1f ms, massimo dopo la discesa %.2f V"%(vals(o,"t1")*1e3-40,vals(o,"t2")*1e3-100,vals(o,"nb")))
o=run("ext",m()+INP.format(**{**BASE,"rx":10,"ve":"pulse(0 24 20m 1u 1u 50m 200m)"})+".tran 10u 130m\n.control\nrun\nlet a=v(pin)-2.475\nlet b=v(pin)-0.825\nmeas tran t1 when a=0 rise=1\nmeas tran t2 when b=0 fall=1\n.endc")
print("segnale esterno 24 V: alto dopo %.2f ms, basso dopo %.1f ms"%(vals(o,"t1")*1e3-20,vals(o,"t2")*1e3-70))
print("== OUT1/OUT2 con 220 ohm (uscita del Nano: 3.3 V, circa 25 ohm interni)")
for nome,r in (("a vuoto",1e9),("carico 1 mA",3.3e3),("carico 5 mA",430),("LED 1k",1e3),("CORTO a massa",.01)):
    o=run("ou",m()+f"V o0 0 3.3\nRi o0 o 25\nD o a led\nR a 0 5.1k\nR57 o u 220\nRl u 0 {r}\n.control\nop\nprint v(u) i(v)\n.endc")
    print(f"{nome:14} uscita {vals(o,'v(u)'):.2f} V, dal pin {-vals(o,'i(v)')*1e3:.1f} mA")
R="""V5 v5 0 {v5}
Vg g 0 {vg}
R45 g gg 1k
R47 gg 0 10k
Cg gg 0 700p
M1 d gg 0 0 ao3400 W=1 L=1
Rc v5 c {rc}
Vm c c2 0
Lc c2 d 0.15
Df d v5 d4148
Dl v5 l led
Rl l d 5.1k
Cd d 0 80p
"""
print("== rele': tensione bobina (scatto max 4.0 V a 23C, scala col rame)")
for T in (0,25,50,60,70,85):
  for v5 in (4.95,4.6):
    rc=237*1.1*(1+.0039*(T-23)); op=4.0*(1+.0039*(T-23))
    o=run("re",m(vto=1.45)+R.format(v5=v5,vg=2.64,rc=rc)+".control\nop\nprint v(d)\n.endc")
    vc=v5-vals(o,"v(d)"); print(f"{T}C 5V={v5}: bobina {vc:.3f} V, serve {op:.2f} V -> {'ok' if vc>op else 'NON GARANTITO'}")
o=run("rt",m()+R.format(v5=5,vg="pulse(0 3.3 5m 10n 10n 30m 100m)",rc=237)+".tran 5u 60m\n.control\nrun\nmeas tran vm max v(d)\nmeas tran im max i(vm)\nlet a=i(vm)-0.0168\nlet b=i(vm)-0.0021\nmeas tran t1 when a=0 rise=1\nmeas tran t2 when b=0 fall=1\n.endc")
print("scatto: corrente 80%% dopo %.2f ms, rilascio 10%% dopo %.2f ms, picco drain %.2f V (max 30)"%(vals(o,"t1")*1e3-5,vals(o,"t2")*1e3-35,vals(o,"vm")))
o=run("rg",m(vto=.65)+R.format(v5=5.05,vg="pulse(0 3.3 5m 10n 10n 60u 100m)",rc=213)+".tran 1u 12m\n.control\nrun\nmeas tran im max i(vm)\n.endc")
print("disturbo di 60 us all'accensione: bobina %.2f mA su 21.1 (scatta da circa 16.9)"%(vals(o,"im")*1e3))
