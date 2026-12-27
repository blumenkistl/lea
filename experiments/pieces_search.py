"""Which pieces of words help Lea's search? The library's search rule alone, without a brain.

A heard word is one entry of a record; here its pieces are heard as entries of their own. The rule is
that of ``longterm_distinct=.1``, ``longterm_match=.5`` and ``longterm_best``: an entry weighs
log((n + 1) / (records holding it + 1)), a cue keeps entries of a tenth of its heaviest weight, and
the record holding most of it is read, the latest among equals.

    .venv/bin/python experiments/pieces_search.py
"""

from __future__ import annotations

import math
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from curriculum import CATEGORIES, choose  # noqa: E402
from knowledge import tokenize  # noqa: E402

FOLD = str.maketrans({"ä": "a", "ö": "o", "ü": "u", "ß": "s"})
# word forms a person would use for words of the knowledge: (in Lea's sentences, in the question)
FORMS = [("Hauptstadt", "Hauptstädte"), ("Hauptstadt", "Haupstadt"), ("Währung", "Währungen"),
         ("Amtssprache", "Amtssprachen"), ("Kontinent", "Kontinente"), ("Stadt", "Städte"),
         ("Berg", "Berge"), ("Insel", "Inseln"), ("Fluss", "Flüsse"), ("Gemälde", "Gemäldes"),
         ("Buch", "Buches"), ("Film", "Filme"), ("Symbol", "Symbole"), ("chemische", "chemisches"),
         ("Ordnungszahl", "Ordnungszahlen"), ("geboren", "geborn"), ("Beruf", "Berufe"),
         ("Schriftsteller", "Schriftstellern"), ("Physiker", "Physikern"), ("mündet", "münden")]


def grams(word: str, n: int, edges: bool) -> set[str]:
    word = f"<{word}>" if edges else word
    return {word[i:i + n] for i in range(max(1, len(word) - n + 1))}


def every_other(word: str, n: int) -> set[str]:
    """Half as many pieces: from both ends inwards, so that either end stays recognisable."""
    word = f"<{word}>"
    last = max(0, len(word) - n)
    return {word[i:i + n] for i in {*range(0, last // 2 + 1, 2), *range(last, last // 2, -2)}}


def fold(word: str) -> str:
    return word.lower().translate(FOLD)


HEARD = {
    "whole words (now)": lambda w: {w.lower()},
    "+ first 5 letters": lambda w: {w.lower(), "^" + fold(w)[:5]},
    "+ first 4 letters": lambda w: {w.lower(), "^" + fold(w)[:4]},
    "+ pieces of 3": lambda w: {w.lower(), *grams(fold(w), 3, True)},
    "+ pieces of 4": lambda w: {w.lower(), *grams(fold(w), 4, True)},
    "+ pieces of 5": lambda w: {w.lower(), *grams(fold(w), 5, True)},
    "+ first 4 and last 4": lambda w: {w.lower(), "^" + fold(w)[:4], fold(w)[-4:] + "$"},
    "+ first 5 and last 5": lambda w: {w.lower(), "^" + fold(w)[:5], fold(w)[-5:] + "$"},
    "+ every 2nd of 5": lambda w: {w.lower(), *every_other(fold(w), 5)},
    "+ every 2nd of 4": lambda w: {w.lower(), *every_other(fold(w), 4)},
    "+ of 5, long words": lambda w: {w.lower(), *(grams(fold(w), 5, True) if len(w) > 3 else ())},
    "pieces of 4 only": lambda w: grams(fold(w), 4, True),
}


class Search:
    def __init__(self, facts: list, heard) -> None:
        self.heard, self.facts, self.holding = heard, facts, defaultdict(list)
        sizes = []
        for i, fact in enumerate(facts):
            entries = set().union(*(heard(w) for w in fact.words))
            sizes.append(sum(len(heard(w)) for w in fact.words))
            for entry in entries:
                self.holding[entry].append(i)
        self.moments = float(np.mean(sizes))
        self.weight = {e: math.log((len(facts) + 1) / (len(at) + 1)) for e, at in self.holding.items()}

    def find(self, question: list[str]) -> tuple | None:
        cue = {e for w in question for e in self.heard(w) if e in self.weight}
        if not cue:
            return None
        least = 0.1 * max(self.weight[e] for e in cue)
        cue = {e for e in cue if self.weight[e] >= least}
        shares: Counter = Counter()
        for e in cue:
            for i in self.holding[e]:
                shares[i] += self.weight[e]
        best = max(shares.values())
        if best < 0.5 * sum(self.weight[e] for e in cue):
            return None
        return self.facts[max(i for i, s in shares.items() if s > best - 1e-9)].words


def typo(word: str, rng: np.random.Generator) -> str:
    """One letter left out, doubled or swapped, not the first one."""
    at, kind = int(rng.integers(1, len(word) - 1)), int(rng.integers(3))
    return (word[:at] + word[at + 1:] if kind == 0 else word[:at] + word[at] + word[at:] if kind == 1
            else word[:at] + word[at + 1] + word[at] + word[at + 2:])


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    facts = choose(list(CATEGORIES))
    asked = [(tokenize(q), f.words) for f in (facts[int(i)] for i in rng.permutation(len(facts))[:1500])
             for q in [str(rng.choice(f.questions))]]
    changed = {"clean": asked, "typo in the rarest word": [], "typo in another word": [], "word form": []}
    held = Counter(w.lower() for f in facts for w in f.words)
    forms = {a.lower(): b for a, b in FORMS}
    for words, right in asked:
        long = [i for i, w in enumerate(words) if len(w) >= 5 and w.lower() in held]
        if long:
            rare = min(long, key=lambda i: held[words[i].lower()])
            for name, places in (("typo in the rarest word", [rare]),
                                 ("typo in another word", [i for i in long if i != rare])):
                if places:
                    i = int(rng.choice(places))
                    changed[name].append(([*words[:i], typo(words[i], rng), *words[i + 1:]], right))
        if any(w.lower() in forms for w in words):
            changed["word form"].append(([forms.get(w.lower(), w) for w in words], right))
    print(f"{len(facts)} sentences; share of questions that find the right one\n")
    for name, heard in HEARD.items():
        search, start = Search(facts, heard), time.time()
        row = {k: np.mean([search.find(q) == right for q, right in v]) for k, v in changed.items()}
        print(f"{name:20} entries a sentence {search.moments:5.1f} | "
              + " | ".join(f"{k} {100 * v:5.1f}" for k, v in row.items()), f"| {time.time() - start:.0f}s")
