"""Das Cadence-Brain als Leser: Lektionen, dann die Lesewelt einmal lesen, dann Fragen.

Das Brain ist die Zusammensetzung ``records`` aus ``benchmarks/encyclopedia``. Arme (bedeutung.py):
``hash`` unverändert; ``code`` mit Bedeutungskanälen am Eingang; ``weich`` mit weichem Nachschlagen;
``code_weich`` mit beidem.
    python leser.py --founders 0 1 --modi satz pronomen --jobs 4 --out ergebnisse.jsonl
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import bedeutung as bd
import texte as tx


def run(founder: int, modus: str, personen: int, fragen: int, lektionen: int, module: int,
        arm: str) -> dict:
    import encyclopedia_chamber as ch

    vektoren = bd.Vektoren()
    lex = bd.Lexikon(vektoren) if arm.startswith("code") else tx.lexikon()
    brain = ch.make_brain(lex, founder, "records", 5 * personen + 5000, module)
    if arm.endswith("weich"):
        bd.weiches_nachschlagen(brain, lex, vektoren)
    life = ch.Life(brain, lex)

    def hoere(episode) -> None:
        brain.reset()
        for t in episode:
            for x, _ in lex.moments(t):
                life.act(x)

    rng, namen = tx.strom(founder, 1), tx.personen()[0]
    ende, t0 = {g: [] for g in tx.GRUPPEN}, time.perf_counter()
    for i in range(lektionen):
        b = tx.lektion(namen, modus, rng)
        for e in b.episoden:
            hoere(e)
        for f in b.fragen:
            said = life.turn(f.turn, teach=True)  # lehrt am Antwortmoment und antwortet dann
            if i >= 0.9 * lektionen:
                ende[f.gruppe].append(said == lex.action[f.turn.answer])
    kinderzeit = time.perf_counter() - t0
    brain.longterm.clear()
    buch = tx.lesewelt(founder, modus, personen, fragen)
    t0 = time.perf_counter()
    for e in buch.episoden:
        hoere(e)
    lesezeit = time.perf_counter() - t0
    records = int(sum(s.count for s in brain.longterm.stores))
    gesagt, gefunden, t0 = [], {g: [] for g in tx.GRUPPEN}, time.perf_counter()
    for f in buch.fragen:
        gesagt.append(lex.answers[life.turn(f.turn)])
        gefunden[f.gruppe].append(life.found(f.turn))
    antwortzeit = (time.perf_counter() - t0) / len(buch.fragen)
    # Kontrolle: dieselben geübten Fragen mit geleertem Gedächtnis
    leer = [lex.answers[life.turn(f.turn, erase=True)] == f.turn.answer
            for f in buch.fragen if f.gruppe == "gemerkt"]
    p = tx.punkte(buch.fragen, gesagt)
    for g in tx.GRUPPEN:
        p[g]["gefunden"] = round(float(np.mean(gefunden[g])), 4)
    return {"lerner": f"brain {arm}", "founder": founder, "modus": modus, "personen": personen,
            "lektionen": lektionen, "module": module, "parameter": int(brain.parameters()),
            "punkte": p, "ohne_gedaechtnis": round(float(np.mean(leer)), 4),
            "lektionen_ende": {k: round(float(np.mean(v)), 3) for k, v in ende.items() if v},
            "records": records, "lern_s": round(kinderzeit), "lese_s": round(lesezeit, 1),
            "antwort_ms": round(1e3 * antwortzeit, 1)}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--founders", type=int, nargs="+", default=[0, 1, 2, 3, 4, 5])
    p.add_argument("--modi", nargs="+", default=["satz"])
    p.add_argument("--arme", nargs="+", default=["hash", "code", "weich", "code_weich"])
    p.add_argument("--personen", type=int, default=200)
    p.add_argument("--fragen", type=int, default=200)
    p.add_argument("--lektionen", type=int, default=2000)
    p.add_argument("--module", type=int, default=128)
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    with a.out.open("a") as sink, ProcessPoolExecutor(
            a.jobs, mp_context=multiprocessing.get_context("spawn")) as pool:
        for done in as_completed([pool.submit(run, f, m, a.personen, a.fragen, a.lektionen,
                                              a.module, arm)
                                  for m in a.modi for f in a.founders for arm in a.arme]):
            row = done.result()
            print(json.dumps(row, ensure_ascii=False), flush=True)
            sink.write(json.dumps(row, ensure_ascii=False) + "\n")
            sink.flush()


if __name__ == "__main__":
    main()
