from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as PI
import glob
f=[p for p in glob.glob('/usr/share/fonts/**/DejaVuSans.ttf',recursive=True)]
fb=[p for p in glob.glob('/usr/share/fonts/**/DejaVuSans-Bold.ttf',recursive=True)]
pdfmetrics.registerFont(TTFont('DV',f[0])); pdfmetrics.registerFont(TTFont('DVB',fb[0]))
ss=getSampleStyleSheet()
for s in ss.byName.values(): s.fontName='DV'
H1=ss['Heading1']; H1.fontName='DVB'; H2=ss['Heading2']; H2.fontName='DVB'
N=ss['Normal']; N.fontSize=10; N.leading=13
out='/mnt/project-files/reading-board/docs/NanoHam-2.0-aggiunta-schema.pdf'
doc=SimpleDocTemplate(out,pagesize=landscape(A4),leftMargin=12*mm,rightMargin=12*mm,topMargin=10*mm,bottomMargin=10*mm,
    title='NanoHam 2.0 - aggiunta allo schema v1.1',author='IZ0JNY')
W=landscape(A4)[0]-24*mm; Hmax=landscape(A4)[1]-45*mm
def img(p):
    w,h=PI.open(p).size; sc=min(W/w,Hmax/h); return Image(p,w*sc,h*sc)
def foot(c,d):
    c.setFont('DV',8); c.drawString(12*mm,6*mm,'nanoHAM board  ·  Rev 2.0 (aggiunta allo schema Rev 1.1 del 2026-11-19)  ·  IZ0JNY  ·  2026-12-14')
    c.drawRightString(landscape(A4)[0]-12*mm,6*mm,f'Foglio {d.page}/4')
P=lambda t: Paragraph(t,N)
st=[]
st+= [Paragraph('NanoHam 2.0: aggiunta allo schema della Rev 1.1',H1),
 P('Questo documento descrive <b>solo le modifiche</b> rispetto allo schema <i>nanoHAM board</i> Rev 1.1 (KiCad, 2026-11-19). '
   'Tutto ciò che non è citato resta invariato (Nano ESP32 A1, ingressi e partitori CH1-CH4, LM358 U1/U4, LM35 U2/U3, J5, J6, J9, J11, J12, J13, J15, INA219).'),
 Spacer(1,4*mm), Paragraph('Riepilogo modifiche',H2)]
rows=[['#','Modifica','Foglio'],
 ['1','Ingresso alimentazione 10-24 V (era 9 Vdc). U7 LM1085-5.0 + dissipatore sostituiti da TRACO TEN 15-2411WI isolato 5,1 V / 2,95 A.','2'],
 ['2','Massa di ingresso GND_IN separata da GND (isolamento galvanico). J10-2, C9, C10 e U7 pin 2 su GND_IN.','2'],
 ['3','C9 e C10 con tensione >= 35 V (consigliato 50 V). Aggiunto C13 47 µF sul +5 V.','2'],
 ['4','LED di alimentazione D0 + R4 spostati dall\'ingresso al +5 V (dopo U7): circa 3 mA.','2'],
 ['5','Nuovo DAC U10 MCP4728 a +3,3 V sul bus I2C esistente (A4/A5), indirizzo 0x60, riferimento interno 2,048 V.','3'],
 ['6','Nuovo U11 MCP6002 sul +5 V (tramite FB1): 2 buffer non invertenti x2,5 → uscite 0-5 V.','3'],
 ['7','Nuovo morsetto a vite J16 (OUT A, OUT B, GND) con 100 Ω in serie e protezione ESD; header di scorta J17 (VOUTC, VOUTD, GND).','3']]
t=Table([[P(c) if i else c for i,c in enumerate(r)] for r in rows],colWidths=[10*mm,W-30*mm,20*mm])
t.setStyle(TableStyle([('FONT',(0,0),(-1,-1),'DV',9),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dde6f0')),('GRID',(0,0),(-1,-1),0.4,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP')]))
st+=[t,Spacer(1,4*mm),Paragraph('Note per il layout',H2),
 P('• <b>Barriera di isolamento</b> sotto U7: nessuna pista né piano di massa tra lato ingresso (GND_IN) e lato uscita (GND), distanza >= 2 mm. '
   'U7 è a foro passante (50,8 x 25,4 mm), piedinatura TRACO: 1 +Vin, 2 -Vin, 3 +Vout, 5 -Vout, 6 Remote On/Off (non collegato), pin 4 assente.'),
 P('• Fori di fissaggio H1-H4: oggi a GND. Collegarli solo a GND (lato uscita) o lasciarli isolati, mai a GND_IN.'),
 P('• MCP4728 e MCP6002 vicini tra loro; condensatori di disaccoppiamento C14/C16 il più vicino possibile ai pin di alimentazione.'),
 P('• Resistenze del guadagno (R30/R31, R33/R34) allo 0,1 %, vicine all\'MCP6002, lontane da U7.'),
 P('• U7, J16 e J17 a foro passante: possono essere saldati a mano. Il resto è SMD montabile da JLCPCB.'),
 P('• Nessun pin nuovo sulla Nano ESP32: il DAC usa il bus I2C già presente (A4 SDA, A5 SCL).'),
 PageBreak(), Paragraph('Foglio 2: alimentazione (sostituisce la parte J10 → U7 → U8)',H2), img('/tmp/sch/power.png'),
 PageBreak(), Paragraph('Foglio 3: DAC a 2 uscite 0-5 V (nuovo)',H2), img('/tmp/sch/dac.png'),
 P('Uscita = codice/4096 x 2,048 V x 2,5. Fondo scala teorico 5,12 V, limitato a 5,00 V dal firmware. Passo circa 1,25 mV. Carico consigliato >= 1 kΩ.'),
 PageBreak(), Paragraph('Foglio 4: componenti nuovi o modificati',H2)]
bom=[['Rif.','Valore / parte','Package','LCSC','Note'],
 ['U7','TRACO TEN 15-2411WI','THT 2"x1"','(C5959778)','Comprato a parte (RS/Mouser) e saldato a mano. Sostituisce LM1085-5.0'],
 ['C9','100 µF 50 V elettrolitico','come v1.1','','Era a tensione più bassa: ora >= 35 V'],
 ['C10','100 nF 50 V X7R','0603','C14663',''],
 ['C13','47 µF 16 V','elettrolitico/tantalio','','Nuovo, su +5 V vicino a U7'],
 ['D0, R4','LED + 1 kΩ','come v1.1','','Spostati sul +5 V'],
 ['U10','MCP4728-E/UN','MSOP-10','C108207','DAC 12 bit 4 canali, I2C 0x60'],
 ['U11','MCP6002T-I/SN','SOIC-8','C7377','Op-amp doppio rail-to-rail'],
 ['R29','10 kΩ 1 %','0603','C25804','Pull-up RDY/BSY'],
 ['R30, R33','15 kΩ 0,1 % 25 ppm (YAGEO RT0603BRD0715KL)','0603','C326733','Rf'],
 ['R31, R34','10 kΩ 0,1 % 25 ppm (YAGEO RT0603BRD0710KL)','0603','C95204','Rg'],
 ['R32, R35','100 Ω 1 %','0603','C22775','Serie uscite'],
 ['C14, C16','100 nF 50 V X7R','0603','C14663','Disaccoppiamento'],
 ['C15','10 µF 25 V X5R','0805','C15850','VDD MCP4728'],
 ['FB1','Ferrite 600 Ω @100 MHz (Sunlord GZ1608D601TF)','0603','C1002','+5 V verso U11'],
 ['D6, D7','ESD3Z5V0 (TVS 5 V, 1 µA)','SOD-323','C727159','Protezione uscite'],
 ['J16','Morsetto a vite 3 poli 5,08 mm (KF128-5.08-3P-AA)','THT','C474953','OUT A, OUT B, GND'],
 ['J17','Pin-header 1x3 2,54 mm','THT','','Scorta: VOUTC, VOUTD, GND']]
t=Table([[P(c) for c in r] for r in bom],colWidths=[22*mm,78*mm,32*mm,28*mm,W-160*mm],repeatRows=1)
t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dde6f0')),('GRID',(0,0),(-1,-1),0.4,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP')]))
st+=[t,Spacer(1,3*mm),P('Codici LCSC indicativi: verificare la disponibilità al momento dell\'ordine. Rimossi dalla v1.1: U7 LM1085-5.0 e il suo dissipatore.')]
doc.build(st,onFirstPage=foot,onLaterPages=foot)
print(out)
