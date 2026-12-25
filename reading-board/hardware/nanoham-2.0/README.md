# NanoHam 2.0: progetto KiCad

![Fronte e retro](docs/scheda-100x80.png)

Scheda 100 × 80 mm, 4 strati: segnali sul fronte e sul retro, massa e +5 V interi sui due strati interni.
Si apre con KiCad 7 o successivo: `NanoHam-2.0.kicad_pro`. Schema: `docs/NanoHam-2.0-schema.pdf`.
Dove differisce dalla specifica `NANOHAM-2.0.md` (PR #11) vale questo documento.

- **Alimentazione** 9-15 V su J10, protezione da polarità invertita (Q3), fusibile 5 × 20 mm da 1,6 A ritardato, switching AP63205 a 5 V 2 A (non isolato), poi AMS1117 a 3,3 V.
- **Morsetti a vite fissi** passo 5,08 mm (Kefa KF128) per READ1-4, IN1, IN2, Vin, uscite DAC e contatti dei due relè.
- **Pettini** da 2,54 mm per reset, sonde, I2C, 5 V, 3,3 V, UART, uscite digitali e test. Ogni pin ha la sua scritta sulla scheda.
- **Due relè** Omron G6K-2F-Y (D8 e D9): contatto pulito normalmente aperto, 1 A a 30 V, con TVS sul contatto.
- **Due ingressi digitali** (D6 e D7), ognuno con i poli IN e GND: contatto pulito con ponticello JP1/JP2 inserito, segnale esterno da 3,3 a 24 V con ponticello tolto.
- **Due uscite digitali** OUT1 e OUT2 (D4 e D5) a 3,3 V su pettine con GND accanto, con 220 Ω in serie: in corto verso massa escono circa 14 mA e il Nano non si rovina.
  A 5 mA l'uscita scende a circa 2,1 V, quindi sono adatte a un LED, un fotoaccoppiatore o l'ingresso di un modulo.
- **Sei LED di stato**: IN1, IN2, OUT1, OUT2, RL1, RL2. Quelli dei relè sono accesi quando la bobina è alimentata.
- **Due uscite DAC** 0-5 V: con l'alimentazione a 5,0 V l'operazionale arriva a circa 4,95 V.
- **I2C** con pull-up da 4,7 kΩ a bordo: il DAC funziona anche senza moduli collegati.
- **Sonde LM35** su A6/A7 come nella v1.1 e anche su D2/D3, leggibili con il Wi-Fi acceso (ADC1). Serve il firmware nuovo.
- Schema disegnato con i fili, senza etichette di rete. Valori comuni con la v1.1 presi dalla BOM montata.

## Differenza trovata nella v1.1

Nei Gerber v1.1 il lato massa di C3, C4, C5, C6, C7 e C8 non è collegato a nulla: i filtri degli ingressi e dei
sensori di temperatura non lavorano. Nella 2.0 sono collegati a GND.

## Nano ESP32 a 5 V

Il Nano è alimentato a 5 V sul pin VIN, come nella v1.1 (verificato sullo schema e sui Gerber della v1.1). Arduino consiglia 6-21 V, ma il
regolatore a bordo del Nano è un MP2322, che lavora da 3 a 22 V e si avvia sotto 2,97 V. Per dare 3,3 V a 0,5 A gli bastano circa 3,7 V:
a 4,95 V resta oltre 1 V di margine. **Non serve modificare la scheda.** Il margine è calcolato dal datasheet; il Wi-Fi a piena potenza si prova sul prototipo.

## Limiti da conoscere

- **Vin invertita:** la scheda resta spenta e non si rovina, anche con la USB collegata. Q3 (AO4421, 60 V) conduce solo se Vin è positiva. In uso normale fa perdere
  circa 0,06 V a 1,3 A e scalda meno di 0,2 W. D11 serve solo per le sovratensioni. Valori simulati.
- **OUT1 e OUT2** sono protette dal corto verso massa, non da tensioni esterne: non collegarci 5, 12 o 24 V.
- **Solo USB collegata:** il Nano alimenta tutta la scheda a circa 4,6 V. Se si toglie Vin con la USB collegata, sui morsetti Vin possono restare circa 4 V.
- **Moduli I2C:** SDA e SCL devono restare a 3,3 V. Un modulo con pull-up verso 5 V non va collegato direttamente.

## Ingressi IN1 e IN2

| Ponticello | Cosa si collega fra IN e GND | Attivo | Riposo | LED |
|---|---|---|---|---|
| Inserito (tensione interna) | contatto pulito, senza polarità | chiuso = basso (0 V) | aperto = alto (circa 3,1 V) | acceso a contatto chiuso |
| Tolto (tensione esterna) | segnale da 3,3 a 24 V, **massimo 24 V** nominali (30 V di picco) | tensione presente = alto | assente o scollegato = basso | sempre spento |

Con il ponticello tolto da 2,5 V in su l'ingresso vale alto e sotto 0,8 V vale basso. Nei due modi il livello attivo è opposto: il firmware 2.0 e la Console
devono permettere di scegliere il verso per ogni ingresso, così "attivo" vale sempre 1. Con il ponticello il contatto porta circa 1,2 mA (LED compreso).

Protezione: 47 kΩ, BAV99 e altri 10 kΩ verso il Nano; a 24 V l'ingresso assorbe 0,7 mA. SMF33CA sul morsetto per gli impulsi. **24 V con il ponticello inserito per errore
non fanno danni:** lo Schottky D18/D19 non li lascia arrivare sul 3,3 V. Anche la tensione rovesciata è sopportata. L'ingresso segue il segnale in 7-8 ms, abbastanza da assorbire
i rimbalzi di un contatto. Valori simulati.

## Sonde LM35

Ordine dei pin sulla scheda: 5V, GND, OUT, come nella v1.1. **Non è l'ordine dell'LM35 in TO-92**, che ha OUT al centro: va collegato
seguendo le scritte, non infilato direttamente.

## Reset remoto

5-24 V su J18 accendono il fotoaccoppiatore U12, che spegne lo switching: la NanoHam resta spenta finché c'è tensione e
riparte quando si toglie. R36 e R37 limitano la corrente a circa 1,9 mA con 5 V e 11,4 mA con 24 V; D8 protegge
dall'inversione. Il comando è isolato dalla scheda (almeno 2,9 mm fra i due lati). Se il Nano è collegato via USB resta acceso.
Valori simulati, da provare sul prototipo.

## Ingressi e filtri (nuovi nella 2.0)

**I rapporti dei partitori non sono quelli della v1.1: il firmware 2.0 deve usare i fattori qui sotto.** L'ADC dell'ESP32-S3
misura bene fino a 2,9 V. Con i valori della v1.1 arrivavano 3,31 V a fondo scala su READ1 (oltre circa 4,4 V la lettura non era
affidabile), 3,04 V su READ2 e 2,99 V su READ3 e READ4.

| Ingresso | Fondo scala | Partitore | Fattore firmware (Vin = V ADC ×) | V all'ADC a fondo scala | Fattore v1.1 |
|---|---|---|---|---|---|
| READ1 (A0) | 5 V | 75k / 100k | **1,75** | 2,86 V | 1,51 |
| READ2 (A1) | 30 V | 1M / 100k | **11** | 2,73 V | 9,87 |
| READ3 (A2), READ4 (A3) | 15 V | 470k / 100k | **5,7** | 2,63 V | 5,02 |

Con resistenze all'1 % l'errore prima della taratura è entro ±2,3 % (±1 % su READ1); la taratura con lo strumento lo toglie. L'uscita
dell'operazionale non scende sotto circa 25 mV: sotto 0,05 V su READ1, 0,3 V su READ2 e 0,15 V su READ3/4 la lettura non è attendibile.

Le resistenze sono circa 10 volte più alte della v1.1 per non caricare la sorgente. Al posto dell'LM358 c'è l'MCP6002 (SOIC-8, stessa
piedinatura): il suo ingresso assorbe circa 1 pA, l'LM358 fino a centinaia di nA. È alimentato a 3,3 V, così l'uscita non può superare
il limite del Nano. Una tensione oltre il fondo scala (24 V, 48 V su READ2) o rovesciata fa scorrere meno di 0,3 mA: nessun danno.

| Ingresso | Carico sulla sorgente (v1.1) | Tagli dei due poli | 50 Hz | 100 Hz | Assestamento all'1 % |
|---|---|---|---|---|---|
| A0 | 175 kΩ (15,1 kΩ) | 37 e 16 Hz | -15 dB | -25 dB | 52 ms |
| A1 | 1,1 MΩ (98,7 kΩ) | 18 e 16 Hz | -20 dB | -31 dB | 63 ms |
| A2, A3 | 570 kΩ (50,2 kΩ) | 19 e 16 Hz | -19 dB | -30 dB | 61 ms |

Valori simulati, non misurati. Primo polo: 100 nF sul partitore (C17-C20). Secondo polo: 10 kΩ e 1 µF (C3-C6) sul pin
dell'ADC; il condensatore fornisce la carica del campionamento. Le sonde LM35 hanno solo il secondo polo (C7, C8).
Con 10 kΩ e 100 nF il taglio era 159 Hz, circa -0,4 dB a 50 Hz.

## Simulazioni (ngspice, 25 dicembre 2026)

| Blocco | Condizioni provate | Risultato |
|---|---|---|
| READ1-4 | 0-100 % del fondo scala, 24 V e 48 V, tensione rovesciata, disturbo a 50 Hz, 300 schede con tolleranze fra 25 e 85 °C | corretti i partitori (vedi sopra); sovratensioni senza danno |
| Sonde LM35 | gradino da 25 a 60 °C | 59,9 °C letti, assestamento 48 ms |
| DAC | carichi da 1 kΩ a 1 MΩ, capacità fino a 1 µF, tolleranze | massimo 4,95 V; la resistenza da 100 Ω toglie l'1 % con carico da 10 kΩ e il 9 % con 1 kΩ. Errore fino a circa ±5 % a 4 V prima della taratura, nel caso peggiore (riferimento, guadagno e offset dell'MCP4728) |
| IN1, IN2 | ponticello inserito e tolto, da 0 a 30 V, tensione rovesciata, scheda spenta, 24 V con ponticello inserito, da -20 a 85 °C, rimbalzi | livelli sempre validi; al Nano arrivano meno di 3,9 V attraverso 10 kΩ; il 3,3 V non sale |
| OUT1, OUT2 | a vuoto, 1 e 5 mA, corto verso massa | 3,06 V a 1 mA, 2,1 V a 5 mA, 14 mA in corto |
| Vin invertita | -9, -15 e -24 V, con e senza USB, inversione di colpo a condensatori carichi | Q3 resta aperto, corrente sotto 0,2 mA; nell'inversione di colpo Q3 assorbe circa 2 mJ e vede 23 V su 60 |
| Relè e LED | da 0 a 85 °C, 5 V e solo USB (4,6 V), disturbo di 60 µs all'accensione | scatto in circa 1 ms, garantito fino a 70 °C a 5 V e fino a 60 °C con la sola USB; nessuno scatto all'accensione |
| Reset | da 3,3 a 24 V, rovesciato, impulso di 100 ms | spegne già con 3,3 V, riparte da solo; rovesciato non fa nulla |
| Alimentazione | 9, 12 e 15 V, da 0,3 a 2 A, avvio e gradino di carico | 5 V pronti in circa 4 ms, ondulazione sotto 10 mV; con 2 A assorbe 1,3 A a 9 V e 0,8 A a 15 V |

Circuiti e risultati completi sono in `sim/`; `sim/tutte.sh` li ripete (serve ngspice). Resistenze, condensatori, filtri e partitori sono simulati con i valori veri. Operazionali, diodi, transistor, fotoaccoppiatore, bobina dei
relè e switching hanno modelli semplificati costruiti sui dati dei datasheet: la compensazione interna dell'AP63205 e l'induttanza della bobina
sono stime. Temperatura di U7 calcolata: circa +40 °C a 1,5 A e +60 °C a 2 A continui. Non simulati: Nano e Wi-Fi, disturbi irradiati,
stabilità dell'LM35 con cavi lunghi (Texas Instruments dichiara 50 pF senza accorgimenti), calore reale.

## Verificato

- ERC e DRC con KiCad 9.0.9: nessun errore elettrico, tutto collegato, PCB e schema coincidono. Restano avvisi di serigrafia e di libreria.
- Gerber e fori riletti e confrontati con le reti: 100 reti, nessuna interrotta, nessuna in corto, nessuna piazzola senza rame.
- Tutti i 375 piedini dello schema hanno la stessa rete sul PCB; valori e impronte coincidono.
- Piazzole, rotazioni, piedini e polarità di ogni pezzo con codice confrontati con la libreria JLCPCB/EasyEDA; relè e AP63205 anche con il datasheet.
- Correnti: ingresso su pista da 2,5 mm (4,6 A), 1,5 mm sui piedini di Q3, contatti dei relè 1,2 mm (2,7 A per 1 A nominale), condensatore d'ingresso a 2,8 mm da U7.
- Distinta, posizioni e scheda elencano gli stessi pezzi. Fori ad almeno 1,6 mm dal bordo, scritte dei connettori alte almeno 1 mm
  con tratto da 0,15 mm, come chiede JLCPCB; le sigle dei componenti sono alte 0,8 mm.
- DRC ripetuto con i limiti JLCPCB per 4 strati (piste, via, corone, fori, bordo, serigrafia): nessun errore.
- Piedini, indirizzi I2C e fattori di lettura confrontati con il firmware 0.7.0 (PR #15): coincidono.
- Contatti dei relè ad almeno 0,5 mm dalla massa. Il QR code si legge dal Gerber del retro.

Ultimo giro del 25/12/2026, dieci controlli dopo le tre protezioni: ERC e collegamenti, piedini dai datasheet dei codici esatti, polarità sullo schema,
simulazioni (più 2100 schede con tolleranze casuali su IN1/IN2), valori e limiti, Gerber contro schema, dimensioni e fori, piazzole di tutti i 137 pezzi
contro la libreria JLCPCB, polarità e scritte, regole JLCPCB e isolamento. Una correzione: le piazzole di D6, D7 (CESD5V0D3) e D9, D10, D14, D15 (SMF33CA)
erano corte per questi modelli, ora hanno le misure della libreria JLCPCB. Circuito, codici, posizioni e valori non cambiano.

## Da controllare prima dell'ordine e sul prototipo

- [ ] Anteprima di montaggio JLCPCB: rotazioni, soprattutto U7, U8, U10, U12, RL1, RL2, Q1-Q4 e diodi.
- [x] Disponibilità JLCPCB letta il 25 dicembre 2026: tutti i 50 codici sono disponibili. Due erano esauriti e sono stati sostituiti con pezzi equivalenti
  sulla stessa impronta: ESD3Z5V0 C727159 con CESD5V0D3 C22643, EL817S1(C)(TU) C183800 con EL817S1(C)(TU)-F C2912100. Va ricontrollata il giorno dell'ordine.
- [ ] Prezzo del 4 strati a queste misure.
- [x] Verso dei morsetti KF128: dal modello 3D del pezzo i fili entrano dal lato rivolto al bordo in tutti e dieci i morsetti. Un'occhiata all'anteprima resta utile.
- [ ] Portafusibile C3131 confrontato con il pezzo vero.
- [ ] A banco: Vin invertita, IN1/IN2 a 24 V, corto su OUT1/OUT2, 5 V sotto carico, temperatura di U7 e U8, reset, relè, ingressi, uscite DAC, filtri.

## Montaggio

JLCPCB monta e salda tutto, anche i pezzi passanti: morsetti, pin, portafusibile, prese LM35 e i due zoccoli del Nano (A1A e A1B nella distinta, C25503121).
A mano si inseriscono solo Nano, fusibile e i due ponticelli, senza saldare.

- Servizio: Economic PCBA, lato superiore. Tutti i 50 codici lo ammettono; per questo C9 è passato da C72522 (solo Standard) a C2895270, stessi valori e stesso contenitore.
  Per il 4 strati JLCPCB lo offre da 2 a 50 schede, spesse 1,6 mm e di colore verde.
- A1A e A1B non sono stampati sulla scheda, che porta la sigla A1: se il sito segnala sigle non trovate, sono queste due.

`produzione/` contiene Gerber, BOM, posizioni e la lista dei pezzi da comprare a parte per 2 schede (Nano, fusibile, ponticelli).

## Rigenerare

`gen/rigenera.sh` ricrea schema e PCB; `FREEROUTING=freerouting.jar gen/rigenera.sh --sbroglia` rifà anche le piste.
Le modifiche fatte a mano in KiCad vengono sovrascritte.
