"""Amounts on the page "Spielwelt": a small brain of its own learns to add by looking at dots.

Unchanged Cadence, no records of sentences, apart from Lea: her eyes see no amounts, and a living brain
cannot be given another sense yet. Two fields show 0 to 9 dots, at other places every time; it says how many
there are together, 0 to 18, and then hears the right number as a lesson. ``HELD`` pairs never come in
practice, and the exam asks for them: what it gets right there it has not learned by heart. The study
with its controls is ``pilots/step7_amounts.py``; size, rate and number of sums come from it.
"""

from __future__ import annotations

import json
import os
import threading
import warnings
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import numpy as np
from brain import cd
from play import PlayError

PLACES, MOST = 12, 9  # of a field, and dots in it
RESULTS = 2 * MOST + 1
NEURONS, RATE = 256, 0.001
SUMS = 200_000  # a whole practice
GENTLER = ((100_000, 1.0), (150_000, 1 / 3), (float("inf"), 0.1))  # up to so many sums, this share of RATE
EXAM_EVERY = 25_000
LOOKS = 3  # at each pair in an exam, the dots at other places


def split() -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """The pairs of practice and those it never meets, in neither order; every result still comes."""
    rng = np.random.default_rng(2027)
    unordered = [(a, b) for a in range(MOST + 1) for b in range(a, MOST + 1)]
    left, held = {s: sum(a + b == s for a, b in unordered) for s in range(RESULTS)}, set()
    for i in rng.permutation(len(unordered)):
        a, b = unordered[int(i)]
        if left[a + b] > 1 and len(held) < 20:
            left[a + b] -= 1
            held |= {(a, b), (b, a)}
    return [(a, b) for a in range(MOST + 1) for b in range(MOST + 1) if (a, b) not in held], sorted(held)


PRACTISED, HELD = split()


def dots(pairs: list[tuple[int, int]], rng: np.random.Generator) -> np.ndarray:
    """Both fields of every pair, 1 where a dot is."""
    x = np.zeros((len(pairs), 2 * PLACES))
    for row, pair in zip(x, pairs, strict=True):
        for side, n in enumerate(pair):
            row[side * PLACES + rng.choice(PLACES, n, replace=False)] = 1.0
    return x


class Amounts:
    def __init__(self, directory: Path) -> None:
        self.directory, self.lock = directory, threading.RLock()
        self.stop_requested = threading.Event()
        self.thread: threading.Thread | None = None
        self.progress: dict | None = None
        self.problem: str | None = None
        self.looks = np.random.default_rng()  # where the dots of a question lie
        if (directory / "life.json").exists():
            self._load()
        else:
            directory.mkdir(parents=True, exist_ok=True)
            self._be_born()

    def _be_born(self) -> None:
        self.state = {"seed": 0, "born": datetime.now().strftime("%Y-%m-%d %H:%M"), "version": 0,
                      "brain_file": None, "sums": 0, "exams": []}
        self.brain = cd.Brain.compose(inputs=2 * PLACES, actions=RESULTS, modules=(NEURONS,), seed=0,
                                      backend="cpu")
        self._save()

    def _load(self) -> None:
        self.state = json.loads((self.directory / "life.json").read_text(encoding="utf-8"))
        self.brain = cd.Brain.load(self.directory / self.state["brain_file"], backend="cpu")

    def _save(self) -> None:
        """The brain under a new name first, so that a crash leaves one whole life."""
        old = self.state["brain_file"]
        self.state["version"] += 1
        self.state["brain_file"] = f"brain-{self.state['version']}.npz"
        self.brain.save(self.directory / self.state["brain_file"])
        temporary = self.directory / "life.json.tmp"
        temporary.write_text(json.dumps(self.state), encoding="utf-8")
        os.replace(temporary, self.directory / "life.json")
        if old:
            (self.directory / old).unlink(missing_ok=True)

    # --- practice ------------------------------------------------------------------------------

    @property
    def running(self) -> bool:
        return self.thread is not None and self.thread.is_alive()

    def _idle(self) -> None:
        if self.running:
            raise PlayError("Das Zahlen-Brain übt gerade. Warte kurz oder halte das Üben an.")

    def practise(self, sums: int) -> dict:
        if type(sums) is not int or not 1 <= sums <= SUMS:
            raise PlayError("Bitte eine Zahl zwischen 1 und 200.000 angeben.")
        with self.lock:
            self._idle()
            self.stop_requested.clear()
            self.problem, self.progress = None, {"done": 0, "total": sums}
            self.thread = threading.Thread(target=self._practise, args=(sums,), daemon=True)
            self.thread.start()
        return self.status()

    def stop(self) -> dict:
        self.stop_requested.set()
        return self.status()

    def _set_rate(self) -> None:
        """The more it has practised, the gentler the lessons: else the last ones undo earlier ones."""
        eta = RATE * next(share for below, share in GENTLER if self.state["sums"] < below)
        config = self.brain.learner.config
        if config.eta != eta:
            self.brain.retune(learning=replace(config, eta=eta, eta_bias=eta / 10))

    def _practise(self, sums: int) -> None:
        rng = np.random.default_rng([self.state["seed"], 1, self.state["sums"]])
        try:
            with warnings.catch_warnings():  # a lesson that used all its steps is still a lesson
                warnings.simplefilter("ignore", RuntimeWarning)
                for done in range(1, sums + 1):
                    if self.stop_requested.is_set():
                        break
                    pair = PRACTISED[int(rng.integers(len(PRACTISED)))]
                    self._set_rate()
                    self.brain.reset()
                    self.brain.lesson(dots([pair], rng), [sum(pair)])
                    self.state["sums"] += 1
                    self.progress = {"done": done, "total": sums}
                    if done % EXAM_EVERY == 0 and done < sums:
                        self._exam()
                        self._save()
            self._exam()
            self._save()
        except Exception as error:  # noqa: BLE001  (the page says what happened)
            self._load()
            self.problem = f"Das Üben ist abgebrochen, es gilt der Stand davor: {error}"
        finally:
            self.progress = None

    def _says(self, seen: np.ndarray) -> np.ndarray:
        """Free answers of a brain at rest, which learns nothing from them."""
        return np.asarray(self.brain.predict(seen)).reshape(-1)

    def _exam(self) -> None:
        rng = np.random.default_rng([self.state["seed"], 2])
        exam = {"sums": self.state["sums"]}
        for name, pairs in (("practised", PRACTISED * LOOKS), ("never", HELD * LOOKS)):
            away = np.abs(self._says(dots(pairs, rng)) - [a + b for a, b in pairs])
            exam[name] = round(float(np.mean(away == 0)), 3)
            exam[f"{name}_near"] = round(float(np.mean(away <= 1)), 3)
        self.state["exams"] = [*self.state["exams"][-19:], exam]

    # --- the page ------------------------------------------------------------------------------

    def ask(self, a: int, b: int) -> dict:
        """What it says to so many dots, where they lay, and whether it ever practised this pair."""
        if any(type(n) is not int or not 0 <= n <= MOST for n in (a, b)):
            raise PlayError("Bitte zwei Mengen von 0 bis 9 wählen.")
        with self.lock:
            self._idle()
            seen = dots([(a, b)], self.looks)
            said = int(self._says(seen)[0])
        return {"said": said, "right": a + b, "practised": (a, b) not in HELD,
                "dots": [np.flatnonzero(side).tolist() for side in seen[0].reshape(2, PLACES)]}

    def reset(self) -> dict:
        with self.lock:
            self._idle()
            old = self.state["brain_file"]
            self._be_born()
            if old != self.state["brain_file"]:
                (self.directory / old).unlink(missing_ok=True)
            self.problem = None
        return self.status()

    def status(self) -> dict:
        running = self.running
        return {"running": running, "progress": self.progress if running else None,
                "problem": self.problem, "born": self.state["born"], "sums": self.state["sums"],
                "whole": SUMS, "exams": list(self.state["exams"]), "never": [list(p) for p in HELD],
                "neurons": int(self.brain.connectome.n), "places": PLACES, "most": MOST}
