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

With each word she also hears its pieces, five letters long, so that "Hauptstädte" and a misspelt
"Haupstadt" have something in common with "Hauptstadt" in her own memory's search. And the reader
tells sentences that belong together one after another: while Lea says the second she still hears the
first as her own voice. Asked to tell of something, she goes on from sentence to sentence this way.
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
from collections.abc import Iterable
from contextlib import contextmanager
from dataclasses import replace
from difflib import SequenceMatcher
from pathlib import Path

THREADS = ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS")
for _name in THREADS:
    os.environ.setdefault(_name, "2")  # a moment is too short for more: with 8 it takes longer

HERE = Path(__file__).resolve().parent
CADENCE = HERE / "vendor" / "cadence"  # the fork, a git submodule
sys.path[:0] = [str(CADENCE / "src"), str(CADENCE / "benchmarks" / "encyclopedia")]

import encyclopedia_facts as fx  # noqa: E402
import numpy as np  # noqa: E402
from cadence import Brain  # noqa: E402

from growing import Growing  # noqa: E402
from knowledge import TOKEN, tokenize  # noqa: E402
from reckoning import IMPOSSIBLE, Reckoning  # noqa: E402
from seeing import AS_SAID, EYES, SENSES, SIGHT, Seeing  # noqa: E402

PARTS, CHOICES = 8, 4  # a word is said in 8 parts of 4: 65,536 spellings
MAX_VOCABULARY = 50_000  # different words heard, below the 65,536 spellings
RECORDS = 100_000  # one record per word of every sentence, and of every sentence told after another
MAX_WORDS = 60  # words per sentence or question
LONGEST = MAX_WORDS + 1  # she is stopped after this many words
TOLD = 100  # and after this many sentences; a ring ends earlier, where she would repeat herself
PIECE = 5  # letters in a piece of a word
ROUNDS = 5  # how often one correction is repeated at most
LESSONS = 2  # lessons on a word she says wrong
SURE = 0.45  # how far the best sound of every part must lead for a word not to be practised again
TEMPERATURE = 0.01  # low: nearly always the best answer, yet open to reward
LESSON_RATE = 0.003  # the library's own rate for a lesson
STOP = "."
TURN = fx.WIDTH + PARTS * CHOICES  # the channel of the turn, after form and spelling
OWN = TURN + 1  # her own voice is heard on channels of its own
INPUTS = OWN + fx.WIDTH
ALIKE = 0.9  # what a word counts that she uses like the one a sentence lacks
ECHO = 0.9  # what a word counts that only the sentences before one hold
TALK = 0.2  # what the last question and answer count beside a question
FITS = 0.37  # the share of them that a sentence must hold where several could answer the question
STRANGE = 0.25  # below this share the question is about something else
BEFORE = 5  # sentences of a text that still ring in her while she hears the next one
MATCH = 0.4  # the share of a question that a sentence must hold to be remembered
# neurons between hearing and memory on one side and speaking on the other, at birth in two regions; more
# can come later (growing.py). A Lea born with 512 goes on
MIDDLE = 1024
FORMAT = 5  # of ``life.json``; lives of format 4 have 128 in the middle
# German question words and articles say nothing about which sentence is meant, nor do the common
# ways to ask. Every further helper word is learned from confirmed answers (``Lea.confirm``).
GRAMMAR = """wer wen wem wessen was wann wo woher wohin wie warum welche welcher welches welchen
welchem der die das den dem des ein eine einen einem einer ist""".split()
ASKING = """du mir uns bitte denn mal ein paar gibt es kennst kennt weißt kannst könntest nenne nenn
nennen sag sage sagen erzähl erzähle erzählen erklär erkläre erklären etwas über
bist hast hat wohnst lernst dich dir dein deine viele denn man womit von vom
landes autor autors maler malers regisseur regisseurs""".split()
# never nouns: a capital in the middle of a sentence was a title's
LITTLE = {*GRAMMAR, *"im vom zum am und oder von drei zwei sieben man zurück the".split()}
# asked with one of these words she is listened to beyond the first full stop
ASK = ["Sag", "anders", ":"]  # and then a sentence: she is to say it in another order
# with one of these a sentence speaks of somebody or something named before it
PRONOUNS = set("""er sie ihn ihm ihr ihnen sein seine seinen seinem seiner ihre ihren ihrem
ihrer""".split())
# with one of these a question goes on with the talk
FOLLOWING = {"er", "sie", "es", "ihn", "ihm", "ihr", "und", "dort", "da", "land"}
LOOSE = {"ist", "hat", "von", "für"}  # words that may change with the order
TELL = {"erzähl", "erzähle", "erzählst", "erzählen", "weißt"}
FOLD = str.maketrans({"ä": "a", "ö": "o", "ü": "u", "ß": "s"})
YES, NO = "ja", "nein"  # what she may say after her sentence (``judges``)
# a question with one of these is not for yes or no, and she is not listened to beyond her sentence
OPEN = re.compile(r"was|we[rnm]|wessen|wann|warum|wieso|weshalb|wie|welch\w*|wo(r?(her|hin|mit|nach|für|bei"
                  r"|zu|von|aus|an|in|auf|über|durch|gegen))?")
BIDDING = set("""du dir dich mir uns kennst kennt weißt kannst könntest nenne nenn nennen sag sage sagen
erzähl erzähle erzählen erklär erkläre erklären""".split())
SILENCE = np.zeros((1, INPUTS))  # of a life without eyes


def same(said: list[str | None], words: list[str]) -> bool:
    return [w and w.lower() for w in said] == [w.lower() for w in words]


# what a memory has learned and how it is wired: replaced as a whole, never written into
LEARNED = {"head_maps", "position_maps", "anchor_maps", "relative_maps", "slope_maps", "grid_maps",
           "_head_synapses", "_learning_synapses"}


def own_copy(held: dict) -> dict:
    shared = {name: value for name, value in held.items() if name in LEARNED}
    return copy.deepcopy({name: value for name, value in held.items() if name not in LEARNED}) | shared


def stream_state(brain: Brain) -> tuple:
    """What hearing changes in a brain: its activity and its memories of the moment. The synapses and
    the long-term records are not part of it."""
    memories = [m for name, m in brain.memories.items() if name != "longterm"]
    return (dict(vars(brain)), dict(vars(brain.basal_ganglia)), brain.longterm.snapshot(),
            [(m, own_copy({k: v for k, v in vars(m).items() if holds_arrays(v)})) for m in memories])


def holds_arrays(value: object) -> bool:
    if isinstance(value, dict):
        return bool(value) and all(map(holds_arrays, value.values()))
    if isinstance(value, list | tuple):
        return all(map(holds_arrays, value))
    return value is None or isinstance(value, np.ndarray | np.generic | int | float)


def resume(brain: Brain, state: tuple) -> None:
    whole, agent, records, memories = state
    vars(brain).update(whole)
    vars(brain.basal_ganglia).update(agent)
    brain.longterm.resume(copy.deepcopy(records))
    for memory, held in memories:
        vars(memory).update(own_copy(held))


class LeaError(ValueError):
    """A request Lea cannot carry out. The message is shown to the user, hence German."""


def in_full(sentence: Iterable[str], before: Iterable[Iterable[str]],
            question: list[str]) -> list[str] | None:
    """The sentence with the question's name for its first "er" or "sie", or None where it has none:
    what a right answer may be too, for the teacher and the page. She never sees it."""
    words, asked = list(sentence), {w for w in question if w[0].isupper()}
    at = next((i for i, w in enumerate(words) if w.lower() in ("er", "sie")), None)
    for told in before if at is not None else ():
        name: list[str] = []
        for word in told:
            if word in asked and word not in words:
                name.append(word)
            elif name:
                break
        if name:
            return [*words[:at], *name, *words[at + 1:]]
    return None


def is_word(token: str) -> bool:
    return bool(re.match(r"\w", token))


def pieces(word: str) -> list[str]:
    """Every second piece of a word, from both ends inwards, so that either end stays recognisable."""
    if not is_word(word):
        return []
    word = f"<{word.lower().translate(FOLD)}>"
    last = max(0, len(word) - PIECE)
    return sorted({word[i:i + PIECE] for i in {*range(0, last // 2 + 1, 2), *range(last, last // 2, -2)}})


def to_rephrase(question: list[str]) -> list[str] | None:
    """The sentence she is asked to say in another order, or None for any other question."""
    lead = len(ASK)
    return question[lead:] if [w.lower() for w in question[:lead]] == [w.lower() for w in ASK] else None


def reordered(said: list[str | None], heard: list[str]) -> bool:
    """Whether the same words were said in another order."""
    a, b = ([(w or "").lower() for w in words] for words in (said, heard))
    return a != b and Counter(w for w in a if w not in LOOSE) == Counter(w for w in b if w not in LOOSE)


def related(asked: str, held: str, known: bool) -> bool:
    """Whether a word of a question is another form of a held word or, unless she knows it as a word
    of its own ("Estland" is not a misspelt "Lettland"), a slip of the pen."""
    a, b = asked.lower().translate(FOLD), held.lower().translate(FOLD)
    if min(len(a), len(b)) < 4:
        return False
    if (a.startswith(b) or b.startswith(a)) and abs(len(a) - len(b)) <= 4:
        return True
    return not known and SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.85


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


class Lea(Growing, Seeing, Reckoning):
    def __init__(self, directory: Path, seed: int = 0, sees: bool = True) -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.put_away: Path | None = None  # where an older life was moved to
        self.found: int | None = None  # the sentence read for the latest answer
        self.through: int | None = None  # the one that led to it, where the question asked two facts
        self._still_hears: tuple | None = None  # the words heard last, and the brain's state then
        self._certainty = 1.0  # the lowest of the sentence she is saying
        self.latest: dict | None = None  # readings of the latest answer, for the page
        self.talk: list[str] = []  # the last question and answer, while she hears one that may go on
        self._naming = False  # whether she is saying a name where her sentence says "er" or "sie"
        self._text: list[tuple[str, ...]] = []  # the last sentences of a text that is still being read
        self.firmed = 0  # words said rightly but shakily that ``teach`` has practised
        self.training = False  # set by the trainer: the page may not change Lea meanwhile
        self._put_away_old_life()
        if (self.directory / "life.json").exists():
            self._load()
        else:
            self._be_born(seed, sees)

    def _put_away_old_life(self) -> None:
        """An older life cannot go on in this brain. Its directory is kept beside the new one."""
        file = self.directory / "life.json"
        if not file.exists() or json.loads(file.read_text(encoding="utf-8"))["format"] >= FORMAT:
            return
        self._put_away()

    def _put_away(self) -> None:
        """Keep the life under another name and leave its directory empty."""
        number = 1
        while (place := self.directory.with_name(f"{self.directory.name}-old-{number}")).exists():
            number += 1
        self.directory.rename(place)
        self.directory.mkdir()
        self.put_away = place

    def _take_body(self) -> None:
        """The channels of this life. Born with eyes she has them, and the acts, between her ears and
        her own voice, which has to stay last. An older life goes on without."""
        self.sees = bool(self.state.get("sees"))
        sight = SIGHT if self.sees else 0
        self.own, self.inputs = OWN + sight, INPUTS + sight
        self.silence = np.zeros((1, self.inputs))
        if self.sees:
            self._open_eyes()

    def _be_born(self, seed: int, sees: bool = True) -> None:
        self.state = {"format": FORMAT, "born": time.strftime("%Y-%m-%d %H:%M"), "seed": seed,
                      "version": 0, "brain_file": None, "spellings": {}, "sentences": [],
                      "spans": [], "conversation": [], "training": [], "helper_words": list(GRAMMAR),
                      # practised from birth on; later it would cost her the answers
                      "rephrases": True, "sees": sees, "judges": sees}
        self._take_body()
        senses = {"senses": {"heard": OWN, "eyes": EYES.widths, "act": SIGHT - sum(EYES.widths.values()),
                             "own": INPUTS - OWN}, **SENSES} if sees else {"inputs": INPUTS}
        self.brain = Brain.compose(
            actions=PARTS * CHOICES, slots=(CHOICES,) * PARTS, modules=(MIDDLE,), seed=seed,
            backend="cpu", message=280, message_fan_in=220, longterm=RECORDS, longterm_turn=TURN,
            longterm_fade=False, longterm_distinct=0.1, longterm_match=MATCH, longterm_best=True,
            longterm_motor=0.05, longterm_rest=True, longterm_own=self.own,
            longterm_asked=True, longterm_alike=ALIKE, longterm_told=ECHO, longterm_unsaid=True,
            longterm_named=True, longterm_talked=TALK, longterm_missing=sees, **senses)
        self.brain.longterm.counting = False  # but in ``hear_question``
        if sees:
            self._split(TURN, OWN)
        self._index()
        self.save()

    def _link_facts(self, brain: Brain) -> None:
        """A life begun before her memory could chain two facts, or keep in mind what was told before
        a sentence, goes on with it. What she had heard from others is told from her own voice by the
        words she knows."""
        memory = brain.longterm
        memory.match, memory.alike, memory.told = MATCH, ALIKE, ECHO
        memory.unsaid = memory.naming = True
        memory.talked = TALK
        memory.asked, memory.counting = True, False  # she counts from here on, in ``hear_question``
        if memory.own is not None:
            return
        memory.rest, memory.own = True, self.own
        heard = set()
        for key in self.state["spellings"]:
            for x in (self._heard(key), *(self._moment("piece " + p) for p in pieces(key))):
                heard.add(memory.entry(np.asarray(memory.message.code(x))[0]))
        memory.own_entries = set(range(memory.entries)) - heard

    def _index(self) -> None:
        self._by_spelling = {n: word for word, (n, _) in self.state["spellings"].items()}
        self._starts, self._places, self._records = [], {}, 0
        self._retold: dict[tuple, int] = {}  # and where each was heard after others
        self._cases: dict[str, Counter] = {}  # how a word was written, a sentence's first word aside
        self._links: set[tuple[int, int]] = set()
        self._follows: dict[int, int] = {}  # what she heard last after a sentence; itself: the end
        for i, sentence in enumerate(self.state["sentences"]):
            self._place(i, sentence["words"], sentence.get("before", ()))
        for span in self.state["spans"]:
            self._span(*span)

    def _span(self, sentence: int, records: int, after: int) -> None:
        """The next records are this sentence's, told alone (``after`` -1) or after another one."""
        self._starts.append(self._records)
        self._records += records
        if after >= 0:
            self._links.add((after, sentence))
            self._follows[after] = sentence

    def _note(self, *span: int) -> None:
        self.state["spans"].append(list(span))
        self._span(*span)

    @staticmethod
    def _key(words: list[str], before: Iterable[Iterable[str]] = ()) -> tuple:
        return tuple(tuple(w.lower() for w in s) for s in (words, *before))

    def _place(self, number: int, words: list[str], before: Iterable[Iterable[str]] = ()) -> None:
        self._places[tuple(w.lower() for w in words)] = number
        self._retold[self._key(words, before)] = number
        for word in words[1:]:
            self._cases.setdefault(word.lower(), Counter())[word] += 1

    def _load(self) -> None:
        self.state = json.loads((self.directory / "life.json").read_text(encoding="utf-8"))
        self._take_body()
        self.brain = Brain.load(self.directory / self.state["brain_file"], backend="cpu")
        self._link_facts(self.brain)
        self._text = []
        self._index()
        self.set_lesson_rate(1.0)  # a training that broke off may have left it lower

    def twin(self) -> Lea:
        """A private copy of the saved life for exams; nothing it hears reaches Lea."""
        return self._copy(self.directory, copy.deepcopy(self.state))

    def save_copy(self, directory: Path) -> None:
        """Writes this life, for ``copy_of``, where nothing else of it is kept."""
        self.brain.save(directory / "brain.npz", compressed=False)
        (directory / "life.json").write_text(
            json.dumps({**self.state, "brain_file": "brain.npz"}, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def copy_of(cls, directory: Path) -> Lea:
        """``twin`` of the life saved there, for another process."""
        return cls._copy(directory, json.loads((directory / "life.json").read_text(encoding="utf-8")))

    @classmethod
    def _copy(cls, directory: Path, state: dict) -> Lea:
        other = object.__new__(cls)
        other.directory, other.lock, other.training = None, threading.RLock(), False
        other.latest = other.found = other.through = other._still_hears = None
        other.state, other._text = state, []
        other._naming, other.talk, other.firmed = False, [], 0
        other._take_body()
        other.brain = Brain.load(directory / state["brain_file"], backend="cpu")
        other._link_facts(other.brain)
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

    def reset(self) -> None:
        """Lea is born again and knows nothing. Her life so far stays on the disk beside the new one."""
        with self.lock:
            self._not_training()
            self._put_away()
            self._still_hears = self.found = self.through = self.latest = None
            self._text = []
            self._be_born(0)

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
            self._take_body()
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
        x = np.zeros((1, self.inputs))
        x[0, fx.form(word.lower())] = 1.0
        x[0, fx.WIDTH + np.arange(PARTS) * CHOICES + spelling(self._spell(word))] = 1.0
        return x

    def _act(self, moment: np.ndarray, **settings) -> np.ndarray:
        """She lives one moment."""
        return self.brain.act(self._by_sense(moment), **({"greedy": True} | settings))

    def _by_sense(self, x: np.ndarray) -> np.ndarray | dict:
        """With eyes a moment is given sense by sense: only so do the records of what she saw complete
        what she hears."""
        if not self.sees:
            return x
        return {name: {k: x[:, a:b] for k, (a, b) in span.items()} if isinstance(span, dict)
                else x[:, span[0]:span[1]] for name, span in self.brain._senses["named"].items()}

    def _turn(self) -> np.ndarray:
        x = np.zeros((1, self.inputs))
        x[0, TURN] = 1.0
        return x

    def _forget_moment(self) -> None:
        self._still_hears = None
        self.brain.reset()

    def _share(self, word: str) -> float:
        """How likely this word is now, at the brain's own temperature."""
        actor = self.brain.basal_ganglia
        chances = np.asarray(actor.probabilities(actor.state)).reshape(PARTS, CHOICES)
        return float(np.prod(chances[np.arange(PARTS), spelling(self._spell(word))]))

    def _practise_word(self, word: str) -> bool:
        """She says her next word; where it is another than this one she gets one lesson."""
        parts, before = spelling(self._spell(word)), stream_state(self.brain)
        if np.array_equal(np.asarray(self._act(self.silence)).reshape(-1), parts):
            return True
        resume(self.brain, before)
        self.brain.lesson(self._by_sense(self.silence), targets=np.eye(CHOICES)[parts].reshape(1, -1))
        return False

    def _own_voice(self, said: list[str]) -> np.ndarray:
        """Her last two words as she hears herself; at the start, that she has said nothing."""
        last, before = [*(w.lower() for w in reversed(said[-2:])), "", ""][:2]
        x = np.zeros((1, self.inputs))
        x[0, self.own + fx.form("own last " + last)] = 1.0
        x[0, self.own + fx.form("own before " + before)] = 1.0
        return x

    def _moment(self, *sounds: str, own: bool = False) -> np.ndarray:
        x = np.zeros((1, self.inputs))
        for sound in sounds:
            x[0, own * self.own + fx.form(sound)] = 1.0
        return x

    def _listen(self, words: list[str], said: list[str], then: str | None = None,
                told: list[str] | None = None, before: Iterable[Iterable[str]] = ()) -> None:
        """Hear the words with their pieces, the sentence she has just told and her own last words in
        a fresh stream, then the turn: the next word is due. Where the reader says it (``then``), it
        is written into the records. Asked for another order she also hears all she has said, so that
        her memory goes on with the words still to be said. What was read ``before`` still
        rings in her, in her own voice. A question she hears after what was just talked about
        (``talk``), as she would repeat it to herself.

        Up to her own last words the moments are the same for every word of a sentence, so her state
        there is kept and resumed; a lesson ends it."""
        talk = self.talk if words and then is None else []
        heard = (tuple(words), tuple(talk), tuple(told or ()), self._key([], before), self.brain)
        if self._still_hears is not None and self._still_hears[0] == heard:
            resume(self.brain, self._still_hears[1])
        else:
            moments = [self._moment(w, own=True) for w in talk]
            for word in words:
                moments += [self._heard(word), *(self._moment("piece " + p) for p in pieces(word))]
            if told:
                moments.append(self._moment(*("own told " + w.lower() for w in told), own=True))
            for word in dict.fromkeys(w.lower() for s in before for w in s if is_word(w)):
                moments += [self._moment(x, own=True) for x in (word, *("piece " + p for p in pieces(word)))]
            self.brain.reset()
            for moment in moments:
                self._act(moment)
            self._still_hears = (heard, stream_state(self.brain))
        # from "er" to a name and back her memory needs to know how far she has come, as there
        self._naming = bool(said) and (self._naming or self.brain.longterm.named is not None)
        repeats = said if to_rephrase(words) is not None or self._naming else []
        for moment in (*(self._moment(w.lower(), own=True) for w in repeats),
                       self._own_voice([*(told or []), *said]), self._turn()):
            self._act(moment)
        if then is not None:
            self._act(self._heard(then))

    @contextmanager
    def _told(self):
        """While she is told something she need not weigh which words are used alike, nor who is
        meant by "er" and "sie"."""
        memory = self.brain.longterm
        memory.weighing = False
        try:
            yield
        finally:
            memory.weighing = True

    def hear_sentence(self, words: list[str], source: str, before: Iterable[Iterable[str]] = ()) -> None:
        """Hear a sentence and keep it, with what was read just ``before`` it in the same text."""
        before = [list(s) for s in before][-BEFORE:]
        if self._records + len(words) > RECORDS:
            raise LeaError("Leas Gedächtnis ist voll.")
        with self._told():
            for i, word in enumerate(words):
                self._listen(words, words[:i], word, before=before)
        self._take_readings(None)
        self.state["sentences"].append({"words": words, "source": source,
                                        **({"before": before} if before else {})})
        number = len(self.state["sentences"]) - 1
        self._place(number, words, before)
        self._note(number, len(words), -1)

    def hear_next(self, before: list[str], words: list[str] | None) -> None:
        """Hear a sentence she keeps told after another one, or, with None, that nothing follows."""
        after = self._places[tuple(w.lower() for w in before)]
        number = after if words is None else self._places[tuple(w.lower() for w in words)]
        if self._follows.get(after) == number:
            return
        spoken = [STOP] if words is None else words
        if self._records + len(spoken) > RECORDS:
            raise LeaError("Leas Gedächtnis ist voll.")
        with self._told():
            for i, word in enumerate(spoken):
                self._listen(before if words is None else words, spoken[:i], word, before)
        self._take_readings(None)
        self._note(number, len(spoken), after)

    def _next_word(self, question: list[str], said: list[str],
                   told: list[str] | None = None) -> str | None:
        """The word she says next, or None for babble."""
        self._listen(question, said, told=told)
        choice = np.asarray(self._act(self.silence)).reshape(-1)
        agent = self.brain.basal_ganglia
        chance = self._chance(np.asarray(agent.probabilities(agent.state, temperature=TEMPERATURE))
                              .reshape(PARTS, CHOICES).argmax(1))
        self._certainty = min(self._certainty, chance) if said else chance
        self._take_readings(self._certainty)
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
        self.found = self.through = None
        while len(said) < LONGEST and (not said or said[-1] not in (STOP, None)):
            said.append(self._next_word(question, said))
            if len(said) == 1:
                self.found = self.recalled()
                self.through = self._sentence_of(self.brain.longterm.linked.get(0, -1))
        return said

    def judges(self, question: list[str], said: list[str]) -> str | None:
        """What she says after her sentence, YES or NO; None where she babbles, or where the question
        holds a word that asks for something else."""
        heard = [w.lower() for w in question]
        if (not self.state.get("judges") or said[-1] != STOP or heard[-1] != "?"
                or any(w in BIDDING or OPEN.fullmatch(w) for w in heard)):
            return None
        word = (self._next_word(question, said) or "").lower()
        return word if word in (YES, NO) else None

    def practise_judging(self, question: list[str], said: list[str], right: str) -> bool:
        """The word after her sentence, YES or NO; where she says another she gets the lesson of a wrong
        word, and one lesson where it was right by a hair's breadth (``teach``). Whether she had it right."""
        was_right = (self._next_word(question, said) or "").lower() == right
        if was_right and self._lead() >= SURE:
            return True
        target = np.eye(CHOICES)[spelling(self._spell(right))].reshape(1, -1)
        for _ in range(1 if was_right else LESSONS):
            self._still_hears = None
            self._listen(question, said)
            self.brain.lesson(self._by_sense(self.silence), targets=target)
        self._still_hears = None
        return was_right

    @contextmanager
    def _talking(self, talk: list[str]):
        """While she hears a question again as she was asked it."""
        self.talk = talk
        try:
            yield
        finally:
            self.talk = []

    def _last_talk(self) -> list[str]:
        """The words of the last question and of its answer, a wrong or missing one left out."""
        conversation = self.state["conversation"]
        if (not conversation or conversation[-1].get("sheet")
                or to_rephrase(conversation[-1]["question"]) is not None):
            return []
        last = conversation[-1]
        words = list(last["question"])
        if last.get("correction"):
            words += tokenize(last["correction"]["sentence"])
        elif not last.get("doubt"):
            words += [w for w in last["said"] if w]
        return list(dict.fromkeys(w.lower() for w in words if is_word(w)))

    def _goes_on(self, question: list[str]) -> bool:
        """She hears the question after the talk. Where it is about something else she forgets the
        talk; False where the question needs it, yet it does not say which sentence is meant."""
        if not self.talk:
            return True
        self._listen(question, [])
        self._act(self.silence)
        equal, share = self.brain.longterm.fit or (1, 0.0)
        if share >= (FITS if equal > 1 else STRANGE):
            return True
        if equal > 1 and FOLLOWING & {w.lower() for w in question}:
            return False
        self.talk = []
        return True

    def go_on(self, first: list[str]) -> list[list[str | None]]:
        """What she tells after the first sentence. She no longer hears the question, only what she has
        just told: with it, the sentence that answers best would come again and again. She is stopped
        where she repeats herself, babbles, or says a sentence nobody told her after the last one: then
        her memory holds no more."""
        out, told = [], first
        while len(out) + 1 < TOLD:
            said: list[str | None] = []
            after = self._places.get(tuple(w.lower() for w in told))
            while len(said) < LONGEST and (not said or said[-1] not in (STOP, None)):
                said.append(self._next_word([], said, told))
                if len(said) == 1 and (after, self.recalled()) not in self._links:
                    return out
            if said == [STOP] or any(same(said, x) for x in [first, *out]):
                break
            out.append(said)
            if said[-1] is None or not self.holds(said):
                break
            told = said
        return out

    def _chance(self, parts: np.ndarray) -> float:
        """The probability with which Lea says this spelling now."""
        actor = self.brain.basal_ganglia
        chances = actor.probabilities(actor.state, temperature=TEMPERATURE)[0]
        return float(np.prod(chances.reshape(PARTS, CHOICES)[np.arange(PARTS), parts]))

    def _lead(self) -> float:
        """How far the best sound leads the second in the least sure part of the word just said."""
        motor = self.brain.connectome.populations["motor"]
        sounds = np.asarray(self.brain.basal_ganglia.state.activation)[0, motor]
        ranked = np.sort(sounds.reshape(PARTS, CHOICES), axis=1)
        return float((ranked[:, -1] - ranked[:, -2]).min())

    def _take_readings(self, certainty: float | None) -> None:
        """For the page; ``certainty`` is None while she listens."""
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
            "areas": self.areas(regions["association"]),
            "cells": {name: np.round(np.minimum(regions[name], 1), 2).tolist()
                      for name in ("association", "motor")}}

    def vitals(self) -> dict:
        """The brain's readings for the page. Takes no lock, so it also answers during training."""
        layout, state = self.brain.connectome, self.state
        return {"neurons": int(layout.n), "synapses": int(layout.synapses), "areas": self.regions(),
                "sentences": len(state["sentences"]), "records": self._records, "max_records": RECORDS,
                "words": len(state["spellings"]), "max_words": MAX_VOCABULARY,
                "questions": len(state["conversation"]) + sum(r["asked"] for r in state["training"]),
                "corrections": sum(e["correction"] is not None for e in state["conversation"])
                + sum(r["corrected"] for r in state["training"]),
                "helper_words": len({*state["helper_words"], *ASKING}), "latest": self.latest}

    def recalled(self) -> int | None:
        """The sentence whose record the brain itself read for its latest word; where it gave a name
        for "er" or "sie", the sentence with that word."""
        memory = self.brain.longterm
        return self._sentence_of(int(np.asarray(memory.read_slots).reshape(-1)[0])
                                 if memory.named is None else memory.named)

    def _sentence_of(self, record: int) -> int | None:
        return (self.state["spans"][bisect_right(self._starts, record) - 1][0] if record >= 0
                else None)

    def missing(self, question: list[str], words: list[str]) -> list[str]:
        """The question's words, helper words aside, that these words do not hold. Another form and
        a slip of the pen count as held (``related``), and so do "er" or "und" after a talk."""
        held = {*map(str.lower, words), *self.state["helper_words"], *ASKING}
        held |= FOLLOWING if self.talk else set()
        return [w for w in dict.fromkeys(question) if is_word(w) and w.lower() not in held
                and not any(related(w, h, w.lower() in self._cases) for h in words)]

    def doubt(self, question: list[str], said: list[str | None],
              picture: dict[str, str] | None = None) -> dict | None:
        """Why Lea should ask back instead of answering, or None.

        Her certainty does not tell: she answers about strangers as surely as about people she
        knows. This check runs beside the brain and changes neither its read nor its answer.
        """
        heard = to_rephrase(question)
        if heard is not None:
            return (None if reordered(said, heard) else
                    {"kind": "babble" if said[-1] is None else "jumble", "words": []})
        if picture is not None and said[0] in AS_SAID and said[-1] is not None:
            missing = [part for part in ("form", "material", "act") if part not in picture]
            return {"kind": "unseen", "words": missing} if missing else None
        if picture is not None and said[0] is None and len(picture) == 3:
            return {"kind": "wordless", "words": []}  # all she was asked about stands before her
        if self.found is None:
            return {"kind": "nothing", "words": []}
        if None not in said and self.holds(said) and not self.missing(question, said):
            return None  # several sentences can answer an open question: any of them will do
        sentence = self.state["sentences"][self.found]["words"]
        led = [w for s in (self.through, self.found) for w in self._context(s)]
        led += [] if self.through is None else self.state["sentences"][self.through]["words"]
        words = self.missing(question, [*led, *sentence])
        meant = {w: self.meant(w, [*led, *sentence]) for w in words}
        words = [w for w in words if [w.lower(), meant[w]] not in self.state.get("meant", [])]
        if words and all(meant[w] for w in words) and said[-1] is not None:
            return {"kind": "alike", "words": words, "meant": [self._written(meant[w]) for w in words]}
        if words:
            told = {w.lower() for s in self.state["sentences"] for w in s["words"]}
            strange = [w for w in words if w.lower() not in told]
            return {"kind": "unknown" if strange else "apart", "words": strange or words}
        if said[-1] is None:
            return {"kind": "babble", "words": []}
        # she found a sentence with every word of the question, but said something else
        return None if self.says(said, question, self.found) else {"kind": "slip", "words": []}

    def speaks_against(self, question: list[str], number: int) -> bool:
        """Whether a "nein" may rest on this sentence. It has to hold all of the question but one part, and
        no other sentence of its kind may do so too: that Chicago lies in the USA says nothing about
        Atlanta. Like ``doubt`` this runs beside the brain; it can only keep back what she said."""
        sentence = self.state["sentences"][number]["words"]
        content = [w for w in question if is_word(w) and w.lower() not in GRAMMAR]
        kept = {w.lower() for w in content
                if any(w.lower() == h.lower() or related(w, h, True) for h in sentence)}
        at = [i for i, w in enumerate(question) if w in content and w.lower() not in kept]
        # the first word is the verb, the kind of sentence: "wurde geboren" does not answer "starb"
        if not at or at[0] == 0 or at[-1] - at[0] >= len(at) or abs(len(sentence) - len(question)) > 3:
            return False
        kept &= {w.lower() for w in sentence}
        alike = {tuple(w.lower() for w in s["words"]) for s in self.state["sentences"]
                 if abs(len(s["words"]) - len(sentence)) <= 2 and kept <= {w.lower() for w in s["words"]}}
        return len(alike) == 1

    def says(self, said: list[str | None], question: list[str], number: int) -> bool:
        """Whether she said this sentence, as it was told or with the name the question gives."""
        kept = self.state["sentences"][number]
        full = in_full(kept["words"], kept.get("before", ()), question)
        return same(said, kept["words"]) or full is not None and same(said, full)

    def _context(self, number: int | None) -> list[str]:
        """The words of what was read before a sentence she keeps, where it speaks of somebody named
        there: after "Anna wohnt hier." the sentence "Karl trinkt Tee." says nothing about Anna."""
        sentence = {"words": []} if number is None else self.state["sentences"][number]
        kept = sentence.get("before", ()) if PRONOUNS & {w.lower() for w in sentence["words"]} else ()
        return [w for s in kept for w in s]

    def _named(self, question: list[str], number: int | None) -> list[str] | None:
        """The sentence before this one that holds most of the question's words it lacks."""
        if not self._context(number):
            return None
        sentence = self.state["sentences"][number]
        open_words = {w.lower() for w in self.missing(question, sentence["words"])}
        shares = [(len(open_words & {w.lower() for w in s}), s) for s in sentence.get("before", ())]
        most = max(shares, key=lambda x: x[0], default=(0, None))
        return most[1] if most[0] else None

    def meant(self, word: str, words: list[str]) -> str | None:
        """The one of these words that she uses like this word: she has heard both beside the same
        words, and never in one sentence. That may be a word of the same meaning, or its opposite."""
        memory = self.brain.longterm
        near, likeness = memory.kin(0, self._entry(word)) if memory.stores else ([], [])
        nearest = [e for e, x in zip(near, likeness, strict=True) if x >= memory.MEANT]
        held = {self._entry(w): w.lower() for w in words if is_word(w)}
        return next((held[e] for e in nearest if e in held), None)

    def _entry(self, word: str) -> int:
        """The place of a heard word in the memory's book of words."""
        memory = self.brain.longterm
        return memory.entry(np.asarray(memory.message.code(self._heard(word)))[0])

    def confirm(self, question: list[str], sentence: list[str]) -> None:
        """The sentence was right. A word of the question that it lacks means the same as the word it
        holds instead, or is a helper word."""
        known, same_meaning = self.state["helper_words"], self.state.setdefault("meant", [])
        for word in map(str.lower, self.missing(question, sentence)):
            pair = [word, self.meant(word, sentence)]
            if pair[1] is None:
                if word not in {*known, *ASKING}:
                    known.append(word)
            elif pair not in same_meaning:
                same_meaning.append(pair)

    def set_lesson_rate(self, share: float) -> None:
        """How strongly a lesson changes the synapses, as a share of the library's own rate."""
        rate = share * LESSON_RATE
        if self.brain.learner.config.eta != rate:
            self.brain.retune(learning=replace(self.brain.learner.config, eta=rate,
                                               eta_bias=rate / 10))

    def _remembers(self, word: str) -> bool:
        """Whether the record her brain has just read for the next word holds this one."""
        memory = self.brain.longterm
        record = int(np.asarray(memory.read_slots).reshape(-1)[0])
        return record >= 0 and bool(((np.asarray(memory.stores[0].values[record]) > 0)
                                     == (self._heard(word)[0] > 0)).all())

    def hear_question(self, words: list[str]) -> None:
        """Hear a question to its end, before she speaks. Her brain counts the words of the questions
        it has heard: those of many questions ("was", "du", "mir") say little about the sentence that
        is meant. Her own voice is left out, for its silence before a first word is in every one."""
        self._still_hears = None
        self.brain.reset()
        for word in words:
            for moment in (self._heard(word), *(self._moment("piece " + p) for p in pieces(word))):
                self._act(moment)
        self._act(self._turn())
        self.brain.longterm.counting = True
        self._act(self.silence)
        self.brain.longterm.counting = False

    def teach(self, question: list[str], sentence: list[str], by_heart: bool = True,
              full: list[str] | None = None, sure: float = 0.0) -> list[dict]:
        """She speaks; where her next word is wrong the teacher says the right one and goes on.

        A word is practised only where she remembered it and said another. Where she remembered
        another sentence, a lesson would teach her to say what she does not remember, and that
        spoils how she says what she does. What is not to be known ``by_heart``, a sentence in
        another order, no record holds: there every wrong word is practised. With ``full``, the same
        sentence with a name for its "er", she may say either; her memory decides.

        A word she remembered and says rightly by a hair's breadth is lost again with the next few
        lessons, mostly in one of its parts. Where a part leads by less than ``sure``, it gets one
        lesson more; it does not count as wrong."""
        wrong = []
        self.hear_question(question)
        i = -1
        while (i := i + 1) < len(sentence):
            said, word = self._next_word(question, sentence[:i]), sentence[i]
            if full and full[i] != word and self._remembers(full[i]):
                sentence, full, word = full, None, full[i]
            right = said is not None and said.lower() == word.lower()
            if right:
                if not by_heart or self._lead() >= sure or not self._remembers(word):
                    continue
                self.firmed += 1
            else:
                wrong.append({"at": i, "said": said, "so_far": sentence[:i],
                              "remembered": self._remembers(word)})
                if by_heart and not wrong[-1]["remembered"]:
                    continue
            target = np.eye(CHOICES)[spelling(self._spell(word))].reshape(1, -1)
            for _ in range(1 if right else LESSONS):
                self._listen(question, sentence[:i])
                # targets, not labels: a label is skipped once the best guess is right, sure or not
                self.brain.lesson(self._by_sense(self.silence), targets=target)
                self._still_hears = None  # her synapses have changed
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

    def holds(self, words: list[str], before: Iterable[Iterable[str]] = ()) -> bool:
        """Whether she keeps this sentence, after the ones ``before`` where they are given."""
        before = tuple(before)[-BEFORE:]
        return (self._key(words, before) in self._retold if before
                else tuple(w.lower() for w in words) in self._places)

    def _stands_alone(self, words: list[str]) -> bool:
        """Whether the training taught her this sentence as a fact of its own."""
        number = self._places.get(tuple(w.lower() for w in words))
        return number is not None and self.state["sentences"][number]["source"] == "training"

    def read(self, sentences: list[list[str]], more: bool = False) -> dict:
        """Read a text to Lea, each sentence after the one before; none is kept twice. With ``more``
        the text goes on in the next call, which begins with this one's last sentence.

        Every sentence is kept with the ones before it, for they say who "er" and "sie" are. The same
        sentence after others is therefore kept once more, but for a fact from the training."""
        checked = [self.sentence(words) for words in sentences]
        new = 0
        with self._transaction():
            goes_on = bool(self._text) and self._key(checked[0]) == self._key(self._text[-1])
            text, self._text = self._text[:-1] if goes_on else [], []
            for i, words in enumerate(checked):
                before = text[-BEFORE:]
                if not (self.holds(words, before) or self._stands_alone(words) or goes_on and not i):
                    self.hear_sentence(words, "user", before)
                    new += 1
                text.append(words)
            for before, words in zip(checked, checked[1:] if more else [*checked[1:], None], strict=False):
                self.hear_next(before, words)
        self._text = text[-BEFORE - 1:] if more else []
        return {"read": new, "known": len(checked) - new}

    def ask(self, text: str) -> dict:
        words = tokenize(text)
        if not any(map(is_word, words)) or len(words) > MAX_WORDS:
            raise LeaError(f"Bitte eine Frage mit 1 bis {MAX_WORDS} Wörtern stellen.")
        if is_word(words[-1]):
            words.append(STOP if to_rephrase(words) else "?")
        if to_rephrase(words) is not None and not self.state.get("rephrases"):
            raise LeaError("Sätze umformen lernt nur eine neue Lea, von Anfang an. "
                           "Diese hier würde dabei ihre Antworten verlernen.")
        task = self.task_asked(words)
        if task:
            return self._work_out_asked(words, *task)
        talk = self._last_talk() if to_rephrase(words) is None else []
        with self._transaction(learns=False), self._talking(talk):
            self.hear_question(words)
            clear = self._goes_on(words)
            said = self.answer(words)
            picture = self.pictured() if self.sees and said[0] in {None, *AS_SAID} else None
            doubt = self.doubt(words, said, picture) if clear else {"kind": "lost", "words": []}
            judged = None
            if clear and said[0] not in AS_SAID:
                judged = self.judges(words, said)
            if judged == NO:
                speaks = self.found is not None and self.speaks_against(words, self.found)
                if speaks and doubt and doubt["kind"] in ("apart", "alike"):
                    doubt = None  # that a word of the question is not in the sentence is what she says
                judged = NO if speaks else None
            # in the ring stands the sentence as it was told
            named = self.found is not None and self.says(said, words, self.found)
            told = self.state["sentences"][self.found]["words"] if named else said
            more = (self.go_on(told) if doubt is None and TELL & {w.lower() for w in words}
                    else [])
            entry = {"id": len(self.state["conversation"]) + 1, "question": words, "said": said,
                     "answer": written(said), "more": [written(x) for x in more],
                     "recalled": None if self.found is None else
                     self.state["sentences"][self.found]["words"],
                     "through": None if self.through is None else
                     self.state["sentences"][self.through]["words"],
                     "found": self.found,
                     "judged": None if doubt else judged,  # "ja" or "nein", where she says so
                     # what stood before her when she said what she has lived, or found no word for it
                     "picture": picture if said[0] or doubt and doubt["kind"] == "wordless" else None,
                     "named": self._named(words, self.found),  # who "er" or "sie" is
                     "doubt": doubt,
                     "talk": self.talk,  # what she heard it after, and the question that was
                     "after": self.state["conversation"][-1]["question"] if self.talk else None,
                     # the order of reading and asking, so that a larger brain can relive this life
                     "sentences_before": len(self.state["sentences"]),
                     "reward": None, "correction": None}
            self.state["conversation"].append(entry)
        return entry

    def _work_out_asked(self, question: list[str], a: int, sign: str, b: int) -> dict:
        """A sum or difference is worked out on a sheet; the entry holds every step as she said it."""
        with self._transaction(learns=False):
            number, steps = self.work_out(a, sign, b)
            outcome = number.split() if number == IMPOSSIBLE else ["ist", number]
            said = [str(a), sign, str(b), *outcome, STOP]
            entry = {"id": len(self.state["conversation"]) + 1, "question": question, "said": said,
                     "answer": written(said), "more": [], "recalled": None, "found": None,
                     "sheet": [written(step) for step in steps],
                     "doubt": None if number else {"kind": "stuck", "words": []},
                     "sentences_before": len(self.state["sentences"]), "reward": None, "correction": None}
            self.state["conversation"].append(entry)
        return entry

    # --- feedback ---------------------------------------------------------------------------

    def _latest(self, entry_id: int) -> dict:
        conversation = self.state["conversation"]
        if not conversation or conversation[-1]["id"] != entry_id:
            raise LeaError("Rückmeldung geht nur zur letzten Frage. Stell sie einfach noch einmal.")
        if conversation[-1].get("sheet"):
            raise LeaError("Beim Rechnen hilft nur Üben: Trainiere das Gebiet Rechnen.")
        return conversation[-1]

    def reward(self, entry_id: int) -> dict:
        """Praise for a whole sentence. She says it once more, and each word she says as before is
        rewarded as the actual outcome of that action."""
        with self._transaction(), self._talking(self._latest(entry_id).get("talk", [])):
            entry = self._latest(entry_id)
            if entry["reward"] or entry["correction"]:
                raise LeaError("Dazu hast du schon etwas gesagt. Stell die Frage noch einmal.")
            if entry["said"][-1] is None:
                raise LeaError("Gebrabbel kann man nicht loben.")
            question, said = entry["question"], entry["said"]
            for i, word in enumerate(said):
                self._listen(question, said[:i])
                choice = np.asarray(self._act(self.silence, greedy=False,
                                              temperature=TEMPERATURE)).reshape(-1)
                if np.array_equal(choice, spelling(self._spell(word))):
                    self.brain.learn([1.0], [True], self._by_sense(self.silence))
                    self._still_hears = None
            entry["reward"] = 1
            if to_rephrase(question) is None and not entry.get("judged"):
                self.confirm(question, [*(entry.get("through") or []), *(entry["recalled"] or []),
                                        *self._context(entry.get("found"))])
        return entry

    def correct(self, entry_id: int, text: str) -> dict:
        """The right sentence for the latest question. A new one is told to her first; then she
        practises saying it, unless the question leads her to another sentence. "Ja" or "Nein" before
        it is what she is to say after it; alone it goes with the sentence she found."""
        tokens, judged = tokenize(text), None
        if tokens and tokens[0].lower() in (YES, NO) and self.state.get("judges"):
            judged, tokens = tokens[0].lower(), tokens[1:]
            while tokens and not is_word(tokens[0]):
                tokens = tokens[1:]
            tokens = tokens or list(self._latest(entry_id)["recalled"] or [])
        words = self.sentence(tokens)
        with self._transaction(), self._talking(self._latest(entry_id).get("talk", [])):
            entry = self._latest(entry_id)
            question = entry["question"]
            rephrased = to_rephrase(question) is not None  # practised only: no record is to hold it
            full = None
            if entry["found"] is not None and not self.holds(words):
                kept = self.state["sentences"][entry["found"]]
                full = in_full(kept["words"], kept.get("before", ()), question)
                if full is not None and same(full, words):
                    words = list(kept["words"])  # with a name for "er" it is still the sentence told
                else:
                    full = None
            told = not rephrased and (entry["recalled"] is None or not same(entry["recalled"], words))
            if told:
                if not self.holds(words):
                    self.hear_sentence(words, "user")
                self.hear_next(words, None)
            rounds = 0
            while True:
                said = self.answer(question)
                found = rephrased or (self.found is not None and same(
                    self.state["sentences"][self.found]["words"], words))
                learned = same(said, words) or full is not None and same(said, full)
                if learned or not found or rounds == ROUNDS:
                    break
                self.teach(question, words, by_heart=not rephrased, full=full)
                rounds += 1
            if judged and found:
                for _ in range(ROUNDS):
                    if self.practise_judging(question, full or words, judged):
                        break
                learned = learned and self.judges(question, full or words) == judged
            if found and not told and not rephrased and not judged:
                self.confirm(question, [*self._context(self.found), *words])  # she had the right one
            entry["correction"] = {"sentence": (judged.capitalize() + ". " if judged else "")
                                   + written(full or words), "told": told, "found": found,
                                   "practice": rounds, "learned": learned}
        return entry

    def status(self) -> dict:
        with self.lock:
            conversation = self.state["conversation"]
            own = [x["words"] for x in self.state["sentences"] if x["source"] == "user"]
            return {"born": self.state["born"], "brain": self.vitals(), "questions": len(conversation),
                    "sees": self.sees, "lived": self.world["trials"] if self.sees else 0,
                    "corrections": sum(e["correction"] is not None for e in conversation),
                    "words": len(self.state["spellings"]), "sentence_count": len(own),
                    "trained_count": len(self.state["sentences"]) - len(own),
                    "trained_questions": sum(r["asked"] for r in self.state["training"]),
                    "trained_corrections": sum(r["corrected"] for r in self.state["training"]),
                    "sentences": [written(words) for words in own[-200:]],
                    "conversation": conversation[-100:]}
