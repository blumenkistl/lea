"""How near the nearest record of a named and of a never named word lies; no lessons."""

import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from step3c import *  # noqa: F403


def words():
    r = np.random.default_rng(5)
    known = {w for w in WORDS.values()} | {w for s in SAY.values() for w in s}
    out = set()
    for f in FORMS:
        for a in ACTS:
            for k in range(8):
                out |= set(say(trial(r, (f, "wood", a)), k))
    return sorted(out - known)


def go(seed):
    joint_body(4096, 1024)
    home.MIDDLE = 64
    with tempfile.TemporaryDirectory() as d:
        lea = Q(Path(d), seed)
        rng = np.random.default_rng([seed, 1])
        things = [(f, m) for f in FORMS for m in MATERIALS]
        for _ in range(600):
            s = trial(rng, (*things[int(rng.integers(36))], str(rng.choice(ACTS))))
            lea.name(s, s, rng)
        b = lea.brain

        def top(w):
            x = b._bound_rows({"heard": lea.hear(w)}, "complete")
            t = b.bound._taking(b._bound_codes(x)[0])
            return round(max((c for _, c in t), default=0), 2)

        return (
            seed,
            {
                w: top(w)
                for w in [WORDS[n] for n in (*FORMS, *MATERIALS)] + [w for s in SAY.values() for w in s]
            },
            {w: top(w) for w in words()},
        )


for s in (100, 101):
    s, a, b = go(s)
    print(s, "named", a, "\n  never named", b)
