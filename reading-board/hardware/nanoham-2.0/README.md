# NanoHam 2.0: progetto KiCad

![Fronte e retro](docs/scheda-100x100.png)

Scheda 100 × 100 mm, 4 strati: segnali sul fronte e sul retro, massa e +5 V interi sui due strati interni.
Si apre con KiCad 7 o successivo: `NanoHam-2.0.kicad_pro`. Schema: `docs/NanoHam-2.0-schema.pdf`.
Dove differisce dalla specifica `NANOHAM-2.0.md` (PR #11) vale questo documento.

- **Alimentazione** 9-15 V su J10, fusibile 5 × 20 mm da 1,6 A ritardato, switching AP63205 a 5 V 2 A (non isolato), poi AMS1117 a 3,3 V.
- **Morsetti estraibili a vite** passo 5,08 mm (Kefa KF2EDGV), verticali e sui bordi, per tutti i collegamenti esterni.
  Vin (4 poli), sonde (6) e I2C con 5 V e 3,3 V (8) hanno un numero di poli unico: le loro spine non si scambiano.
  Fra gli altri uno scambio non fa danni con i collegamenti previsti: 5 poli (ingressi, test A0-A3, DAC) e 3 poli (UART, uscite) hanno
  resistenze in serie sui segnali, i 2 poli sopportano 30 V. Una tensione esterna oltre 3,3 V sul morsetto test A0-A3 danneggia il Nano.
- **Due relè** Omron G6K-2F-Y (D8 e D9): contatto pulito normalmente aperto, 1 A a 30 V, con TVS sul contatto.
- **Due ingressi digitali** (D6 e D7): contatto pulito con ponticello JP1/JP2 inserito, 3,3 V esterni con ponticello tolto. Chiuso = 1.
- **Due uscite digitali** (D4 e D5) con LED a bordo e 100 Ω in serie verso il morsetto.
- **Due uscite DAC** 0-5 V: con l'alimentazione a 5,0 V l'operazionale arriva a circa 4,95 V.
- **Uscite VC e VD** del DAC: 0-2,048 V, senza protezione, di riserva.
- **Pull-up I2C** da 4,7 kΩ a 3,3 V a bordo: il DAC risponde anche senza moduli collegati.
- **Sonde LM35** su A6/A7 come nella v1.1 e anche su D2/D3, leggibili con il Wi-Fi acceso (ADC1). Serve il firmware nuovo.
- Schema disegnato con i fili, senza etichette di rete. Valori comuni con la v1.1 presi dalla BOM montata.

## Differenza trovata nella v1.1

Nei Gerber v1.1 il lato massa di C3, C4, C5, C6, C7 e C8 non è collegato a nulla: i filtri degli ingressi e dei
sensori di temperatura non lavorano. Nella 2.0 sono collegati a GND.

## Reset remoto

5-24 V su J18 accendono il fotoaccoppiatore U12, che spegne lo switching: la NanoHam resta spenta finché c'è tensione e
riparte quando si toglie. R36 e R37 limitano la corrente a circa 1,9 mA con 5 V e 11,4 mA con 24 V; D8 protegge
dall'inversione. Il comando è isolato dalla scheda (almeno 2,9 mm fra i due lati). Se il Nano è collegato via USB resta acceso.
Valori calcolati, da provare sul prototipo.

## Ingressi e filtri (nuovi nella 2.0)

Stessi rapporti dei partitori v1.1, quindi il firmware non cambia; resistenze 10 volte più alte per non caricare la
sorgente. Al posto dell'LM358 c'è l'MCP6002 (SOIC-8, stessa piedinatura): il suo ingresso assorbe circa 1 pA,
l'LM358 fino a centinaia di nA. È alimentato a 3,3 V, così l'uscita non può superare il limite del Nano.

| Ingresso | Partitore | Carico sulla sorgente (v1.1) | Tagli dei due poli | 50 Hz | 100 Hz | Assestamento all'1 % |
|---|---|---|---|---|---|---|
| A0 | 51k / 100k | 151 kΩ (15,1 kΩ) | 47 e 16 Hz | -14 dB | -24 dB | 50 ms |
| A1 | 887k / 100k | 987 kΩ (98,7 kΩ) | 18 e 16 Hz | -20 dB | -31 dB | 63 ms |
| A2, A3 | 402k / 100k | 502 kΩ (50,2 kΩ) | 20 e 16 Hz | -19 dB | -30 dB | 60 ms |

Valori calcolati, non misurati. Primo polo: 100 nF sul partitore (C17-C20). Secondo polo: 10 kΩ e 1 µF (C3-C6) sul pin
dell'ADC; il condensatore fornisce la carica del campionamento. Le sonde LM35 hanno solo il secondo polo (C7, C8).
Con 10 kΩ e 100 nF il taglio era 159 Hz, circa -0,4 dB a 50 Hz.

## Prototipo: 2 schede

JLCPCB: 5 circuiti, 2 montati. Stima circa 115 $ più spedizione, IVA e Nano, da confermare con il preventivo.
Le spine e gli altri pezzi sono in `produzione/NanoHam-2.0-da-comprare-a-parte.csv`.

## Verificato

- ERC e DRC con KiCad 9.0.9: nessun errore elettrico, tutto collegato, PCB e schema coincidono. Restano avvisi di serigrafia e di libreria.
- Gerber e fori riletti e confrontati con le reti: 92 reti, nessuna interrotta, nessuna in corto, nessuna piazzola senza rame.
- Piazzole e rotazioni di ogni pezzo con codice confrontate con la libreria JLCPCB/EasyEDA.
- Contatti dei relè ad almeno 0,6 mm dalla massa. Il QR code si legge dal Gerber del retro.

## Da controllare prima dell'ordine e sul prototipo

- [ ] Anteprima di montaggio JLCPCB: rotazioni, soprattutto U7, U8, U10, U12, K1, K2, Q1, Q2 e diodi.
- [ ] Disponibilità di C13585, C14663 e delle basi C441355-C441358 e C441360; prezzo del 4 strati a queste misure.
- [ ] Portafusibile C3131 e verso dei morsetti confrontati con i pezzi veri.
- [ ] A banco: 5 V sotto carico, temperatura di U7 e U8, reset, relè, ingressi, uscite DAC, filtri.

`produzione/` contiene Gerber, BOM, posizioni e la lista dei pezzi da comprare a parte (spine, zoccoli del Nano, fusibile, ponticelli).

## Rigenerare

`gen/rigenera.sh` ricrea schema e PCB; `FREEROUTING=freerouting.jar gen/rigenera.sh --sbroglia` rifà anche le piste.
Le modifiche fatte a mano in KiCad vengono sovrascritte.
