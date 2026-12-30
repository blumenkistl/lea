"""The small brain of the play world: unchanged Cadence, no memory module of our own.

It sees a thing and the act that is meant, says what will come of it, and then lives what really
came, as a lesson on its own answer."""

from __future__ import annotations

import copy
import os
import sys
from dataclasses import replace
from pathlib import Path

for _name in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_name, "1")  # before numba: a small brain is no faster on more
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vendor" / "cadence" / "src"))

import cadence as cd  # noqa: E402
import numpy as np  # noqa: E402
from words import CELLS, Lexicon  # noqa: E402
from world import ACTS, EYES, Trial, observe  # noqa: E402


class Player:
    def __init__(self, outcomes: int, seed: int, modules: tuple[int, ...] = (128,),
                 eta: float | None = None, **settings) -> None:
        self.brain = cd.Brain.compose(senses={"eyes": EYES.widths, "act": len(ACTS)},
                                      actions=outcomes, modules=modules, seed=seed, backend="cpu",
                                      **settings)
        if eta is not None:
            self.brain.retune(learning=replace(self.brain.learner.config, eta=eta,
                                               eta_bias=eta / 10))

    def live(self, t: Trial, right: int) -> int:
        """What it expected; then it learns what came. Each trial is a moment of its own: nothing
        of the last one still rings, and its memories of moments are not asked."""
        self.brain.reset()
        said = int(self.predict([t])[0])
        self.brain.lesson(observe([t]), [right])
        return said

    def predict(self, trials: list[Trial]) -> np.ndarray:
        """Free answers of a brain at rest, which learns nothing from them."""
        return np.asarray(self.brain.predict(observe(trials))).reshape(-1)


class Listener:
    """The brain of stage 2: it also hears. What is named is kept in its records of bound moments;
    a word heard alone brings back what was seen with it, and the brain settles on that."""

    def __init__(self, outcomes: int, seed: int, lexicon: Lexicon, code: int = 512,
                 bound: int | None = 2048, reads: str = "both", modules: tuple[int, ...] = (128,),
                 **settings) -> None:
        self.lexicon = lexicon
        self.brain = cd.Brain.compose(
            senses={"eyes": EYES.widths, "act": len(ACTS), "words": CELLS}, actions=outcomes,
            code=code, bound=bound, cortex_reads=reads, modules=modules, seed=seed, backend="cpu",
            **settings)

    def name(self, t: Trial, heard: np.ndarray, act: bool) -> None:
        """A thing or an act is shown and named; nothing comes of it."""
        seen = observe([t])
        self.brain.reset()
        self.brain.act({"act" if act else "eyes": seen["act" if act else "eyes"], "words": heard},
                       greedy=True)

    def live(self, t: Trial, right: int, heard: np.ndarray | None) -> None:
        self.brain.reset()
        self.brain.lesson({**observe([t]), **({} if heard is None else {"words": heard})}, [right])

    def predict(self, trials: list[Trial], sight: bool) -> np.ndarray:
        """Free answers of a copy, each at rest: to what it sees, or to words alone."""
        return self._answer(trials, sight)[1]

    def shares(self, t: Trial, sight: bool) -> np.ndarray:
        """How strongly the settled brain leans to each outcome; the largest is its answer."""
        agent = self._answer([t], sight)[0].basal_ganglia
        return np.asarray(agent.probabilities(agent.state)).reshape(-1)

    def _answer(self, trials: list[Trial], sight: bool) -> tuple[cd.Brain, np.ndarray]:
        twin = copy.deepcopy(self.brain)
        twin.reset()
        given = observe(trials) if sight else {"words": self.lexicon.whole(trials)}
        return twin, np.asarray(twin.act(given, greedy=True)).reshape(-1)
