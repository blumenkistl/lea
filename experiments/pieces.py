"""Trial: Lea hears each word and then pieces of it. Cadence is unchanged.

    .venv/bin/python experiments/pieces.py DIRECTORY SEED [whole]     # whole: the control

A piece is a moment of its own, so the brain's long-term records hold it as an entry and its own
search compares it. No table of word forms, no rewriting of the question.
"""

from __future__ import annotations

import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

for name in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(name, "1")
sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]

import numpy as np  # noqa: E402
from pieces_search import FORMS, every_other, fold, typo  # noqa: E402

import lea as home  # noqa: E402
import trainer  # noqa: E402
from curriculum import CATEGORIES, choose  # noqa: E402
from knowledge import tokenize  # noqa: E402


def pieces(word: str) -> list[str]:
    return sorted(every_other(fold(word), 5)) if home.is_word(word) else []


def listen(self, words, said, then=None):
    turn = np.zeros((1, home.INPUTS))
    turn[0, home.TURN] = 1.0
    self.brain.reset()
    moments = []
    for word in words:
        moments.append(self._heard(word))
        for piece in pieces(word):
            x = np.zeros((1, home.INPUTS))
            x[0, home.fx.form("piece " + piece)] = 1.0
            moments.append(x)
    for moment in [*moments, self._own_voice(said), turn]:
        self.brain.act(moment, greedy=True)
    if then is not None:
        self.brain.act(self._heard(then), greedy=True)


def missing(self, question, words):
    """A word also counts as held when the sentence has a word with half of its pieces."""
    heard = [set(pieces(w)) for w in words]
    return [w for w in whole_missing(self, question, words)
            if not any(len(set(pieces(w)) & h) >= max(1, len(pieces(w)) / 2) for h in heard)]


whole_missing = home.Lea.missing


def evaluate(lea, seed: int) -> dict:
    rng = np.random.default_rng([seed, 7])
    facts = choose(list(CATEGORIES))
    held = Counter(w.lower() for f in facts for w in f.words)
    forms = {a.lower(): b for a, b in FORMS}
    kinds = {k: [] for k in ("clean", "typo", "word form")}
    for i in rng.permutation(len(facts)):
        fact = facts[int(i)]
        words = tokenize(str(rng.choice(fact.questions)))
        if len(kinds["clean"]) < 200:
            kinds["clean"].append((words, fact.words))
        long = [j for j, w in enumerate(words) if len(w) >= 5 and w.lower() in held]
        if long and len(kinds["typo"]) < 150:
            j = int(rng.choice(long))
            kinds["typo"].append(([*words[:j], typo(words[j], rng), *words[j + 1:]], fact.words))
        if len(kinds["word form"]) < 150 and any(w.lower() in forms for w in words):
            kinds["word form"].append(([forms.get(w.lower(), w) for w in words], fact.words))
    out, wrong = {}, []
    for kind, rows in kinds.items():
        score = []
        for words, right in rows:
            said = lea.answer(words)
            found = lea.found is not None and home.same(lea.state["sentences"][lea.found]["words"], right)
            doubt = lea.doubt(words, said)
            score.append((home.same(said, right), found, doubt is None and home.same(said, right),
                          doubt is None and not home.same(said, right)))
            if not score[-1][0] and len(wrong) < 24:
                wrong.append((kind, home.written(words), home.written(said), doubt and doubt["kind"]))
        out[kind] = dict(zip(("said right", "found right", "right without asking back",
                              "wrong without asking back"),
                             np.round(100 * np.mean(score, 0), 1).tolist(), strict=True))
    strange = ["Wo wohnt Anna Gruber ?", "Wer war Max Mustermann ?", "Was ist Quantenphysik ?",
               "Wo liegt die Stadt Hintertupfing ?", "Wie heißt die Hauptstadt von Atlantis ?",
               "Wer malte das Gemälde Blauer Elefant ?", "Was weißt du über Dampfschiffe ?",
               "Wann wurde Petra Huber geboren ?"]
    free = ["Wie lauten die Hauptstädte der österreichischen Bundesändern ?",
            "Was sind die berühmtesten Schriftsteller ?", "Was sind berühmte Schriftsteler ?",
            "Welche Währung gibt es in Japan ?", "Was weißt du über einen Vulkan ?",
            "Wer schrieb Fausts ?", "Was ist die Hauptstadt Österreichs ?"]
    for name, questions in (("never told", strange), ("free", free)):
        out[name] = []
        for q in questions:
            said = lea.answer(tokenize(q))
            doubt = lea.doubt(tokenize(q), said)
            out[name].append((q, home.written(said), doubt and (doubt["kind"], doubt["words"])))
    out["wrong"] = wrong
    return out


if __name__ == "__main__":
    seed = int(sys.argv[2])
    if "whole" not in sys.argv:
        home.Lea._listen, home.Lea.missing = listen, missing
    life = home.Lea(Path(sys.argv[1]), seed=seed)
    start = time.time()
    trainer.Trainer(life).run(3000)
    run = life.state["training"][-1]
    result = {"seed": seed, "heard": "whole" if "whole" in sys.argv else "pieces", "ended": run["ended"],
              "asked": run["asked"], "corrected": run["corrected"], "seconds": round(time.time() - start),
              "exams": [min(e["known_wording"], e["new_wording"]) for e in run["exams"]]}
    print(json.dumps({**result, **evaluate(life, seed)}, ensure_ascii=False, indent=1), flush=True)
