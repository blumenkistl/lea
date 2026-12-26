"""Checks of Lea's life and server: ``python -m pytest test_lea.py``."""

import http.client
import json
import threading
from http.server import ThreadingHTTPServer

import numpy as np
import pytest

from curriculum import facts
from lea import Lea, LeaError, tokenize
from server import make_handler
from trainer import Trainer


def sentence(text):
    words = tokenize(text.replace("*", ""))
    return {"words": words, "marked": words.index(tokenize(text.split("*")[1])[0])}


@pytest.fixture
def lea(tmp_path):
    lea = Lea(tmp_path)
    lea.read([sentence("Anna Gruber wohnt in *Seeburg."), sentence("Paul Huber trinkt gern *Tee.")])
    return lea


def test_correction_teaches_and_the_right_sentence_is_recalled(lea):
    entry = lea.ask("Wo wohnt Anna Gruber?")
    assert entry["recalled"][0]["words"][-2] == "Seeburg"
    for _ in range(5):
        if lea.correct(entry["id"], "seeburg")["correction"]["learned"]:
            break
    assert entry["correction"]["learned"] and entry["correction"]["word"] == "Seeburg"
    assert lea.ask("Wo wohnt Anna Gruber?")["answer"] == "Seeburg"
    assert len(lea.state["sentences"]) == lea.brain.longterm.counts["writes"] == 2


def test_pending_reward_survives_a_restart(lea, tmp_path):
    entry = lea.ask("Was trinkt Paul Huber?")
    files = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    other = tmp_path / "copy"
    other.mkdir()
    for name, data in files.items():
        (other / name).write_bytes(data)
    twin = Lea(other)
    lea.reward(entry["id"], False)
    twin.reward(entry["id"], False)
    first, second = (np.load(x.directory / x.state["brain_file"]) for x in (lea, twin))
    assert first.files == second.files
    assert all(np.array_equal(first[k], second[k]) for k in first.files)
    with pytest.raises(LeaError):
        lea.reward(entry["id"], True)


def test_a_failed_change_returns_to_the_saved_life(lea, monkeypatch):
    before = json.dumps(lea.state)
    calls = iter([None])
    hear = lea._hear
    monkeypatch.setattr(lea, "_hear", lambda *a: (next(calls), hear(*a)))
    with pytest.raises(StopIteration):
        lea.read([sentence("Eva Lang isst *Brot."), sentence("Eva Lang spielt *Geige.")])
    assert json.dumps(lea.state) == before and lea.brain.longterm.counts["writes"] == 2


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
        assert post("/api/read", '{"sentences": [{"words": ["a", "b"], "marked": 7}]}')[0] == 400
        assert post("/api/correct", '{"id": 1, "word": "zwei wörter"}')[0] == 400
    finally:
        server.shutdown()
        server.server_close()


def test_a_marked_word_at_the_front_is_found(lea):
    lea.read([sentence("In *Lindberg wohnt Eva Lang.")])
    assert lea.ask("Wo wohnt Eva Lang?")["recalled"][0]["words"][1] == "Lindberg"


def test_training_exams_leave_no_trace_and_training_can_be_undone(lea, monkeypatch):
    monkeypatch.setattr("trainer.EXAM_PEOPLE", 2)
    trainer = Trainer(lea)
    before = json.dumps(lea.state["sentences"])
    trainer.start(6)
    with pytest.raises(LeaError):
        lea.ask("Wo wohnt Anna Gruber?")
    trainer.thread.join(60)
    status = trainer.status()
    assert status["problem"] is None and status["run"]["ended"] == "done"
    assert {s["source"] for s in lea.state["sentences"]} == {"user", "training"}
    assert lea.brain.longterm.counts["writes"] == len(lea.state["sentences"])
    lea.undo_training()
    assert json.dumps(lea.state["sentences"]) == before
    assert lea.brain.longterm.counts["writes"] == 2
    assert Lea(lea.directory).state == lea.state


def test_exam_words_never_appear_in_training():
    rng = np.random.default_rng(0)
    taught = {w for _ in range(200) for f in facts(rng, 3, exam=False) for w in (f.person, f.value)}
    asked = {w for _ in range(50) for f in facts(rng, 20, exam=True) for w in (f.person, f.value)}
    assert not taught & asked


def test_lea_asks_back_about_what_she_was_never_told(lea):
    for _ in range(3):
        lea.correct(lea.ask("Wo wohnt Anna Gruber?")["id"], "Seeburg")
    assert lea.ask("Wo wohnt Anna Gruber?")["doubt"] is None
    assert lea.ask("Wo wohnt Maria Gruber?")["doubt"] == {"kind": "unknown", "words": ["Maria"]}
    assert lea.ask("Was trinkt Anna Gruber?")["doubt"]["kind"] == "apart"


def test_a_confirmed_wording_is_no_longer_asked_about(lea):
    entry = lea.ask("Wo wohnt eigentlich Anna Gruber?")
    assert entry["doubt"] == {"kind": "unknown", "words": ["eigentlich"]}
    lea.correct(entry["id"], "Seeburg")
    assert "eigentlich" in lea.state["helper_words"] and "wohnt" not in lea.state["helper_words"]
    assert not lea.ask("Wo wohnt eigentlich Anna Gruber?")["uncovered"]


def test_a_life_saved_before_asking_back_still_loads(lea):
    del lea.state["helper_words"]
    lea.save()
    assert "wo" in Lea(lea.directory).state["helper_words"]
