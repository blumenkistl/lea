"""Tabelle zu sparse_aktiv.py: python auswertung_sparse.py results_sparse.jsonl"""

import json
import sys
from collections import defaultdict

import numpy as np

cells = defaultdict(dict)
for line in open(sys.argv[1]):
    r = json.loads(line)
    key = (r["context"], r["order"], r["arm"], r["k"])
    if r["seed"] in cells[key]:
        raise SystemExit(f"doppelter Lauf: {key}, Seed {r['seed']}")
    cells[key][r["seed"]] = r


def pm(d) -> str:
    d = 100 * np.asarray(d)
    return f"{d.mean():5.1f} ± {d.std(ddof=1) / np.sqrt(len(d)):.1f}"


print("Prozent bzw. Prozentpunkte, Mittel ± Standardfehler; 'gegen normal' gepaart über Seeds")
print("Kontext Arm      k n | A vorher     A nachher    Vergessen    B            "
      "Mittel A,B   gegen normal | gemischt     | Überl. ungenutzt eff.aktiv")
for context, order, arm, k in sorted(cells, key=lambda c: (c[0], c[2] != "topk", c[2], -c[3])):
    if order != "seq":
        continue
    c, j = cells[context, "seq", arm, k], cells[context, "joint", arm, k]
    full = max(x[3] for x in cells if x[2] == "topk")
    base = cells[context, "seq", "topk", full]
    seeds = sorted(c)

    def col(f, rows=c):
        return [f(rows[s]) for s in sorted(rows)]

    both = np.array(col(lambda r: (r["a"] + r["b"]) / 2))
    ref = np.array([(base[s]["a"] + base[s]["b"]) / 2 for s in seeds])
    print(f"{context:7.0f} {arm:6s} {k:3d} {len(c)} | {pm(col(lambda r: r['a_before']))}  "
          f"{pm(col(lambda r: r['a']))}  {pm(col(lambda r: r['a_before'] - r['a']))}  "
          f"{pm(col(lambda r: r['b']))}  {pm(both)}  {pm(both - ref)} ({(both > ref).sum()}/{len(c)})"
          f" | {pm(col(lambda r: (r['a'] + r['b']) / 2, j))} | "
          + " ".join(f"{np.mean(col(lambda r: r[f])):6.2f}"
                     for f in ("overlap", "never_used", "effective_active")))
