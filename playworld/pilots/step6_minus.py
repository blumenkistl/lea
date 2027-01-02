"""Pilot: Lea takes one number from another on the sheet, in a copy of a life that already adds.

Beside the rules for sums (``reckoning.py``) she reads those for differences ("sieben minus 8 ohne Borgen :
schreibe Neuner , merke ja ."). Where the lower number is the larger one, her rules end in "geht nicht".
The sheet does what she says; zeros in front of the result are not read. It builds on ``reckoning.py`` as of
commit a898743; since then that file holds these rules itself.

    python playworld/pilots/step6_minus.py check
    python playworld/pilots/step6_minus.py LIFE_COPY OUT.jsonl SEED
"""

from __future__ import annotations

import json, sys, time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT)]

import numpy as np
import lea as h
import examining
from curriculum import CATEGORIES, choose, examined
from reckoning import ABOVE, BELOW, COLUMNS, RULES, WRITTEN, Sheet, draw_sums
from trainer import Trainer

BORROW, KEPT = ("ohne", "mit"), ("nein", "ja")
LENGTHS = ((2, 2), (2, 1), (3, 3), (4, 2), (4, 4))


def rules():
    for i, x in enumerate(ABOVE):
        for j, y in enumerate(BELOW):
            for c, borrow in enumerate(BORROW):
                left = max(i - 1, 0) - max(j - 1, 0) - c
                says = (("geht nicht" if c else "fertig") if i == j == 0 else
                        f"schreibe {WRITTEN[left % 10]} , merke {KEPT[left < 0]}")
                yield f"{x} minus {y} {borrow} Borgen", says


MINUS = {seen: h.tokenize(f"{seen} : {says} .") for seen, says in rules()}


class Difference(Sheet):
    refused = False  # she has said that it cannot be done

    def seen(self):
        return super().seen().replace("plus", "minus").replace("Übertrag", "Borgen")

    def obey(self, said):
        if [(w or "").lower() for w in said][-4:] == [":", "geht", "nicht", "."]:
            self.done = self.refused = True
            return True
        return super().obey(said)

    def number(self):
        number = super().number()
        return "geht nicht" if self.refused else number and str(int(number))


def work_out(answer, a, b):
    sheet, log = Difference(a, b), []
    while not sheet.done and len(log) < 2 * len(COLUMNS) + 1:
        seen = sheet.seen()
        said = answer([*h.tokenize(seen), "?"])
        log.append([seen, " ".join(map(str, said))])
        if not sheet.obey(said):
            break
    return sheet.number() if sheet.done else None, log


def draw(rng, kind):
    while True:
        a, b = (int(rng.integers(10 ** (n - 1), 10**n)) for n in kind)
        if a >= b:
            return a, b


def check():
    """Without a brain: the rules give every result, and no other sentence holds all words of one."""
    by_sight = {" ".join(w[:w.index(":")]): w for w in [*RULES, *MINUS.values()]}
    told = lambda question: by_sight[" ".join(question[:-1])]
    rng = np.random.default_rng(0)
    pairs = [draw(rng, k) for k in LENGTHS for _ in range(400)]
    for a, b in [(0, 0), (5, 5), (100, 99), (1000, 1), (9999, 9999), (10, 9), *pairs]:
        assert work_out(told, a, b)[0] == str(a - b), (a, b)
        if a > b:
            assert work_out(told, b, a)[0] == "geht nicht", (b, a)
    everything = [f.words for f in choose(list(CATEGORIES))] + [tuple(w) for w in MINUS.values()]
    sets = [({w.lower() for w in words}, words) for words in everything]
    for seen in by_sight:
        asked = {w.lower() for w in h.tokenize(seen)}
        assert len([1 for s, _ in sets if asked <= s]) == 1, seen
    for fact in choose(list(CATEGORIES)):  # nor do the new rules hold all words of an old question
        for question in fact.questions:
            asked = {w.lower() for w in h.tokenize(question) if h.is_word(w)}
            assert not any(asked <= {w.lower() for w in words} for words in MINUS.values()), question
    print("rules hold:", len(MINUS), "new")


def main():
    life, out, seed = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])
    examining.COPIES = 1  # two such runs at once
    rng, lea, start = np.random.default_rng(seed), h.Lea(life), time.time()
    trainer = Trainer(lea)
    trainer.examined = examined(list(CATEGORIES))
    assert lea.can_reckon()

    def note(**row):
        with out.open("a") as f:
            row = {"minute": round((time.time() - start) / 60, 1), **row}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def exam(count):
        """New ones, drawn anew every time; none is ever taught."""
        good, wrong = defaultdict(list), []
        tasks = [("-".join(map(str, k)), *draw(rng, k)) for k in LENGTHS for _ in range(count)]
        tasks += [("below zero", *reversed(draw(rng, (2, 2)))) for _ in range(count // 2)]
        for kind, a, b in tasks:
            number, log = work_out(lea.answer, a, b)
            right = number == (str(a - b) if a >= b else "geht nicht")
            good[kind].append(right)
            if not right:
                wrong.append([a, b, number, log[-3:]])
        for a, b in draw_sums(rng, 2 * count):
            good["plus"].append(lea.work_out(a, b)[0] == str(a + b))
        return {"right": {k: f"{sum(v)}/{len(v)}" for k, v in good.items()}, "wrong": wrong}

    for words in MINUS.values():
        if not lea.holds(words):
            lea.hear_sentence(words, "training")
    note(read=len(MINUS))
    note(after_reading=exam(8))
    missed = []
    for seen in [list(MINUS)[int(i)] for i in rng.permutation(len(MINUS))]:
        lea.set_lesson_rate(0.25)
        wrong = lea.teach(h.tokenize(seen + " ?"), MINUS[seen], sure=h.SURE)
        if wrong:
            missed.append([seen, [(w["said"], MINUS[seen][w["at"]], w["remembered"]) for w in wrong[:2]]])
        if rng.random() < 0.3:
            lea.play(rng)
    lea.set_lesson_rate(1.0)
    lea.save()
    note(practised=len(MINUS), missed=missed[:10])
    note(after_practice=exam(12))
    note(old_after=trainer.exam(7000, [], True))  # the exam the copy had before it read these rules


if __name__ == "__main__":
    check() if sys.argv[1:] == ["check"] else main()
