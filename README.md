# nanoHam

Developer: IZ0JNY

Misure dell'alimentatore TWT lette da una **NanoHam** (Arduino Nano ESP32) e mandate in **fibra ottica**
(DFRobot TEL0153, UART 115200) a un display **Arduino GIGA R1 + GIGA Display Shield** e/o a un **PC**.
La fibra tiene le schede isolate galvanicamente.

```
NanoHam ── TEL0153 ══ fibra ══ TEL0153 ── GIGA R1 + Giga Display   (giga-display/)
(nanoham-firmware/)            ══ fibra ══ TEL0153 ── USB-TTL ── PC (pc-app/)
```

## Cartelle

| cartella | cosa contiene |
|---|---|
| [`nanoham-firmware/`](nanoham-firmware/) | Sketch della NanoHam (`ReadingBoardADC`): legge ADC, DFR1184, LM35, INA219, ingressi, e manda tutto in fibra. Riceve i comandi delle uscite `OUT<n>,<0\|1>`. |
| [`giga-display/`](giga-display/) | Sketch della GIGA R1 con Giga Display (`GigaMeasureDisplay`): mostra i canali ricevuti dalla fibra, voltmetro analogico per CH1 (kV). |
| [`pc-app/`](pc-app/) | **nanoHam Console**, programma per PC (Python/Tkinter, Windows): legge la NanoHam dalla fibra con un cavo USB-TTL e comanda le uscite. Avvio con `Avvia nanoHam Console.bat`; manuale in [`MANUALE.md`](pc-app/MANUALE.md) / [`MANUAL.md`](pc-app/MANUAL.md). |
| [`test/`](test/) | Sketch di prova: `I2CScan` (indirizzi I2C), `GigaDisplayTest` (prova schermo), `GigaMeasureDisplay_selftest` (display in loopback/demo). |
| [`docs/`](docs/) | Documenti comuni: [`PROTOCOLLO-FIBRA.md`](docs/PROTOCOLLO-FIBRA.md) (formato delle righe in fibra), [`AUTOCAL-VREF.md`](docs/AUTOCAL-VREF.md) (autocalibrazione con Vref per la prossima revisione NanoHam). |

Ogni sketch Arduino è nella sua cartella con lo stesso nome del file `.ino`, così si apre direttamente dall'Arduino IDE.

## Schede e compilazione

| scheda | FQBN | sketch |
|---|---|---|
| NanoHam (Arduino Nano ESP32) | `arduino:esp32:nano_nora` | `nanoham-firmware/ReadingBoardADC` |
| Arduino GIGA R1 WiFi | `arduino:mbed_giga:giga` | `giga-display/GigaMeasureDisplay` |
