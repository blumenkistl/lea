"""The automatic teacher: reads to Lea, asks, and corrects every word she says wrong.

It does what a person does on the page and never hands Lea an answer or a record before she has
answered. Exams run on a private copy, without feedback, on held-out words.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict

import numpy as np

from curriculum import CATEGORIES, SIZES, TITLES, Fact, choose, examined, pick, rings, taught
from examining import examine
from growing import SIZES as REGION_SIZES
from judging import Asked, ask, parts
from lea import SURE, Lea, LeaError, in_full, written
from reckoning import NAME as RECKONING
from reckoning import draw_tasks
from rephrasing import Pair, pairs

NEW = 6  # facts read per round
REVIEW = 6  # questions per round about earlier facts, slips of the tongue first
EXAM_EVERY = 120  # questions between two exams
EXAM_FACTS = 60  # per exam, asked in both kinds of wording
REPHRASED = 12  # sentences said in another order per round, beside the questions
REPHRASED_EXAM = 30  # such sentences per exam, never practised
REPHRASED_PASSED = 0.8  # and the share of them she must get right, where she practises that
PLAYED = 5  # experiences in the play world beside each question, where she has eyes
PLAYED_PASSED = 0.7  # and the share of questions about what she never lived that she must get right
JUDGED = 8  # questions to be answered with yes or no per round, where she can judge
JUDGED_EXAM = 20  # such facts per exam, each asked with its own value and with another's
JUDGED_PASSED = 0.9
RECKONED_EXAM = 24  # sums and differences per exam, always new ones, where she learns to work them out
RECKONED_PASSED = 0.9
PASSED = 0.95  # training ends when two exams in a row reach this in both wordings
# the better the last exam, the gentler the lessons, so that new words do not push out old ones
GENTLER = ((0.8, 1.0), (0.9, 0.5), (1.01, 0.25))

COUNTS = {name: {"title": TITLES[name], **{size: len(choose([name], size)) for size in SIZES}}
          for name in CATEGORIES}



def gentler(share: float) -> float:
    return next(rate for below, rate in GENTLER if share < below)


class Stopped(Exception):
    """An exam given up, as the training is to stop."""


class Trainer:
    def __init__(self, lea: Lea) -> None:
        self.lea = lea
        self.progress: dict | None = None
        self.examined = examined(list(CATEGORIES))
        self.stop_requested = threading.Event()
        self._gives_up = False  # whether a stop breaks the exam that runs
        self.thread: threading.Thread | None = None
        self.problem: str | None = None

    # --- one training ---------------------------------------------------------------------------

    def exam(self, number: int, pairs_held: list[Pair] | None = None, play: bool = False,
             sums: bool = False) -> dict:
        """Share of questions about held-out facts answered with the right sentence, word for word,
        of held-out sentences said in the other order, of questions about what she never lived, and of
        sums worked out."""
        rng = np.random.default_rng([self.lea.state["seed"], 1, number])
        facts = pick(rng, self.examined, EXAM_FACTS)
        turned = pick(rng, pairs_held or [], REPHRASED_EXAM)
        tasks = []
        for kind, new in (("known_wording", False), ("new_wording", True)):
            for fact in facts:
                question = fact.question(rng, new)
                full = in_full(fact.words, fact.before, question)
                tasks.append((kind, question, [fact.words, *([] if full is None else [full])]))
        if self.lea.state.get("judges"):
            held = [f for f in facts if parts(f)]
            for fact in pick(rng, held, JUDGED_EXAM):
                tasks += [("judged", q.question, q.right) for yes in (True, False)
                          if (q := ask(rng, fact, held, yes))]
        tasks += [("rephrased", pair.question, [pair.asked]) for pair in turned]
        if play:
            tasks += [("lived", *task) for task in self.lea.lived_tasks(number)]
        tasks += [("reckoned", *s) for s in draw_tasks(rng, RECKONED_EXAM)] if sums else []
        told = [*((f.words, f.before) for f in facts), *((pair.heard, ()) for pair in turned)]
        steps = len(told) + len(tasks)

        def show(done: int) -> None:
            self._show("exam", done, steps)

        grades = defaultdict(list)
        for grade in examine(self.lea, told, tasks, show):
            for kind, right in grade.items():
                grades[kind].append(right)
        return {kind: round(sum(rights) / len(rights), 3) for kind, rights in grades.items()}

    def _show(self, phase: str, done: int, total: int) -> None:
        """What the page's progress bar shows: "exam", "rules", "practice", "reading" or "telling"."""
        self.progress = {"phase": phase, "done": min(done, total), "total": total}
        if self._gives_up and self.stop_requested.is_set():
            raise Stopped

    def _examined(self, *args) -> dict | None:
        """The exam of a training; None where it is stopped meanwhile."""
        self._gives_up = True
        try:
            return self.exam(*args)
        except Stopped:
            return None
        finally:
            self._gives_up = False

    def _read(self, facts: list[Fact] | list[Pair]) -> None:
        for fact in facts:
            words, before = ((fact.heard, ()) if isinstance(fact, Pair) else (fact.words, fact.before))
            if not self.lea.holds(words, before):
                self.lea.hear_sentence(list(words), "training", before)

    def _read_rules(self, facts: list[Fact]) -> bool:
        """She hears all rules for sums at once, for with a part of them no sum comes out. False where
        the training is stopped meanwhile."""
        unread = [f for f in facts if f.topic == RECKONING and not self.lea.holds(f.words)]
        for at in range(0, len(unread), 3):
            if self.stop_requested.is_set():
                return False
            self._show("rules", at, len(unread))
            with self.lea.lock:
                self._read(unread[at:at + 3])
        return True

    def _ask(self, fact: Fact, rng: np.random.Generator, run: dict) -> bool:
        """Whether the question is done with. A slip of the tongue is asked about again soon; where
        she remembered another sentence, asking again would change nothing."""
        question, words = fact.question(rng), list(fact.words)
        firmed = self.lea.firmed
        wrong = self.lea.teach(question, words, full=in_full(words, fact.before, question), sure=SURE)
        run["asked"] += 1
        run["firmed"] = run.get("firmed", 0) + self.lea.firmed - firmed
        if wrong:
            run["corrected"] += 1
            first, slip = wrong[0], any(w["remembered"] for w in wrong)
            run["mistakes"] = [*run["mistakes"][-19:],
                               {"question": written(question), "right": written(words),
                                "said": written([*first["so_far"], first["said"]]),
                                "slip": first["remembered"]}]
            return not slip
        # words the right sentence lacks do not matter to the question
        self.lea.confirm(question, [*(w for s in fact.before for w in s), *words])
        return True

    def _judge(self, asked: Asked, run: dict) -> None:
        """A question for yes or no: she says the sentence she keeps, then what she makes of it."""
        words = list(asked.fact.words)
        self.lea.teach(asked.question, words, sure=SURE)
        right = self.lea.practise_judging(asked.question, words, asked.right)
        run["judged"] = run.get("judged", 0) + 1
        run["misjudged"] = run.get("misjudged", 0) + (not right)

    def _rephrase(self, pair: Pair, run: dict) -> None:
        """She hears a sentence she knows and is to say it in the other order."""
        self._read([pair])
        wrong = self.lea.teach(pair.question, list(pair.asked), by_heart=False)
        run["rephrased"] += 1
        if wrong:
            first = wrong[0]
            run["mistakes"] = [*run["mistakes"][-19:],
                               {"question": written(pair.question), "right": written(pair.asked),
                                "said": written([*pair.asked[:first["at"]], first["said"]])}]

    def run(self, questions: int, size: str = "large",
            categories: list[str] | None = None, rephrase: bool = False, play: bool = False) -> None:
        lea, categories = self.lea, categories or list(CATEGORIES)
        chosen, self.examined = choose(categories, size), examined(categories)
        number, sums = len(lea.state["training"]), RECKONING in categories
        rng = np.random.default_rng([lea.state["seed"], 0, number])
        sentences = {f.words for f in chosen}
        turned = [p for p in pairs() if rephrase and p.heard in sentences]
        held, turned = [p for p in turned if p.held_out], [p for p in turned if not p.held_out]
        waiting_pairs: list[Pair] = []
        first = self._examined(100 * number, held, play, sums)
        if first is None:
            return  # stopped before she was taught anything
        run = {"started": time.strftime("%Y-%m-%d %H:%M"), "goal": questions, "size": size,
               "categories": categories, "asked": 0,
               "corrected": 0, "mistakes": [], "ended": None,
               "rephrased": 0,
               "exams": [{"asked": 0, **first}]}
        if play:
            run["played"] = 0
        lea.state["training"].append(run)
        if sums and not self._read_rules(chosen):
            run["ended"] = "stopped"
        known = [f for f in taught(chosen) if lea.holds(f.words, f.before)]  # they return as review
        unread = pick(rng, [f for f in taught(chosen) if not lea.holds(f.words, f.before)],
                      len(chosen))
        missed: list[Fact] = []
        while run["ended"] is None:
            # where only sums are examined she mostly speaks well already: gentle lessons
            last = min(run["exams"][-1].get(k, 1) for k in ("known_wording", "new_wording"))
            rate = gentler(last)
            # what is new to her is taught by how well she does that, not by how well she answers
            rate_of = {Pair: gentler(run["exams"][-1].get("rephrased", 0)), Fact: rate,
                       Asked: gentler(run["exams"][-1].get("judged", 0))}
            rate_of_play = gentler(run["exams"][-1].get("lived", 0))
            with lea.lock:
                new, unread = unread[:NEW], unread[NEW:]
                self._read(new)
                waiting, missed = missed[:REVIEW], missed[REVIEW:]
                room = REVIEW - len(waiting) + NEW - len(new)
                old = [f for f in known if f not in waiting and f not in missed]
                asked = [*new, *waiting, *pick(rng, old, room)]
                known += new
                tasks = list(asked)
                for _ in range(REPHRASED if turned else 0):
                    waiting_pairs = waiting_pairs or pick(rng, turned, len(turned))
                    tasks.append(waiting_pairs.pop())
                judged = [f for f in known if parts(f)] if lea.state.get("judges") else []
                for fact in pick(rng, judged, JUDGED):
                    tasks.append(ask(rng, fact, judged, bool(rng.integers(2)))
                                 or ask(rng, fact, judged, True))
                for i in rng.permutation(len(tasks)):
                    if self.stop_requested.is_set():
                        break  # what she has practised so far is kept
                    task = tasks[int(i)]
                    self._show("practice", run["asked"], questions)
                    lea.set_lesson_rate(rate_of[type(task)])
                    if isinstance(task, Pair):
                        self._rephrase(task, run)
                    elif isinstance(task, Asked):
                        self._judge(task, run)
                    elif not self._ask(task, rng, run):
                        missed.append(task)
                    for _ in range(PLAYED if play and isinstance(task, Fact) else 0):
                        lea.set_lesson_rate(rate_of_play)
                        lea.play(rng)
                        run["played"] += 1
            if self.stop_requested.is_set():
                run["ended"] = "stopped"
                break
            done = run["asked"] >= questions
            if done or run["asked"] >= run["exams"][-1]["asked"] + EXAM_EVERY:
                lea.save()
                result = self._examined(100 * number + len(run["exams"]), held, play, sums)
                if result is None:
                    run["ended"] = "stopped"
                    break
                run["exams"].append({"asked": run["asked"], **result})
                passed = [min(e.get("known_wording", 1), e.get("new_wording", 1)) >= PASSED
                          and e.get("reckoned", 1) >= RECKONED_PASSED
                          and e.get("rephrased", 1) >= REPHRASED_PASSED
                          and e.get("judged", 1) >= JUDGED_PASSED
                          and e.get("lived", 1) >= PLAYED_PASSED
                          for e in run["exams"][-2:]]
                run["ended"] = "passed" if all(passed) else "done" if done else None
        lea.set_lesson_rate(1.0)
        lea.save()
        # now she hears the rest, so that she can be asked about everything that was chosen
        rest = [f for f in chosen if not lea.holds(f.words, f.before)]
        for at in range(0, len(rest), 3):
            if self.stop_requested.is_set():
                break
            self._show("reading", at, len(rest))
            with lea.lock:
                self._read(rest[at:at + 3])
        # and what belongs together once more in a row, in a ring, so that she can start anywhere
        groups = [g for g in rings(chosen) if all(lea.holds(f.words, f.before) for f in g)]
        for at, group in enumerate(groups):
            if self.stop_requested.is_set():
                break
            self._show("telling", at, len(groups))
            with lea.lock:
                for before, fact in zip(group, [*group[1:], group[0]], strict=True):
                    lea.hear_next(list(before.words), None if fact is before else list(fact.words))
        lea.save()

    # --- for the page ---------------------------------------------------------------------------

    def start(self, questions: int, size: str = "large",
              categories: list[str] | None = None, rephrase: bool = False, play: bool = False) -> dict:
        if type(questions) is not int or not 1 <= questions <= 20_000:
            raise LeaError("Bitte 1 bis 20.000 Fragen wählen.")
        if size not in SIZES:
            raise LeaError("Diese Auswahl gibt es nicht.")
        if categories is None:
            categories = list(CATEGORIES)
        if not isinstance(categories, list) or not categories:
            raise LeaError("Bitte mindestens ein Wissensgebiet wählen.")
        if any(c not in list(CATEGORIES) for c in categories):
            raise LeaError("Dieses Wissensgebiet gibt es nicht.")
        if rephrase and not self.lea.state.get("rephrases"):
            raise LeaError("Sätze umformen lernt nur eine neue Lea, von Anfang an.")
        if play and not self.lea.sees:
            raise LeaError("Diese Lea hat keine Augen. Die Spielwelt übt nur eine neu geborene Lea mit.")
        if rephrase and not {p.heard for p in pairs()} & {f.words for f in choose(categories, size)}:
            raise LeaError("Zum Umformen bitte auch Berühmte Personen oder Städte und Natur wählen.")
        with self.lea.lock:
            self.lea._not_training()
            self.lea.back_up()
            self.lea.training = True
        self.stop_requested.clear()
        self.problem = None
        self.thread = threading.Thread(target=self._work, daemon=True,
                                       args=(questions, size, categories, rephrase, play))
        self.thread.start()
        return self.status()

    def _work(self, questions: int, size: str, categories: list[str], rephrase: bool,
              play: bool) -> None:
        try:
            self.run(questions, size, categories, rephrase, play)
        except Exception as error:  # the page must learn of it; the last saved life goes on
            with self.lea.lock:
                self.lea._load()
            self.problem = f"Das Training ist abgebrochen: {error}"
        finally:
            self.lea.training = False

    def stop(self) -> dict:
        self.stop_requested.set()
        return self.status()

    def reset(self) -> dict:
        self.lea.reset()
        self.problem = None
        return self.status()

    def status(self) -> dict:
        runs = self.lea.state["training"]
        return {"running": self.lea.training, "brain": self.lea.vitals(),
                "stopping": self.stop_requested.is_set(),
                "progress": self.progress if self.lea.training else None,
                "problem": self.problem, "run": runs[-1] if runs else None, "runs": len(runs),
                "categories": COUNTS,
                "can_play": self.lea.sees,
                "can_rephrase": bool(self.lea.state.get("rephrases")),
                "can_reset": True, "can_grow": list(REGION_SIZES),
                "can_undo": (self.lea.directory / "before-training").exists()}
