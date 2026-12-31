import sys, tempfile, time, warnings, copy

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
warnings.simplefilter("ignore")
import run_joint as J
from run_joint import *
from concurrent.futures import ProcessPoolExecutor

SAY = {
    "drop": ("fallen", "fällt", "herunterfällt", "fiel"),
    "push": ("anstoßen", "anstößt", "schiebt", "stößt"),
    "water": ("Wasser", "schwimmen"),
}
QUEST = {
    "drop": "Was passiert , wenn {a} {f} aus {m} herunterfällt ?",
    "push": "Was passiert , wenn man {a4} {f} aus {m} anstößt ?",
    "water": "Was passiert , wenn man {a4} {f} aus {m} ins Wasser legt ?",
}
ART = {
    "ball": ("eine", "eine"),
    "egg": ("ein", "ein"),
    "roller": ("eine", "eine"),
    "block": ("ein", "einen"),
    "plate": ("ein", "einen"),
    "stick": ("ein", "einen"),
}


def question(t):
    a, a4 = ART[t.form]
    return QUEST[t.act].format(a=a, a4=a4, f=WORDS[t.form], m=WORDS[t.material]).split()


class P(Pupil):
    ownstart = True

    def hear(self, word):
        return self._heard(word)[:, :HEARD]

    def turn(self, b):
        b.act(self._own_voice([]), greedy=True)
        x = np.zeros((1, home.INPUTS))
        x[0, home.TURN] = 1
        b.act(x, greedy=True)

    def name(self, t, told, rng):
        seen = observe([t])
        for sense, w in (
            ("eyes", WORDS[told.form]),
            ("eyes", WORDS[told.material]),
            ("act", str(rng.choice(SAY[told.act]))),
        ):
            self._alone()
            self.brain.act({sense: seen[sense], "heard": self.hear(w)}, greedy=True)

    def seq(self, b, t):
        s = observe([t])
        b.reset()
        b.act({"eyes": s["eyes"]}, greedy=True)
        b.act({"act": s["act"]}, greedy=True)
        self.turn(b)

    def live(self, t):
        target = np.eye(4)[home.spelling(self._spell(WORDS[NAMED[label(t, NAMED)]]))].reshape(1, -1)
        self.seq(self.brain, t)
        self.brain.lesson(home.SILENCE, targets=target)
        self._still_hears = None

    def said(self, b):
        c = np.asarray(b.act(home.SILENCE, greedy=True)).reshape(-1)
        return self._by_spelling.get(int(np.ravel_multi_index(tuple(c), (4,) * 8)))

    def exam(self, ts, how):
        b = copy.deepcopy(self.brain)
        ok = 0
        ev = 0
        for t in ts:
            if how == "seen":
                self.seq(b, t)
            else:
                b.reset()
                for w in [WORDS[t.form], WORDS[t.material], SAY[t.act][0]] if how == "words" else question(t):
                    b.act({"heard": self.hear(w)}, greedy=True)
                self.turn(b)
            ok += self.said(b) == WORDS[NAMED[label(t, NAMED)]]
        return round(100 * ok / len(ts))


def run(j):
    seed, trials, names, middle = j
    joint_body(4096, 1024)
    home.MIDDLE = middle
    t0 = time.time()
    out = []
    with tempfile.TemporaryDirectory() as d:
        lea = P(Path(d), seed)
        rng = np.random.default_rng([seed, 1])
        lived, never = split(rng)
        things = [(f, m) for f in FORMS for m in MATERIALS]
        ex = [trial(np.random.default_rng([seed, 2]), p) for p in never * 2]
        for i in range(1, trials + 1):
            lea.live(trial(rng, lived[int(rng.integers(len(lived)))]))
            if i <= names:
                s = trial(rng, (*things[int(rng.integers(36))], str(rng.choice(ACTS))))
                lea.name(s, s, rng)
            if i % (trials // 3) == 0:
                out.append((i, {h: lea.exam(ex, h) for h in ("seen", "words", "question")}))
        # what single words bring back
        back = {}
        for w in ("Kugel", "Glas", "fallen", "herunterfällt", "Was", "wenn", "aus", "legt"):
            b = lea.brain.complete({"heard": lea.hear(w)})
            back[w] = [(k, round(float(np.linalg.norm(v)), 1)) for k, v in b["eyes"].items() if v.any()] + (
                ["act", b["act"].round(1).tolist()] if b["act"].any() else []
            )
    return j, out, back, round(time.time() - t0)


if __name__ == "__main__":
    with ProcessPoolExecutor(8) as p:
        for r in p.map(run, [(s, 1200, 400, m) for m in (256, 512) for s in (100, 101)]):
            print(r[0], r[3], "s")
            [print("  ", x) for x in r[1]]
            print("  ", r[2])
