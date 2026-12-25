"""Rifa' le immagini in img/ da schema e immagine della scheda.

Uso: python3 ritagli.py schema.pdf scheda-100x80.png
Serve pdftoppm. Le coordinate valgono finche' la disposizione dello schema non cambia: guardare sempre il risultato.
"""
import pathlib
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

o = pathlib.Path(__file__).resolve().parent / "img"
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["pdftoppm", "-r", "300", "-png", "-singlefile", sys.argv[1], tmp + "/s"], check=True)
    im=Image.open(tmp + "/s.png").convert('RGB')
k=2.5;bg=im.getpixel((1000,3000))
def crop(n,b,masks=(),wire=None):
    c=im.copy();d=ImageDraw.Draw(c)
    for m in masks:d.rectangle([v*k for v in m],fill=bg)
    if wire:
        x0,x1,y0,y1=[int(v*k) for v in wire];p=c.load()
        for x in range(x0,x1):
            for y in range(y0,y1):
                r,g,bb=p[x,y]
                if g>r+25 and g>bb+25:p[x,y]=bg
    c.crop([int(v*k) for v in b]).quantize(48).save(f'{o}/{n}.png')
crop('ingresso',(75,95,500,258))
crop('polarita',(406,58,680,170),[(400,160,500,300)])
crop('alimentazione',(655,125,1610,264),[(655,255,1040,270)])
crop('reset',(612,272,985,368),[(400,366,700,400)],(620,630,100,400))
crop('rele',(1035,276,1445,446),[(1035,200,1151,280.5),(1178,200,1500,280.5),(1100,200,1300,277.5),(1400,430,1500,460)])
crop('in1',(1458,468,1900,712),[(1400,440,1598,470),(1620,440,1960,470)])
crop('dac',(640,955,1552,1270),[(1412,1188,1700,1300)])
im.resize((3968,2806),Image.LANCZOS).quantize(48).save(f'{o}/schema.png')
b=Image.open(sys.argv[2]).convert('RGB')
b.crop((40,100,1790,1490)).quantize(128).save(f'{o}/fronte.png')
b.crop((240,1605,1840,2890)).resize((900,723),Image.LANCZOS).quantize(64).save(f'{o}/retro.png')
