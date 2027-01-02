"""Pilot: Lea works out written sums by rules she has read, in a copy of her life.

She reads the rules once, as she reads any sentence ("sieben plus 8 ohne Übertrag : schreibe Fünfer ,
merke ja ."). Then a sheet with a sum lies before her. In every moment she is told what she sees where she
looks, and says what to do; the sheet does what she says and nothing else: it turns to the column she
names and holds the digit and the carry she says. It never adds, and never moves on by itself.

    python playworld/pilots/step5_rules.py LIFE_COPY OUT.jsonl SEED [short]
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
from curriculum import CATEGORIES, examined
from trainer import Trainer

DIGITS = "null eins zwei drei vier fünf sechs sieben acht neun".split()
COLUMNS = ["Einer", "Zehner", "Hunderter", "Tausender", "Zehntausender"]
CARRY = ("ohne", "mit")
WRITTEN = "Nuller Einser Zweier Dreier Vierer Fünfer Sechser Siebener Achter Neuner".split()
KEPT = ("nein", "ja")
# What may stand at a place, above and below. Her memory holds a sentence as the set of its words: with the
# same word for both, "2 plus 2" would be found as well in the rule for 2 plus 9, and a digit she is to
# write as well as one that is there. So the upper, the lower and the written digit have words of their own.
ABOVE, BELOW = ["leer", *DIGITS], ["nichts", *map(str, range(10))]


def rules():
    yield "Aufgabe neu", "schau auf Einer"
    for a, b in zip(COLUMNS, COLUMNS[1:]):
        yield f"{a} voll", f"schau auf {b}"
    for i, x in enumerate(ABOVE):
        for j, y in enumerate(BELOW):
            for c, carry in enumerate(CARRY):
                total = max(i - 1, 0) + max(j - 1, 0) + c
                says = ("fertig" if i == j == c == 0 else
                        f"schreibe {WRITTEN[total % 10]} , merke {KEPT[total // 10]}")
                yield f"{x} plus {y} {carry} Übertrag", says


RULES = {seen: h.tokenize(f"{seen} : {says} .") for seen, says in rules()}


class Sheet:
    def __init__(self, a, b):
        self.rows, self.look, self.sum, self.carry, self.done = (str(a), str(b)), None, {}, 0, False

    def seen(self):
        if self.look is None:
            return "Aufgabe neu"
        at = COLUMNS.index(self.look)
        if at in self.sum:
            return f"{self.look} voll"
        x, y = (names[1 + int(row[-1 - at]) if at < len(row) else 0]
                for names, row in zip((ABOVE, BELOW), self.rows))
        return f"{x} plus {y} {CARRY[self.carry]} Übertrag"

    def obey(self, said):
        """Does what she said; False where that is nothing a sheet can do."""
        words = [str(w).lower() for w in said]
        words = words[words.index(":") + 1:-1] if ":" in words and words[-1] == "." else []
        match words:
            case ["schau", "auf", column] if column.capitalize() in COLUMNS:
                self.look = column.capitalize()
            case ["schreibe", digit, ",", "merke", kept] if digit.capitalize() in WRITTEN and kept in KEPT \
                    and self.look is not None:
                self.sum[COLUMNS.index(self.look)] = WRITTEN.index(digit.capitalize())
                self.carry = KEPT.index(kept)
            case ["fertig"]:
                self.done = True
            case _:
                return False
        return True

    def number(self):
        return "".join(str(self.sum.get(i, "?")) for i in reversed(range(len(self.sum))))


def work_out(lea, a, b):
    sheet, log = Sheet(a, b), []
    for _ in range(2 * len(COLUMNS) + 2):
        seen = sheet.seen()
        said = lea.answer(h.tokenize(seen + " ?"))
        log.append((seen, " ".join(map(str, said))))
        if not sheet.obey(said) or sheet.done:
            break
    return sheet.done and sheet.number() == str(a + b), log


def main():
    life, out, seed = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])
    short = len(sys.argv) > 4
    examining.COPIES = 1  # two such runs with three copies each filled 58 GB
    rng, lea, start = np.random.default_rng(seed), h.Lea(life), time.time()
    trainer = Trainer(lea)
    trainer.examined = examined(list(CATEGORIES))

    def note(**row):
        row = {"minute": round((time.time() - start) / 60, 1), **row}
        with out.open("a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def number(digits):
        return int(rng.integers(10 ** (digits - 1), 10**digits))

    def exam(count):
        """Fresh sums, drawn anew every time: no sum is ever taught, only rules are."""
        good, wrong = defaultdict(list), []
        kinds = {"2+2": (2, 2), "2+1": (2, 1), "3+3": (3, 3), "4+2": (4, 2)}
        for kind, (m, n) in kinds.items():
            for _ in range(count):
                a, b = number(m), number(n)
                ok, log = work_out(lea, a, b)
                good[kind].append(ok)
                if not ok:
                    wrong.append([a, b, log[-1]])
        return {k: f"{sum(v)}/{len(v)}" for k, v in good.items()}, wrong

    if not short:
        note(old_before=trainer.exam(7000, [], True))
    for words in RULES.values():
        if not lea.holds(words):
            lea.hear_sentence(words, "sums")
    note(read=len(RULES))
    found, wrong = exam(3 if short else 10)
    note(after_reading=found, wrong=wrong[:12])
    for turn in range(1):  # every rule is asked; a wrong word is taught as ever
        missed = []
        for seen in [list(RULES)[int(i)] for i in rng.permutation(len(RULES))]:
            lea.set_lesson_rate(0.25)
            wrong = lea.teach(h.tokenize(seen + " ?"), RULES[seen], sure=h.SURE)
            if wrong:
                missed.append([seen, [(w["said"], RULES[seen][w["at"]], w["remembered"]) for w in wrong[:2]]])
            if not short and rng.random() < 0.3:
                lea.play(rng)
        found, wrong = exam(3 if short else 10)
        note(round=turn + 1, missed=len(missed), which=missed[:10], sums=found, wrong=wrong[:12])
    lea.set_lesson_rate(1.0)
    if not short:
        found, wrong = exam(20)
        note(final=found, wrong=wrong)
        lea.save()
        note(old_after=trainer.exam(7000, [], True))


if __name__ == "__main__":
    main()
