"""Lea: one continuing brain, composed from the unchanged Cadence library.

Lea hears words, keeps the marked word of each sentence in her long-term records and answers a
question with one word. No module before or after the brain selects a record or supplies an answer.
What comes from outside: splitting text into words, the mark a teacher sets, and each word's codes.

A word is heard as a form code (a hash) and a spelling: ``PARTS`` parts of ``CHOICES`` each. Lea
says a word by its spelling, one motor slot per part. She therefore learns to pronounce, and can
say words no lesson ever used. The spelling is arbitrary, not the word's letters. A spelling that
belongs to no word she has heard counts as babble; it is never moved to the nearest word.

The two kinds of feedback:
- ``correct``: a lesson (``Brain.lesson``); changes the synapses, strong.
- ``reward``: the actual outcome of the issued answer (``Brain.learn``); weak.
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
from contextlib import contextmanager
from itertools import chain
from pathlib import Path

for _name in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

HERE = Path(__file__).resolve().parent
CADENCE = HERE / "vendor" / "cadence"  # the fork, a git submodule
sys.path[:0] = [str(CADENCE / "src"), str(CADENCE / "benchmarks" / "encyclopedia")]

import encyclopedia_facts as fx  # noqa: E402
import numpy as np  # noqa: E402
from cadence import Brain  # noqa: E402

from curriculum import ASK  # noqa: E402

PARTS, CHOICES = 8, 4  # a word is said in 8 parts of 4: 65,536 spellings
MAX_VOCABULARY = 50_000  # different words heard, below the 65,536 spellings
RECORDS = 20_000  # how many sentences fit into the long-term records
MAX_PRACTICE = 20  # how often one correction is repeated at most
MAX_WORDS = 60  # words per sentence or question
TEMPERATURE = 0.01  # low: nearly always the best answer, yet open to reward
CONFIDENT = 0.95  # a correction is learned when Lea would say the word with this probability
TOKEN = re.compile(r"\w+(?:-\w+)*|[.,!?;:]")
TURN = fx.WIDTH + PARTS * CHOICES  # the channel of the turn, after form and spelling
# German question words and articles say nothing about which sentence is meant. Every further
# helper word is learned from confirmed answers (``Lea.confirm``).
GRAMMAR = """wer wen wem wessen was wann wo woher wohin wie warum welche welcher welches welchen
welchem der die das den dem des ein eine einen einem einer ist""".split()
SILENCE = np.zeros((1, TURN + 1))


class LeaError(ValueError):
    """A request Lea cannot carry out. The message is shown to the user, hence German."""


def tokenize(text: str) -> list[str]:
    return TOKEN.findall(text)


def is_word(token: str) -> bool:
    return bool(re.match(r"\w", token))


def spelling(number: int) -> np.ndarray:
    """The parts of a spelling, one choice per motor slot."""
    return np.array(np.unravel_index(number, (CHOICES,) * PARTS))


class Lea:
    def __init__(self, directory: Path, seed: int = 0) -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.training = False  # set by the trainer: the page may not change Lea meanwhile
        if (self.directory / "life.json").exists():
            self._load()
        else:
            self._be_born(seed)

    def _be_born(self, seed: int) -> None:
        self.brain = Brain.compose(
            TURN + 1, PARTS * CHOICES, slots=(CHOICES,) * PARTS, modules=(128,), seed=seed,
            backend="cpu", message=280, message_fan_in=117, longterm=RECORDS, longterm_turn=TURN,
            longterm_heads=2, longterm_fade=False, longterm_distinct=0.1, longterm_match=0.5,
            longterm_best=True, longterm_rest=True, longterm_motor=0.05)
        self.state = {"format": 2, "born": time.strftime("%Y-%m-%d %H:%M"), "seed": seed,
                      "version": 0, "brain_file": None, "spellings": {}, "sentences": [],
                      "conversation": [], "pending": None, "training": [],
                      "helper_words": list(GRAMMAR)}
        self._index()
        self.save()

    def _index(self) -> None:
        self._by_spelling = {n: word for word, (n, _) in self.state["spellings"].items()}

    def _load(self) -> None:
        self.state = json.loads((self.directory / "life.json").read_text(encoding="utf-8"))
        self.brain = Brain.load(self.directory / self.state["brain_file"], backend="cpu")
        self._complete()
        self._index()

    def _complete(self) -> None:
        """A life saved before Lea could ask back: training confirmed its question wordings."""
        if "helper_words" not in self.state:
            taught = [w for p in chain(*ASK.values()) for w in tokenize(p.replace("{s} {v}", "")
                      .replace("{v} {s}", ""))] if self.state["training"] else []
            self.state["helper_words"] = sorted({*GRAMMAR, *filter(is_word, taught)})

    def twin(self) -> Lea:
        """A private copy of the saved life for exams; nothing it hears reaches Lea."""
        other = object.__new__(Lea)
        other.directory, other.lock, other.training = None, threading.RLock(), False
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
            self._complete()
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
        temporary = self.directory / "life.json.tmp"
        temporary.write_text(json.dumps(self.state, ensure_ascii=False), encoding="utf-8")
        os.replace(temporary, self.directory / "life.json")
        if previous:
            (self.directory / previous).unlink(missing_ok=True)

    @contextmanager
    def _transaction(self):
        """Save when the change succeeds; return to the last saved life when it fails."""
        with self.lock:
            self._not_training()
            try:
                yield
                self.save()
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

    def _moment(self, word: str) -> np.ndarray:
        x = np.zeros((1, TURN + 1))
        x[0, fx.form(word.lower())] = 1.0
        x[0, fx.WIDTH + np.arange(PARTS) * CHOICES + spelling(self._spell(word))] = 1.0
        return x

    def _hear(self, words: list[str], turn_at: int) -> None:
        """Hear the words in a fresh stream, with the turn before position ``turn_at``."""
        moments = [self._moment(w) for w in words]
        turn = np.zeros((1, TURN + 1))
        turn[0, TURN] = 1.0
        moments.insert(turn_at, turn)
        self.brain.reset()
        for moment in moments:
            self.brain.act(moment, greedy=True)

    def hear_sentence(self, words: list[str], marked: int, source: str) -> None:
        if len(self.state["sentences"]) >= RECORDS:
            raise LeaError("Leas Gedächtnis ist voll.")
        # A record is found by the words before its turn. The reader therefore says the whole
        # sentence, gives the turn and repeats the marked word, wherever it stood.
        self._hear([*words, words[marked]], len(words))
        self.state["spellings"][words[marked].lower()][1] = words[marked]  # as written when marked
        self.state["sentences"].append({"words": words, "marked": marked, "source": source})

    def answer(self, question: list[str], greedy: bool = False) -> str | None:
        """The word Lea says after the question, or None for babble. Sampled answers take reward."""
        self._hear(question, len(question))
        said = self.brain.act(SILENCE, greedy=True) if greedy else self.brain.act(
            SILENCE, temperature=TEMPERATURE)
        number = int(np.ravel_multi_index(tuple(np.asarray(said).reshape(-1)), (CHOICES,) * PARTS))
        key = self._by_spelling.get(number)
        return None if key is None else self.state["spellings"][key][1]

    def recalled(self) -> list[int]:
        """The sentences the brain itself read for its latest answer, the answering one first."""
        return [int(i) for i in np.asarray(self.brain.longterm.read_slots[0]) if i >= 0]

    def uncovered(self, question: list[str]) -> list[str]:
        """The question's words, helper words aside, that the sentence Lea found does not hold.

        Her certainty does not tell: she answers about strangers as surely as about people she
        knows. This check runs beside the brain and changes neither its read nor its answer.
        """
        found = self.recalled()
        held = {w.lower() for w in self.state["sentences"][found[0]]["words"]} if found else set()
        held.update(self.state["helper_words"])
        return [w for w in dict.fromkeys(question) if is_word(w) and w.lower() not in held]

    def doubt(self, question: list[str], said: str | None) -> dict | None:
        """Why Lea should ask back instead of answering, or None."""
        words = self.uncovered(question)
        if not self.recalled():
            return {"kind": "nothing", "words": words}
        if words:
            told = {w.lower() for s in self.state["sentences"] for w in s["words"]}
            strange = [w for w in words if w.lower() not in told]
            return {"kind": "unknown" if strange else "apart", "words": strange or words}
        return {"kind": "babble", "words": []} if said is None else None

    def confirm(self, uncovered: list[str]) -> None:
        """The answer was right without these words, so they are helper words."""
        known = self.state["helper_words"]
        known.extend(w.lower() for w in uncovered if w.lower() not in known)

    def practice(self, question: list[str], word: str, limit: int = MAX_PRACTICE) -> dict:
        """Lessons on one question until Lea would say the word with confidence."""
        parts, count, learned = spelling(self._spell(word)), 0, False
        while not learned and count < limit:
            self._hear(question, len(question))
            # targets, not labels: a label is skipped once the best guess is right, sure or not
            self.brain.lesson(SILENCE, targets=np.eye(CHOICES)[parts].reshape(1, -1))
            count += 1
            self._hear(question, len(question))
            self.brain.act(SILENCE, greedy=True)
            actor = self.brain.basal_ganglia
            chances = actor.probabilities(actor.state, temperature=TEMPERATURE)[0]
            chance = np.prod(chances.reshape(PARTS, CHOICES)[np.arange(PARTS), parts])
            learned = bool(chance >= CONFIDENT)
        return {"word": self.state["spellings"][word.lower()][1], "practice": count,
                "learned": learned}

    # --- what the page does ---------------------------------------------------------------------

    def read(self, sentences: list[dict]) -> dict:
        """Read sentences ``{"words": [...], "marked": index}`` to Lea."""
        for s in sentences:
            words, marked = s["words"], s["marked"]
            if (not isinstance(words, list) or not 2 <= len(words) <= MAX_WORDS
                    or not all(isinstance(w, str) and TOKEN.fullmatch(w) for w in words)):
                raise LeaError(f"Ein Satz braucht 2 bis {MAX_WORDS} Wörter.")
            if (type(marked) is not int or not 0 <= marked < len(words)
                    or not is_word(words[marked])):
                raise LeaError("In jedem Satz muss ein Wort zum Merken markiert sein.")
        with self._transaction():
            for s in sentences:
                self.hear_sentence(s["words"], s["marked"], "user")
            self.state["pending"] = None
        return {"read": len(sentences)}

    def ask(self, text: str) -> dict:
        words = tokenize(text)
        if not any(map(is_word, words)) or len(words) > MAX_WORDS:
            raise LeaError(f"Bitte eine Frage mit 1 bis {MAX_WORDS} Wörtern stellen.")
        if words[-1] != "?":
            words.append("?")
        with self._transaction():
            said = self.answer(words)
            sentences = self.state["sentences"]
            entry = {"id": len(self.state["conversation"]) + 1, "question": words,
                     "answer": said,
                     "recalled": [sentences[i] for i in self.recalled()],
                     "uncovered": self.uncovered(words), "doubt": self.doubt(words, said),
                     # the order of reading and asking, so that a larger brain can relive this life
                     "sentences_before": len(sentences),
                     "reward": None, "correction": None}
            self.state["conversation"].append(entry)
            self.state["pending"] = entry["id"]
        return entry

    # --- feedback ---------------------------------------------------------------------------

    def _latest(self, entry_id: int) -> dict:
        conversation = self.state["conversation"]
        if not conversation or conversation[-1]["id"] != entry_id:
            raise LeaError("Rückmeldung geht nur zur letzten Frage. Stell sie einfach noch einmal.")
        return conversation[-1]

    def reward(self, entry_id: int, good: bool) -> dict:
        with self._transaction():
            entry = self._latest(entry_id)
            if self.state["pending"] != entry_id:
                raise LeaError("Loben und tadeln geht nur direkt nach der Antwort. "
                               "Stell die Frage noch einmal.")
            entry["reward"] = 1 if good else -1
            self.brain.learn([float(entry["reward"])], [True], SILENCE)
            if good:
                self.confirm(entry.get("uncovered", []))
            self.state["pending"] = None
        return entry

    def correct(self, entry_id: int, text: str) -> dict:
        tokens = tokenize(text)
        if len(tokens) != 1 or not is_word(tokens[0]):
            raise LeaError("Die richtige Antwort muss genau ein Wort sein.")
        with self._transaction():
            entry = self._latest(entry_id)
            entry["correction"] = self.practice(entry["question"], tokens[0])
            found = entry["recalled"][0] if entry["recalled"] else None
            if found and found["words"][found["marked"]].lower() == tokens[0].lower():
                self.confirm(entry.get("uncovered", []))  # she had the right sentence
            self.state["pending"] = None
        return entry

    def status(self) -> dict:
        with self.lock:
            conversation = self.state["conversation"]
            own = [x for x in self.state["sentences"] if x["source"] == "user"]
            suggestions = dict.fromkeys(x["words"][x["marked"]] for x in reversed(own[-300:]))
            return {"born": self.state["born"], "questions": len(conversation),
                    "corrections": sum(e["correction"] is not None for e in conversation),
                    "words": len(self.state["spellings"]), "max_words": MAX_VOCABULARY,
                    "suggestions": list(suggestions), "sentence_count": len(own),
                    "trained_count": len(self.state["sentences"]) - len(own),
                    "sentences": own[-200:], "conversation": conversation[-100:],
                    "pending": self.state["pending"]}
