import schemdraw, schemdraw.elements as e
schemdraw.use('matplotlib')

def buffer(d, inpt, name, rf, rg, rs, dz, jlab):
    """non-inverting x2.5 buffer; inpt = (x,y) of DAC output pin"""
    d += e.Line().at(inpt).right(4.0)
    op = e.Opamp(leads=True).anchor('in2')   # in2 = + (bottom), in1 = - (top)
    d += op
    d += e.Label().at((op.center[0], op.center[1]-1.6)).label(name, fontsize=9)
    d += e.Line().at(op['in1']).up(2.2); n = d.here
    d += e.Dot()
    d.push(); d += e.Line().left(1.5); d += e.Resistor().down(1.6).label(rg, 'top'); d += e.Ground(); d.pop()
    d += e.Resistor().at(n).tox(op['out'][0]+0.6).label(rf, 'top')
    d += e.Line().toy(op['out'])
    d += e.Line().at(op['out']).right(0.6); d += e.Dot()
    d += e.Resistor().right(2.5).label(rs, 'top'); d += e.Dot()
    d.push(); d += e.Zener().down().label(dz, 'bottom'); d += e.Ground(); d.pop()
    d += e.Line().right(1.5); d += e.Dot(open=True).label(jlab, 'right')

with schemdraw.Drawing(file='/tmp/sch/dac.png', show=False, dpi=200) as d:
    d.config(fontsize=10, unit=2.5)
    dac = e.Ic(pins=[e.IcPin('VDD', side='left', pin='1'), e.IcPin('SCL', side='left', pin='2'), e.IcPin('SDA', side='left', pin='3'),
                     e.IcPin('LDAC', side='left', pin='4'), e.IcPin('RDY/BSY', side='left', pin='5'),
                     e.IcPin('VOUTB', side='right', pin='7'), e.IcPin('VOUTA', side='right', pin='6'),
                     e.IcPin('VOUTC', side='bottom', pin='8'), e.IcPin('VOUTD', side='bottom', pin='9'), e.IcPin('VSS', side='bottom', pin='10')],
               size=(7,8), pinspacing=1.8, edgepadH=0.8)
    d += dac
    d += e.Label().at((dac.center[0], dac.center[1]+0.2)).label('U10\nMCP4728-E/UN\n(MSOP-10)\nI2C 0x60\nVref int. 2,048 V', fontsize=10)
    # left side
    d += e.Line().at(dac['VDD']).left(1.0); d += e.Dot(); v=d.here
    d.push(); d += e.Line().up(1.0); d += e.Vdd().label('+3.3V'); d.pop()
    d.push(); d += e.Line().up(0.01); d.pop()
    d.push(); d += e.Line().left(1.5); d += e.Dot()
    d.push(); d += e.Capacitor().down().label('C14\n100nF','bottom'); d += e.Ground(); d.pop()
    d += e.Line().left(2.0); d += e.Capacitor(polar=True).down().label('C15\n10µF','bottom'); d += e.Ground(); d.pop()
    d += e.Line().at(v).down(0.01)
    d += e.Vdd().at(v).label('+3.3V') if False else e.Line().at(v).down(0.01)
    d += e.Line().at(dac['SCL']).left(7.0); d += e.Dot(open=True).label('SCL → A5 Nano\n(bus I2C esistente)', 'left')
    d += e.Line().at(dac['SDA']).left(7.0); d += e.Dot(open=True).label('SDA → A4 Nano\n(bus I2C esistente)', 'left')
    d += e.Line().at(dac['LDAC']).left(1.2); d += e.Ground()
    d += e.Line().at(dac['RDY/BSY']).left(1.2); d += e.Dot(); r=d.here
    d += e.Resistor().up().label('R29 10kΩ','top'); d += e.Vdd().label('+3.3V')
    # VDD supply label below
    # bottom pins
    d += e.Line().at(dac['VSS']).down(0.8); d += e.Ground()
    d += e.Line().at(dac['VOUTC']).down(1.8); d += e.Dot(open=True).label('J17-1\nVOUTC', 'bottom')
    d += e.Line().at(dac['VOUTD']).down(1.8); d += e.Dot(open=True).label('J17-2\nVOUTD', 'bottom')
    d += e.Label().at((dac['VOUTC'][0]-0.2, dac['VOUTC'][1]-3.6)).label('J17: pin-header 3 poli di scorta\n(1 = VOUTC, 2 = VOUTD, 3 = GND), 0-2,048 V', fontsize=9)
    # buffers
    buffer(d, dac['VOUTA'], 'U11A MCP6002', 'R30 15kΩ 0,1%', 'R31 10kΩ 0,1%', 'R32 100Ω', 'D6 ESD3Z5V0', 'J16-1  OUT A  0-5 V')
    d += e.Line().at(dac['VOUTB']).right(0.8); d += e.Line().down(7.5); pb=d.here
    buffer(d, pb, 'U11B MCP6002', 'R33 15kΩ 0,1%', 'R34 10kΩ 0,1%', 'R35 100Ω', 'D7 ESD3Z5V0', 'J16-2  OUT B  0-5 V\nJ16-3  GND\n(morsetto a vite 3 poli 5,08 mm)')
    # op-amp supply
    x0, y0 = dac['VOUTA'][0]+15, dac['VOUTA'][1]+1.5
    d += e.Vdd().at((x0,y0)).label('+5V')
    d += e.Inductor2(loops=2).at((x0,y0)).down().label('FB1 ferrite\n600Ω@100MHz','bottom')
    d += e.Dot(); s=d.here
    d.push(); d += e.Capacitor().down().label('C16\n100nF','bottom'); d += e.Ground(); d.pop()
    d += e.Line().right(1.5); d += e.Dot(open=True).label('U11 pin 8 (V+)\nU11 pin 4 (V-) = GND', 'right')
