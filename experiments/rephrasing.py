"""Trial: can Lea say a sentence in another word order? Cadence is unchanged.

    .venv/bin/python experiments/rephrasing.py DIRECTORY SEED NEURONS [LESSONS]

She hears "Sag anders : Die Hauptstadt von Tirol ist Innsbruck ." and is to say "Innsbruck ist die
Hauptstadt von Tirol .". The teacher corrects each wrong word. No record holds the new order, so she
has to build it. A sixth of the sentences is never practised. They are scored apart: those whose
words she has all said in other rephrasings, and those with a word she has never been taught to say.
Copying the heard order never counts as right.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

for name in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(name, "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np  # noqa: E402

import lea as home  # noqa: E402
from curriculum import CATEGORIES  # noqa: E402

FORMS = [  # topic, the heard order, the asked order
    ("capital", r"Die Hauptstadt (.+) ist (.+) \.", r"\2 ist die Hauptstadt \1 ."),
    ("language", r"Die Amtssprache (.+) ist (.+) \.", r"\2 ist die Amtssprache \1 ."),
    ("currency", r"Die Währung (.+) ist (.+) \.", r"\2 ist die Währung \1 ."),
    ("continent", r"(.+) (liegt|liegen) auf dem Kontinent (.+) \.", r"Auf dem Kontinent \3 \2 \1 ."),
    ("born_year", r"(.+) wurde im Jahr (.+) geboren \.", r"Im Jahr \2 wurde \1 geboren ."),
    ("died_year", r"(.+) starb im Jahr (.+) \.", r"Im Jahr \2 starb \1 ."),
    ("born_place", r"(.+) kam in (.+) zur Welt \.", r"In \2 kam \1 zur Welt ."),
    ("city_country", r"Die Stadt (.+) liegt (in .+) \.", r"\2 liegt die Stadt \1 ."),
    ("atomic_number", r"Die Ordnungszahl von (.+) ist (.+) \.", r"\1 hat die Ordnungszahl \2 ."),
    ("symbol", r"Das chemische Symbol für (.+) ist (.+) \.", r"\1 hat das chemische Symbol \2 ."),
]
PER_TOPIC = 100


def pairs() -> list[tuple[str, list[str], list[str]]]:
    out = []
    for topic, heard, asked in FORMS:
        facts = [f for name in CATEGORIES for f in CATEGORIES[name] if f.topic == topic]
        for fact in facts[:PER_TOPIC]:
            text = " ".join(fact.words)
            if re.fullmatch(heard, text):
                out.append((topic, list(fact.words), re.sub(heard, asked, text).split()))
    return out


def score(lea: home.Lea, rows: list) -> dict:
    whole, first, words, old, shown = [], [], [], [], []
    for _, heard, asked in rows:
        said = lea.answer(["Sag", "anders", ":", *heard])
        low = [(w or "…").lower() for w in said]
        right = [w.lower() for w in asked]
        whole.append(low == right)
        first.append(low[:1] == right[:1])
        words.append(sum((Counter(low) & Counter(right)).values()) / len(right))
        old.append(low == [w.lower() for w in heard])
        shown.append(f"{home.written(heard)} -> {home.written(said)}")
    return {"n": len(rows), "whole": round(100 * float(np.mean(whole)), 1),
            "first word": round(100 * float(np.mean(first)), 1),
            "words in it": round(100 * float(np.mean(words)), 1),
            "in the heard order": round(100 * float(np.mean(old)), 1), "shown": shown[:8]}


if __name__ == "__main__":
    seed, neurons = int(sys.argv[2]), int(sys.argv[3])
    budget = int(sys.argv[4]) if len(sys.argv) > 4 else 6000
    compose = home.Brain.compose
    home.Brain.compose = lambda *a, **k: compose(*a, **{**k, "modules": (neurons,)})
    lea, rng = home.Lea(Path(sys.argv[1]), seed=seed), np.random.default_rng([seed, 5])
    rows = [pairs()[int(i)] for i in rng.permutation(len(pairs()))]
    held, lessons = rows[: len(rows) // 6], rows[len(rows) // 6:]
    known = {w.lower() for _, _, asked in lessons for w in asked}
    exams = {"practised": lessons[:60],
             "new, every word said before": [r for r in held if {w.lower() for w in r[2]} <= known][:60],
             "new, with a new word": [r for r in held if not {w.lower() for w in r[2]} <= known][:60]}
    for _, heard, _ in rows:
        lea.hear_sentence(heard, "training")
    start, asked, wrong = time.time(), 0, 0
    print(json.dumps({"seed": seed, "neurons": neurons, "lessons on": len(lessons), "held out": len(held)}),
          flush=True)
    while asked < budget:
        for i in rng.permutation(len(lessons)):
            _, heard, new = lessons[int(i)]
            wrong += bool(lea.teach(["Sag", "anders", ":", *heard], new))
            asked += 1
            if asked % 1000 == 0:
                lea.set_lesson_rate(1.0 if asked < budget / 2 else 0.5)
                result = {k: score(lea, v) for k, v in exams.items()}
                last = asked >= budget
                print(json.dumps({"asked": asked, "corrected": wrong, "seconds": round(time.time() - start),
                                  **{k: v if last else {a: b for a, b in v.items() if a != "shown"}
                                     for k, v in result.items()}}, ensure_ascii=False,
                                 indent=1 if last else None), flush=True)
                wrong = 0
            if asked >= budget:
                break
