"""Can Lea say "Ja" or "Nein"?

``python experiments/yes_no.py DIRECTORY SEED [NEURONS] [QUESTIONS] [--after] [--missing]``

"Liegt die Stadt Rom in Italien ?" is made from a sentence she keeps, half the time with a value from
another sentence of that kind. The patterns and what is right are the teacher's and never reach her.
The brain is Lea's, without eyes. She judges at once ("Ja"), or with ``--after`` when the sentence she keeps
has been said, in her own voice: "Die Stadt Rom liegt in Italien , nein". The sentence is the teacher's
there, so that only the judging is measured. With ``--missing`` her memory also shows her the words of the
question that the sentence it found lacks (``longterm_missing`` in the fork).
"""

from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import lea as home  # noqa: E402
from curriculum import CATEGORIES, Fact, held_out  # noqa: E402

FORMS = {  # topic: the sentence, its value, the question
    "city_country": (r"Die Stadt (?P<x>.+) liegt in (?P<v>.+) \.", "Liegt die Stadt {x} in {v} ?"),
    "capital": (r"Die Hauptstadt (?P<x>.+) ist (?P<v>.+) \.", "Ist {v} die Hauptstadt {x} ?"),
    "continent": (r"(?P<x>.+) liegt auf dem Kontinent (?P<v>.+) \.", "Liegt {x} auf dem Kontinent {v} ?"),
    "born_year": (r"(?P<x>.+) wurde im Jahr (?P<v>.+) geboren \.", "Wurde {x} im Jahr {v} geboren ?"),
    "born_place": (r"(?P<x>.+) kam in (?P<v>.+) zur Welt \.", "Kam {x} in {v} zur Welt ?"),
    "symbol": (r"Das chemische Symbol für (?P<x>.+) ist (?P<v>.+) \.",
               "Ist {v} das chemische Symbol für {x} ?"),
    "profession": (r"(?P<x>.+) war von Beruf (?P<v>.+) \.", "War {x} von Beruf {v} ?"),
    # a kind of sentence she never practises this question with
    "died_year": (r"(?P<x>.+) starb im Jahr (?P<v>.+) \.", "Starb {x} im Jahr {v} ?"),
}
UNPRACTISED = "died_year"
PER_TOPIC = 40
AFTER, MISSING = "--after" in sys.argv, "--missing" in sys.argv


def asked(fact: Fact, value: str | None = None) -> list[str]:
    """The question about a fact, with its own value or another one."""
    pattern, form = FORMS[fact.topic]
    found = re.fullmatch(pattern, " ".join(fact.words))
    words = form.format(x=found["x"], v=value or found["v"]).split()
    return [words[0][0].upper() + words[0][1:], *words[1:]]


def value(fact: Fact) -> str:
    return re.fullmatch(FORMS[fact.topic][0], " ".join(fact.words))["v"]


def thing(fact: Fact) -> str:
    return re.fullmatch(FORMS[fact.topic][0], " ".join(fact.words))["x"]


def facts() -> dict[str, list[Fact]]:
    out: dict[str, list[Fact]] = {}
    for topic, (pattern, _) in FORMS.items():
        every = [f for name in CATEGORIES for f in CATEGORIES[name]
                 if f.topic == topic and re.fullmatch(pattern, " ".join(f.words)) and not f.before]
        out[topic] = every[:PER_TOPIC]
    return out


def another(rng: np.random.Generator, fact: Fact, kin: list[Fact]) -> str:
    """The value of another such sentence, of the same share: held out or practised."""
    own = value(fact)
    values = sorted({value(f) for f in kin if held_out(f.value) == held_out(fact.value)} - {own})
    values = values or sorted({value(f) for f in kin} - {own})
    return str(rng.choice(values))


def both(rng: np.random.Generator, chosen: list[Fact], every: dict[str, list[Fact]]):
    for fact in chosen:
        yield fact, asked(fact), "ja"
        yield fact, asked(fact, another(rng, fact, every[fact.topic])), "nein"


def before_it(fact: Fact) -> list[str]:
    """What she has said when she is to judge."""
    return [*fact.words[:-1], ","] if AFTER else []


def judged(lea: home.Lea, fact: Fact, question: list[str]) -> str:
    return (lea._next_word(question, before_it(fact)) or "…").lower()


def practise(lea: home.Lea, fact: Fact, question: list[str], answer: str) -> bool:
    """One question; where she judged wrong she gets the lesson a wrong word gets. Whether she was."""
    lea.hear_question(question)
    if judged(lea, fact, question) == answer:
        return False
    target = np.eye(home.CHOICES)[home.spelling(lea._spell(answer))].reshape(1, -1)
    for _ in range(home.LESSONS):
        lea._listen(question, before_it(fact))
        lea.brain.lesson(lea._by_sense(lea.silence), targets=target)
        lea._still_hears = None
    return True


def score(lea: home.Lea, rows: list) -> dict:
    said = [(answer, judged(lea, fact, question)) for fact, question, answer in rows]
    share = {a: round(100 * float(np.mean([x == a for y, x in said if y == a]))) for a in ("ja", "nein")}
    return {**share, "right": round(100 * float(np.mean([x == y for y, x in said]))),
            "neither": sum(x not in share for _, x in said)}


def retold(lea: home.Lea, chosen: list[Fact], rng: np.random.Generator) -> float:
    """The share of her ordinary questions she answers with the right sentence, word for word."""
    return round(100 * float(np.mean([home.same(lea.answer(f.question(rng)), f.words) for f in chosen])))


if __name__ == "__main__":
    seed = int(sys.argv[2])
    numbers = [int(a) for a in sys.argv[3:] if a.isdigit()]
    home.MIDDLE = numbers[0] if numbers else 512
    budget = numbers[1] if len(numbers) > 1 else 1500
    if MISSING:
        compose = home.Brain.compose
        home.Brain.compose = lambda *a, **k: compose(*a, **k, longterm_missing=True)
    lea, rng = home.Lea(Path(sys.argv[1]), seed=seed, sees=False), np.random.default_rng([seed, 11])
    every = facts()
    for f in (f for fs in every.values() for f in fs):
        lea.hear_sentence(list(f.words), "training")
    usual = [f for t, fs in every.items() if t != UNPRACTISED for f in fs]
    lessons, held = [f for f in usual if not held_out(f.value)], [f for f in usual if held_out(f.value)]
    draw = np.random.default_rng([seed, 12])
    some = [lessons[int(i)] for i in draw.permutation(len(lessons))[:40]]
    exams = {"practised": list(both(draw, some, every)),
             "new facts": list(both(draw, held[:40], every)),
             "a new kind of sentence": list(both(draw, every[UNPRACTISED][:30], every))}
    # a name nobody told her of, in place of the thing asked about: neither answer is right
    strange = [(f, " ".join(asked(f)).replace(thing(f), "Zwickberg").split(), "?")
               for f in held if f.topic in ("city_country", "continent")]
    print(json.dumps({"seed": seed, "judges": "after the sentence" if AFTER else "at once",
                      "missing": MISSING,
                      "neurons": home.MIDDLE, "sentences": sum(map(len, every.values())),
                      "lessons on": len(lessons), "held out": len(held)}), flush=True)
    start, wrong = time.time(), Counter()
    ask_in_turn = [held[int(i)] for i in draw.permutation(len(held))[:30]]
    for at in range(1, budget + 1):
        fact = lessons[int(rng.integers(len(lessons)))]
        if at % 3 == 0:  # her ordinary questions go on beside
            wrong["sentence"] += bool(lea.teach(fact.question(rng), list(fact.words), sure=home.SURE))
        else:
            yes = bool(rng.integers(2))
            question = asked(fact, None if yes else another(rng, fact, every[fact.topic]))
            wrong["yes/no"] += practise(lea, fact, question, "ja" if yes else "nein")
        if at % 300 == 0:
            print(json.dumps({"asked": at, "seconds": round(time.time() - start), "corrected": dict(wrong),
                              "new facts retold": retold(lea, ask_in_turn, np.random.default_rng(0)),
                              **{k: score(lea, v) for k, v in exams.items()}}, ensure_ascii=False),
                  flush=True)
            print("  a stranger:", dict(Counter(judged(lea, f, q) for f, q, _ in strange)), flush=True)
            wrong.clear()
            lea.set_lesson_rate(1.0 if at < budget / 2 else 0.5)
