"""Saying a sentence in another order: the pairs the trainer teaches from.

She hears "Sag anders : Mark Twain starb im Jahr 1910 ." and is to say "Im Jahr 1910 starb Mark
Twain .". The patterns below are the teacher's and never reach her: they only say what a right answer
is, for a lesson after she has spoken and for an exam. No record holds the new order.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from curriculum import CATEGORIES, held_out
from lea import ASK

# Her memory hands her the names (longterm_unsaid), so she has to learn only how the new order begins and
# turns. An order that begins with a name from the middle ("Gold hat ...") is not among them: not measured.
FORMS = [  # topic, the heard order, the asked order
    ("born_year", r"(.+) wurde im Jahr (.+) geboren \.", r"Im Jahr \2 wurde \1 geboren ."),
    ("died_year", r"(.+) starb im Jahr (.+) \.", r"Im Jahr \2 starb \1 ."),
    ("born_place", r"(.+) kam in (.+) zur Welt \.", r"In \2 kam \1 zur Welt ."),
    ("city_country", r"Die Stadt (.+) liegt (in .+) \.", r"\2 liegt die Stadt \1 ."),
]
PER_TOPIC = 100  # the best known


@dataclass(frozen=True)
class Pair:
    heard: tuple[str, ...]
    asked: tuple[str, ...]
    held_out: bool  # for exams only

    @property
    def question(self) -> list[str]:
        return [*ASK, *self.heard]


def pairs() -> list[Pair]:
    out = []
    for topic, heard, asked in FORMS:
        facts = [f for name in CATEGORIES for f in CATEGORIES[name] if f.topic == topic]
        for fact in facts[:PER_TOPIC]:
            text = " ".join(fact.words)
            if re.fullmatch(heard, text):
                words = re.sub(heard, asked, text).split()
                words = [words[0][0].upper() + words[0][1:], *words[1:]]
                out.append(Pair(fact.words, tuple(words), held_out(fact.value)))
    return out
