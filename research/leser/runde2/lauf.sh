#!/bin/bash
# Runde 2, Schlusslauf. Eingefroren vorher: Schwelle 0.35, Rang 300, Lektionen, Prüfungen.
# Eingestellt wurde nur auf den Foundern 100 und 101 mit neu und synonym; neu2 und synonym2
# wurden bis zu diesem Lauf nicht ausgewertet.
set -e
cd "$(dirname "$0")"
export NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
test ! -e ergebnisse2.jsonl
sha256sum texte.py bedeutung.py leser.py vergleich.py vektoren.npz > ergebnisse2.sha256
../../../.venv/bin/python leser.py --jobs 12 --out ergebnisse2.jsonl > /dev/null
../.venv/bin/python vergleich.py --minuten 25 --parameter 1017180 --jobs 6 --out ergebnisse2.jsonl > /dev/null
wc -l ergebnisse2.jsonl
../../../.venv/bin/python auswertung.py ergebnisse2.jsonl
