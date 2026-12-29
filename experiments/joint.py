"""Trial, not run to the end: a new Lea learns to answer and to say sentences in another order at once.

    .venv/bin/python experiments/joint.py DIRECTORY SEED NEURONS [LESSONS] [REPHRASED]

Every round she reads six facts, is asked twelve questions and says REPHRASED sentences in another
order (0: she only answers). Exams on a copy, without feedback: facts whose answer is never
practised, and the other order of sentences never practised. No record holds the other order.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

for name in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(name, "1")
HOME = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HOME), str(HOME / "vendor/cadence/src")]

import numpy as np  # noqa: E402

import lea as home  # noqa: E402
from curriculum import CATEGORIES, choose, pick, taught  # noqa: E402
from rephrasing import pairs  # noqa: E402
from trainer import NEW, REVIEW, Trainer  # noqa: E402

EXAM_EVERY, EXAM = 600, 60

if __name__ == "__main__":
    seed, neurons = int(sys.argv[2]), int(sys.argv[3])
    budget = int(sys.argv[4]) if len(sys.argv) > 4 else 6000
    per_round = int(sys.argv[5]) if len(sys.argv) > 5 else 12
    limit = float(sys.argv[6]) if len(sys.argv) > 6 else 1e9  # seconds
    home.MIDDLE = neurons
    lea, rng = home.Lea(Path(sys.argv[1]), seed=seed), np.random.default_rng([seed, 7])
    trainer, run = Trainer(lea), {"asked": 0, "corrected": 0, "mistakes": []}
    everything = pairs()
    held, practised = [p for p in everything if p.held_out], [p for p in everything if not p.held_out]
    said_before = {w.lower() for p in practised for w in p.asked}
    plain = [p for p in held if {w.lower() for w in p.asked} <= said_before]  # no new word in it
    unread = pick(rng, taught(choose(list(CATEGORIES))), 10**6)
    known, missed, waiting, count, wrong, start = [], [], [], 0, 0, time.time()
    print(json.dumps({"seed": seed, "neurons": neurons, "per round": per_round, "pairs": len(practised),
                      "held out": len(held), "of known words": len(plain)}), flush=True)

    def exam(number: int) -> dict:
        twin, dice = lea.twin(), np.random.default_rng([seed, 8, number])
        out = {}
        if per_round:
            for name, rows in (("practised", practised), ("new", held), ("new, known words", plain)):
                rows, right, first = pick(dice, rows, EXAM), 0, 0
                for pair in rows:
                    if not twin.holds(pair.heard):
                        twin.hear_sentence(list(pair.heard), "exam")
                    said = twin.answer(pair.question)
                    right += home.same(said, pair.asked)
                    first += (said[0] or "").lower() == pair.asked[0].lower()
                out[name] = [round(100 * right / len(rows)), round(100 * first / len(rows))]
        return {**out, **trainer.exam(number)}

    while count < budget and time.time() - start < limit:
        lea.set_lesson_rate(1.0 if count < budget / 2 else 0.5)
        new, unread = unread[:NEW], unread[NEW:]
        trainer._read(new)
        again, missed = missed[:REVIEW], missed[REVIEW:]
        tasks = [*new, *again, *pick(rng, known or new, NEW + REVIEW - len(new) - len(again))]
        known += new
        for _ in range(per_round):
            waiting = waiting or pick(rng, practised, len(practised))
            tasks.append(waiting.pop())
        for i in rng.permutation(len(tasks)):
            task = tasks[int(i)]
            if hasattr(task, "asked"):
                if not lea.holds(task.heard):
                    lea.hear_sentence(list(task.heard), "training")
                wrong += bool(lea.teach(task.question, list(task.asked), by_heart=False))
                count += 1
            elif not trainer._ask(task, rng, run):
                missed.append(task)
        count += 0 if per_round else NEW + REVIEW
        if count % EXAM_EVERY < (per_round or NEW + REVIEW) or count >= budget:
            lea.save()
            print(json.dumps({"lessons": count, "questions": run["asked"], "corrected": run["corrected"],
                              "reordered wrong": wrong, "seconds": round(time.time() - start),
                              **exam(count)}), flush=True)
            wrong = run["corrected"] = 0
    print(json.dumps({"lessons": count, "questions": run["asked"],
                      "seconds": round(time.time() - start)}), flush=True)
