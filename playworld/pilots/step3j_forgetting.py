import sys, tempfile

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import run_asked as A, run_joint as J
from pathlib import Path

np = A.np
home = A.home
from world import FORMS, MATERIALS, ACTS, trial

J.joint_body(4096, 1024, **A.SCENE)
home.MIDDLE = 64
with tempfile.TemporaryDirectory() as d:
    lea = A.Listener(Path(d), 100)
    rng = np.random.default_rng(1)
    s = lea.brain.bound.store
    toys = {(f, m): trial(rng, (f, m, "drop")) for f in FORMS for m in MATERIALS}
    import dataclasses

    for _ in range(600):
        f, m = str(rng.choice(list(FORMS))), str(rng.choice(list(MATERIALS)))
        a = str(rng.choice(ACTS))
        t = dataclasses.replace(toys[f, m], act=a)
        lea.name(t, t)
    print("records", s.count, "kept for good", int(s.kept[: s.count].sum()))
    calls = [0]
    act = type(lea.brain).act

    def counted(self, *a, **k):
        calls[0] += 1
        return act(self, *a, **k)

    type(lea.brain).act = counted
    for _ in range(40):
        lea.live(trial(rng, ("ball", "glass", "drop")))
    print("moments a trial", calls[0] / 40)
    calls[0] = 0
    lea.hear_sentence("Die Stadt Baku liegt in Aserbaidschan .".split(), "user")
    print("moments a sentence read", calls[0])
    calls[0] = 0
    lea.teach(
        "In welchem Land liegt die Stadt Baku ?".split(), "Die Stadt Baku liegt in Aserbaidschan .".split()
    )
    print("a question", calls[0])

    def ok():
        n = 0
        for f in (*FORMS, *MATERIALS):
            b = lea.brain.complete({"heard": lea._hears(A.WORDS[f])})["eyes"]
            n += bool(b["shape" if f in FORMS else "material"].any())
        return n

    def scene(t, k):
        lea._still_hears = None
        lea._next_word(A.question(t, k), [])
        a = lea.brain._scene[0]
        lea._sees(t, False)
        b = lea.brain._scene[0]
        return [
            float(a[x:y] @ b[x:y] / max(np.linalg.norm(a[x:y]) * np.linalg.norm(b[x:y]), 1e-9))
            for x, y in lea.brain.bound.staying
        ]

    for k in range(4):
        print(
            "scene shape material act",
            np.mean([scene(trial(rng, (f, m, ACTS[i % 3])), i) for i, (f, m) in enumerate(toys)], 0).round(2),
        )
        print(
            k * 20000,
            "idle moments: words that bring a thing back",
            ok(),
            "of 12, gone",
            int(s.gone[: s.count].sum()),
            "of",
            s.count,
        )
        for _ in range(20000):
            s.moment()
