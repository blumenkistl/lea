"""Stage 3: a rule of the world changes. Does a grown brain learn it anew, and keep all the rest?

Glass broke when it fell; from now on it bounces. Three of the six glass things are met falling after
that, the other three are only asked about (``carried``). Everything else stays as it was (``kept``).

``goes on``: life as before, in the changed world, so that one in some twenty trials shows the change.
``only``: nothing but falling glass, which is the hard case for what it knew before.
``half``: every other trial is falling glass, the others are life as before.
``unchanged``: life as before in the old world, the control for ups and downs without any change.

    python playworld/run_change.py --founders 0 1 2 3 4 5 --out playworld/results/stage3.jsonl
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

for _name in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

import numpy as np  # noqa: E402
from brain import Listener  # noqa: E402
from words import Lexicon  # noqa: E402
from world import ACTS, FORMS, LOOKS, MATERIALS, NAMED, SHARED, Pair, Trial, label, split, trial  # noqa: E402

RECIPE: dict = {"learning_surprise": False}
AFTER = {"goes on": (0, 25, 50, 100, 200, 400, 800, 1600), "only": (0, 5, 10, 20, 40, 80, 160),
         "half": (0, 10, 20, 40, 80, 160, 320),
         "unchanged": (0, 400, 800, 1600)}


def comes(t: Trial, outcomes: tuple[str, ...], changed: bool) -> int:
    if changed and t.material == "glass" and t.act == "drop":
        return outcomes.index("bounces" if outcomes is NAMED else LOOKS["bounces"])
    return label(t, outcomes)


class Control:
    """The table or the net of stage 1, which hears no words."""

    def __init__(self, arm: object) -> None:
        self.arm = arm

    def live(self, t: Trial, right: int, heard: None) -> None:
        self.arm.learn(t, right)

    def predict(self, trials: list[Trial], sight: bool) -> np.ndarray:
        return self.arm.predict(trials)


def grown(job: dict, rng: np.random.Generator, lived: list[Pair], outcomes: tuple[str, ...]):
    """A brain that has lived stage 2: outcomes in silence, things and acts named beside them."""
    from arms import Net, Table

    n, seed = len(outcomes), job["founder"]
    if job["arm"] == "brain":
        arm = Listener(n, seed, Lexicon(seed), **job["settings"])
    elif job["arm"] == "table":
        arm = Control(Table(n))
    else:
        from world import flat
        width = flat([Trial("ball", "glass", "push", "red", 0.5)]).shape[1]
        arm = Control(Net(width, n, 128, 0.05, seed))
    things = [(f, m) for f in FORMS for m in MATERIALS]
    for i in range(job["trials"]):
        t = trial(rng, lived[int(rng.integers(len(lived)))])
        arm.live(t, comes(t, outcomes, False), None)
        if job["arm"] == "brain" and i < 600:
            shown = trial(rng, (*things[int(rng.integers(len(things)))], str(rng.choice(ACTS))))
            arm.name(shown, arm.lexicon.thing([shown]), act=False)
            arm.name(shown, arm.lexicon.act([shown]), act=True)
    return arm


def life(job: dict) -> list[dict]:
    warnings.simplefilter("ignore", RuntimeWarning)  # a lesson that used all its steps is a lesson
    outcomes = {"named": NAMED, "shared": SHARED}[job["outcomes"]]
    rng = np.random.default_rng([job["founder"], 1])
    lived = split(rng)[0]
    start = time.time()
    adult = grown(job, rng, lived, outcomes)
    glass = [(f, "glass", "drop") for f in FORMS]
    order = np.random.default_rng([job["founder"], 5]).permutation(len(glass))
    met, carried = [glass[i] for i in order[:3]], [glass[i] for i in order[3:]]
    kept = [(f, m, a) for f in FORMS for m in MATERIALS for a in ACTS if (f, m, a) not in glass]
    exam_rng = np.random.default_rng([job["founder"], 6])
    exams = {"met": [trial(exam_rng, p) for p in met * 8],
             "carried": [trial(exam_rng, p) for p in carried * 8],
             "kept": [trial(exam_rng, p) for p in kept * 2]}
    out = []
    for name in job["lives"]:
        arm, rng = copy.deepcopy(adult), np.random.default_rng([job["founder"], 7])
        changed = name != "unchanged"
        world = met if name == "only" else [*(p for p in lived if p not in glass), *met]
        glass_now = False
        done, curve = 0, []
        for stop in AFTER[name]:
            for _ in range(stop - done):
                glass_now = name == "half" and not glass_now
                pairs = met if glass_now else world
                t = trial(rng, pairs[int(rng.integers(len(pairs)))])
                arm.live(t, comes(t, outcomes, changed), None)
            done = stop
            point = {"after": stop}
            for part, trials in exams.items():
                right = [comes(t, outcomes, changed) for t in trials]
                point[part] = round(float(np.mean(arm.predict(trials, True) == right)), 3)
                if job["arm"] == "brain":
                    point[f"{part}, words"] = round(float(np.mean(arm.predict(trials, False)
                                                                  == right)), 3)
            curve.append(point)
        out.append({**{k: v for k, v in job.items() if k != "lives"}, "life": name, "curve": curve,
                    "seconds": round(time.time() - start, 1)})
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--founders", type=int, nargs="+", default=[100, 101])
    p.add_argument("--trials", type=int, default=3000)
    p.add_argument("--lives", nargs="+", default=list(AFTER))
    p.add_argument("--outcomes", nargs="+", default=["named", "shared"])
    p.add_argument("--arms", nargs="+", default=["brain", "backprop", "table"])
    p.add_argument("--settings", type=json.loads, nargs="+", default=[RECIPE])
    p.add_argument("--workers", type=int, default=20)
    p.add_argument("--out")
    a = p.parse_args()
    jobs = [{"arm": arm, "outcomes": o, "founder": f, "trials": a.trials, "settings": s,
             "lives": a.lives}
            for s in a.settings for o in a.outcomes for arm in a.arms for f in a.founders]
    with ProcessPoolExecutor(a.workers) as pool:
        for lives in pool.map(life, jobs):
            for r in lives:
                print(r["outcomes"], r["arm"], r["founder"], r["life"], json.dumps(r["settings"]),
                      r["seconds"], "s", flush=True)
                for key in r["curve"][0]:
                    print(f"   {key:15}", [c[key] for c in r["curve"]], flush=True)
                if a.out:
                    with open(a.out, "a", encoding="utf-8") as f:
                        f.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
