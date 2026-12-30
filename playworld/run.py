"""Stage 1: does a brain foresee what comes of an act it never did with that thing?

    python playworld/run.py --founders 0 1 2 3 4 5 --out playworld/results/stage1.jsonl
"""

from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor

for _name in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

import numpy as np  # noqa: E402
from arms import Net, Table  # noqa: E402
from brain import Player  # noqa: E402
from world import NAMED, SHARED, flat, label, split, trial  # noqa: E402

# chosen on founders 100 and 101: it learns from every outcome, also where it was right already
RECIPE = {"learning_surprise": False}


def life(job: dict) -> dict:
    seed, outcomes = job["founder"], {"named": NAMED, "shared": SHARED}[job["outcomes"]]
    rng, n = np.random.default_rng([seed, 1]), len(outcomes)
    lived, never = split(rng)
    exams = {"lived": [trial(rng, p) for p in lived], "never": [trial(rng, p) for p in never * 4]}
    width = flat(exams["lived"][:1]).shape[1]
    arm = {"brain": lambda: Player(n, seed, **job["settings"]),
           "swapped": lambda: Player(n, seed, **job["settings"]), "table": lambda: Table(n),
           "sum": lambda: Net(width, n, 0, 0.1, seed),
           "backprop": lambda: Net(width, n, 128, 0.05, seed)}[job["arm"]]()
    start, curve = time.time(), []
    for i in range(1, job["trials"] + 1):
        t = trial(rng, lived[int(rng.integers(len(lived)))])
        came = t
        if job["arm"] == "swapped":  # what came is of another thing met with the same act
            same = [p for p in lived if p[2] == t.act]
            came = trial(rng, same[int(rng.integers(len(same)))])
        (arm.live if isinstance(arm, Player) else arm.learn)(t, label(came, outcomes))
        if i % job["every"] == 0 or i == job["trials"]:
            curve.append({"trials": i, **{
                k: round(float(np.mean(arm.predict(x) == [label(t, outcomes) for t in x])), 3)
                for k, x in exams.items()}})
    acts = {a: round(float(np.mean([p == label(t, outcomes) for p, t in zip(
        arm.predict(exams["never"]), exams["never"], strict=True) if t.act == a])), 3)
        for a in ("push", "drop", "water")}
    return {**job, "curve": curve, "never_by_act": acts, "seconds": round(time.time() - start, 1)}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--founders", type=int, nargs="+", default=[100, 101])
    p.add_argument("--trials", type=int, default=6000)
    p.add_argument("--every", type=int, default=1000)
    p.add_argument("--outcomes", nargs="+", default=["named", "shared"])
    p.add_argument("--arms", nargs="+", default=["brain", "swapped", "table", "sum", "backprop"])
    p.add_argument("--settings", type=json.loads, nargs="+", default=[RECIPE])
    p.add_argument("--workers", type=int, default=16)
    p.add_argument("--out")
    a = p.parse_args()
    jobs = [{"arm": arm, "outcomes": o, "founder": f, "trials": a.trials, "every": a.every,
             "settings": s} for s in a.settings for o in a.outcomes for arm in a.arms
            for f in a.founders]
    with ProcessPoolExecutor(a.workers) as pool:
        for r in pool.map(life, jobs):
            print(r["outcomes"], r["arm"], r["founder"], json.dumps(r["settings"]), "never",
                  [c["never"] for c in r["curve"]], "lived", r["curve"][-1]["lived"],
                  r["never_by_act"], r["seconds"], "s", flush=True)
            if a.out:
                with open(a.out, "a", encoding="utf-8") as f:
                    f.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
