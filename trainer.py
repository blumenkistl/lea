"""The automatic teacher: reads to Lea, asks, praises right answers and corrects wrong ones.

It does what a person does on the page and never hands Lea an answer or a record before she has
answered. Exams run on a private copy, without feedback, on held-out words.
"""

from __future__ import annotations

import threading
import time

import numpy as np

from curriculum import Fact, facts
from lea import SILENCE, Lea, LeaError

PEOPLE = 3  # per round, two facts each
REVIEW = 6  # questions per round about earlier facts, mistakes first
EXAM_EVERY = 120  # questions between two exams
EXAM_PEOPLE = 20  # per exam, two facts each, asked in both kinds of wording
PASSED = 0.95  # training ends when two exams in a row reach this in both wordings
PRACTICE = 2  # lessons per mistake; the question returns later instead


class Trainer:
    def __init__(self, lea: Lea, praise: bool = True) -> None:
        self.lea, self.praise = lea, praise  # praise made no measurable difference so far
        self.stop_requested = threading.Event()
        self.thread: threading.Thread | None = None
        self.problem: str | None = None

    # --- one training ---------------------------------------------------------------------------

    def exam(self, number: int) -> dict:
        """Share of right answers on new facts about held-out people and words."""
        twin, rng = self.lea.twin(), np.random.default_rng([self.lea.state["seed"], 1, number])
        told = facts(rng, EXAM_PEOPLE, exam=True)
        for fact in told:
            twin.hear_sentence(*fact.sentence(rng), "exam")
        right = {new: np.mean([twin.answer(f.question(rng, new), greedy=True) == f.value
                               for f in told]) for new in (False, True)}
        return {"known_wording": round(float(right[False]), 3),
                "new_wording": round(float(right[True]), 3)}

    def _ask(self, fact: Fact, rng: np.random.Generator, run: dict) -> bool:
        question = fact.question(rng)
        said = self.lea.answer(question)
        right = said == fact.value
        run["asked"] += 1
        if right:
            self.lea.confirm(self.lea.uncovered(question))
            if self.praise:
                self.lea.brain.learn([1.0], [True], SILENCE)
        else:
            run["corrected"] += 1
            run["mistakes"] = [*run["mistakes"][-19:],
                               {"question": question, "said": said, "right": fact.value}]
            self.lea.practice(question, fact.value, PRACTICE)
        return right

    def run(self, questions: int) -> None:
        lea = self.lea
        number = len(lea.state["training"])
        rng = np.random.default_rng([lea.state["seed"], 0, number])
        run = {"started": time.strftime("%Y-%m-%d %H:%M"), "goal": questions, "asked": 0,
               "corrected": 0, "mistakes": [], "ended": None,
               "exams": [{"asked": 0, **self.exam(100 * number)}]}
        lea.state["training"].append(run)
        lea.state["pending"] = None
        known: dict[tuple[str, str], Fact] = {}
        missed: list[tuple[str, str]] = []
        while run["ended"] is None:
            with lea.lock:
                new = facts(rng, PEOPLE, exam=False)
                for fact in new:
                    lea.hear_sentence(*fact.sentence(rng), "training")
                old = [k for k in known if k not in missed]
                extra = max(0, min(REVIEW - len(missed[:REVIEW]), len(old)))
                review = missed[:REVIEW] + [old[int(i)] for i in
                                            rng.choice(len(old), extra, replace=False)]
                known.update({(f.person, f.verb): f for f in new})
                missed = missed[REVIEW:]
                asked = dict.fromkeys([(f.person, f.verb) for f in new] + review)
                order = list(asked)
                for i in rng.permutation(len(order)):
                    key = order[int(i)]
                    if not self._ask(known[key], rng, run) and key not in missed:
                        missed.append(key)
            stopped = self.stop_requested.is_set()
            done = run["asked"] >= questions
            if stopped or done or run["asked"] >= run["exams"][-1]["asked"] + EXAM_EVERY:
                lea.save()
                run["exams"].append({"asked": run["asked"],
                                     **self.exam(100 * number + len(run["exams"]))})
                passed = [min(e["known_wording"], e["new_wording"]) >= PASSED
                          for e in run["exams"][-2:]]
                run["ended"] = ("stopped" if stopped else "passed" if all(passed)
                                else "done" if done else None)
        lea.save()

    # --- for the page ---------------------------------------------------------------------------

    def start(self, questions: int) -> dict:
        if type(questions) is not int or not 1 <= questions <= 5000:
            raise LeaError("Bitte 1 bis 5000 Fragen wählen.")
        with self.lea.lock:
            self.lea._not_training()
            self.lea.back_up()
            self.lea.training = True
        self.stop_requested.clear()
        self.problem = None
        self.thread = threading.Thread(target=self._work, args=(questions,), daemon=True)
        self.thread.start()
        return self.status()

    def _work(self, questions: int) -> None:
        try:
            self.run(questions)
        except Exception as error:  # the page must learn of it; the last saved life goes on
            with self.lea.lock:
                self.lea._load()
            self.problem = f"Das Training ist abgebrochen: {error}"
        finally:
            self.lea.training = False

    def stop(self) -> dict:
        self.stop_requested.set()
        return self.status()

    def status(self) -> dict:
        runs = self.lea.state["training"]
        return {"running": self.lea.training, "stopping": self.stop_requested.is_set(),
                "problem": self.problem, "run": runs[-1] if runs else None, "runs": len(runs),
                "can_undo": (self.lea.directory / "before-training").exists()}
