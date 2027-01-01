"""On a copy of a trained Lea: python step3k_asked_too.py LIFE LESSON_RATE"""

import sys, time

sys.path[:0] = [str(__import__("pathlib").Path(__file__).resolve().parents[2])]
import lea as h, trainer as T, numpy as np
from pathlib import Path
from collections import Counter
from curriculum import choose, CATEGORIES, examined, taught, pick
from rephrasing import pairs
from seeing import *

l = h.Lea(Path(sys.argv[1]))
l.training = False
rate = float(sys.argv[2])
t0 = time.time()
never = [trial(np.random.default_rng([1, i]), p) for i, p in enumerate(l.never_lived())]
facts = [f for f in taught(choose(list(CATEGORIES))) if l.holds(f.words, f.before)]
some = pick(np.random.default_rng(2), facts, 40)
pr = [p for p in pairs() if p.held_out and l.holds(p.heard)][:15]


def exam(n):
    o = {}
    for w in range(3):
        o["asked, wording %d%s" % (w, "" if w < 2 else " (never practised)")] = round(
            100 * np.mean([l._next_word(question(t, w), []) == SAID[NAMED[label(t, NAMED)]] for t in never])
        )
    o["seen"] = round(100 * np.mean([l.expects(t)[0]["outcome"] == NAMED[label(t, NAMED)] for t in never]))
    r = np.random.default_rng(3)
    ok = []
    for f in some:
        q = f.question(r)
        s = l.answer(q)
        full = h.in_full(f.words, f.before, q)
        ok.append(h.same(s, f.words) or full is not None and h.same(s, full))
    o["sentences"] = round(100 * np.mean(ok))
    o["rephrased"] = round(100 * np.mean([h.same(l.answer(p.question), p.asked) for p in pr])) if pr else None
    print(rate, n, round(time.time() - t0), "s", o, flush=True)


exam(0)
rng = np.random.default_rng(9)
l.set_lesson_rate(rate)
wrong = Counter()
for n in range(1, 601):
    t = trial(rng, l.lived_pairs[int(rng.integers(len(l.lived_pairs)))])
    word = SAID[NAMED[label(t, NAMED)]]
    q = question(t, int(rng.integers(2)))
    l._still_hears = None
    l._listen(q, [])
    wrong["asked"] += not l._practise_word(word)
    l._still_hears = None
    if n % 2 == 0:
        l.live(trial(rng, l.lived_pairs[int(rng.integers(len(l.lived_pairs)))]), rng)
    if n % 4 == 0:
        f = facts[int(rng.integers(len(facts)))]
        q = f.question(rng)
        wrong["sentence"] += bool(
            l.teach(q, list(f.words), full=h.in_full(f.words, f.before, q), sure=h.SURE)
        )
    if n in (150, 300, 600):
        print(dict(wrong))
        wrong.clear()
        exam(n)
