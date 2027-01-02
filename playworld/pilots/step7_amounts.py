"""Pilot: does a small brain learn to add in its synapses, and not only what it has practised?

Unchanged Cadence, apart from Lea, no record of any sentence. It practises sums from 0 + 0 to 9 + 9: two
groups come, it says one of 19 results, and then it hears the right one as a lesson. About a fifth of the
pairs never comes, in neither order. Each arm gives the same sums in another dress:

    dots      two fields of 12 places with so many dots, at other places every time
    frame     the same dots in order from the left, as beads on a counting frame (added after the first sweep)
    words     an input of its own for every digit, left and right: 7 is no nearer to 8 than to 2
    shuffled  dots, but every pair has the result of another pair: here only learning by heart is possible

Beside each brain a plain softmax readout of the same inputs and lessons, and a table of what was practised.
Set before the first run: passed where ``dots`` has at least 80 % of the pairs never practised right in 5 of
6 brains (seeds 0 to 5). Settings are chosen on seeds 100 and 101 only.
Chosen there, and fixed before seeds 0 to 5 were run: dots, 256 neurons, rate 0.001, 200,000 sums, CALMER=1.
With CALMER=1 the lessons get gentler: a third of the rate after half of them, a tenth after three quarters.

    python playworld/pilots/step7_amounts.py OUT.jsonl SEEDS TRIALS [ARMS] [ETA] [NEURONS]
"""

from __future__ import annotations

import json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

for _name in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_name] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vendor" / "cadence" / "src"))

import cadence as cd
import numpy as np

PLACES, RESULTS, WORKERS = 12, 19, 18
CALMER = os.environ.get("CALMER") == "1"
PAIRS = [(a, b) for a in range(10) for b in range(10)]


def split():
    """The pairs never practised, the same for every brain. Every result still comes in practice."""
    rng = np.random.default_rng(2027)
    unordered = [(a, b) for a in range(10) for b in range(a, 10)]
    left, held = {s: sum(a + b == s for a, b in unordered) for s in range(RESULTS)}, set()
    for i in rng.permutation(len(unordered)):
        a, b = unordered[int(i)]
        if left[a + b] > 1 and len(held) < 20:
            left[a + b] -= 1
            held |= {(a, b), (b, a)}
    return [p for p in PAIRS if p not in held], sorted(held)


def shown(arm, pairs, rng):
    x = np.zeros((len(pairs), 20 if arm == "words" else 2 * PLACES))
    for row, pair in zip(x, pairs, strict=True):
        for side, n in enumerate(pair):
            if arm == "words":
                row[10 * side + n] = 1.0
            else:
                at = np.arange(n) if arm == "frame" else rng.choice(PLACES, n, replace=False)
                row[side * PLACES + at] = 1.0
    return x


class Readout:
    """The control without an equilibrium: one layer, softmax, plain gradient steps."""

    def __init__(self, inputs, eta=0.05):
        self.w, self.eta = np.zeros((inputs + 1, RESULTS)), eta

    def _in(self, x):
        return np.hstack([x, np.ones((len(x), 1))])

    def predict(self, x):
        return (self._in(x) @ self.w).argmax(1)

    def lesson(self, x, right):
        z = self._in(x) @ self.w
        p = np.exp(z - z.max())
        self.w -= self.eta * np.outer(self._in(x), p / p.sum() - np.eye(RESULTS)[right])


def one(job):
    arm, seed, trials, eta, neurons = job
    start, practised, held = time.time(), *split()
    rng = np.random.default_rng([seed, 7])
    results = {p: sum(p) for p in PAIRS}
    if arm == "shuffled":
        results = dict(zip(PAIRS, rng.permutation(list(results.values())).tolist(), strict=True))
    inputs = 20 if arm == "words" else 2 * PLACES
    brain = cd.Brain.compose(inputs=inputs, actions=RESULTS, modules=(neurons,), seed=seed, backend="cpu")
    eta = eta or brain.learner.config.eta

    def rate(share):
        brain.retune(learning=replace(brain.learner.config, eta=share * eta, eta_bias=share * eta / 10))

    rate(1.0)
    plain, rows = Readout(inputs), []

    def exam(done):
        row = {"arm": arm, "seed": seed, "eta": eta, "calmer": CALMER, "neurons": neurons, "trials": done}
        look = np.random.default_rng([seed, 8])
        for name, pairs in (("practised", practised), ("never", held)):
            pairs = pairs * (1 if arm in ("words", "frame") else 3)
            x, right = shown(arm, pairs, look), np.array([results[p] for p in pairs])
            said_by = {"brain": np.asarray(brain.predict(x)).reshape(-1), "plain": plain.predict(x)}
            for who, said in said_by.items():
                row[f"{who}_{name}"] = round(float(np.mean(said == right)), 3)
                row[f"{who}_{name}_off_by"] = round(float(np.mean(np.abs(said - right))), 2)
        rows.append({**row, "minutes": round((time.time() - start) / 60, 1)})

    marks = {trials // 8, trials // 4, trials // 2, trials}
    for done in range(1, trials + 1):
        if CALMER and done in (trials // 2, 3 * trials // 4):
            rate(1 / 3 if done == trials // 2 else 0.1)
        pair = practised[int(rng.integers(len(practised)))]
        x = shown(arm, [pair], rng)
        brain.reset()
        brain.lesson(x, [results[pair]])
        plain.lesson(x, results[pair])
        if done in marks:
            exam(done)
    return rows


def main():
    out, seeds, trials = Path(sys.argv[1]), [int(s) for s in sys.argv[2].split(",")], int(sys.argv[3])
    arms = sys.argv[4].split(",") if len(sys.argv) > 4 else ["dots", "words", "shuffled"]
    etas = [float(e) for e in sys.argv[5].split(",")] if len(sys.argv) > 5 else [0.0]
    sizes = [int(n) for n in sys.argv[6].split(",")] if len(sys.argv) > 6 else [128]
    jobs = [(a, s, trials, e, n) for a in arms for e in etas for n in sizes for s in seeds]
    with ProcessPoolExecutor(WORKERS) as pool:
        for rows in pool.map(one, jobs):
            with out.open("a") as f:
                for row in rows:
                    f.write(json.dumps(row) + "\n")
                    print({k: v for k, v in row.items() if "practised_off" not in k}, flush=True)


if __name__ == "__main__":
    main()
