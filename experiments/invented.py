"""The first curriculum: generated sentences about invented people. Kept for the experiments.

A fifth of the values and of the names, and two question wordings, are held out: they appear in
exams only. So an exam never asks for a word a lesson has taught.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np

MATERIALS = """Holz Stein Glas Papier Eisen Kupfer Silber Gold Leder Stoff Woll Stroh Blech Ton
Wachs Garten Küchen Keller Dach Hof Wald Wiesen See Fluss Berg Tal Winter Sommer Herbst Frühlings
Morgen Abend Nacht Sonnen Mond Sternen Regen Schnee Wind Wolken Kinder Puppen Bauern Fischer Jäger
Bäcker Schneider Maler Schul Markt Reise Spiel Fest Hochzeits Geburtstags Apfel Birnen Kirschen
Pflaumen Nuss Rosen Tulpen Linden Eichen Tannen Pferde Katzen Vogel Hasen Bären""".split()
THINGS = """tisch stuhl schrank kasten korb eimer teller becher krug löffel topf deckel schlüssel
wagen schlitten karren turm zaun brunnen ofen teppich vorhang spiegel rahmen hut mantel schuh
gürtel knopf ring beutel sack koffer ball drachen kreisel kalender brief stempel pinsel hammer
nagel besen schirm hocker schemel sessel balken pfosten ständer halter kranz strauß kuchen garten
weg platz graben hügel schuppen stall laden handel träger wächter zettel haken griff riemen
schläger kessel trog""".split()
PLACES = [a + b for a in """See Linden Stein Birken Hohen Alten Neuen Grün Weiden Rosen Eichen
Sonnen Königs Falken Wolfs Hirsch Silber Sand Moor Wiesen Tannen Kirch Mühl Brücken""".split()
          for b in """burg berg dorf feld bach hausen tal brunn heim au stadt kirchen""".split()]
OBJECTS = [a + b for a in MATERIALS for b in THINGS]
# invented names, so that training never talks about a person the user tells Lea about
FIRST = """Avila Bruno Cosima Darian Elvira Falko Gesine Hanno Ilvy Jorin Kalea Lennart Mirea Nilo
Orla Pelle Quirin Runa Silvan Tamme Undine Valentin Wanja Xenia Yorick Zelda""".split()
LAST = """Torvund Ankerlo Bressin Calmund Dorvath Elmquist Fenhagen Grimald Holvede Isenwart
Jorvik Kelmendi Lorvang Mirbach Norwede Ostrava Pellworm Querling Rondal Sundberg Tilmark Ulvang
Vestrup Wendholt Yserloh Zandvik""".split()

VERBS = {"wohnt": PLACES, "arbeitet": PLACES, "kauft": OBJECTS, "sucht": OBJECTS,
         "malt": OBJECTS, "repariert": OBJECTS, "verkauft": OBJECTS, "besitzt": OBJECTS}
TELL = {
    "place": ("{s} {v} in *{o} .", "{s} {v} seit langem in *{o} .", "in *{o} {v} {s} .",
              "heute {v} {s} in *{o} ."),
    "object": ("{s} {v} einen *{o} .", "heute {v} {s} den *{o} .", "den *{o} {v} {s} gern .",
               "{s} {v} oft einen *{o} ."),
}
ASK = {
    "place": ("wo {v} {s} ?", "sag mir , wo {s} {v} ?", "weißt du , wo {s} {v} ?",
              "in welchem ort {v} {s} ?"),
    "object": ("was {v} {s} ?", "sag mir , was {s} {v} ?", "weißt du , was {s} {v} ?",
               "welche sache {v} {s} ?"),
}
ASK_NEW = {
    "place": ("wo genau {v} {s} eigentlich ?", "kannst du mir sagen , wo {s} heute {v} ?"),
    "object": ("was genau {v} {s} eigentlich ?", "kannst du mir sagen , was {s} heute {v} ?"),
}


def held_out(word: str) -> bool:
    return hashlib.blake2b(b"exam " + word.encode(), digest_size=1).digest()[0] < 51


@dataclass(frozen=True)
class Fact:
    person: str
    verb: str
    value: str

    @property
    def kind(self) -> str:
        return "place" if VERBS[self.verb] is PLACES else "object"

    def _fill(self, pattern: str) -> list[str]:
        return pattern.format(s=self.person, v=self.verb, o=self.value).split()

    def sentence(self, rng: np.random.Generator) -> tuple[list[str], int]:
        words = self._fill(str(rng.choice(TELL[self.kind])))
        marked = next(i for i, w in enumerate(words) if w.startswith("*"))
        words[marked] = words[marked][1:]
        return words, marked

    def question(self, rng: np.random.Generator, new_wording: bool = False) -> list[str]:
        return self._fill(str(rng.choice((ASK_NEW if new_wording else ASK)[self.kind])))


def facts(rng: np.random.Generator, people: int, exam: bool) -> list[Fact]:
    """Two facts each about ``people`` people, from the training or the exam part of the words."""
    names = [f"{a} {b}" for a in FIRST for b in LAST if held_out(f"{a} {b}") == exam]
    out = []
    for i in rng.choice(len(names), people, replace=False):
        for verb in rng.choice(list(VERBS), 2, replace=False):
            values = [w for w in VERBS[str(verb)] if held_out(w) == exam]
            out.append(Fact(names[int(i)], str(verb), str(rng.choice(values))))
    return out
