"""Tabelle einer Reihe aus experiment.py: Mittel über Seeds und gepaarte Differenzen.

    python auswertung.py results_scale.jsonl
"""

import json
import sys
from collections import defaultdict

import numpy as np

cells = defaultdict(dict)
for line in open(sys.argv[1]):
    r = json.loads(line)
    per = "dense" if r["arm"] == "dense" else r["active"] // r["hidden"]
    key = (r["inputs"], r["hidden"], len(r["curve"]), per, r["arm"])
    if r["seed"] in cells[key]:
        raise SystemExit(f"doppelter Lauf: {key}, Seed {r['seed']}")
    cells[key][r["seed"]] = r


def paired(a: dict, b: dict) -> str:
    seeds = sorted(set(a) & set(b))
    d = np.array([a[s]["test"] - b[s]["test"] for s in seeds]) * 100
    return f"{d.mean():+5.1f} ± {d.std(ddof=1) / np.sqrt(len(d)):.1f} ({(d > 0).sum()}/{len(d)})"


print("Differenzen in Prozentpunkten, gepaart über Seeds: Mittel ± Standardfehler (Seeds > 0)")
print("Eing. verb. Ep. je N. |  dicht   fest  zufall kontrast | Kontrast-fest      "
      "Kontrast-Zufall    Kontrast-dicht     | inform. fest/zuf/kon | s kon/dicht")
for inputs, hidden, epochs, per in sorted({k[:4] for k in cells if k[3] != "dense"}):
    c = {a: cells[(inputs, hidden, epochs, per, a)] for a in ("static", "random", "contrast")}
    c["dense"] = cells[(inputs, hidden, epochs, "dense", "dense")]

    def mean(arm, field):
        return np.mean([r[field] for r in c[arm].values()])

    acc = " ".join(f"{100 * mean(a, 'test'):6.1f}" for a in ("dense", "static", "random", "contrast"))
    info = "/".join(f"{100 * mean(a, 'on_informative'):.0f}" for a in ("static", "random", "contrast"))
    print(f"{inputs:5d} {hidden:5d} {epochs:3d} {per:5d} | {acc}  | "
          + "  ".join(paired(c["contrast"], c[b]) for b in ("static", "random", "dense"))
          + f" | {info} | {mean('contrast', 'seconds'):.0f}/{mean('dense', 'seconds'):.0f}")
