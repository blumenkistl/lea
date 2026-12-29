"""Turn the raw Wikidata facts into sentences for Lea and questions about them.

    .venv/bin/python knowledge.py

Writes one ``knowledge/<category>.json`` per category, which the trainer teaches, and the same
sentences as ``knowledge/<category>.txt``, to read or to upload on Lea's page. The trainer offers
every category file it finds, so more knowledge is one more file. A fact is kept only when Wikidata
gives one single value, and when its answer is the one marked word.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

FOLDER = Path(__file__).resolve().parent / "knowledge"
TOKEN = re.compile(r"\w+(?:-\w+)*|[.,!?;:]")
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
# A word that only one sentence holds weighs most in the brain's search. In a name such as "Bal du
# moulin" or "Tirich Mir" an everyday word would draw every question that says "weißt du".
EVERYDAY = set("""ich du er es wir ihr mich mir dich dir uns euch wer wem wen was wo wann wie sag weißt
kannst sagen bitte zu über etwas erzähl""".split())
# titles that would answer "Was ist die Erde ?" and the like instead of the category basics,
# or "Wie ist dein Name ?" with "Der Name der Rose"
UNWANTED = {"geschichte", "erde", "gewitter", "tiere", "name"}
PLAIN_WORDS = {"in", "er", "es", "am", "im"}  # chemical symbols that are also everyday words


def tokenize(text: str) -> list[str]:
    return TOKEN.findall(text)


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


def make(topic: str, s: str, v: str, told_again: bool = False) -> tuple[str, list[str]] | None:
    """The sentence with its marked answer, and its questions. What a person asks in two very
    different ways is told in two ways, too (``told_again``)."""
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
        if value is None or "Autoren" in v or "Tarsus" in v:
            return None
        small = noun[0].lower() + noun[1:]
        thing = small.replace("den", "der")
        if told_again:
            return f"{thing[0].upper() + thing[1:]} {s} ist von {value} .", [f"Von wem ist {thing} {s} ?"]
        return f"{noun} {s} {verb} {value} .", [f"Wer {verb} {small} {s} ?"]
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


CATEGORIES = {  # file name: (title on the page, topics)
    "countries": ("Länder", ("states", "known_countries", "portrait", "capital", "state_capital",
                             "continent", "currency", "language")),
    "geography": ("Städte und Natur", ("known_rivers", "known_mountains", "city_country",
                                       "river_mouth", "mountain_country",
                                       "island_country", "lake_country")),
    "people": ("Berühmte Personen", ("famous", "acquainted", "profession", "born_year", "died_year",
                                     "born_place")),
    "arts": ("Kunst, Bücher und Filme", ("painting_artist", "book_author", "film_director")),
    "chemistry": ("Chemie", ("symbol", "atomic_number")),
}
LIMITS = {"profession": 400, "born_year": 300, "died_year": 250, "born_place": 250, "city_country": 350}


TOLD_TWICE = {"painting_artist", "book_author", "film_director"}


def without_doubles(facts: list[dict]) -> list[dict]:
    """Lea finds a sentence by its words, not by their order. So "Der Fluss Atbara mündet in den
    Nil" would answer the question where the Nil flows. Such a sentence is left out."""
    words = [set(tokenize(f["sentence"].replace("*", "").lower())) for f in facts]
    subjects = [set(tokenize(f.pop("subject").lower())) for f in facts]
    holding = defaultdict(set)
    for i, held in enumerate(words):
        for word in held:
            holding[word].add(i)
    doubles = set()
    for i, subject in enumerate(subjects):
        if i not in doubles:
            doubles |= {j for j in set.intersection(*(holding[w] for w in subject))
                        if subjects[j] != subject}
    return [f for i, f in enumerate(facts) if i not in doubles]


def build(raw: dict) -> list[dict]:
    merged = defaultdict(dict)  # topic -> subject id -> its rows
    for topic, rows in raw.items():
        name = topic.removesuffix("_2")
        if topic.startswith(("born_", "died_")):
            name = topic.rsplit("_", 1)[0]
        for row in rows:
            merged[name].setdefault(row["id"], []).append(row)
    merged.pop("description", None)  # see professions()
    facts = []
    for topic, subjects in merged.items():
        labels = Counter(rows[0]["subject"] for rows in subjects.values())
        made = []
        for rows in subjects.values():
            row = rows[0]
            if len({r["value"] for r in rows}) > 1 or labels[row["subject"]] > 1:
                continue  # more than one value, or two things of one name
            subject = SHORT.get(row["subject"], row["subject"])
            if (not CLEAN.fullmatch(subject) or subject.isdigit()
                    or (EVERYDAY | UNWANTED) & set(subject.lower().split())):
                continue
            if topic in ("symbol", "atomic_number"):
                number = {r["value"] for r in merged["atomic_number"].get(row["id"], [])}
                if len(number) != 1 or int(min(number)) > 118:
                    continue  # predicted elements
            told = [make(topic, subject, row["value"], again) for again in
                    ((False, True) if topic in TOLD_TWICE else (False,))]
            for sentence, questions in filter(None, told):
                answer = re.search(r"\*([\w-]+)", sentence)[1]
                made.append({"subject": subject, "topic": topic, "sentence": sentence, "questions": questions,
                             "answer": answer, "wikidata": row["id"], "fame": row["fame"]})
        made.sort(key=lambda f: (-f["fame"], f["wikidata"]))
        made = without_doubles(made)
        facts += made[: LIMITS.get(topic)]
    return facts


def portraits(facts: list[dict]) -> list[dict]:
    """One sentence with all she knows about a country. Without it "Was weißt du über Österreich ?"
    finds "Die Stadt Linz liegt in Österreich" as well as any other. No two words in a row come
    twice, as her own last two words tell her where she is; and the words of the single questions,
    such as "Währung" and "Kontinent", are left to the sentences that answer them."""
    told = defaultdict(dict)
    for fact in facts:
        if fact["topic"] in ("capital", "continent", "currency", "language"):
            told[fact["wikidata"]][fact["topic"]] = fact
    out = []
    for topics in told.values():
        if not {"capital", "continent", "currency"} <= set(topics):
            continue
        whose, city = re.search(r"Hauptstadt (.+) ist (.+) \.", topics["capital"]["sentence"]).groups()
        # "Was weißt du über Inseln ?" asks for no country, and "Staaten von ..." holds a second "von"
        if "inseln" in whose or " von " in whose:
            continue
        about = whose.replace("der ", "die ").replace("des ", "den ").removeprefix("von ")
        land = topics["continent"]["sentence"].split("*")[1].removesuffix(" .")
        money = topics["currency"]["sentence"].split(" ist ")[1].removesuffix(" .")
        speech = f" , man spricht {topics['language']['answer']}" if "language" in topics else ""
        out.append({"topic": "portrait", "answer": tokenize(about)[-1], "fame": topics["capital"]["fame"],
                    "sentence": f"Über {last_marked(about)} weiß ich einiges : " + (
                        f"Die Hauptstadt ist {city}{speech} , Zahlungsmittel ist {money} und alles "
                        f"befindet sich in {land} ."
                    ).replace("*", ""),
                    "questions": [f"Was weißt du über {about} ?", f"Erzähl mir etwas über {about} .",
                                  f"Kannst du mir etwas über {about} erzählen ?"]})
    return out


STATES = {
    "Österreich": ("österreichischen", """Wien: Wien, Niederösterreich: Sankt Pölten, Oberösterreich: Linz,
        Salzburg: Salzburg, Tirol: Innsbruck, Vorarlberg: Bregenz, Kärnten: Klagenfurt,
        Steiermark: Graz, Burgenland: Eisenstadt"""),
    "Deutschland": ("deutschen", """Bayern: München, Berlin: Berlin, Hamburg: Hamburg, Bremen: Bremen,
        Hessen: Wiesbaden, Sachsen: Dresden, Brandenburg: Potsdam, Thüringen: Erfurt, Saarland: Saarbrücken,
        Niedersachsen: Hannover, Baden-Württemberg: Stuttgart, Nordrhein-Westfalen: Düsseldorf,
        Schleswig-Holstein: Kiel, Rheinland-Pfalz: Mainz, Sachsen-Anhalt: Magdeburg,
        Mecklenburg-Vorpommern: Schwerin"""),
}


def states() -> list[dict]:
    """The federal states of Austria and Germany, written by hand: single facts and whole lists."""
    facts = []

    def add(topic: str, sentence: str, *questions: str) -> None:
        answer = tokenize(sentence.split("*")[1])[0]
        facts.append({"topic": topic, "sentence": sentence, "questions": list(questions), "answer": answer})

    for adjective, text in STATES.values():
        pairs = [tuple(part.strip().split(": ")) for part in text.split(",")]
        states, cities = (" , ".join(names[:-1]) + " und " + names[-1]
                          for names in zip(*pairs, strict=True))
        lands = f"{adjective} Bundesländer"
        # the verbs tell the lists apart, as the capitals' sentence holds every word of the other
        add("states", f"Die {lands} heißen *{states} .", f"Wie heißen die {lands} ?")
        add("states", f"Die {lands} sind *{states} .", f"Was sind die {lands} ?")
        add("states", f"Die Hauptstädte der {lands} lauten *{cities} .",
            f"Wie lauten die Hauptstädte der {lands} ?", f"Nenne die Hauptstädte der {lands} .")
        for state, city in pairs:
            if state in ("Wien", "Berlin"):  # "von Österreich ist Wien" would answer as well
                continue
            whose = "der Steiermark" if state == "Steiermark" else f"von {state}"
            add("state_capital", f"Die Hauptstadt {whose} ist *{city} .", f"Was ist die Hauptstadt {whose} ?",
                f"Wie heißt die Hauptstadt {whose} ?")
    return facts


PROFESSIONS = set("""Schriftsteller Schriftstellerin Dichter Dichterin Dramatiker Lyriker Physiker
    Physikerin Chemiker Chemikerin Biochemikerin Mathematiker Mathematikerin Philosoph Philosophin
    Politiker Politikerin Maler Malerin Bildhauer Komponist Schauspieler Schauspielerin Sänger Sängerin
    Fußballspieler Seefahrer Entdecker Erfinder Astronom Naturforscher Arzt Ärztin Regisseur Ökonom
    Ingenieur Informatiker Biologe Polarforscher Feldherr""".split())
# where the first word of the description misleads
PROFESSION_OF = {"Galileo Galilei": "Astronom", "Isaac Newton": "Physiker", "Konfuzius": "Philosoph",
                 "Gaius Iulius Caesar": "Feldherr", "Marilyn Monroe": "Schauspielerin",
                 "William Shakespeare": "Dichter", "Ronald Reagan": "Politiker",
                 "Benjamin Franklin": "Politiker", "Auguste Comte": "Philosoph",
                 "Thomas Hobbes": "Philosoph", "Hendrik Antoon Lorentz": "Physiker",
                 "Max Born": "Physiker", "Michael Faraday": "Physiker", "Johannes Kepler": "Astronom",
                 "Claudius Ptolemäus": "Astronom", "John von Neumann": "Mathematiker",
                 "Britney Spears": "Sängerin", "Demi Lovato": "Sängerin", "Homer": "Dichter",
                 "George Harrison": "Sänger"}
UNLISTED = {"Basshunter", "Corbin Bleu", "Ronaldo", "Alex Ferguson", "Michelangelo Merisi da Caravaggio"}
# Written by hand: the number of articles about a person is a poor measure of fame.
FAMOUS = """
Schriftsteller: Goethe, Shakespeare, Tolstoi, Kafka, Cervantes
Schriftstellerinnen: Astrid Lindgren, Agatha Christie, Jane Austen, Selma Lagerlöf
Physiker: Einstein, Newton, Planck, Maxwell, Hawking
Chemiker: Mendelejew, Lavoisier, Nobel, Pasteur
Mathematiker: Euklid, Archimedes, Gauß, Euler
Mathematikerinnen: Emmy Noether, Ada Lovelace, Hypatia
Philosophen: Sokrates, Platon, Aristoteles, Kant, Nietzsche
Maler: Leonardo da Vinci, Rembrandt, Van Gogh, Picasso, Monet
Komponisten: Mozart, Beethoven, Bach, Vivaldi, Chopin
Schauspieler: Charlie Chaplin, Marlon Brando, Tom Hanks
Schauspielerinnen: Marilyn Monroe, Marlene Dietrich, Audrey Hepburn
Sänger: Elvis Presley, Michael Jackson, Freddie Mercury
Sängerinnen: Madonna, Whitney Houston, Céline Dion
Fußballspieler: Pelé, Maradona, Messi, Zidane
Seefahrer: Kolumbus, Magellan, Vasco da Gama, James Cook
Erfinder: Edison, Tesla, Gutenberg, James Watt
Astronomen: Kopernikus, Kepler, Galilei, Halley
Naturforscher: Darwin, Humboldt, Linné
Polarforscher: Amundsen, Scott, Shackleton, Nansen
"""


PLACES = {  # topic: the list she tells when asked which ones she knows
    "known_rivers": "Flüsse: Donau, Rhein, Elbe, Nil, Amazonas, Mississippi",
    "known_mountains": "Berge: Großglockner, Zugspitze, Matterhorn, Kilimandscharo, Mount Everest",
    "known_countries": "Länder: Österreich, Deutschland, Italien, Frankreich, Spanien, Polen, Japan, China",
}


def known(topic: str, line: str) -> dict:
    """What she tells of a whole kind. Its names are hers to say, not all there are."""
    plural, names = line.split(": ")
    *first, last = names.split(", ")
    return {"topic": topic, "answer": plural,
            "sentence": f"Ich kenne die *{plural} {' , '.join(first)} und {last} .",
            "questions": [f"Welche {plural} kennst du ?", f"Kennst du {plural} ?",
                          f"Welche {plural} kennst du denn ?"]}


def places() -> list[dict]:
    facts = [known(topic, line) for topic, line in PLACES.items()]
    for fact in facts:  # no other sentence lists them, so these lead here too
        plural = fact["answer"]
        fact["questions"] += [f"Welche {plural} gibt es ?", f"Nenne mir {plural} .",
                              f"Nenn mir ein paar {plural} ."]
    return facts


def professions(rows: list[dict]) -> list[dict]:
    """Lists of famous people, and what a person did: the first profession in Wikidata's German
    description."""
    facts = []
    for line in FAMOUS.strip().splitlines():
        plural, names = line.split(": ")
        *first, last = names.split(", ")
        facts.append({
            "topic": "famous", "answer": plural,
            "sentence": f"Berühmte *{plural} sind {' , '.join(first)} und {last} .",
            "questions": [f"Wer sind die berühmtesten {plural} ?", f"Was sind die berühmtesten {plural} ?",
                          f"Nenne berühmte {plural} .", f"Welche {plural} sind berühmt ?",
                          f"Kennst du berühmte {plural} ?", f"Nenne mir berühmte {plural} .",
                          f"Nenn mir ein paar berühmte {plural} .", f"Welche berühmten {plural} gibt es ?"]})
        # without "berühmte" any one of them would do; now the whole list answers
        facts.append(known("acquainted", line))
    listed = len(facts)
    for row in sorted(rows, key=lambda r: (-r["fame"], r["id"])):
        name = row["subject"]
        told = tokenize(re.sub(r"\bAutor\b", "Schriftsteller", row["value"]))
        job = PROFESSION_OF.get(name) or next((w for w in told if w in PROFESSIONS), None)
        if (job is None or name in UNLISTED or not CLEAN.fullmatch(name)
                or EVERYDAY & set(name.lower().split())):
            continue
        was, had = ("war", "hatte") if row["dead"] else ("ist", "hat")
        questions = [f"Was {was} {name} von Beruf ?", f"Welchen Beruf {had} {name} ?"]
        if row["dead"]:  # "Wer ist ..." would also find "Der Film ... ist von ..."
            questions.append(f"Wer war {name} ?")
        facts.append({"topic": "profession", "sentence": f"{name} {was} von Beruf *{job} .",
                      "questions": questions, "answer": job, "wikidata": row["id"], "fame": row["fame"]})
    return facts[: listed + LIMITS["profession"]]


def write(name: str, title: str, facts: list[dict], source: str = "Wikidata (CC0)") -> None:
    data = {"title": title, "source": source, "facts": facts}
    (FOLDER / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n",
                                         encoding="utf-8")
    text = "\n".join(re.sub(r" ([.,?:])", r"\1", f["sentence"].replace("*", "")) for f in facts)
    (FOLDER / f"{name}.txt").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    raw = json.loads((FOLDER / "raw" / "wikidata.json").read_text(encoding="utf-8"))
    built = build(raw)
    everything = states() + places() + portraits(built) + professions(raw["description"]) + built
    for name, (title, topics) in CATEGORIES.items():
        facts = [f for f in everything if f["topic"] in topics]
        write(name, title, facts)
        print(f"{name}: {len(facts)} facts, {len({f['answer'] for f in facts})} answers")
    print(len(everything), "facts in all")
