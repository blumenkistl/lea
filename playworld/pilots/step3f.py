"""As step3c, with a stricter read of the bound records; also with things looked at part by part."""

import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from step3c import *  # noqa: F403
from cadence.bound import BoundRecords as B


class G(Q):
    def glance(self, t, r):
        """The parts of a thing and the act, seen one after another in any order."""
        s = observe([t])
        self.brain.reset()
        looks = [
            {"eyes": {k: v if k == f else np.zeros_like(v) for k, v in s["eyes"].items()}} for f in s["eyes"]
        ] + [{"act": s["act"]}]
        for i in r.permutation(len(looks)):
            self.brain.act(looks[int(i)], greedy=True)
        self.turn(self.brain)
        self.brain.lesson(
            home.SILENCE,
            targets=np.eye(4)[home.spelling(self._spell(WORDS[NAMED[label(t, NAMED)]]))].reshape(1, -1),
        )
        self._still_hears = None


def run4(j):
    seed, arm, asked = j
    B.MATCH, B.HEADS, B.MOST = 0.45, 16, 0.7
    joint_body(4096, 1024)
    home.MIDDLE = 256
    t0 = time.time()
    out = []
    with tempfile.TemporaryDirectory() as d:
        lea = G(Path(d), seed)
        rng = np.random.default_rng([seed, 1])
        lived, never = split(rng)
        things = [(f, m) for f in FORMS for m in MATERIALS]
        r2 = np.random.default_rng([seed, 2])
        kind = np.random.default_rng([seed, 3])
        r4 = np.random.default_rng([seed, 4])
        ex = [trial(r2, p) for p in never * 2 if p[1] not in HELD]
        only = [
            trial(r2, (f, m, a))
            for _ in range(2)
            for f in FORMS
            for m, a in (("china", "drop"), ("cork", "water"))
        ]
        askable = [p for p in lived if p[1] not in HELD]

        def target(t):
            return np.eye(4)[home.spelling(lea._spell(WORDS[NAMED[label(t, NAMED)]]))].reshape(1, -1)

        def mk(ks):
            c = iter(range(10**6))
            return lambda t: say(t, ks[next(c) % len(ks)])

        for i in range(1, 1601):
            if asked and i % 2 == 0:
                t = trial(rng, askable[int(rng.integers(len(askable)))])
                k = int(kind.integers(6))
                lea.brain.reset()
                for w in say(t, k):
                    lea.brain.act({"heard": lea.hear(w)}, greedy=True)
                lea.turn(lea.brain)
                lea.brain.lesson(home.SILENCE, targets=target(t))
                lea._still_hears = None
            else:
                t = trial(rng, lived[int(rng.integers(len(lived)))])
                if arm == "glances" and r4.random() < 0.5:
                    lea.glance(t, r4)
                else:
                    lea.live(t)
            if i <= 600:
                s = trial(rng, (*things[int(rng.integers(36))], str(rng.choice(ACTS))))
                lea.name(s, s, rng)
            if i % 800 == 0:
                out.append(
                    (
                        i,
                        {
                            "seen": lea.exam(ex, "seen"),
                            "three words": lea.exam(ex, "words"),
                            "known wording": lea.ask_exam(ex, mk(range(6))),
                            "new wording": lea.ask_exam(ex, mk((6, 7))),
                            "held seen": lea.exam(only, "seen"),
                            "held asked": lea.ask_exam(only, mk(range(6))),
                        },
                    )
                )
        fun = {
            w: [k for k, v in lea.brain.complete({"heard": lea.hear(w)})["eyes"].items() if v.any()]
            for w in ("Was", "wenn", "aus", "eine", "passiert")
        }
        return j, out, recall(lea), fun, round(time.time() - t0)


if __name__ == "__main__":
    with ProcessPoolExecutor(8) as p:
        for r in p.map(
            run4, [(s, a, q) for a in ("whole", "glances") for q in (False, True) for s in (100, 101)]
        ):
            print(r[0], r[4], "s", r[2], r[3])
            [print("  ", x) for x in r[1]]
