"""What the trainer teaches: general knowledge from the category files ``knowledge/*.json``.

The facts of a fifth of all answers are held out, together with the wording that adds ``NEW_WORD``:
they appear in exams only. So an exam never asks for a word a lesson has taught. The rules for sums
(``reckoning.py``) are all taught, whatever the size: there the exam asks for new sums.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from knowledge import FOLDER, tokenize
from reckoning import TOPIC as RULE

NEW_WORD = "eigentlich"


@dataclass(frozen=True)
class Fact:
    words: tuple[str, ...]
    marked: int
    questions: tuple[str, ...]
    topic: str
    about: str = ""  # what the sentence is about; sentences about one thing are told together
    before: tuple[tuple[str, ...], ...] = ()  # the sentences of a story that she heard just before

    @property
    def value(self) -> str:
        return self.words[self.marked]

    def question(self, rng: np.random.Generator, new_wording: bool = False) -> list[str]:
        words = tokenize(str(rng.choice(self.questions)))
        return [*words[:-1], NEW_WORD, *words[-1:]] if new_wording else words


def held_out(word: str) -> bool:
    digest = hashlib.blake2b(b"exam " + word.lower().encode(), digest_size=1).digest()
    return digest[0] < 51


def load(path: Path) -> list[Fact]:
    rows = json.loads(path.read_text(encoding="utf-8"))["facts"]
    return [Fact(tuple(tokenize(r["sentence"].replace("*", ""))),
                 len(tokenize(r["sentence"].split("*")[0])), tuple(r["questions"]), r["topic"],
                 r.get("wikidata") or r.get("subject", ""),
                 tuple(tuple(tokenize(s)) for s in r.get("before", ())))
            for r in rows]


FILES = sorted(FOLDER.glob("*.json"))
TITLES = {p.stem: json.loads(p.read_text(encoding="utf-8"))["title"] for p in FILES}
CATEGORIES = {p.stem: load(p) for p in FILES}
RING = 5  # sentences told about one thing
SIZES = {"small": 0.2, "medium": 0.5, "large": 1.0}  # the share of each topic, best known first


def choose(categories: list[str], size: str = "large") -> list[Fact]:
    """The best-known facts of every topic in these categories; a file lists each by fame."""
    topics: dict[str, list[Fact]] = {}
    for name in categories:
        for fact in CATEGORIES[name]:
            topics.setdefault(fact.topic, []).append(fact)
    return [f for topic, facts in topics.items()
            for f in facts[: len(facts) if topic == RULE else max(1, round(SIZES[size] * len(facts)))]]


def rings(facts: list[Fact]) -> list[list[Fact]]:
    """Facts about the same thing, one per topic, in the order she is to tell them."""
    groups: dict[str, dict[str, Fact]] = {}
    for i, fact in enumerate(facts):
        groups.setdefault(fact.about or f"alone {i}", {}).setdefault(fact.topic, fact)
    return [list(group.values())[:RING] for group in groups.values()]


def taught(facts: list[Fact]) -> list[Fact]:
    return [f for f in facts if f.topic == RULE or not held_out(f.value)]


def examined(categories: list[str]) -> list[Fact]:
    """The held-out facts of these categories, the same ones for every size."""
    return [f for f in choose(categories) if f.topic != RULE and held_out(f.value)]


def pick(rng: np.random.Generator, source: list[Fact], count: int) -> list[Fact]:
    return [source[int(i)] for i in rng.choice(len(source), min(count, len(source)),
                                               replace=False)]
