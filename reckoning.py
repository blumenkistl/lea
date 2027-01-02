"""The category "Rechnen": Lea works out written sums, column by column, by rules she has read.

    .venv/bin/python reckoning.py

writes the rules as ``knowledge/reckoning``. She keeps them as she keeps any sentence ("sieben plus 8
ohne Übertrag : schreibe Fünfer , merke ja ."). For a sum such as "Was ist 47 plus 38 ?" a sheet lies
before her with one number under the other. In every moment she is told what stands where she looks, and
her memory answers with what to do. The sheet does what she says and nothing else: it turns to the column
she names and holds the digit and the carry she says. It never adds and never moves on by itself.

What the program does and not the brain: it sees that a question is a sum, writes the numbers on the
sheet, asks her again after every step, and reads the digits off the sheet at the end. And what she does
is look up rules, not understand numbers.
"""

from __future__ import annotations

import re

import numpy as np

from knowledge import tokenize, write

NAME = TOPIC = "reckoning"  # of the category, and of every rule in it
DIGITS = "null eins zwei drei vier fünf sechs sieben acht neun".split()
WRITTEN = "Nuller Einser Zweier Dreier Vierer Fünfer Sechser Siebener Achter Neuner".split()
COLUMNS = ["Einer", "Zehner", "Hunderter", "Tausender", "Zehntausender", "Hunderttausender"]
LONGEST_NUMBER = 4  # digits; the sum may have one more, and she looks once beyond it
FULL = [f"{name}platz" for name in COLUMNS]  # a column she is to leave, in another word than one to go to
CARRY, KEPT = ("ohne", "mit"), ("nein", "ja")
# What may stand at a place, above and below. Her memory holds a sentence as the set of its words: with the
# same word for both, "2 plus 2" would be found as well in the rule for 2 plus 9, and a digit she is to
# write as well as one that is there. So the upper, the lower and the written digit have words of their own.
ABOVE, BELOW = ["leer", *DIGITS], ["nichts", *map(str, range(10))]
LENGTHS = ((2, 1), (2, 2), (3, 3), (4, 2))  # of the two numbers, in turn, in an exam


def rules() -> list[tuple[str, str]]:
    """What she sees and what she is then to do, the word that matters most marked."""
    out = [("Aufgabe neu", "schau auf *Einer")]
    out += [(f"{a} voll", f"schau auf *{b}") for a, b in zip(FULL, COLUMNS[1:], strict=False)]
    for i, x in enumerate(ABOVE):
        for j, y in enumerate(BELOW):
            for c, carry in enumerate(CARRY):
                total = max(i - 1, 0) + max(j - 1, 0) + c
                out.append((f"{x} plus {y} {carry} Übertrag", "*fertig" if i == j == c == 0 else
                            f"schreibe *{WRITTEN[total % 10]} , merke {KEPT[total // 10]}"))
    return out


RULES = [tokenize(f"{seen} : {do.replace('*', '')} .") for seen, do in rules()]


def sum_in(question: list[str]) -> tuple[int, int] | None:
    """The two numbers where the question asks for a sum and nothing else, written in digits."""
    found = re.fullmatch(r"(?:[^\d]* )?(\d+) plus (\d+)(?: [?.!])?", " ".join(question), re.ASCII)
    return tuple(map(int, found.groups())) if found and max(map(len, found.groups())) <= LONGEST_NUMBER \
        else None


def draw_sums(rng: np.random.Generator, count: int) -> list[tuple[int, int]]:
    """New sums for an exam. None is ever taught, only the rules are."""
    return [tuple(int(rng.integers(10 ** (n - 1), 10**n)) for n in LENGTHS[i % len(LENGTHS)])
            for i in range(count)]


class Sheet:
    """Two numbers, one under the other, and what she has written. It cannot add."""

    def __init__(self, a: int, b: int) -> None:
        self.rows, self.column = (str(a), str(b)), None
        self.digits: dict[int, int] = {}
        self.carry, self.done = 0, False

    def seen(self) -> str:
        if self.column is None:
            return "Aufgabe neu"
        if self.column in self.digits:
            return f"{FULL[self.column]} voll"
        above, below = (names[1 + int(row[-1 - self.column]) if self.column < len(row) else 0]
                        for names, row in zip((ABOVE, BELOW), self.rows, strict=True))
        return f"{above} plus {below} {CARRY[self.carry]} Übertrag"

    def obey(self, said: list[str | None]) -> bool:
        """Does what she said after the colon; False where that is nothing a sheet can do."""
        words = [(w or "").lower() for w in said]
        words = words[words.index(":") + 1:-1] if ":" in words and words[-1] == "." else []
        match words:
            case ["schau", "auf", name] if name.capitalize() in COLUMNS:
                self.column = COLUMNS.index(name.capitalize())
            case ["schreibe", digit, ",", "merke", kept] if (
                    digit.capitalize() in WRITTEN and kept in KEPT and self.column is not None):
                self.digits[self.column] = WRITTEN.index(digit.capitalize())
                self.carry = KEPT.index(kept)
            case ["fertig"]:
                self.done = True
            case _:
                return False
        return True

    def number(self) -> str | None:
        """What stands on the sheet, or None where she has left a gap or written nothing."""
        places = sorted(self.digits)
        return "".join(str(self.digits[i]) for i in reversed(places)) if (
            places and places == list(range(len(places)))) else None


class Reckoning:
    """The part of ``Lea`` that works out sums."""

    def can_reckon(self) -> bool:
        return all(map(self.holds, RULES))

    def sum_asked(self, question: list[str]) -> tuple[int, int] | None:
        """The sum to lay before her: one she has the rules for and no sentence about."""
        asked = sum_in(question)
        if asked is None or not self.can_reckon():
            return None
        a, b = map(str, asked)
        known = {(a, "plus", b, "ist"), (b, "plus", a, "ist")}
        return None if any(words[:4] in known for words in self._places) else asked

    def work_out(self, a: int, b: int) -> tuple[str | None, list[list[str | None]]]:
        """The number she writes, None where she does not come to an end, and all she said."""
        sheet, steps = Sheet(a, b), []
        while not sheet.done and len(steps) < 2 * len(COLUMNS) + 1:
            steps.append(self.answer([*tokenize(sheet.seen()), "?"]))
            if not sheet.obey(steps[-1]):
                break
        return sheet.number() if sheet.done else None, steps


if __name__ == "__main__":
    write(NAME, "Rechnen", [{"topic": TOPIC, "sentence": f"{seen} : {do} .", "questions": [f"{seen} ?"],
                             "answer": do.split("*")[1].split()[0]} for seen, do in rules()],
          "generated by reckoning.py")
    print(len(RULES), "rules")
