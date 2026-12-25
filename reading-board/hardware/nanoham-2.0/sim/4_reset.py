from comune import *
# opto: CTR a 5 mA 200-400%; a 2 mA e a caldo ridotto (stima prudente 60%): prova anche con CTR 80%
D="""Vr r 0 {vr}
Rs r a0 0.1
R36 a0 a 1k
D8 kk a d4148
Do a kk ir
R37 kk 0 1k
.model ir D(Is=1e-15 N=1.6 Rs=2)
.model d4148 D(Is=2.5n N=1.75 Rs=.6 BV=100)
Fc en 0 Vs 0
Vin vin 0 {vin}
R44 vin en 100k
Ien 0 en {ien}
C23 en 0 10n
Bopto en 0 I = max({ctr}*(v(a0)-v(a))/1k,0)*tanh(max(v(en),0)/0.15) + {leak}
"""
D=D.replace("Fc en 0 Vs 0\n","")
print("== reset: EN deve scendere sotto 1.05 V, risalire sopra 1.23 V")
for vr in (0,3.3,4.5,5,12,24,-24):
  for vin in (9,15):
    o=run("rs",D.format(vr=vr,vin=vin,ien=5.5e-6,ctr=0.8,leak=1e-7)+".control\nop\nprint v(en) v(a0) v(a) v(kk)\n.endc")
    i=(vals(o,"v(a0)")-vals(o,"v(a)"))/1e3; en=vals(o,"v(en)")
    print(f"J18 {vr:5} V  Vin {vin}: LED {i*1e3:6.2f} mA  EN {en:6.3f} V  {'SPENTA' if en<1.05 else 'accesa'}  P per resistenza {i*i*1e3*1e3:.0f} mW")
o=run("rst",D.format(vr="pulse(0 5 10m 10u 10u 100m 1)",vin=12,ien=1.5e-6,ctr=2,leak=1e-7)+".tran 10u 200m\n.control\nrun\nmeas tran a when v(en)=1.05 fall=1\nmeas tran b when v(en)=1.18 rise=LAST\n.endc")
print("impulso 100 ms: spenta dopo %.3f ms, riabilitata %.2f ms dopo la fine"%(vals(o,"a")*1e3-10,vals(o,"b")*1e3-110))
o=run("rsl",D.format(vr=0,vin=9,ien=0,ctr=2,leak=2e-5)+".control\nop\nprint v(en)\n.endc");print("opto caldo con 20 uA di perdita: EN",vals(o,"v(en)"))
