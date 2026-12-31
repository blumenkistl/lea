"""How much the held message has in common when a thing is seen and when it is heard; no lessons."""

import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from step3c import *  # noqa: F403
from cadence.bound import BoundRecords as B

B.MATCH, B.HEADS, B.MOST = 0.45, 16, 0.7
joint_body(4096, 1024)
home.MIDDLE = 64
with tempfile.TemporaryDirectory() as d:
    lea = Q(Path(d), 100)
    rng = np.random.default_rng(1)
    things = [(f, m) for f in FORMS for m in MATERIALS]
    for _ in range(600):
        s = trial(rng, (*things[int(rng.integers(36))], str(rng.choice(ACTS))))
        lea.name(s, s, rng)
    m = lea.brain.message
    same, other = [], []

    def seen(t):
        s = observe([t])
        lea.brain.reset()
        lea.brain.act({"eyes": s["eyes"]}, greedy=True)
        lea.brain.act({"act": s["act"]}, greedy=True)
        return m.trace[0].copy()

    def heard(t):
        lea.brain.reset()
        for w in (WORDS[t.form], WORDS[t.material], SAY[t.act][0]):
            lea.brain.act({"heard": lea.hear(w)}, greedy=True)
        return m.trace[0].copy()

    ts = [trial(rng, (f, k, str(rng.choice(ACTS)))) for f, k in things]
    S, H = [seen(t) for t in ts], [heard(t) for t in ts]
    S2 = [seen(trial(rng, t.pair)) for t in ts]
    print("units on", S[0].sum(), H[0].sum())
    print("seen twice, same pair", np.mean([a @ b for a, b in zip(S, S2)]))
    print(
        "seen and heard, same pair",
        np.mean([a @ b for a, b in zip(S, H)]),
        "; another pair",
        np.mean([S[i] @ H[(i + 7) % 36] for i in range(36)]),
    )
