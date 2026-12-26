"""Strukturelle Plastizität für Cadence, als Prototyp außerhalb der Bibliothek.

Ein ``Rewirer`` hält von einer Menge verwalteter Synapsen genau ``budget`` aktiv. Alle
``every`` Lektionen baut er den Anteil ``prune`` der aktiven Synapsen mit dem kleinsten
Betrag ab (Gewicht 0, eingefroren) und bildet gleich viele neu, mit Gewicht 0 und
lernfähig:

- ``regrow="contrast"``: dort, wo der lokale Lernkontrast der Synapse seit dem letzten
  Umbau am größten war. Der Kontrast hängt nur von den beiden Neuronen der Synapse ab
  (Aktivität in der freien und den angestupsten Phasen), die Regel bleibt also lokal.
- ``regrow="random"``: zufällig unter den abgebauten (wie SET, Mocanu et al. 2018).

Die Bibliothek bleibt unverändert: Es werden nur ``learner.brain.efficacy`` und die
vorhandene Maske ``learner.plastic_synapses`` gesetzt, die ein Checkpoint schon speichert.
Ein reziprokes Paar wird immer gemeinsam abgebaut oder gebildet.
"""

from __future__ import annotations

import numpy as np


class Rewirer:
    def __init__(self, learner, synapses, budget: int, *, every: int = 50, prune: float = 0.1,
                 regrow: str = "contrast", seed: int = 0) -> None:
        if regrow not in ("contrast", "random"):
            raise ValueError("regrow must be 'contrast' or 'random'")
        self.learner = learner
        reverse = learner.reverse
        managed = np.asarray(synapses, dtype=np.int64)
        # eine Einheit je Synapse oder je reziprokem Paar (der kleinere Index steht dafür)
        partner = reverse[managed]
        keep = (partner < 0) | (managed < partner)
        self.units = managed[keep]
        self.partner = reverse[self.units]
        if not 0 < budget <= len(self.units):
            raise ValueError("budget must lie between 1 and the managed synapses")
        self.budget, self.every, self.prune, self.regrow = int(budget), int(every), prune, regrow
        self.rng = np.random.default_rng(seed)
        self.score = np.zeros(len(self.units))
        self.calls = self.rebuilt = 0
        self.active = np.zeros(len(self.units), dtype=bool)
        self.active[self.rng.choice(len(self.units), self.budget, replace=False)] = True
        self._install(start=self.active.copy(), stop=~self.active)

    # -- Hilfen ------------------------------------------------------------------------
    def _both(self, unit_mask: np.ndarray) -> np.ndarray:
        idx = self.units[unit_mask]
        other = self.partner[unit_mask]
        return np.concatenate([idx, other[other >= 0]])

    def _install(self, start: np.ndarray, stop: np.ndarray) -> None:
        """``stop``: Gewicht 0 und eingefroren. ``start``: Gewicht 0, lernfähig, Optimizer neu."""
        learner = self.learner
        eff = np.array(learner.brain.efficacy)
        off, on = self._both(stop), self._both(start)
        eff[off] = 0.0
        learner.plastic_synapses[off] = False
        learner.plastic_synapses[on] = True
        for name in ("velocity", "second_moment"):
            getattr(learner, name)[on] = 0.0
        learner.brain.efficacy = eff

    # -- in der Trainingsschleife ----------------------------------------------------
    def observe(self, learned) -> None:
        """Nach jeder Lektion: den Kontrast der verwalteten Synapsen sammeln, dann ggf. umbauen."""
        self.calls += 1
        if self.regrow == "contrast" and learned.nudged is not None and learned.free is not None:
            edges, _ = self.learner.contrast(learned.free, learned.nudged, learned.opposite)
            c = np.abs(edges[self.units])
            has = self.partner >= 0
            c[has] = 0.5 * (c[has] + np.abs(edges[self.partner[has]]))
            self.score += c
        if self.calls % self.every == 0:
            self.rewire()

    def rewire(self) -> int:
        k = int(round(self.prune * self.budget))
        if k == 0:
            return 0
        eff = np.abs(np.asarray(self.learner.brain.efficacy)[self.units])
        live = np.flatnonzero(self.active)
        dead = np.flatnonzero(~self.active)
        gone = live[np.argsort(eff[live], kind="stable")[:k]]
        if self.regrow == "contrast":
            order = dead[np.argsort(-self.score[dead], kind="stable")]
            born = order[:k]
        else:
            born = self.rng.choice(dead, size=min(k, len(dead)), replace=False)
        stop = np.zeros_like(self.active)
        start = np.zeros_like(self.active)
        stop[gone], start[born] = True, True
        self.active[gone], self.active[born] = False, True
        self._install(start=start, stop=stop)
        self.score[:] = 0.0
        self.rebuilt += 1
        return k


def static_sparse(learner, synapses, budget: int, seed: int = 0) -> np.ndarray:
    """Feste, zufällig dünne Verdrahtung mit demselben Budget: die Kontrolle ohne Umbau."""
    r = Rewirer(learner, synapses, budget, every=10**12, prune=0.0, regrow="random", seed=seed)
    return r.active
