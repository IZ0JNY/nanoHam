# NanoHam 2.0: specifica (bozza)

Stato: **bozza**, 14 dicembre 2026. Base di partenza: NanoHam hardware v1.1 (Nano ESP32,
4 canali, link in fibra TEL0153 + Wi-Fi verso la nanoHam Console).

## 1. Cosa cambia rispetto alla v1.1

| # | Modifica | Perché |
|---|----------|--------|
| 1 | Riferimento di precisione 10 V + calibrazione al banco | Compensare una volta per tutte la tolleranza dei resistori dei partitori, senza alimentatore e multimetro esterni |
| 2 | Alimentazione isolata sulla scheda, ingresso 12-15 V | Isolamento galvanico integrato e ramo 15 V per il riferimento |
| 3 | Regolatore 6 V switching al posto del lineare | Il lineare attuale scalda troppo con 12-14 V in ingresso ed è scomodo |
| 4 | DAC esterno MCP4728, 2 uscite 0-5 V | Due uscite pilotabili in funzione dei canali di ingresso |

Restano **come nella v1.1**: Nano ESP32, i due DFR1184 (CH1 V Helix 0-10 V), gli ingressi
CH2-CH4 sull'ADC dell'ESP32 con i partitori attuali, il modulo fibra TEL0153 e il Wi-Fi.

## 2. Alimentazione

```
12-15 V ──► DC-DC isolato ──► +15 V iso ─┬─► REF5010 (riferimento 10,000 V)
            (TRACO o Murata)             ├─► switching 6 V (TRACO TSR 1-2460) ─► VIN Nano ESP32
                                         │                                    └─► LDO 5 V pulito ─► MCP4728
                                         └─► buffer del riferimento (OPA192)
```

- **DC-DC isolato**: ingresso 9-18 V (copre 12-15 V), uscita 15 V, isolamento >= 1,5 kV.
  Esempio da verificare: TRACO TMR 3-1213 (3 W) o equivalente Murata.
- **Consumo stimato**: poche centinaia di mA a 5-6 V (ESP32 con Wi-Fi, 2 DFR1184, TEL0153,
  DAC), cioè circa 1,5-2 W. Un modulo da 3 W basta; da confermare con il bilancio dei consumi
  sul prototipo. Un modulo da 3 A in uscita sarebbe sovradimensionato.
- **6 V switching**: TRACO TSR 1-2460 (o R-78E6.0), stessa piedinatura di un 78xx,
  rendimento > 90 %, niente dissipatore.
- **5 V pulito** per l'MCP4728: LDO a basso rumore alimentato dal 6 V, perché l'MCP4728 usa
  la sua alimentazione come riferimento per arrivare a 5 V di fondo scala.

## 3. Riferimento e calibrazione al banco

- **REF5010**: 10,000 V, 0,05 %, 3 ppm/°C. Sempre acceso.
- **Partitore a 4 resistori uguali allo 0,1 %**: punti 0 / 2,5 / 5 / 7,5 / 10 V.
- **Selettore 8:1** (ADG1208 o CD4051B) + **buffer OPA192** = bus di calibrazione.
- Il bus entra nel morsetto di ingresso di ogni canale, **prima del partitore già presente sulla
  scheda**: i partitori dei canali non cambiano e sono proprio loro che la calibrazione controlla
  e compensa. Il partitore a 4 resistori serve solo a generare i punti di prova.
- Collegamento del bus agli ingressi: **relè per canale oppure ponticelli** (vedi domande aperte).

**Quando si calibra**: una volta sola, al banco, con la scheda scollegata dal campo. I
coefficienti restano salvati nella memoria (NVS) della Nano ESP32.

**Firmware**:
- `CAL VREF`: salva i valori reali dei 5 punti misurati una volta con un buon multimetro.
- `CAL SELF`: per ogni canale applica i punti, calcola guadagno e offset (minimi quadrati),
  controlla che siano plausibili e li salva. Con i ponticelli il firmware chiede di spostarli
  canale per canale, come fa oggi `CAL AUTO`.

Nota sui punti: con il partitore 1:10 di CH2 i 10 V arrivano al pin come 1 V; con 1:5 su
CH3/CH4 come 2 V. Il punto a 0 V e quello a 2,5 V finiscono nella zona bassa dove l'ADC
dell'ESP32 è meno lineare: il firmware li pesa di meno.

## 4. DAC: MCP4728

- 12 bit, 4 uscite, I2C (indirizzo predefinito 0x60, nessun conflitto con INA219 0x40,
  DFR1184 0x48/0x49).
- Alimentazione 5 V pulita, riferimento = VDD, guadagno 1: **0-5 V, passo circa 1,2 mV**.
- **Uscite A e B** su morsetto; C e D portate su un pin-header di scorta.
- Resistenza in serie (100 Ω) e TVS su ogni uscita verso il campo.
- All'accensione le uscite partono a **0 V** (valore salvato nella EEPROM dell'MCP4728).
- Costo circa 2 € al pezzo.

**Modi di funzionamento** di ciascuna uscita, impostabili dalla nanoHam Console e salvati
in NVS:

| Modo | Esempio |
|------|---------|
| Manuale | valore fisso, 2,50 V |
| Proporzionale | CH1 0-10 kV → 0-5 V (estremi configurabili) |
| Soglia | 5 V se CH2 > 20 V, 0 V sotto, con isteresi |

Il protocollo in fibra e la Console avranno i comandi per leggere e impostare il modo.
Il dettaglio dei comandi va scritto nel protocollo quando si arriva al firmware.

## 5. Non entrano nella 2.0

Proposte valutate e lasciate fuori per ora: partitori 1:11 su CH2-CH4 (quindi CH3/CH4
restano limitati a circa 16,5 V), ADC esterno per CH2-CH4, fibra montata sulla scheda,
protezioni sugli ingressi.

## 6. Domande aperte

1. **Relè o ponticelli** per collegare il bus di calibrazione agli ingressi? Visto che si
   calibra una volta sola a scheda scollegata, i ponticelli bastano e tolgono TCA9534,
   ULN2003 e 4 relè.
2. CH3/CH4 restano a 1:5 (fondo scala circa 16,5 V): va bene così per l'uso in stazione?
3. Che tipo di connettore per le due uscite del DAC?
4. Modello esatto del DC-DC isolato (TRACO o Murata), dopo il bilancio dei consumi.
