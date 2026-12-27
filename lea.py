"""Lea: one continuing brain, composed from the unchanged Cadence library.

Lea hears sentences, keeps them in her long-term records and answers a question with a whole
sentence. No module before or after the brain selects a record or supplies a word. What comes from
outside: splitting text into words, each word's codes, and the order of listening and speaking.

A word is heard as a form code (a hash) and a spelling: ``PARTS`` parts of ``CHOICES`` each. Lea
says a word by its spelling, one motor slot per part. She therefore learns to pronounce, and can
say words no lesson ever used. The spelling is arbitrary, not the word's letters. A spelling that
belongs to no word she has heard counts as babble; it is never moved to the nearest word.

After a sentence is read to her she says it after the reader, word by word. Each word writes one
record: the sentence's words, her own last two words, and the word that follows. To answer, she
hears the question and her own last two words, says the next word, and goes on until the full stop.
The program repeats the question to her before each word, as inner rehearsal would. She retells
sentences she remembers; she does not compose sentences of her own.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import shutil
import sys
import threading
import time
from bisect import bisect_right
from collections import Counter
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

for _name in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

HERE = Path(__file__).resolve().parent
CADENCE = HERE / "vendor" / "cadence"  # the fork, a git submodule
sys.path[:0] = [str(CADENCE / "src"), str(CADENCE / "benchmarks" / "encyclopedia")]

import encyclopedia_facts as fx  # noqa: E402
import numpy as np  # noqa: E402
from cadence import Brain  # noqa: E402

from knowledge import TOKEN, tokenize  # noqa: E402

PARTS, CHOICES = 8, 4  # a word is said in 8 parts of 4: 65,536 spellings
MAX_VOCABULARY = 50_000  # different words heard, below the 65,536 spellings
RECORDS = 100_000  # one record per word of every sentence she keeps
MAX_WORDS = 60  # words per sentence or question
LONGEST = MAX_WORDS + 1  # she is stopped after this many words
ROUNDS = 5  # how often one correction is repeated at most
LESSONS = 2  # lessons on a word she says wrong
TEMPERATURE = 0.01  # low: nearly always the best answer, yet open to reward
LESSON_RATE = 0.003  # the library's own rate for a lesson
STOP = "."
TURN = fx.WIDTH + PARTS * CHOICES  # the channel of the turn, after form and spelling
OWN = TURN + 1  # her own voice is heard on channels of its own
INPUTS = OWN + fx.WIDTH
FORMAT = 3  # of ``life.json``; lives of format 2 answered with one word
# German question words and articles say nothing about which sentence is meant. Every further
# helper word is learned from confirmed answers (``Lea.confirm``).
GRAMMAR = """wer wen wem wessen was wann wo woher wohin wie warum welche welcher welches welchen
welchem der die das den dem des ein eine einen einem einer ist""".split()
# never nouns: a capital in the middle of a sentence was a title's
LITTLE = {*GRAMMAR, *"im vom zum am und oder von drei zwei sieben man zurück the".split()}
SILENCE = np.zeros((1, INPUTS))


def same(said: list[str | None], words: list[str]) -> bool:
    return [w and w.lower() for w in said] == [w.lower() for w in words]


class LeaError(ValueError):
    """A request Lea cannot carry out. The message is shown to the user, hence German."""


def is_word(token: str) -> bool:
    return bool(re.match(r"\w", token))


def written(words: list[str | None]) -> str:
    """Words as a line of text; ``None``, a babbled word, as an ellipsis."""
    text = ""
    for word in words:
        word = word or "…"
        text += word if not text or not is_word(word) and word != "…" else " " + word
    return text[:1].upper() + text[1:]


def spelling(number: int) -> np.ndarray:
    """The parts of a spelling, one choice per motor slot."""
    return np.array(np.unravel_index(number, (CHOICES,) * PARTS))


class Lea:
    def __init__(self, directory: Path, seed: int = 0) -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.put_away: Path | None = None  # where an older life was moved to
        self.found: int | None = None  # the sentence read for the latest answer
        self.latest: dict | None = None  # readings of the latest answer, for the page
        self.training = False  # set by the trainer: the page may not change Lea meanwhile
        self._put_away_old_life()
        if (self.directory / "life.json").exists():
            self._load()
        else:
            self._be_born(seed)

    def _put_away_old_life(self) -> None:
        """An older life cannot go on in this brain. Its directory is kept beside the new one."""
        file = self.directory / "life.json"
        if not file.exists() or json.loads(file.read_text(encoding="utf-8"))["format"] >= FORMAT:
            return
        number = 1
        while (place := self.directory.with_name(f"{self.directory.name}-old-{number}")).exists():
            number += 1
        self.directory.rename(place)
        self.directory.mkdir()
        self.put_away = place

    def _be_born(self, seed: int) -> None:
        self.brain = Brain.compose(
            INPUTS, PARTS * CHOICES, slots=(CHOICES,) * PARTS, modules=(128,), seed=seed,
            backend="cpu", message=280, message_fan_in=220, longterm=RECORDS, longterm_turn=TURN,
            longterm_fade=False, longterm_distinct=0.1, longterm_match=0.5, longterm_best=True,
            longterm_motor=0.05)
        self.state = {"format": FORMAT, "born": time.strftime("%Y-%m-%d %H:%M"), "seed": seed,
                      "version": 0, "brain_file": None, "spellings": {}, "sentences": [],
                      "conversation": [], "training": [], "helper_words": list(GRAMMAR)}
        self._index()
        self.save()

    def _index(self) -> None:
        self._by_spelling = {n: word for word, (n, _) in self.state["spellings"].items()}
        self._starts, self._places, self._records = [], {}, 0
        self._cases: dict[str, Counter] = {}  # how a word was written, a sentence's first word aside
        for sentence in self.state["sentences"]:
            self._place(sentence["words"])

    def _place(self, words: list[str]) -> None:
        """Note which records the sentence fills: one per word, in the order she heard them."""
        self._places[tuple(w.lower() for w in words)] = len(self._starts)
        self._starts.append(self._records)
        self._records += len(words)
        for word in words[1:]:
            self._cases.setdefault(word.lower(), Counter())[word] += 1

    def _load(self) -> None:
        self.state = json.loads((self.directory / "life.json").read_text(encoding="utf-8"))
        self.brain = Brain.load(self.directory / self.state["brain_file"], backend="cpu")
        self._index()
        self.set_lesson_rate(1.0)  # a training that broke off may have left it lower

    def twin(self) -> Lea:
        """A private copy of the saved life for exams; nothing it hears reaches Lea."""
        other = object.__new__(Lea)
        other.directory, other.lock, other.training = None, threading.RLock(), False
        other.latest = other.found = None
        other.state = copy.deepcopy(self.state)
        other.brain = Brain.load(self.directory / self.state["brain_file"], backend="cpu")
        other._index()
        return other

    # --- the way back from a training ---------------------------------------------------------

    def back_up(self) -> None:
        folder = self.directory / "before-training"
        fresh = self.directory / "before-training.tmp"
        shutil.rmtree(fresh, ignore_errors=True)
        fresh.mkdir()
        for name in (self.state["brain_file"], "life.json"):
            shutil.copy2(self.directory / name, fresh / name)
        shutil.rmtree(folder, ignore_errors=True)
        fresh.rename(folder)

    def undo_training(self) -> None:
        with self.lock:
            self._not_training()
            folder = self.directory / "before-training"
            if not folder.exists():
                raise LeaError("Es gibt keinen Stand vor einem Training.")
            old = json.loads((folder / "life.json").read_text(encoding="utf-8"))
            current = self.state["brain_file"]
            self.brain = Brain.load(folder / old["brain_file"], backend="cpu")
            self.state = old
            self.state["version"] = max(old["version"], int(re.findall(r"\d+", current)[0]))
            self.state["brain_file"] = current  # replaced by the save below
            self._index()
            self.save()
            shutil.rmtree(folder)

    def _not_training(self) -> None:
        if self.training:
            raise LeaError("Lea trainiert gerade. Halte das Training an oder warte kurz.")

    def save(self) -> None:
        """Write the brain under a new name, then the state naming it, so the two always match."""
        previous = self.state["brain_file"]
        self.state["version"] += 1
        self.state["brain_file"] = f"brain-{self.state['version']}.npz"
        self.brain.save(self.directory / self.state["brain_file"])
        self._save_state()
        if previous:
            (self.directory / previous).unlink(missing_ok=True)

    def _save_state(self) -> None:
        temporary = self.directory / "life.json.tmp"
        temporary.write_text(json.dumps(self.state, ensure_ascii=False), encoding="utf-8")
        os.replace(temporary, self.directory / "life.json")

    @contextmanager
    def _transaction(self, learns: bool = True):
        """Save when the change succeeds; return to the last saved life when it fails. A question
        teaches her nothing, so only the conversation is written after one."""
        with self.lock:
            self._not_training()
            try:
                yield
                if learns:
                    self.save()
                else:
                    self._save_state()
            except Exception:
                self._load()
                raise

    # --- hearing and speaking ---------------------------------------------------------------

    def _spell(self, word: str) -> int:
        """The spelling of a word: a hash, moved on where another word holds it already."""
        key = word.lower()
        if key not in self.state["spellings"]:
            if len(self.state["spellings"]) >= MAX_VOCABULARY:
                raise LeaError(f"Lea kennt schon {MAX_VOCABULARY} Wörter, mehr passen nicht.")
            digest = hashlib.blake2b(b"spelling " + key.encode(), digest_size=8).digest()
            number = int.from_bytes(digest, "little") % CHOICES**PARTS
            while number in self._by_spelling:
                number = (number + 1) % CHOICES**PARTS
            self.state["spellings"][key] = [number, word]
            self._by_spelling[number] = key
        return self.state["spellings"][key][0]

    def _heard(self, word: str) -> np.ndarray:
        x = np.zeros((1, INPUTS))
        x[0, fx.form(word.lower())] = 1.0
        x[0, fx.WIDTH + np.arange(PARTS) * CHOICES + spelling(self._spell(word))] = 1.0
        return x

    @staticmethod
    def _own_voice(said: list[str]) -> np.ndarray:
        """Her last two words as she hears herself; at the start, that she has said nothing."""
        last, before = [*(w.lower() for w in reversed(said[-2:])), "", ""][:2]
        x = np.zeros((1, INPUTS))
        x[0, OWN + fx.form("own last " + last)] = 1.0
        x[0, OWN + fx.form("own before " + before)] = 1.0
        return x

    def _listen(self, words: list[str], said: list[str], then: str | None = None) -> None:
        """Hear the words and her own voice in a fresh stream, then the turn: the next word is due.
        Where the reader says it (``then``), it is written into the records."""
        turn = np.zeros((1, INPUTS))
        turn[0, TURN] = 1.0
        self.brain.reset()
        for moment in [*map(self._heard, words), self._own_voice(said), turn]:
            self.brain.act(moment, greedy=True)
        if then is not None:
            self.brain.act(self._heard(then), greedy=True)

    def hear_sentence(self, words: list[str], source: str) -> None:
        if self._records + len(words) > RECORDS:
            raise LeaError("Leas Gedächtnis ist voll.")
        for i, word in enumerate(words):
            self._listen(words, words[:i], word)
        self.state["sentences"].append({"words": words, "source": source})
        self._place(words)

    def _next_word(self, question: list[str], said: list[str]) -> str | None:
        """The word she says next, or None for babble."""
        self._listen(question, said)
        choice = np.asarray(self.brain.act(SILENCE, greedy=True)).reshape(-1)
        number = int(np.ravel_multi_index(tuple(choice), (CHOICES,) * PARTS))
        key = self._by_spelling.get(number)
        return None if key is None else self._written(key)

    def _written(self, key: str) -> str:
        """As she mostly saw it; a little word in lower case, as its capital was a title's."""
        seen = self._cases.get(key)
        if not seen:
            return self.state["spellings"][key][1]
        return key if key in LITTLE and key in seen else seen.most_common(1)[0][0]

    def answer(self, question: list[str]) -> list[str | None]:
        """What she says to the question, up to the full stop or the first babbled word."""
        said: list[str | None] = []
        self.found, certainty = None, 1.0
        while len(said) < LONGEST and (not said or said[-1] not in (STOP, None)):
            said.append(self._next_word(question, said))
            if len(said) == 1:
                self.found = self.recalled()
            certainty = min(certainty, self._chance(np.asarray(self.brain.basal_ganglia.probabilities(
                self.brain.basal_ganglia.state, temperature=TEMPERATURE)).reshape(PARTS, CHOICES)
                .argmax(1)))
        self._take_readings(certainty)
        return said

    def _chance(self, parts: np.ndarray) -> float:
        """The probability with which Lea says this spelling now."""
        actor = self.brain.basal_ganglia
        chances = actor.probabilities(actor.state, temperature=TEMPERATURE)[0]
        return float(np.prod(chances.reshape(PARTS, CHOICES)[np.arange(PARTS), parts]))

    def _take_readings(self, certainty: float) -> None:
        settled = self.brain.last_settlement
        activity = np.abs(np.asarray(self.brain.basal_ganglia.state.activation)).reshape(-1)
        regions = {name: activity[np.asarray(index)] for name, index in
                   self.brain.connectome.populations.items() if "/" not in name}
        self.latest = {
            "steps": settled["steps"], "residual": settled["max_residual"],
            "tolerance": settled["tolerance"], "settled": settled["qualified"],
            "certainty": certainty,
            "regions": {name: {"neurons": len(a), "active": int(np.sum(a > 0.05))}
                        for name, a in regions.items()},
            "cells": {name: np.round(np.minimum(regions[name], 1), 2).tolist()
                      for name in ("association", "motor")}}

    def vitals(self) -> dict:
        """The brain's readings for the page. Takes no lock, so it also answers during training."""
        layout, state = self.brain.connectome, self.state
        return {"neurons": int(layout.n), "synapses": int(layout.synapses),
                "sentences": len(state["sentences"]), "records": self._records, "max_records": RECORDS,
                "words": len(state["spellings"]), "max_words": MAX_VOCABULARY,
                "questions": len(state["conversation"]) + sum(r["asked"] for r in state["training"]),
                "corrections": sum(e["correction"] is not None for e in state["conversation"])
                + sum(r["corrected"] for r in state["training"]),
                "helper_words": len(state["helper_words"]), "latest": self.latest}

    def recalled(self) -> int | None:
        """The sentence whose record the brain itself read for its latest word."""
        record = int(np.asarray(self.brain.longterm.read_slots).reshape(-1)[0])
        return bisect_right(self._starts, record) - 1 if record >= 0 else None

    def missing(self, question: list[str], words: list[str]) -> list[str]:
        """The question's words, helper words aside, that these words do not hold."""
        held = {*map(str.lower, words), *self.state["helper_words"]}
        return [w for w in dict.fromkeys(question) if is_word(w) and w.lower() not in held]

    def doubt(self, question: list[str], said: list[str | None]) -> dict | None:
        """Why Lea should ask back instead of answering, or None.

        Her certainty does not tell: she answers about strangers as surely as about people she
        knows. This check runs beside the brain and changes neither its read nor its answer.
        """
        if self.found is None:
            return {"kind": "nothing", "words": []}
        sentence = self.state["sentences"][self.found]["words"]
        words = self.missing(question, sentence)
        if words:
            told = {w.lower() for s in self.state["sentences"] for w in s["words"]}
            strange = [w for w in words if w.lower() not in told]
            return {"kind": "unknown" if strange else "apart", "words": strange or words}
        if said[-1] is None:
            return {"kind": "babble", "words": []}
        # she found a sentence with every word of the question, but said something else
        return None if same(said, sentence) else {"kind": "slip", "words": []}

    def confirm(self, missing: list[str]) -> None:
        """The answer was right without these words, so they are helper words."""
        known = self.state["helper_words"]
        known.extend(w.lower() for w in missing if w.lower() not in known)

    def set_lesson_rate(self, share: float) -> None:
        """How strongly a lesson changes the synapses, as a share of the library's own rate."""
        rate = share * LESSON_RATE
        if self.brain.learner.config.eta != rate:
            self.brain.retune(learning=replace(self.brain.learner.config, eta=rate,
                                               eta_bias=rate / 10))

    def teach(self, question: list[str], sentence: list[str]) -> list[dict]:
        """She speaks; where her next word is wrong the teacher says the right one and goes on."""
        wrong = []
        for i, word in enumerate(sentence):
            said = self._next_word(question, sentence[:i])
            if said is not None and said.lower() == word.lower():
                continue
            wrong.append({"at": i, "said": said})
            target = np.eye(CHOICES)[spelling(self._spell(word))].reshape(1, -1)
            for _ in range(LESSONS):
                self._listen(question, sentence[:i])
                # targets, not labels: a label is skipped once the best guess is right, sure or not
                self.brain.lesson(SILENCE, targets=target)
        return wrong

    # --- what the page does ---------------------------------------------------------------------

    @staticmethod
    def sentence(tokens: list[str]) -> list[str]:
        """A sentence as Lea hears it: it always ends with a full stop."""
        if not isinstance(tokens, list) or not all(isinstance(w, str) and TOKEN.fullmatch(w)
                                                   for w in tokens):
            raise LeaError("Unverständlicher Satz.")
        tokens = [w for w in tokens if w != STOP]  # as in "am 3. Mai"
        while tokens and not is_word(tokens[-1]):
            tokens = tokens[:-1]
        words = [*tokens, STOP]
        if not 3 <= len(words) <= MAX_WORDS:
            raise LeaError(f"Ein Satz braucht 2 bis {MAX_WORDS - 1} Wörter.")
        return words

    def holds(self, words: list[str]) -> bool:
        return tuple(w.lower() for w in words) in self._places

    def read(self, sentences: list[list[str]]) -> dict:
        """Read sentences to Lea; one she already keeps is not kept twice."""
        checked = [self.sentence(words) for words in sentences]
        new = 0
        with self._transaction():
            for words in checked:
                if not self.holds(words):
                    self.hear_sentence(words, "user")
                    new += 1
        return {"read": new, "known": len(checked) - new}

    def ask(self, text: str) -> dict:
        words = tokenize(text)
        if not any(map(is_word, words)) or len(words) > MAX_WORDS:
            raise LeaError(f"Bitte eine Frage mit 1 bis {MAX_WORDS} Wörtern stellen.")
        if is_word(words[-1]):
            words.append("?")
        with self._transaction(learns=False):
            said = self.answer(words)
            entry = {"id": len(self.state["conversation"]) + 1, "question": words, "said": said,
                     "answer": written(said),
                     "recalled": None if self.found is None else
                     self.state["sentences"][self.found]["words"],
                     "doubt": self.doubt(words, said),
                     # the order of reading and asking, so that a larger brain can relive this life
                     "sentences_before": len(self.state["sentences"]),
                     "reward": None, "correction": None}
            self.state["conversation"].append(entry)
        return entry

    # --- feedback ---------------------------------------------------------------------------

    def _latest(self, entry_id: int) -> dict:
        conversation = self.state["conversation"]
        if not conversation or conversation[-1]["id"] != entry_id:
            raise LeaError("Rückmeldung geht nur zur letzten Frage. Stell sie einfach noch einmal.")
        return conversation[-1]

    def reward(self, entry_id: int) -> dict:
        """Praise for a whole sentence. She says it once more, and each word she says as before is
        rewarded as the actual outcome of that action."""
        with self._transaction():
            entry = self._latest(entry_id)
            if entry["reward"] or entry["correction"]:
                raise LeaError("Dazu hast du schon etwas gesagt. Stell die Frage noch einmal.")
            if entry["said"][-1] is None:
                raise LeaError("Gebrabbel kann man nicht loben.")
            question, said = entry["question"], entry["said"]
            for i, word in enumerate(said):
                self._listen(question, said[:i])
                choice = np.asarray(self.brain.act(SILENCE, temperature=TEMPERATURE)).reshape(-1)
                if np.array_equal(choice, spelling(self._spell(word))):
                    self.brain.learn([1.0], [True], SILENCE)
            entry["reward"] = 1
            self.confirm(self.missing(question, entry["recalled"] or []))
        return entry

    def correct(self, entry_id: int, text: str) -> dict:
        """The right sentence for the latest question. A new one is told to her first; then she
        practises saying it, unless the question leads her to another sentence."""
        words = self.sentence(tokenize(text))
        with self._transaction():
            entry = self._latest(entry_id)
            question = entry["question"]
            told = entry["recalled"] is None or not same(entry["recalled"], words)
            if told:
                self.hear_sentence(words, "user")
            rounds = 0
            while True:
                said = self.answer(question)
                found = self.found is not None and same(self.state["sentences"][self.found]["words"],
                                                        words)
                learned = same(said, words)
                if learned or not found or rounds == ROUNDS:
                    break
                self.teach(question, words)
                rounds += 1
            if found and not told:
                self.confirm(self.missing(question, words))  # she had the right sentence
            entry["correction"] = {"sentence": written(words), "told": told, "found": found,
                                   "practice": rounds, "learned": learned}
        return entry

    def status(self) -> dict:
        with self.lock:
            conversation = self.state["conversation"]
            own = [x["words"] for x in self.state["sentences"] if x["source"] == "user"]
            return {"born": self.state["born"], "brain": self.vitals(), "questions": len(conversation),
                    "corrections": sum(e["correction"] is not None for e in conversation),
                    "words": len(self.state["spellings"]), "sentence_count": len(own),
                    "trained_count": len(self.state["sentences"]) - len(own),
                    "sentences": [written(words) for words in own[-200:]],
                    "conversation": conversation[-100:]}
