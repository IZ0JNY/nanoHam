# nanoHam Console

Programma per PC che legge una NanoHam 1.1 o 2.0 attraverso la fibra ottica, oppure in Wi-Fi, e ne comanda uscite, relè e DAC.
La pagina è come la scheda nanoHam di EMELab, ma senza setup e bande: una NanoHam sola, generica,
dove per ogni canale scegli il numero, il nome della misura, l'unità, il partitore e le soglie.

È una finestra Windows normale in Python (Tkinter, già incluso in Python): niente browser, niente
Streamlit. L'unico pacchetto in più è `pyserial`, per la porta COM. Il nucleo (`nanoham_pc/link.py`)
non ha interfaccia ed è lo stesso della scheda nanoHam di EMELab.

**Manuale d'uso completo:** [MANUALE.md](MANUALE.md) · [PDF](docs/nanoHam-Console-Manuale-IT.pdf)
**Full user manual (English):** [MANUAL.md](MANUAL.md) · [PDF](docs/nanoHam-Console-Manual-EN.pdf)
**Scarica / Download:** [ultima versione / latest release](https://github.com/IZ0JNY/nanoHam/releases/latest)

## Collegamento

![Banco di prova: NanoHam, due TEL0153, fibra SC duplex e display GIGA](docs/banco.jpg)

```
NanoHam (D0/D1) → TEL0153 → fibra SC duplex → TEL0153 → cavo USB-TTL 3,3 V → PC (porta COM)
```

Lato PC serve un secondo modulo DFRobot TEL0153 e un cavo USB-seriale a 3,3 V,
per esempio il Waveshare **USB TO TTL (D)** (FT232RNL):

![Waveshare USB TO TTL (D)](docs/adattatore.jpg)

| cavo Waveshare | TEL0153 lato PC |
|---|---|
| selettore **3V3** (non 5V) | |
| VCC (rosso) | VCC |
| GND (nero) | GND |
| TXD (verde) | RX del modulo |
| RXD (blu) | TX del modulo |

- TX e RX si incrociano: il TXD del cavo va all'RX del modulo e viceversa.
- Fibre incrociate anche fra i due moduli: TX ottico di uno nell'RX ottico dell'altro.
- Windows vede il cavo come una porta COM (in Gestione dispositivi, «Porte (COM e LPT)»).
  Se non compare, installa il driver FTDI VCP da ftdichip.com.
- I colori dei fili sono quelli stampati sul cavo: controllali sull'etichetta del tuo.

## Collegamento in Wi-Fi

In Configurazione, nel riquadro **Collegamento**, scegli una delle tre voci. Sotto compaiono solo i campi che servono:

| scelta | la NanoHam trasmette | il PC legge da |
|---|---|---|
| Fibra ottica | solo in fibra, Wi-Fi spento (predefinita) | porta COM |
| Wi-Fi | solo in Wi-Fi (la fibra non trasmette, ma accetta ancora i comandi) | rete, `<nome in rete>.local` oppure l'IP |
| Fibra e Wi-Fi | in tutti e due | porta COM (in Wi-Fi la può leggere un altro PC) |

Scrivi rete (SSID), password e nome in rete, poi premi **Salva e manda alla NanoHam**. Le impostazioni si salvano
sul PC e nella NanoHam, che si collega da sola. Lo stato (collegata, IP, segnale) compare nello stesso riquadro.
**Cerca reti** fa cercare le reti alla NanoHam stessa: la lista mostra il segnale che riceve lei (dBm e tacche,
la più forte in alto); un clic sceglie la rete. Serve il firmware con la ricerca reti.
Per passare a «Wi-Fi» la prima volta la NanoHam deve essere collegata in fibra, perché il cambio si manda da lì.

- Senza modulo in fibra la NanoHam funziona lo stesso: la seriale trasmette e i dati vanno persi.
- Con più NanoHam in rete dai a ciascuna un nome in rete diverso (es. `nanoham-10g`, `nanoham-24g`).
- Dal monitor seriale USB si configura anche con `WIFI SSID <rete>`, `WIFI PASS <password>`,
  `WIFI MODE BOTH`, `WIFI SCAN` (reti vicine); `WIFI` da solo mostra lo stato.
- La fibra resta la scelta migliore vicino ai trasmettitori, perché è immune alla RF. Con il Wi-Fi acceso gli LM35
  su A6/A7 (CH5/CH6) possono leggere male: sull'ESP32 quell'ADC è condiviso col Wi-Fi.

## Nome e numero di serie

Ogni NanoHam manda il **codice di fabbrica** del suo chip ESP32: 12 cifre esadecimali, che non cambiano mai e fanno da
numero di serie. Lo vedi in Configurazione e nella colonna di sinistra («S/N»). Il **nome** lo scegli tu (es. 10GHz,
47GHz, Pippo): si salva anche nella NanoHam, quindi la riconosci su qualsiasi PC. Dal monitor seriale USB:
`LABEL <nome>`.

## Scaricare (Windows, senza Python)

Dalla [pagina delle release](https://github.com/IZ0JNY/nanoHam/releases) (fino alla 0.4.0 si chiamava «NanoHam PC»: l'installer nuovo la sostituisce e tiene le impostazioni):

- **nanoHamConsole-Setup-x.y.z.exe**: installazione per il tuo utente (non serve l'amministratore), collegamenti
  nel menu Start e, se vuoi, sul Desktop; si disinstalla da Impostazioni → App. Le impostazioni restano.
- **nanoHamConsole.exe**: versione portatile, un file solo che si apre senza installare.

I file non sono firmati: la prima volta Windows può mostrare «PC protetto da Windows» → «Ulteriori
informazioni» → «Esegui comunque». Per firmarli basta aggiungere al repository i segreti `WINDOWS_CERT_PFX`
(il certificato .pfx in base64) e `WINDOWS_CERT_PASSWORD`: la compilazione su GitHub li firma da sola.

## Avvio da Python (Windows)

1. Installa Python 3.10 o più nuovo da python.org (spunta «Add Python to PATH»).
2. Doppio clic su **Avvia nanoHam Console.bat**: la prima volta installa `pyserial`, poi apre la finestra.
3. In Configurazione scegli la porta COM del cavo (es. `COM9 · USB Serial Port`) e premi Salva.

Da terminale, nella cartella `pc-app`:

```
python -m pip install -r requirements.txt
python -m nanoham_pc
```

Senza hardware scegli la porta **DEMO**: una NanoHam simulata, valori in arancione e la scritta
«DEMO: dati simulati». Anche le uscite funzionano in DEMO.

Se usi anche EMELab, non aprite la stessa porta COM con tutti e due i programmi.

## Pagine

- **Misure**: stato del link (LINK verde quando la fibra è collegata e arrivano dati; NO DATA / ERRORE / NO PORTA), una tessera per canale con valore,
  barra e soglie, e le due uscite con i pulsanti per accenderle e spegnerle. Bordo rosso e avviso quando
  un canale esce dalle soglie o resta senza dati: la tessera diventa rossa, suona un bip, il titolo della
  finestra mostra l'allarme e compare una finestra di avviso in primo piano (si spegne in Configurazione con
  «Finestra di allarme»). All'avvio, e dopo «Connetti», gli allarmi restano spenti finché il collegamento non è in LINK da 5 secondi. Le soglie sono «Allarme sotto» / «Allarme sopra» di ogni canale. Le misure degli ADC
  di precisione I2C (DFR1184) hanno l'etichetta «15 bit»; l'etichetta di ogni canale si cambia in Configurazione.
- **Controlli**: uscite e relè; le due uscite DAC (a mano, proporzionali a un canale, a soglia con isteresi); il verso di
  IN1/IN2 e il modo di lettura di READ1 (corrente ACS712 o tensione). Relè e DAC compaiono solo con la scheda 2.0.
- **Calibrazione**: si dà una tensione nota, si scrive il valore del Fluke, da 2 a 5 punti per canale. La Console calcola
  guadagno e offset, mostra l'errore che resta e li salva nella NanoHam. Vale per CH1-CH4, READ1 in volt e i due DAC.
  Dal firmware 0.7.1 anche per le temperature CH5 e CH6 e per la corrente CH9 (ACS712): lì basta un punto, che corregge lo
  scostamento (per la corrente, lo zero a carico staccato); con un secondo punto si corregge anche il guadagno.
- **Grafici**: gli ultimi 1–60 minuti, uno per unità (kV, V, °C, A, stati). Sopra ogni grafico si sceglie il
  tipo con un clic: Linee, Gradini, Punti, Area o Barre (media di 40 intervalli; per gli stati = quota del tempo
  in ON). «⚙ Impostazioni» apre la sua riga in Configurazione, dove si cambiano titolo, altezza e canali
  (si possono spuntare solo i canali attivi).
- **Analisi**: apre uno o più CSV salvati dal Log (anche di giorni diversi, o tutta la cartella) e li analizza sul
  PC, senza internet e senza chiavi. Grafico di tutto il periodo (trascina per ingrandire, doppio clic per tornare;
  le trasmissioni in rosa), tabella per canale (min, max, media, deviazione, tendenza al giorno, salti, dati
  mancanti) e un riassunto scritto: buchi nei dati, derive lente, salti improvvisi, sensori fermi o scollegati,
  quota di TX e numero di trasmissioni dal PTT, temperature in TX e in RX e quanto salgono in ogni TX, allarmi.
  «Esporta riassunto» lo salva in .txt.
- **Configurazione**: lingua (italiano / inglese), nome della NanoHam, scheda (1.1 o 2.0), collegamento (fibra o Wi-Fi), porta COM, baud, indirizzo Wi-Fi, il Wi-Fi della NanoHam; per ogni canale
  numero CH, nome, tipo, unità, rapporto del partitore, offset, decimali, fondo scala e soglie, in campi da
  scrivere; nomi e testi delle uscite; i grafici (titolo, altezza e i canali da spuntare); le tessere
  per riga. Tutto si salva in `%APPDATA%\nanoHamConsole\settings.json` e si ricarica all'avvio.
- **Log**: un CSV al giorno (UTC), separatore `;`, valori già scalati e allarmi attivi. Continua a
  registrare anche se cambi pagina.

Valore mostrato = valore ricevuto × rapporto + offset. Tipi di canale:

- `analog`: tensioni, correnti, temperature…
- `logic`: uno stato. Ricevuto ≥ 0,5 = ON. Testi a scelta (es. `TX` / `RX`) e allarme nello stato scelto.

## Canali della NanoHam

Li manda `reading-board/ReadingBoardADC/ReadingBoardADC.ino`. Nomi, unità e scale si cambiano dal programma.

| canale | predefinito | sorgente | valore |
|---|---|---|---|
| CH1 | V Helix (kV) | ADC di precisione DFR1184 0x48, AIN1 | 0..10 V |
| CH2 | V Master | A1, partitore 1:10 | volt reali |
| CH3 | V Slave | A2, partitore 1:5 | volt reali |
| CH4 | V Aux | A3, partitore 1:5 | volt reali |
| CH5 | T box | LM35 su A6 | °C |
| CH6 | T heatsink | LM35 su A7 | °C |
| CH7 | PTT (In 1) | ingresso logico GPIO 6 | 0/1 |
| CH8 | In 2 | ingresso logico GPIO 7 | 0/1 |
| CH9 | I A0 (ACS712) | ACS712-30A su A0 | ampere |
| CH10 | I INA219 o I INA260 | INA219 0x40 (shunt 0,1 Ω) o INA260 0x40 / 0x41 | ampere |
| CH11 | ADC A · AIN2 | DFR1184 0x48, AIN2 | 0..10 V |
| CH12 | ADC B · AIN1 | secondo DFR1184 0x49 (facoltativo) | 0..10 V |
| CH13 | ADC B · AIN2 | secondo DFR1184 0x49 (facoltativo) | 0..10 V |
| CH14 | V INA219 o V INA260 | tensione misurata dallo stesso modulo | volt |
| CH21 | (uscita 1) | stato di Out 1, GPIO 4 | 0/1 |
| CH22 | (uscita 2) | stato di Out 2, GPIO 5 | 0/1 |
| CH23, CH24 | (relè RL1, RL2) | solo 2.0, D8 e D9 | 0/1 |
| CH25, CH26 | DAC A, DAC B | solo 2.0, tensione impostata | volt |

Con la 2.0 CH1 parte come «ADC 1» in volt e CH2-CH4 come «READ2», «READ3», «READ4», CH7 come «In 1» con ON e OFF. Cambiando scheda, i nomi seguono solo
nei canali mai modificati.

La NanoHam riconosce da sola se sul bus c'è un INA219 o un INA260 e la Console adatta nome e fondo scala di CH10 e CH14
(15 A e 36 V con l'INA260), sempre solo se non li hai modificati.

Sulla 2.0 gli LM35 si leggono su D2/D3 e funzionano anche con il Wi-Fi acceso. Scheda, Controlli e Calibrazione
richiedono il firmware 0.7.0; con quello vecchio la 1.1 continua a funzionare come prima.

CH12 e CH13 partono spenti: attivali in Configurazione quando monti il secondo DFR1184
(selettori A1=0 A0=1, a scheda spenta). Un canale che non arriva per 1 s diventa `NO DATA`.

## Uscite

Out 1 = GPIO 4, Out 2 = GPIO 5, come nel firmware nanoHam_09 (HIGH = acceso). All'accensione della
NanoHam sono spente. Il PC manda nella fibra una riga:

```
OUT1,1     accende Out 1
OUT2,0     spegne Out 2
```

La NanoHam esegue e rimanda subito lo stato in CH21 / CH22 (poi ogni 100 ms). Se la conferma non arriva entro 0,3 s
il programma rimanda il comando, fino a 5 volte: sulla fibra un byte disturbato fa scartare la riga. La tessera dell'uscita mostra
lo stato **confermato dalla scheda**, non l'ultimo pulsante premuto: se resta «?», la NanoHam non risponde
(fibra di ritorno, firmware vecchio). Dal monitor seriale USB della NanoHam si comandano anche con `OUT 1 1`.

## Test

```
python -m pytest -q tests
```
