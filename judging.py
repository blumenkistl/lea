"""Yes and no: "Ist Paris die Hauptstadt der Türkei ?" -> "Die Hauptstadt der Türkei ist Ankara ." and "nein".

Where a question holds no word such as "was" or "wo", Lea is listened to for one word more after her
sentence, "ja" or "nein". Which one is for her to learn; her memory shows her the words of the question
that the sentence it found lacks (``longterm_missing``). The patterns below are the teacher's and never
reach her: they turn a fact into a question, half the time with the value of another such fact.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np

from curriculum import Fact
from lea import NO, YES

FORMS = {  # topic: the sentence with the thing x and its value v, the question
    "city_country": (r"Die Stadt (?P<x>.+) liegt in (?P<v>.+) \.", "Liegt die Stadt {x} in {v} ?"),
    "island_country": (r"Die Insel (?P<x>.+) liegt in (?P<v>.+) \.", "Liegt die Insel {x} in {v} ?"),
    "mountain_country": (r"Der Berg (?P<x>.+) liegt in (?P<v>.+) \.", "Liegt der Berg {x} in {v} ?"),
    "lake_country": (r"Der See (?P<x>.+) liegt in (?P<v>.+) \.", "Liegt der See {x} in {v} ?"),
    "capital": (r"Die Hauptstadt (?P<x>.+) ist (?P<v>.+) \.", "Ist {v} die Hauptstadt {x} ?"),
    "currency": (r"Die Währung (?P<x>.+) ist (?P<v>.+) \.", "Ist {v} die Währung {x} ?"),
    "language": (r"Die Amtssprache (?P<x>.+) ist (?P<v>.+) \.", "Ist {v} die Amtssprache {x} ?"),
    "continent": (r"(?P<x>.+) liegt auf dem Kontinent (?P<v>.+) \.", "Liegt {x} auf dem Kontinent {v} ?"),
    "born_year": (r"(?P<x>.+) wurde im Jahr (?P<v>.+) geboren \.", "Wurde {x} im Jahr {v} geboren ?"),
    "died_year": (r"(?P<x>.+) starb im Jahr (?P<v>.+) \.", "Starb {x} im Jahr {v} ?"),
    "born_place": (r"(?P<x>.+) kam in (?P<v>.+) zur Welt \.", "Kam {x} in {v} zur Welt ?"),
    "profession": (r"(?P<x>.+) war von Beruf (?P<v>.+) \.", "War {x} von Beruf {v} ?"),
    "symbol": (r"Das chemische Symbol für (?P<x>.+) ist (?P<v>.+) \.",
               "Ist {v} das chemische Symbol für {x} ?"),
}


@dataclass(frozen=True)
class Asked:
    fact: Fact
    question: list[str]
    right: str  # YES or NO


def parts(fact: Fact) -> tuple[str, str] | None:
    """The thing and its value, where the fact is of a kind she is asked about so."""
    found = fact.topic in FORMS and not fact.before and re.fullmatch(FORMS[fact.topic][0],
                                                                    " ".join(fact.words))
    return (found["x"], found["v"]) if found else None


def ask(rng: np.random.Generator, fact: Fact, held: Iterable[Fact], yes: bool) -> Asked | None:
    """The question with the fact's own value, or with one that ``held``, facts she knows, give
    another thing and not this one. None where there is no such value."""
    thing, value = parts(fact)
    if not yes:
        values: dict[str, set[str]] = defaultdict(set)
        for other in held:
            if other.topic == fact.topic and parts(other):
                values[parts(other)[0]].add(parts(other)[1])
        own = values.pop(thing, set()) | {value}
        wrong = sorted(set().union(*values.values()) - own) if values else []
        if not wrong:
            return None
        value = str(rng.choice(wrong))
    words = FORMS[fact.topic][1].format(x=thing, v=value).split()
    return Asked(fact, [words[0][0].upper() + words[0][1:], *words[1:]], YES if yes else NO)
