"""Esegue un circuito ngspice e ne legge i valori stampati o misurati."""
import os
import random
import re
import subprocess
import tempfile

QUI = os.path.dirname(os.path.abspath(__file__))


def run(nome, circuito):
    with tempfile.TemporaryDirectory() as t:
        f = os.path.join(t, nome + ".cir")
        with open(f, "w") as h:
            h.write(f"* {nome}\n.include {QUI}/modelli.inc\n{circuito}\n.end\n")
        r = subprocess.run(["ngspice", "-b", f], capture_output=True, text=True, timeout=300)
    errori = [x for x in (r.stdout + r.stderr).splitlines() if "rror" in x]
    if errori:
        print("ERRORE ngspice:", errori[:4])
    return r.stdout


def vals(uscita, nome):
    m = re.search(r"^%s\s*=\s*(\S+)" % re.escape(nome), uscita, re.M | re.I)
    return float(m.group(1)) if m else None
