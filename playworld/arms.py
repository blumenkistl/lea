"""The controls: they live the same trials in the same order as the brain."""

from __future__ import annotations

import numpy as np
from world import Trial, flat


class Table:
    """Remembers what came of each thing and act; of a pair it never met, what mostly comes of
    the act."""

    def __init__(self, outcomes: int) -> None:
        self.pairs: dict = {}
        self.acts: dict = {}
        self.outcomes = outcomes

    def learn(self, t: Trial, right: int) -> None:
        for store, key in ((self.pairs, t.pair), (self.acts, t.act)):
            store.setdefault(key, np.zeros(self.outcomes))[right] += 1

    def predict(self, trials: list[Trial]) -> np.ndarray:
        none = np.zeros(self.outcomes)
        return np.array([int(np.argmax(self.pairs.get(t.pair, self.acts.get(t.act, none))))
                         for t in trials])


class Net:
    """Softmax by gradient descent, one trial at a time; with ``hidden`` a layer between, taught
    by backpropagation."""

    def __init__(self, inputs: int, outcomes: int, hidden: int, rate: float, seed: int) -> None:
        rng = np.random.default_rng(seed)
        self.rate, self.hidden = rate, hidden
        self.a = rng.normal(0, 1 / np.sqrt(inputs), (inputs + 1, hidden)) if hidden else None
        self.b = np.zeros(((hidden or inputs) + 1, outcomes))
        if hidden:
            self.b = rng.normal(0, 1 / np.sqrt(hidden), self.b.shape)

    def _run(self, x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        x = np.hstack([x, np.ones((len(x), 1))])
        h = x if self.a is None else np.hstack([np.tanh(x @ self.a), np.ones((len(x), 1))])
        z = h @ self.b
        p = np.exp(z - z.max(1, keepdims=True))
        return x, h, p / p.sum(1, keepdims=True)

    def learn(self, t: Trial, right: int) -> None:
        x, h, p = self._run(flat([t]))
        error = -p
        error[0, right] += 1.0
        if self.a is not None:
            back = (error @ self.b.T)[:, :-1] * (1 - h[:, :-1] ** 2)
            self.a += self.rate * x.T @ back
        self.b += self.rate * h.T @ error

    def predict(self, trials: list[Trial]) -> np.ndarray:
        return self._run(flat(trials))[2].argmax(1)
