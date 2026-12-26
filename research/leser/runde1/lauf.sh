#!/bin/bash
# Hauptlauf: erst die Brains, dann die Vergleichslerner (damit die Übungszeit nicht leidet)
set -e
cd "$(dirname "$0")"
export NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
test ! -e ergebnisse.jsonl
../../../.venv/bin/python leser.py --jobs 11 --out ergebnisse.jsonl > /dev/null
../.venv/bin/python vergleich.py --minuten 15 --jobs 9 --out ergebnisse.jsonl > /dev/null
wc -l ergebnisse.jsonl
../../../.venv/bin/python auswertung.py ergebnisse.jsonl
