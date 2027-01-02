"""Checks of Lea's life and server: ``python -m pytest test_lea.py``."""

import copy
import http.client
import json
import math
import multiprocessing
import os
import shutil
import threading
from collections import Counter, defaultdict
from http.server import ThreadingHTTPServer

import numpy as np
import pytest

import examining
import lea as lea_module
from curriculum import CATEGORIES, choose, examined, taught
from judging import ask, parts
from lea import (
    ASK,
    CHOICES,
    ECHO,
    LEARNED,
    Lea,
    LeaError,
    in_full,
    pieces,
    related,
    spelling,
    stream_state,
    tokenize,
    written,
)
from reckoning import RULES, SIGNS, Sheet, draw_tasks, result, task_in
from rephrasing import pairs
from seeing import Trial
from server import World, make_handler
from trainer import Trainer


@pytest.fixture
def lea(tmp_path, monkeypatch):
    monkeypatch.setattr("lea.MIDDLE", 512)  # half of what she is born with: the tests take half as long
    lea = Lea(tmp_path / "life")
    lea.read([tokenize("Anna Gruber wohnt in Seeburg."), tokenize("Paul Huber trinkt gern Tee")])
    return lea


def taught_to_say(lea, question, sentence):
    for _ in range(4):
        entry = lea.correct(lea.ask(question)["id"], sentence)
        if entry["correction"]["learned"]:
            return entry
    raise AssertionError(entry)


def test_correction_teaches_her_to_say_the_whole_sentence(lea):
    entry = lea.ask("Wo wohnt Anna Gruber?")
    assert entry["recalled"] == ["Anna", "Gruber", "wohnt", "in", "Seeburg", "."]
    entry = taught_to_say(lea, "Wo wohnt Anna Gruber?", "anna gruber wohnt in seeburg")
    assert not entry["correction"]["told"]
    assert lea.ask("Wo wohnt Anna Gruber?")["answer"] == "Anna Gruber wohnt in Seeburg."
    assert len(lea.state["sentences"]) == 2 and lea.brain.longterm.counts["writes"] == 19
    assert lea.read([tokenize("Anna Gruber wohnt in Seeburg.")]) == {"read": 0, "known": 1}


def test_a_new_fact_is_told_by_the_correction(lea):
    entry = lea.correct(lea.ask("Wo wohnt Eva Lang?")["id"], "Eva Lang wohnt in Lindberg.")
    assert entry["correction"]["told"] and entry["correction"]["found"]
    assert lea.ask("Wo wohnt Eva Lang?")["recalled"][-2] == "Lindberg"
    # a sentence the question does not lead to is kept, but nothing is practised
    entry = lea.correct(lea.ask("Wo wohnt Anna Gruber?")["id"], "Das Wetter ist schön.")
    assert not entry["correction"]["found"] and entry["correction"]["practice"] == 0


def test_a_life_goes_on_after_a_restart(lea, tmp_path):
    entry = lea.ask("Was trinkt Paul Huber?")
    shutil.copytree(lea.directory, tmp_path / "copy")
    twin = Lea(tmp_path / "copy")
    for one in (lea, twin):
        one.correct(entry["id"], "Paul Huber trinkt gern Tee.")
    first, second = (np.load(x.directory / x.state["brain_file"]) for x in (lea, twin))
    assert first.files == second.files
    # a question is not saved with the brain: the counts of what was heard may differ, no more
    counts = {"brain", *("memories/longterm/" + x for x in ("heard", "moments", "asked_counts", "questions")),
              *("bound/store/" + x for x in ("deep", "faded", "state"))}
    assert all(np.array_equal(first[k], second[k]) for k in first.files if k not in counts)


def test_praise_is_given_once_and_not_for_babble(lea):
    entry = lea.ask("Was trinkt Paul Huber?")
    if entry["said"][-1] is None:
        with pytest.raises(LeaError):
            lea.reward(entry["id"])
    taught_to_say(lea, "Was trinkt Paul Huber?", "Paul Huber trinkt gern Tee.")
    entry = lea.ask("Was trinkt Paul Huber?")
    assert lea.reward(entry["id"])["reward"] == 1
    with pytest.raises(LeaError):
        lea.reward(entry["id"])


def test_a_failed_change_returns_to_the_saved_life(lea, monkeypatch):
    before = json.dumps(lea.state)
    calls = iter([None] * 7)
    listen = lea._listen
    monkeypatch.setattr(lea, "_listen", lambda *a, **k: (next(calls), listen(*a, **k)))
    with pytest.raises(StopIteration):
        lea.read([tokenize("Eva Lang isst Brot."), tokenize("Eva Lang spielt Geige.")])
    assert json.dumps(lea.state) == before and lea.brain.longterm.counts["writes"] == 19


def test_a_little_word_loses_the_capital_of_a_title(lea):
    for text in ("Das Buch Der Fluss.", "Das Buch Der Berg.", "Hier ist der Fluss."):
        lea.hear_sentence([*tokenize(text)], "user")
    assert lea._written("der") == "der" and lea._written("buch") == "Buch"
    assert lea.twin()._cases == lea._cases


def test_she_tells_one_sentence_after_another(tmp_path):
    lea = Lea(tmp_path / "life")
    text = ["Anna Gruber wohnt in Seeburg.", "Anna Gruber trinkt gern Tee.", "Anna Gruber spielt Geige."]
    lea.read([tokenize(x) for x in text])
    first, *rest = [tokenize(x) for x in text]
    question = tokenize("Erzähl mir etwas über Anna Gruber.")
    for _ in range(25):  # she learns to speak
        wrong = 0
        for before, words in zip([None, first, rest[0]], [first, *rest], strict=True):
            for i, word in enumerate(words):
                said = lea._next_word(question if before is None else [], words[:i], before)
                if said is None or said.lower() != word.lower():
                    wrong += 1
                    target = np.eye(CHOICES)[spelling(lea._spell(word))].reshape(1, -1)
                    lea._listen(question if before is None else [], words[:i], told=before)
                    lea.brain.lesson(lea._by_sense(lea.silence), targets=target)
        if not wrong:
            break
    assert [written(x) for x in lea.go_on(first)] == text[1:]
    assert lea.go_on(tokenize("Eva Lang isst Brot.")) == []  # nothing was told after it
    assert Lea(lea.directory)._links == lea._links


def test_word_forms_and_slips_of_the_pen_are_no_reason_to_ask_back(lea):
    for asked, held in (("Hauptstädte", "Hauptstadt"), ("Haupstadt", "Hauptstadt"), ("Flüsse", "Fluss"),
                        ("berühmtesten", "berühmte"), ("Bundesändern", "Bundesländer")):
        assert related(asked, held, known=False)
        assert set(pieces(asked)) & set(pieces(held))
    assert not related("Gruber", "Huber", known=False) and not related("Estland", "Lettland", known=True)
    assert lea.missing(["Grubers", "Lang"], ["Anna", "Gruber"]) == ["Lang"]


def test_an_older_life_is_kept_and_a_new_one_begins(tmp_path):
    old = tmp_path / "life"
    old.mkdir()
    (old / "life.json").write_text('{"format": 4}')
    lea = Lea(old)
    assert lea.put_away == tmp_path / "life-old-1" and (lea.put_away / "life.json").exists()
    assert not lea.state["sentences"] and Lea(old).put_away is None


def test_server_refuses_foreign_requests_and_bad_input(lea):
    server = ThreadingHTTPServer(("127.0.0.1", 0), None)
    port = server.server_address[1]
    server.RequestHandlerClass = make_handler(lea, Trainer(lea), port)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def post(path, body, **headers):
        c = http.client.HTTPConnection("127.0.0.1", port)
        c.request("POST", path, body.encode(), {"Content-Type": "application/json", **headers})
        r = c.getresponse()
        return r.status, json.loads(r.read())

    try:
        assert post("/api/ask", '{"text": "Wo wohnt Anna Gruber"}')[1]["recalled"]
        assert post("/api/ask", '{"text": "x"}', Host="evil.example")[0] == 403
        assert post("/api/ask", '{"text": "x"}', **{"Content-Type": "text/plain"})[0] == 415
        assert post("/api/ask", '{"text": "?"}')[0] == 400
        assert post("/api/ask", "[]")[0] == 400
        assert post("/api/ask", "ö", **{"Content-Type": "application/json; x"})[0] == 400
        assert post("/api/read", '{"sentences": [["a", 7]]}')[0] == 400
        assert post("/api/correct", '{"id": 1, "sentence": "Hallo"}')[0] == 400
    finally:
        server.shutdown()
        server.server_close()


def test_a_shaky_word_is_practised_until_it_is_sure(lea):
    question, sentence = tokenize("Wo wohnt Anna Gruber?"), tokenize("Anna Gruber wohnt in Seeburg.")
    for _ in range(12):  # until she says it, by whatever breadth
        if not lea.teach(question, sentence):
            break
    assert lea.firmed == 0 and not lea.teach(question, sentence)
    lea.teach(question, sentence, sure=0.45)
    assert lea.firmed > 0
    for _ in range(20):  # one practised word may unsettle another, until all of them are sure
        before = lea.firmed
        if not lea.teach(question, sentence, sure=0.45) and lea.firmed == before:
            break
    else:
        raise AssertionError("some word stayed shaky")
    lea._next_word(question, [])
    assert lea._lead() >= 0.45


def test_she_answers_from_what_she_has_lived_in_the_brain_that_reads(lea):
    assert lea.sees and lea.pictured() == {}
    rng = np.random.default_rng(3)
    for _ in range(160):
        lea.name(list(lea.toys)[int(rng.integers(36))], ("push", "drop", "water")[int(rng.integers(3))], rng)
    assert not lea.brain.bound.store.gone.any()
    lea._next_word(tokenize("Was passiert, wenn ein Teller aus Porzellan herunterfällt?"), [])
    assert lea.pictured() == {"form": "plate", "material": "china", "act": "drop"}
    lea._next_word(tokenize("Wo wohnt Anna Gruber?"), [])  # a new question, and no picture
    assert lea.pictured() == {}
    glass, wood = (Trial("ball", m, "drop", "red", 0.5) for m in ("glass", "wood"))
    for _ in range(40):
        if lea.live(glass) & lea.live(wood):
            break
    assert [lea.expects(t)[0]["outcome"] for t in (glass, wood)] == ["breaks", "lies"]
    lea.save()
    assert Lea(lea.directory).world == lea.world
    assert lea.doubt(tokenize("Was?"), ["zerbricht", "."], {"form": "ball", "act": "drop"}) == {
        "kind": "unseen", "words": ["material"]}
    assert lea.doubt(tokenize("Was?"), [None], {"form": "ball", "material": "glass", "act": "drop"}) == {
        "kind": "wordless", "words": []}


def test_a_life_begun_without_eyes_goes_on(tmp_path, monkeypatch):
    monkeypatch.setattr("lea.MIDDLE", 128)
    old = Lea(tmp_path / "life", sees=False)
    old.read([tokenize("Anna Gruber wohnt in Seeburg.")])
    again = Lea(tmp_path / "life")
    assert not again.sees and again.brain.inputs == old.brain.inputs
    again.ask("Wo wohnt Anna Gruber?")
    assert again.state["conversation"][-1]["recalled"][-2] == "Seeburg"
    with pytest.raises(LeaError):
        Trainer(again).start(10, play=True)
    again.reset()
    assert again.sees


def test_training_exams_leave_no_trace_and_training_can_be_undone(lea, monkeypatch):
    monkeypatch.setattr("trainer.EXAM_FACTS", 2)
    trainer = Trainer(lea)
    before = json.dumps(lea.state["sentences"])
    for unknown in ([], ["nothing"], "people", [["people"]]):
        with pytest.raises(LeaError):
            trainer.start(6, "small", unknown)
    trainer.start(6, "small", ["chemistry"])
    with pytest.raises(LeaError):
        lea.ask("Wo wohnt Anna Gruber?")
    trainer.thread.join(900)
    status = trainer.status()
    assert status["problem"] is None and status["run"]["ended"] == "done"
    assert {s["source"] for s in lea.state["sentences"]} == {"user", "training"}
    assert lea.brain.longterm.counts["writes"] == sum(n for _, n, _ in lea.state["spans"])
    lea.undo_training()
    assert json.dumps(lea.state["sentences"]) == before
    assert lea.brain.longterm.counts["writes"] == 19
    assert Lea(lea.directory).state == lea.state


def test_exam_answers_are_never_taught():
    names = list(CATEGORIES)
    small, large, exam = choose(names, "small"), choose(names), examined(names)
    assert len(taught(large)) + len(exam) == len(large) > 2000
    assert set(small) < set(choose(names, "medium")) < set(large)
    assert {f.topic for f in small} == {f.topic for f in large}
    shared = {f.value.lower() for f in taught(large)} & {f.value.lower() for f in exam}
    assert shared == {"dreier"}  # a mark in one story, and a digit in the rules for sums
    assert all(taught(choose([name], "small")) for name in names)
    assert [name for name in names if not examined([name])] == ["reckoning"]  # there new sums are asked
    # with a part of the rules no sum comes out
    assert len(choose(["reckoning"], "small")) == len({tuple(r) for s in SIGNS for r in RULES[s]})


def test_lea_asks_back_about_what_she_was_never_told(lea):
    taught_to_say(lea, "Wo wohnt Anna Gruber?", "Anna Gruber wohnt in Seeburg.")
    assert lea.ask("Wo wohnt Anna Gruber?")["doubt"] is None
    assert lea.ask("Wo wohnt Maria Gruber?")["doubt"] == {"kind": "unknown", "words": ["Maria"]}
    assert lea.ask("Was trinkt Anna Gruber?")["doubt"]["kind"] == "apart"


def test_a_confirmed_wording_is_no_longer_asked_about(lea):
    question = "Wo wohnt eigentlich Anna Gruber?"
    assert lea.ask(question)["doubt"] == {"kind": "unknown", "words": ["eigentlich"]}
    taught_to_say(lea, question, "Anna Gruber wohnt in Seeburg.")
    assert "eigentlich" in lea.state["helper_words"] and "wohnt" not in lea.state["helper_words"]
    assert lea.ask(question)["doubt"] is None


def test_the_page_gets_the_readings_of_the_latest_answer(lea):
    assert lea.vitals()["latest"]["certainty"] is None  # she has only listened
    lea.ask("Wo wohnt Anna Gruber?")
    vitals = json.loads(json.dumps(lea.vitals()))
    assert vitals["neurons"] > 3000 and vitals["records"] == 19 and vitals["sentences"] == 2
    assert vitals["latest"]["settled"] and 0 <= vitals["latest"]["certainty"] <= 1
    assert len(vitals["latest"]["cells"]["association"]) == 512
    assert lea.twin().latest is None


def test_every_question_leads_to_a_sentence_with_its_answer():
    """More knowledge must not hide the old: the brain's search by weighed words and their pieces,
    over all files."""
    def heard(tokens):
        return {w.lower() for w in tokens} | {"piece " + p for w in tokens for p in pieces(w)}

    facts = choose(list(CATEGORIES))
    holding, told_before = defaultdict(set), defaultdict(set)
    for i, fact in enumerate(facts):
        for word in heard(fact.words):
            holding[word].add(i)
        for word in heard([w for s in fact.before for w in s]) - heard(fact.words):
            told_before[word].add(i)
    weight = {w: math.log((len(facts) + 1) / (len(at) + 1)) for w, at in holding.items()}
    # and at most their rarity among the questions she has heard
    asked = Counter(w for f in facts for q in f.questions for w in heard(tokenize(q)))
    questions = sum(len(f.questions) for f in facts)
    weight = {w: min(x, math.log((questions + 100) / max(asked[w], 1))) for w, x in weight.items()}
    lost = []
    for fact in facts:
        for question in fact.questions:
            words = heard(tokenize(question)) & set(weight)
            least = 0.1 * max(weight[w] for w in words)
            shares = Counter()
            for word in words:
                if weight[word] >= least:
                    shares.update(dict.fromkeys(holding[word], weight[word]))
                    shares.update(dict.fromkeys(told_before[word], ECHO * weight[word]))
            best = max(shares.values())
            # which of two people is meant in one story is learned, and not read off here
            found = [facts[i] for i, s in shares.items() if s > best - 1e-9]
            if any(f.words != fact.words and not (fact.before and f.about == fact.about) for f in found):
                lost.append(question)
    assert not lost


def test_a_long_text_hangs_together_across_calls(tmp_path):
    lea = Lea(tmp_path / "life")
    text = [tokenize(x) for x in ("Der Fuchs friert.", "Die Eule ruft laut.", "Beide schlafen bald ein.")]
    lea.read(text[:2])  # the end was told too early
    assert lea._follows == {0: 1, 1: 1}
    lea.read(text[:2], more=True)
    lea.read(text[1:])
    assert lea._follows == {0: 1, 1: 2, 2: 2}
    writes = lea.brain.longterm.counts["writes"]
    assert lea.read(text) == {"read": 0, "known": 3} and lea.brain.longterm.counts["writes"] == writes


def test_two_facts_answer_one_question(tmp_path):
    lea = Lea(tmp_path / "life")
    for fact in ("Die Stadt Ulm liegt in Norland.", "Die Stadt Rom liegt in Sudland.",
                 "Die Währung von Norland ist Taler.", "Die Währung von Sudland ist Gulden.",
                 "Die Hauptstadt von Norland ist Altenfels.", "Anna Gruber spielt Geige.",
                 "Paul Huber trinkt gern Tee.", "Hunde sind Haustiere.", "Eva Lang malt Bilder.",
                 "Gold ist ein Metall.", "Brot besteht aus Mehl.", "Otto Maier kocht Suppe."):
        lea.read([tokenize(fact)])

    def read(question):
        """The sentence she finds, untrained, for each word she has to say."""
        lea._listen(tokenize(question), [])
        lea._act(lea.silence)
        return written(lea.state["sentences"][lea.recalled()]["words"])

    question = "Welche Währung hat das Land , in dem die Stadt {} liegt ?"
    assert read(question.format("Ulm")) == "Die Währung von Norland ist Taler."
    assert read(question.format("Rom")) == "Die Währung von Sudland ist Gulden."
    assert read("In welchem Land liegt die Stadt Ulm ?") == "Die Stadt Ulm liegt in Norland."
    lea.read([tokenize("Ich kenne die Land-Namen Norland und Sudland .")])  # a piece of the rest
    assert read("In welchem Land liegt die Stadt Ulm ?") == "Die Stadt Ulm liegt in Norland."
    assert read("Welches Instrument spielt Anna Gruber ?") == "Anna Gruber spielt Geige."
    # a life begun before she could link goes on with it
    memory = lea.brain.longterm
    own = memory.own_entries | set(memory.voiced.values())
    memory.own, memory.rest, memory.told, memory.unsaid = None, False, 0.0, False
    memory.talked = 0.0
    memory.naming = False
    lea.save()
    assert Lea(lea.directory).brain.longterm.own_entries == own


def test_a_question_is_counted_once_and_its_common_words_lose_weight(tmp_path):
    lea = Lea(tmp_path / "life")
    lea.read([tokenize("Anna Gruber spielt Geige."), tokenize("Was machst du hier , rief der Riese.")])
    memory = lea.brain.longterm

    def weights():
        entries = [memory.entry(np.asarray(memory.message.code(lea._heard(w)))[0]) for w in ("was", "geige")]
        return memory.weights(0, np.array(entries))

    before = weights()
    for _ in range(3):
        lea.ask("Was machst du?")
    assert memory.questions == 3
    memory.asked_in = {e: 900 * n for e, n in memory.asked_in.items()}  # as after many questions
    was, geige = weights()
    assert was < before[0] and geige == before[1]


def test_only_a_remembered_word_is_practised(tmp_path):
    lea = Lea(tmp_path / "life")
    lea.read([tokenize("Anna Gruber spielt Geige.")])
    synapses = lea.brain.brain.efficacy.copy()
    assert lea.teach(tokenize("Was spielt Anna Gruber?"), tokenize("Der Riese schläft."))
    assert np.array_equal(synapses, lea.brain.brain.efficacy)  # she remembers another sentence
    lea.teach(tokenize("Was spielt Anna Gruber?"), tokenize("Anna Gruber spielt Geige."))
    assert not np.array_equal(synapses, lea.brain.brain.efficacy)


def test_a_reset_lea_knows_nothing_and_the_old_life_is_kept(lea):
    lea.ask("Wo wohnt Anna Gruber?")
    old = json.dumps(lea.state)
    lea.training = True
    with pytest.raises(LeaError):
        lea.reset()
    lea.training = False
    status = Trainer(lea).reset()
    assert status["run"] is None and not status["can_undo"]
    assert lea.state["sentences"] == lea.state["conversation"] == []
    assert lea.brain.longterm.counts["writes"] == 0
    assert not lea.holds(tokenize("Anna Gruber wohnt in Seeburg."))
    lea.read([tokenize("Paul Huber trinkt gern Tee.")])
    assert Lea(lea.directory).state == lea.state
    assert json.loads((lea.directory.with_name("life-old-1") / "life.json").read_text()) == json.loads(old)


def test_only_a_slip_of_the_tongue_is_asked_about_again(lea):
    trainer, rng = Trainer(lea), np.random.default_rng(0)
    run = {"asked": 0, "corrected": 0, "mistakes": []}
    fact = next(f for f in choose(["chemistry"]))
    assert trainer._ask(fact, rng, run)  # never told: she remembers another sentence, or none
    lea.read([list(fact.words)])
    assert not trainer._ask(fact, rng, run)  # she remembers it and cannot say it yet
    assert [m["slip"] for m in run["mistakes"]] == [False, True]


def test_a_sentence_in_another_order_is_practised_but_never_kept(lea):
    question, right = "Sag anders: Paul Huber trinkt gern Tee", "Gern trinkt Paul Huber Tee."
    records, helpers = lea.brain.longterm.counts["writes"], list(lea.state["helper_words"])
    for _ in range(6):
        entry = lea.correct(lea.ask(question)["id"], right)
        if entry["correction"]["learned"]:
            break
    entry = lea.ask(question)
    assert entry["answer"].lower() == right.lower() and entry["doubt"] is None
    lea.reward(entry["id"])
    assert not lea.holds(tokenize(right)) and lea.state["helper_words"] == helpers
    assert lea.brain.longterm.counts["writes"] == records
    # the heard order, a lost word or babble is no rephrasing
    heard = tokenize("Paul Huber trinkt gern Tee.")
    for said in (heard, ["Gern", "trinkt", "Paul", "Tee", "."], ["Gern", None]):
        assert lea.doubt(tokenize(question + "."), said)


def test_a_lea_who_never_practised_it_is_not_asked_for_another_order(lea):
    del lea.state["rephrases"]  # as in the lives with 512 neurons
    with pytest.raises(LeaError):
        lea.ask("Sag anders: Paul Huber trinkt gern Tee.")
    with pytest.raises(LeaError):
        Trainer(lea).start(5, "small", ["chemistry"], rephrase=True)


def test_rephrasing_is_trained_beside_the_questions(lea, monkeypatch):
    for name in ("EXAM_FACTS", "REPHRASED_EXAM", "REPHRASED"):
        monkeypatch.setattr(f"trainer.{name}", 2)
    trainer = Trainer(lea)
    with pytest.raises(LeaError):
        trainer.start(5, "small", ["chemistry"], rephrase=True)  # no sentence of theirs is practised
    trainer.start(5, "small", ["geography"], rephrase=True)
    trainer.thread.join(300)
    run = trainer.status()["run"]
    assert trainer.problem is None and run["ended"] == "done" and run["rephrased"] == 2
    assert all(set(x) - {"judged"} == {"asked", "known_wording", "new_wording", "rephrased"}
               for x in run["exams"])
    practised = {m["right"] for m in run["mistakes"] if m["question"].startswith("Sag anders")}
    assert practised <= {written(p.asked) for p in pairs() if not p.held_out}
    assert not any(lea.holds(p.asked) for p in pairs())


def test_words_of_the_same_meaning_are_noticed_and_asked_about_once(lea):
    subjects = ("Hasen", "Affen", "Igel", "Pferde", "Ziegen", "Enten")
    foods = ("Gras", "Klee", "Obst", "Salat", "Heu", "Brot")
    lea.read([tokenize(f"{who} {verb} {what}.") for i, who in enumerate(subjects)
              for verb in ("essen", "futtern") for what in (foods[i], foods[(i + 1) % 6])])
    lea.read([tokenize(f"{who} wohnen {where}.") for who, where in zip(
        subjects, ("draussen", "drinnen", "oben", "unten", "nebenan", "dort"), strict=True)])
    told = tokenize("Schafe futtern Moos.")
    lea.read([told, tokenize("Schafe wohnen hier.")])
    assert lea.meant("essen", told) == "futtern" and lea.meant("wohnen", told) is None
    question = tokenize("Was essen Schafe?")
    lea.answer(question)
    assert lea.state["sentences"][lea.found]["words"] == told
    assert lea.doubt(question, told) == {"kind": "alike", "words": ["essen"], "meant": ["futtern"]}
    lea.confirm(question, told)
    assert lea.doubt(question, told) is None and "essen" not in lea.state["helper_words"]
    # another subject was never told of: that is still asked about
    assert lea.doubt(tokenize("Was essen Esel?"), told)["kind"] == "unknown"


def test_he_and_she_are_who_was_told_of_before(lea):
    garden = [tokenize(s) for s in ("Emil Berghofer hat einen Garten.", "Er pflanzt dort Bohnen.")]
    lea.read(garden, more=True)
    lea.read([garden[1], tokenize("Sie schmecken ihm gut.")])
    assert [len(s.get("before", ())) for s in lea.state["sentences"][-3:]] == [0, 1, 2]
    lea.read([tokenize(s) for s in ("Klara Lindner hat ein Feld.", "Sie pflanzt dort Rüben.")])
    for question, right in (("Was pflanzt Emil Berghofer?", "Er pflanzt dort Bohnen."),
                            ("Was pflanzt Klara Lindner?", "Sie pflanzt dort Rüben.")):
        question = tokenize(question)
        lea.answer(question)
        assert lea.state["sentences"][lea.found]["words"] == tokenize(right)
        assert lea.doubt(question, tokenize(right)) is None
    assert lea._named(question, lea.found) == tokenize("Klara Lindner hat ein Feld.")
    # a sentence with a name of its own says nothing about the one before
    lea.read([tokenize("Laura Eder hat ein Boot."), tokenize("Egon Plank malt Berge.")])
    question = tokenize("Was malt Laura Eder?")
    assert lea.doubt(question, lea.answer(question))["kind"] in ("apart", "babble")


def test_the_same_sentence_in_another_story_is_kept_again_and_no_text_twice(lea):
    one, two = ([tokenize(f"{name} singt ein Lied."), tokenize("Dann schweigt alles.")]
                for name in ("Emil", "Klara"))
    assert lea.read(one)["read"] == 2 and lea.read(two)["read"] == 2
    assert lea.read(one) == {"read": 0, "known": 2} == lea.read(two)
    assert lea.twin().state == lea.state


def test_for_another_order_her_memory_goes_on_with_the_words_not_said_yet(lea):
    lea.read([tokenize("Karl Winter starb im Jahr 1950."), tokenize("Rita Sommer kam in Graz zur Welt.")])

    def due(sentence, said):
        lea._listen([*ASK, *tokenize(sentence)], tokenize(said))
        lea._act(lea.silence)
        return [w for w in tokenize(sentence) if lea._remembers(w)]

    for said, word in (("Im", "Jahr"), ("Im Jahr", "1950"), ("Im Jahr 1950 starb", "Karl"),
                       ("Im Jahr 1950 starb Karl", "Winter"), ("Im Jahr 1950 starb Karl Winter", ".")):
        assert due("Karl Winter starb im Jahr 1950 .", said) == [word]
    assert due("Rita Sommer kam in Graz zur Welt .", "In") == ["Graz"]
    assert due("Rita Sommer kam in Graz zur Welt .", "In Graz kam Rita Sommer") == ["zur"]


def test_she_answers_with_the_name_where_her_sentence_says_he_or_she(lea, monkeypatch):
    monkeypatch.setattr(type(lea.brain.longterm), "KNOWN", 2.0)  # a few sentences are to be enough
    monkeypatch.setattr(type(lea.brain.longterm), "NAMES", 2)
    does = ("pflanzt dort Bohnen", "trinkt gern Tee", "kauft ein Heft", "singt ein Lied", "holt das Rad")
    for first, last, who in (("Emil", "Berghofer", "Er"), ("Klara", "Lindner", "Sie"),
                             ("Egon", "Tanzer", "Er"), ("Petra", "Raab", "Sie")):
        for what in does:
            lea.brain.reset()
            garden = tokenize(f"{first} {last} hat einen Garten.")
            lea.hear_sentence(tokenize(f"{who} {what}."), "user", [garden])
        lea.hear_sentence(tokenize(f"{first} {last} hat einen Garten."), "user")
    question = tokenize("Was pflanzt Klara Lindner?")
    lea._listen(question, [])
    lea._act(lea.silence)
    assert lea._remembers("Klara")
    assert lea.state["sentences"][lea.recalled()]["words"][0] == "Sie"  # and not where the name stands
    entry = lea.ask("Was pflanzt Klara Lindner?")
    entry = lea.correct(entry["id"], "Klara Lindner pflanzt dort Bohnen.")
    assert not lea.holds(tokenize("Klara Lindner pflanzt dort Bohnen."))  # the same sentence, not a new one
    assert entry["correction"]["found"] and not entry["correction"]["told"]


def test_a_right_answer_may_hold_the_name():
    before = [tokenize("Jakob Huemer trifft Laura Stein im Park.")]
    said = in_full(tokenize("Danach läuft er heim."), before, tokenize("Wohin läuft Jakob Huemer danach?"))
    assert written(said) == "Danach läuft Jakob Huemer heim."
    assert in_full(tokenize("Er läuft heim."), before, tokenize("Wer läuft heim?")) is None
    assert in_full(tokenize("Der Park ist groß."), before, tokenize("Was macht Laura Stein?")) is None


def test_a_question_may_go_on_with_the_last_one(lea):
    lea.read([tokenize(x) for x in ("Karl Winter starb im Jahr 1950.", "Karl Winter kam in Graz zur Welt.",
                                    "Rita Sommer starb im Jahr 1960.", "Rita Sommer kam in Linz zur Welt.")])
    sentences = [" ".join(s["words"]) for s in lea.state["sentences"]]
    for name, town in (("Karl Winter", "Graz"), ("Rita Sommer", "Linz")):
        lea.ask(f"Wann starb {name}?")
        entry = lea.ask("Und wo kam er zur Welt?")
        assert town in entry["recalled"] and written(entry["after"]) == f"Wann starb {name}?"
    lea.ask("Wann starb Karl Winter?")
    entry = lea.ask("Wo kam Rita Sommer zur Welt?")  # another matter
    assert "Linz" in entry["recalled"]
    lea.correct(entry["id"], "Rita Sommer kam in Linz zur Welt.")
    assert not lea.talk and [" ".join(s["words"]) for s in lea.state["sentences"]] == sentences


def test_the_play_world_runs_on_lea_herself_where_she_has_eyes(lea, tmp_path):
    world = World(lea, tmp_path / "apart")
    status = world.practise(12)
    assert status["shared"]
    with pytest.raises(LeaError):
        lea.read([tokenize("Anna Gruber wohnt in Seeburg.")])
    world.shared.thread.join()
    assert world.status()["problem"] is None and lea.world["trials"] == 12 and not lea.training
    assert 0 <= world.status()["exams"][-1]["words"] <= 1
    form, material, act = lea.never_lived()[0]
    thing = {"form": form, "material": material, "act": act, "colour": "red", "size": 0.5}
    assert len(world.expect(thing)["expects"]) == 7
    world.do(thing)
    assert lea.times((form, material, act)) == 1
    answer = world.ask("Was passiert, wenn ein Teller herunterfällt?", "")
    assert answer["asks"]  # which material
    assert len(world.ask("Was passiert, wenn ein Teller aus Porzellan herunterfällt?", "")["expects"]) == 7
    assert not (tmp_path / "apart").exists()  # no second brain was born


def test_training_can_mix_sentences_and_experiences(lea, monkeypatch):
    monkeypatch.setattr("trainer.EXAM_FACTS", 2)
    trainer = Trainer(lea)
    trainer.run(4, "small", ["geography"], play=True)
    run = lea.state["training"][-1]
    assert run["played"] == 5 * run["asked"] == lea.world["trials"]
    assert {"known_wording", "lived", "lived_new", "lived_seen"} <= set(run["exams"][-1])


def test_a_question_for_yes_or_no_swaps_the_value_for_one_that_is_wrong():
    rng, facts = np.random.default_rng(0), [f for f in choose(["countries", "geography"]) if parts(f)]
    assert facts
    capital = next(f for f in facts if f.words[-2] == "Ankara")
    assert ask(rng, capital, facts, True).question == tokenize("Ist Ankara die Hauptstadt der Türkei?")
    true = [ask(rng, f, facts, True).question for f in facts]
    for fact in facts[::7]:
        other = ask(rng, fact, facts, False)
        assert other.right == "nein" and other.question not in true
    assert ask(rng, capital, [capital], False) is None  # no other value is known


def test_every_question_for_yes_or_no_is_listened_to(lea, monkeypatch):
    monkeypatch.setattr(lea, "_next_word", lambda question, said: "ja")
    facts = [f for f in choose(list(CATEGORIES)) if parts(f)]
    rng = np.random.default_rng(0)
    deaf = [q for f in facts if lea.judges(q := ask(rng, f, facts, True).question, list(f.words)) != "ja"]
    assert not deaf, deaf[:5]
    # only the sheet asks by the rules for sums, and it listens to no verdict
    others = [q for f in choose([c for c in CATEGORIES if c != "reckoning"])
              for q in map(tokenize, f.questions)
              if q[-1] == "?" and lea.judges(q, list(f.words))]
    assert not others, others[:5]


def test_after_her_sentence_she_says_yes_or_no_and_what_is_strange_is_asked_back(lea, monkeypatch):
    turkey = tokenize("Die Hauptstadt der Türkei ist Ankara.")
    italy = tokenize("Die Hauptstadt von Italien ist Rom.")
    lea.read([turkey, italy])
    question = tokenize("Ist Rom die Hauptstadt der Türkei?")
    for _ in range(12):
        if lea.practise_judging(question, turkey, "nein"):
            break
    assert lea.judges(question, turkey) == "nein"
    assert lea.judges(question, [None]) is None  # nothing is added to babble
    for other in ("Was ist Ankara?", "In welchem Land liegt Ankara?", "Womit zahlt man?",
                  "Kennst du Ankara?"):
        assert lea.judges(tokenize(other), turkey) is None

    def finds(sentence, judged):
        def answer(question):
            told = [kept["words"] for kept in lea.state["sentences"]]
            lea.found, lea.through = told.index(sentence), None
            return list(sentence)
        monkeypatch.setattr(lea, "answer", answer)
        monkeypatch.setattr(lea, "judges", lambda question, said: judged)

    finds(italy, "ja")
    entry = lea.ask("Ist Rom die Hauptstadt von Italien?")
    assert (entry["judged"], entry["doubt"]) == ("ja", None)
    entry = lea.ask("Ist Ankara die Hauptstadt von Italien?")  # yes, though a word is missing: no answer
    assert entry["judged"] is None and entry["doubt"]["kind"] == "apart"
    finds(turkey, "nein")
    strange = lea.ask("Ist Zwickberg die Hauptstadt der Türkei?")
    assert strange["judged"] is None and strange["doubt"] == {"kind": "unknown", "words": ["Zwickberg"]}
    born = tokenize("Karl Marx wurde im Jahr 1818 geboren.")
    usa = tokenize("Die Stadt Chicago liegt in den USA.")
    lea.read([born, usa, tokenize("Die Stadt Boston liegt in den USA.")])
    finds(born, "nein")
    assert lea.ask("Starb Karl Marx im Jahr 1883?")["judged"] is None  # another kind of sentence
    finds(usa, "nein")
    assert lea.ask("Liegt die Stadt Ankara in den USA?")["judged"] is None  # many cities lie there
    finds(turkey, "nein")
    helper_words = list(lea.state["helper_words"])
    entry = lea.ask("Ist Rom die Hauptstadt der Türkei?")
    assert (entry["judged"], entry["doubt"]) == ("nein", None)
    lea.reward(entry["id"])
    assert lea.state["helper_words"] == helper_words  # that "Rom" is not in the sentence means something
    correction = lea.correct(lea.ask("Ist Ankara die Hauptstadt der Türkei?")["id"], "Nein.")["correction"]
    assert correction["learned"] and correction["sentence"] == "Nein. Die Hauptstadt der Türkei ist Ankara."


def test_she_is_born_with_a_region_for_words_and_one_for_sights(lea):
    words, sights = lea.regions()
    assert (words["hears"], sights["hears"]) == ("words", "sights")
    connectome, learner = lea.brain.connectome, lea.brain.learner
    turn, ears = lea_module.TURN, lea_module.OWN
    place = {name: np.asarray(at) for name, at in connectome.populations.items()}
    pre, post = np.asarray(connectome.pre), np.asarray(connectome.post)
    hearing, seeing = np.split(place["association"], [words["neurons"]])
    for sources, deaf in ((place["sensory"][:turn], seeing), (place["longterm"], seeing),
                          (place["message"], seeing), (place["sensory"][ears:lea.own], hearing)):
        between = np.isin(pre, sources) & np.isin(post, deaf)
        assert between.any() and not learner.plastic_synapses[between].any()
        assert not learner.brain.efficacy[between].any()
    both = np.isin(pre, [place["sensory"][turn], *place["prefrontal"]]) & np.isin(post, place["association"])
    assert learner.plastic_synapses[both].all()


def test_a_living_lea_gets_another_region_and_answers_as_before(lea):
    told = [tokenize(s) for s in ("Die Hauptstadt der Türkei ist Ankara.", "Rom liegt in Italien.")]
    lea.read(told)
    question = tokenize("Wo liegt Rom?")
    lea.teach(question, told[1])

    def sounds():
        said = lea.answer(question)
        motor = lea.brain.connectome.populations["motor"]
        return said, lea.found, np.asarray(lea.brain.basal_ganglia.state.activation)[0, motor]

    before, rates = sounds(), np.array(lea.brain.learner.synapse_rate)
    off, width = ~lea.brain.learner.plastic_synapses, lea.brain.connectome.synapses
    for name in ("Mathematik", "Musik"):
        lea.add_region(name, 128)
        after = sounds()
        assert after[:2] == before[:2] and np.allclose(after[2], before[2], atol=1e-3)
    learner, connectome = lea.brain.learner, lea.brain.connectome
    assert [r["name"] for r in lea.regions()][2:] == ["Mathematik", "Musik"]
    assert connectome.synapses > width and (~learner.plastic_synapses).sum() == off.sum()
    # what the newest region does not touch learns at a quarter of its step, whatever came between
    newest = np.zeros(connectome.n, bool)
    for name in ("association", "prefrontal"):
        newest[np.asarray(connectome.populations[name])[-128:]] = True
    touches = newest[np.asarray(connectome.pre)] | newest[np.asarray(connectome.post)]
    assert set(np.unique(learner.synapse_rate[touches])) == set(np.unique(rates))
    assert np.allclose(np.unique(learner.synapse_rate[~touches]), np.unique(rates) / 4)
    lea.teach(question, told[0])  # and lessons reach the new neurons
    motor = np.isin(connectome.post, connectome.populations["motor"]) & newest[np.asarray(connectome.pre)]
    assert np.abs(learner.brain.efficacy[motor]).max() > 0
    for bad in (("Musik", 128), ("", 128), ("Kunst", 100), ("Kunst", True)):
        with pytest.raises(LeaError):
            lea.add_region(*bad)
    assert lea.ask("Wo liegt Rom?")["found"] is not None
    again = Lea(lea.directory)
    assert again.regions() == lea.regions() and again.brain.connectome.synapses == connectome.synapses
    lea.undo_training()  # the life before the last one came
    assert [r["name"] for r in lea.regions()][2:] == ["Mathematik"]


def test_an_older_life_has_one_region_and_grows_too(lea, monkeypatch, tmp_path):
    monkeypatch.setattr("lea.MIDDLE", 128)
    monkeypatch.setattr(Lea, "_split", lambda self, turn, own: None)
    old = Lea(tmp_path / "old")
    assert [(r["name"], r["neurons"]) for r in old.regions()] == [("Denken", 128)]
    old.add_region("Mathematik", 128, shelter=False)
    areas = old.areas(np.ones(256))
    assert [r["neurons"] for r in old.regions()] == [a["active"] for a in areas] == [128, 128]


def test_a_training_stops_after_the_task_at_hand_and_keeps_what_was_practised(lea, monkeypatch):
    monkeypatch.setattr("trainer.EXAM_FACTS", 2)
    trainer = Trainer(lea)
    practise, examine = trainer._ask, trainer.exam

    def ask_once(*args):
        trainer.stop()
        return practise(*args)

    trainer._ask = ask_once
    trainer.start(50, "small", ["geography"])
    trainer.thread.join(300)
    run = trainer.status()["run"]
    assert trainer.problem is None and not lea.training
    assert (run["ended"], run["asked"], len(run["exams"])) == ("stopped", 1, 1)
    again = Lea(lea.directory)
    assert again.state["training"][-1]["ended"] == "stopped" and again.state["sentences"]

    def exam(*args):  # the stop comes while she is examined
        trainer.stop()
        return examine(*args)

    trainer.exam = exam
    trainer.start(50, "small", ["geography"])
    trainer.thread.join(300)
    assert trainer.problem is None and len(lea.state["training"]) == 1  # nothing had begun


def test_copies_side_by_side_grade_an_exam_as_one_alone_and_stop_with_the_training(lea, monkeypatch):
    monkeypatch.setattr("trainer.EXAM_FACTS", 3)
    monkeypatch.setattr("examining.WORTH_IT", 1)
    told = tokenize("Die Hauptstadt der Türkei ist Ankara.")
    lea.read([told])
    lea.teach(tokenize("Was ist die Hauptstadt der Türkei?"), told)
    lea.save()
    trainer, held, results = Trainer(lea), [p for p in pairs() if p.held_out], []
    monkeypatch.setattr("trainer.REPHRASED_EXAM", 2)
    for copies in (2, 1):
        monkeypatch.setattr("examining.COPIES", copies)
        results.append(trainer.exam(1, held, True))
    assert results[0] == results[1] and {"known_wording", "rephrased", "lived"} <= set(results[0])
    monkeypatch.setattr("examining.COPIES", 2)
    threads = os.environ.get("NUMBA_NUM_THREADS")
    shown = trainer._show

    def stop_among_the_questions(phase, done, total):
        if done >= 5:  # the facts are heard: the copies are awake or waking
            trainer.stop()
        shown(phase, done, total)

    trainer._show = stop_among_the_questions
    assert trainer._examined(2, held, True) is None
    assert os.environ.get("NUMBA_NUM_THREADS") == threads and not multiprocessing.active_children()


def test_what_a_state_shares_with_her_memories_is_never_written_into(lea):
    """A kept state refers to what her memories have learned instead of copying it."""
    question, fact = tokenize("Wo liegt Rom?"), tokenize("Rom liegt in Italien.")
    lea.answer(question)
    state = stream_state(lea.brain)
    shared = [(held, name) for _, held in state[3] for name in LEARNED & set(held)]
    assert shared
    before = [copy.deepcopy(held[name]) for held, name in shared]
    lea.teach(question, fact)
    lea.play(np.random.default_rng(1))

    def flat(value):
        return [value] if isinstance(value, np.ndarray) else [a for part in value for a in flat(part)]

    for (held, name), was in zip(shared, before, strict=True):
        assert all(map(np.array_equal, flat(held[name]), flat(was))), name


def knows_the_rules(lea, monkeypatch):
    """She holds every rule and says it without a slip; the sheet is as it is."""
    known = [rule for sign in SIGNS for rule in RULES[sign]]
    by_sight = {" ".join(rule[:rule.index(":")]): rule for rule in known}
    for rule in known:
        lea._place(0, rule)
    monkeypatch.setattr(lea, "answer", lambda question: by_sight[" ".join(question[:-1])])


def test_the_rules_lead_to_every_result(lea, monkeypatch):
    knows_the_rules(lea, monkeypatch)
    sums = [(0, 0), (5, 5), (99, 1), (9999, 9999), (9999, 1), (1, 9999), (1000, 20), (47, 38)]
    tasks = [(a, sign, b) for a, b in sums for sign in SIGNS] + draw_tasks(np.random.default_rng(0), 400)
    for task in [*tasks, (100, "minus", 99), (1000, "minus", 1)]:
        assert lea.work_out(*task)[0] == result(*task)
    assert lea.work_out(1000, "minus", 1)[0] == "999" and lea.work_out(38, "minus", 47)[0] == "geht nicht"
    assert sum(a < b for a, sign, b in tasks[16:] if sign == "minus") == 33


def test_a_question_to_work_out_is_told_from_others(lea, monkeypatch):
    assert task_in(tokenize("Was ist 47 plus 38?")) == task_in(["47", "plus", "38"]) == (47, "plus", 38)
    for other in ("Was ist 47 mal 38?", "Was ist 1 plus 2 plus 3?", "Ist 4 plus 5 gleich 9?",
                  "Was ist 12345 plus 1?", "Was ist vier plus 5?", "Ist Paris die Hauptstadt?"):
        assert task_in(tokenize(other)) is None
    assert lea.task_asked(tokenize("Was ist 47 plus 38?")) is None  # she has read no rules yet
    knows_the_rules(lea, monkeypatch)
    lea._place(0, tokenize("3 plus 4 ist sieben ."))
    lea._place(0, tokenize("9 minus 4 ist fünf ."))
    assert lea.task_asked(tokenize("Was ist 47 minus 38?")) == (47, "minus", 38)
    for known in ("Was ist 4 plus 3?", "Was ist 9 minus 4?"):  # she knows them by heart
        assert lea.task_asked(tokenize(known)) is None
    assert lea.task_asked(tokenize("Was ist 4 minus 9?")) == (4, "minus", 9)


def test_who_has_read_the_rules_for_sums_only_still_adds(lea, monkeypatch):
    for rule in RULES["plus"]:
        lea._place(0, rule)
    assert lea.task_asked(tokenize("Was ist 47 plus 38?")) == (47, "plus", 38)
    assert lea.task_asked(tokenize("Was ist 47 minus 38?")) is None


def test_the_sheet_only_does_what_she_says():
    sheet = Sheet(47, "plus", 38)
    for nonsense in ([None], ["."], tokenize("schreibe Fünfer , merke ja ."),
                     tokenize("x : schreibe Fünfer , merke ja ."), tokenize("x : schau auf Anna .")):
        assert not sheet.obey(nonsense)  # she looks at no column yet, or it is no instruction
    assert sheet.seen() == "Aufgabe neu" and sheet.number() is None
    assert sheet.obey(tokenize("x : schau auf Zehner ."))
    assert sheet.seen() == "vier plus 3 ohne Übertrag"
    assert sheet.obey(tokenize("x : schreibe Neuner , merke nein ."))  # wrong, and it stays so
    assert sheet.digits == {1: 9} and sheet.number() is None  # the ones are missing


def test_a_sum_is_answered_with_its_steps_and_a_broken_one_is_not(lea, monkeypatch):
    knows_the_rules(lea, monkeypatch)
    entry = lea.ask("Was ist 47 plus 38?")
    assert entry["answer"] == "47 plus 38 ist 85." and entry["doubt"] is None
    assert len(entry["sheet"]) == 6
    assert lea.ask("Was ist 38 minus 47?")["answer"] == "38 minus 47 geht nicht."
    entry = lea.ask("Was ist 47 minus 38?")
    assert entry["answer"] == "47 minus 38 ist 9."
    with pytest.raises(LeaError):
        lea.correct(entry["id"], "47 plus 38 ist 85")
    assert lea._last_talk() == []
    knows_the_rules(lea, monkeypatch)  # the refusal went back to the saved life
    monkeypatch.setattr(lea, "answer", lambda question: ["Aufgabe", None])
    entry = lea.ask("Was ist 47 plus 38?")
    assert entry["doubt"]["kind"] == "stuck" and entry["said"][-2] is None
    json.dumps(lea.status())


def test_training_sums_reads_all_rules_first_and_asks_new_sums(lea, monkeypatch):
    monkeypatch.setattr("trainer.RECKONED_EXAM", 2)
    trainer = Trainer(lea)
    trainer.run(1, "small", ["reckoning"])
    run = lea.state["training"][-1]
    assert trainer.problem is None and run["ended"] == "done" and all(map(lea.can_reckon, SIGNS))
    assert run["exams"][0] == {"asked": 0, "reckoned": 0.0} and "reckoned" in run["exams"][-1]


def test_an_exam_wakes_only_as_many_copies_as_the_memory_holds(monkeypatch):
    monkeypatch.setattr("examining.COPIES", 4)
    monkeypatch.setattr("examining.SPARE", 0)
    assert examining.copies_that_fit() == 4
    monkeypatch.setattr("examining.SPARE", 2**60)
    assert examining.copies_that_fit() == 1
