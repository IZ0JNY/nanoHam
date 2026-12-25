# NanoHam 2.0: progetto KiCad (bozza)

![Proposta](docs/proposta-scheda.png)

Scheda 91 × 100 mm, 2 strati. Si apre con KiCad 7 o successivo: `NanoHam-2.0.kicad_pro`.

- **Primi 58 mm = v1.1**: ingressi, Nano, connettori e quattro fori nelle stesse posizioni dei Gerber del 18/11/2026.
- **Fascia nuova di 42 mm**: ingresso 10-24 V isolato (TRACO TEN 15-2411WI) con portafusibile 5 × 20 mm, reset remoto, morsetto uscite DAC, due fori non metallizzati.
- Isolamento: 3,4 mm tra il rame dell'ingresso e quello della scheda (regola DRC: almeno 2 mm). Il comando di reset è isolato da tutti e due.
- Sotto il TRACO passano solo i piani di massa e i tratti che arrivano ai suoi piedini, come chiede il datasheet.
- Schema disegnato con i fili, senza etichette di rete, come la v1.1.
- Valori non legati agli ingressi: quelli della BOM v1.1 montata, non quelli dello schema v1.1.
- Specifica: `reading-board/docs/NANOHAM-2.0.md` (PR #11).

## Differenza trovata nella v1.1

Nei Gerber v1.1 il lato massa di C3, C4, C5, C6, C7 e C8 non è collegato a nulla: i filtri degli ingressi e dei
sensori di temperatura non lavorano. Nella 2.0 sono collegati a GND.

## Reset remoto

5-24 V su J18 accendono il fotoaccoppiatore U12, che porta l'On/Off del TRACO a massa d'ingresso: la NanoHam resta spenta
finché c'è tensione e riparte quando si toglie. R36 e R37 (1,2 kΩ ciascuna) limitano la corrente a circa 1,6 mA con 5 V e
9,5 mA con 24 V; D8 protegge dall'inversione di polarità; C23 evita spegnimenti per disturbi RF. Il comando deve arrivare da un
apparato con alimentazione propria. Se il Nano è collegato anche via USB resta acceso. Valori calcolati, da provare sul prototipo.

## Ingressi e filtri (nuovi nella 2.0)

Stessi rapporti dei partitori v1.1, quindi il firmware non cambia; resistenze 10 volte più alte per non caricare la
sorgente. Al posto dell'LM358 c'è l'MCP6002-I/P (stesso contenitore e stessa piedinatura): il suo ingresso assorbe circa 1 pA,
l'LM358 fino a centinaia di nA. È alimentato a 3,3 V, così l'uscita non può superare il limite del Nano.

| Ingresso | Partitore | Carico sulla sorgente (v1.1) | Tagli dei due poli | 50 Hz | 100 Hz | Assestamento all'1 % |
|---|---|---|---|---|---|---|
| A0 | 51k / 100k | 151 kΩ (15,1 kΩ) | 47 e 16 Hz | -14 dB | -24 dB | 50 ms |
| A1 | 887k / 100k | 987 kΩ (98,7 kΩ) | 18 e 16 Hz | -20 dB | -31 dB | 63 ms |
| A2, A3 | 402k / 100k | 502 kΩ (50,2 kΩ) | 20 e 16 Hz | -19 dB | -30 dB | 60 ms |

Valori calcolati, non misurati. Primo polo: 100 nF sul partitore (C17-C20). Secondo polo: 10 kΩ e 1 µF (C3-C6) sul pin
dell'ADC; il condensatore fornisce la carica del campionamento. Le sonde LM35 hanno solo il secondo polo (C7, C8).
Con 10 kΩ e 100 nF il taglio era 159 Hz, circa -0,4 dB a 50 Hz.

## Prima di ordinare

- [x] Piedinatura del TRACO confrontata con il disegno del datasheet TEN 15WI (rev. 1 luglio 2026): i cinque piedini coincidono.
- [x] ERC con KiCad 9.0.9: nessun errore. Restano solo avvisi «simbolo diverso dalla libreria» (librerie KiCad 7 contro 9).
- [x] DRC con KiCad 9.0.9: nessun collegamento mancante, nessun corto, PCB e schema coincidono. Resta un errore di ingombro
  tra J7 e J11, che hanno la stessa distanza della v1.1.
- [x] Gerber, BOM e posizioni in `produzione/` (`gen/produzione.py`). Il TRACO e gli zoccoli del Nano sono esclusi: si saldano a mano.
- [ ] Portafusibile BLX-A (C3131): impronta presa dalla libreria EasyEDA, da confrontare con il pezzo.
- [ ] Rotazioni dei componenti da controllare nell'anteprima di JLCPCB.
- [ ] Conferma della disposizione.

## Rigenerare

`gen/rigenera.sh` ricrea schema e PCB; `FREEROUTING=freerouting.jar gen/rigenera.sh --sbroglia` rifà anche le piste.
Le modifiche fatte a mano in KiCad vengono sovrascritte.
