"""Turn the raw Wikidata facts into sentences for Lea and questions about them.

    .venv/bin/python knowledge.py

Writes ``knowledge/facts.json`` and ``knowledge/knowledge.txt``; the text file can be uploaded on
Lea's page. A fact is kept only when Wikidata gives one single value, and when its answer is the one
marked word.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

FOLDER = Path(__file__).resolve().parent / "knowledge"
CLEAN = re.compile(r"[\w-]+(?: [\w-]+){0,6}")
SHORT = {"Vereinigte Staaten": "USA", "Volksrepublik China": "China",
         "Vereinigtes Königreich": "Großbritannien", "Königreich der Niederlande": "Niederlande",
         "Königreich Dänemark": "Dänemark"}
FEMININE = {"Schweiz", "Türkei", "Slowakei", "Ukraine", "Mongolei", "Elfenbeinküste", "Vatikanstadt",
            "Dominikanische Republik", "Demokratische Republik Kongo", "Republik Kongo",
            "Zentralafrikanische Republik"}
MASCULINE = {"Iran", "Irak", "Jemen", "Libanon", "Sudan", "Südsudan", "Tschad"}
PLURAL = {"USA", "Niederlande", "Philippinen", "Malediven", "Seychellen", "Bahamas", "Komoren",
          "Salomonen", "Marshallinseln"}
SKIP = {"Dominikanische Republik", "Demokratische Republik Kongo", "Republik Kongo",
        "Zentralafrikanische Republik", "Vereinigte Arabische Emirate"}  # adjectives would decline
WATERS = {"die": """Nordsee Ostsee Donau Elbe Oder Weichsel Wolga Rhone Saône Seine Loire Garonne Weser
    Mosel Theiß Save Drau Havel Saale Maas Schelde Themse Marne Isère Aare Memel Adria Kama Oka
    Barentssee Karasee Laptewsee Irischesee""".split(),
          "den": "Rhein Main Neckar Inn Po Ob Irtysch Nil Kongo Niger Amazonas Mississippi Missouri "
                 "Ohio Ganges Indus Amur Dnepr Dnister Don Euphrat Tigris Atlantik Pazifik".split(),
          "das": "Mittelmeer".split()}
PLAIN_WORDS = {"in", "er", "es", "am", "im"}  # chemical symbols that are also everyday words


def country(name: str) -> str | None:
    name = SHORT.get(name, name)
    return None if name in SKIP else name


def of(land: str) -> str:
    return (f"der {land}" if land in FEMININE | PLURAL else f"des {land}" if land in MASCULINE
            else f"von {land}")


def subject_form(land: str) -> str:
    return (f"die {land}" if land in FEMININE | PLURAL else f"der {land}" if land in MASCULINE
            else land)


def located(land: str) -> str | None:
    if not CLEAN.fullmatch(land):
        return None
    *front, last = land.split()
    start = "in der " if land in FEMININE else "im " if land in MASCULINE else (
        "in den " if land in PLURAL else "in ")
    last = "Niederlanden" if last == "Niederlande" else last
    return start + " ".join([*front, "*" + last])


def last_marked(name: str) -> str | None:
    """A name or term with its last word marked, where that word alone answers."""
    *front, last = name.split()
    good = CLEAN.fullmatch(name) and last[0].isupper() and last not in ("Ältere", "Jüngere", "I", "II",
                                                                        "III", "IV", "V")
    return " ".join([*front, "*" + last]) if good else None


def make(topic: str, s: str, v: str) -> tuple[str, list[str]] | None:
    """The sentence with its marked answer, and two questions."""
    if topic in ("capital", "continent", "currency", "language"):
        land = country(s)
        if land is None:
            return None
        g, n = of(land), subject_form(land)
        lies, belongs, has = (("liegen", "gehören", "haben") if land in PLURAL
                              else ("liegt", "gehört", "hat"))
        value = last_marked(v)
        if value is None or (topic != "currency" and " " in v):
            return None
        return {"capital": (f"Die Hauptstadt {g} ist {value} .",
                            [f"Was ist die Hauptstadt {g} ?", f"Wie heißt die Hauptstadt {g} ?"]),
                "continent": (f"{n[0].upper() + n[1:]} {lies} auf dem Kontinent {value} .",
                              [f"Auf welchem Kontinent {lies} {n} ?",
                               f"Zu welchem Kontinent {belongs} {n} ?"]),
                "currency": (f"Die Währung {g} ist {value} .",
                             [f"Wie heißt die Währung {g} ?", f"Welche Währung {has} {n} ?"]),
                "language": (f"Die Amtssprache {g} ist {value} .",
                             [f"Was ist die Amtssprache {g} ?", f"Wie heißt die Amtssprache {g} ?"]),
                }[topic]
    if topic == "state_capital" and " " not in s + v:
        return f"Die Hauptstadt von {s} ist *{v} .", [f"Was ist die Hauptstadt von {s} ?",
                                                      f"Wie heißt die Hauptstadt von {s} ?"]
    if topic == "symbol" and v.lower() not in PLAIN_WORDS:
        return f"Das chemische Symbol für {s} ist *{v} .", [
            f"Was ist das chemische Symbol für {s} ?", f"Welches chemische Symbol hat {s} ?"]
    if topic == "atomic_number":
        return f"Die Ordnungszahl von {s} ist *{v} .", [
            f"Was ist die Ordnungszahl von {s} ?", f"Welche Ordnungszahl hat {s} ?"]
    places = {"city_country": "die Stadt", "mountain_country": "der Berg",
              "island_country": "die Insel", "lake_country": "der See"}
    if topic in places:
        land, noun = country(v), places[topic]
        s = s.removeprefix("Insel ").removeprefix("Berg ")
        where = located(land) if land else None
        if where is None or land == s:
            return None
        return f"{noun[0].upper() + noun[1:]} {s} liegt {where} .", [
            f"In welchem Land liegt {noun} {s} ?", f"Wo liegt {noun} {s} ?"]
    if topic == "river_mouth":
        article = next((a for a, names in WATERS.items() if v in names), None)
        s = s.removesuffix(" River")
        return article and (f"Der Fluss {s} mündet in {article} *{v} .", [
            f"Wohin mündet der Fluss {s} ?", f"In welches Gewässer mündet der Fluss {s} ?"])
    makers = {"painting_artist": ("Das Gemälde", "malte"), "book_author": ("Das Buch", "schrieb"),
              "film_director": ("Den Film", "drehte")}
    if topic in makers:
        value, (noun, verb) = last_marked(v), makers[topic]
        # a title such as "Wer die Nachtigall stört" would be found by every question with "wer"
        if value is None or "Autoren" in v or "Tarsus" in v or s.split()[0] in ("Wer", "Wem", "Was"):
            return None
        small = noun[0].lower() + noun[1:]
        return f"{noun} {s} {verb} {value} .", [f"Wer {verb} {small} {s} ?",
                                                f"Von wem ist {small.replace('den', 'der')} {s} ?"]
    if topic.startswith(("born_year", "died_year")):
        year = re.match(r"([1-9]\d{3})-", v)
        if year is None:
            return None
        return (f"{s} wurde im Jahr *{year[1]} geboren .", [
            f"Wann wurde {s} geboren ?", f"In welchem Jahr wurde {s} geboren ?"]
        ) if topic.startswith("born") else (f"{s} starb im Jahr *{year[1]} .", [
            f"Wann starb {s} ?", f"In welchem Jahr starb {s} ?"])
    if topic.startswith("born_place") and " " not in v:
        return f"{s} kam in *{v} zur Welt .", [f"Wo kam {s} zur Welt ?",
                                               f"In welchem Ort kam {s} zur Welt ?"]
    return None


LIMITS = {"born_year": 300, "died_year": 250, "born_place": 250, "city_country": 350}


def build(raw: dict) -> list[dict]:
    merged = defaultdict(dict)  # topic -> subject id -> its rows
    for topic, rows in raw.items():
        name = topic.removesuffix("_2")
        if topic.startswith(("born_", "died_")):
            name = topic.rsplit("_", 1)[0]
        for row in rows:
            merged[name].setdefault(row["id"], []).append(row)
    facts = []
    for topic, subjects in merged.items():
        labels = Counter(rows[0]["subject"] for rows in subjects.values())
        made = []
        for rows in subjects.values():
            row = rows[0]
            if len({r["value"] for r in rows}) > 1 or labels[row["subject"]] > 1:
                continue  # more than one value, or two things of one name
            subject = SHORT.get(row["subject"], row["subject"])
            if not CLEAN.fullmatch(subject) or subject.isdigit():
                continue
            if topic in ("symbol", "atomic_number"):
                number = {r["value"] for r in merged["atomic_number"].get(row["id"], [])}
                if len(number) != 1 or int(min(number)) > 118:
                    continue  # predicted elements
            done = make(topic, subject, row["value"])
            if done:
                sentence, questions = done
                answer = re.search(r"\*([\w-]+)", sentence)[1]
                made.append({"topic": topic, "sentence": sentence, "questions": questions,
                             "answer": answer, "wikidata": row["id"], "fame": row["fame"]})
        made.sort(key=lambda f: (-f["fame"], f["wikidata"]))
        facts += made[: LIMITS.get(topic)]
    return facts


if __name__ == "__main__":
    facts = build(json.loads((FOLDER / "raw.json").read_text(encoding="utf-8")))
    (FOLDER / "facts.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf-8")
    text = "\n".join(re.sub(r" ([.,?])", r"\1", f["sentence"]) for f in facts)
    (FOLDER / "knowledge.txt").write_text(text + "\n", encoding="utf-8")
    print(len(facts), "facts,", len({f["answer"] for f in facts}), "different answers")
    print(dict(Counter(f["topic"] for f in facts)))
