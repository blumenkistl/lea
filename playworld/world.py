"""The play world: things, three acts, and what comes of them. Nothing here is part of a brain.

A thing has a form, a material, a colour and a size. What an act leads to hangs on the form or on
the material, never on colour or size, and nobody tells the brain which. ``NAMED`` outcomes are of
one act each ("rolls" only comes of a push), so that adding up what speaks for each outcome is
enough. ``SHARED`` outcomes may come of any act (it goes away, it stays, it breaks): a wooden
block stays when pushed and goes away on water, a metal ball the other way round. No sum over act,
form and material can say that: act and thing have to be taken together.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from cadence.senses import Things  # brain.py puts the fork on the path

COLOURS = {"red": 0.0, "yellow": 0.17, "green": 0.33, "blue": 0.62, "white": 0.85}
FORMS = {  # round, long, flat, as the playroom reads a shape
    "ball": (1.0, 0.05, 0.05), "egg": (0.85, 0.4, 0.1), "roller": (0.75, 0.8, 0.1),
    "block": (0.1, 0.4, 0.5), "plate": (0.3, 0.1, 1.0), "stick": (0.05, 0.95, 0.4)}
ROUND = {"ball", "egg", "roller"}
MATERIALS = {  # hardness, sheen, how clear it is
    "glass": (0.95, 0.9, 1.0), "china": (0.9, 0.8, 0.1), "rubber": (0.3, 0.4, 0.1),
    "cork": (0.4, 0.05, 0.0), "wood": (0.7, 0.2, 0.0), "metal": (1.0, 0.95, 0.0)}
ACTS = ("push", "drop", "water")
NAMED = ("rolls", "slides", "breaks", "bounces", "lies", "floats", "sinks")
SHARED = ("away", "stays", "broken")
LOOKS = {"rolls": "away", "bounces": "away", "floats": "away", "slides": "stays", "lies": "stays",
         "sinks": "stays", "breaks": "broken"}
EYES = Things({"hue": (0.0, 1.0), "shape": [(0.0, 1.0)] * 3, "size": (0.0, 1.0),
               "material": [(0.0, 1.0)] * 3})
Pair = tuple[str, str, str]  # form, material, act


@dataclass(frozen=True)
class Trial:
    form: str
    material: str
    act: str
    colour: str
    size: float

    @property
    def pair(self) -> Pair:
        return self.form, self.material, self.act


def outcome(form: str, material: str, act: str) -> str:
    if act == "push":
        return "rolls" if form in ROUND else "slides"
    if act == "drop":
        return {"glass": "breaks", "china": "breaks", "rubber": "bounces"}.get(material, "lies")
    return "floats" if material in ("wood", "cork", "rubber") else "sinks"


def label(trial: Trial, outcomes: tuple[str, ...]) -> int:
    name = outcome(*trial.pair)
    return outcomes.index(name if outcomes is NAMED else LOOKS[name])


def observe(trials: list[Trial]) -> dict:
    """What is seen of the things, as the playroom's eyes report it, and which act is meant."""
    eyes = EYES.rows({"hue": [COLOURS[t.colour] for t in trials],
                      "shape": [FORMS[t.form] for t in trials], "size": [t.size for t in trials],
                      "material": [MATERIALS[t.material] for t in trials]})
    return {"eyes": eyes, "act": np.eye(len(ACTS))[[ACTS.index(t.act) for t in trials]]}


def flat(trials: list[Trial]) -> np.ndarray:
    """The same as one row of numbers each, for the controls."""
    seen = observe(trials)
    return np.hstack([*seen["eyes"].values(), seen["act"]])


def trial(rng: np.random.Generator, pair: Pair) -> Trial:
    return Trial(*pair, str(rng.choice(list(COLOURS))), float(rng.uniform(0.1, 0.9)))


def split(rng: np.random.Generator, held: int = 27) -> tuple[list[Pair], list[Pair]]:
    """The pairs of thing and act that are lived, and those that never are. Every thing is met
    with another act, and every form and every material with every act."""
    pairs = [(f, m, a) for f in FORMS for m in MATERIALS for a in ACTS]
    out: list[Pair] = []
    for i in rng.permutation(len(pairs)):
        left = [p for p in pairs if p not in out and p != pairs[i]]
        f, m, a = pairs[i]
        if (any(p[:2] == (f, m) for p in left) and sum(p[0] == f and p[2] == a for p in left) >= 3
                and sum(p[1] == m and p[2] == a for p in left) >= 3):
            out.append(pairs[i])
        if len(out) == held:
            break
    return [p for p in pairs if p not in out], out
