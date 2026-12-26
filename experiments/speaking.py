"""Can Lea answer in whole sentences? A separate experiment on the unchanged library.

    .venv/bin/python experiments/speaking.py --seeds 0 1 2 3 --out experiments/speaking.jsonl

After a sentence is read to her she says it after the reader, word by word. Each of those turns
writes one long-term record: the sentence's words, her own last two words, and the word that
follows. To answer she hears the question and her own last two words, says the next word, and goes
on until she says the full stop. No word is marked. Which record is read, and the word she says,
come from the brain. The program repeats the question to her before each word, as inner rehearsal
would, and stops her after ``LONGEST`` words.

She retells the sentence she remembers; she does not compose a sentence of her own.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from multiprocessing import get_context
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import os

for _name in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

import numpy as np
from invented import Fact, facts

from knowledge import FOLDER
from lea import CHOICES, PARTS, TURN, Brain, fx, spelling, tokenize

OWN = TURN + 1  # her own voice is heard on channels of its own
INPUTS = OWN + fx.WIDTH
SILENCE = np.zeros((1, INPUTS))
LONGEST = 25
STOP = "."


class Speaker:
    def __init__(self, seed: int, records: int = 60_000) -> None:
        self.brain = Brain.compose(
            INPUTS, PARTS * CHOICES, slots=(CHOICES,) * PARTS, modules=(128,), seed=seed,
            backend="cpu", message=280, message_fan_in=220, longterm=records, longterm_turn=TURN,
            longterm_fade=False, longterm_distinct=0.1, longterm_match=0.5, longterm_best=True,
            longterm_motor=0.05)
        self.numbers: dict[str, int] = {}
        self.words: dict[int, str] = {}
        self.lessons = 0

    def twin(self) -> Speaker:
        other = object.__new__(Speaker)
        with tempfile.TemporaryDirectory() as folder:
            self.brain.save(Path(folder) / "brain.npz")
            other.brain = Brain.load(Path(folder) / "brain.npz", backend="cpu")
        other.numbers, other.words, other.lessons = dict(self.numbers), dict(self.words), 0
        return other

    def spell(self, word: str) -> int:
        if word not in self.numbers:
            rng = np.random.default_rng(list(b"spelling " + word.encode()))
            number = int(rng.integers(CHOICES**PARTS))
            while number in self.words:
                number = (number + 1) % CHOICES**PARTS
            self.numbers[word], self.words[number] = number, word
        return self.numbers[word]

    def heard(self, word: str) -> np.ndarray:
        x = np.zeros((1, INPUTS))
        x[0, fx.form(word)] = 1.0
        x[0, fx.WIDTH + np.arange(PARTS) * CHOICES + spelling(self.spell(word))] = 1.0
        return x

    def own(self, said: list[str]) -> np.ndarray:
        """Her last two words as she hears herself; at the start, that she has said nothing."""
        x = np.zeros((1, INPUTS))
        last, before = ([*reversed(said[-2:]), "", ""])[:2]
        x[0, OWN + fx.form("own last " + last)] = 1.0
        x[0, OWN + fx.form("own before " + before)] = 1.0
        return x

    def listen(self, words: list[str], said: list[str], then: str | None = None) -> None:
        turn = np.zeros((1, INPUTS))
        turn[0, TURN] = 1.0
        self.brain.reset()
        for x in [*map(self.heard, words), self.own(said), turn]:
            self.brain.act(x, greedy=True)
        if then is not None:
            self.brain.act(self.heard(then), greedy=True)

    def hear_sentence(self, words: list[str]) -> None:
        for i, word in enumerate(words):
            self.listen(words, words[:i], word)

    def next_word(self, question: list[str], said: list[str]) -> str | None:
        self.listen(question, said)
        choice = np.asarray(self.brain.act(SILENCE, greedy=True)).reshape(-1)
        return self.words.get(int(np.ravel_multi_index(tuple(choice), (CHOICES,) * PARTS)))

    def answer(self, question: list[str]) -> list[str | None]:
        said: list[str | None] = []
        while len(said) < LONGEST and (not said or said[-1] not in (STOP, None)):
            said.append(self.next_word(question, said))
        return said

    def teach(self, question: list[str], sentence: list[str], practice: int = 2) -> int:
        """She speaks; where her next word is wrong the teacher says the right one and goes on."""
        wrong = 0
        for i, word in enumerate(sentence):
            if self.next_word(question, sentence[:i]) == word:
                continue
            wrong += 1
            for _ in range(practice):
                self.listen(question, sentence[:i])
                self.brain.lesson(SILENCE, targets=np.eye(CHOICES)[spelling(self.spell(word))]
                                  .reshape(1, -1))
                self.lessons += 1
        return wrong


def told(fact: Fact, rng: np.random.Generator) -> list[str]:
    return [w.lower() for w in fact.sentence(rng)[0]]


def asked(fact: Fact, rng: np.random.Generator, new: bool) -> list[str]:
    return [w.lower() for w in fact.question(rng, new)]


def exam(speaker: Speaker, seed: int, number: int, people: int = 20) -> dict:
    """Free speech on a private copy, about held-out people and words."""
    twin, rng = speaker.twin(), np.random.default_rng([seed, 1, number])
    pairs = [(f, told(f, rng)) for f in facts(rng, people, exam=True)]
    for _, sentence in pairs:
        twin.hear_sentence(sentence)
    out = {}
    for new in (False, True):
        said = [twin.answer(asked(f, rng, new)) for f, _ in pairs]
        name = "new_wording" if new else "known_wording"
        out[name] = float(np.mean([a == s for a, (_, s) in zip(said, pairs, strict=True)]))
        out[name + "_holds_answer"] = float(np.mean(
            [f.value.lower() in a for a, (f, _) in zip(said, pairs, strict=True)]))
    out["example"] = [" ".join(asked(pairs[0][0], rng, False)),
                      " ".join(w or "???" for w in said[0])]
    return out


def general(speaker: Speaker, seed: int, count: int = 250) -> dict:
    """All Wikidata sentences read to a copy, then questions in wordings no lesson used."""
    everything = [f for path in sorted(FOLDER.glob("*.json"))
                  for f in json.loads(path.read_text(encoding="utf-8"))["facts"]]
    twin, rng = speaker.twin(), np.random.default_rng([seed, 2])
    start = time.time()
    sentences = [[w.lower() for w in tokenize(f["sentence"].replace("*", ""))] for f in everything]
    for sentence in sentences:
        twin.hear_sentence(sentence)
    reading, start = time.time() - start, time.time()
    whole, holds, wrong = [], [], []
    for i in rng.choice(len(everything), count, replace=False):
        fact = everything[int(i)]
        for question in fact["questions"]:
            said = twin.answer([w.lower() for w in tokenize(question)])
            whole.append(said == sentences[int(i)])
            holds.append(fact["answer"].lower() in said)
            if not whole[-1]:
                wrong.append([question, " ".join(w or "???" for w in said)])
    return {"facts": len(everything), "whole_sentence": float(np.mean(whole)),
            "holds_answer": float(np.mean(holds)), "wrong": wrong[:40],
            "reading_seconds": round(reading), "seconds_per_answer":
            round((time.time() - start) / len(whole), 3)}


def life(job: tuple[int, int, bool]) -> dict:
    seed, questions, knowledge = job
    speaker, rng = Speaker(seed), np.random.default_rng([seed, 0])
    row = {"seed": seed, "exams": [{"asked": 0, **exam(speaker, seed, 0)}]}
    known: list[tuple[Fact, list[str]]] = []
    count, start = 0, time.time()
    while count < questions:
        new = [(f, told(f, rng)) for f in facts(rng, 3, exam=False)]
        for _, sentence in new:
            speaker.hear_sentence(sentence)
        again = [known[int(i)] for i in rng.choice(len(known), min(3, len(known)), replace=False)]
        # a fact told anew about the same person and verb takes the place of the old one
        fresh = {(f.person, f.verb) for f, _ in new}
        again = [(f, s) for f, s in again if (f.person, f.verb) not in fresh]
        known = [(f, s) for f, s in known if (f.person, f.verb) not in fresh] + new
        for fact, sentence in [*new, *again]:
            speaker.teach(asked(fact, rng, False), sentence)
            count += 1
        if count >= row["exams"][-1]["asked"] + 100:
            row["exams"].append({"asked": count, "lessons": speaker.lessons,
                                 "seconds": round(time.time() - start),
                                 **exam(speaker, seed, len(row["exams"]))})
            print(seed, json.dumps(row["exams"][-1], ensure_ascii=False), flush=True)
            if all(min(e["known_wording"], e["new_wording"]) >= 0.95 for e in row["exams"][-2:]):
                break
    if knowledge:
        row["general"] = general(speaker, seed)
        print(seed, json.dumps(row["general"], ensure_ascii=False)[:1500], flush=True)
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=[0])
    parser.add_argument("--questions", type=int, default=1500)
    parser.add_argument("--no-knowledge", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    jobs = [(s, args.questions, not args.no_knowledge) for s in args.seeds]
    with get_context("spawn").Pool(len(jobs)) as pool:
        for result in pool.imap_unordered(life, jobs):
            if args.out:
                with args.out.open("a", encoding="utf-8") as file:
                    file.write(json.dumps(result, ensure_ascii=False) + "\n")
