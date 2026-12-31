"""Asked in whole questions what she has only lived (JOINT.md, step 3).

As ``run_joint.py``, but she looks at a thing part by part, hears every name as a word of its own,
and is asked as anyone asks Lea: word for word with its pieces, in eight wordings, none of which
she ever practises. What she sees, or a word brings back, stays before her until the turn is over.

    python playworld/run_asked.py --founders 100 101
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
from run_joint import NAMED, WORDS, Pupil, Trial, home, label, life, observe, trial
from world import FORMS, MATERIALS

SCENE = {"bound_scene": ("eyes", "act"), "bound_match": 0.45, "bound_heads": 16, "bound_most": 0.7}
ARMS = {"mixed": ("mixed", SCENE), "sentences": ("sentences", SCENE),
        "no scene": ("mixed", {k: v for k, v in SCENE.items() if k != "bound_scene"}),
        "play": ("play", SCENE), "wrong names": ("wrong names", SCENE)}
SAID = {"drop": ("fallen", "fällt", "herunterfällt", "fiel"),
        "push": ("anstoßen", "anstößt", "schiebt", "stößt"), "water": ("Wasser", "schwimmen")}
ARTICLES = {"ball": ("eine", "eine"), "egg": ("ein", "ein"), "roller": ("eine", "eine"),
            "block": ("ein", "einen"), "plate": ("ein", "einen"), "stick": ("ein", "einen")}
QUESTIONS = {
    "drop": ("Was passiert , wenn {a} {f} aus {m} herunterfällt ?",
             "{A} {f} aus {m} fällt herunter . Was passiert ?",
             "Was geschieht , wenn man {n} {f} aus {m} fallen lässt ?",
             "Jemand lässt {n} {f} aus {m} fallen . Was geschieht dann ?",
             "Wenn {a} {f} aus {m} fällt , was passiert dann ?",
             "Was macht {a} {f} aus {m} , wenn man sie fallen lässt ?",
             "{A} {f} aus {m} fällt vom Tisch . Was passiert ?",
             "{A} {f} aus {m} fällt . Was geschieht ?"),
    "push": ("Was passiert , wenn man {n} {f} aus {m} anstößt ?",
             "Jemand stößt {n} {f} aus {m} an . Was passiert ?",
             "Was geschieht , wenn jemand {n} {f} aus {m} anstößt ?",
             "Man stößt {n} {f} aus {m} an . Was geschieht dann ?",
             "Wenn man {n} {f} aus {m} anstößt , was passiert dann ?",
             "Was macht {a} {f} aus {m} , wenn man sie anstößt ?",
             "Jemand schiebt {n} {f} aus {m} . Was passiert dann ?",
             "Man schiebt {n} {f} aus {m} . Was geschieht ?"),
    "water": ("Was passiert , wenn man {n} {f} aus {m} ins Wasser legt ?",
              "{A} {f} aus {m} fällt ins Wasser . Was passiert ?",
              "Was geschieht , wenn {a} {f} aus {m} ins Wasser kommt ?",
              "Jemand legt {n} {f} aus {m} ins Wasser . Was geschieht dann ?",
              "Wenn {a} {f} aus {m} ins Wasser fällt , was passiert dann ?",
              "Was macht {a} {f} aus {m} im Wasser ?",
              "Man legt {n} {f} aus {m} ins Wasser . Was passiert dann ?",
              "{A} {f} aus {m} liegt im Wasser . Was geschieht ?")}


def question(t: Trial, wording: int) -> list[str]:
    who, whom = ARTICLES[t.form]
    return QUESTIONS[t.act][wording % 8].format(
        a=who, A=who.capitalize(), n=whom, f=WORDS[t.form], m=WORDS[t.material]).split()


class Listener(Pupil):
    sure_play = 0.0  # how far each part of a rightly foreseen outcome must lead to need no lesson
    gentle = 1.0  # how strongly such a lesson changes her synapses, as a share of a sentence's

    def __init__(self, folder, seed: int) -> None:
        self.eye = np.random.default_rng([seed, 4])
        looks = np.random.default_rng([seed, 5])
        self.toys = {(f, m): trial(looks, (f, m, "drop")) for f in FORMS for m in MATERIALS}
        super().__init__(folder, seed)

    def _hears(self, word: str) -> np.ndarray:
        return self._heard(word)[:, :home.TURN + 1]

    def name(self, t: Trial, told: Trial) -> None:
        """The thing is shown with the word for its form, again with the word for its material,
        and the act with a word for it. It is always the same toy of its kind: what she meets
        again and again her records keep for good, what she met once they forget."""
        seen = observe([replace(self.toys[t.form, t.material], act=t.act)])
        for sense, word in (("eyes", WORDS[told.form]), ("eyes", WORDS[told.material]),
                            ("act", str(self.eye.choice(SAID[told.act])))):
            self._alone()
            self.brain.act({sense: seen[sense], "heard": self._hears(word)}, greedy=True)
        self._alone()

    def _sees(self, t: Trial, parts: bool) -> None:
        """The thing, then the act; or its parts and the act one after another in any order."""
        seen = observe([t])
        looks = [{"eyes": seen["eyes"]}, {"act": seen["act"]}]
        if parts:
            silent = {k: np.zeros_like(v) for k, v in seen["eyes"].items()}
            looks = [{"eyes": {**silent, k: v}} for k, v in seen["eyes"].items()] + looks[1:]
            looks = [looks[int(i)] for i in self.eye.permutation(len(looks))]
        self._alone()
        for look in looks:
            self.brain.act(look, greedy=True)
        turn = np.zeros((1, home.INPUTS))
        turn[0, home.TURN] = 1.0
        for moment in (self._own_voice([]), turn):
            self.brain.act(moment, greedy=True)

    def live(self, t: Trial) -> None:
        self._sees(t, bool(self.eye.random() < 0.5))
        word = home.spelling(self._spell(WORDS[NAMED[label(t, NAMED)]]))
        if self.only_wrong:  # she says what will come, and is taught where it comes otherwise
            before = home.stream_state(self.brain)
            foreseen = np.asarray(self.brain.act(home.SILENCE, greedy=True)).reshape(-1)
            shaky = self._lead() < self.sure_play
            home.resume(self.brain, before)
        if not self.only_wrong or shaky or (foreseen != word).any():
            self.set_lesson_rate(self.gentle)
            self.brain.lesson(home.SILENCE, targets=np.eye(home.CHOICES)[word].reshape(1, -1))
            self.set_lesson_rate(1.0)
            self.lessons += 1
        self._alone()

    def foresee(self, trials: list[Trial], sight: bool) -> list[str | None]:
        """Her first word on what she sees, or on a question about it; a copy answers."""
        twin, out = self.twin(), []
        twin.__class__, twin.eye = Listener, np.random.default_rng(0)
        for i, t in enumerate(trials):
            if sight:
                twin._sees(t, False)
                choice = np.asarray(twin.brain.act(home.SILENCE, greedy=True)).reshape(-1)
                number = int(np.ravel_multi_index(tuple(choice), (home.CHOICES,) * home.PARTS))
                out.append(twin._by_spelling.get(number))
            else:
                out.append(twin._next_word(question(t, i), []))
        return out


def run(job: dict) -> dict:
    arm = job["arm"]
    joint, reads = ARMS[arm]
    Listener.sure_play, Listener.gentle = job["sure_play"], job["gentle"]
    return {**life({**job, "arm": joint}, Listener, **reads), "arm": arm, "reads": reads}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--founders", type=int, nargs="+", default=[100, 101])
    p.add_argument("--arms", nargs="+", default=["mixed", "sentences", "no scene"], choices=list(ARMS))
    p.add_argument("--questions", type=int, default=600)
    p.add_argument("--trials", type=int, default=3000)
    p.add_argument("--names", type=int, default=600)
    p.add_argument("--parts", type=int, default=4)
    p.add_argument("--exam-facts", type=int, default=30)
    p.add_argument("--middle", type=int, default=512)
    p.add_argument("--only-wrong", action=argparse.BooleanOptionalAction, default=True)
    p.add_argument("--sure", type=float, default=0.45)
    p.add_argument("--sure-play", type=float, default=0.0)
    p.add_argument("--gentle", type=float, default=1.0)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--out")
    a = p.parse_args()
    shared = {k: v for k, v in vars(a).items() if k not in ("founders", "arms", "workers", "out")}
    jobs = [{"arm": arm, "founder": f, "categories": ["geography"], "bound": 4096, "code": 1024,
             **shared} for arm in a.arms for f in a.founders]
    with ProcessPoolExecutor(a.workers, max_tasks_per_child=1) as pool:
        for r in pool.map(run, jobs):
            print(r["arm"], r["founder"], r["seconds"], "s", r["clock"], "corrected", r["corrected"],
                  "lessons", r["lessons"], "records", r["bound_records"], flush=True)
            for point in r["curve"]:
                print("   ", point, flush=True)
            if a.out:
                with open(a.out, "a", encoding="utf-8") as f:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    sys.exit(main())
