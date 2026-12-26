"""Sparsame Aktivität: pro Beispiel bleiben nur die k aktivsten verborgenen Neuronen aktiv.

Freie Phase ohne Maske, Auswahl der k Neuronen mit der größten Aktivität, dann freie und
beide angestupsten Phasen mit derselben Maske (``settle_batch(mask=...)``). Die Bibliothek
bleibt unverändert. Achtung: die erste, unmaskierte Phase rechnet alle Neuronen mit; der
Versuch misst Verhalten, keinen Tempogewinn.

Vergessen: Aufgabe A (Eingänge + Kontext a), danach Aufgabe B (gleiche Eingangsverteilung,
anderer Lehrer, Kontext b) ohne Wiederholung von A. Arme:

- ``topk``: die k aktivsten; mit k = hidden ist es der normale Lernschritt (``--check``)
- ``narrow``: normales Netz mit nur k verborgenen Neuronen (gleich viele aktive)
- ``fixed``: k zufällige Neuronen je Aufgabe, fest zugeteilt. Die Maske verrät dem Netz die
  Aufgabe, der Arm ist also eine Kontrolle mit Zusatzwissen, kein fairer Gegner.

``joint`` übt A und B gemischt: was das Netz ohne Vergessen könnte.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from experiment import CLASSES, D, data  # noqa: E402

CONTEXT = 8  # Kontext-Eingänge je Aufgabe


class SparseLearner:
    def __init__(self, learner, hidden, k: int, fixed=None) -> None:
        self.learner, self.hidden, self.k, self.fixed = learner, np.asarray(hidden), k, fixed
        self.off = k >= len(self.hidden)

    def free(self, drive, task=0):
        """(freier Zustand, Maske); die Maske ist None, wenn alle aktiv sein dürfen."""
        lr, cfg = self.learner, self.learner.config
        free = None
        if self.off:
            return lr.free(drive), None
        mask = np.ones(drive.shape)
        mask[:, self.hidden] = 0.0
        if self.fixed is not None:
            mask[:, self.hidden[self.fixed[task]]] = 1.0
        else:
            free = lr.free(drive)
            s = free.activation[:, self.hidden]
            win = np.argpartition(-s, self.k - 1, axis=1)[:, :self.k]
            np.put_along_axis(mask, self.hidden[win], 1.0, axis=1)
        return lr.brain.settle_batch(drive, steps=cfg.free_steps, state=free, mask=mask,
                                     tolerance=cfg.tolerance), mask

    def step(self, drive, labels, task=0) -> None:
        lr, cfg = self.learner, self.learner.config
        free, mask = self.free(drive, task)
        target, phases = lr.targets(labels), []
        for sign in (1.0, -1.0):
            nudge = lr.nudge_for(target, sign * cfg.beta)
            phases.append(lr.brain.settle_batch(
                drive, steps=cfg.nudged_steps, state=free, mask=mask, nudge=nudge,
                tolerance=lr._finite_nudge_tolerance(nudge)))
        lr.update(free, *phases)

    def predict(self, drive, task=0):
        state, mask = self.free(drive, task)
        out = state.activation[:, self.learner.output_index]
        return np.argmax(out, axis=1), state.activation[:, self.hidden], mask


def build(seed: int, hidden: int):
    import cadence as cd
    conn = cd.layered(D + 2 * CONTEXT, hidden, CLASSES, density=1.0, seed=seed)
    learner = cd.Learner(cd.NeuralGraph(conn, cd.learning_neuron_model()),
                         conn.populations["output"])
    return conn, learner


def tasks(seed: int, n_neurons: int, context: float):
    out = []
    for t in (0, 1):
        x, y, _ = data(seed + 1000 * t, 5000)
        d = np.zeros((len(x), n_neurons))
        d[:, :D] = x
        d[:, D + t * CONTEXT:D + (t + 1) * CONTEXT] = context
        out.append((d[:4000], y[:4000], d[4000:], y[4000:]))
    return out


def run(arm: str, k: int, order: str, seed: int, hidden: int, epochs: int, context: float) -> dict:
    warnings.simplefilter("ignore")
    t0 = time.perf_counter()
    conn, learner = build(seed, k if arm == "narrow" else hidden)
    pop = conn.populations["hidden"]
    fixed = None
    if arm == "fixed":
        pick = np.random.default_rng([seed, 5])
        fixed = [pick.choice(hidden, k, replace=False) for _ in (0, 1)]
    net = SparseLearner(learner, pop, k, fixed)
    both = tasks(seed, conn.n, context)
    rng = np.random.default_rng([seed, 11])

    def test():
        return [round(float(np.mean(net.predict(both[t][2], t)[0] == both[t][3])), 4)
                for t in (0, 1)]

    curve = [test()]
    phases = [(0,), (1,)] if order == "seq" else [(0, 1)]
    for phase in phases:
        for _ in range(epochs):
            batches = [(t, rows) for t in phase
                       for rows in np.array_split(rng.permutation(4000), 125)]
            if len(phase) > 1:
                batches = [batches[i] for i in rng.permutation(len(batches))]
            for t, rows in batches:
                net.step(both[t][0][rows], both[t][1][rows], t)
            curve.append(test())
    # wie oft gewinnt jedes Neuron je Aufgabe; Überlappung = Kosinus der beiden Häufigkeiten
    use, eff = [], []
    for t in (0, 1):
        _, s, mask = net.predict(both[t][2], t)
        use.append(np.ones(s.shape[1]) if mask is None else mask[:, pop].mean(0))
        p = np.abs(s)
        eff.append(float(np.mean(p.sum(1) ** 2 / (p.shape[1] * (p ** 2).sum(1) + 1e-12))))
    overlap = float(use[0] @ use[1] / np.sqrt((use[0] @ use[0]) * (use[1] @ use[1])))
    return {"arm": arm, "k": k, "order": order, "seed": seed, "hidden": hidden,
            "epochs": epochs, "context": context,
            "a_before": curve[epochs][0] if order == "seq" else None,
            "a": curve[-1][0], "b": curve[-1][1], "curve": curve,
            "effective_active": round(float(np.mean(eff)), 3), "overlap": round(overlap, 3),
            "never_used": round(float(np.mean((use[0] + use[1]) == 0)), 3),
            "seconds": round(time.perf_counter() - t0, 1)}


def check() -> None:
    """k = hidden muss Learner.step bitgenau treffen; mit Maske dürfen stille Neuronen nicht lernen."""
    conn, a = build(0, 64)
    _, b = build(0, 64)
    x, y, *_ = tasks(0, conn.n, 1.0)[0]
    net = SparseLearner(b, conn.populations["hidden"], 64)
    for i in range(0, 640, 32):
        a.step(x[i:i + 32], y[i:i + 32])
        net.step(x[i:i + 32], y[i:i + 32])
    assert np.array_equal(a.brain.efficacy, b.brain.efficacy)
    assert np.array_equal(a.brain.bias, b.brain.bias)
    assert np.array_equal(a.predict(x[:500]), net.predict(x[:500])[0])
    net = SparseLearner(b, conn.populations["hidden"], 6)
    _, mask = net.free(x[:1])
    assert mask[0, net.hidden].sum() == 6
    before = np.array(b.brain.efficacy)
    net.step(x[:1], y[:1])
    moved = np.asarray(b.brain.efficacy) != before
    silent = mask[0] == 0
    assert moved.any() and not (moved & (silent[conn.pre] | silent[conn.post])).any()
    print("check: k=hidden bitgleich mit Learner.step; stille Neuronen lernen nicht")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4, 5])
    p.add_argument("--hidden", type=int, default=256)
    p.add_argument("--percent", type=int, nargs="+", default=[25, 10, 5])
    p.add_argument("--arms", nargs="+", default=["topk", "narrow", "fixed"])
    p.add_argument("--orders", nargs="+", default=["seq", "joint"])
    p.add_argument("--epochs", type=int, default=10)
    p.add_argument("--context", type=float, nargs="+", default=[1.0])
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--out", type=Path, default=Path("results_sparse.jsonl"))
    a = p.parse_args()
    if a.check:
        return check()
    cells = [("topk", a.hidden)] + [(arm, max(1, round(a.hidden * q / 100)))
                                    for q in a.percent for arm in a.arms]
    jobs = [(arm, k, order, seed, a.hidden, a.epochs, c) for c in a.context
            for order in a.orders for arm, k in cells for seed in a.seeds]
    with a.out.open("a") as sink, ProcessPoolExecutor(
            a.jobs, mp_context=multiprocessing.get_context("spawn")) as pool:
        for done in as_completed([pool.submit(run, *j) for j in jobs]):
            sink.write(json.dumps(done.result()) + "\n")
            sink.flush()


if __name__ == "__main__":
    main()
