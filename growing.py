"""Lea's regions for thinking, and how a living Lea gets another one.

Her brain thinks in one association region. A newborn with eyes has it in two halves: one hears words
and her memory of sentences, the other sees; both hear the turn, her own voice, the records of what she
saw and the working trace of both, and speak through the same motors, so that they settle together as
one brain. No program chooses between them. A region added later hears everything. Until lessons give it
weight it says nothing, so she answers as before; what she knew can be sheltered: its synapses then
learn at a quarter of their step. That this keeps old abilities through new ones is not measured.
"""

from __future__ import annotations

import time

import numpy as np

WORDS, SIGHTS = "words", "sights"
SIZES = (128, 256, 512)
WIDEST = 4096  # neurons for thinking; every one of them takes part in every moment
SHELTERED = 0.25  # of its step, for what she knew before the last region came


class Growing:
    """The part of ``Lea`` that holds her regions; ``state["regions"]`` is missing in an older life."""

    def regions(self) -> list[dict]:
        width = len(self.brain.connectome.populations["association"])
        return self.state.get("regions") or [{"name": "Denken", "neurons": width}]

    def _split(self, turn: int, own: int) -> None:
        """At birth: silences the synapses that bring words into the seeing half and sights into the
        other. ``own`` channels are her ears', then come her eyes' and the acts', then her own voice's."""
        connectome, learner = self.brain.connectome, self.brain.learner
        place = {name: np.asarray(at) for name, at in connectome.populations.items()}
        association = place["association"]
        first = len(association) // 2
        half, source = np.zeros(connectome.n, int), np.zeros(connectome.n, int)  # 0: heard by both
        half[association[:first]], half[association[first:]] = 1, 2
        for name in ("sensory", "history"):
            source[place[name][:own]] = 1
            source[place[name][turn]] = 0
            source[place[name][own:self.own]] = 2
        for name in ("longterm", "longterm_missing", "message"):
            source[place[name]] = 1
        pre, post = np.asarray(connectome.pre), np.asarray(connectome.post)
        silent = (half[post] > 0) & (source[pre] > 0) & (half[post] != source[pre])
        efficacy = np.array(learner.brain.efficacy)
        efficacy[silent] = 0.0
        learner.brain.efficacy = efficacy
        learner.plastic_synapses[silent] = False
        self.state["regions"] = [{"name": "Sprache", "neurons": first, "hears": WORDS},
                                 {"name": "Sehen und Erleben", "neurons": len(association) - first,
                                  "hears": SIGHTS}]

    def _shelter(self, share: float) -> None:
        """Scales the step of every synapse that does not touch the newest region."""
        connectome, learner = self.brain.connectome, self.brain.learner
        new = np.zeros(connectome.n, bool)
        newest = self.regions()[-1]["neurons"]
        for name in ("association", "prefrontal"):  # the working trace has a neuron for each of hers
            new[np.asarray(connectome.populations[name])[-newest:]] = True
        rate = np.ones(connectome.synapses) if learner.synapse_rate is None else np.array(
            learner.synapse_rate)
        rate[~(new[np.asarray(connectome.pre)] | new[np.asarray(connectome.post)])] *= share
        learner.synapse_rate = rate

    def add_region(self, name: str, neurons: int, shelter: bool = True) -> list[dict]:
        """Another region beside the ones she has; she keeps all she knows. The life before it stays on
        the disk as the one before a training does."""
        from lea import LeaError

        name = " ".join(str(name).split())
        with self.lock:
            self._not_training()
            if not 1 <= len(name) <= 40:
                raise LeaError("Bitte einen Namen mit höchstens 40 Zeichen eingeben.")
            if name.lower() in {r["name"].lower() for r in self.regions()}:
                raise LeaError("Einen Bereich mit diesem Namen hat Lea schon.")
            if type(neurons) is not int or neurons not in SIZES:
                raise LeaError("Diese Größe gibt es für einen Bereich nicht.")
            if sum(r["neurons"] for r in self.regions()) + neurons > WIDEST:
                raise LeaError(f"Mehr als {WIDEST} Neuronen zum Denken gehen nicht.")
            self.back_up()
            try:
                regions = [dict(r) for r in self.regions()]
                if regions[-1].get("shelters"):
                    self._shelter(1 / SHELTERED)  # the last newcomer's shelter ends with its being the last
                self.brain = self.brain.grow(association=neurons)
                self._link_facts(self.brain)
                self.state["regions"] = [*regions, {
                    "name": name, "neurons": neurons, "born": time.strftime("%Y-%m-%d %H:%M"),
                    "shelters": bool(shelter)}]
                if shelter:
                    self._shelter(SHELTERED)
                self._still_hears = self.latest = None
                self.save()
            except Exception:
                self._load()
                raise
            return self.regions()

    def areas(self, activity: np.ndarray) -> list[dict]:
        """How many neurons of each region are active, for the page."""
        out, at = [], 0
        for region in self.regions():
            part = activity[at:at + region["neurons"]]
            out.append({"name": region["name"], "neurons": len(part), "active": int(np.sum(part > 0.05))})
            at += region["neurons"]
        return out
