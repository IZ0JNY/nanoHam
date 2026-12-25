# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Italian / English for nanoHam Console. The program is written in Italian; T() gives the English text when the
language is «en». A text missing from EN stays in Italian (better than an empty label)."""
from __future__ import annotations

LANG = "it"
LANGS = {"it": "Italiano", "en": "English"}

EN = {
    # window, tabs
    "misure in fibra ottica": "optical fiber measurements",
    "software progettato da Ivan IZ0JNY": "software designed by Ivan IZ0JNY",
    "versione": "version",
    "Misure": "Measurements", "Grafici": "Charts", "Configurazione": "Settings", "Log": "Log",
    "nanoHam Console — misure in fibra ottica": "nanoHam Console — optical fiber measurements",
    "ALLARME": "ALARM",
    # link
    "Stato del link in fibra": "Fiber link state",
    "dati in arrivo dalla fibra": "data arriving from the fiber",
    "porta aperta ma nessun dato da più di 1 s: controlla fibra, moduli TEL0153 e NanoHam":
        "port open but no data for more than 1 s: check fiber, TEL0153 modules and NanoHam",
    "porta COM non aperta": "COM port not open",
    "scegli la porta COM in Configurazione": "choose the COM port in Settings",
    "lettura spenta in Configurazione": "reading switched off in Settings",
    "riprovo ogni 2 s": "retrying every 2 s",
    "righe/s": "lines/s", "scartate": "discarded",
    "Fibra ottica": "Optical fiber",
    "DEMO: dati simulati, non sono misure vere": "DEMO: simulated data, not real measurements",
    "NO PORTA": "NO PORT", "ERRORE": "ERROR", "SPENTA": "OFF",
    # tiles
    "nessuna soglia": "no threshold", "nessun allarme": "no alarm", "allarme se": "alarm if",
    "Uscite": "Outputs",
    "nessuna conferma": "no confirmation",
    "confermato dalla NanoHam": "confirmed by the NanoHam",
    "Comando non mandato: la porta COM non è aperta.": "Command not sent: the COM port is not open.",
    "La NanoHam non viene letta: scegli la porta COM in Configurazione («DEMO» simula una NanoHam per provare il programma).":
        "The NanoHam is not being read: choose the COM port in Settings («DEMO» simulates a NanoHam to try the program).",
    # charts
    "Ultimi minuti": "Last minutes",
    "orari in UTC · grafici, titoli e canali in Configurazione": "times in UTC · charts, titles and channels in Settings",
    "Nessun grafico: la NanoHam non viene letta.": "No chart: the NanoHam is not being read.",
    "Nessun grafico: aggiungilo in Configurazione.": "No chart: add one in Settings.",
    "stati": "states", "valore": "value", "nessun dato": "no data",
    # settings
    "Lingua": "Language",
    "Nome della NanoHam": "NanoHam name",
    "Porta COM": "COM port", "Aggiorna": "Refresh", "Baud": "Baud", "Accesa": "On",
    "— nessuna —": "— none —", "DEMO · NanoHam simulata": "DEMO · simulated NanoHam",
    "NanoHam → TEL0153 → fibra → TEL0153 → cavo USB-TTL 3,3 V (es. Waveshare FT232RNL) → PC. Oppure in Wi-Fi: la NanoHam entra nella tua rete e il PC la legge su TCP (porta 4000). Protocollo: righe «CH<n>,<valore>» a 115200 baud, sempre: non c'è niente da impostare. Il programma manda alla NanoHam solo il comando delle due uscite e le impostazioni del Wi-Fi. Chiudi EMELab se usa la stessa porta.":
        "NanoHam → TEL0153 → fiber → TEL0153 → 3.3 V USB-TTL cable (e.g. Waveshare FT232RNL) → PC. Or over Wi-Fi: the NanoHam joins your network and the PC reads it over TCP (port 4000). Protocol: lines «CH<n>,<value>» at 115200 baud, always: nothing to set. The program sends the NanoHam only the command of its two outputs and the Wi-Fi settings. Close EMELab if it uses the same port.",
    "Canali": "Channels",
    "Per ogni canale: il numero CH che manda la NanoHam, il nome della misura e la sua unità. Valore mostrato = valore ricevuto × rapporto + offset: con un partitore 1:10 davanti all'ingresso metti rapporto 10. Soglie vuote = spente. Tipo «logic»: ricevuto ≥ 0,5 = ON, con i tuoi testi (es. TX / RX) e l'allarme nello stato scelto.":
        "For each channel: the CH number the NanoHam sends, the name of the measurement and its unit. Shown value = received value × ratio + offset: with a 1:10 divider in front of the input set ratio 10. Empty thresholds = off. Type «logic»: received ≥ 0.5 = ON, with your words (e.g. TX / RX) and the alarm in the chosen state.",
    "CH": "CH", "Nome": "Name", "Tipo": "Type", "Unità": "Unit", "Rapporto": "Ratio", "Offset": "Offset",
    "Decimali": "Decimals", "Fondo scala": "Full scale", "Allarme sotto": "Alarm below", "Allarme sopra": "Alarm above",
    "Allarme NO DATA": "NO DATA alarm", "Testo ON": "ON text", "Testo OFF": "OFF text", "Allarme se": "Alarm if",
    "Attivo": "Active", "Colore": "Colour", "Etichetta": "Label",
    "Salva": "Save", "Aggiungi canale": "Add channel", "Canali NanoHam": "NanoHam channels",
    "Tessere per riga": "Tiles per row", "Finestra di allarme": "Alarm window",
    "Rimettere i canali predefiniti della NanoHam?": "Put back the default NanoHam channels?",
    "compare due volte.": "appears twice.",
    "Salvato.": "Saved.",
    "OUT1 = GPIO 4, OUT2 = GPIO 5 (HIGH = acceso, spente all'accensione della NanoHam). Il PC manda «OUT<n>,<0|1>» nella fibra; la NanoHam conferma lo stato in CH21 / CH22.":
        "OUT1 = GPIO 4, OUT2 = GPIO 5 (HIGH = on, off when the NanoHam powers up). The PC sends «OUT<n>,<0|1>» over the fiber; the NanoHam confirms the state in CH21 / CH22.",
    "Testo acceso": "On text", "Testo spento": "Off text", "Mostra": "Show", "Salva uscite": "Save outputs",
    "Spunta i canali di ogni grafico. Il colore di ogni linea si sceglie nella colonna Colore dei canali.":
        "Tick the channels of each chart. The colour of each line is chosen in the Colour column of the channels.",
    "Titolo": "Title", "Altezza": "Height", "Aggiungi grafico": "Add chart", "Grafici predefiniti": "Default charts",
    "Salva grafici": "Save charts", "Togli": "Remove", "Grafico": "Chart",
    "Rapporto: deve essere un numero": "Ratio: must be a number",
    "non è un numero": "is not a number", "CH da 1 a 99": "CH from 1 to 99",
    # log
    "Registrazione su file CSV": "CSV file logging",
    "Un file per giorno (UTC), separatore «;», valori già scalati, con gli allarmi attivi. Si apre con Excel o LibreOffice. Registra anche con la finestra ridotta a icona.":
        "One file per day (UTC), «;» separator, scaled values, with the active alarms. Opens with Excel or LibreOffice. Keeps logging with the window minimised.",
    "Registra": "Log", "Cartella": "Folder", "Ogni (s)": "Every (s)", "Apri cartella": "Open folder",
    "Errore di scrittura": "Write error", "Sto scrivendo in": "Writing to",
    "Registrazione spenta.": "Logging off.", "In attesa di dati…": "Waiting for data…",
    "Impostazioni non salvate": "Settings not saved",
    # link section
    "cavo della fibra": "fiber cable", "Connetti": "Connect", "Collegamento a": "Connecting to",
    "Scegli la porta COM della fibra.": "Choose the COM port of the fiber.",
    "Nome": "Name", "Fibra ottica": "Optical fiber", "Codice di fabbrica": "Factory code",
    "Indirizzo IP (facoltativo)": "IP address (optional)",
    "Salva e manda alla NanoHam": "Save and send to the NanoHam",
    "spento": "off",
    "Cerca reti": "Find networks",
    "Cerco…": "Searching…",
    "Per cercare le reti la NanoHam deve essere collegata (stato LINK): le reti le cerca lei, col suo segnale.":
        "To find networks the NanoHam must be connected (LINK state): it searches them itself, with its own signal.",
    "La NanoHam sta cercando le reti (qualche secondo)…": "The NanoHam is looking for networks (a few seconds)…",
    "Nessuna risposta: aggiorna il firmware della NanoHam (serve la ricerca reti) e riprova.":
        "No answer: update the NanoHam firmware (network search needed) and try again.",
    "La NanoHam non vede nessuna rete Wi-Fi (solo 2,4 GHz).": "The NanoHam sees no Wi-Fi network (2.4 GHz only).",
    "Reti viste dalla NanoHam, la più forte in alto. Clicca per sceglierla:":
        "Networks seen by the NanoHam, strongest on top. Click one to choose it:",
    "ottimo": "excellent", "buono": "good", "discreto": "fair", "debole": "weak", "molto debole": "very weak",
    "aperta": "open", "protetta": "secured",
    "Linee": "Lines", "Gradini": "Steps", "Punti": "Points", "Area": "Area", "Barre": "Bars",
    "Impostazioni": "Settings", "Tipo": "Type",
    "Nessun canale attivo: attivali nella tabella Canali.": "No active channel: switch them on in the Channels table.",
    "Spunta i canali di ogni grafico (ci sono solo quelli attivi). Il tipo si cambia anche dalla pagina Grafici. Il colore di ogni linea si sceglie nella colonna Colore dei canali.":
        "Tick the channels of each chart (only the active ones are listed). The type can also be changed on the Charts page. The colour of each line is chosen in the Colour column of the channels.",
    "Analisi": "Analysis", "Analisi dei log salvati": "Analysis of saved logs",
    "Apri uno o più file CSV (anche di giorni diversi): il programma li unisce e cerca tendenze, salti, buchi nei dati, il comportamento in TX e RX e gli allarmi. Tutto sul PC, senza internet.":
        "Open one or more CSV files (also of different days): the program joins them and looks for trends, jumps, gaps in the data, the behaviour in TX and RX and the alarms. All on the PC, no internet.",
    "Apri file CSV…": "Open CSV files…", "Tutti i log della cartella": "All logs in a folder",
    "Esporta riassunto…": "Export summary…", "Esporta riassunto": "Export summary", "Canale": "Channel",
    "trascina sul grafico per ingrandire · doppio clic per tornare a tutto il periodo · in rosa le trasmissioni (TX)":
        "drag on the chart to zoom · double click for the whole period · transmissions (TX) in pink",
    "Media": "Mean", "Dev. std": "Std dev", "Tendenza/giorno": "Trend/day", "Salti": "Jumps", "Senza dati": "No data",
    "Apri i file CSV salvati dal Log per vedere qui il riassunto.": "Open the CSV files saved by the Log to see the summary here.",
    "File CSV di nanoHam Console": "nanoHam Console CSV files", "Tutti i file": "All files",
    "Cartella dei log": "Log folder", "Nella cartella non ci sono file CSV.": "There are no CSV files in the folder.",
    "Leggo i file…": "Reading the files…", "Analizzo…": "Analysing…", "Errore": "Error", "file": "files",
    "righe": "rows", "Prima apri i file CSV da analizzare.": "First open the CSV files to analyse.",
    "Testo": "Text", "Salvato": "Saved", "Nessun file aperto.": "No file open.",
    "Nessun dato in questo intervallo.": "No data in this interval.",
    "Password (già salvata: lascia vuoto)": "Password (already saved: leave empty)",
    "Collegata a": "Connected to", "segnale": "signal",
    "Il nome si salva anche nella NanoHam (es. 10GHz, 47GHz): così la riconosci su ogni PC. Il codice di fabbrica viene dal chip ed è il suo numero di serie.":
        "The name is saved in the NanoHam too (e.g. 10GHz, 47GHz), so you recognise it on any PC. The factory code comes from the chip and is its serial number.",
    "Password vuota = resta quella già salvata nella NanoHam. Il PC la cerca come <nome in rete>.local; se non la trova, scrivi l'IP che vedi qui sotto.":
        "Empty password = the one saved in the NanoHam stays. The PC looks for it as <network name>.local; if it is not found, type the IP shown below.",
    "La NanoHam trasmette solo in fibra, Wi-Fi spento. Il PC la legge dalla porta COM. Immune alla RF.":
        "The NanoHam transmits on the fiber only, Wi-Fi off. The PC reads it from the COM port. Immune to RF.",
    "La NanoHam trasmette solo in Wi-Fi (la fibra resta muta, ma accetta ancora i comandi). Il PC la legge in rete. Il cambio si manda dalla fibra: poi il PC passa da solo al Wi-Fi.":
        "The NanoHam transmits over Wi-Fi only (the fiber goes quiet but still takes commands). The PC reads it over the network. The change is sent over the fiber, then the PC moves to Wi-Fi by itself.",
    "La NanoHam trasmette in fibra e in Wi-Fi. Questo PC la legge dalla fibra; in Wi-Fi la può leggere un altro PC con nanoHam Console.":
        "The NanoHam transmits on fiber and Wi-Fi. This PC reads the fiber; another PC with nanoHam Console can read it over Wi-Fi.",
    "Nome: al massimo 24 caratteri, senza virgole.": "Name: at most 24 characters, no commas.",
    "Nome in rete: solo lettere, cifre e «-», al massimo 24.": "Network name: letters, digits and «-» only, at most 24.",
    "La NanoHam smetterà di trasmettere in fibra e il PC passerà al Wi-Fi. Continuare?":
        "The NanoHam will stop transmitting on the fiber and the PC will move to Wi-Fi. Continue?",
    "La NanoHam non ha confermato": "The NanoHam did not confirm", "Riprova.": "Try again.",
    "Salvato e mandato alla NanoHam.": "Saved and sent to the NanoHam.",
    "Salvato sul PC. La NanoHam non è collegata: premi di nuovo quando arrivano i dati.":
        "Saved on the PC. The NanoHam is not connected: press again when data arrives.",
    "In fibra: NanoHam → TEL0153 → fibra → TEL0153 → cavo USB-TTL 3,3 V → PC (115200 baud, fisso). In Wi-Fi: la NanoHam entra nella tua rete. Chiudi EMELab se usa la stessa porta COM.":
        "Fiber: NanoHam → TEL0153 → fiber → TEL0153 → 3.3 V USB-TTL cable → PC (115200 baud, fixed). Wi-Fi: the NanoHam joins your network. Close EMELab if it uses the same COM port.",
    # look
    "Le misure della NanoHam in fibra ottica o in Wi-Fi: tensioni, correnti, temperature, PTT e altri stati logici, e le due uscite.":
        "The NanoHam's measurements over optical fiber or Wi-Fi: voltages, currents, temperatures, PTT and other logic states, and its two outputs.",
    "Misure della NanoHam in fibra ottica e Wi-Fi": "NanoHam measurements over optical fiber and Wi-Fi",
    "Versione": "Version",
    # Wi-Fi
    "Stato del link": "Link state",
    "Collegamento": "Link", "Fibra ottica (porta COM)": "Optical fiber (COM port)",
    "Wi-Fi: indirizzo della NanoHam": "Wi-Fi: NanoHam address", "Porta TCP": "TCP port",
    "es. nanoham.local oppure l'IP, porta 4000": "e.g. nanoham.local or the IP, port 4000",
    "Wi-Fi della NanoHam": "NanoHam Wi-Fi",
    "Solo fibra": "Fiber only", "Solo Wi-Fi": "Wi-Fi only", "Fibra e Wi-Fi": "Fiber and Wi-Fi",
    "Modalità": "Mode", "Rete (SSID)": "Network (SSID)", "Password": "Password", "Nome in rete": "Network name",
    "Manda alla NanoHam": "Send to the NanoHam", "rete": "network",
    "Si manda dalla fibra (o dal Wi-Fi, ma cambiando rete il collegamento cade). La NanoHam lo salva e si collega da sola; il nome in rete diventa <nome>.local. Password vuota = resta quella salvata. «Solo Wi-Fi»: la fibra smette di trasmettere (accetta ancora i comandi). Con il Wi-Fi acceso gli LM35 su A6/A7 (CH5/CH6) possono leggere male: l'ESP32 usa lo stesso ADC.":
        "Send it over the fiber (or over Wi-Fi, but changing network drops the link). The NanoHam saves it and connects by itself; the network name becomes <name>.local. Empty password = the saved one stays. «Wi-Fi only»: the fiber stops transmitting (it still takes commands). With Wi-Fi on, the LM35s on A6/A7 (CH5/CH6) may read wrong: the ESP32 shares that ADC.",
    "dati in arrivo dal Wi-Fi": "data arriving over Wi-Fi",
    "collegata ma nessun dato da più di 1 s": "connected but no data for more than 1 s",
    "NanoHam non raggiungibile in Wi-Fi": "NanoHam not reachable over Wi-Fi",
    "scrivi l'indirizzo della NanoHam in Configurazione": "type the NanoHam address in Settings",
    "Wi-Fi spento": "Wi-Fi off", "manca la rete": "no network set", "si sta collegando": "connecting",
    "collegata": "connected",
    "Stato del Wi-Fi: nessuna risposta (NanoHam non letta, o firmware senza Wi-Fi).":
        "Wi-Fi state: no answer (NanoHam not read, or firmware without Wi-Fi).",
    "Scrivi il nome della rete Wi-Fi (SSID).": "Type the Wi-Fi network name (SSID).",
    "Con «Solo Wi-Fi» la fibra smette di trasmettere e questo programma non riceve più niente finché non scegli Wi-Fi come collegamento. Continuare?":
        "With «Wi-Fi only» the fiber stops transmitting and this program receives nothing until you choose Wi-Fi as the link. Continue?",
    "Invio…": "Sending…", "Salvato nella NanoHam.": "Saved in the NanoHam.", "Non confermato": "Not confirmed",
    # NanoHam 2.0: board type, controls, calibration
    "Controlli": "Controls",
    "Calibrazione": "Calibration",
    "Soglia": "Threshold",
    "Manuale": "Manual",
    "Proporzionale": "Proportional",
    "Ingresso da": "Input from",
    "Ingresso a": "Input to",
    "Uscita da (V)": "Output from (V)",
    "Uscita a (V)": "Output to (V)",
    "Isteresi": "Hysteresis",
    "Uscita sotto (V)": "Output below (V)",
    "Uscita sopra (V)": "Output above (V)",
    "ADC di precisione, AIN1": "precision ADC, AIN1",
    "Cosa calibrare": "What to calibrate",
    "Salva nella NanoHam": "Save in the NanoHam",
    "Togliere la calibrazione di questo canale e tornare ai valori nominali?":
        "Remove the calibration of this channel and go back to the nominal values?",
    "contatto chiuso (ponticello inserito)": "contact closed (jumper fitted)",
    "tensione presente, 3,3-24 V (ponticello tolto)": "voltage present, 3.3-24 V (jumper removed)",
    "ingresso basso (0 V)": "input low (0 V)",
    "ingresso alto (3,3 V)": "input high (3.3 V)",
    "corrente, sensore ACS712-30A": "current, ACS712-30A sensor",
    "tensione, 0-5 V": "voltage, 0-5 V",
    "La NanoHam non è collegata: i comandi partono solo con il link attivo.":
        "The NanoHam is not connected: commands are sent only while the link is up.",
    "Punto": "Point",
    "relè": "relay",
    "Applica": "Apply",
    "Metti a 0 V": "Set to 0 V",
    "scegli il canale da seguire": "choose the channel to follow",
    "la NanoHam non è collegata": "the NanoHam is not connected",
    "Questa NanoHam ha un firmware vecchio: DAC, relè e verso degli ingressi richiedono la 0.7.0.":
        "This NanoHam has an old firmware: DAC, relays and input polarity need 0.7.0.",
    "Aggiungi punto": "Add point",
    "Togli ultimo": "Remove last",
    "Togli la calibrazione": "Remove calibration",
    "aspetta che la lettura sia stabile": "wait until the reading is steady",
    "valori nominali": "nominal values",
    "Le misure della NanoHam in fibra ottica o in Wi-Fi: tensioni, correnti, temperature, PTT e altri stati logici, uscite, relè e DAC.":
        "The NanoHam's measurements over optical fiber or Wi-Fi: voltages, currents, temperatures, PTT and other logic states, outputs, relays and DAC.",
    "Scheda": "Board",
    "La 2.0 ha in più due relè, due uscite DAC 0-5 V e le sonde LM35 leggibili anche in Wi-Fi. La scelta si salva anche nella NanoHam; passando alla 1.1 relè e DAC si spengono.":
        "The 2.0 adds two relays, two 0-5 V DAC outputs and LM35 probes that also work with Wi-Fi on. The choice is saved in the NanoHam too; switching to 1.1 turns relays and DAC off.",
    "OUT1 = D4, OUT2 = D5; sulla 2.0 anche i relè RL1 = D8 e RL2 = D9. Tutte spente all'accensione della NanoHam, che conferma lo stato di ognuna in CH21 … CH24.":
        "OUT1 = D4, OUT2 = D5; on the 2.0 also relays RL1 = D8 and RL2 = D9. All off when the NanoHam powers up; it confirms the state of each in CH21 … CH24.",
    "si manda alla NanoHam appena collegata": "sent to the NanoHam as soon as it connects",
    "Ingressi": "Inputs",
    "Si legge come:": "Read as:",
    "Segue il canale": "Follows",
    "La NanoHam non ha confermato: riprova.": "The NanoHam did not confirm: try again.",
    "Sulla scheda: nessuna risposta": "On the board: no answer",
    "Sulla scheda": "On the board",
    "Calibrazione con il multimetro": "Calibration with a multimeter",
    "Compensa la tolleranza di partitori, sensori e DAC. Per tensioni e DAC servono da 2 a 5 punti letti con il Fluke, per temperature e corrente ne basta uno. La Console calcola guadagno e offset e li salva nella NanoHam.":
        "Corrects the tolerance of dividers, sensors and DAC. Voltages and DAC need 2 to 5 points read with the Fluke, temperatures and current just one. The Console computes gain and offset and saves them in the NanoHam.",
    "Valore letto sul Fluke": "Fluke reading",
    "NanoHam senza calibrazione": "NanoHam without calibration", "Errore dopo la calibrazione": "Error after calibration",
    "temperatura, sonda LM35": "temperature, LM35 probe", "corrente, sensore ACS712": "current, ACS712 sensor",
    "1. Metti la termocoppia del Fluke a contatto con la sonda LM35 e aspetta che siano alla stessa temperatura.":
        "1. Put the Fluke thermocouple in contact with the LM35 probe and wait until both are at the same temperature.",
    "2. Quando compare STABILE scrivi i gradi del Fluke e premi Aggiungi punto.":
        "2. When STEADY appears, type the Fluke temperature and press Add point.",
    "3. Un punto corregge lo scostamento. Un secondo punto, almeno 10 °C più caldo, corregge anche il guadagno.":
        "3. One point corrects the offset. A second point, at least 10 °C hotter, also corrects the gain.",
    "1. Metti il Fluke in serie al sensore, sull'ingresso 10 A. Non superare 10 A.":
        "1. Put the Fluke in series with the sensor, on its 10 A input. Do not exceed 10 A.",
    "2. Senza corrente aspetta STABILE, scrivi 0 e premi Aggiungi punto: corregge lo zero.":
        "2. With no current wait for STEADY, type 0 and press Add point: it corrects the zero.",
    "3. Ripeti con una corrente di almeno 2 A, meglio vicino a quella che usi: corregge anche il guadagno.":
        "3. Repeat with at least 2 A, better close to the current you use: it also corrects the gain.",
    "Il Wi-Fi è acceso: sulla NanoHam 1.1 disturba le sonde LM35. Per calibrarle passa a «Fibra ottica» in Configurazione.":
        "Wi-Fi is on: on the NanoHam 1.1 it disturbs the LM35 probes. To calibrate them switch to «Optical fiber» in Settings.",
    "Questo canale ha già Rapporto o Offset in Configurazione, che si aggiungono alla calibrazione: di solito vanno rimessi a 1 e 0.":
        "This channel already has a Ratio or Offset in Settings, applied on top of the calibration: usually they go back to 1 and 0.",
    "serve almeno un punto": "at least one point is needed",
    "i punti sono troppo vicini: usa valori più distanti": "the points are too close: use values further apart",
    "valori impossibili: controlla i valori scritti": "impossible values: check the values you typed",
    "1. Collega l'alimentatore da banco all'ingresso, con il Fluke in parallelo.":
        "1. Connect the bench supply to the input, with the Fluke in parallel.",
    "2. Imposta una tensione e aspetta STABILE. Tensioni consigliate:":
        "2. Set a voltage and wait for STEADY. Suggested voltages:",
    "3. Scrivi il valore del Fluke e premi Aggiungi punto. Ripeti con le altre.":
        "3. Type the Fluke reading and press Add point. Repeat with the others.",
    "1. Scollega il carico e metti il Fluke sull'uscita.":
        "1. Disconnect the load and put the Fluke on the output.",
    "2. Premi una tensione: la NanoHam la mette in uscita e lascia il modo automatico.":
        "2. Press a voltage: the NanoHam puts it out and leaves the automatic mode.",
    "scrivi il valore letto sul Fluke": "type the Fluke reading",
    "NanoHam non collegata": "NanoHam not connected",
    "in movimento…": "moving…",
    "Uscite e relè": "Outputs and relays",
    "firmware senza scelta della scheda: aggiornalo alla 0.7.0":
        "firmware without board choice: update it to 0.7.0",
    "Uscite DAC 0-5 V": "DAC outputs 0-5 V",
    "Attivo quando:": "Active when:",
    "Il DAC (0x60) non risponde: controlla la scheda.": "The DAC (0x60) does not answer: check the board.",
    "il DAC non risponde": "the DAC does not answer",
    "Guadagno": "Gain",
    "guadagno": "gain",
    "serve il firmware": "needs firmware",
    "aspetta…": "wait…",
    "scegli una tensione": "choose a voltage",
    "STABILE": "STEADY",
    "in uscita": "at the output",
    "del": "on",
    "Calibrazione salvata.": "Calibration saved.",
    "Calibrazione tolta.": "Calibration removed.",
    "il rapporto di questo canale deve essere positivo": "this channel's ratio must be positive",
    "le uscite vanno da 0 a 5 V": "outputs go from 0 to 5 V",
    "i due estremi dell'ingresso sono uguali": "the two input ends are equal",
    "l'isteresi non può essere negativa": "the hysteresis cannot be negative",
    "servono almeno due punti": "at least two points are needed",
    "i punti sono troppo vicini: usa tensioni più distanti":
        "the points are too close: use voltages further apart",
    "valori impossibili: controlla le tensioni scritte": "impossible values: check the voltages you typed",
}


def T(s: str) -> str:
    return EN.get(s, s) if LANG == "en" else s
