"""Pilot: does Lea learn to work out a written sum, step by step, in a copy of her life?

She sees the sum on paper, digit under digit, with what she has written herself. She thinks aloud what
to ask herself ("7 plus 8 ?"), her own memory answers ("7 plus 8 ist fünfzehn ."), and she writes the
digit and what she carries. The paper only holds marks: no program here adds, picks a digit or says
which column is due. The teacher's right steps (``steps``) are used for lessons and for grading.
A quarter of the sums is never practised.

    python playworld/pilots/step5_sums.py LIFE_COPY OUT.jsonl SEED MINUTES
"""

from __future__ import annotations

import hashlib, json, os, sys, time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT)]

import numpy as np
import lea as h
import examining
from curriculum import CATEGORIES, examined, taught
from trainer import Trainer

WORDS = ("null eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn "
         "sechzehn siebzehn achtzehn").split()
PLACES = ("ones", "tens")
RATE = float(os.environ.get("RATE", 1))  # of a lesson on sums, as a share of the ordinary one
SUMS = [(a, b) for a in range(10, 90) for b in range(10, 100 - a)]


def held(a, b):
    return hashlib.blake2b(f"sum {min(a, b)} {max(a, b)}".encode(), digest_size=1).digest()[0] < 64


def carries(a, b):
    return a % 10 + b % 10 > 9


def fact(a, b):
    return [str(min(a, b)), "plus", str(max(a, b)), "ist", WORDS[a + b], "."]


def paper(a, b):
    """The marks of the sum as it stands written: place, row, digit."""
    return {(p, r): str(n // 10**i % 10) for i, p in enumerate(PLACES)
            for r, n in (("first", a), ("second", b))}


def write(marks, place, digit, carry):
    marks[place, "sum"] = digit
    if place == "ones":
        marks["tens", "carry"] = carry


def steps(a, b):
    """The right words at every step: the paper as it stands, what her memory told her, the words."""
    marks, carry = paper(a, b), 0
    for i, place in enumerate(PLACES):
        x, y = a // 10**i % 10, b // 10**i % 10
        yield "think " + place, dict(marks), None, [str(x), "plus", str(y), "?"]
        total = x + y + carry
        words = [str(total % 10), str(total // 10)]
        yield "write " + place, dict(marks), fact(x, y), words
        write(marks, place, *words)
        carry = total // 10
    yield "stop", dict(marks), None, ["."]


class Sums:
    def __init__(self, lea):
        self.lea, self.brain = lea, lea.brain

    def see(self, marks, told, said):
        lea = self.lea
        lea._still_hears = None
        lea.brain.reset()
        lea._act(lea._moment(*(f"paper {p} {r} {d}" for (p, r), d in marks.items())))
        if told:
            lea._act(lea._moment(*("own told " + w.lower() for w in told if w), own=True))
        lea._act(lea._own_voice(said))
        lea._act(lea._turn())

    def word(self, marks, told, said):
        lea = self.lea
        self.see(marks, told, said)
        choice = np.asarray(lea._act(lea.silence)).reshape(-1)
        key = lea._by_spelling.get(int(np.ravel_multi_index(tuple(choice), (h.CHOICES,) * h.PARTS)))
        return None if key is None else key

    def practise(self, a, b, seen):
        """Every step once; a wrong word gets lessons, a shaky one a single lesson."""
        lea = self.lea
        for kind, marks, told, words in steps(a, b):
            for i, right in enumerate(words):
                said = self.word(marks, told, words[:i])
                good = said == right
                seen[kind].append(good)
                if good and lea._lead() >= h.SURE:
                    continue
                target = np.eye(h.CHOICES)[h.spelling(lea._spell(right))].reshape(1, -1)
                for _ in range(1 if good else h.LESSONS):
                    self.see(marks, told, words[:i])
                    lea.brain.lesson(lea._by_sense(lea.silence), targets=target)

    def work_out(self, a, b):
        """Alone: what she has written at the end, and the steps on the way."""
        marks, log = paper(a, b), []
        for _ in range(len(PLACES) + 1):
            thought = []
            while len(thought) < 4 and (not thought or thought[-1] not in ("?", ".", None)):
                thought.append(self.word(marks, None, thought))
            log.append(" ".join(map(str, thought)))
            if thought[-1] != "?":
                break
            told = self.lea.answer(list(thought))
            written = [self.word(marks, told, [])]
            written.append(self.word(marks, told, written) if written[0] else None)
            log += [" ".join(map(str, told)), "write " + " ".join(map(str, written))]
            if None in written:
                break
            # what she writes goes beside what she has written: first the ones, then the tens
            place = next((p for p in PLACES if (p, "sum") not in marks), None)
            if place is None:
                break
            write(marks, place, *written)
        number = (marks.get(("tens", "sum"), "") + marks.get(("ones", "sum"), "")) if log[-1] == "." else ""
        return number == str(a + b), log


def exam(sums, tasks):
    good, wrong = defaultdict(list), []
    for a, b in tasks:
        ok, log = sums.work_out(a, b)
        good["carry" if carries(a, b) else "plain"].append(ok)
        if not ok:
            wrong.append([a, b, log])
    return {k: f"{sum(v)}/{len(v)}" for k, v in good.items()}, wrong


def main():
    life, out, seed, minutes = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
    examining.COPIES = 3
    rng, lea, start = np.random.default_rng(seed), h.Lea(life), time.time()
    trainer = Trainer(lea)
    trainer.examined = examined(list(CATEGORIES))
    sums = Sums(lea)

    def note(**row):
        with out.open("a") as f:
            row = {"minute": round((time.time() - start) / 60, 1), **row}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    whole = minutes > 12
    if whole:
        note(old_before=trainer.exam(7000, [], True))
    for a in range(10):
        for b in range(a, 10):
            if not lea.holds(fact(a, b)):
                lea.hear_sentence(fact(a, b), "sums")
    lived = [s for s in SUMS if not held(*s)]
    new = [s for s in SUMS if held(*s)]
    pools = {c: [s for s in lived if carries(*s) == c] for c in (False, True)}
    tests = {c: [s for s in new if carries(*s) == c] for c in (False, True)}
    old = [f for f in taught([f for c in CATEGORIES.values() for f in c]) if lea.holds(f.words, f.before)]
    pick = lambda pool, n: [pool[int(i)] for i in rng.choice(len(pool), n, replace=False)]
    seen, done, last = defaultdict(list), 0, time.time()
    end = start + 60 * (minutes - (5 if whole else 0.7))
    every = 300 if whole else 1e9
    while time.time() < end:
        a, b = pick(pools[bool(done >= 20 and rng.random() < 0.6)], 1)[0]
        lea.set_lesson_rate(RATE)
        sums.practise(a, b, seen)
        done += 1
        if done % 2 == 0:  # the old goes on beside the new
            f = old[int(rng.integers(len(old)))]
            lea.set_lesson_rate(0.25)
            lea.teach(f.question(rng), list(f.words), sure=h.SURE)
            if done % 4 == 0:
                lea.play(rng)
        if done % 25 == 0:
            note(sums=done, steps={k: round(float(np.mean(v[-100:])), 2) for k, v in seen.items()})
            seen.clear()
        if time.time() - last > every:
            found, wrong = exam(sums, pick(tests[False], 10) + pick(tests[True], 15))
            note(sums=done, never_practised=found, wrong=wrong[:4])
            last = time.time()
    found, wrong = exam(sums, pick(tests[False], 20 if whole else 3) + pick(tests[True], 40 if whole else 4))
    note(sums=done, final_never_practised=found, wrong=wrong)
    found, wrong = exam(sums, pick(pools[False], 10 if whole else 2) + pick(pools[True], 20 if whole else 2))
    note(final_practised=found, wrong=wrong[:5])
    lea.set_lesson_rate(1.0)
    lea.save()
    if whole:
        note(old_after=trainer.exam(7000, [], True))


if __name__ == "__main__":
    main()
