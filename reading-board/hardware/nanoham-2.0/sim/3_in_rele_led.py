from comune import *
M=""".model led D(Is=1e-17 N=2 Rs=5)
.model dz D(Is=1e-12 BV={bv} IBV=5m Rs=1 Cjo=100p)
.model d4148 D(Is=2.5n N=1.75 Rs=.6 Cjo=1p TT=5n BV=100)
.model ao3400 NMOS(Level=1 VTO={vto} KP=30 Lambda=0.02 Rd=8m Rs=8m)
"""
def m(vto=1.05,bv=6.2): return M.format(vto=vto,bv=bv)
INP="""V3 v33 0 {v33}
Rjp v33 j {rjp}
R38 j in 2.2k
Dled j k led
R25 k in 5.1k
R39 in 0 100k
Dz 0 in dz
R41 in pin 10k
C24 pin 0 100n
Dh pin v33 dc
.model dc D(Is=1e-14)
Rpin pin 0 66Meg
Rc in 0 {rc}
Rx ext in {rx}
Vext ext 0 {ve}
"""
print("== IN1/IN2: VIH 2.475, VIL 0.825")
for n,k in {"JP on aperto":dict(rjp=.01),"JP on chiuso 0 ohm":dict(rjp=.01,rc=.01),"JP on contatto 100 ohm":dict(rjp=.01,rc=100),"JP on contatto umido 100k":dict(rjp=.01,rc=1e5),"JP on, 3.235V, aperto":dict(rjp=.01,v33=3.235),
 "JP off scollegato":dict(),"JP off ext 3.3":dict(ve=3.3,rx=100),"JP off ext 2.8 (GPIO)":dict(ve=2.8,rx=100),"JP off ext 0":dict(ve=0,rx=100),"JP off errore 5V":dict(ve=5,rx=10),"JP off errore 12V 100ohm":dict(ve=12,rx=100),"JP on + ext 3.3 (errore)":dict(rjp=.01,ve=3.3,rx=100),"JP on + ext 0V":dict(rjp=.01,ve=0,rx=100)}.items():
    p=dict(v33=3.3,rjp=1e12,rc=1e12,rx=1e12,ve=0);p.update(k)
    o=run("in",m()+INP.format(**p)+".control\nop\nprint v(pin) i(v3) v(k) v(in)\n.endc")
    v=vals(o,"v(pin)");print(f"{n:28} pin {v:.3f} {'ALTO' if v>=2.475 else 'BASSO' if v<=.825 else 'INCERTO'}  LED {(vals(o,'v(k)')-vals(o,'v(in)'))/5.1:.2f} mA  I3v3 {-vals(o,'i(v3)')*1e3:.2f} mA  IN {vals(o,'v(in)'):.2f} V")
p=dict(v33=3.3,rjp=.01,rc=1e12,rx=1e12,ve=0)
# rimbalzo contatto
o=run("inb",m()+INP.format(**p)+"S1 in 0 c 0 sw\n.model sw SW(Vt=.5 Ron=.1 Roff=1e9)\nVc c 0 pwl(0 0 10m 0 10.01m 1 10.3m 1 10.31m 0 10.6m 0 10.61m 1 11m 1 11.01m 0 11.2m 0 11.21m 1 40m 1 40.01m 0)\n.tran 5u 60m\n.control\nrun\nlet a=v(pin)-0.825\nlet b=v(pin)-2.475\nmeas tran t1 when a=0 fall=1\nmeas tran t2 when b=0 rise=LAST\nmeas tran nb max v(pin) from=t1 to=39m\n.endc")
print("rimbalzi 1.2 ms: basso dopo %.2f ms, rilascio alto dopo %.2f ms, max dopo discesa %.2f V"%(vals(o,"t1")*1e3-10,vals(o,"t2")*1e3-40,vals(o,"nb")))
print("== OUT e LED: I =",end=" ")
o=run("ou",m()+"V o 0 3.3\nD o a led\nR a 0 5.1k\n.control\nop\nprint i(v)\n.endc");print("%.2f mA"%(-vals(o,"i(v)")*1e3))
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
