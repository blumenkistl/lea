"""Vergleich: dicht, fest dünn, dünn mit zufälliger Neubildung, dünn mit Kontrast-Neubildung.

Aufgabe: 64 Eingänge, von denen nur 12 etwas über die Klasse sagen; die Klasse (4) kommt aus
einem zufälligen zweischichtigen Lehrernetz über diese 12. Verwaltet wird nur die Projektion
Eingang -> verborgene Schicht (64 x 64 = 4.096 mögliche Synapsen); das Budget der dünnen
Arme ist ein Achtel davon (512). Gemessen: Test-Genauigkeit und welcher Anteil der aktiven
Synapsen an informativen Eingängen hängt (Zufall: 12/64 = 0,19).

    python experiment.py --seeds 0 1 2 --epochs 6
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
from rewire import Rewirer, static_sparse  # noqa: E402

D, INFO, HIDDEN, CLASSES, TEACHER = 64, 12, 64, 4, 24


def data(seed: int, n: int, inputs: int = D):
    rng = np.random.default_rng([seed, 7])
    w1 = rng.normal(size=(INFO, TEACHER)) / np.sqrt(INFO)
    w2 = rng.normal(size=(TEACHER, CLASSES)) / np.sqrt(TEACHER)
    info = rng.choice(inputs, INFO, replace=False)
    x = rng.normal(size=(n, inputs))
    y = np.argmax(np.tanh(x[:, info] @ w1 * 2.0) @ w2, axis=1)
    return x, y, info


def run(arm: str, seed: int, epochs: int, budget: int, every: int, prune: float,
        hidden: int = HIDDEN, inputs: int = D) -> dict:
    warnings.simplefilter("ignore")
    import cadence as cd

    x, y, info = data(seed, 6000, inputs)
    xtr, ytr, xte, yte = x[:4000], y[:4000], x[4000:], y[4000:]
    conn = cd.layered(inputs, hidden, CLASSES, density=1.0, seed=seed)
    graph = cd.NeuralGraph(conn, cd.learning_neuron_model())
    learner = cd.Learner(graph, conn.populations["output"])
    inp, hid = set(conn.populations["input"]), set(conn.populations["hidden"])
    managed = np.flatnonzero([(p in inp and q in hid) for p, q in zip(conn.pre, conn.post)])
    rew = None
    if arm == "static":
        static_sparse(learner, managed, budget, seed=seed)
    elif arm in ("random", "contrast"):
        rew = Rewirer(learner, managed, budget, every=every, prune=prune, regrow=arm, seed=seed)

    def drive(xb):
        d = np.zeros((len(xb), conn.n))
        d[:, :inputs] = xb
        return d

    def accuracy(xs, ys):
        return float(np.mean(learner.predict(drive(xs)) == ys))

    rng = np.random.default_rng([seed, 11])
    curve, t0 = [], time.perf_counter()
    for epoch in range(epochs):
        order = rng.permutation(len(xtr))
        for b in range(0, len(order), 32):
            rows = order[b:b + 32]
            state, _ = learner.step(drive(xtr[rows]), ytr[rows])
            if rew is not None:
                rew.observe(state)
        curve.append(round(accuracy(xte, yte), 4))
    plastic = learner.plastic_synapses[managed]
    eff = np.asarray(learner.brain.efficacy)[managed]
    live = plastic if arm != "dense" else np.ones_like(plastic)
    pre = np.asarray(conn.pre)[managed]
    on_info = float(np.isin(pre[live], info).mean())
    # bei "dense": Anteil des Gewichtsbetrags auf informativen Eingängen, zum Vergleich
    mass = float(np.abs(eff)[np.isin(pre, info)].sum() / np.abs(eff).sum())
    return {"arm": arm, "seed": seed, "hidden": hidden, "inputs": inputs, "test": curve[-1], "curve": curve,
            "active": int(live.sum()), "on_informative": round(on_info, 3),
            "weight_on_informative": round(mass, 3),
            "rewires": 0 if rew is None else rew.rebuilt,
            "seconds": round(time.perf_counter() - t0, 1)}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    p.add_argument("--arms", nargs="+", default=["dense", "static", "random", "contrast"])
    p.add_argument("--epochs", type=int, default=6)
    p.add_argument("--budget", type=int, default=512)
    p.add_argument("--hidden", type=int, nargs="+", default=[HIDDEN])
    p.add_argument("--inputs", type=int, default=D)
    p.add_argument("--per-neuron", type=int, nargs="+",
                   help="Synapsen je verborgenem Neuron; ersetzt --budget (Budget = Wert x hidden)")
    p.add_argument("--jobs", type=int, default=1, help="parallele Prozesse, je ein Thread")
    p.add_argument("--every", type=int, default=25)
    p.add_argument("--prune", type=float, default=0.1)
    p.add_argument("--out", type=Path, default=Path("results.jsonl"))
    a = p.parse_args()
    tasks = []
    for hidden in a.hidden:
        budgets = [k * hidden for k in a.per_neuron] if a.per_neuron else [a.budget]
        for seed in a.seeds:
            for arm in a.arms:
                # "dense" kennt kein Budget und läuft je Größe und Seed nur einmal
                for budget in budgets[:1] if arm == "dense" else budgets:
                    tasks.append((arm, seed, a.epochs, budget, a.every, a.prune, hidden, a.inputs))
    tasks.sort(key=lambda t: -t[6])  # die langen Läufe zuerst
    with a.out.open("a") as sink, ProcessPoolExecutor(
            a.jobs, mp_context=multiprocessing.get_context("spawn")) as pool:
        for done in as_completed([pool.submit(run, *t) for t in tasks]):
            row = done.result()
            print(json.dumps(row), flush=True)
            sink.write(json.dumps(row) + "\n")
            sink.flush()


if __name__ == "__main__":
    main()
