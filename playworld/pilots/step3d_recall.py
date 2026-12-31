"""What one word brings back, by how much of the nearest records must agree; no lessons."""

import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from step3b import *  # noqa: F403
from cadence.bound import BoundRecords as B


def go(seed):
    joint_body(4096, 1024)
    home.MIDDLE = 64
    res = []
    with tempfile.TemporaryDirectory() as d:
        lea = Q(Path(d), seed)
        rng = np.random.default_rng([seed, 1])
        things = [(f, m) for f in FORMS for m in MATERIALS]
        for _ in range(600):
            s = trial(rng, (*things[int(rng.integers(36))], str(rng.choice(ACTS))))
            lea.name(s, s, rng)
        for heads in (8, 16, 32):
            for most in (0.3, 0.5, 0.6, 0.7, 0.8):
                B.HEADS, B.MOST = heads, most
                fun = {
                    w: [k for k, v in lea.brain.complete({"heard": lea.hear(w)})["eyes"].items() if v.any()]
                    for w in ("Was", "wenn", "aus", "passiert", "eine", "?")
                }
                acts = {
                    w: lea.brain.complete({"heard": lea.hear(w)})["act"].any()
                    for w in ("Kugel", "Glas", "Was", "aus")
                }
                good = sum(
                    int(
                        np.argmax(lea.brain.complete({"heard": lea.hear(w)})["act"][0]) == ACTS.index(a)
                        and lea.brain.complete({"heard": lea.hear(w)})["act"].any()
                    )
                    for a in ACTS
                    for w in SAY[a]
                )
                eyes = {
                    w: [k for k, v in lea.brain.complete({"heard": lea.hear(w)})["eyes"].items() if v.any()]
                    for w in ("fallen", "Wasser")
                }
                res.append(
                    (
                        heads,
                        most,
                        recall(lea),
                        "acts",
                        good,
                        "of 10",
                        "function words",
                        fun,
                        "act from",
                        [k for k, v in acts.items() if v],
                        "eyes from verbs",
                        eyes,
                    )
                )
    return seed, res


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as p:
        for s, r in p.map(go, (100, 101)):
            print(s)
            [print("  ", *x) for x in r]
