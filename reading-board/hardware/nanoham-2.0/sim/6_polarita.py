from comune import *
# Q3 AO4421 (P) in serie a Vin, Q4 2N7002 gli porta a massa il gate solo se Vin e' positiva
C=""".model ao4421 PMOS(Level=1 VTO={vtp} KP={kp} Lambda=0 Rd=12m Rs=12m Cgso=0 Cgdo=0)
.model body D(Is=1e-10 N=1.1 Rs=15m BV=60 IBV=1m)
.model n7002 NMOS(Level=1 VTO={vtn} KP=.2 Rd=1 Rs=1)
.model nb D(Is=1e-12 BV=60)
.model tvs D(Is=1e-12 BV=20 IBV=1m Rs=.35 Cjo=1n)
.model hs D(Is=1e-9 N=1.2 Rs=.1)
Vs s 0 {vs}
Rw s raw .08
M3 f g raw2 raw2 ao4421 W=1 L=1
"""
# nota: nel modello lo source elettrico e' il lato fusibile; il MOSFET di livello 1 e' simmetrico, il diodo e' separato
C=C.replace("M3 f g raw2 raw2","M3 raw g f f")+"""D3 raw f body
Cgs g f 2.9n
R53 f g 10k
R54 g d 10k
M4 d q 0 0 n7002 W=1 L=1
D4 0 d nb
R55 raw q 100k
R56 q 0 100k
Rf f v {rf}
D11 0 v tvs
C9 v c9e 47u ic={vc}
Re9 c9e 0 .5
C10 v 0 6u ic={vc}
Rl v 0 {rl}
Dhs u5 v hs
V5 u50 0 {usb}
R5 u50 u5 .3
"""
B=dict(vtp=-2.0,kp=16,vtn=1.6,vs=12,rf=.08,rl=1e6,usb=0,vc=0)
def reg(nome,**k):
    p={**B,**k}
    o=run("pol",C.format(**p)+".options method=gear\n.tran 20u 400m 0 20u uic\n.control\nrun\nmeas tran a find v(raw) at=399m\nmeas tran b find v(f) at=399m\nmeas tran g find v(g) at=399m\nmeas tran v find v(v) at=399m\nmeas tran i find i(vs) at=399m\n.endc")
    a,b,g,v,i=(vals(o,x) for x in "abgvi")
    print(f"{nome:44} Vin {a:7.2f} V  dopo Q3 {b:6.2f} V  VGS {g-b:6.2f} V  caduta {(a-b)*1e3 if abs(a-b)<2 else float('nan'):6.0f} mV  Q3 {abs((a-b)*i)*1e3:6.1f} mW  corrente {-i*1e3:8.2f} mA")
print("== a regime (Q3 fra morsetto e fusibile)")
for v,r in ((9,6.9),(9,4.5),(12,10),(15,15)): reg(f"Vin {v} V, carico {v/r:.1f} A",vs=v,rl=r)
reg("Vin 9 V, 1.3 A, soglie peggiori",vs=9,rl=6.9,vtp=-3.0,kp=16,vtn=2.5)
reg("Vin 20 V per errore, a vuoto",vs=20)
for v in (-9,-15,-24): reg(f"INVERTITA {v} V, scheda spenta",vs=v,rl=100)
reg("INVERTITA -15 V con USB collegata",vs=-15,usb=4.6,rl=100)
reg("solo USB, Vin aperta",vs="0\nRno s 0 1",usb=4.6,rl=100)
print("== transitori")
o=run("inv",C.format(**{**B,"vs":"pwl(0 15 100m 15 100.01m -15)","rl":30,"vc":14.9})+".options method=gear\n.tran 1u 130m 0 1u uic\n.control\nrun\nmeas tran im max i(vs) from=100m to=130m\nlet e=(v(raw)-v(f))*i(vs)*-1\nmeas tran en integ e from=100m to=130m\nlet x=v(f)-v(raw)\nmeas tran vd max x\nmeas tran vm min v(v) from=100m to=130m\nmeas tran fine find i(vs) at=129m\nlet w=v(f)-v(g)\nmeas tran vg max w\n.endc")
print("inversione di colpo da +15 a -15 V, condensatori carichi: picco %.0f A, energia in Q3 %.1f mJ, V su Q3 max %.0f V (limite 60), nodo interno min %.2f V, dopo 29 ms %.3f mA, VGS max %.1f V (limite 20)"%(vals(o,"im"),vals(o,"en")*1e3,vals(o,"vd"),vals(o,"vm"),vals(o,"fine")*1e3,vals(o,"vg")))
o=run("acc",C.format(**{**B,"vs":"pwl(0 0 1m 0 1.02m 15)","rl":30})+".options method=gear\n.tran 1u 10m 0 1u uic\n.control\nrun\nmeas tran im min i(vs)\nmeas tran vm max v(v)\nlet w=v(f)-v(g)\nmeas tran vg max w\nmeas tran t9 when v(g)=8 cross=last\n.endc")
print("accensione a 15 V: spunto %.0f A, picco interno %.1f V, VGS max %.1f V"%(-vals(o,"im"),vals(o,"vm"),vals(o,"vg")))
