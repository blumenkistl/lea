import importlib.util, os, sys

sys.path.insert(0, os.path.dirname(__file__))
from step3 import *

NEWQ = {
    "drop": "{A} {f} aus {m} fällt auf den Boden . Was geschieht ?",
    "push": "Jemand stößt {a4} {f} aus {m} an . Was geschieht ?",
    "water": "{A} {f} aus {m} liegt im Wasser . Was geschieht ?",
}


def newq(t):
    a, a4 = ART[t.form]
    return NEWQ[t.act].format(A=a.capitalize(), a4=a4, f=WORDS[t.form], m=WORDS[t.material]).split()


class Q(P):
    def tell(self, t, see):
        self.brain.reset()
        for w in question(t):
            self.brain.act({"heard": self.hear(w)}, greedy=True)
        if see:
            s = observe([t])
            self.brain.act({"eyes": s["eyes"]}, greedy=True)
            self.brain.act({"act": s["act"]}, greedy=True)
        self.turn(self.brain)
        target = np.eye(4)[home.spelling(self._spell(WORDS[NAMED[label(t, NAMED)]]))].reshape(1, -1)
        self.brain.lesson(home.SILENCE, targets=target)
        self._still_hears = None

    def ask_exam(self, ts, make):
        b = copy.deepcopy(self.brain)
        ok = 0
        for t in ts:
            b.reset()
            for w in make(t):
                b.act({"heard": self.hear(w)}, greedy=True)
            self.turn(b)
            ok += self.said(b) == WORDS[NAMED[label(t, NAMED)]]
        return round(100 * ok / len(ts))


def recall(lea):
    r = np.random.default_rng(9)
    proto = {}
    for f in FORMS:
        for m in MATERIALS:
            for a in ACTS:
                proto[f, m, a] = observe([trial(r, (f, m, a))])

    def near(v, field, ix):
        g = {}
        for k, o in proto.items():
            g.setdefault(k[ix], []).append(o["eyes"][field][0])
        return max(g, key=lambda k: float(np.mean(g[k], 0) @ v / np.linalg.norm(np.mean(g[k], 0))))

    out = {}
    for names, field, ix in ((FORMS, "shape", 0), (MATERIALS, "material", 1)):
        hit = other = 0
        for n in names:
            b = lea.brain.complete({"heard": lea.hear(WORDS[n])})["eyes"]
            hit += bool(b[field].any()) and near(b[field][0], field, ix) == n
            other += bool(b["material" if field == "shape" else "shape"].any())
        out[field] = f"{hit}/6 right, {other}/6 bring the other field too"
    return out


def run2(j):
    seed, arm, names = j
    joint_body(4096 if arm != "no records" else 4096, 1024)
    home.MIDDLE = 256
    t0 = time.time()
    out = []
    with tempfile.TemporaryDirectory() as d:
        lea = Q(Path(d), seed)
        rng = np.random.default_rng([seed, 1])
        lived, never = split(rng)
        things = [(f, m) for f in FORMS for m in MATERIALS]
        ex = [trial(np.random.default_rng([seed, 2]), p) for p in never * 2]
        for i in range(1, 1201):
            t = trial(rng, lived[int(rng.integers(len(lived)))])
            if arm == "seen" or i % 2:
                lea.live(t)
            else:
                lea.tell(t, arm == "asked, then seen")
            if i <= names:
                s = trial(rng, (*things[int(rng.integers(36))], str(rng.choice(ACTS))))
                lea.name(s, s, rng)
            if i % 400 == 0:
                out.append(
                    (
                        i,
                        {
                            "seen": lea.exam(ex, "seen"),
                            "question": lea.ask_exam(ex, question),
                            "new wording": lea.ask_exam(ex, newq),
                        },
                    )
                )
        return j, out, recall(lea) if names else None, round(time.time() - t0)


if __name__ == "__main__":
    with ProcessPoolExecutor(10) as p:
        for r in p.map(
            run2,
            [
                (s, a, n)
                for a, n in (("seen", 400), ("asked", 400), ("asked", 0), ("asked, then seen", 400))
                for s in (100, 101)
            ],
        ):
            print(r[0], r[3], "s", r[2])
            [print("  ", x) for x in r[1]]
