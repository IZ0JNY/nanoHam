from comune import *
import math
# 5a: medio (inviluppo) current-mode: limite 2.8A picco, avvio 4 ms, compensazione stimata, rendimento 88% , fusibile+cavo+C9 reali
A="""Vs s 0 pwl(0 0 {tr} {vin})
Lw s a 1u
Rw a b 0.08
Rfuse b f 0.08
D11 0 f tvs
.model tvs D(Is=1e-12 BV=20 IBV=1m Rs=0.35 Cjo=1n)
C9 f c9e 47u
Re9 c9e 0 0.5
C10 f c10e 6u
Re10 c10e 0 5m
Bref ref 0 V = 5*min(max((time-{t0})/4m,0),1)*(v(f)>3.8 ? 1:0)
Berr 0 e I = 4e-4*(v(ref)-v(out))
Re e 0 2Meg
Rz e z 60k
Cz z 0 1n
Dcl e cl dn
Dcn 0 e dn
.model dn D(Is=1e-9 N=.2)
Vcl cl 0 0.9
Bil 0 out I = min(max(v(e)*2.8/0.9,0),2.5)*(v(f)>v(out)+0.5 ? 1:0)
Bin f 0 I = min(max(v(e)*2.8/0.9,0),2.5)*v(out)/0.88/max(v(f),4)
Cout out ce 34u
Rce ce 0 3m
Bl out 0 I = ({il})*tanh(max(v(out),0)/0.5)
"""
print("== 5a avvio e gradini di carico (modello medio)")
for vin in (9,12,15):
  for il in (0.3,1.0,2.0):
    o=run("pw",A.format(vin=vin,tr="20u",t0="200u",il=f"{il}*0.3+{il}*0.7*(time>10m && time<12m ? 1:0)")+".options method=gear\n.tran 1u 15m 0 1u\n.control\nrun\nmeas tran ip max i(vs)\nmeas tran in min i(vs)\nmeas tran vp max v(f)\nlet p=i(vs)*i(vs)\nmeas tran i2t integ p from=0 to=1m\nmeas tran v5 find v(out) at=9.9m\nmeas tran os max v(out)\nmeas tran dip min v(out) from=10m to=12m\nmeas tran t9 when v(out)=4.5 rise=1\nmeas tran ii avg i(vs) from=11.5m to=11.9m\n.endc")
    print(f"Vin {vin} carico {il} A: spunto {-vals(o,'in'):.0f} A, picco sul 5x20/TVS {vals(o,'vp'):.1f} V, I2t {vals(o,'i2t'):.3f} A2s, 5V pronto in {vals(o,'t9')*1e3:.1f} ms, massimo {vals(o,'os'):.3f}, regime {vals(o,'v5'):.3f}, minimo sul gradino {vals(o,'dip'):.3f}, assorbimento {-vals(o,'ii'):.2f} A")
print("== 5b commutazione 1.1 MHz: ripple, 4.7uH, duty fisso")
S="""Vin f 0 {vin}
M1 f gh sw 0 swi
.model sm SW(Vt=.5 Ron=.125 Roff=1Meg)
.model sl SW(Vt=.5 Ron=.068 Roff=1Meg)
.model db D(Is=1e-9 Rs=.02)
Vg g 0 pulse(0 1 0 5n 5n {ton} 909n)
Vgl gl 0 pulse(1 0 0 5n 5n {ton} 909n)
S1 f sw g 0 sm
S2 sw 0 gl 0 sl
Ds 0 sw db
L1 sw o1 {l} ic={il}
Rl o1 out 0.032
C1 out c1 34u ic=5
Rc c1 0 3m
Iout out 0 {il}
"""
S=S.replace("M1 f gh sw 0 swi\n","")
for vin in (9,12,15):
  for l in ("4.7u","3.3u"):
    d=(5+2*0.1)/(vin-2*.057); o=run("swi",S.format(vin=vin,l=l,il=2,ton=f"{d*909-5:.1f}n")+".tran 2n 300u 250u 2n uic\n.control\nrun\nmeas tran vpp pp v(out)\nmeas tran ip max i(l1)\nmeas tran im min i(l1)\nmeas tran v avg v(out)\n.endc")
    print(f"Vin {vin} L {l}: ripple {vals(o,'vpp')*1e3:.1f} mV, corrente bobina {vals(o,'im'):.2f}-{vals(o,'ip'):.2f} A (limite 2.5 min), media {vals(o,'v'):.2f} V")
print("== 5c 3,3 V: AMS1117 medio con 100u tantalio (ESR 1.7) e gradino")
o=run("ld","""V5 v5 0 5
B1 0 e I=5e-3*(3.3-v(o))
Re e 0 1Meg
Ce e 0 3n
Bo 0 o I=min(max(v(e)*2,0),1.1)*(v(v5)-v(o)>1.0 ? 1:0)
C12 o c 100u
R12 c 0 1.7
C2 o 0 1u
Il o 0 pulse(0.05 0.5 2m 1u 1u 2m 5m)
.tran 1u 6m
.control
run
meas tran a min v(o) from=1.9m to=3.9m
meas tran b max v(o) from=3.9m to=6m
meas tran r find v(o) at=3.9m
.endc""");print("gradino 50->500 mA: min %.2f max %.2f regime %.3f V"%(vals(o,"a"),vals(o,"b"),vals(o,"r")))
print("== termica (calcolo)")
for vin in(9,12,15):
  for i in (1.0,1.5,2.0):
    D=5/vin; cond=i*i*(D*.125*1.35+(1-D)*.068*1.35); sw=.5*vin*i*12e-9*1.1e6; q=vin*1e-3*3; p=cond+sw+q
    print(f"Vin {vin} {i} A: AP63205 {p:.2f} W -> +{p*89:.0f} C (89 C/W) bobina {i*i*.032*1.2:.2f} W")
for i in (.1,.3,.5): print(f"3V3 a {i} A: {1.7*i:.2f} W -> +{1.7*i*60:.0f}..{1.7*i*90:.0f} C")
