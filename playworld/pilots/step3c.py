import os, sys

sys.path.insert(0, os.path.dirname(__file__))
from step3b import *

T = {
    "drop": [
        "Was passiert , wenn {a} {f} aus {m} herunterfällt ?",
        "{A} {f} aus {m} fällt herunter . Was passiert ?",
        "Was geschieht , wenn man {a4} {f} aus {m} fallen lässt ?",
        "Jemand lässt {a4} {f} aus {m} fallen . Was geschieht dann ?",
        "Wenn {a} {f} aus {m} fällt , was passiert dann ?",
        "Was macht {a} {f} aus {m} , wenn man sie fallen lässt ?",
        "Was passiert mit einem Ding aus {m} , wenn {a} {f} fällt ?",
        "{A} {f} aus {m} fällt . Was geschieht ?",
    ],
    "push": [
        "Was passiert , wenn man {a4} {f} aus {m} anstößt ?",
        "Jemand stößt {a4} {f} aus {m} an . Was passiert ?",
        "Was geschieht , wenn {a} {f} aus {m} angestoßen wird ?",
        "Man stößt {a4} {f} aus {m} an . Was geschieht dann ?",
        "Wenn man {a4} {f} aus {m} anstößt , was passiert dann ?",
        "Was macht {a} {f} aus {m} , wenn man sie anstößt ?",
        "Jemand hat {a4} {f} aus {m} angestoßen . Was passiert dann ?",
        "{A} {f} aus {m} wird angestoßen . Was geschieht ?",
    ],
    "water": [
        "Was passiert , wenn man {a4} {f} aus {m} ins Wasser legt ?",
        "{A} {f} aus {m} fällt ins Wasser . Was passiert ?",
        "Was geschieht , wenn {a} {f} aus {m} ins Wasser kommt ?",
        "Jemand legt {a4} {f} aus {m} ins Wasser . Was geschieht dann ?",
        "Wenn {a} {f} aus {m} ins Wasser fällt , was passiert dann ?",
        "Was macht {a} {f} aus {m} im Wasser ?",
        "Man legt {a4} {f} aus {m} ins Wasser . Was passiert dann ?",
        "{A} {f} aus {m} liegt im Wasser . Was geschieht ?",
    ],
}


def say(t, k):
    a, a4 = ART[t.form]
    return T[t.act][k].format(a=a, A=a.capitalize(), a4=a4, f=WORDS[t.form], m=WORDS[t.material]).split()


HELD = ("china", "cork")  # never asked about: only seen and named


def run3(j):
    seed, arm = j
    joint_body(4096, 1024)
    home.MIDDLE = 256
    t0 = time.time()
    out = []
    with tempfile.TemporaryDirectory() as d:
        lea = Q(Path(d), seed)
        rng = np.random.default_rng([seed, 1])
        lived, never = split(rng)
        things = [(f, m) for f in FORMS for m in MATERIALS]
        r2 = np.random.default_rng([seed, 2])
        ex = [trial(r2, p) for p in never * 2 if p[1] not in HELD]
        only = [
            trial(r2, (f, m, a))
            for _ in range(2)
            for f in FORMS
            for m, a in (("china", "drop"), ("cork", "water"))
        ]
        askable = [p for p in lived if p[1] not in HELD]
        kind = np.random.default_rng([seed, 3])

        def target(t):
            return np.eye(4)[home.spelling(self_(WORDS[NAMED[label(t, NAMED)]]))].reshape(1, -1)

        self_ = lea._spell
        for i in range(1, 1601):
            if i % 2:
                if arm != "questions only":
                    lea.live(trial(rng, lived[int(rng.integers(len(lived)))]))
            else:
                t = trial(rng, askable[int(rng.integers(len(askable)))])
                k = int(kind.integers(6))
                lea.brain.reset()
                for w in say(t, k):
                    lea.brain.act({"heard": lea.hear(w)}, greedy=True)
                lea.turn(lea.brain)
                lea.brain.lesson(home.SILENCE, targets=target(t))
                lea._still_hears = None
            if arm == "both, named" and i <= 600:
                s = trial(rng, (*things[int(rng.integers(36))], str(rng.choice(ACTS))))
                lea.name(s, s, rng)
            if i % 800 == 0:
                n = [0]

                def mk(ks):
                    c = iter(range(10**6))
                    return lambda t: say(t, ks[next(c) % len(ks)])

                out.append(
                    (
                        i,
                        {
                            "seen": lea.exam(ex, "seen"),
                            "known wording": lea.ask_exam(ex, mk(range(6))),
                            "new wording": lea.ask_exam(ex, mk((6, 7))),
                            "held seen": lea.exam(only, "seen"),
                            "held asked": lea.ask_exam(only, mk(range(6))),
                        },
                    )
                )
        return j, out, round(time.time() - t0)


if __name__ == "__main__":
    with ProcessPoolExecutor(6) as p:
        for r in p.map(
            run3, [(s, a) for a in ("both, named", "both, not named", "questions only") for s in (100, 101)]
        ):
            print(r[0], r[2], "s")
            [print("  ", x) for x in r[1]]
