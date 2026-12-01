# nanoHam Console — Manuale d'uso

nanoHam Console è il programma per Windows che legge **una NanoHam** e mostra le sue misure: tensioni, correnti,
temperature, PTT e altri stati logici. Comanda anche le due uscite. La NanoHam arriva al PC in **fibra ottica**,
in **Wi-Fi** oppure in tutti e due i modi. Il programma registra le misure su file CSV e li **analizza** anche
dopo, su giorni interi. Tutto gira sul PC: non serve internet e non servono chiavi o account.

Questo manuale vale per la versione **0.6** e successive.

![La pagina Misure](docs/img/it/01-misure.png)

---

## Indice

1. [Cosa serve](#cosa-serve)
2. [Senza fibra: cavo USB-seriale diretto](#senza-fibra-cavo-usb-seriale-diretto)
3. [Installazione](#installazione)
4. [Prima configurazione](#prima-configurazione)
5. [Come è fatta la finestra](#come-è-fatta-la-finestra)
6. [Pagina Misure](#pagina-misure)
7. [Pagina Grafici](#pagina-grafici)
8. [Pagina Configurazione](#pagina-configurazione)
9. [Pagina Log](#pagina-log)
10. [Pagina Analisi](#pagina-analisi)
11. [Allarmi](#allarmi)
12. [Nome e numero di serie](#nome-e-numero-di-serie)
13. [Comandi dal monitor seriale USB](#comandi-dal-monitor-seriale-usb)
14. [Dove salva le impostazioni](#dove-salva-le-impostazioni)
15. [Problemi e soluzioni](#problemi-e-soluzioni)
16. [Riferimento rapido](#riferimento-rapido)

---

## Cosa serve

**Hardware**

| Pezzo | A cosa serve |
|---|---|
| NanoHam (Arduino Nano ESP32), hardware 1.1 o successivo | legge i sensori e manda le misure |
| Modulo fibra TEL0153 sulla NanoHam | trasmette le misure in fibra |
| Fibra ottica duplex SC-SC monomodale 9/125 (es. OS2) | collega NanoHam e PC, isolati e immuni alla RF |
| Secondo modulo TEL0153 vicino al PC | riceve la fibra |
| Cavo USB-seriale a 3,3 V (es. Waveshare USB TO TTL con FT232RNL) | porta la fibra nel PC come porta COM |
| In alternativa: rete Wi-Fi a 2,4 GHz | la NanoHam entra nella rete di casa o della stazione |
| Senza fibra: lo stesso cavo USB-seriale a 3,3 V, attaccato direttamente alla NanoHam | vedi [Senza fibra](#senza-fibra-cavo-usb-seriale-diretto) |

La fibra è la scelta migliore vicino ai trasmettitori, perché è immune alla RF e tiene la NanoHam isolata dal PC.
Il Wi-Fi è comodo quando il PC è lontano o in un'altra stanza.

**Software**

- Windows 10 o 11, a 64 bit. Python non serve.
- Il firmware della NanoHam con il Wi-Fi e la ricerca reti, dal 1° dicembre 2026 in poi. Senza Wi-Fi nel firmware
  la fibra funziona lo stesso, ma la parte Wi-Fi resta vuota.

---

## Senza fibra: cavo USB-seriale diretto

**Con la fibra il convertitore Waveshare serve sempre**: collega il TEL0153 lato PC alla USB del PC.
**Senza fibra serve solo per la [prima configurazione](#prima-configurazione)**: la NanoHam nuova non ha una rete
Wi-Fi, e nome della rete e password le arrivano dal PC via cavo. In alternativa al convertitore va bene anche la USB
della NanoHam. Dopo, la NanoHam si collega da sola al Wi-Fi a ogni accensione e il cavo si stacca.

Chi non vuole la fibra collega la NanoHam al PC con un cavo USB-seriale a 3,3 V, lo stesso che si usa lato PC con
la fibra: il **Waveshare USB TO TTL (D)**, con chip FTDI FT232RNL. Va bene anche un altro cavo USB-seriale a 3,3 V,
ma questo è quello provato. Si trova per esempio su Amazon: <https://www.amazon.it/dp/B0CTK7YZQK>.

![Waveshare USB TO TTL (D)](docs/img/waveshare-usb-ttl.jpg)

Il cavo prende il posto del modulo TEL0153 sulla NanoHam, sugli stessi pin. Il TEL0153 va staccato, perché due
dispositivi sugli stessi pin non funzionano.

| cavo Waveshare | NanoHam |
|---|---|
| selettore **3V3** (mai 5V) | |
| GND (nero) | GND |
| TXD (verde) | D0 (RX) |
| RXD (blu) | D1 (TX) |
| VCC (rosso) | **non collegarlo**: la NanoHam ha la sua alimentazione |

- TX e RX si incrociano: il TXD del cavo va all'RX della NanoHam (D0) e viceversa.
- Il selettore deve stare su **3V3**: i pin della Nano ESP32 non reggono i 5 V.
- I colori dei fili sono quelli stampati sul cavo: controllali sull'etichetta del tuo.
- Per il programma è uguale alla fibra: il cavo FTDI viene trovato da solo e lo stato è **LINK OPTICAL**.
- Senza fibra il PC e la NanoHam non sono più isolati (la massa è in comune) e il cavo raccoglie la RF. Vicino ai
  trasmettitori usa un cavo corto, oppure il Wi-Fi.

**La USB della Nano ESP32 non serve per leggere le misure**: si usa per la prima configurazione, per caricare il firmware e per la calibrazione. Aprire e chiudere quella porta può lasciare la scheda ferma nel bootloader (compare un'altra porta COM): basta premere una volta il tasto reset.

---

## Installazione

1. Apri la pagina delle versioni: <https://github.com/IZ0JNY/nanoHam/releases>.
2. Scarica **nanoHamConsole-Setup-<versione>.exe**.
3. Aprilo. Windows può dire «Windows ha protetto il PC», perché il programma non è firmato: premi
   **Ulteriori informazioni → Esegui comunque**.
4. Segui l'installazione. Non servono i diritti di amministratore. Trovi il programma nel menu Start e, se lo
   chiedi, sul Desktop.

C'è anche **nanoHamConsole.exe**, la versione portatile: si apre senza installare, per esempio da una chiavetta.

Per aggiornare installa la versione nuova sopra la vecchia. Impostazioni, grafici e log restano.
Chi aveva il vecchio «NanoHam PC» lo trova sostituito; le sue impostazioni vengono copiate da sole.

---

## Prima configurazione

Si fa una volta sola, con la NanoHam accesa e alimentata. Prima installa nanoHam Console (vedi [Installazione](#installazione)).

**1. Collega la NanoHam al PC.** Scegli una delle tre strade:

| Hai… | Collega |
|---|---|
| **la fibra** | TEL0153 sulla NanoHam → fibra → TEL0153 lato PC → convertitore Waveshare → USB del PC. Con la fibra il convertitore serve sempre. |
| **niente fibra, il convertitore Waveshare** | il convertitore direttamente sui pin D0/D1 della NanoHam (vedi [Senza fibra](#senza-fibra-cavo-usb-seriale-diretto)) |
| **niente fibra, niente convertitore** | il cavo USB della Nano ESP32: vai al punto **6** |

**2. Apri nanoHam Console.** Il programma cerca da solo il convertitore (FTDI, CP210x, CH340, Prolific) e lo apre.
Dopo qualche secondo in alto a sinistra compare **LINK OPTICAL** in verde e arrivano le misure.
Se non succede, vai in **Configurazione → Collegamento**, scegli la porta COM del convertitore e premi **Connetti**.

**3. Dai un nome alla NanoHam.** In **Configurazione → NanoHam** scrivi il **Nome** (es. `10GHz`) e premi
**Salva e manda alla NanoHam**. Il nome resta salvato nella scheda: ogni PC la riconosce così. Lì vedi anche il
**Codice di fabbrica**, il numero di serie.

**4. Metti la NanoHam in rete** (se vuoi il Wi-Fi):

1. In **Collegamento** clicca **Fibra e Wi-Fi**.
2. Premi **Cerca reti**: dopo qualche secondo compaiono le reti che vede la NanoHam, la più forte in alto, con le
   tacche del segnale. Clicca la tua (solo 2,4 GHz).
3. Scrivi la **Password** della rete.
4. Scrivi il **Nome in rete** (es. `nanoham-10g`): il PC la troverà come `nanoham-10g.local`.
5. Premi **Salva e manda alla NanoHam**. Compare «Salvato e mandato alla NanoHam».
6. Dopo una decina di secondi, sotto, compare «Collegata a «tua rete»» con il segnale, e in alto lo stato diventa
   **LINK OPTICAL + Wi-Fi**.

**5. Scegli come restare.**

- **Con la fibra**: lascia **Fibra e Wi-Fi** (questo PC legge la fibra, un altro PC può leggerla in Wi-Fi) oppure
  scegli **Fibra ottica** per spegnere il Wi-Fi della NanoHam.
- **Senza fibra, con il convertitore**: clicca **Wi-Fi**, premi **Salva e manda alla NanoHam** e conferma. Il PC
  passa da solo al Wi-Fi: lo stato diventa **LINK Wi-Fi**. Ora puoi staccare il convertitore dalla NanoHam.

**6. Senza fibra e senza convertitore: dalla USB della NanoHam.**

1. Collega la USB della Nano ESP32 al PC e apri il monitor seriale dell'IDE Arduino (115200 baud, fine riga «a capo»).
2. Scrivi, uno alla volta:
   ```
   WIFI SSID tua-rete
   WIFI PASS tua-password
   WIFI NAME nanoham-10g
   LABEL 10GHz
   WIFI MODE WIFI
   WIFI
   ```
   L'ultimo mostra lo stato: dopo qualche secondo deve dire che è collegata, con l'indirizzo IP.
3. Chiudi il monitor e stacca la USB. Se la NanoHam non trasmette più (sulla Nano compare un'altra porta COM),
   premi **una volta** il tasto reset.
4. In nanoHam Console, **Configurazione → Collegamento**: clicca **Wi-Fi**, scrivi la stessa **Rete** e lo stesso
   **Nome in rete**, lascia vuota la password e premi **Salva e manda alla NanoHam**.
5. Dopo qualche secondo lo stato diventa **LINK Wi-Fi**. Se il PC non trova `nanoham-10g.local`, scrivi in
   **Indirizzo IP** quello che ha mostrato il comando `WIFI`.

Da qui in poi la NanoHam si ricollega da sola alla rete a ogni accensione. Il convertitore o la USB servono di
nuovo solo per cambiare rete quando quella salvata non c'è più.

---

## Come è fatta la finestra

- **Colonna a sinistra**: nome della NanoHam, stato del collegamento, numero di serie (S/N), versione e lingua.
- **Linguette in alto**: Misure, Grafici, Configurazione, Log, Analisi.
- **Titolo della finestra**: il nome della NanoHam; con un allarme attivo comincia con **ALLARME** e l'elenco.

**Stato del collegamento**

| Stato | Colore | Significato |
|---|---|---|
| LINK OPTICAL | verde | i dati arrivano dalla fibra |
| LINK OPTICAL + Wi-Fi | verde | i dati arrivano dalla fibra e la NanoHam è collegata anche alla rete Wi-Fi (un altro PC la può leggere lì) |
| LINK Wi-Fi | verde | i dati arrivano dal Wi-Fi |
| NO DATA | arancio | porta aperta ma niente dati da più di 1 s: fibra, moduli o NanoHam |
| ERRORE | rosso | porta COM non apribile, o NanoHam non raggiungibile in rete; riprova ogni 2 s |
| NO PORTA | grigio | nessuna porta o indirizzo scelto |
| SPENTA | grigio | la NanoHam è disattivata in Configurazione («Accesa» tolta) |

---

## Pagina Misure

In alto c'è il riquadro **Stato del link**:

- come arrivano i dati: «Fibra ottica · COM9» oppure «Wi-Fi · nanoham-10g.local:4000»;
- righe al secondo, righe buone e righe scartate (una riga scartata è un byte disturbato: poche sono normali);
- lo stato del Wi-Fi della NanoHam: collegata, IP, segnale in dBm.

Sotto c'è una **tessera per ogni canale attivo**:

- **canali analogici**: valore grande, unità, barra rispetto al fondo scala e soglie sotto. L'etichetta in
  azzurro (es. «15 bit») si sceglie in Configurazione;
- **canali logici** (PTT, ingressi): una pastiglia con il testo dello stato (es. TX / RX) e quando va in allarme;
- una tessera in **allarme** diventa rosa con il bordo rosso e la scritta «ALLARME: …».

Nella sezione **Uscite** ci sono OUT1 (GPIO 4) e OUT2 (GPIO 5) con i pulsanti **ON** e **OFF**. Lo stato è quello
che la NanoHam conferma (canali CH21 e CH22): se la conferma non arriva compare «?». All'accensione della NanoHam
le uscite sono spente.

Il numero di tessere per riga si sceglie in Configurazione («Tessere per riga»).

---

## Pagina Grafici

![La pagina Grafici](docs/img/it/02-grafici.png)

Ogni grafico mostra gli **ultimi minuti** di alcuni canali. In alto scegli quanti: 1, 5, 15, 30 o 60. Gli orari
sono in UTC.

All'inizio c'è un grafico per unità (kV, V, °C, A, stati) con i canali attivi.

**Tipo di grafico**: in alto a destra di ogni grafico ci sono i pulsanti del tipo; il tipo scelto è rosso.

| Tipo | Quando usarlo |
|---|---|
| **Linee** | il normale, per tensioni e correnti |
| **Gradini** | il valore resta fermo fino al successivo: per stati e valori che cambiano a scatti |
| **Punti** | per vedere ogni misura, senza unire i punti |
| **Area** | come Linee ma riempito: si vede bene quanto sale una temperatura |
| **Barre** | il periodo diviso in 40 colonne, ognuna è la media. Per PTT e ingressi è la parte di tempo in ON |

**⚙ Impostazioni** apre la riga di quel grafico in Configurazione e la fa lampeggiare.

Sotto ogni grafico c'è la legenda. Un canale senza dati è grigio con la scritta «nessun dato». Gli stati logici
di più canali nello stesso grafico sono leggermente sfalsati, così non si coprono.

---

## Pagina Configurazione

La pagina è lunga: scorre con la rotella del mouse.

### NanoHam

![Configurazione: NanoHam e collegamento](docs/img/it/03-config-collegamento.png)

- **Nome**: il nome della NanoHam (es. 10GHz, 47GHz, Pippo). Massimo 24 caratteri, senza virgole. Viene salvato
  anche nella NanoHam, vedi [Nome e numero di serie](#nome-e-numero-di-serie).
- **Accesa**: togli la spunta per non leggere la NanoHam (stato SPENTA).
- **Codice di fabbrica**: il numero di serie del chip, letto dalla NanoHam.

### Collegamento

Qui si sceglie in un posto solo come la NanoHam trasmette e come il PC la legge.

| Scelta | La NanoHam trasmette | Il PC legge |
|---|---|---|
| **Fibra ottica** | solo in fibra, Wi-Fi spento | la porta COM |
| **Wi-Fi** | solo in Wi-Fi; la fibra non trasmette ma accetta i comandi | la rete |
| **Fibra e Wi-Fi** | in tutti e due | la porta COM; in Wi-Fi la può leggere un altro PC |

**Fibra**

- **Porta COM**: l'elenco delle porte. Il cavo della fibra riconosciuto è segnato «cavo della fibra».
- **Connetti**: apre subito la porta scelta. Se la NanoHam era su «Solo Wi-Fi», il programma passa a «Fibra e Wi-Fi»
  e glielo dice via Wi-Fi, così la fibra torna a trasmettere senza perdere il Wi-Fi.
- **Aggiorna**: rilegge le porte (dopo aver attaccato il cavo).

La velocità è fissa a 115200 baud: non c'è niente da impostare.

Quando il PC legge la fibra, «Fibra ottica» e «Fibra e Wi-Fi» valgono appena li clicchi: non serve «Salva». «Wi-Fi» invece si conferma con «Salva e manda alla NanoHam». Mentre legge la fibra, il programma controlla che la NanoHam abbia il Wi-Fi acceso o spento come scelto qui. Se non è così glielo dice da solo, dalla fibra, entro una decina di secondi.

**Wi-Fi**

- **Rete (SSID)** e **Cerca reti**: la NanoHam cerca le reti intorno a lei. La lista mostra il segnale che riceve
  lei (dBm, tacche e una parola: ottimo, buono, discreto, debole, molto debole), la più forte in alto, e se la rete
  è protetta o aperta. Un clic sceglie la rete. Solo reti a 2,4 GHz.
- **Password**: vuota = resta quella già salvata nella NanoHam. Quando la NanoHam ha già una rete, il campo lo
  scrive («già salvata: lascia vuoto»).
- **Nome in rete**: lettere, cifre e «-», massimo 24. La NanoHam si chiama poi `<nome>.local`. Con più NanoHam
  usa nomi diversi (es. `nanoham-10g`, `nanoham-24g`).
- **Indirizzo IP (facoltativo)**: se il PC non trova `<nome>.local`, scrivi qui l'IP che vedi nella riga dello stato.

Quando la NanoHam è collegata compare il riquadro **Collegata a «rete»** con tacche, dBm, qualità del segnale, IP
e nome in rete.

**Salva e manda alla NanoHam** salva tutto sul PC e manda alla NanoHam solo quello che è cambiato (nome, modo,
rete, nome in rete, password). Se cambi solo il modo, rete e password restano quelle salvate. Per passare a
«Wi-Fi» la prima volta la NanoHam deve essere letta in fibra, perché il cambio si manda da lì.

**Se la fibra resta muta.** Con «Fibra e Wi-Fi» (e anche con «Fibra ottica», se la NanoHam ha una rete salvata),
quando dalla fibra non arriva niente per 6 secondi il PC prova il Wi-Fi. Se lì trova la NanoHam in un modo diverso
da quello scelto, glielo corregge e torna sulla fibra. Se anche il Wi-Fi tace, resta sulla fibra con i suoi
allarmi e riprova dopo 5 minuti.

### Canali

![Configurazione: canali](docs/img/it/04-config-canali.png)

Una riga per canale. **CH** è il numero che manda la NanoHam (riga `CH<n>,<valore>`).

| Campo | Cosa fa |
|---|---|
| CH | numero del canale |
| Nome | nome della misura (es. V Helix) |
| Tipo | **analog** (un numero) o **logic** (uno stato: ricevuto ≥ 0,5 = ON) |
| Unità | kV, V, A, °C… |
| Rapporto | valore mostrato = valore ricevuto × rapporto + offset. Con un partitore 1:10 davanti all'ingresso metti 10 |
| Offset | si somma dopo il rapporto |
| Decimali | cifre dopo la virgola |
| Fondo scala | dove la barra della tessera è piena |
| Allarme sotto / sopra | soglie; vuote = spente |
| Allarme NO DATA | allarme se il canale non manda niente per più di 1 s |
| Testo ON / OFF | per i canali logici (es. TX / RX) |
| Allarme se | per i logici: allarme quando lo stato è ON o OFF; vuoto = mai |
| Etichetta | testo in azzurro sulla tessera (es. 15 bit) |
| Attivo | il canale si mostra, si registra nel log e si può mettere nei grafici |
| Colore | colore della linea nei grafici; «auto» = colore automatico |
| Togli | toglie il canale |

Sotto la tabella:

- **Salva**: salva i canali.
- **Aggiungi canale**: una riga nuova.
- **Canali NanoHam**: rimette i 14 canali standard della NanoHam.
- **Tessere per riga**: quante tessere nella pagina Misure.
- **Finestra di allarme**: se spuntata, un allarme nuovo apre anche una finestra in primo piano.

**I canali standard della NanoHam**

| CH | Misura | Ingresso |
|---|---|---|
| 1 | V Helix (kV) | DFR1184 0x48, 0–10 V mostrati come 0–10 kV |
| 2 | V Master | Vread2, 0–24 V |
| 3 | V Slave | Vread3 (partitore 1:5, massimo ~16,5 V) |
| 4 | V Aux | Vread4 (partitore 1:5, massimo ~16,5 V) |
| 5 | T box | LM35 su A6 |
| 6 | T heatsink | LM35 su A7 |
| 7 | PTT (In 1) | ingresso logico 1 |
| 8 | In 2 | ingresso logico 2 |
| 9 | I A0 (ACS712) | sensore di corrente |
| 10 | I INA219 | corrente dall'INA219 (0x40) |
| 11–13 | ADC A/B | ingressi liberi dei DFR1184 |
| 14 | V INA219 | tensione dall'INA219 |
| 21–22 | stato OUT1 / OUT2 | conferma delle uscite (non si mostrano come tessere) |

Con il Wi-Fi acceso gli LM35 (CH5 e CH6) possono leggere male: sull'ESP32-S3 quell'ADC è condiviso con il Wi-Fi.

### Uscite

![Configurazione: uscite e grafici](docs/img/it/05-config-uscite-grafici.png)

Per OUT1 (GPIO 4) e OUT2 (GPIO 5): **Nome**, **Testo acceso**, **Testo spento** e **Mostra** (la tessera compare
nella pagina Misure). **Salva uscite** salva.

### Grafici

Una riga per grafico:

- **Titolo** e **Altezza** (in pixel, 120–1200);
- **Tipo**: Linee, Gradini, Punti, Area o Barre (lo stesso dei pulsanti sul grafico);
- **Togli**: toglie il grafico;
- le **caselle dei canali**: solo i canali attivi; quelli che ora non mandano dati hanno «nessun dato».

**Salva grafici** salva, **Aggiungi grafico** aggiunge una riga e ci porta sopra, **Grafici predefiniti** rimette
un grafico per unità.

### Lingua

In basso a sinistra: **Italiano** o **English**. Il programma si ridisegna subito.

---

## Pagina Log

![La pagina Log](docs/img/it/06-log.png)

Registra le misure su file CSV, che si aprono con Excel o LibreOffice.

- **Registra**: accende e spegne la registrazione.
- **Cartella**: dove vanno i file (pulsante «…» per sceglierla). Predefinita: `Documenti\NanoHam log`.
- **Ogni (s)**: una riga ogni quanti secondi (da 0,1 a 3600).
- **Salva**, **Apri cartella**.

Come sono fatti i file:

- un file al giorno (UTC): `nanoham_<nome>_<AAAAMMGG>.csv`;
- separatore «;», punto decimale;
- prima colonna `UTC` (data e ora), poi **una colonna per ogni canale attivo** (spunta «Attivo»), con il valore già
  scalato (o il testo dello stato per i logici), e in fondo `Allarmi` con gli allarmi attivi in quel momento;
- un canale senza dati ha la casella vuota.

Per togliere un canale dal file togli la sua spunta «Attivo». La registrazione continua anche con la finestra ridotta
a icona o su un'altra pagina.

---

## Pagina Analisi

![La pagina Analisi](docs/img/it/07-analisi.png)

Analizza i CSV salvati dal Log, anche molti giorni insieme, per vedere come si comporta la stazione nel tempo. I
calcoli li fa il programma sul PC: niente internet, niente chiavi.

**Aprire i file**

- **Apri file CSV…**: scegli uno o più file (Ctrl o Maiusc per sceglierne tanti).
- **Tutti i log della cartella**: prende tutti i CSV di una cartella.

I file possono essere di giorni diversi e in qualunque ordine. Il programma li mette in fila per ora, e una riga
presente in due file conta una volta sola. Anche file salvati di nuovo con Excel italiano (virgola decimale) vanno
bene.

**Grafico di tutto il periodo**

- **Canale**: scegli cosa vedere, oppure clicca una riga della tabella.
- Il grafico mostra il minimo e il massimo di ogni pixel, così anche un picco breve si vede.
- Le **trasmissioni** (PTT in TX) sono in rosa dietro la traccia.
- **Trascina** con il mouse per ingrandire un pezzo; **doppio clic** per tornare a tutto il periodo.
- Dove mancano i dati la linea si interrompe.

**Tabella per canale**: Min, Max, Media, Deviazione standard, **Tendenza al giorno** (con ⚠ se il canale si sposta
davvero nel tempo), numero di **Salti** improvvisi e percentuale di tempo **Senza dati**. Per i canali logici:
percentuale di tempo in ON e numero di volte.

**Riassunto scritto** (a destra), con queste parti:

![Il riassunto](docs/img/it/08-analisi-riassunto.png)

- **Periodo**: da quando a quando, righe, file, intervallo tra le righe; **buchi nei dati** (programma chiuso, PC
  spento, registrazione ferma) con il più lungo.
- **Misure**: per ogni canale media, minimo e massimo con data e ora, l'intervallo dove sta il 90% dei valori, e la
  media giorno per giorno.
- **Stati**: per PTT e ingressi, quanto tempo in ON, quante volte, durata media e massima.
- **Trasmissione**: dal PTT, numero di trasmissioni, parte di tempo in TX e durata; per ogni misura il valore in TX
  e in RX; per le **temperature** quanto salgono in media in ogni TX e al massimo.
- **Allarmi**: quali, per quanto tempo in tutto, il primo e l'ultimo.
- **Da guardare**: le cose strane trovate:
  - un canale che **sale o scende lentamente** (deriva), con quanto al giorno;
  - **salti improvvisi** (disturbo RF, contatto incerto o un evento vero), con il più grande;
  - un canale **fermo** sempre allo stesso valore (ingresso scollegato o sensore guasto?);
  - un canale **senza dati** in tutto il periodo;
  - una misura che **cambia con la trasmissione** (es. tensione che cala in TX).

**Esporta riassunto…** salva il testo in un file `.txt` (o `.md`), da tenere o da mandare per e-mail.

Quanto è veloce: tre giorni a una riga ogni 5 secondi si leggono in un paio di secondi. Un mese a una riga al
secondo richiede circa mezzo minuto.

---

## Allarmi

Un canale va in allarme quando:

- è sotto **Allarme sotto** o sopra **Allarme sopra**;
- è un canale logico nello stato scelto in **Allarme se**;
- non manda dati per più di 1 s e ha **Allarme NO DATA**.

Cosa succede con un allarme nuovo:

1. la tessera diventa rosa con il bordo rosso;
2. il PC fa un bip;
3. il titolo della finestra comincia con **ALLARME** e l'elenco;
4. se **Finestra di allarme** è spuntata, si apre una finestra in primo piano (un allarme nuovo si aggiunge a quella
   già aperta);
5. nel log la colonna «Allarmi» lo registra.

**All'avvio** e dopo **Connetti** gli allarmi restano spenti finché il collegamento non è in LINK da 5 secondi:
niente bip e niente finestre mentre il programma si collega. Dopo, se il collegamento cade, il NO DATA suona.

---

## Nome e numero di serie

- Il **codice di fabbrica** viene dal chip ESP32 della NanoHam (12 cifre esadecimali, es. `A0A9D30AF6E8`). Non
  cambia mai: è il **numero di serie**. Si vede nella colonna a sinistra (S/N) e in Configurazione.
- Il **nome** lo scegli tu (es. 10GHz, 47GHz, Pippo). Si salva **nella NanoHam**, così la riconosci su ogni PC:
  quando un PC la legge, prende il suo nome da lì.

---

## Comandi dal monitor seriale USB

La NanoHam si configura anche dal monitor seriale dell'IDE Arduino, a 115200 baud, con la USB della Nano ESP32:

| Comando | Cosa fa |
|---|---|
| `WIFI` | mostra lo stato del Wi-Fi |
| `WIFI SSID <rete>` | rete Wi-Fi |
| `WIFI PASS <password>` | password |
| `WIFI NAME <nome>` | nome in rete (`<nome>.local`) |
| `WIFI MODE FIBER` / `WIFI` / `BOTH` | solo fibra / solo Wi-Fi / tutti e due |
| `WIFI SCAN` | cerca le reti vicine |
| `LABEL <nome>` | nome della NanoHam |
| `OUT 1 1`, `OUT 1 0` | accende / spegne un'uscita |
| `CAL AUTO`, `CAL SHOW` … | calibrazione guidata dei canali |

**Attenzione**: sulla Nano ESP32, aprire e chiudere la porta USB con DTR acceso può lasciare la scheda in modalità
caricamento (compare come «USB JTAG/serial debug unit» su un'altra porta COM, e non misura). Basta premere **una
volta** il tasto reset. Per l'uso normale configura la NanoHam da nanoHam Console, in fibra o Wi-Fi.

Il protocollo completo (righe `CH<n>,<valore>`, `#WIFI`, `#ID`, `#SCAN`, comandi) è in
`control-board/GigaMeasureDisplay/PROTOCOLLO.md`.

---

## Dove salva le impostazioni

- Impostazioni: `%APPDATA%\nanoHamConsole\` (nome, collegamento, canali, uscite, grafici, log, lingua).
- Errori del programma: `%APPDATA%\nanoHamConsole\error.log`.
- Log CSV: la cartella scelta nella pagina Log (predefinita `Documenti\NanoHam log`).
- Nella NanoHam: modo, rete, password, nome in rete e nome della scheda.

Disinstallando il programma le impostazioni e i log restano.

---

## Problemi e soluzioni

| Cosa vedi | Cosa fare |
|---|---|
| **NO PORTA** al primo avvio | collega il cavo della fibra, poi Configurazione → Aggiorna → scegli la porta → Connetti |
| **ERRORE** sulla porta COM | la porta è usata da un altro programma (EMELab, monitor seriale, un'altra copia di nanoHam Console): chiudilo |
| **NO DATA** in fibra | la NanoHam è accesa? Fibra inserita bene nei due moduli? Se la NanoHam è su «Solo Wi-Fi» il programma lo corregge da solo via Wi-Fi in una ventina di secondi; altrimenti scegli «Fibra e Wi-Fi» e premi Salva e manda |
| **ERRORE «non raggiungibile in Wi-Fi»** | aspetta qualche secondo (la NanoHam si sta collegando o si è riavviata); se resta, scrivi l'IP in «Indirizzo IP (facoltativo)» e premi Salva e manda |
| La NanoHam non si collega alla rete | controlla rete e password; la NanoHam vede solo reti a 2,4 GHz; usa Cerca reti per vedere il segnale (sotto −80 dBm è debole) |
| **Cerca reti** dice «Nessuna risposta» | il firmware della NanoHam è vecchio: aggiornalo |
| CH5 / CH6 strani con il Wi-Fi acceso | è l'ADC condiviso con il Wi-Fi: usa «Fibra ottica» se ti servono le temperature precise |
| Dopo un aggiornamento del firmware la NanoHam non riparte | è rimasta in modalità caricamento: premi una volta reset |
| L'icona sul desktop è ancora la vecchia | installa di nuovo; se resta, Win+R → `ie4uinit.exe -show` → Invio |
| Windows blocca l'installazione | «Ulteriori informazioni» → «Esegui comunque» (il programma non è firmato) |
| Tante righe scartate | fibra sporca o piegata troppo, connettori non puliti, disturbo sul cavo USB-seriale |

---

## Riferimento rapido

- Fibra: 115200 baud, 8N1. Il cavo FTDI viene trovato da solo.
- Wi-Fi: porta TCP 4000, `<nome>.local`, un PC alla volta legge in Wi-Fi.
- Stati: LINK OPTICAL, LINK OPTICAL + Wi-Fi, LINK Wi-Fi, NO DATA, ERRORE, NO PORTA, SPENTA.
- Grafici: Linee, Gradini, Punti, Area, Barre; ⚙ Impostazioni porta alla riga del grafico.
- Log: un CSV al giorno in UTC, una colonna per canale attivo.
- Analisi: più CSV insieme, grafico con zoom, tabella, riassunto esportabile; tutto sul PC.

nanoHam Console · © Ivan De Cesaris IZ0JNY · licenza GPL-3.0-or-later ·
<https://github.com/IZ0JNY/nanoHam>
