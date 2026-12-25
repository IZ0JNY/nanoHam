# Protocollo UART reading board → GIGA

- Linea: UART 115200 baud, 8N1, attraverso i moduli in fibra ottica.
- Lato GIGA: `Serial1`, pin D0 (RX0) e D1 (TX0), serigrafati RX0/TX0 (non RX1/TX1, che sono Serial2).
- Una riga ASCII per misura, terminata da `\n` (il `\r` viene ignorato):

```
CH<n>,<valore>\n
```

- `n` = 1..4, `valore` = tensione letta all'ingresso ADC, 0..10 V, con punto decimale.
- Esempio: `CH1,7.532`
- La reading board manda ogni canale ogni 100 ms (o più spesso). Il display si aggiorna ogni 100 ms.
- Se un canale non riceve dati per 1 s il display mostra `-----` e `NODATA`.
- Con `DEMO 1` (default), finché non arrivano dati veri la GIGA genera un'onda 0..10 V di prova e mostra `DEMO`.

## Configurazione dei canali (lato GIGA)

Nella tabella `ch[]` di `GigaMeasureDisplay.ino`, per ogni canale:

| campo | significato |
|---|---|
| `name` | nome della misura |
| `unit` | unità mostrata |
| `scale` | rapporto di scala: valore mostrato = Vin × scale + offset |
| `offset` | offset in unità mostrate |
| `fullScale` | fondo scala della barra e dell'arco, in unità mostrate |
| `decimals` | decimali mostrati |
| `enabled` | canale attivo |

Esempio: partitore 10:1 davanti a una tensione 0..100 V → `scale = 10.0`, `unit = "V"`.
Il fondo scala della barra si calcola da solo (0..10 V × scale + offset).

## Prova senza la reading board

Collega un adattatore USB-seriale 3,3 V a D0 (RX0) e GND, apri un terminale a 115200
e scrivi `CH1,5.000` + Invio.

## Grafica

- Pannello sinistro: titolo "IZ0JNY TWT Power Supply", sottotitolo "optical insulated display",
  stato del link (LINK / DEMO / NO DATA) e una riga con barra a tutta larghezza per ognuno dei 4 canali.
- Pannello destro: indicatore ad arco a 270° del canale `METER_CH` (default CH1, 0..10 kV),
  traccia grigia e riempimento colorato proporzionale al valore, valore grande al centro con 3 decimali e simbolo di alta tensione con la scritta HIGH VOLTAGE.

## Test in loopback

Con `SELFTEST 1` la GIGA trasmette `CH1,5.000` su Serial1 (D1) ogni 100 ms.
Collegando il TX ottico del modulo della GIGA al suo stesso RX ottico (una sola fibra),
oppure D1 a D0 con un filo, il display deve passare a LINK e mostrare 5 kV.
Se succede, il lato GIGA (pin, modulo, software) è a posto.

## Cablaggio dei moduli in fibra (verificato il 2026-11-26)

| scheda | pin TX del modulo | pin RX del modulo |
|---|---|---|
| GIGA R1 | D0 (RX0) | D1 (TX0) |
| UNO R4 WiFi | D0 (RX) | D1 (TX) |

- Fibre incrociate: TX ottico della R4 → RX ottico della GIGA, TX ottico della GIGA → RX ottico della R4.
- VCC e GND di ogni modulo dalla propria scheda. Sul lato GIGA l'uscita del modulo verso D0 non deve superare 3,3 V.
- Dopo aver ricablato, spegni e riaccendi le schede.
- I LED dei moduli fissi indicano solo che la luce arriva (UART a riposo); lampeggiano quando passano dati.
- Se il display torna in DEMO e i LED dei moduli non lampeggiano, controlla prima i fili dupont su R4 pin 1 e GIGA pin 0: un contatto lento basta a interrompere il link. Per l'uso definitivo meglio connettori saldati o a vite.

## Canali e touch

| canale | nome | sorgente | unità | fondo scala |
|---|---|---|---|---|
| CH1 | V Helix | DFR1184, 0..10 V = 0..10 kV | kV | 10 |
| CH2 | V Master | nanoHam A1 (partitore 1:10), volt reali | V | 24 |
| CH3 | V Slave | nanoHam A2 (partitore 1:5), volt reali | V | 24 |
| CH4 | V Aux | nanoHam A3 (partitore 1:5), volt reali | V | 24 |

Toccando una riga a sinistra, l'arco a destra mostra quel canale (marcatore teal accanto alla riga).
Il simbolo HIGH VOLTAGE compare solo con V Helix.

## Canali in più e programma per PC

La NanoHam manda anche queste misure, con lo stesso formato; la GIGA le ignora (scarta `n > 4`):

| canale | nome | valore |
|---|---|---|
| CH5 | T box | °C (LM35 su A6) |
| CH6 | T heatsink | °C (LM35 su A7) |
| CH7 | In 1 | 0 o 1 (GPIO 6) |
| CH8 | In 2 | 0 o 1 (GPIO 7) |
| CH9 | I A0 | ampere (ACS712-30A su A0, 66 mV/A; 56 fino al firmware 0.6) |
| CH10 | I INA260 / I INA219 | ampere: INA260 (0x40 o 0x41, fino a 15 A, con segno) oppure INA219 (0x40, shunt 0,1 Ω) |
| CH11 | ADC A AIN2 | 0..10 V (DFR1184 0x48) |
| CH12, CH13 | ADC B AIN1, AIN2 | 0..10 V (secondo DFR1184 0x49, se montato) |
| CH14 | V INA260 / V INA219 | volt misurati dallo stesso modulo (INA260 fino a 36 V) |
| CH21, CH22 | Out 1, Out 2 | 0 o 1, stato delle uscite GPIO 4 e 5 |

Come nel firmware nanoHam_09: temperatura = volt al pin × 100 (LM35, 10 mV/°C), ingressi senza pull-up,
HIGH = 1. Valori ogni 100 ms. Il programma per PC in `pc-app/` legge qualsiasi `CH<n>` con nome, unità,
scala e soglie modificabili.

## Comandi verso la NanoHam

La fibra è bidirezionale. Dal PC (programma `pc-app/`) arrivano solo righe esatte:

```
OUT<n>,<0|1>\n      n = 1 (D4) o 2 (D5); sulla NanoHam 2.0 anche 3 (relè RL1, D8) e 4 (relè RL2, D9)
```

La NanoHam accende o spegne l'uscita e manda subito `CH21` / `CH22` con il nuovo stato. Ogni altra riga
viene scartata. All'accensione le uscite sono spente. La GIGA non manda nulla.

## Wi-Fi della NanoHam

La NanoHam può anche entrare nella rete Wi-Fi di casa. È un server TCP sulla porta 4000, con un client alla volta, e si
chiama `<nome>.local` (predefinito `nanoham.local`). Sul Wi-Fi passano le stesse righe `CH<n>,<valore>` e gli
stessi comandi `OUT<n>,<0|1>` della fibra.

Configurazione (righe esatte, dalla fibra o dal Wi-Fi; si salvano nella scheda):

```
WIFISSID,<rete>          al massimo 32 caratteri, anche con virgole e spazi
WIFIPASS,<password>      al massimo 63 caratteri
WIFINAME,<nome>          lettere, cifre e '-', al massimo 24: diventa <nome>.local
WIFIMODE,<FIBER|WIFI|BOTH>
```

- `FIBER`: solo fibra, Wi-Fi spento. È il valore predefinito.
- `WIFI`: solo Wi-Fi. La fibra non trasmette più, ma accetta ancora i comandi.
- `BOTH`: fibra e Wi-Fi insieme.

Dal monitor seriale USB: `WIFI SSID <rete>`, `WIFI PASS <password>`, `WIFI NAME <nome>`,
`WIFI MODE <FIBER|WIFI|BOTH>`, oppure `WIFI` da solo per vedere lo stato.

Ogni 5 s, e dopo ogni comando WIFI, la NanoHam manda una riga di stato su fibra e Wi-Fi:

```
#WIFI,<FIBER|WIFI|BOTH>,<OFF|NOSSID|CONNECTING|OK>,<ip>,<rssi dBm>,<nome>,<rete>
```

Ricerca delle reti vicine: `WIFISCAN` da fibra o Wi-Fi (dal USB `WIFI SCAN`). Dopo 2-5 s la NanoHam risponde,
la rete più forte per prima, un nome una volta sola, al massimo 20:

```
#SCAN,<n>
#NET,<rssi dBm>,<0 aperta|1 protetta>,<rete>     n righe; la rete è l'ultimo campo (può contenere virgole)
#SCANEND,<n>                                     n < 0: ricerca non riuscita (-1 troppo lunga, -2 rifiutata)
```

In modalità `FIBER` il Wi-Fi si accende solo per la ricerca e poi si rispegne. Le misure continuano.

Insieme allo stato arriva l'identità della scheda:

```
#ID,<codice>,<nome>      codice = 12 cifre esadecimali del chip ESP32 (numero di serie), nome = scelto dall'utente
LABEL,<nome>             verso la NanoHam: salva il nome (massimo 24 caratteri, senza virgole); dal USB «LABEL <nome>»
```

Le righe che iniziano con `#` sono informazioni, non misure: la GIGA le ignora.
Senza modulo in fibra la UART trasmette lo stesso, perché non c'è controllo di flusso: i dati si perdono senza
bloccare nulla. Sull'ESP32-S3 l'ADC2 (A4..A7) è condiviso col Wi-Fi, quindi con il Wi-Fi acceso gli LM35 su A6/A7
(CH5/CH6) possono leggere male.

## Scheda 1.1 o 2.0 (firmware 0.7.0)

Lo stesso firmware va sulle due schede. Il tipo si sceglie dalla nanoHam Console (o con `HW,20`) e resta salvato;
quello predefinito è 1.1. Con la 2.0 cambiano i partitori di A0-A3 (1,75 · 11 · 5,7 · 5,7), gli LM35 si leggono su D2/D3
e ci sono questi canali in più:

| canale | valore |
|---|---|
| CH23, CH24 | 0 o 1, stato dei relè RL1 e RL2 |
| CH25, CH26 | volt impostati sulle uscite DAC A e B (non misurati) |

I comandi della scheda finiscono con `*HH`: XOR dei byte prima di `*`, due cifre esadecimali maiuscole. Una riga disturbata
viene scartata, il PC la rimanda finché non vede la risposta. Dal monitor seriale USB si scrivono senza `*HH`.

```
HW,<11|20>                                     tipo di scheda
INPOL,<1|2>,<H|L>                              livello che vale "attivo" per IN1 / IN2
A0,<A|V>                                       CH9 in ampere (ACS712) o in volt all'ingresso READ1
DAC<A|B>,MAN,<volt>                            uscita a mano, 0-5 V
DAC<A|B>,PROP,<ch>,<in0>,<in1>,<out0>,<out1>   proporzionale a un canale CH1-CH20, fermo agli estremi
DAC<A|B>,THR,<ch>,<soglia>,<isteresi>,<sotto>,<sopra>
CALGET                                         chiede i coefficienti di calibrazione
CALRAW,<id>                                    per 10 s manda anche il valore grezzo del canale
CALSET,<id>,<gain>,<offset>,<aaaammgg>         salva: id = 1..4, 9 (A0 in volt), A, B (DAC);
                                               dal firmware 0.7.1 anche 5, 6 (temperature) e C (CH9 in ampere)
```

Esempio: `DACA,MAN,2.500` diventa `DACA,MAN,2.500*6C`. Risposte:

```
#HW,<11|20>,<firmware>,<DAC presente 0|1>,<IN1 H|L>,<IN2 H|L>,<A0 A|V>      ogni 5 s e dopo ogni comando
#INA,<260|219|0>                               sensore che manda CH10 e CH14, 0 = nessuno; ogni 5 s
#DAC<A|B>,...                                  come il comando, ogni 5 s e dopo ogni comando (solo 2.0)
#CAL<id>,<gain>,<offset>,<data>                dopo CALGET e CALSET
#RAW<id>,<valore>                              dopo CALRAW
```

- I valori di ingresso dei DAC sono quelli mandati nel canale (volt, °C, ampere), prima di rapporto e offset della Console.
- All'accensione relè e uscite sono spenti e i DAC a mano ripartono da 0 V. I modi `PROP` e `THR` sono salvati e riprendono da soli.
- Se il canale seguito da un DAC non arriva da 1 s, quell'uscita va a 0 V.
- Se cade il collegamento col PC, relè, uscite e DAC restano come sono.
- Verso degli ingressi predefinito: `H` sulla 1.1, `L` sulla 2.0 (contatto pulito, ponticello JP1/JP2 inserito).
- Ogni tipo di scheda ha la sua calibrazione salvata. Quella di CH5, CH6 e CH9 in ampere sta in un posto a parte: CH1..CH4 non cambiano.
- `CALRAW` vuole il numero del canale (9 per `C`), e `#RAW9` in ampere può essere negativo.
