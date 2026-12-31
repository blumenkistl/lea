"""As step3f, and what a moment sees or brings back stays before the brain until the episode ends
or something newer takes its place (the scene). Patched here; no option of the library yet."""

import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from step3f import *  # noqa: F403
import step3f
from cadence.generic import Brain as Cadence

LEA_BRAIN = home.Brain  # before ``joint_body`` wraps it
_complete, _reset = Cadence._bound_complete, Cadence.reset


def complete(self, given):
    filled = _complete(self, given)
    scene = getattr(self, "_scene", None)
    if scene is None or scene.shape != filled.shape:
        scene = np.zeros_like(filled)
    scene = scene.copy()
    for field, (a, b) in self.bound.fields.items():
        if not field.startswith(("eyes/", "act")):
            continue
        new = filled[:, a:b].any(axis=1)
        scene[new, a:b] = filled[new, a:b]
        filled[:, a:b] = scene[:, a:b]
    self._scene = scene
    # the moment's own record still binds only what the senses gave
    self._bound_given = (filled.copy(), np.array(given, dtype=float))
    return filled


def reset(self, *args, **settings):
    self._scene = None
    return _reset(self, *args, **settings)


def go(j):
    seed, arm, asked, named = j
    home.Brain = LEA_BRAIN
    Cadence._bound_complete, Cadence.reset = complete, reset
    if not named:
        step3f.G.name = lambda self, *a: None
    return j, *step3f.run4((seed, arm, asked))[1:]


if __name__ == "__main__":
    # the question ends with the whole scene before it
    Cadence._bound_complete, Cadence.reset = complete, reset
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
        cos = []
        for f, m in things:
            t = trial(rng, (f, m, str(rng.choice(ACTS))))
            lea.brain.reset()
            for w in question(t):
                lea.brain.act({"heard": lea.hear(w)}, greedy=True)
            lea.turn(lea.brain)
            a = lea.brain._scene[0]
            lea.seq(lea.brain, t)
            b = lea.brain._scene[0]
            cos.append(
                [
                    float(a[x:y] @ b[x:y] / max(np.linalg.norm(a[x:y]) * np.linalg.norm(b[x:y]), 1e-9))
                    for x, y in (lea.brain.bound.fields[k] for k in ("eyes/shape", "eyes/material", "act"))
                ]
            )
        print(
            "scene heard against seen, cosine of shape, material, act:",
            np.mean(cos, 0).round(2),
            "least",
            np.min(cos, 0).round(2),
            flush=True,
        )
    with ProcessPoolExecutor(10) as p:
        for r in p.map(
            go,
            [
                (s, a, q, n)
                for a, q, n in (
                    ("whole", False, True),
                    ("whole", True, True),
                    ("glances", False, True),
                    ("glances", True, True),
                    ("whole", True, False),
                )
                for s in (100, 101)
            ],
        ):
            print(r[0], r[4], "s", r[2], r[3])
            [print("  ", x) for x in r[1]]
