"""One brain for sentences and for what it lives (JOINT.md, step 2).

It is Lea as she is born, with the play world's eyes and acts as further senses and with records of
what she sees and hears named together. Lea's own trainer reads to her, asks and corrects; between
the questions she lives the play world in silence and says the word for what comes, in the same
spelling as every other word. Asked in the three words alone, she sees nothing.

    python playworld/run_joint.py --founders 0 1 2 3 --out playworld/results/joint.jsonl
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import sys
import tempfile
import time
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _name in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

import numpy as np  # noqa: E402
from world import ACTS, EYES, FORMS, MATERIALS, NAMED, Trial, label, observe, split, trial  # noqa: E402

import lea as home  # noqa: E402
import trainer as school  # noqa: E402
from curriculum import choose, examined, pick, taught  # noqa: E402

HEARD = home.TURN + 1  # form, spelling and turn of what others say
SIGHT = sum(EYES.widths.values()) + len(ACTS)
VOICE = home.INPUTS - home.OWN
WORDS = {"ball": "Kugel", "egg": "Ei", "roller": "Walze", "block": "Klotz", "plate": "Teller",
         "stick": "Stab", "glass": "Glas", "china": "Porzellan", "rubber": "Gummi",
         "cork": "Kork", "wood": "Holz", "metal": "Metall", "push": "anstoßen",
         "drop": "fallen", "water": "Wasser", "rolls": "rollt", "slides": "rutscht",
         "breaks": "zerbricht", "bounces": "springt", "lies": "liegt", "floats": "schwimmt",
         "sinks": "sinkt"}
ARMS = {  # what is practised, and in which order
    "mixed": {}, "sentences": {"trials": 0}, "play": {"questions": 0},
    "one after the other": {"order": "apart"}, "no records": {"bound": 0},
    "wrong names": {"wrong": True}}


def joint_body(bound: int, code: int) -> None:
    """Lea is born in this process with eyes and acts between her ears and her own
    voice, which has to stay last; all else is as in Lea."""
    real = home.Brain

    class Born:
        load = real.load

        @staticmethod
        def compose(inputs: int, actions: int, **settings):
            extra = {"code": code, "bound": bound, "cortex_reads": "observation"} if bound else {}
            return real.compose(senses={"heard": HEARD, "eyes": EYES.widths, "act": len(ACTS),
                                        "own": VOICE},
                                actions=actions, **settings, **extra)

    home.Brain = Born
    home.OWN = HEARD + SIGHT
    home.INPUTS = home.OWN + VOICE
    home.SILENCE = np.zeros((1, home.INPUTS))


class Pupil(home.Lea):
    only_wrong = False  # whether an outcome she foresaw is left without a lesson
    sure = 0.0  # how far the best sound of each part must lead for a word not to be practised

    def __init__(self, *args, **settings) -> None:
        self.lessons = self.unsure = 0
        self.margins: list[list[float]] = []  # of words said rightly, by question
        self.slips: list[list[int]] = []  # how many of the 8 parts were wrong, by question
        self.asked = 0
        super().__init__(*args, **settings)

    def _next_word(self, *args, **settings) -> str | None:
        word = super()._next_word(*args, **settings)
        agent = self.brain.basal_ganglia
        said = np.asarray(agent.state.activation)[0, self.brain.connectome.populations["motor"]]
        said = said.reshape(home.PARTS, home.CHOICES)
        self._parts = said.argmax(1)
        ranked = np.sort(said, axis=1)
        self._margin = float((ranked[:, -1] - ranked[:, -2]).min())
        return word

    def teach(self, question: list[str], sentence: list[str], by_heart: bool = True,
              full: list[str] | None = None) -> list[dict]:
        """As Lea is taught; besides, a word she remembered and said rightly by a hair's breadth is
        practised once. With ``sure`` 0 there is no such word."""
        if not self.sure:
            return super().teach(question, sentence, by_heart, full)
        wrong: list[dict] = []
        self.hear_question(question)
        i = -1
        while (i := i + 1) < len(sentence):
            said, word = self._next_word(question, sentence[:i]), sentence[i]
            if full and full[i] != word and home.Lea._remembers(self, full[i]):
                sentence, full, word = full, None, full[i]
            right = said is not None and said.lower() == word.lower()
            if right:
                self.margins.append([self.asked, round(self._margin, 4)])
                if self._margin >= self.sure or not home.Lea._remembers(self, word):
                    continue
                self.unsure += 1
            else:
                wrong.append({"at": i, "said": said, "so_far": sentence[:i],
                              "remembered": self._remembers(word)})
                if by_heart and not wrong[-1]["remembered"]:
                    continue
            target = np.eye(home.CHOICES)[home.spelling(self._spell(word))].reshape(1, -1)
            for _ in range(1 if right else home.LESSONS):
                self._listen(question, sentence[:i])
                self.brain.lesson(home.SILENCE, targets=target)
                self._still_hears = None
        return wrong

    def _remembers(self, word: str) -> bool:
        """Asked by ``teach`` where she said another word than this one."""
        right = super()._remembers(word)
        if right:
            wrong = int((self._parts != home.spelling(self._spell(word))).sum())
            self.slips.append([self.asked, wrong])
        return right

    def _alone(self) -> None:
        self._still_hears = None
        self.brain.reset()

    def words(self, *names: str) -> np.ndarray:
        """These words of the play world, heard at once."""
        return self._moment(*(WORDS[n].lower() for n in names))[:, :HEARD]

    def name(self, t: Trial, told: Trial) -> None:
        """A thing is shown and named, then an act; nothing comes of it."""
        seen = observe([t])
        for sense, said in (("eyes", (told.form, told.material)), ("act", (told.act,))):
            self._alone()
            self.brain.act({sense: seen[sense], "heard": self.words(*said)}, greedy=True)
        self._alone()

    def live(self, t: Trial) -> None:
        """What comes of the act, as the word for it, in silence."""
        self._alone()
        word = WORDS[NAMED[label(t, NAMED)]]
        target = np.eye(home.CHOICES)[home.spelling(self._spell(word))].reshape(1, -1)
        seen = observe([t])
        if not self.only_wrong or (np.asarray(self.brain.predict(seen)).reshape(-1)
                                   != target.reshape(home.PARTS, -1).argmax(1)).any():
            self.brain.lesson(seen, targets=target)
            self.lessons += 1
        self._alone()

    def foresee(self, trials: list[Trial], sight: bool) -> list[str | None]:
        """The word she says to what she sees, or to three words alone; a copy answers."""
        twin = copy.deepcopy(self.brain)
        out = []
        for t in trials:
            twin.reset()
            given = observe([t]) if sight else {"heard": self.words(*t.pair)}
            choice = np.asarray(twin.act(given, greedy=True)).reshape(-1)
            number = int(np.ravel_multi_index(tuple(choice), (home.CHOICES,) * home.PARTS))
            out.append(self._by_spelling.get(number))
        return out


def life(job: dict) -> dict:
    warnings.simplefilter("ignore")
    job = {**job, **ARMS[job["arm"]]}
    joint_body(job["bound"], job["code"])
    school.EXAM_FACTS, home.MIDDLE = job["exam_facts"], job["middle"]
    seed, start = job["founder"], time.time()
    with tempfile.TemporaryDirectory() as folder:
        lea = Pupil(Path(folder), seed)
        lea.only_wrong, lea.sure = job["only_wrong"], job["sure"]
        teacher = school.Trainer(lea)
        chosen = choose(job["categories"], "small")
        teacher.examined = examined(job["categories"])
        rng, play = np.random.default_rng([seed, 0]), np.random.default_rng([seed, 1])
        lived, never = split(play)
        unread, known, missed = pick(rng, taught(chosen), len(chosen)), [], []
        things = [(f, m) for f in FORMS for m in MATERIALS]
        exam_rng = np.random.default_rng([seed, 2])
        asked_later = [trial(exam_rng, p) for p in never * 2]
        run = {"asked": 0, "corrected": 0, "mistakes": []}
        clock = {"sentences": 0.0, "play": 0.0, "exams": 0.0}
        curve, done = [], {"trials": 0, "names": 0}

        def sentences(questions: int) -> None:
            nonlocal unread, known, missed
            began = time.time()
            for _ in range(questions // 12):
                new, unread = unread[:school.NEW], unread[school.NEW:]
                teacher._read(new)
                waiting, missed = missed[:school.REVIEW], missed[school.REVIEW:]
                old = [f for f in known if f not in waiting and f not in missed]
                known += new
                tasks = [*new, *waiting, *pick(rng, old, 12 - len(new) - len(waiting))]
                for i in rng.permutation(len(tasks)):
                    lea.asked = run["asked"]
                    if not teacher._ask(tasks[int(i)], rng, run):
                        missed.append(tasks[int(i)])
            clock["sentences"] += time.time() - began

        def world(trials: int) -> None:
            began = time.time()
            for _ in range(trials):
                lea.live(trial(play, lived[int(play.integers(len(lived)))]))
                done["trials"] += 1
                if done["names"] < job["names"]:
                    shown, told = (trial(play, (*things[int(play.integers(len(things)))],
                                                str(play.choice(ACTS)))) for _ in range(2))
                    lea.name(shown, told if job.get("wrong") else shown)
                    done["names"] += 1
            clock["play"] += time.time() - began

        def exam() -> None:
            began = time.time()
            lea.save()
            point = {"questions": run["asked"], "trials": done["trials"]}
            if job["questions"]:
                point |= teacher.exam(len(curve))
            if job["trials"]:
                right = [WORDS[NAMED[label(t, NAMED)]] for t in asked_later]
                for key, sight in (("seen", True), ("words", False)):
                    said = lea.foresee(asked_later, sight)
                    point[key] = round(float(np.mean([s == r for s, r in zip(said, right, strict=True)])), 3)
            curve.append(point)
            clock["exams"] += time.time() - began

        parts = job["parts"]
        if job.get("order") == "apart":  # all the sentences, then the world
            sentences(job["questions"])
            exam()
            world(job["trials"])
            exam()
        else:
            rounds = max(job["questions"] // 12, 1)
            for i in range(rounds):
                sentences(12 if job["questions"] else 0)
                world(job["trials"] * (i + 1) // rounds - done["trials"])
                if (i + 1) * parts // rounds > i * parts // rounds:
                    exam()
        return {**job, "curve": curve, "corrected": run["corrected"], "mistakes": run["mistakes"][-5:],
                "lessons": lea.lessons, "unsure": lea.unsure,
                "margins": lea.margins[::20], "slips": lea.slips,
                "clock": {k: round(v) for k, v in clock.items()},
                "bound_records": 0 if not job["bound"] else int(lea.brain.bound.store.count),
                "seconds": round(time.time() - start)}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--founders", type=int, nargs="+", default=[100, 101])
    p.add_argument("--arms", nargs="+", default=list(ARMS))
    p.add_argument("--questions", type=int, default=600)
    p.add_argument("--trials", type=int, default=1500)
    p.add_argument("--names", type=int, default=300)
    p.add_argument("--parts", type=int, default=4)
    p.add_argument("--exam-facts", type=int, default=30)
    p.add_argument("--categories", nargs="+", default=["geography"])
    p.add_argument("--bound", type=int, default=4096)
    p.add_argument("--code", type=int, default=1024)
    p.add_argument("--middle", type=int, default=512)  # half of Lea's, to be done in time
    p.add_argument("--only-wrong", action=argparse.BooleanOptionalAction, default=True)
    p.add_argument("--sure", type=float, default=0.3)
    p.add_argument("--workers", type=int, default=20)
    p.add_argument("--out")
    a = p.parse_args()
    shared = {k: v for k, v in vars(a).items() if k not in ("founders", "arms", "workers", "out")}
    jobs = [{"arm": arm, "founder": f, **shared} for arm in a.arms for f in a.founders]
    with ProcessPoolExecutor(a.workers, max_tasks_per_child=1) as pool:
        for r in pool.map(life, jobs):
            print(r["arm"], r["founder"], r["seconds"], "s", r["clock"], "records", r["bound_records"],
                  "corrected", r["corrected"],
                  "lessons", r["lessons"], "middle", r["middle"], "only wrong", r["only_wrong"],
                  "sure", r["sure"], "unsure", r["unsure"],
                  "wrong parts", np.bincount([n for _, n in r["slips"]], minlength=9).tolist())
            for c in r["curve"]:
                print("   ", c, flush=True)
            if a.out:
                with open(a.out, "a", encoding="utf-8") as f:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
