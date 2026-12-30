"""The small brain of the play world: unchanged Cadence, no memory module of our own.

It sees a thing and the act that is meant, says what will come of it, and then lives what really
came, as a lesson on its own answer."""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vendor" / "cadence" / "src"))

import cadence as cd  # noqa: E402
import numpy as np  # noqa: E402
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
