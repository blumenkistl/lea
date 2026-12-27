"""Trial: does Lea tell several sentences about one subject? Cadence and ``lea.py`` are unchanged.

    .venv/bin/python experiments/telling.py LIFE [practice]     # LIFE: a copy of a trained life

The reader tells a subject's sentences one after another, in a ring. While Lea says the second, she
still hears the first as her own voice, in one moment, and every record holds that moment too. Asked
"Erzähl mir etwas über ...", she says a sentence, hears it as what she has just told, and goes on.
What stops her comes from outside: she has said a sentence before, or she babbles. A subject with
one sentence only is followed by another full stop, which ends the telling as well.
"""

from __future__ import annotations

import json
import os
import sys
from collections import defaultdict
from pathlib import Path

for name in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(name, "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np  # noqa: E402

import lea as home  # noqa: E402
from knowledge import FOLDER, SHORT, tokenize  # noqa: E402

LONGEST_RING = 5
STOP = home.STOP


class Teller(home.Lea):
    told: tuple[str, ...] = ()  # the sentence she has just said

    def _listen(self, words, said, then=None):
        if not self.told:
            return super()._listen(words, said, then)
        x = np.zeros((1, home.INPUTS))
        for word in self.told:
            x[0, home.OWN + home.fx.form("own told " + word.lower())] = 1.0
        turn = np.zeros((1, home.INPUTS))
        turn[0, home.TURN] = 1.0
        self.brain.reset()
        for moment in [*map(self._heard, words), x, self._own_voice([*self.told, *said]), turn]:
            self.brain.act(moment, greedy=True)
        if then is not None:
            self.brain.act(self._heard(then), greedy=True)

    def hear_ring(self, ring: list[tuple[str, ...]]) -> None:
        if len(ring) == 1:
            self.told = ring[0]
            self._listen(list(ring[0]), [], STOP)
        else:
            for before, now in zip(ring[-1:] + ring[:-1], ring, strict=True):
                self.told = before
                for i, word in enumerate(now):
                    self._listen(list(now), list(now[:i]), word)
        self.told = ()

    def tell(self, question: list[str]) -> list[list[str | None]]:
        out: list[list[str | None]] = []
        self.told = ()
        while len(out) < 2 * LONGEST_RING:
            said: list[str | None] = []
            while len(said) < home.LONGEST and (not said or said[-1] not in (STOP, None)):
                said.append(self._next_word(question, said))
            if said == [STOP] or said in out:
                break
            out.append(said)
            if said[-1] is None:
                break
            self.told = tuple(said)
        self.told = ()
        return out

    def practise(self, question: list[str], ring: list[tuple[str, ...]]) -> int:
        wrong = 0
        for before, now in zip(ring, ring[1:] + ring[:1], strict=True):
            self.told = before
            wrong += len(self.teach(question, list(now)))
        self.told = ()
        return wrong


def subjects() -> tuple[dict, dict]:
    """The sentences by subject: those with several, and those with one."""
    raw = json.loads((FOLDER / "raw" / "wikidata.json").read_text(encoding="utf-8"))
    names = {r["id"]: SHORT.get(r["subject"], r["subject"]) for rows in raw.values() for r in rows}
    groups, seen = defaultdict(list), set()
    for path in sorted(FOLDER.glob("*.json")):
        for fact in json.loads(path.read_text(encoding="utf-8"))["facts"]:
            words = tuple(tokenize(fact["sentence"].replace("*", "")))
            if path.stem == "basics":
                name = fact["questions"][2].removeprefix("Erzähl mir etwas über ").removesuffix(" .")
            elif "wikidata" in fact and (fact["wikidata"], fact["topic"]) not in seen:
                seen.add((fact["wikidata"], fact["topic"]))  # one of the two wordings of a work
                name = names[fact["wikidata"]]
            else:
                continue
            groups[name].append(words)
    several = {n: g[:LONGEST_RING] for n, g in groups.items() if len(g) > 1}
    return several, {n: g for n, g in groups.items() if len(g) == 1}


def self_case(lea: Teller, word: str) -> str | None:
    return None if word == "…" else word if not home.is_word(word) else lea._written(word)


def score(lea: Teller, some: dict) -> dict:
    kept = {tuple(w.lower() for w in s["words"]) for s in lea.state["sentences"]}
    rows, shown = [], []
    for name, ring in some.items():
        out = [tuple((w or "…").lower() for w in s) for s in lea.tell(["Erzähl", "mir", "etwas", "über",
                                                                    *tokenize(name), "."])]
        want = {tuple(w.lower() for w in s) for s in ring}
        about = {w.lower() for w in tokenize(name)} - set(home.GRAMMAR)
        good = [s for s in out if s in kept and about <= set(s)]
        rows.append((len(good) == len(out) > 0, len(good) == len(out) >= len(want), len(good),
                     sum(s in kept and s not in good for s in out), sum(s not in kept for s in out)))
        shown.append(name + ": " + " | ".join(home.written([self_case(lea, w) for w in s]) for s in out))
    a = np.array(rows, float).mean(0)
    return {"all right and about it": round(100 * a[0], 1), "and as many as the ring": round(100 * a[1], 1),
            "right sentences each": round(a[2], 2), "off the subject": round(a[3], 2),
            "broken": round(a[4], 2),
            "shown": [x for x, r in zip(shown, rows, strict=True) if not r[0]][:14] + shown[:6]}


if __name__ == "__main__":
    teller = Teller(Path(sys.argv[1]))
    several, single = subjects()
    rng = np.random.default_rng(7)
    everything = {**several, **single}
    held = {tuple(w.lower() for w in s["words"]) for s in teller.state["sentences"]}
    everything = {n: g for n, g in everything.items()
                  if all(tuple(w.lower() for w in s) in held for s in g)}
    several = {n: g for n, g in everything.items() if len(g) > 1}
    single = {n: g for n, g in everything.items() if len(g) == 1}
    before = teller.brain.longterm.stores[0].count
    for ring in everything.values():
        teller.hear_ring(ring)
    names = [list(several)[int(i)] for i in rng.permutation(len(several))]
    exam, lessons = names[:60], names[60:]
    alone = [list(single)[int(i)] for i in rng.permutation(len(single))[:40]]
    result = {"life": sys.argv[1][-6:], "several": len(several), "single": len(single),
              "records": [int(before), int(teller.brain.longterm.stores[0].count)]}
    for step in range(3 if "practice" in sys.argv else 1):
        if step:
            for name in lessons[60 * (step - 1): 60 * step]:
                teller.practise(["Erzähl", "mir", "etwas", "über", *tokenize(name), "."], several[name])
        result[f"after {60 * step} subjects practised"] = {
            "several": score(teller, {n: several[n] for n in exam}),
            "single": score(teller, {n: single[n] for n in alone})}
    print(json.dumps(result, ensure_ascii=False, indent=1), flush=True)
