#!/bin/sh
# Rigenera schema e PCB. Con --sbroglia rifa' anche le piste (serve FREEROUTING=/percorso/freerouting.jar, v1.9.0).
# Richiede KiCad 7 (kicad-cli e il modulo Python pcbnew).
set -e
cd "$(dirname "$0")/.."
T=$(mktemp -d)
python3 gen/schema.py
kicad-cli sch export netlist -o "$T/n.net" NanoHam-2.0.kicad_sch
if [ "$1" = "--sbroglia" ]; then
  /usr/bin/python3 gen/pcb.py "$T/n.net" "$T/r.kicad_pcb" --per-router
  # l'export DSN mette le alimentazioni nella classe predefinita: le sposta nelle loro classi
  sed -i 's/(class kicad_default "" +3.3V +5V /(class kicad_default "" /; s/(class Alim5V/(class Alim5V +5V/; s/(class Alim3V3/(class Alim3V3 +3.3V/' "$T/r.dsn"
  (cd "$T" && xvfb-run -a java -jar "$FREEROUTING" -de "$T/r.dsn" -do "$T/r.ses" -mp 30 -dct 0)
  /usr/bin/python3 gen/importa_ses.py "$T/r.kicad_pcb" "$T/r.ses" gen/piste.json
fi
cp NanoHam-2.0.kicad_pro "$T/pro"
/usr/bin/python3 gen/pcb.py "$T/n.net" "$PWD/NanoHam-2.0.kicad_pcb" gen/piste.json
cp "$T/pro" NanoHam-2.0.kicad_pro          # pcbnew lo riscrive senza le classi di rete
/usr/bin/python3 -c "import pcbnew; b=pcbnew.LoadBoard('NanoHam-2.0.kicad_pcb'); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard('NanoHam-2.0.kicad_pcb', b); pcbnew.WriteDRCReport(b, '$T/drc.txt', pcbnew.EDA_UNITS_MILLIMETRES, True)"
cp "$T/pro" NanoHam-2.0.kicad_pro
grep -oE '^\[[a-z_]+\]' "$T/drc.txt" | sort | uniq -c
rm -rf NanoHam-2.0.kicad_prl gen/__pycache__
