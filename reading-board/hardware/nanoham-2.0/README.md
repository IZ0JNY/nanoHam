# NanoHam 2.0: progetto KiCad

![Fronte e retro](docs/scheda-100x80.png)

Scheda 100 × 80 mm, 4 strati: segnali sul fronte e sul retro, massa e +5 V interi sui due strati interni.
Si apre con KiCad 7 o successivo: `NanoHam-2.0.kicad_pro`. Schema: `docs/NanoHam-2.0-schema.pdf`.
Dove differisce dalla specifica `NANOHAM-2.0.md` (PR #11) vale questo documento.

- **Alimentazione** 9-15 V su J10, fusibile 5 × 20 mm da 1,6 A ritardato, switching AP63205 a 5 V 2 A (non isolato), poi AMS1117 a 3,3 V.
- **Morsetti a vite fissi** passo 5,08 mm (Kefa KF128) per READ1-4, IN1, IN2, Vin, uscite DAC e contatti dei due relè.
- **Pettini** da 2,54 mm per reset, sonde, I2C, 5 V, 3,3 V, UART, uscite digitali e test. Ogni pin ha la sua scritta sulla scheda.
- **Due relè** Omron G6K-2F-Y (D8 e D9): contatto pulito normalmente aperto, 1 A a 30 V, con TVS sul contatto.
- **Due ingressi digitali** (D6 e D7), ognuno con i poli IN e GND: contatto pulito con ponticello JP1/JP2 inserito, 3,3 V esterni con ponticello tolto.
- **Due uscite digitali** OUT1 e OUT2 (D4 e D5) a 3,3 V su pettine con GND accanto. Escono direttamente dal Nano: solo pochi mA, per un LED o l'ingresso di un modulo.
- **Sei LED di stato**: IN1, IN2, OUT1, OUT2, RL1, RL2. Quelli dei relè sono accesi quando la bobina è alimentata.
- **Due uscite DAC** 0-5 V: con l'alimentazione a 5,0 V l'operazionale arriva a circa 4,95 V.
- **I2C** con pull-up da 4,7 kΩ a bordo: il DAC funziona anche senza moduli collegati.
- **Sonde LM35** su A6/A7 come nella v1.1 e anche su D2/D3, leggibili con il Wi-Fi acceso (ADC1). Serve il firmware nuovo.
- Schema disegnato con i fili, senza etichette di rete. Valori comuni con la v1.1 presi dalla BOM montata.

## Differenza trovata nella v1.1

Nei Gerber v1.1 il lato massa di C3, C4, C5, C6, C7 e C8 non è collegato a nulla: i filtri degli ingressi e dei
sensori di temperatura non lavorano. Nella 2.0 sono collegati a GND.

## Ingressi IN1 e IN2

| Ponticello | Cosa si collega fra IN e GND | Attivo | Riposo | LED |
|---|---|---|---|---|
| Inserito (tensione interna) | contatto pulito, senza polarità | chiuso = basso (0 V) | aperto = alto (circa 3,2 V) | acceso a contatto chiuso |
| Tolto (tensione esterna) | segnale da 0 a 3,3 V, **massimo 3,3 V** | tensione presente = alto (circa 3,3 V) | assente o scollegato = basso | sempre spento |

Nei due modi il livello attivo è opposto: il firmware 2.0 e la Console devono permettere di scegliere il verso per ogni ingresso,
così "attivo" vale sempre 1. Con il ponticello il contatto porta circa 1,7 mA. Protezione: diodo ESD da 5 V sul morsetto,
10 kΩ e 100 nF verso il Nano. Valori calcolati.

## Sonde LM35

Ordine dei pin sulla scheda: 5V, GND, OUT, come nella v1.1. **Non è l'ordine dell'LM35 in TO-92**, che ha OUT al centro: va collegato
seguendo le scritte, non infilato direttamente.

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

## Verificato

- ERC e DRC con KiCad 9.0.9: nessun errore elettrico, tutto collegato, PCB e schema coincidono. Restano avvisi di serigrafia e di libreria.
- Gerber e fori riletti e confrontati con le reti: 90 reti, nessuna interrotta, nessuna in corto, nessuna piazzola senza rame.
- Piazzole e rotazioni di ogni pezzo con codice confrontate con la libreria JLCPCB/EasyEDA.
- Contatti dei relè ad almeno 0,5 mm dalla massa. Il QR code si legge dal Gerber del retro.

## Da controllare prima dell'ordine e sul prototipo

- [ ] Anteprima di montaggio JLCPCB: rotazioni, soprattutto U7, U8, U10, U12, RL1, RL2, Q1, Q2 e diodi.
- [ ] Disponibilità di C13585, C14663, C474952 e C474953; prezzo del 4 strati a queste misure.
- [ ] Verso dei morsetti KF128 nell'anteprima 3D: l'ingresso dei fili deve guardare il bordo (dedotto dal disegno EasyEDA). Portafusibile C3131 confrontato con il pezzo vero.
- [ ] A banco: 5 V sotto carico, temperatura di U7 e U8, reset, relè, ingressi, uscite DAC, filtri.

`produzione/` contiene Gerber, BOM, posizioni e la lista dei pezzi da comprare a parte per 2 schede (zoccoli del Nano, Nano, fusibile, ponticelli).

## Rigenerare

`gen/rigenera.sh` ricrea schema e PCB; `FREEROUTING=freerouting.jar gen/rigenera.sh --sbroglia` rifà anche le piste.
Le modifiche fatte a mano in KiCad vengono sovrascritte.
