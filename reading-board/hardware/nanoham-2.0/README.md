# NanoHam 2.0: progetto KiCad (bozza)

![Proposta](docs/proposta-scheda.png)

Scheda 91 × 90 mm, 2 strati. Si apre con KiCad 7 o successivo: `NanoHam-2.0.kicad_pro`.

- **Primi 58 mm = v1.1**: ingressi, Nano, connettori e quattro fori nelle stesse posizioni dei Gerber del 18/11/2026.
- **Fascia nuova di 32 mm**: ingresso 10-24 V isolato (TRACO TEN 15-2411WI), morsetto uscite DAC, due fori non metallizzati.
- Isolamento: 3,4 mm tra il rame dell'ingresso e quello della scheda (regola DRC: almeno 2 mm).
- Valori: quelli della BOM v1.1 montata, non quelli dello schema v1.1 (R 10 kΩ e C 100 nF nei filtri, 40,2 kΩ, 88,7 kΩ, 5,1 kΩ).
- Specifica: `reading-board/docs/NANOHAM-2.0.md` (PR #11).

## Differenza trovata nella v1.1

Nei Gerber v1.1 il lato massa di C3, C4, C5, C6, C7 e C8 non è collegato a nulla: i filtri degli ingressi e dei
sensori di temperatura non lavorano. Nella 2.0 sono collegati a GND.

## Prima di ordinare

- [ ] Confrontare la piedinatura del TRACO con il disegno del datasheet. L'impronta deriva da quella KiCad del TEN 20 (stesso formato 2" × 1").
- [ ] Controllo elettrico (ERC) in KiCad: non eseguito, `kicad-cli` 7 non lo offre.
- [ ] Generare Gerber, BOM e file di posizione per JLCPCB.

## Rigenerare

`gen/rigenera.sh` ricrea schema e PCB; `FREEROUTING=freerouting.jar gen/rigenera.sh --sbroglia` rifà anche le piste.
Le modifiche fatte a mano in KiCad vengono sovrascritte.
