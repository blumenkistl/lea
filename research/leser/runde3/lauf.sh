#!/bin/bash
# Runde 3, Schlusslauf. Vorher eingefroren: Gleichstand-Regel, bezug.py, Lektionen, Prüfungen.
# Eingestellt nur auf den Foundern 100 und 101; neu3 und synonym3 bis hier nicht ausgewertet.
set -e
cd "$(dirname "$0")"
export NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
test ! -e ergebnisse3.jsonl
P=../../../.venv/bin/python
sha256sum texte.py bedeutung.py bezug.py leser.py vergleich.py vektoren.npz > ergebnisse3.sha256
$P leser.py --modi satz pronomen --arme ganz gelernt --jobs 12 --out ergebnisse3.jsonl > /dev/null
$P leser.py --modi zweier --jobs 12 --out ergebnisse3.jsonl > /dev/null
../.venv/bin/python vergleich.py --lerner textsuche_vektoren textsuche_vektoren_bezug \
    --modi satz pronomen zweier --jobs 6 --out ergebnisse3.jsonl > /dev/null
../.venv/bin/python vergleich.py --lerner suche_transformer suche_transformer_bezug --modi zweier \
    --minuten 25 --jobs 12 --out ergebnisse3.jsonl > /dev/null
wc -l ergebnisse3.jsonl
$P auswertung.py ergebnisse3.jsonl
