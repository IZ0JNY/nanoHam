* MCP6002: modello semplificato dai dati del datasheet: Aol 112 dB, GBW 1 MHz, uscita a 25 mV dalle linee, clamp d'ingresso
.model dcl D(Is=1e-14 N=1 Rs=50)
.subckt op6002 p n o vdd vos=0 ib=1p
Dh p vddn dcl
Dl 0 p dcl
Vd vddn vdd 0
Vv vdd vx 0
Rq vx 0 33k
Ib p 0 {ib}
Eo pp 0 p 0 1
B1 0 x I = 1e-3*tanh((v(pp)+{vos}-v(n))*0.63e0/1e-3*1e0)
R1 x 0 633.6Meg
C1 x 0 100p
B2 y 0 V = min(max(v(x),0.025),v(vdd)-0.025)
Dx1 x y dlim
Dx2 y x dlim
Ro y o 100
.model dlim D(Is=1e-12 N=0.1)
.ends
* un canale: r1,r2 partitore, cf primo filtro, r3/c secondo filtro
.subckt ch in adc vdd r1=1 r2=100k r3=10k c1=100n c2=1u vos=0 ib=1p
R1 in a {r1}
R2 a 0 {r2}
C1 a 0 {c1}
X a b b vdd op6002 vos={vos} ib={ib}
R3 b adc {r3}
C2 adc 0 {c2}
Radc adc 0 66Meg
.ends
