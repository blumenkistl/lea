"""The category "Rechnen": Lea adds and subtracts on paper, column by column, by rules she has read.

    .venv/bin/python reckoning.py

writes the rules as ``knowledge/reckoning``. She keeps them as she keeps any sentence ("sieben plus 8
ohne Übertrag : schreibe Fünfer , merke ja ."). For a task such as "Was ist 47 plus 38 ?" a sheet lies
before her with one number under the other. In every moment she is told what stands where she looks, and
her memory answers with what to do. The sheet does what she says and nothing else: it turns to the column
she names and holds the digit and the carry she says. It never adds and never moves on by itself. Where a
larger number is to be taken from a smaller one, her rules end in "geht nicht".

What the program does and not the brain: it sees that a question is such a task, writes the numbers
on the sheet, asks her again after every step, and reads the digits off the sheet at the end, without
zeros in front. And what she does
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
SIGNS = {"plus": "Übertrag", "minus": "Borgen"}  # and what is carried
IMPOSSIBLE = "geht nicht"
# What may stand at a place, above and below. Her memory holds a sentence as the set of its words: with the
# same word for both, "2 plus 2" would be found as well in the rule for 2 plus 9, and a digit she is to
# write as well as one that is there. So the upper, the lower and the written digit have words of their own.
ABOVE, BELOW = ["leer", *DIGITS], ["nichts", *map(str, range(10))]
LENGTHS = ((2, 1), (2, 2), (3, 3), (4, 2), (4, 4))  # of the two numbers, in turn, in an exam
BELOW_ZERO = 6  # every so many-th exam task with a minus has the larger number below


def moves() -> list[tuple[str, str]]:
    """What she sees and what she is then to do, the word that matters most marked: where to look."""
    return [("Aufgabe neu", "schau auf *Einer"),
            *((f"{a} voll", f"schau auf *{b}") for a, b in zip(FULL, COLUMNS[1:], strict=False))]


def rules(sign: str) -> list[tuple[str, str]]:
    """The same for the digits of one column."""
    out = []
    for i, x in enumerate(ABOVE):
        for j, y in enumerate(BELOW):
            for c, carry in enumerate(CARRY):
                above, below = max(i - 1, 0), max(j - 1, 0) + c
                value = above + below if sign == "plus" else above - below
                do = f"schreibe *{WRITTEN[value % 10]} , merke {KEPT[not 0 <= value <= 9]}"
                if i == j == 0 and not c:
                    do = "*fertig"
                elif i == j == 0 and sign == "minus":
                    do = "geht *nicht"
                out.append((f"{x} {sign} {y} {carry} {SIGNS[sign]}", do))
    return out


ALL = {sign: moves() + rules(sign) for sign in SIGNS}
RULES = {sign: [tokenize(f"{seen} : {do.replace('*', '')} .") for seen, do in found]
         for sign, found in ALL.items()}


def task_in(question: list[str]) -> tuple[int, str, int] | None:
    """The two numbers and the sign where the question asks for a sum or a difference and nothing else,
    written in digits."""
    found = re.fullmatch(r"(?:[^\d]* )?(\d+) (plus|minus) (\d+)(?: [?.!])?", " ".join(question), re.ASCII)
    if not found or max(len(found[1]), len(found[3])) > LONGEST_NUMBER:
        return None
    return int(found[1]), found[2], int(found[3])


def result(a: int, sign: str, b: int) -> str:
    """For the exam only."""
    return str(a + b) if sign == "plus" else str(a - b) if a >= b else IMPOSSIBLE


def draw_tasks(rng: np.random.Generator, count: int) -> list[tuple[int, str, int]]:
    """New tasks for an exam, both signs in turn. None is ever taught, only the rules are."""
    out = []
    for i in range(count):
        sign, turn = list(SIGNS)[i % 2], i // 2
        a, b = (int(rng.integers(10 ** (n - 1), 10**n)) for n in LENGTHS[turn % len(LENGTHS)])
        if sign == "minus" and (a < b) != (turn % BELOW_ZERO == BELOW_ZERO - 1):
            a, b = b, a
        out.append((a, sign, b))
    return out


class Sheet:
    """Two numbers, one under the other, and what she has written. It cannot reckon."""

    def __init__(self, a: int, sign: str, b: int) -> None:
        self.rows, self.sign, self.column = (str(a), str(b)), sign, None
        self.digits: dict[int, int] = {}
        self.carry, self.done, self.impossible = 0, False, False

    def seen(self) -> str:
        if self.column is None:
            return "Aufgabe neu"
        if self.column in self.digits:
            return f"{FULL[self.column]} voll"
        above, below = (names[1 + int(row[-1 - self.column]) if self.column < len(row) else 0]
                        for names, row in zip((ABOVE, BELOW), self.rows, strict=True))
        return f"{above} {self.sign} {below} {CARRY[self.carry]} {SIGNS[self.sign]}"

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
            case ["geht", "nicht"]:
                self.done = self.impossible = True
            case _:
                return False
        return True

    def number(self) -> str | None:
        """What stands on the sheet, or that it cannot be done; None where she has left
        a gap or written nothing."""
        if self.impossible:
            return IMPOSSIBLE
        places = sorted(self.digits)
        if not places or places != list(range(len(places))):
            return None
        return str(int("".join(str(self.digits[i]) for i in reversed(places))))


class Reckoning:
    """The part of ``Lea`` that adds and subtracts."""

    def can_reckon(self, sign: str) -> bool:
        return all(map(self.holds, RULES[sign]))

    def task_asked(self, question: list[str]) -> tuple[int, str, int] | None:
        """The task to lay before her: one she has the rules for and no sentence about."""
        asked = task_in(question)
        if asked is None or not self.can_reckon(asked[1]):
            return None
        words = tuple(map(str, asked))
        known = {(*words, "ist"), *([(*reversed(words), "ist")] if asked[1] == "plus" else [])}
        return None if any(held[:4] in known for held in self._places) else asked

    def work_out(self, a: int, sign: str, b: int) -> tuple[str | None, list[list[str | None]]]:
        """The number she writes or ``IMPOSSIBLE``, None where she does not come to an end, and all she
        said."""
        sheet, steps = Sheet(a, sign, b), []
        while not sheet.done and len(steps) < 2 * len(COLUMNS) + 1:
            steps.append(self.answer([*tokenize(sheet.seen()), "?"]))
            if not sheet.obey(steps[-1]):
                break
        return sheet.number() if sheet.done else None, steps


if __name__ == "__main__":
    found = list(dict.fromkeys(rule for sign in SIGNS for rule in ALL[sign]))
    write(NAME, "Rechnen", [{"topic": TOPIC, "sentence": f"{seen} : {do} .", "questions": [f"{seen} ?"],
                             "answer": do.split("*")[1].split()[0]} for seen, do in found],
          "generated by reckoning.py")
    print(len(found), "rules")
