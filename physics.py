"""The category physics: terms, quantities and their units, discoveries and values, by hand.

    .venv/bin/python physics.py            # writes knowledge/physics.json and .txt
    .venv/bin/python physics.py --check    # compares names and temperatures with Wikidata (CC0)

The sentences are our own; no text is taken from a book or a site. ``--check`` needs the network.
"""

from __future__ import annotations

import sys
import time

from knowledge import tokenize, write

# Lea finds a sentence by its words. So each term stands in one sentence only, and the others say it in
# another way; ``test_every_question_leads_to_a_sentence_with_its_answer`` checks it.
# subject | what it is | the subject after "über", where it differs
TERMS = """
Die Mechanik | ist die Lehre von Bewegungen und Kräften
Die Optik | ist die Lehre von den Lichtstrahlen
Die Akustik | ist die Lehre von den Tönen und Geräuschen
Die Thermodynamik | ist die Lehre von heißen und kalten Körpern
Die Elektrizitätslehre | ist die Lehre von Strömen und Ladungen
Die Kernphysik | ist die Lehre von den Atomkernen
Die Quantenphysik | ist die Lehre vom Verhalten kleinster Teilchen
Die Beschleunigung | ist der Zuwachs an Tempo je Sekunde
Die Trägheit | ist das Bestreben eines Körpers , in seiner Bewegung zu verharren
Die Reibung | ist das Hemmnis , das bewegte Körper bremst
Der Auftrieb | ist der Schub , der Körper im Wasser nach oben drückt | den Auftrieb
Der Impuls | ist der Schwung eines bewegten Körpers | den Impuls
Das Drehmoment | ist die Drehwirkung an einem langen Arm
Ein Flaschenzug | ist eine Vorrichtung aus Rollen und Seilen zum leichteren Heben | einen Flaschenzug
Die Wärmeleitung | ist der Transport von Wärme durch einen festen Stoff
Die Verdunstung | ist der langsame Übergang vom Wasser zum Gas
Die Kondensation | ist der Übergang vom Gas zur Flüssigkeit
Ein Stromkreis | ist ein geschlossener Weg für elektrische Ladungen | einen Stromkreis
Ein Kurzschluss | ist eine Verbindung beider Pole ohne Verbraucher | einen Kurzschluss
Ein Isolator | ist ein Stoff , der Ladungsträger nicht durchlässt | einen Isolator
Ein Halbleiter | ist ein Stoff wie Silicium , der nur unter Umständen leitet | einen Halbleiter
Ein Transistor | ist ein elektronischer Schalter und Verstärker | einen Transistor
Ein Generator | ist eine Maschine , die aus Drehung eine Spannung erzeugt | einen Generator
Ein Elektromotor | ist eine Maschine , die Strom in Drehung umwandelt | einen Elektromotor
Ein Transformator | ist ein Gerät , das eine Wechselspannung ändert | einen Transformator
Ein Magnetfeld | ist der Raum , in dem ein Magnetstein wirkt
Eine Welle | ist eine Schwingung , die sich im Raum ausbreitet
Die Wellenlänge | ist der Abstand zwischen zwei Wellenbergen
Die Amplitude | ist der größte Ausschlag einer Schwingung
Ein Echo | ist ein zurückgeworfenes Geräusch
Der Ultraschall | ist ein Ton , der für Menschen zu hoch ist | den Ultraschall
Die Reflexion | ist das Zurückwerfen von Strahlen an einer Oberfläche
Die Lichtbrechung | ist das Abknicken von Strahlen beim Übergang in einen anderen Stoff
Ein Prisma | ist ein Glaskörper , der weiße Strahlen in Farben zerlegt
Ein Laser | ist eine Lichtquelle mit scharf gebündeltem Strahl | einen Laser
Ein Elektron | ist ein negativ geladenes Teilchen der Atomhülle
Ein Proton | ist ein positiv geladenes Teilchen im Atomkern
Ein Neutron | ist ein ungeladenes Teilchen im Atomkern
Ein Photon | ist ein Lichtteilchen
Die Halbwertszeit | ist die Dauer , in der die Hälfte der Atomkerne zerfällt
Das Vakuum | ist ein nahezu leerer Raum
Ein Supraleiter | ist ein Stoff , der ohne jeden Verlust leitet | einen Supraleiter
"""

# the quantity as subject | as object | what it is | measured with | its unit
QUANTITIES = """
Die Schubkraft | die Schubkraft | die Ursache , die Flieger voranbringt | dem Federkraftmesser | Newton
Die Masse | die Masse | die Menge an Materie in einem Körper | der Waage | Kilogramm
Die Leistung | die Leistung | die verrichtete Arbeit je Sekunde | dem Wattmeter | Watt
Die elektrische Spannung | die elektrische Spannung | der Antrieb , der Ladungsträger fließen lässt | dem Voltmeter | Volt
Die Stromstärke | die Stromstärke | die Menge der Ladungsträger , die je Sekunde fließen | dem Amperemeter | Ampere
Der elektrische Widerstand | den elektrischen Widerstand | die Hemmung der Ladungsträger in einem Draht | dem Ohmmeter | Ohm
Die Frequenz | die Frequenz | die Anzahl der Schwingungen je Sekunde | dem Frequenzzähler | Hertz
Der Druck | den Druck | die Last auf jedem Quadratmeter einer Fläche | dem Manometer | Pascal
Der Luftdruck | den Luftdruck | das Gewicht der Lufthülle über uns | dem Barometer | Hektopascal
Die Lautstärke | die Lautstärke | die Stärke eines Geräuschs | dem Schallpegelmesser | Dezibel
Die Luftfeuchtigkeit | die Luftfeuchtigkeit | der Anteil an Wasserdampf | dem Hygrometer | Hundertsteln
Die Windgeschwindigkeit | die Windgeschwindigkeit | das Tempo der Luft | dem Anemometer | Knoten
Die Radioaktivität | die Radioaktivität | der Zerfall instabiler Atomkerne | dem Geigerzähler | Becquerel
Die elektrische Ladung | die elektrische Ladung | der Überschuss oder Mangel an geladenen Teilchen | dem Elektrometer | Coulomb
Die Lichtstärke | die Lichtstärke | die Helligkeit einer Lampe in einer Richtung | dem Fotometer | Candela
"""

# article and unit | whom it is named after
NAMED = """
Das Newton | Isaac Newton
Das Joule | James Prescott Joule
Das Watt | James Watt
Das Volt | Alessandro Volta
Das Ampere | André-Marie Ampère
Das Ohm | Georg Simon Ohm
Das Coulomb | Charles Augustin de Coulomb
Das Farad | Michael Faraday
Das Henry | Joseph Henry
Das Hertz | Heinrich Hertz
Das Pascal | Blaise Pascal
Das Becquerel | Henri Becquerel
Das Celsius | Anders Celsius
Das Fahrenheit | Daniel Gabriel Fahrenheit
Das Ångström | Anders Jonas Ångström
"""

# in degrees Celsius, rounded
MELTS = """Gold 1064, Eisen 1538, Silber 962, Kupfer 1085, Aluminium 660, Blei 327, Zinn 232, Zink 420,
Nickel 1455, Platin 1768, Wolfram 3422, Titan 1668, Magnesium 650, Natrium 98, Cobalt 1495, Chrom 1907"""
BOILS = """Quecksilber 357, Brom 59, Stickstoff -196, Sauerstoff -183, Helium -269, Wasserstoff -253,
Argon -186, Neon -246"""

# a sentence with its answer marked | its questions
FACTS = """
Die Röntgenstrahlen entdeckte Wilhelm Conrad *Röntgen | Wer entdeckte die Röntgenstrahlen ?
Den Atomkern entdeckte Ernest *Rutherford | Wer entdeckte den Atomkern ?
Die Kernspaltung entdeckten Otto Hahn und Fritz *Straßmann | Wer entdeckte die Kernspaltung ?
Die Relativitätstheorie stammt von Albert *Einstein | Von wem stammt die Relativitätstheorie ?
Das Gesetz der Schwerkraft fand Isaac *Newton | Wer fand das Gesetz der Schwerkraft ?
Die Quantentheorie begründete Max *Planck | Wer begründete die Quantentheorie ?
Die Unschärferelation formulierte Werner *Heisenberg | Wer formulierte die Unschärferelation ?
Die elektromagnetischen Wellen wies zuerst Heinrich *Hertz nach | Wer wies die elektromagnetischen Wellen zuerst nach ?
Die erste Batterie baute Alessandro *Volta | Wer baute die erste Batterie ?
Das Barometer erfand Evangelista *Torricelli | Wer erfand das Barometer ?
Das Auftriebsgesetz fand *Archimedes | Wer fand das Auftriebsgesetz ?
Wasser siedet auf Meereshöhe bei *100 Grad Celsius | Bei wie viel Grad siedet Wasser auf Meereshöhe ?
Wasser gefriert bei *0 Grad Celsius | Bei wie viel Grad gefriert Wasser ?
Ein Lichtstrahl legt in einer Sekunde rund 300000 *Kilometer zurück | Wie weit kommt ein Lichtstrahl in einer Sekunde ?
Die Fallbeschleunigung beträgt bei uns rund zehn Meter je *Quadratsekunde | Wie groß ist die Fallbeschleunigung bei uns ?
Sonnenlicht braucht bis zur Erde rund acht *Minuten | Wie lange braucht Sonnenlicht bis zur Erde ?
Die Induktionsgesetze fand Michael *Faraday | Wer fand die Induktionsgesetze ?
Die ersten Uranstrahlen bemerkte Henri *Becquerel | Wer bemerkte die ersten Uranstrahlen ?
Das ohmsche Gesetz lautet U gleich R mal *I | Wie lautet das ohmsche Gesetz ?
Das zweite newtonsche Gesetz lautet F gleich m mal *a | Wie lautet das zweite newtonsche Gesetz ?
Einsteins berühmteste Formel lautet E gleich m mal c hoch *zwei | Wie lautet Einsteins berühmteste Formel ?
Der Energieerhaltungssatz besagt , dass nichts verloren *geht | Was besagt der Energieerhaltungssatz ?
Kälter als minus *273 Grad Celsius wird es nirgends | Wie kalt wird es höchstens ?
Im Weltall hört man nichts , weil dort die *Luft fehlt | Warum hört man im Weltall nichts ?
Gleiche Magnetpole stoßen einander *ab | Was machen gleiche Magnetpole ?
Verschiedene Magnetpole ziehen einander *an | Was machen verschiedene Magnetpole ?
Eisberge schwimmen , weil gefrorenes Wasser *leichter ist | Warum schwimmen Eisberge ?
Ein Geräusch legt je Sekunde rund 340 *Meter zurück | Wie weit kommt ein Geräusch je Sekunde ?
Man hört den Donner nach dem Blitz , weil Töne *langsamer sind | Warum hört man den Donner nach dem Blitz ?
Der Himmel leuchtet blau , weil Luft blaue Strahlen stärker *streut | Warum leuchtet der Himmel blau ?
Kupfer leitet gut , weil es viele freie *Ladungsträger hat | Warum leitet Kupfer gut ?
In den Sternen verschmilzt Wasserstoff zu *Helium | Wozu verschmilzt Wasserstoff in den Sternen ?
In Joule misst man den *Energiegehalt | Was misst man in Joule ?
Die drei Aggregatzustände heißen fest , flüssig und *gasförmig | Wie heißen die drei Aggregatzustände ?
"""


def rows(text: str) -> list[list[str]]:
    return [[part.strip() for part in line.split("|")] for line in text.strip().splitlines()]


def temperatures(text: str) -> list[tuple[str, int]]:
    return [(name, int(degrees)) for name, degrees in (pair.split() for pair in text.split(","))]


def facts() -> list[dict]:
    out = []

    def add(topic: str, subject: str, sentence: str, *questions: str) -> None:
        out.append({"topic": topic, "subject": subject, "sentence": f"{sentence} .",
                    "questions": list(questions), "answer": tokenize(sentence.split("*")[1])[0]})

    for subject, what, *after in rows(TERMS):
        *article, name = subject.split()
        asked = " ".join([article[0].lower(), *article[1:], name])
        about = after[0] if after else asked
        add("physics terms", name, f"{' '.join([*article, '*' + name])} {what}", f"Was ist {asked} ?",
            f"Was weißt du über {about} ?", f"Kannst du mir {about} erklären ?")
    for subject, thing, what, tool, unit in rows(QUANTITIES):
        *article, name = subject.split()
        it = "ihn" if thing.startswith("den") else "sie"
        add("physics quantities", name,
            f"{' '.join([*article, '*' + name])} ist {what} , man misst {it} mit {tool} in {unit}",
            f"Was ist {' '.join([article[0].lower(), *article[1:], name])} ?",
            f"In welcher Einheit misst man {thing} ?", f"Womit misst man {thing} ?")
    for unit, person in rows(NAMED):
        *front, last = person.split()
        add("physics names", unit, f"{unit} ist nach {' '.join([*front, '*' + last])} benannt",
            f"Nach wem ist {unit[0].lower()}{unit[1:]} benannt ?")
    for verb, asked, table in (("schmilzt", "Schmelzpunkt", MELTS), ("siedet", "Siedepunkt", BOILS)):
        for name, degrees in temperatures(table):
            value = f"{'minus ' if degrees < 0 else ''}*{abs(degrees)}"
            add(f"physics {asked}", name, f"{name} {verb} bei {value} Grad Celsius",
                f"Bei wie viel Grad {verb} {name} ?", f"Bei welcher Temperatur {verb} {name} ?")
    for sentence, question in rows(FACTS):
        add("physics facts", sentence.replace("*", ""), sentence, question)
    return out


def check() -> None:
    """Every temperature and namesake that Wikidata does not confirm; it holds several values each.
    Read on 2026-12-29: all but tungsten, 3410 there and 3422 in newer tables."""
    from wikidata import ask

    to_celsius = {"Q25267": lambda x: x, "Q11579": lambda x: x - 273.15, "Q42289": lambda x: (x - 32) / 1.8}
    for prop, table in (("P2101", MELTS), ("P2102", BOILS)):
        found = ask(f"""SELECT ?a ?u ?unit WHERE {{ ?s wdt:P31 wd:Q11344 ; rdfs:label ?a ; p:{prop}/psv:{prop}
            [wikibase:quantityAmount ?u ; wikibase:quantityUnit ?unit] . FILTER(LANG(?a) = "de") }}""")
        for name, degrees in temperatures(table):
            values = [to_celsius[unit](float(r["u"]["value"])) for r in found if r["a"]["value"] == name
                      and (unit := r["unit"]["value"].rsplit("/", 1)[1]) in to_celsius]
            if not any(abs(v - degrees) <= 3 for v in values):
                print(f"{name} {degrees}: Wikidata has {[round(v) for v in values]}")
        time.sleep(3)
    names: dict[str, set[str]] = {}
    units = " ".join(f'"{unit.split()[-1]}"@de "Grad {unit.split()[-1]}"@de' for unit, _ in rows(NAMED))
    for r in ask(f"""SELECT DISTINCT ?a ?u WHERE {{ VALUES ?a {{ {units} }} ?s rdfs:label ?a ; wdt:P138 ?p .
            ?p rdfs:label ?u . FILTER(LANG(?u) = "de") }}"""):
        names.setdefault(r["a"]["value"].split()[-1], set()).add(r["u"]["value"])
    for unit, person in rows(NAMED):
        if person not in names.get(unit.split()[-1], ()):
            print(f"{unit}, {person}: Wikidata has {names.get(unit.split()[-1])}")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        write("physics", "Physik", facts(),
              "written by hand; temperatures and namesakes checked with Wikidata (CC0)")
        print(len(facts()), "facts")
