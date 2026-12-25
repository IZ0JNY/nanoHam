from comune import *
print("== DAC: codice->uscita con carichi, op-amp a 5,0 V")
DAC="""V5 v5 0 {v5}
Vd d 0 {vd}
X d f o v5 op6002 vos={vos}
Rf o f {rf}
Rg f 0 {rg}
Rs o out 100
Dz 0 out dz
Cw out 0 {cw}
Rl out 0 {rl}
.model dz D(Is=1e-12 BV=6.5 IBV=5m Rs=1 Cjo=100p)
"""
def dac(**k):
    p=dict(v5=5,vd=1,vos=0,rf=15e3,rg=10e3,cw="100p",rl=1e6);p.update(k);return DAC.format(**p)
for rl in (1e6,1e5,1e4,1e3):
    r=[]
    for v in (0.1,1.0,2.5,4.0,4.9,5.0):
        o=run("dac",dac(vd=v/2.5,rl=rl)+".tran 1u 5m uic\n.control\nrun\nmeas tran q find v(out) at=5m\n.endc"); r.append(f"{v}->{vals(o,'q'):.3f}")
    print("carico",int(rl),r)
print("tolleranze: 300 casi, MCP4728 ref 2.007-2.089, guadagno 1.25%, offset 20 mV, INL 13 LSB, Vos, R 0.1%; uscita nominale 4 V, carico 1M")
random.seed(2);e=[];e2=[]
for i in range(300):
    ref=random.uniform(2.007,2.089); vos=random.uniform(-4.5e-3,4.5e-3); g=1+15e3*(1+random.uniform(-.001,.001))/(10e3*(1+random.uniform(-.001,.001)))
    e.append((((ref*4/5.12)*(1+random.uniform(-.0125,.0125))+random.uniform(-.02,.02)+random.uniform(-13,13)*ref/4096+vos)*g/4-1)*100); 
lim=(2.089/2.048*1.0125*1.0012-1)*100+(20+4.5+13*0.51)*2.5/4000*100
print("caso peggiore, tutti gli errori insieme: +-%.1f%%"%lim)
print("errore senza taratura %.1f%% .. %.1f%%"%(min(e),max(e)))
print("== stabilita' e gradino con cavi/carichi capacitivi")
for cw in ("100p","1n","10n","100n","1u"):
    o=run("dt",dac(vd="pulse(0.4 1.6 1m 1u 1u 20m 50m)".replace("{","") ,cw=cw,rl=1e4)+".tran 1u 15m\n.control\nrun\nmeas tran f find v(out) at=14m\nmeas tran pk max v(out)\nlet z=v(out)-f*0.99\nmeas tran ts when z=0 rise=1\n.endc")
    f=vals(o,"f");print(cw,"finale %.3f sovraelongazione %.1f%% assestamento %.0f us"%(f,(vals(o,"pk")/f-1)*100,vals(o,"ts")*1e6-1000))
