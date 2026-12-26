"""python auswertung.py ergebnisse.jsonl : Mittel und Spanne über die Founder je Prüfung."""

import json
import sys
from collections import defaultdict

import numpy as np
import texte as tx

zellen = defaultdict(dict)
for line in open(sys.argv[1]):
    r = json.loads(line)
    k = (r["modus"], r["lerner"])
    if r["founder"] in zellen[k]:
        raise SystemExit(f"doppelt: {k} {r['founder']}")
    zellen[k][r["founder"]] = r


def reihe(rs, f):
    v = 100 * np.array([f(r) for r in rs])
    return f"{v.mean():5.1f} [{v.min():.0f}-{v.max():.0f}]"


for (modus, lerner), z in sorted(zellen.items(), key=lambda x: (x[0][0] != "satz", x[0][1])):
    rs = [z[f] for f in sorted(z)]
    print(f"\n{modus} / {lerner}: {len(rs)} Founder, {rs[0]['parameter']} Parameter")
    for g in tx.GRUPPEN:
        extra = ""
        if lerner.startswith("brain"):
            extra = "  gefunden " + reihe(rs, lambda r: r["punkte"][g]["gefunden"])
        formen = [reihe(rs, lambda r: r["punkte"][g]["je_form"][i]) for i in (0, 1)]
        print(f"  {g:10s} richtig {reihe(rs, lambda r: r['punkte'][g]['richtig'])}"
              f"  passende Art {reihe(rs, lambda r: r['punkte'][g]['art'])}{extra}"
              + ("" if g.startswith("zwei") else f"  Form 1/2: {formen[0]} / {formen[1]}"))
    if lerner.startswith("brain"):
        if rs[0].get("bezug_richtig") is not None:
            print("  Bezug richtig", reihe(rs, lambda r: r["bezug_richtig"]))
        print("  ohne Gedächtnis", reihe(rs, lambda r: r["ohne_gedaechtnis"]),
              "| lernen", np.mean([r["lern_s"] for r in rs]), "s, lesen",
              np.mean([r["lese_s"] for r in rs]), "s, Antwort",
              np.mean([r["antwort_ms"] for r in rs]), "ms")
    elif "training" in rs[0]:
        print("  Übung:", [(t["epochs"], t["loss"], t["stopped"]) for t in
                           (r["training"] for r in rs)])
