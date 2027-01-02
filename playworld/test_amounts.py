import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amounts import HELD, PLACES, PRACTISED, Amounts, dots  # noqa: E402
from play import PlayError  # noqa: E402


def test_the_exam_asks_what_practice_never_shows():
    assert len(PRACTISED) == 80 and len(HELD) == 20 and not {*PRACTISED} & {*HELD}
    assert all((b, a) in HELD for a, b in HELD)
    assert {a + b for a, b in PRACTISED} == set(range(19))


def test_dots_keep_the_amount_and_change_their_places():
    rng = np.random.default_rng(0)
    first, second = dots([(3, 9)], rng), dots([(3, 9)], rng)
    assert not np.array_equal(first, second)
    for x in (first, second):
        assert x.reshape(2, PLACES).sum(1).tolist() == [3, 9]


def test_it_practises_answers_and_goes_on_after_a_restart(tmp_path):
    amounts = Amounts(tmp_path)
    amounts.practise(3000)
    with pytest.raises(PlayError):
        amounts.ask(1, 2)
    with pytest.raises(PlayError):
        amounts.practise(1)
    amounts.thread.join()
    status = amounts.status()
    assert status["problem"] is None and status["sums"] == 3000 and not status["running"]
    assert status["exams"][-1]["practised"] > 0.1  # twice as good as guessing; more takes far longer
    answer = amounts.ask(4, 5)
    assert [len(side) for side in answer["dots"]] == [4, 5] and answer["right"] == 9
    again = Amounts(tmp_path)
    seen = dots(HELD, np.random.default_rng(1))
    assert again.state == amounts.state and np.array_equal(again._says(seen), amounts._says(seen))
    assert again.reset()["sums"] == 0 and len(list(tmp_path.iterdir())) == 2


def test_lessons_get_gentler_and_bad_requests_change_nothing(tmp_path):
    amounts = Amounts(tmp_path)
    for sums, rate in ((0, 0.001), (100_000, 0.001 / 3), (199_999, 0.0001)):
        amounts.state["sums"] = sums
        amounts._set_rate()
        assert amounts.brain.learner.config.eta == pytest.approx(rate)
    for a, b in ((10, 1), (-1, 1), (True, 1), ("1", 1)):
        with pytest.raises(PlayError):
            amounts.ask(a, b)
    for sums in (0, 200_001, 1.5, True, None):
        with pytest.raises(PlayError):
            amounts.practise(sums)
    assert not amounts.running
