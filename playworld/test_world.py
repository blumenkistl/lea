import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
from brain import Listener  # noqa: E402
from words import Lexicon  # noqa: E402
from world import ACTS, FORMS, MATERIALS, NAMED, SHARED, label, observe, split, trial  # noqa: E402


def test_what_is_examined_was_never_lived_but_everything_about_it_was():
    for seed in range(6):
        lived, never = split(np.random.default_rng([seed, 1]))
        assert len(never) == 27 and not set(lived) & set(never) and len({*lived, *never}) == 108
        for form, material, act in never:
            assert any(p[:2] == (form, material) for p in lived)
            assert any(p[0] == form and p[2] == act for p in lived)
            assert any(p[1] == material and p[2] == act for p in lived)


def test_no_sum_over_act_form_and_material_gives_the_shared_outcomes():
    # away minus stays: a wooden block and a metal ball swap between pushing and water, so the
    # four sums that would have to be above and below zero add up to the same
    rng = np.random.default_rng(0)

    def comes(*pair):
        return SHARED[label(trial(rng, pair), SHARED)]

    assert comes("ball", "metal", "push") == comes("block", "wood", "water") == "away"
    assert comes("block", "wood", "push") == comes("ball", "metal", "water") == "stays"


def test_colour_and_size_never_matter():
    rng = np.random.default_rng(1)
    for pair in ((f, m, a) for f in FORMS for m in MATERIALS for a in ACTS):
        assert len({label(trial(rng, pair), NAMED) for _ in range(8)}) == 1


def test_a_word_is_a_token_and_a_thing_is_named_without_its_act():
    lexicon = Lexicon(0)
    rng = np.random.default_rng(2)
    glass, act = trial(rng, ("ball", "glass", "drop")), trial(rng, ("plate", "wood", "drop"))
    assert len({code.tobytes() for code in lexicon.codes.values()}) == 15
    whole = np.maximum(lexicon.thing([glass]), lexicon.act([act]))
    assert np.array_equal(whole, lexicon.whole([glass]))
    assert not np.array_equal(Lexicon(1).codes["glass"], lexicon.codes["glass"])


def test_a_name_heard_alone_brings_back_what_was_seen_with_it():
    brain = Listener(3, 0, Lexicon(0))
    rng = np.random.default_rng(3)
    for material in ("glass", "wood", "rubber"):
        for form in ("ball", "block"):
            for _ in range(3):
                shown = trial(rng, (form, material, "push"))
                brain.name(shown, brain.lexicon.thing([shown]), act=False)
    asked = trial(rng, ("ball", "glass", "push"))
    back = brain.brain.complete({"words": brain.lexicon.thing([asked])})["eyes"]["material"]
    right = observe([asked])["eyes"]["material"]
    assert float((back * right).sum() / np.linalg.norm(back) / np.linalg.norm(right)) > 0.95
