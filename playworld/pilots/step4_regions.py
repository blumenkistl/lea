"""Two regions for thinking in one brain, against one region of the same size (JOINT.md).

    python playworld/pilots/step4_regions.py SEED one|regions|random LIFE SECONDS [WIDTH QUESTIONS PLAYED]

Cadence unchanged: synapses into the association are silenced (weight 0, not plastic). In ``regions``
half of it hears words and her memory of sentences, the other half sees; both hear the turn, her own
voice, the records of what she saw and the working trace of both halves, and both speak through the same
motors, so that they settle together. In ``random`` every source neuron loses as many synapses, but to
neurons of both halves. Afterwards she practises the play world alone, with the full lesson rate: what
does that cost the sentences? A LIFE that is there already goes on.
"""
# ruff: noqa: E402
import sys
import threading
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import lea as lea_module
import trainer as trainer_module
from lea import OWN, TURN, Lea
from seeing import SIGHT

CATEGORIES = ["geography", "countries", "basics", "people"]
HEARS, SEES = 1, 2


def silence(lea: Lea, how: str) -> np.ndarray:
    """Silences synapses into the association and returns which."""
    connectome, learner = lea.brain.connectome, lea.brain.learner
    place = {name: np.asarray(at) for name, at in connectome.populations.items()}
    pre, post = np.asarray(connectome.pre), np.asarray(connectome.post)
    association = place["association"]
    half = np.zeros(connectome.n, int)
    half[association[:len(association) // 2]], half[association[len(association) // 2:]] = HEARS, SEES
    source = np.zeros(connectome.n, int)  # 0: heard by both halves
    for name in ("sensory", "history"):
        source[place[name][:OWN]] = HEARS
        source[place[name][TURN]] = 0
        source[place[name][OWN:OWN + SIGHT]] = SEES
    for name in ("longterm", "longterm_missing", "message"):
        source[place[name]] = HEARS
    off = (half[post] > 0) & (source[pre] > 0) & (half[post] != source[pre])
    if how == "random":
        rng = np.random.default_rng(lea.state["seed"] + 77)
        into = np.flatnonzero(half[post] > 0)
        into = into[np.argsort(pre[into], kind="stable")]
        for out in np.split(into, np.flatnonzero(np.diff(pre[into])) + 1):
            off[out] = rng.permutation(off[out])
    efficacy = np.array(learner.brain.efficacy)
    efficacy[off] = 0.0
    learner.brain.efficacy = efficacy
    learner.plastic_synapses[off] = False
    return off


def main(seed: int, how: str, life: str, seconds: float, width: int = 512, questions: int = 720,
         played: int = 250) -> None:
    started = time.time()
    lea_module.MIDDLE = width
    Lea._split = lambda self, turn, own: None  # since then a newborn has the two regions
    trainer_module.EXAM_FACTS = 40
    lea = Lea(Path(life), seed=seed)
    off = None
    if how != "one":
        before = np.array(lea.brain.learner.brain.efficacy)
        off = silence(lea, how)
        if lea.state["training"] and before[off].any():
            raise SystemExit("this life was not silenced so")
        lea.save()
        print(seed, how, "silenced", int(off.sum()), "of", len(off), flush=True)
    trainer = trainer_module.Trainer(lea)
    exam = trainer.exam

    def report(name: str, result: dict) -> dict:
        print(seed, how, name, round(time.time() - started), "s", result, flush=True)
        return result

    def exam_of_run(number: int, *a) -> dict:
        result = report("exam", exam(number, *a))
        if lea.state["training"] and lea.state["training"][-1]["asked"] >= questions:
            trainer.stop_requested.set()  # the facts that are left are not read to her
        return result

    trainer.exam = exam_of_run
    threading.Timer(seconds, trainer.stop_requested.set).start()
    trainer.run(questions, "small", CATEGORIES, False, True)
    run = lea.state["training"][-1]
    print(seed, how, {k: run.get(k) for k in ("asked", "judged", "misjudged", "played")}, flush=True)
    trainer_module.EXAM_FACTS, trainer_module.JUDGED_EXAM = 60, 40
    report("before play alone", exam(900, [], True))
    rng = np.random.default_rng([seed, 9])
    with lea.lock:
        lea.set_lesson_rate(1.0)
        for _ in range(played):
            lea.play(rng)
    lea.save()
    report("after play alone", exam(900, [], True))
    if off is not None:
        for brain in (lea.brain, lea.twin().brain):
            silent = not np.asarray(brain.learner.brain.efficacy)[off].any()
            print(seed, how, "still silent:", silent, flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2], sys.argv[3], float(sys.argv[4]), *map(int, sys.argv[5:]))
