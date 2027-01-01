"""What Lea sees and lives in the play world, in the same brain that hears and speaks (JOINT.md).

She is shown a toy with the word for its form or its material, or an act with a word for it, and
lives what comes of an act with a thing: she says it beforehand, and is taught where it came
otherwise. Asked "Was passiert, wenn ein Teller aus Porzellan herunterfällt?" every word brings back
what she saw with it, that picture stays before her to the end of the question, and she says what
she has lived. No program looks for the words or the answer.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).resolve().parent / "playworld"))

from world import ACTS, EYES, FORMS, MATERIALS, NAMED, Pair, Trial, label, observe, split, trial  # noqa: E402

SIGHT = sum(EYES.widths.values()) + len(ACTS)
# with a scene that stays and a stricter read of what a word brings back, as measured in JOINT.md
SENSES = {"code": 1024, "bound": 4096, "cortex_reads": "observation", "bound_scene": ("eyes", "act"),
          "bound_match": 0.45, "bound_heads": 16, "bound_most": 0.7}
NAMES = 600  # so often a toy or an act is named; the same 36 toys, so that she keeps the words for good
NOUNS = {"ball": "Kugel", "egg": "Ei", "roller": "Walze", "block": "Klotz", "plate": "Teller",
         "stick": "Stab", "glass": "Glas", "china": "Porzellan", "rubber": "Gummi", "cork": "Kork",
         "wood": "Holz", "metal": "Metall"}
VERBS = {"drop": ("fallen", "fällt", "herunterfällt", "fiel"),
         "push": ("anstoßen", "anstößt", "schiebt", "stößt"), "water": ("Wasser", "schwimmen")}
SAID = {"rolls": "rollt", "slides": "rutscht", "breaks": "zerbricht", "bounces": "springt",
        "lies": "liegt", "floats": "schwimmt", "sinks": "sinkt"}
AS_SAID = {word: outcome for outcome, word in SAID.items()}
ONE = {"ball": ("eine", "eine"), "egg": ("ein", "ein"), "roller": ("eine", "eine"),
       "block": ("ein", "einen"), "plate": ("ein", "einen"), "stick": ("ein", "einen")}
# Asked about what she has lived, in whole questions; the last wording of each act is the exams' alone.
# To see it all is not enough: "Was", "wenn" and "ein" lead to sentences after a thousand other questions.
QUESTIONS = {
    "drop": ("Was passiert , wenn {a} {f} aus {m} herunterfällt ?",
             "Jemand lässt {n} {f} aus {m} fallen . Was geschieht dann ?",
             "Was geschieht , wenn man {n} {f} aus {m} fallen lässt ?",
             "{A} {f} aus {m} fällt herunter . Was passiert ?",
             "Wenn {a} {f} aus {m} fällt , was passiert dann ?"),
    "push": ("Was passiert , wenn man {n} {f} aus {m} anstößt ?",
             "Jemand stößt {n} {f} aus {m} an . Was geschieht dann ?",
             "Was geschieht , wenn jemand {n} {f} aus {m} schiebt ?",
             "Man schiebt {n} {f} aus {m} . Was passiert ?",
             "Wenn man {n} {f} aus {m} anstößt , was passiert dann ?"),
    "water": ("Was passiert , wenn man {n} {f} aus {m} ins Wasser legt ?",
              "Jemand legt {n} {f} aus {m} ins Wasser . Was geschieht dann ?",
              "Was geschieht , wenn {a} {f} aus {m} ins Wasser fällt ?",
              "{A} {f} aus {m} kommt ins Wasser . Was passiert ?",
              "Wenn {a} {f} aus {m} ins Wasser fällt , was passiert dann ?")}
PRACTISED = 4  # wordings she is asked in while she practises
ASKED_FROM = 100  # experiences before the first question about them
PARTS_SEEN = {"form": ("eyes/shape", FORMS), "material": ("eyes/material", MATERIALS), "act": ("act", ACTS)}


def question(t: Trial, wording: int) -> list[str]:
    who, whom = ONE[t.form]
    asked = QUESTIONS[t.act][wording].format(a=who, A=who.capitalize(), n=whom,
                                             f=NOUNS[t.form], m=NOUNS[t.material])
    return asked.split()


class Seeing:
    """The part of ``Lea`` that sees and lives; ``sees`` is False in a life begun without eyes."""

    def _open_eyes(self) -> None:
        seed = self.state["seed"]
        self.world = self.state.setdefault("world", {"trials": 0, "named": 0, "lived": {}, "exams": []})
        self.lived_pairs, self.held_pairs = split(np.random.default_rng([seed, 1]))
        looks = np.random.default_rng([seed, 5])
        self.toys = {(f, m): trial(looks, (f, m, "drop")) for f in FORMS for m in MATERIALS}

    def times(self, pair: Pair) -> int:
        return self.world["lived"].get(" ".join(pair), 0)

    # --- practice ------------------------------------------------------------------------------

    def play(self, rng: np.random.Generator) -> None:
        """One experience, and while the words are still new also a toy and an act named. After every
        second one she is asked about something she has lived."""
        self.live(trial(rng, self.lived_pairs[int(rng.integers(len(self.lived_pairs)))]), rng)
        if self.world["named"] < NAMES:
            toys = list(self.toys)
            self.name(toys[int(rng.integers(len(toys)))], str(rng.choice(ACTS)), rng)
        if self.world["trials"] >= ASKED_FROM and self.world["trials"] % 2 == 0:
            lived = [p for p in self.lived_pairs if self.times(p)]
            if lived:
                pair = lived[int(rng.integers(len(lived)))]
                self.asked_of(trial(rng, pair), int(rng.integers(PRACTISED)))

    def asked_of(self, t: Trial, wording: int) -> bool:
        """She is asked, in words only, what comes of something she has lived; where she says another word
        she is taught the right one. Whether she had it right."""
        heard, word = question(t, wording), SAID[NAMED[label(t, NAMED)]]
        self._still_hears = None
        self._listen(heard, [])
        right = self._practise_word(word)
        asked = self.world["asked"] = self.world.get("asked", 0) + 1
        if asked % 4 == 0:
            self._still_hears = None
            self._listen(heard, [word])
            self._practise_word(".")
        self._forget_moment()
        return right

    def name(self, toy: tuple[str, str], act: str, rng: np.random.Generator) -> None:
        seen = observe([replace(self.toys[toy], act=act)])
        for sense, word in (("eyes", NOUNS[toy[0]]), ("eyes", NOUNS[toy[1]]),
                            ("act", str(rng.choice(VERBS[act])))):
            self._forget_moment()
            self.brain.act({sense: seen[sense], "heard": self._heard(word)[:, :self.own - SIGHT]},
                           greedy=True)
        self._forget_moment()
        self.world["named"] += 1

    def _look(self, t: Trial, rng: np.random.Generator | None = None) -> None:
        """The thing, then the act; with ``rng`` half the time part by part in any order."""
        seen = observe([t])
        looks = [{"eyes": seen["eyes"]}, {"act": seen["act"]}]
        if rng is not None and rng.random() < 0.5:
            silent = {k: np.zeros_like(v) for k, v in seen["eyes"].items()}
            looks = [{"eyes": {**silent, k: v}} for k, v in seen["eyes"].items()] + looks[1:]
            looks = [looks[int(i)] for i in rng.permutation(len(looks))]
        self._forget_moment()
        for look in looks:
            self.brain.act(look, greedy=True)

    def _due(self, said: list[str]) -> None:
        """Her own last words and the turn: her next word is due."""
        for moment in (self._own_voice(said), self._turn()):
            self._act(moment)

    def live(self, t: Trial, rng: np.random.Generator | None = None) -> bool:
        """She says what will come of the act, it comes, and where it came otherwise she is taught the
        word for it; every fourth time also that nothing follows it. Whether she had it right."""
        word = SAID[NAMED[label(t, NAMED)]]
        self._look(t, rng)
        self._due([])
        right = self._practise_word(word)
        if self.world["trials"] % 4 == 0:
            self._look(t, rng)
            self._due([word])
            self._practise_word(".")
        self._forget_moment()
        self.world["trials"] += 1
        self.world["lived"][" ".join(t.pair)] = self.times(t.pair) + 1
        return right

    # --- what she expects ----------------------------------------------------------------------

    def expects(self, t: Trial) -> list[dict]:
        """How she would weigh the seven words for what may come of what she sees; nothing is learned."""
        self._look(t)
        self._due([])
        self._act(self.silence)
        out = self.weighs()
        self._forget_moment()
        return out

    def weighs(self) -> list[dict]:
        shares = np.array([self._share(word) for word in SAID.values()])
        shares = shares / max(float(shares.sum()), 1e-300)
        names = list(SAID)
        return [{"outcome": names[i], "share": round(float(shares[i]), 3)}
                for i in np.argsort(-shares, kind="stable")]

    def pictured(self) -> dict[str, str]:
        """The form, the material and the act that stand before her, by the name of the look each is
        most like; what is missing was not said, or she does not know the word."""
        scene, fields = self.brain._scene, self.brain.bound.fields
        out = {}
        for part, (field, names) in PARTS_SEEN.items() if scene is not None else ():
            row = scene[0, slice(*fields[field])]
            if row.any():
                alike = []
                for name in names:
                    t = replace(self.toys["ball", "glass"], **{part: name})
                    seen = observe([t])
                    alike.append(float(row @ (seen["act"] if part == "act" else
                                              seen["eyes"][field.split("/")[1]])[0]))
                out[part] = list(names)[int(np.argmax(alike))]
        return out

    def never_lived(self) -> list[Pair]:
        return [p for p in self.held_pairs if not self.times(p)]

    def world_exam(self, number: int) -> dict:
        """On a private copy: what comes of pairs she never lived, seen, asked, and asked in a wording
        she never practised."""
        grades = [self.lived_task(t, wording) for t, wording in self.lived_tasks(number)]
        return {name: round(sum(g[name] for g in grades) / len(grades), 3)
                for name in (grades[0] if grades else ())}

    def lived_tasks(self, number: int) -> list[tuple[Trial, int]]:
        """One thing and act for every pair she never lived, and the wording to ask it in."""
        rng = np.random.default_rng([self.state["seed"], 6, number])
        return [(trial(rng, pair), i % PRACTISED) for i, pair in enumerate(self.never_lived())]

    def lived_task(self, t: Trial, wording: int) -> dict[str, bool]:
        right = NAMED[label(t, NAMED)]
        return {"lived_seen": self.expects(t)[0]["outcome"] == right,
                "lived": self._next_word(question(t, wording), []) == SAID[right],
                "lived_new": self._next_word(question(t, PRACTISED), []) == SAID[right]}
