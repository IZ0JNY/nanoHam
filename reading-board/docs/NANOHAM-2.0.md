# NanoHam 2.0: specifica (bozza)

Stato: **pronta per lo schema**, 14 dicembre 2026. Base di partenza: NanoHam hardware v1.1 (Nano ESP32,
4 canali, link in fibra TEL0153 + Wi-Fi verso la nanoHam Console).

## 1. Cosa cambia rispetto alla v1.1

| # | Modifica | Perché |
|---|----------|--------|
| 1 | Alimentazione: ingresso 10-24 V, DC-DC isolato TRACO TEN 15-2411WI 5 V / 3 A al posto del regolatore lineare LM1085-5.0 (U7) e del suo dissipatore | L'LM1085 scalda troppo con 12-14 V in ingresso ed è scomodo; in più la scheda diventa isolata |
| 2 | DAC esterno MCP4728, 2 uscite 0-5 V | Due uscite pilotabili in funzione dei canali di ingresso |
| 3 | Calibrazione guidata dalla nanoHam Console (software) | Compensare la tolleranza dei partitori dei canali con il Fluke, senza hardware in più |

Restano **come nella v1.1**: Nano ESP32, i due DFR1184 (CH1 V Helix 0-10 V), gli ingressi
CH2-CH4 sull'ADC dell'ESP32 con i partitori attuali, il modulo fibra TEL0153 e il Wi-Fi.

Il riferimento di precisione con auto-calibrazione (`AUTOCAL-VREF.md`) **non entra nella 2.0**.

## 2. Alimentazione

Nella v1.1 (schema `nanoHAM board` rev 1.1, 2026-11-19): J10 Vin → fusibile F1 → LED D0 + R4 →
C9/C10 → **U7 LM1085-5.0** (lineare 3 A, con dissipatore) → **+5 V** → **U8 LD1117S33** →
**+3,3 V**. Sul +5 V stanno il VIN della Nano ESP32, gli LM358 (U1, U4), i sensori LM35
(U2, U3) e i connettori J8, J11 (INA219). Sul +3,3 V i DFR1184 e J14.

Le tensioni a bordo restano **due: 5 V e 3,3 V**. Cambia solo il primo stadio:

```
10-24 V ──► F1 ──► DC-DC isolato TRACO 5 V / 3 A ──► +5 V ──► LD1117S33 (come ora) ──► +3,3 V
                   (al posto di U7 LM1085-5.0                └─► (opz.) filtro LC ──► MCP4728
                    e del suo dissipatore)
```

- **Modulo: TRACO TEN 15-2411WI**, isolato, **ingresso 9-36 V** (copre 10-24 V), uscita
  5,1 V 2,95 A (15 W), a foro passante. **Comprato e saldato a mano da Ivan**; JLCPCB monta
  solo gli SMD. (Su LCSC c'è come C5959778, ma pochi pezzi e circa 79 $.)
- Un isolato con uscite 5 V + 3,3 V non si trova a prezzi ragionevoli: il **3,3 V lo ricava
  U8 LD1117S33 dal 5 V come nella v1.1** (max 800 mA, in pratica 300-400 mA continui con buon
  rame sotto la linguetta; il carico a 3,3 V è molto più basso).
- **3 A**, scelta di Ivan: il modulo alimenta tutta la scheda e anche i carichi esterni,
  per esempio il modulo RX/TX in fibra, con ampio margine.
- Restano fusibile F1, condensatori di ingresso e U8 LD1117S33. Con ingresso fino a 24 V,
  C9 e C10 devono essere da **almeno 35 V** (meglio 50 V).
- **LED di alimentazione D0 + R4 (1 kΩ) spostati dopo il TRACO**, sul +5 V: circa 3 mA,
  e il LED indica che il modulo isolato sta funzionando.
- **MCP4728**: usa il +5 V come riferimento, quindi l'uscita di uno switching va filtrata
  (LC o ferrite + condensatori) prima del suo VDD.
- Nota: la Nano ESP32 ha VIN a +5 V come nella v1.1. Il datasheet Arduino indica 6-21 V, ma
  nella v1.1 funziona così; si mantiene la stessa soluzione.

## 3. DAC: MCP4728

- 12 bit, 4 uscite, I2C (indirizzo predefinito 0x60, nessun conflitto con INA219 0x40,
  DFR1184 0x48/0x49). L'ESP32-S3 della Nano ESP32 non ha un DAC interno.
- Alimentazione 5 V pulita, riferimento = VDD, guadagno 1: **0-5 V, passo circa 1,2 mV**.
- **Uscite A e B su morsetto a vite a 3 poli** (OUT A, OUT B, GND), passo 5,08 mm; C e D
  portate su un pin-header di scorta.
- Resistenza in serie (100 Ω) e TVS su ogni uscita verso il campo.
- All'accensione le uscite partono a **0 V** (valore salvato nella EEPROM dell'MCP4728).
- Costo circa 2 € al pezzo.

**Modifiche allo schema (rispetto alla v1.1)**:

| Pin MCP4728 (MSOP-10) | Collegamento |
|---|---|
| 1 VDD | +5 V tramite ferrite (es. 600 Ω @100 MHz) + 10 µF e 100 nF vicini al pin |
| 10 VSS | GND |
| 2 SCL, 3 SDA | bus I2C esistente (A5/A4, con INA219 e DFR1184) **tramite traslatore di livello** |
| 4 LDAC | GND (le uscite si aggiornano subito alla scrittura) |
| 5 RDY/BSY | pull-up 10 kΩ a +5 V, non collegato alla Nano |
| 6 VOUTA, 7 VOUTB | 100 Ω in serie → morsetto a vite 3 poli (OUT A, OUT B, GND); TVS 5 V verso GND dopo la resistenza |
| 8 VOUTC, 9 VOUTD | pin-header 3 poli di scorta (C, D, GND) |

- **Traslatore di livello I2C**: con VDD = 5 V l'MCP4728 vuole livelli alti >= 0,7 x VDD =
  3,5 V, mentre l'ESP32 lavora a 3,3 V. Serve un PCA9306 (oppure 2 BSS138 + 4 pull-up
  4,7 kΩ: lato 3,3 V e lato 5 V).
- Indirizzo 0x60: nessun conflitto con INA219 0x40 e DFR1184 0x48/0x49.
- Carico sulle uscite: almeno 5 kΩ. Per carichi più pesanti serve un buffer rail-to-rail
  (l'LM358 a 5 V non arriva a 5 V in uscita).

**Modi di funzionamento** di ciascuna uscita, impostabili dalla nanoHam Console e salvati
in NVS:

| Modo | Esempio |
|------|---------|
| Manuale | valore fisso, 2,50 V |
| Proporzionale | CH1 0-10 kV → 0-5 V (estremi configurabili) |
| Soglia | 5 V se CH2 > 20 V, 0 V sotto, con isteresi |

Il protocollo in fibra e la Console avranno i comandi per leggere e impostare il modo.
Il dettaglio dei comandi va scritto nel protocollo quando si arriva al firmware.

## 4. Calibrazione guidata dal software

Si fa **una volta, al banco**, con alimentatore da banco e Fluke. Compensa la tolleranza dei
**partitori già presenti sui canali ADC**: la tensione entra dal morsetto del canale e passa
dal suo partitore, come una misura vera.

Procedura nella nanoHam Console (scheda **Calibrazione**), via fibra, Wi-Fi o USB:

1. Si sceglie il canale; alimentatore sull'ingresso, Fluke in parallelo.
2. La Console chiede un punto ("imposta circa 2 V").
3. Si scrive il valore letto sul Fluke; la NanoHam fa la media di più letture del suo ADC.
4. Si ripete per 3-5 punti fino al fondo scala del canale.
5. La Console calcola guadagno e offset (minimi quadrati), mostra l'errore residuo per ogni
   punto e, se l'utente conferma, salva i coefficienti nella NVS della NanoHam.

Altre funzioni: lettura dei coefficienti salvati, ripristino dei valori di fabbrica, data
dell'ultima calibrazione salvata insieme ai coefficienti. Sostituisce l'attuale `CAL AUTO`
da monitor seriale (che resta disponibile via USB).

## 5. Non entrano nella 2.0

Proposte valutate e lasciate fuori per ora: riferimento di precisione con auto-calibrazione,
partitori 1:11 su CH2-CH4 (CH3/CH4 restano a 15 V di fondo scala: confermato da Ivan,
basta per l'uso in stazione; se servirà, Ivan cambierà il partitore e la calibrazione
da Console lo compensa), ADC esterno per
CH2-CH4, fibra montata sulla scheda, protezioni sugli ingressi.

## 6. Domande aperte

Nessuna per ora: la specifica è completa per iniziare lo schema.
