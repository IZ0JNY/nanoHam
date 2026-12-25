from comune import *
CH={"READ1 75k":(75e3,5),"READ2 1M":(1e6,30),"READ3/4 470k":(470e3,15)}
print("== DC e sovratensione")
for n,(r1,fs) in CH.items():
    for v in (0,0.02*fs,0.5*fs,0.9*fs,fs,24 if fs<24 else 48,-fs):
        o=run("dc",f"V1 vdd 0 3.3\nVi in 0 {v}\nX in adc vdd ch r1={r1}\n.op\n.control\nop\nprint v(adc) i(Vi) v(x.a)\n.endc")
        a=vals(o,"v(adc)"); id=vals(o,"v(x.a)"); ideal=v*1e5/(1e5+r1)
        print(f"{n:10} Vin {v:6.2f}  ADC {a:7.4f}  ideale {ideal:7.4f}  err {a-ideal:+.4f}  nodo {id:6.3f}  Iin {-vals(o,'i(vi)')*1e6:8.1f} uA")
print("== AC attenuazione dB rispetto alla continua")
for n,(r1,fs) in CH.items():
    o=run("ac",f"V1 vdd 0 3.3\nVi in 0 dc {fs/2} ac 1\nX in adc vdd ch r1={r1}\n.ac dec 100 0.1 100k\n.control\nrun\nmeas ac g0 find vdb(adc) at=0.1\nmeas ac g50 find vdb(adc) at=50\nmeas ac g100 find vdb(adc) at=100\nmeas ac g1k find vdb(adc) at=1000\nmeas ac g20k find vdb(adc) at=20000\nlet t=vdb(adc)-g0+3.01\nmeas ac f3 when t=0\n.endc")
    g=vals(o,"g0"); print(n,{k:round(vals(o,k)-g,1) for k in("g50","g100","g1k","g20k")},"f3dB",vals(o,"f3"))
print("== transitorio: gradino 0-60%, ripple 50/100 Hz 10% del fondo scala")
for n,(r1,fs) in CH.items():
    o=run("tr",f"V1 vdd 0 3.3\nVs s 0 pulse(0 {0.6*fs} 5m 1u 1u 10 20)\nVh in s sin(0 {0.05*fs} 50 400m)\nX in adc vdd ch r1={r1}\n.tran 50u 700m\n.control\nrun\nmeas tran fin find v(adc) at=390m\nlet z=v(adc)-fin*0.99\nmeas tran ts when z=0 rise=1\nmeas tran pk pp v(adc) from=600m to=690m\nmeas tran av avg v(adc) from=600m to=700m\n.endc")
    k=1e5/(1e5+r1); print(n,"assestamento 1%% %.0f ms"%((vals(o,"ts")-5e-3)*1e3),"ripple 50Hz residuo %.3f%% del fondo scala (ingresso 10%%)"%(100*vals(o,"pk")/(fs*k)),"media ok",round(vals(o,"av")/k/fs,4))
print("== Monte Carlo 300 schede a 80% fs: R 1%, Vos 4.5mV, a 25 e 60 C (100ppm)")
random.seed(1)
for n,(r1,fs) in CH.items():
  for T in (0,35,60):
    N=300;d=f"V1 vdd 0 3.3\nVi in 0 {fs*0.8}\n"; pr=[]
    for i in range(N):
        t=lambda r:r*(1+random.uniform(-.01,.01))*(1+random.uniform(-100e-6,100e-6)*T)
        d+=f"X{i} in q{i} vdd ch r1={t(r1)} r2={t(1e5)} r3={t(1e4)} vos={random.uniform(-4.5e-3,4.5e-3)+2e-6*T*random.uniform(-1,1)} ib={1e-12*2**(T/10):.3g}\n"
    d+=".op\n.control\nset numdgt=7\nop\n"+"".join(f"print v(q{i})\n" for i in range(N))+".endc"
    o=run("mc",d); k=1e5/(1e5+r1); e=[(vals(o,f"v(q{i})")/(k*fs*0.8)-1)*100 for i in range(N)]
    print(n,f"{25+T} C errore prima della taratura: min {min(e):+.2f}% max {max(e):+.2f}%")
print("== LM35: 10k/1u")
for c in (0,):
    o=run("lm",f"Vs s 0 pulse(0.25 0.6 1m 1u 1u 10 20)\nRo s p 0.1\nR p a 10k\nC a 0 1u\nRadc a 0 33Meg\nIb a 0 50n\n.tran 10u 100m\n.control\nrun\nmeas tran f find v(a) at=99m\nlet z=v(a)-0.5965\nmeas tran ts when z=0 rise=1\n.endc")
    print("LM35 60C -> letto %.2f C, assestamento 1%% %.0f ms"%(vals(o,"f")*100,vals(o,"ts")*1e3-1))
