import schemdraw, schemdraw.elements as e
schemdraw.use('matplotlib')
with schemdraw.Drawing(file='/tmp/sch/power.png', show=False, dpi=200) as d:
    d.config(fontsize=10, unit=2.5)
    d += e.Dot(open=True).at((0,0)).label('J10\nVin 10-24 V', 'left')
    d += e.Fuse().right().label('F1', 'top')
    d += e.Line().right(1); d += e.Dot()
    d.push(); d += e.Capacitor(polar=True).down().label('C9\n100µF 50V', 'bottom'); d += e.GroundChassis().label('GND_IN','bottom'); d.pop()
    d += e.Line().right(2.5); d += e.Dot()
    d.push(); d += e.Capacitor().down().label('C10\n100nF 50V', 'bottom'); d += e.GroundChassis().label('GND_IN','bottom'); d.pop()
    d += e.Line().right(3.0)
    tr = e.Ic(pins=[e.IcPin('-Vin', side='left', pin='2'), e.IcPin('+Vin', side='left', pin='1'),
                    e.IcPin('-Vout', side='right', pin='5'), e.IcPin('+Vout', side='right', pin='3'),
                    e.IcPin('On/Off', side='bottom', pin='6')],
             size=(4.5,3), pinspacing=1.5, edgepadH=0.75).anchor('+Vin')
    d += tr
    d += e.Label().at((tr.center[0], tr.center[1]+2.4)).label('U7  TRACO TEN 15-2411WI\nDC-DC isolato 9-36 V → 5,1 V 2,95 A\n(al posto di LM1085-5.0 + dissipatore)', fontsize=10)
    d += e.Line().at(tr['-Vin']).left(0.8); d += e.Line().down(1.0); d += e.GroundChassis().label('GND_IN','bottom')
    d += e.Line().at(tr['On/Off']).down(0.8); d += e.Dot(open=True).label('pin 6 non collegato (= ON)','right')
    d += e.Line().at(tr['-Vout']).right(0.8); d += e.Ground()
    d += e.Line().at(tr['+Vout']).right(1.5); d += e.Dot()
    d.push(); d += e.Line().up(1.0); d += e.Vdd().label('+5V'); d.pop()
    d.push(); d += e.Capacitor().down().label('C11\n100nF', 'bottom'); d += e.Ground(); d.pop()
    d += e.Line().right(2.5); d += e.Dot()
    d.push(); d += e.Capacitor(polar=True).down().label('C13 (nuovo)\n47µF 16V', 'bottom'); d += e.Ground(); d.pop()
    d += e.Line().right(2.5); d += e.Dot()
    d.push(); d += e.Resistor().down().label('R4 1kΩ\n(spostata)', 'bottom'); d += e.LED().down().label('D0 LED\n(spostato)', 'bottom'); d += e.Ground(); d.pop()
    d += e.Line().right(2.5)
    u8 = e.Ic(pins=[e.IcPin('VI', side='left', pin='3'), e.IcPin('VO', side='right', pin='2'), e.IcPin('GND', side='bottom', pin='1')],
              size=(2.5,1.8)).anchor('VI')
    d += u8
    d += e.Label().at((u8.center[0], u8.center[1]+1.6)).label('U8 LD1117S33\n(invariato)', fontsize=10)
    d += e.Line().at(u8['GND']).down(0.6); d += e.Ground()
    d += e.Line().at(u8['VO']).right(1.2); d += e.Dot()
    d.push(); d += e.Line().up(1.0); d += e.Vdd().label('+3.3V'); d.pop()
    d += e.Capacitor(polar=True).down().label('C12\n100µF', 'bottom'); d += e.Ground()
    d += e.Label(halign='left').at((-1,-7.2)).label(
        'Simbolo a rastrello = GND_IN (lato ingresso: J10-2, C9, C10, U7 pin 2). Simbolo normale = GND della scheda.\n'
        'ISOLAMENTO: GND_IN separata da GND. Nessuna pista o piano attraversa la barriera sotto U7 (>= 2 mm).\n'
        'C9, C10: tensione >= 35 V (consigliato 50 V). Fori H1-H4: solo a GND oppure isolati.', fontsize=10)
