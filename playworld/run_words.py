"""Stage 2: told in words alone, does a brain say what comes of an act it never did with that thing?

``together``: it hears the words of thing and act while it lives what comes of them.
``apart``: it hears things and acts named, and nothing comes of it; what comes of an act it lives in
silence. No word was ever heard with an outcome, nor the words of an act with those of a thing.

    python playworld/run_words.py --founders 0 1 2 3 4 5 --out playworld/results/stage2.jsonl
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
from brain import Listener  # noqa: E402
from words import CELLS, Lexicon  # noqa: E402
from world import ACTS, FORMS, MATERIALS, NAMED, SHARED, Trial, flat, label, split, trial  # noqa: E402

# as in stage 1; the sizes in ``Listener`` were kept after a look at founders 100 and 101
RECIPE: dict = {"learning_surprise": False}


class TwoNets:
    """The control with everything laid out by hand: one map from words to what is seen, taught by
    naming, and before it a net with a hidden layer from what is seen to what comes."""

    def __init__(self, seed: int, outcomes: int, lexicon: Lexicon) -> None:
        from arms import Net

        width = flat([Trial("ball", "glass", "push", "red", 0.5)]).shape[1]
        self.lexicon, self.acts = lexicon, len(ACTS)
        self.net = Net(width, outcomes, 128, 0.05, seed)
        self.eyes = np.zeros((CELLS, width))

    def name(self, t: Trial, heard: np.ndarray, act: bool) -> None:
        seen = flat([t])
        part = slice(-self.acts, None) if act else slice(0, -self.acts)
        self.eyes[:, part] += 0.05 * heard.T @ (seen[:, part] - heard @ self.eyes[:, part])

    def live(self, t: Trial, right: int, heard: np.ndarray | None) -> None:
        self.net.learn(t, right)

    def predict(self, trials: list[Trial], sight: bool) -> np.ndarray:
        x = flat(trials) if sight else self.lexicon.whole(trials) @ self.eyes
        return self.net._run(x)[2].argmax(1)


def life(job: dict) -> dict:
    seed, outcomes = job["founder"], {"named": NAMED, "shared": SHARED}[job["outcomes"]]
    rng, n = np.random.default_rng([seed, 1]), len(outcomes)
    lived, never = split(rng)
    exam = [trial(rng, p) for p in never * 4]
    known = [trial(rng, p) for p in lived]
    lexicon = Lexicon(seed)
    settings = {**job["settings"]}
    if job["arm"] == "no records":
        settings["bound"] = None
    arm = (TwoNets(seed, n, lexicon) if job["arm"] == "two nets"
           else Listener(n, seed, lexicon, **settings))
    start, curve = time.time(), []
    things = [(f, m) for f in FORMS for m in MATERIALS]

    def named(t: Trial) -> Trial:
        """What the words are taken from: with ``wrong names``, from any other thing and act."""
        if job["arm"] != "wrong names":
            return t
        f, m = things[int(rng.integers(len(things)))]
        return trial(rng, (f, m, str(rng.choice(ACTS))))

    def score(trials: list[Trial], sight: bool) -> float:
        right = [label(t, outcomes) for t in trials]
        return round(float(np.mean(arm.predict(trials, sight) == right)), 3)

    for i in range(1, job["trials"] + 1):
        t = trial(rng, lived[int(rng.integers(len(lived)))])
        if job["life"] == "together":
            arm.live(t, label(t, outcomes), lexicon.whole([named(t)]))
        else:
            arm.live(t, label(t, outcomes), None)
        if i <= job["names"]:
            f, m = things[int(rng.integers(len(things)))]
            shown = trial(rng, (f, m, str(rng.choice(ACTS))))
            arm.name(shown, lexicon.thing([named(shown)]), act=False)
            arm.name(shown, lexicon.act([named(shown)]), act=True)
        if i % job["every"] == 0 or i == job["trials"]:
            curve.append({"trials": i, "words, never": score(exam, False),
                          "words, lived": score(known, False), "seen, never": score(exam, True)})
    return {**job, "curve": curve, "seconds": round(time.time() - start, 1)}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--founders", type=int, nargs="+", default=[100, 101])
    p.add_argument("--trials", type=int, default=3000)
    p.add_argument("--names", type=int, default=600)
    p.add_argument("--every", type=int, default=1000)
    p.add_argument("--lives", nargs="+", default=["together", "apart"])
    p.add_argument("--outcomes", nargs="+", default=["named", "shared"])
    p.add_argument("--arms", nargs="+",
                   default=["brain", "no records", "wrong names", "two nets"])
    p.add_argument("--settings", type=json.loads, nargs="+", default=[RECIPE])
    p.add_argument("--workers", type=int, default=20)
    p.add_argument("--out")
    a = p.parse_args()
    jobs = [{"arm": arm, "life": v, "outcomes": o, "founder": f, "trials": a.trials,
             "names": a.names, "every": a.every, "settings": s}
            for s in a.settings for v in a.lives for o in a.outcomes for arm in a.arms
            for f in a.founders]
    with ProcessPoolExecutor(a.workers) as pool:
        for r in pool.map(life, jobs):
            last = r["curve"][-1]
            print(r["life"], r["outcomes"], r["arm"], r["founder"], json.dumps(r["settings"]),
                  [c["words, never"] for c in r["curve"]], "words lived", last["words, lived"],
                  "seen", last["seen, never"], r["seconds"], "s", flush=True)
            if a.out:
                with open(a.out, "a", encoding="utf-8") as f:
                    f.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
