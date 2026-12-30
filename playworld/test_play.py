import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from play import Play, PlayError, understood  # noqa: E402


@pytest.mark.parametrize("text, pair", [
    ("Was passiert, wenn eine Glaskugel herunterfällt?", ("ball", "glass", "drop")),
    ("Ich lege ein Ei aus Holz ins Wasser", ("egg", "wood", "water")),
    ("Und wenn man den hölzernen Klotz anstößt?", ("block", "wood", "push")),
    ("Porzellanteller fallen lassen", ("plate", "china", "drop")),
    ("ein Gummiei schieben", ("egg", "rubber", "push")),
    ("Metallstab, Wasser", ("stick", "metal", "water"))])
def test_german_forms_become_the_words_it_hears(text, pair):
    assert tuple(understood(text).values()) == tuple({word} for word in pair)


def test_it_practises_answers_and_goes_on_after_a_restart(tmp_path):
    play = Play(tmp_path)
    glass = {"form": "ball", "material": "glass", "act": "drop", "colour": "blue", "size": 0.4}
    play.practise(300)
    with pytest.raises(PlayError):
        play.do(glass)
    play.thread.join()
    status = play.status()
    assert status["problem"] is None and status["trials"] == 300 == status["named"]
    assert len(status["never"]) == 27  # practice never shows what the exam asks
    assert status["exams"][-1]["seen"] > 0.6 and status["exams"][-1]["words"] > 0.6

    question = "Was passiert, wenn eine Glaskugel herunterfällt?"
    answer = play.ask(question)
    assert answer["recalls"] == {"form": "ball", "material": "glass", "act": "drop"}
    assert play.ask(question) == answer and play.expect(glass) == play.expect(glass)
    before = play.expect(glass)
    done = play.do(glass)
    assert done["came"] == "breaks" and done["expects"] == before["expects"]
    again = Play(tmp_path)
    assert again.expect(glass) == play.expect(glass) and again.state == play.state
    assert again.expect(glass)["times"] == before["times"] + 1
    assert again.reset()["trials"] == 0 and len(list(tmp_path.iterdir())) == 2


def test_a_missing_word_is_asked_for_and_the_answer_completes_the_question(tmp_path):
    play = Play(tmp_path)
    first = "Was passiert, wenn ein Teller herunterfällt?"
    back = play.ask(first)
    assert back["asks"] == "Woraus ist der Teller?" and "Porzellan" in back["options"]
    assert play.ask("aus Porzellan", first)["heard"] == ["plate", "china", "drop"]
    # a whole new question does not lean on the open one
    assert play.ask("Holzkugel anstoßen", first)["heard"] == ["ball", "wood", "push"]
    assert "damit" in play.ask("Glaskugel")["asks"] and "Welches" in play.ask("fallen")["asks"]
    for option in play.ask("Glaskugel")["options"]:
        assert play.ask(option, "Glaskugel")["heard"][:2] == ["ball", "glass"]


def test_what_it_cannot_carry_out_changes_nothing(tmp_path):
    play = Play(tmp_path)
    for text in ("", "Was passiert mit der Katze?", "Glaskugel und Holzkugel fallen"):
        with pytest.raises(PlayError):
            play.ask(text)
    with pytest.raises(PlayError):
        play.practise(0)
    with pytest.raises(PlayError):
        play.do({"form": "cat", "material": "glass", "act": "drop", "colour": "red", "size": 0.5})
    assert play.state["trials"] == 0
