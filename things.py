"""The category "Dinge des Alltags": what everyday things are, in the singular, written by hand.

    .venv/bin/python things.py

Each line is ``thing | what it is``. No thing, and no subject of the basics, may be named in the
explanation of another thing: "Was ist ein Wolf ?" would find both sentences and could not tell
which one is meant.
"""

from __future__ import annotations

import basics
from knowledge import tokenize, write

THINGS = {
    "toys": """
ein Ball | ein rundes Spielzeug zum Werfen und Rollen
eine Puppe | ein Spielzeug , das wie ein kleiner Mensch aussieht
ein Teddybär | ein weiches Stofftier zum Kuscheln
ein Würfel | ein eckiger Spielstein mit Augen
ein Drachen | ein leichtes Fluggerät an einer langen Schnur
eine Schaukel | ein Sitz , auf dem man hin und her schwingt
eine Rutsche | eine schräge Bahn , auf der Kinder hinuntergleiten
ein Puzzle | ein Bild aus vielen Teilen zum Zusammensetzen
ein Luftballon | eine dünne Hülle aus Gummi voller Luft
ein Kreisel | ein Spielzeug , das sich schnell auf seiner Spitze dreht
eine Spielkarte | ein bedruckter Karton zum Spielen von Skat
ein Schlitten | ein Gefährt mit Kufen für den Winter
""",
    "pets_and_farm": """
ein Hund | ein treues Haustier , das bellt
eine Katze | ein Haustier , das miaut und schnurrt
ein Hamster | ein kleines Nagetier mit dicken Backentaschen
ein Kaninchen | ein kleines Säugetier mit langen Ohren
ein Pferd | ein großes Huftier , auf dem man reiten kann
ein Esel | ein graues Lasttier mit langen Ohren
eine Kuh | ein großes Nutztier , das uns Milch liefert
ein Schwein | ein rosa Nutztier mit einem Rüssel
ein Schaf | ein Nutztier , das Wolle liefert
eine Ziege | ein kletterndes Nutztier mit Hörnern und Bart
ein Huhn | ein Geflügel , das Eier legt
ein Hahn | ein Geflügel , das am frühen Morgen kräht
eine Ente | ein schwimmendes Geflügel , das quakt
eine Gans | ein großes Geflügel mit langem Hals , das schnattert
ein Papagei | ein bunter Tropenbewohner mit Federn , der Wörter nachahmt
""",
    "wild_animals": """
ein Wolf | ein wildes Raubtier , das im Rudel jagt
ein Fuchs | ein schlaues Raubtier mit rotem Fell
ein Bär | ein großes Raubtier , das Winterruhe hält
ein Löwe | ein afrikanisches Raubtier mit einer Mähne
ein Tiger | ein asiatisches Raubtier mit schwarzen Streifen
ein Elefant | ein riesiges Säugetier mit einem langen Rüssel
eine Giraffe | ein Säugetier mit einem sehr langen Hals
ein Zebra | ein Huftier mit schwarzen und weißen Streifen
ein Kamel | ein Wüstentier mit Höckern
ein Affe | ein geschicktes Säugetier , das gut klettert
ein Känguru | ein australisches Säugetier , das weit springt
ein Reh | ein scheues Säugetier mit braunem Fell
ein Igel | ein kleines Säugetier mit Stacheln
eine Maus | ein winziges Nagetier mit einem langen Schwanz
ein Eichhörnchen | ein Nagetier , das Nüsse versteckt
eine Fledermaus | ein fliegendes Säugetier , das nachts jagt
eine Eule | ein Jäger der Nacht mit Federn und großen Augen
ein Adler | ein großer Greif mit scharfen Krallen
ein Storch | ein Zugtier mit Federn und langen roten Beinen
ein Pinguin | ein Schwimmer mit Federn , der nicht fliegen kann
ein Frosch | ein hüpfendes Tier mit langen Hinterbeinen , das quakt
eine Schlange | ein langes Kriechtier ohne Beine
eine Schildkröte | ein langsames Kriechtier mit einem Panzer
ein Krokodil | ein großes Kriechtier mit vielen scharfen Zähnen
ein Hai | ein schneller Räuber der Meere mit scharfen Zähnen
ein Delfin | ein kluges Säugetier der Meere
ein Wal | ein riesiges Säugetier der Meere
eine Biene | ein Insekt , das Honig macht
eine Ameise | ein winziges Insekt , das in großen Staaten lebt
ein Schmetterling | ein Insekt mit bunten Flügeln
eine Spinne | ein Tier mit acht Beinen , das Netze webt
eine Schnecke | ein sehr langsames Weichtier
ein Wurm | ein langes weiches Tier , das unter dem Rasen lebt
""",
    "vehicles": """
ein Auto | ein Fahrzeug mit Lenkrad und vier Rädern
ein Bus | ein großes Fahrzeug für viele Fahrgäste
ein Lastwagen | ein großes Fahrzeug für schwere Waren
ein Fahrrad | ein Fahrzeug mit zwei Rädern und Pedalen
ein Motorrad | ein schnelles Fahrzeug mit zwei Rädern und Tank
ein Traktor | ein starkes Fahrzeug für die Landwirtschaft
ein Zug | eine Reihe von Waggons auf Schienen
eine Straßenbahn | ein Fahrzeug auf Schienen in der Stadt
eine Lokomotive | eine Zugmaschine auf Schienen
ein Flugzeug | ein Luftfahrzeug mit zwei Tragflächen
ein Hubschrauber | ein Luftfahrzeug , das senkrecht startet
eine Rakete | ein Flugkörper für den Weltraum
ein Boot | ein kleines Wasserfahrzeug
ein Schiff | ein großes Wasserfahrzeug
ein Rad | eine runde Scheibe , die sich um eine Achse dreht
ein Motor | ein Antrieb für Maschinen und Fahrzeuge
ein Roller | ein Fahrzeug mit Trittbrett und Lenker
""",
    "house": """
ein Haus | ein Gebäude , in dem Menschen wohnen
eine Wohnung | mehrere Räume , in denen man zusammen lebt
ein Zimmer | ein Raum in einem Gebäude
eine Küche | ein Raum zum Kochen
ein Bad | ein Raum zum Waschen und Duschen
ein Keller | ein Raum unter einem Gebäude
ein Dach | der obere Abschluss eines Gebäudes
eine Wand | die seitliche Begrenzung eines Raumes
ein Boden | die untere Fläche eines Raumes
eine Tür | eine Öffnung zum Hineingehen und Hinausgehen
ein Fenster | eine Öffnung mit Glasscheibe , durch die man hinaussieht
eine Treppe | eine Folge von Stufen nach oben
ein Aufzug | eine Kabine , die Personen nach oben bringt
ein Balkon | eine Plattform an der Außenseite eines Gebäudes
eine Garage | ein Raum zum Abstellen von Fahrzeugen
ein Garten | ein Stück Land zum Anbauen und Ernten
ein Zaun | eine Begrenzung um ein Grundstück
ein Schornstein | ein hoher Abzug für Rauch
eine Heizung | eine Anlage , die Räume erwärmt
ein Schloss | ein prächtiges Gebäude für Könige
""",
    "furniture": """
ein Stuhl | ein Möbelstück zum Sitzen für eine Person
ein Tisch | ein Möbelstück mit einer Platte und Beinen
ein Bett | ein Möbelstück zum Schlafen
ein Schrank | ein Möbelstück zum Aufbewahren von Kleidung
ein Sofa | ein weiches Möbelstück zum Sitzen für mehrere Personen
ein Regal | ein offenes Möbelstück für Bücher
eine Schublade | ein Kasten zum Herausziehen
eine Lampe | ein Gerät , das im Dunkeln leuchtet
ein Teppich | ein dicker Belag aus Stoff
ein Spiegel | eine glatte Fläche , in der man sich selbst sieht
ein Vorhang | ein Stück Stoff zum Verdunkeln
ein Kissen | eine weiche Unterlage für den Kopf
eine Decke | ein großes warmes Tuch zum Zudecken
eine Kerze | ein Stab aus Wachs mit einem Docht
eine Vase | ein Gefäß für Sträuße
""",
    "kitchen": """
ein Messer | ein Werkzeug mit einer Klinge zum Schneiden
eine Gabel | ein Besteck mit Zinken zum Aufspießen
ein Löffel | ein Besteck für flüssige Speisen
ein Teller | ein flaches Geschirr für Speisen
eine Tasse | ein Trinkgefäß mit einem Henkel
ein Trinkglas | ein durchsichtiges Gefäß für Getränke
eine Schüssel | ein tiefes rundes Geschirr
ein Topf | ein hohes Gefäß zum Kochen
eine Pfanne | ein flaches Gefäß zum Braten
ein Herd | ein Küchengerät zum Kochen
ein Backofen | ein Küchengerät zum Backen
ein Kühlschrank | ein Küchengerät , das Speisen kalt hält
eine Flasche | ein Behälter mit engem Hals für Getränke
eine Kanne | ein Gefäß zum Ausgießen von Getränken
ein Korb | ein geflochtener Behälter zum Tragen
ein Eimer | ein Behälter für Wasser mit einem Bügel
eine Dose | ein Behälter aus Blech mit Deckel
eine Serviette | ein Tuch zum Abwischen des Mundes
""",
    "food": """
ein Apfel | eine runde Frucht mit Kernen
eine Birne | eine süße Frucht mit schmalem oberem Ende
eine Banane | eine gelbe krumme Frucht
eine Orange | eine süße Zitrusfrucht
eine Zitrone | eine sehr saure gelbe Zitrusfrucht
eine Kirsche | eine kleine rote Frucht mit einem harten Kern
eine Erdbeere | eine weiche rote Frucht aus dem Beet
eine Traube | eine kleine Frucht , aus der man Wein macht
eine Tomate | ein rotes saftiges Fruchtgemüse
eine Gurke | ein langes grünes Fruchtgemüse
eine Karotte | ein oranges Wurzelgemüse
eine Kartoffel | eine essbare Knolle vom Acker
eine Zwiebel | ein scharfes Gewächs , das zum Weinen bringt
eine Nuss | ein essbarer Kern in einer harten Schale
ein Ei | ein Lebensmittel mit Dotter und Schale
eine Suppe | eine flüssige warme Speise
ein Salat | eine kalte Speise aus rohen Blättern
eine Nudel | ein Lebensmittel aus gekochtem Teig
eine Pizza | eine flache italienische Speise mit Belag
eine Wurst | ein Lebensmittel aus gewürztem Fleisch
ein Kuchen | ein süßes Gebäck mit Zucker
ein Keks | ein kleines hartes Gebäck
ein Brötchen | ein kleines rundes Gebäck zum Frühstück
""",
    "clothes": """
eine Hose | ein Kleidungsstück für beide Beine
ein Hemd | ein Kleidungsstück mit Kragen und Knöpfen
ein Pullover | ein warmes gestricktes Kleidungsstück
ein Kleid | ein langes einteiliges Kleidungsstück
ein Rock | ein Kleidungsstück , das von der Hüfte herabfällt
eine Jacke | ein kurzes Kleidungsstück für draußen
ein Mantel | ein langes warmes Kleidungsstück für draußen
ein Hut | eine Kopfbedeckung mit Krempe
eine Mütze | eine weiche Kopfbedeckung
ein Schal | ein langes Tuch für den Hals
ein Handschuh | ein Kleidungsstück für die Finger
ein Schuh | eine feste Fußbekleidung
ein Stiefel | eine hohe Fußbekleidung
eine Socke | eine weiche gestrickte Fußbekleidung
ein Gürtel | ein Band aus Leder um die Hüfte
ein Knopf | ein kleiner Verschluss an Kleidung
eine Brille | eine Sehhilfe aus zwei Gläsern
ein Ring | ein Schmuckstück für den Finger
eine Kette | ein Schmuckstück für den Hals
""",
    "tools": """
ein Hammer | ein Werkzeug zum Einschlagen von Nägeln
eine Säge | ein Werkzeug mit Zähnen zum Zerteilen von Holz
eine Zange | ein Werkzeug zum Greifen und Festhalten
eine Schere | ein Werkzeug mit zwei Klingen zum Schneiden
ein Bohrer | ein Werkzeug , das Löcher macht
eine Axt | ein Werkzeug zum Fällen und Spalten
eine Schaufel | ein Werkzeug zum Graben
ein Nagel | ein spitzer Metallstift , der Bretter verbindet
eine Schraube | ein Metallstift mit Gewinde
eine Leiter | ein Gerät mit Sprossen zum Hinaufsteigen
ein Seil | eine dicke feste Schnur
ein Besen | ein Gerät zum Kehren
eine Bürste | ein Gerät mit Borsten zum Reinigen
eine Nadel | ein dünner spitzer Stift zum Nähen
ein Schlüssel | ein Gegenstand zum Aufsperren
ein Magnet | ein Körper , der Eisen anzieht
eine Waage | ein Gerät , das Gewicht misst
ein Pinsel | ein Stiel mit Haaren zum Malen
""",
    "devices": """
eine Uhr | ein Gerät , das die Zeit anzeigt
ein Telefon | ein Gerät für Gespräche über weite Entfernungen
ein Handy | ein tragbares Gerät zum Anrufen und Schreiben
ein Fernseher | ein Gerät , das Filme und Sendungen zeigt
ein Radio | ein Gerät , das Sendungen hörbar macht
eine Kamera | ein Gerät , das Fotos aufnimmt
eine Waschmaschine | ein Gerät , das Wäsche reinigt
ein Staubsauger | ein Gerät , das Schmutz einsaugt
eine Batterie | ein Speicher für Strom
ein Mikroskop | ein Gerät , das winzige Dinge vergrößert
ein Fernrohr | ein Gerät , das ferne Dinge näher zeigt
ein Kompass | ein Gerät , das nach Norden zeigt
ein Drucker | ein Gerät , das Texte und Bilder druckt
""",
    "school_things": """
ein Buch | eine Sammlung bedruckter Seiten mit Einband
ein Heft | ein dünner Block zum Schreiben
ein Bleistift | ein Schreibgerät mit einer Mine aus Graphit
ein Kugelschreiber | ein Schreibgerät mit Tinte
ein Lineal | ein gerader Stab zum Messen und Zeichnen
ein Radiergummi | ein Gegenstand zum Entfernen von Strichen
eine Tafel | eine große Fläche zum Schreiben mit Kreide
ein Rucksack | eine Tragetasche für den Rücken
ein Koffer | ein Behälter für Kleidung auf Reisen
eine Landkarte | eine verkleinerte Darstellung einer Gegend
ein Globus | eine Kugel , die alle Kontinente zeigt
eine Zeitung | ein täglich gedrucktes Nachrichtenblatt
ein Brief | eine geschriebene Mitteilung in einem Umschlag
eine Briefmarke | ein kleines Klebebild als Porto
ein Kalender | eine Übersicht aller Tage und Monate
ein Wörterbuch | ein Nachschlagewerk für Wörter
""",
    "places_around": """
eine Schule | ein Ort , an dem Kinder lernen
ein Kindergarten | ein Ort , an dem kleine Kinder betreut werden
ein Krankenhaus | ein Gebäude , in dem Kranke behandelt werden
eine Apotheke | ein Geschäft für Arzneien
ein Supermarkt | ein großes Geschäft für Lebensmittel
eine Bäckerei | ein Geschäft für frisches Gebäck
ein Restaurant | ein Lokal , in dem man essen kann
ein Hotel | ein Gebäude , in dem Reisende übernachten
ein Bahnhof | ein Ort , an dem Reisende auf Schienen ankommen
ein Flughafen | ein Ort zum Starten und Landen
ein Hafen | ein Anlegeplatz am Wasser
eine Fabrik | ein Gebäude , in dem Waren hergestellt werden
ein Bauernhof | ein landwirtschaftlicher Betrieb mit Tieren
ein Museum | ein Gebäude , das Ausstellungen zeigt
ein Theater | ein Gebäude , in dem Schauspieler auftreten
ein Kino | ein Saal , in dem man Filme sieht
eine Bibliothek | ein Ort zum Ausleihen von Lesestoff
eine Kirche | ein Gebäude , in dem Christen beten
ein Turm | ein hohes schmales Bauwerk
eine Brücke | ein Bauwerk , das über ein Hindernis führt
eine Straße | ein befestigter Weg für Fahrzeuge
eine Ampel | ein Lichtzeichen , das den Verkehr regelt
ein Park | eine große Grünanlage in der Stadt
ein Spielplatz | ein Ort mit Geräten , an dem Kinder spielen
ein Zoo | ein Ort , an dem man Löwen und Affen sieht
""",
    "nature_things": """
ein Baum | ein großes Gewächs mit einem Stamm aus Holz
ein Strauch | ein Gewächs mit vielen Zweigen ohne Stamm
eine Blume | ein Gewächs mit bunten Blüten
eine Rose | ein duftendes Gewächs mit Dornen
ein Blatt | ein grüner flacher Teil einer Pflanze
eine Wurzel | der unterirdische Teil einer Pflanze
ein Pilz | ein Waldgewächs mit Kappe und Stiel
ein Wald | ein Gebiet mit vielen Bäumen
eine Wiese | ein Gebiet mit Gras und Kräutern
ein Berg | eine hohe Erhebung im Gelände
ein Hügel | eine kleine Erhebung im Gelände
ein Tal | eine Senke zwischen hohen Erhebungen
ein Fluss | ein großes fließendes Gewässer
ein Bach | ein kleines fließendes Gewässer
ein See | ein stehendes Gewässer im Binnenland
eine Insel | ein Stück Land mitten im Wasser
ein Strand | ein sandiges Ufer
eine Höhle | ein natürlicher Hohlraum im Gestein
ein Stein | ein hartes Stück Fels
eine Wolke | eine Ansammlung winziger Tropfen am Himmel
ein Blitz | eine helle elektrische Entladung am Himmel
""",
    "people_around": """
ein Arzt | ein Mensch , der Kranke heilt
ein Bäcker | ein Handwerker , der Teigwaren backt
ein Tischler | ein Handwerker , der Möbel baut
ein Schneider | ein Handwerker , der Kleidung näht
ein Friseur | ein Handwerker , der Haare schneidet
ein Koch | ein Mensch , der Speisen zubereitet
ein Bauer | ein Mensch , der Felder bestellt und Vieh hält
ein Polizist | ein Beamter , der für Sicherheit sorgt
ein Pilot | ein Mensch , der Luftfahrzeuge steuert
ein Freund | ein Mensch , den man gern hat
ein Nachbar | ein Mensch , der nebenan wohnt
eine Mutter | eine Frau , die ein Kind hat
ein Vater | ein Mann , der ein Kind hat
ein Bruder | ein Junge mit denselben Eltern
eine Schwester | ein Mädchen mit denselben Eltern
eine Familie | eine Gruppe aus Eltern und Kindern
""",
    "music_things": """
ein Klavier | ein Tasteninstrument mit weißen und schwarzen Tasten
eine Gitarre | ein Saiteninstrument zum Zupfen
eine Geige | ein Saiteninstrument , das man mit einem Bogen streicht
eine Trommel | ein Schlaginstrument mit gespanntem Fell
eine Flöte | ein schmales Blasinstrument mit Löchern
eine Trompete | ein lautes Blasinstrument aus Messing
eine Glocke | ein hohler Klangkörper aus Metall , der läutet
ein Lied | ein kurzes Musikstück zum Singen
""",
}


def facts() -> list[dict]:
    out = []
    for topic, table in THINGS.items():
        for line in table.strip().splitlines():
            thing, what = [part.strip() for part in line.split("|")]
            article, noun = thing.split()
            questions = [f"Was ist {thing} ?", f"Erklär mir , was {thing} ist .",
                         f"Kannst du mir erklären , was {thing} ist ?"]
            out.append({"topic": topic, "subject": thing, "answer": noun, "questions": questions,
                        "sentence": f"{article.capitalize()} *{noun} ist {what} ."})
    return out


def named_elsewhere() -> set[str]:
    """Things and subjects of the basics that stand in the explanation of another thing."""
    all_facts = facts()
    subjects = {f["answer"] for f in all_facts + basics.facts()}
    return {word for f in all_facts for word in tokenize(f["sentence"].replace("*", ""))
            if word in subjects and word != f["answer"]}


if __name__ == "__main__":
    write("things", "Dinge des Alltags", facts(), "written by hand")
    print(len(facts()), "facts, named elsewhere:", sorted(named_elsewhere()))
