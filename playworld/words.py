"""Stage 2: words. Each is a token of the play world's own, cells drawn for one brain and that word,
with nothing in it of what it means. The words of one moment are heard together."""

from __future__ import annotations

import numpy as np
from world import ACTS, FORMS, MATERIALS, Trial

CELLS, LIT = 128, 6


class Lexicon:
    def __init__(self, seed: int) -> None:
        rng = np.random.default_rng([seed, 2])
        self.codes = {}
        for word in (*FORMS, *MATERIALS, *ACTS):
            self.codes[word] = np.zeros(CELLS)
            self.codes[word][rng.choice(CELLS, LIT, replace=False)] = 1.0

    def heard(self, said: list[tuple[str, ...]]) -> np.ndarray:
        return np.array([np.max([self.codes[w] for w in words], axis=0) for words in said])

    def thing(self, trials: list[Trial]) -> np.ndarray:
        """ "Glass, ball": what a thing is called."""
        return self.heard([(t.form, t.material) for t in trials])

    def act(self, trials: list[Trial]) -> np.ndarray:
        return self.heard([(t.act,) for t in trials])

    def whole(self, trials: list[Trial]) -> np.ndarray:
        """ "Glass, ball, drop": the thing and what is done with it."""
        return self.heard([t.pair for t in trials])
