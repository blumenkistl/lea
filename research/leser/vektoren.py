"""Holt die fastText-Vektoren (cc.de.300, CC BY-SA 3.0) der Wörter aus texte.py im Durchlauf.

Gespeichert wird nur unser Wortschatz (vektoren.npz). Groß/klein: die häufigere Schreibweise.
    python vektoren.py
"""

import gzip
import urllib.request
from pathlib import Path

import numpy as np
import texte as tx

URL = "https://dl.fbaipublicfiles.com/fasttext/vectors-crawl/cc.de.300.vec.gz"
ZIEL = Path(__file__).with_name("vektoren.npz")


def main() -> None:
    offen, gefunden = set(tx.wortschatz()), {}
    with urllib.request.urlopen(URL, timeout=60) as roh, gzip.GzipFile(fileobj=roh) as quelle:
        quelle.readline()
        for rang, zeile in enumerate(quelle):
            wort, rest = zeile.split(b" ", 1)
            w = wort.decode("utf-8", "replace").lower()
            if w in offen:  # die Datei ist nach Häufigkeit sortiert
                gefunden[w] = (rang, np.array(rest.split(), dtype=np.float32))
                offen.discard(w)
                if not offen:
                    break
    woerter = sorted(gefunden)
    np.savez_compressed(ZIEL, woerter=np.array(woerter),
                        rang=np.array([gefunden[w][0] for w in woerter]),
                        vektoren=np.stack([gefunden[w][1] for w in woerter]))
    print(len(woerter), "gefunden, gelesen bis Rang", rang, "| ohne Vektor:", sorted(offen))


if __name__ == "__main__":
    main()
