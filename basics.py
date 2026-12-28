"""The category "Grundwissen": what everyday and school words mean, written by hand.

    .venv/bin/python basics.py

Each line is ``subject | what it is | the subject after "über"``; the last part is left out where it
equals the subject. Every fact is also asked with open questions such as "Was weißt du über ...?",
so that Lea learns which words belong to the question alone. She answers them with one sentence.
"""

from __future__ import annotations

from knowledge import tokenize, write

BASICS = {
    "subjects": """
Mathematik | ist die Wissenschaft von Zahlen , Formen und Mustern
Physik | ist die Wissenschaft von Kräften , Bewegung und Materie
Chemie | ist die Wissenschaft von den Stoffen und ihren Reaktionen
Biologie | ist die Wissenschaft von den Lebewesen
Astronomie | ist die Wissenschaft von den Himmelskörpern
Geografie | ist die Wissenschaft von der Erdoberfläche
Medizin | ist die Wissenschaft von Krankheiten und ihrer Heilung
Informatik | ist die Wissenschaft von der Verarbeitung von Daten
Philosophie | ist die Suche nach dem Sinn des Daseins
Psychologie | ist die Wissenschaft vom Erleben und Verhalten
Statistik | ist das Sammeln und Auswerten von Daten
Archäologie | ist die Erforschung alter Kulturen durch Ausgrabungen
Kunst | ist das schöpferische Gestalten von Werken
Musik | ist das Gestalten mit Tönen und Klängen
Literatur | ist die Gesamtheit geschriebener Werke
Malerei | ist das Schaffen von Bildern mit Farben
Architektur | ist die Lehre vom Entwerfen von Gebäuden
""",
    "space": """
Planeten | sind große Himmelskörper , die einen Stern umkreisen
Die Sonne | ist der Stern im Zentrum unseres Sonnensystems
Der Mond | ist der natürliche Begleiter der Erde | den Mond
Die Erde | ist der dritte Planet des Sonnensystems
Galaxien | sind riesige Ansammlungen von Sternen
Die Milchstraße | ist unsere Heimatgalaxie
Kometen | sind Himmelskörper aus gefrorenem Gas und Staub
Das Universum | ist die Gesamtheit von Raum , Zeit und Materie
Satelliten | sind künstliche Flugkörper in einer Umlaufbahn
Astronauten | sind Menschen , die in den Weltraum fliegen
Raketen | sind Flugkörper mit eigenem Antrieb durch Rückstoß
""",
    "nature": """
Vulkane | sind Öffnungen im Boden , aus denen Lava austreten kann
Erdbeben | sind plötzliche Erschütterungen des Bodens
Gletscher | sind große Eismassen , die langsam fließen
Wüsten | sind sehr trockene Gebiete mit wenig Niederschlag
Inseln | sind Landflächen , die ganz von Wasser umgeben sind
Ozeane | sind die größten Gewässer der Welt
Gebirge | sind zusammenhängende Gebiete aus hohen Bergen
Regen | ist Niederschlag in flüssiger Form
Schnee | ist Niederschlag aus kleinen Eiskristallen
Wolken | sind Ansammlungen feiner Wassertröpfchen am Himmel
Wind | ist bewegte Luft
Gewitter | sind Unwetter mit Blitz und Donner
Der Regenbogen | entsteht durch Sonnenlicht in Wassertropfen | den Regenbogen
Das Klima | ist der typische Verlauf der Witterung in vielen Jahren
Das Wetter | ist der Zustand der Luft an einem bestimmten Ort
Der Klimawandel | ist die langfristige Erwärmung der Welt durch Treibhausgase | den Klimawandel
Die Atmosphäre | ist die schützende Hülle aus Luft
Ebbe | ist das Sinken des Wassers am Meer
Flut | ist das Steigen des Wassers am Meer
Wälder | sind große Flächen mit vielen Bäumen
""",
    "life": """
Tiere | sind Lebewesen , die sich von anderen Lebewesen ernähren
Pflanzen | sind Lebewesen , die mit Sonnenlicht wachsen
Pilze | sind Lebewesen wie Hefe und Champignons
Bakterien | sind winzige Lebewesen aus einer einzigen Zelle
Viren | sind winzige Krankheitserreger ohne eigenen Stoffwechsel
Säugetiere | sind Wirbeltiere , die ihren Nachwuchs mit Milch säugen
Vögel | sind Wirbeltiere mit Federn und Flügeln
Fische | sind Wirbeltiere , die im Wasser mit Kiemen atmen
Insekten | sind Gliedertiere mit sechs Beinen
Spinnen | sind Gliedertiere mit acht Beinen
Reptilien | sind Wirbeltiere mit trockener , schuppiger Haut
Amphibien | sind Wirbeltiere , die an Land und im Wasser leben
Dinosaurier | waren Urzeittiere , die vor Millionen Jahren lebten
Bäume | sind große Gewächse mit einem Stamm aus Holz
Blumen | sind Gewächse mit auffälligen Blüten
Bienen | sind Nutztiere , die Honig herstellen
Hunde | sind Haustiere , die vom Wolf abstammen
Katzen | sind Haustiere , die gern Mäuse jagen
Pferde | sind Huftiere , auf denen Menschen reiten
Wale | sind riesige Meerestiere , die Luft atmen
Pinguine | sind Seevögel ohne Flugfähigkeit
Elefanten | sind die größten Landtiere der Welt
Zellen | sind die kleinsten Bausteine aller Lebewesen
Fotosynthese | ist die Bildung von Zucker mit Hilfe von Sonnenlicht
Die Evolution | ist die allmähliche Entwicklung der Arten
Gene | sind Abschnitte der Erbinformation
""",
    "body": """
Das Herz | ist ein Muskel , der den Kreislauf antreibt
Das Gehirn | ist das Organ , mit dem wir denken
Die Lunge | ist das Organ , mit dem wir atmen
Die Haut | ist das größte Organ des Menschen
Der Magen | ist das Organ , in dem Nahrung verdaut wird | den Magen
Die Leber | ist das Organ , das Giftstoffe abbaut
Die Nieren | sind Organe , die Harn bilden
Knochen | sind die harten Teile des Skeletts
Muskeln | sind Gewebe , die den Körper bewegen
Nerven | sind Bahnen , die Signale im Körper leiten
Blut | ist die rote Flüssigkeit in unseren Adern
Vitamine | sind lebenswichtige Stoffe in der Nahrung
Fieber | ist eine erhöhte Körpertemperatur
Impfungen | sind vorbeugende Maßnahmen gegen Krankheiten
Schlaf | ist ein Zustand der Ruhe und Erholung
""",
    "matter": """
Atome | sind die Grundbausteine der Materie
Moleküle | sind Verbindungen aus mehreren Atomen
Elektronen | sind negativ geladene Teilchen
Protonen | sind positiv geladene Teilchen
Metalle | sind Stoffe , die elektrischen Strom gut leiten
Energie | ist das Arbeitsvermögen eines Körpers
Elektrizität | ist die Bewegung elektrischer Ladungen
Die Schwerkraft | ist die Kraft , mit der sich Massen anziehen
Licht | ist sichtbare elektromagnetische Strahlung
Schall | ist eine Schwingung , die sich durch Luft ausbreitet
Magnete | sind Körper , die Eisen anziehen
Eis | ist gefrorenes Wasser
Dampf | ist gasförmiges Wasser
Feuer | ist eine Verbrennung mit sichtbarer Flamme
Rost | ist verwittertes Eisen
Plastik | ist ein künstlicher Stoff aus Erdöl
Glas | ist ein durchsichtiger Stoff aus geschmolzenem Sand
Papier | ist ein dünnes Material aus Pflanzenfasern
""",
    "numbers": """
Primzahlen | sind Zahlen mit genau zwei Teilern
Brüche | sind Teile eines Ganzen
Dreiecke | sind Figuren mit genau drei Ecken
Quadrate | sind Vierecke mit gleich langen Seiten und rechten Winkeln
Kreise | sind runde Figuren mit einem Mittelpunkt
Der Durchschnitt | ist die Summe aller Werte geteilt durch ihre Anzahl | den Durchschnitt
Prozent | bedeutet ein Hundertstel vom Ganzen
Gleichungen | sind Aussagen mit einem Gleichheitszeichen
Die Addition | ist das Zusammenzählen von Zahlen
Die Subtraktion | ist das Abziehen einer Zahl
Die Multiplikation | ist das Malnehmen von Zahlen
Die Division | ist das Teilen einer Zahl
""",
    "society": """
Demokratie | ist eine Staatsform , in der das Volk wählt
Diktatur | ist eine Staatsform , in der einer allein herrscht
Monarchien | sind Staaten mit einem König oder Kaiser
Republiken | sind Staaten ohne König
Die Verfassung | ist das oberste Gesetz eines Staates
Gesetze | sind verbindliche Regeln für alle Bürger
Das Parlament | ist die gewählte Vertretung des Volkes
Wahlen | sind Abstimmungen , bei denen Bürger ihre Vertreter bestimmen
Steuern | sind Abgaben , mit denen der Staat seine Aufgaben bezahlt
Die Polizei | ist die Behörde für Sicherheit und Ordnung
Gerichte | sind Behörden , in denen Richter urteilen
Die Menschenrechte | sind Rechte , die jedem Menschen zustehen
Die Europäische Union | ist ein Bündnis europäischer Staaten
Die Vereinten Nationen | sind ein Zusammenschluss nahezu aller Staaten
Geld | ist ein Mittel zum Bezahlen
Banken | sind Unternehmen , die Kredite vergeben
Inflation | ist ein allgemeiner Anstieg der Preise
Der Handel | ist der Austausch von Gütern | den Handel
Religionen | sind Glaubensgemeinschaften mit heiligen Schriften
Schulen | sind Einrichtungen , in denen Kinder lernen
Universitäten | sind Hochschulen für Forschung und Lehre
Bibliotheken | sind Orte , an denen man Bücher ausleihen kann
Museen | sind Einrichtungen , die Ausstellungen zeigen
Sprachen | sind Systeme aus Wörtern und Regeln
""",
    "technology": """
Computer | sind Maschinen , die Daten automatisch verarbeiten
Das Internet | ist ein weltweites Netz aus Computern
Programme | sind Folgen von Befehlen für Rechner
Roboter | sind Maschinen , die Aufgaben selbstständig ausführen
Künstliche Intelligenz | ist lernfähige Software
Telefone | sind Geräte zum Sprechen aus der Ferne
Kameras | sind Geräte zum Fotografieren
Autos | sind Fahrzeuge mit vier Rädern und Motor
Fahrräder | sind Fahrzeuge , die mit Pedalen angetrieben werden
Flugzeuge | sind Luftfahrzeuge mit Tragflächen
Schiffe | sind große Fahrzeuge für das Wasser
Brücken | sind Bauwerke , die Hindernisse überspannen
Motoren | sind Maschinen , die Bewegung erzeugen
Batterien | sind Speicher für elektrischen Strom
Mikroskope | sind Geräte , die kleine Dinge vergrößern
Fernrohre | sind Geräte , die ferne Dinge näher zeigen
Uhren | sind Geräte , die die Uhrzeit anzeigen
Thermometer | sind Geräte , die Temperatur messen
Kraftwerke | sind Anlagen , die Strom erzeugen
Windräder | sind Anlagen , die Windkraft in Strom umwandeln
""",
    "daily_life": """
Brot | ist ein Lebensmittel aus Mehl , Wasser und Hefe
Käse | ist ein Lebensmittel aus Milch
Kaffee | ist ein Getränk aus gerösteten Bohnen
Tee | ist ein Getränk aus getrockneten Blättern
Schokolade | ist eine Süßigkeit aus Kakao
Obst | sind essbare Früchte wie Äpfel und Birnen
Gemüse | sind essbare Pflanzenteile wie Karotten und Bohnen
Weihnachten | ist das Fest der Geburt Jesu
Ostern | ist das Fest der Auferstehung Jesu
Fußball | ist ein Ballspiel mit elf Spielern je Mannschaft
Schach | ist ein Brettspiel für zwei Personen
Die Olympischen Spiele | sind ein sportlicher Wettkampf der ganzen Welt
Häuser | sind Gebäude , in denen Menschen wohnen
Zeitungen | sind gedruckte Nachrichten
Wörterbücher | sind Nachschlagewerke für Wörter
Ärzte | sind Menschen , die Kranke behandeln
Lehrer | sind Menschen , die andere unterrichten
Bauern | sind Menschen , die Felder bestellen
""",
}


def facts() -> list[dict]:
    out = []
    for topic, table in BASICS.items():
        for line in table.strip().splitlines():
            subject, predicate, *after = [part.strip() for part in line.split("|")]
            verb = predicate.split()[0]
            first, *rest = subject.split()
            within = " ".join([first.lower() if first in ("Der", "Die", "Das") else first, *rest])
            about = after[0] if after else within
            asked = {"bedeutet": "Was bedeutet", "entsteht": "Wie entsteht"}.get(verb, f"Was {verb}")
            marked = f"{' '.join(subject.split()[:-1])} *{subject.split()[-1]}".strip()
            out.append({"topic": topic, "subject": within, "sentence": f"{marked} {predicate} .",
                        "questions": [f"{asked} {within} ?", f"Was weißt du über {about} ?",
                                      f"Erzähl mir etwas über {about} .",
                                      f"Kannst du mir {about} erklären ?"],
                        "answer": tokenize(subject)[-1]})
    return out


if __name__ == "__main__":
    write("basics", "Grundwissen", facts(), "written by hand")
    print(len(facts()), "facts")
