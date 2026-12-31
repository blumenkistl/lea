"""The life of the play world's brain behind the page: it practises, is shown things, is asked in words.

It is the brain of stage 2 (``Listener``) with the outcomes that have names of their own. The words it
hears are fifteen tokens; ``understood`` only turns German forms of them ("Glaskugel", "fällt") into
those tokens. What a word means, and what comes of an act, is the brain's own answer.
"""

from __future__ import annotations

import json
import os
import re
import sys
import threading
import warnings
from datetime import datetime
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).resolve().parents[1]))

from brain import Listener, cd
from words import Lexicon
from world import ACTS, COLOURS, FORMS, MATERIALS, NAMED, Pair, Trial, label, observe, split, trial

from seeing import question as asked_of

GERMAN = {
    "ball": "Kugel", "egg": "Ei", "roller": "Walze", "block": "Klotz", "plate": "Teller",
    "stick": "Stab", "glass": "Glas", "china": "Porzellan", "rubber": "Gummi", "cork": "Kork",
    "wood": "Holz", "metal": "Metall", "push": "anstoßen", "drop": "fallen lassen",
    "water": "ins Wasser legen", "red": "rot", "yellow": "gelb", "green": "grün", "blue": "blau",
    "white": "weiß", "rolls": "rollt weg", "slides": "rutscht ein Stück", "breaks": "zerbricht",
    "bounces": "springt hoch", "lies": "bleibt liegen", "floats": "schwimmt", "sinks": "geht unter"}
STUFF = {"glass": r"glas|gläsern\w*", "china": "porzellan", "rubber": "gummi", "cork": "kork",
         "wood": r"holz|hölzern\w*", "metal": r"metallen\w*|metall"}
THING = {"ball": "kugeln?", "egg": "ei(?:er|es|s)?", "roller": "walzen?",
         "block": "klotz(?:es)?|klötze", "plate": "tellern?|tellers", "stick": "stab(?:es|s)?|stäbe"}
DONE = {"push": r"\w*(?:stoß|stoss|stöß|stöss|schieb|schub)\w*", "drop": r"\w*(?:fall|fäll|fiel)\w*",
        "water": r"\w*wasser\w*"}
THE = {"ball": "die Kugel", "egg": "das Ei", "roller": "die Walze", "block": "der Klotz",
       "plate": "der Teller", "stick": "der Stab"}
NAMES = 600  # so many things and acts are named, one of each beside an experience
SETTINGS = {"learning_surprise": False}  # as in the study


class PlayError(ValueError):
    """A request that cannot be carried out. The message is shown to the user, hence German."""


def understood(text: str) -> dict[str, set[str]]:
    """The words of the play world that are said in a German question."""
    said: dict[str, set[str]] = {"form": set(), "material": set(), "act": set()}
    for token in re.findall(r"[a-zäöüß]+", text.lower()):
        for stuff, pattern in STUFF.items():
            if found := re.match(pattern, token):  # "Glas", "aus Glas" and "Glaskugel"
                rest = token[found.end():]
                if not rest or any(re.fullmatch(p, rest) for p in THING.values()):
                    said["material"].add(stuff)
                    token = rest
                    break
        said["form"] |= {thing for thing, p in THING.items() if re.fullmatch(p, token)}
        said["act"] |= {act for act, p in DONE.items() if re.fullmatch(p, token)}
    return said


class Play:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.lock = threading.RLock()
        self.stop_requested = threading.Event()
        self.thread: threading.Thread | None = None
        self.progress: dict | None = None
        self.problem: str | None = None
        directory.mkdir(parents=True, exist_ok=True)
        if (directory / "life.json").exists():
            self._load()
        else:
            self._be_born(0)

    # --- its life ------------------------------------------------------------------------------

    def _be_born(self, seed: int) -> None:
        self.state = {"seed": seed, "born": datetime.now().strftime("%Y-%m-%d %H:%M"), "version": 0,
                      "brain_file": None, "trials": 0, "named": 0, "lived": {}, "exams": []}
        self._grow_up()
        self._save()

    def _grow_up(self) -> None:
        self.listener = Listener(len(NAMED), self.state["seed"], Lexicon(self.state["seed"]),
                                 **SETTINGS)
        self.held = split(np.random.default_rng([self.state["seed"], 1]))[1]

    def _load(self) -> None:
        self.state = json.loads((self.directory / "life.json").read_text(encoding="utf-8"))
        self._grow_up()
        self.listener.brain = cd.Brain.load(self.directory / self.state["brain_file"], backend="cpu")

    def _save(self) -> None:
        """The brain under a new name first, so that a crash leaves one whole life."""
        old = self.state["brain_file"]
        self.state["version"] += 1
        self.state["brain_file"] = f"brain-{self.state['version']}.npz"
        self.listener.brain.save(self.directory / self.state["brain_file"])
        temporary = self.directory / "life.json.tmp"
        temporary.write_text(json.dumps(self.state), encoding="utf-8")
        os.replace(temporary, self.directory / "life.json")
        if old:
            (self.directory / old).unlink(missing_ok=True)

    def _times(self, pair: Pair) -> int:
        return self.state["lived"].get(" ".join(pair), 0)

    def _live(self, t: Trial) -> None:
        with warnings.catch_warnings():  # a lesson that used all its steps is still a lesson
            warnings.simplefilter("ignore", RuntimeWarning)
            self.listener.live(t, label(t, NAMED), None)
        self.state["lived"][" ".join(t.pair)] = self._times(t.pair) + 1
        self.state["trials"] += 1

    # --- practice ------------------------------------------------------------------------------

    @property
    def running(self) -> bool:
        return self.thread is not None and self.thread.is_alive()

    def _idle(self) -> None:
        if self.running:
            raise PlayError("Das Brain übt gerade. Warte kurz oder halte das Üben an.")

    def practise(self, trials: int) -> dict:
        if not isinstance(trials, int) or isinstance(trials, bool) or not 1 <= trials <= 10_000:
            raise PlayError("Bitte eine Zahl zwischen 1 und 10.000 angeben.")
        with self.lock:
            self._idle()
            self.stop_requested.clear()
            self.problem = None
            self.progress = {"done": 0, "total": trials}
            self.thread = threading.Thread(target=self._practise, args=(trials,), daemon=True)
            self.thread.start()
        return self.status()

    def stop(self) -> dict:
        self.stop_requested.set()
        return self.status()

    def _practise(self, trials: int) -> None:
        """What a pair of ``held`` leads to is never shown here: the exam asks for it."""
        rng = np.random.default_rng([self.state["seed"], 3, self.state["trials"]])
        lived = split(np.random.default_rng([self.state["seed"], 1]))[0]
        things = [(f, m) for f in FORMS for m in MATERIALS]
        try:
            for i in range(trials):
                if self.stop_requested.is_set():
                    break
                with self.lock:
                    self._live(trial(rng, lived[int(rng.integers(len(lived)))]))
                    if self.state["named"] < NAMES:
                        shown = trial(rng, (*things[int(rng.integers(len(things)))],
                                            str(rng.choice(ACTS))))
                        words = self.listener.lexicon
                        self.listener.name(shown, words.thing([shown]), act=False)
                        self.listener.name(shown, words.act([shown]), act=True)
                        self.state["named"] += 1
                    self.progress = {"done": i + 1, "total": trials}
            with self.lock:
                self._exam()
                self._save()
        except Exception as error:  # noqa: BLE001  (the page says what happened)
            with self.lock:
                self._load()
            self.problem = f"Das Üben ist abgebrochen, es gilt der Stand davor: {error}"
        finally:
            self.progress = None

    def _exam(self) -> None:
        """Pairs it never lived, four times each in other colours and sizes; it learns nothing."""
        never = [p for p in self.held if not self._times(p)]
        exam = {"trials": self.state["trials"], "pairs": len(never)}
        if never:
            rng = np.random.default_rng([self.state["seed"], 4])
            asked = [trial(rng, p) for p in never * 4]
            right = [label(t, NAMED) for t in asked]
            for name, sight in (("seen", True), ("words", False)):
                exam[name] = round(float(np.mean(self.listener.predict(asked, sight) == right)), 3)
        self.state["exams"] = [*self.state["exams"][-19:], exam]

    # --- the page ------------------------------------------------------------------------------

    def _trial(self, d: dict) -> Trial:
        t = Trial(d["form"], d["material"], d["act"], d["colour"], float(d["size"]))
        if (t.form not in FORMS or t.material not in MATERIALS or t.act not in ACTS
                or t.colour not in COLOURS or not 0.1 <= t.size <= 0.9):
            raise PlayError("Das gibt es in der Spielwelt nicht.")
        return t

    def _expects(self, t: Trial, sight: bool) -> list[dict]:
        shares = self.listener.shares(t, sight)
        return [{"outcome": NAMED[i], "share": round(float(shares[i]), 3)}
                for i in np.argsort(-shares, kind="stable")]

    def expect(self, d: dict) -> dict:
        """What it says will come of the act with the thing it sees; it learns nothing."""
        t = self._trial(d)
        with self.lock:
            self._idle()
            return {"expects": self._expects(t, True), "times": self._times(t.pair)}

    def do(self, d: dict) -> dict:
        """What it expected, and what comes; the brain lives it and learns from it."""
        t = self._trial(d)
        with self.lock:
            self._idle()
            out = {"expects": self._expects(t, True), "times": self._times(t.pair),
                   "came": NAMED[label(t, NAMED)]}
            try:
                self._live(t)
                self._save()
            except Exception:
                self._load()
                raise
            return {**out, "status": self.status()}

    def ask(self, text: str, before: str = "") -> dict:
        """The brain hears the words alone; what they bring back, and what it says will come. Where
        one is missing, the page asks for it (``asks``), and the answer comes with the question
        ``before`` it. This asking back is the program's, not the brain's."""
        said = understood(text)
        if not any(said.values()):
            raise PlayError("Davon kenne ich kein Wort. Zum Beispiel: „Was passiert, wenn eine "
                            "Glaskugel herunterfällt?“")
        for part, words in understood(before).items():
            said[part] = said[part] or words
        for part, name in (("form", "ein Ding"), ("material", "ein Material"),
                           ("act", "eine Handlung")):
            if len(said[part]) > 1:
                raise PlayError(f"Bitte nur {name} auf einmal nennen.")
        thing = THE[next(iter(said["form"]))] if said["form"] else "das Ding"
        for part, question, options in (("form", "Welches Ding meinst du?", FORMS),
                                        ("material", f"Woraus ist {thing}?", MATERIALS),
                                        ("act", f"Und {thing}: Was macht man damit?", ACTS)):
            if not said[part]:
                return {"asks": question, "options": [GERMAN[name] for name in options]}
        t = Trial(*(next(iter(said[part])) for part in ("form", "material", "act")), "red", 0.5)
        with self.lock:
            self._idle()
            return {"heard": list(t.pair), "recalls": self._recalls(t),
                    "expects": self._expects(t, False), "times": self._times(t.pair)}

    def _recalls(self, t: Trial) -> dict:
        """What the words bring back, each under the name of the look it is most like."""
        back = self.listener.brain.complete({"words": self.listener.lexicon.whole([t])})
        looks = {"form": ("shape", FORMS), "material": ("material", MATERIALS)}
        out: dict[str, str | None] = {}
        for part, (field, names) in looks.items():
            row = back["eyes"][field][0]
            alike = [float(row @ observe([Trial(**{**vars(t), part: n})])["eyes"][field][0])
                     for n in names]
            out[part] = list(names)[int(np.argmax(alike))] if row.any() else None
        out["act"] = ACTS[int(np.argmax(back["act"][0]))] if back["act"][0].any() else None
        return out

    def reset(self) -> dict:
        with self.lock:
            self._idle()
            old = self.state
            self._be_born(old["seed"])
            if old["brain_file"] != self.state["brain_file"]:
                (self.directory / old["brain_file"]).unlink(missing_ok=True)
            self.problem = None
        return self.status()

    def status(self) -> dict:
        return self._status(self.state["born"], self.listener.brain)

    def _status(self, born: str, brain) -> dict:
        lived = set(self.state["lived"].copy())
        return {"running": self.running and self.progress is not None, "progress": self.progress,
                "problem": self.problem, "born": born, "trials": self.state["trials"],
                "named": self.state["named"], "names": NAMES, "exams": self.state["exams"],
                "never": [list(p) for p in self.held if " ".join(p) not in lived],
                "neurons": brain.connectome.n, "german": GERMAN,
                "forms": list(FORMS), "materials": list(MATERIALS), "acts": list(ACTS),
                "colours": list(COLOURS)}


class Shared(Play):
    """The same page where Lea herself has eyes: one brain, her life, her memory and her words."""

    def __init__(self, lea) -> None:
        self.lea, self.lock = lea, lea.lock
        self.stop_requested = threading.Event()
        self.thread, self.progress, self.problem = None, None, None

    @property
    def held(self) -> list[Pair]:
        return self.lea.held_pairs

    @property
    def state(self) -> dict:
        return self.lea.world

    def _idle(self) -> None:
        super()._idle()
        self.lea._not_training()

    def practise(self, trials: int) -> dict:
        if not isinstance(trials, int) or isinstance(trials, bool) or not 1 <= trials <= 10_000:
            raise PlayError("Bitte eine Zahl zwischen 1 und 10.000 angeben.")
        with self.lock:
            self._idle()
            self.lea.back_up()
            self.lea.training = True
        self.stop_requested.clear()
        self.problem, self.progress = None, {"done": 0, "total": trials}
        self.thread = threading.Thread(target=self._practise, args=(trials,), daemon=True)
        self.thread.start()
        return self.status()

    def _practise(self, trials: int) -> None:
        lea = self.lea
        rng = np.random.default_rng([lea.state["seed"], 7, lea.world["trials"]])
        try:
            for i in range(trials):
                if self.stop_requested.is_set():
                    break
                with self.lock:
                    lea.play(rng)
                self.progress = {"done": i + 1, "total": trials}
            with self.lock:
                lea.save()
            self._exam()
            with self.lock:
                lea.save()
        except Exception as error:  # noqa: BLE001  (the page says what happened)
            with self.lock:
                lea._load()
            self.problem = f"Das Üben ist abgebrochen, es gilt der Stand davor: {error}"
        finally:
            self.progress = None
            lea.training = False

    def _exam(self) -> None:
        world = self.lea.world
        found = self.lea.twin().world_exam(world["trials"])
        exam = {"trials": world["trials"], "pairs": len(self.lea.never_lived())}
        if found:
            exam |= {"seen": found["lived_seen"], "words": found["lived"]}
        world["exams"] = [*world["exams"][-19:], exam]

    def _expects(self, t: Trial, sight: bool) -> list[dict]:
        if sight:
            return self.lea.expects(t)
        self.lea._next_word(asked_of(t, 0), [])  # she hears a whole question, word for word
        return self.lea.weighs()

    def _recalls(self, t: Trial) -> dict:
        self.lea._next_word(asked_of(t, 0), [])
        return {"form": None, "material": None, "act": None} | self.lea.pictured()

    def _live(self, t: Trial) -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            self.lea.live(t)

    def _save(self) -> None:
        self.lea.save()

    def _load(self) -> None:
        self.lea._load()

    def reset(self) -> dict:
        raise PlayError("Hier spielt Lea selbst. Zurücksetzen geht auf der Seite „Training“.")

    def status(self) -> dict:
        return {**self._status(self.lea.state["born"], self.lea.brain), "shared": True,
                "running": self.running}


class World:
    """What the page's play world runs on: Lea where she has eyes, else the small brain beside her."""

    def __init__(self, lea, directory: Path) -> None:
        self.lea, self.directory = lea, directory
        self.apart: Play | None = None
        self.shared = Shared(lea)

    def __getattr__(self, name: str):
        if self.lea.sees:
            return getattr(self.shared, name)
        if self.apart is None:
            self.apart = Play(self.directory)
        return getattr(self.apart, name)
