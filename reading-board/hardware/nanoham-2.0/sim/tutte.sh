#!/bin/sh
# Ripete tutte le simulazioni (serve ngspice, provato con la 42) e riscrive risultati.txt
cd "$(dirname "$0")" || exit 1
for f in [1-6]_*.py; do echo "##### $f"; python3 -B "$f"; done > risultati.txt 2>&1
