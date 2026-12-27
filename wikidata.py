"""Fetch general-knowledge facts from Wikidata (CC0) into ``knowledge/raw/wikidata.json``.

    .venv/bin/python wikidata.py

``knowledge.py`` then turns the raw facts into sentences and questions.
"""

from __future__ import annotations

import http.client
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ENDPOINT = "https://query.wikidata.org/sparql"
RAW = Path(__file__).resolve().parent / "knowledge" / "raw" / "wikidata.json"
COUNTRY = "?s wdt:P31 wd:Q3624078 . FILTER NOT EXISTS {?s wdt:P576 ?gone}"


def known(kind: str, least: int) -> str:
    """Things of one kind that at least ``least`` Wikimedia projects write about."""
    return f"?s {kind} ; wikibase:sitelinks ?fame . FILTER(?fame >= {least})"


def person(occupation: str, least: int) -> str:
    return known(f"wdt:P106 wd:{occupation}", least)


PEOPLE = {"physicist": ("Q169470", 90), "composer": ("Q36834", 110), "painter": ("Q1028181", 100),
          "writer": ("Q36180", 140), "philosopher": ("Q4964182", 110),
          "mathematician": ("Q170790", 90), "explorer": ("Q11900058", 60),
          "chemist": ("Q593644", 80), "inventor": ("Q205375", 80),
          "politician": ("Q82955", 170), "singer": ("Q177220", 130), "actor": ("Q33999", 130),
          "footballer": ("Q937857", 100)}

# topic: (which subjects, which property, whether the value is a plain literal)
QUERIES = {
    "capital": (COUNTRY, "wdt:P36", False),
    "continent": (COUNTRY, "wdt:P30", False),
    "currency": (COUNTRY, "wdt:P38", False),
    "language": (COUNTRY, "wdt:P37", False),
    "state_capital": ("VALUES ?k {wd:Q1221156 wd:Q261543 wd:Q23058} ?s wdt:P31 ?k .", "wdt:P36", False),
    "symbol": ("?s wdt:P31 wd:Q11344 .", "wdt:P246", True),
    "atomic_number": ("?s wdt:P31 wd:Q11344 .", "wdt:P1086", True),
    "city_country": (known("wdt:P31 wd:Q1549591", 90), "wdt:P17", False),
    "river_mouth": (known("wdt:P31 wd:Q4022", 45), "wdt:P403", False),
    "mountain_country": (known("wdt:P31 wd:Q8502", 45), "wdt:P17", False),
    "painting_artist": (known("wdt:P31 wd:Q3305213", 30), "wdt:P170", False),
    "book_author": (known("wdt:P31 wd:Q7725634", 60), "wdt:P50", False),
    "city_country_2": (known("wdt:P31 wd:Q515", 100), "wdt:P17", False),
    "island_country": (known("wdt:P31 wd:Q23442", 60), "wdt:P17", False),
    "lake_country": (known("wdt:P31 wd:Q23397", 45), "wdt:P17", False),
    "film_director": (known("wdt:P31 wd:Q11424", 65), "wdt:P57", False),
    **{f"born_year_{k}": (person(*v), "wdt:P569", True) for k, v in PEOPLE.items()},
    **{f"died_year_{k}": (person(*v), "wdt:P570", True) for k, v in PEOPLE.items()},
    **{f"born_place_{k}": (person(*v), "wdt:P19", False) for k, v in PEOPLE.items()},
}


def ask(query: str) -> list[dict]:
    data = urllib.parse.urlencode({"query": query, "format": "json"}).encode()
    request = urllib.request.Request(ENDPOINT, data, {
        "User-Agent": "generic-facts-fetcher/1.0 (python-urllib)",
        "Accept": "application/sparql-results+json"})
    with urllib.request.urlopen(request, timeout=90) as reply:
        return json.load(reply)["results"]["bindings"]


def fetch(topic: str) -> list[dict]:
    subjects, prop, literal = QUERIES[topic]
    value = ("BIND(STR(?v) AS ?value)" if literal else
             '?v rdfs:label ?value . FILTER(LANG(?value) = "de")')
    fame = "" if "?fame" in subjects else "?s wikibase:sitelinks ?fame ."
    rows = ask(f"""SELECT DISTINCT ?s ?subject ?value ?fame WHERE {{
        {subjects} {fame} ?s {prop} ?v .
        ?s rdfs:label ?subject . FILTER(LANG(?subject) = "de") {value} }}""")
    return [{"id": r["s"]["value"].rsplit("/", 1)[1], "subject": r["subject"]["value"],
             "value": r["value"]["value"], "fame": int(r["fame"]["value"])} for r in rows]


def describe(raw: dict) -> list[dict]:
    """Every person's German one-line description, whose first profession is the main one: the
    property "occupation" lists every sideline without an order. ``dead`` tells "war" from "ist"."""
    people = sorted({r["id"] for topic, rows in raw.items() if topic.startswith(("born_", "died_"))
                     for r in rows})
    out = []
    for at in range(0, len(people), 200):
        ids = " ".join(f"wd:{i}" for i in people[at:at + 200])
        rows = ask(f"""SELECT DISTINCT ?s ?subject ?value ?fame WHERE {{
            VALUES ?s {{ {ids} }} ?s wikibase:sitelinks ?fame ; rdfs:label ?subject ;
            schema:description ?value . FILTER(LANG(?subject) = "de" && LANG(?value) = "de") }}""")
        time.sleep(3)
        dead = {r["s"]["value"] for r in ask(
            f"SELECT DISTINCT ?s WHERE {{ VALUES ?s {{ {ids} }} ?s wdt:P570 ?d }}")}
        out += [{"id": r["s"]["value"].rsplit("/", 1)[1], "subject": r["subject"]["value"],
                 "value": r["value"]["value"], "fame": int(r["fame"]["value"]),
                 "dead": r["s"]["value"] in dead} for r in rows]
        time.sleep(3)
    return out


if __name__ == "__main__":
    RAW.parent.mkdir(parents=True, exist_ok=True)
    raw = json.loads(RAW.read_text(encoding="utf-8")) if RAW.exists() else {}
    for name in [*QUERIES, "description"]:
        if name in raw:  # a rerun fetches only what is missing
            continue
        try:
            raw[name] = describe(raw) if name == "description" else fetch(name)
            print(f"{name}: {len(raw[name])}", flush=True)
        except (OSError, ValueError, KeyError, http.client.HTTPException) as error:
            print(f"{name}: failed, {error}", flush=True)
        RAW.write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding="utf-8")
        time.sleep(3)
