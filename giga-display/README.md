# GIGA Display

Sketch per Arduino GIGA R1 WiFi + GIGA Display Shield (FQBN `arduino:mbed_giga:giga`).
Librerie: Arduino_GigaDisplay_GFX, Arduino_GigaDisplayTouch.

- [`GigaMeasureDisplay/`](GigaMeasureDisplay/) - riceve i canali dalla fibra su Serial1 (pin RX0/TX0) e li mostra
  con nome e unità configurabili; CH1 su voltmetro analogico 0-10 kV.

Formato dei dati in fibra: [`docs/PROTOCOLLO-FIBRA.md`](../docs/PROTOCOLLO-FIBRA.md).
Per provare lo schermo senza fibra: [`test/GigaMeasureDisplay_selftest`](../test/GigaMeasureDisplay_selftest/).
