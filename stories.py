"""Short stories in which only the first sentence names who it is about.

    .venv/bin/python stories.py

Writes ``knowledge/stories.json`` and ``knowledge/stories.txt``. After the first sentence the stories
say "er" and "sie" and nowhere who that is, nor which names are a man's: Lea is to find it from the
sentences before and from many stories. Every scene is told ``TOLD`` times, of other people and with
the next word of each ``{a/b/c}``. P and Q are the names, E and F their "Er" or "Sie", and a line is a
sentence with its answer marked and a question about it.
"""

from __future__ import annotations

import re

from knowledge import tokenize, write

TOLD = 3
BEFORE = 5  # sentences before one that a story keeps in mind, as Lea does
# few names, for she must hear each in about ten stories to know who is a "sie"
MEN = "Emil Egon Jakob Tobias Fabian Moritz".split()
WOMEN = "Nina Petra Sabine Laura Klara Hanna".split()
FAMILIES = """Berghofer Lindner Aigner Brandl Eder Fellner Gruber Haider Hofstätter Kainz Kofler
Lackner Leitner Mayrhofer Moosbrugger Neubauer Oberhuber Pichler Plank Rainer Reiter Riegler
Schachner Schober Schwaiger Stadler Steindl Strasser Thaler Unger Wimmer Winkler Zauner Zeller
Auinger Bichler Danner Ebner Feichtinger Gasser Hechenberger Hinterleitner Jungwirth Kirchner
Langthaler Mitterer Niederwieser Ortner Pointner Raab Sailer Tanzer Vogler Weidinger Wieser
Zehetner Achleitner Buchinger Dorfer Eisl Fuchsberger Gschwandtner""".split()

ONE = """
P geht am Samstag auf den *{Flohmarkt/Bauernmarkt/Christkindlmarkt} | Wohin geht P am Samstag ?
E kauft dort eine alte *{Lampe/Vase/Truhe} | Was kauft P dort ?
E bezahlt dafür zwanzig *{Euro/Kronen/Dollar} | Wie bezahlt P dafür ?
Zu Hause stellt E das Stück in den *{Flur/Keller/Wintergarten} | Wohin stellt P das Stück ?

P fährt im Sommer ans *{Meer/Ufer/Kap} | Wohin fährt P im Sommer ?
E baut am Strand eine *{Sandburg/Hütte/Mauer} | Was baut P am Strand ?
E findet im Sand eine *{Muschel/Münze/Flaschenpost} | Was findet P im Sand ?
Am Abend isst E gegrillten *{Fisch/Mais/Tintenfisch} | Was isst P am Abend ?

P steht heute sehr *{früh/spät/ungern} auf | Wann steht P heute auf ?
E frühstückt ein Brötchen mit *{Marmelade/Honig/Schinken} | Womit frühstückt P ein Brötchen ?
E trinkt dazu einen Becher *{Milch/Orangensaft/Apfelsaft} | Was trinkt P dazu ?
Danach läuft E schnell zum *{Bus/Zug/Büro} | Wohin läuft P danach schnell ?

P hat einen kleinen *{Dackel/Pudel/Terrier} | Welchen Hund hat P ?
E nennt ihn *{Bello/Waldi/Struppi} | Wie nennt P ihn ?
E wirft ihm im Garten einen *{Tennisball/Stock/Kauknochen} zu | Was wirft P ihm zu ?
Nachts lässt E ihn im *{Körbchen/Vorzimmer/Schuppen} schlafen | Wo lässt P ihn schlafen ?

P backt für das Fest einen *{Apfelkuchen/Marmorkuchen/Käsekuchen} | Was backt P für das Fest ?
E rührt den Teig mit einem *{Holzlöffel/Schneebesen/Mixer} | Womit rührt P den Teig ?
E streut oben *{Mandeln/Puderzucker/Streusel} darauf | Was streut P darauf ?
Leider vergisst E das *{Salz/Backpulver/Mehl} | Was vergisst P leider ?

P lernt seit Mai *{Klavier/Trompete/Cello} | Was lernt P seit Mai ?
E übt jeden Tag eine *{Stunde/Viertelstunde/Weile} | Wie lange übt P jeden Tag ?
E spielt am liebsten *{Walzer/Märsche/Volkslieder} | Was spielt P am liebsten ?
Im Herbst tritt E im *{Festsaal/Gemeindehaus/Theater} auf | Wo tritt P im Herbst auf ?

P zieht in eine neue *{Wohnung/Villa/Dachkammer} | Wohin zieht P ?
E streicht die Wände *{gelb/hellblau/grün} | Wie streicht P die Wände ?
E schraubt ein großes *{Regal/Hochbett/Büffet} zusammen | Was schraubt P zusammen ?
Zuletzt hängt E einen *{Spiegel/Kalender/Wandteppich} auf | Was hängt P zuletzt auf ?

P wandert am Sonntag auf eine *{Alm/Anhöhe/Burg} | Wohin wandert P am Sonntag ?
E trägt einen schweren *{Rucksack/Korb/Mantel} | Was trägt P ?
E begegnet unterwegs einem *{Hirsch/Förster/Dachs} | Wem begegnet P unterwegs ?
Oben bestellt E eine heiße *{Suppe/Brühe/Milch} | Was bestellt P oben ?

P arbeitet in einer *{Bäckerei/Gärtnerei/Tischlerei} | Wo arbeitet P ?
E beginnt dort schon um *{vier/sechs/sieben} | Wann beginnt P dort ?
E trägt bei der Arbeit eine *{Schürze/Haube/Schutzbrille} | Was trägt P bei der Arbeit ?
Mittags macht E eine kurze *{Pause/Besorgung/Runde} | Was macht P mittags ?

P sucht seit gestern den *{Schlüssel/Ausweis/Geldbeutel} | Was sucht P seit gestern ?
E schaut zuerst unter dem *{Sofa/Teppich/Schreibtisch} nach | Wo schaut P zuerst nach ?
E fragt sogar den *{Nachbarn/Briefträger/Hausmeister} | Wen fragt P sogar ?
Endlich entdeckt E das Ding in der *{Jackentasche/Brotdose/Waschmaschine} | Wo entdeckt P das Ding ?

P liegt mit *{Schnupfen/Husten/Halsweh} im Bett | Womit liegt P im Bett ?
E schluckt einen bitteren *{Saft/Tropfen/Sirup} | Was schluckt P ?
E liest dabei einen langen *{Krimi/Roman/Reisebericht} | Was liest P dabei ?
Erst am *{Mittwoch/Freitag/Dienstag} steht E wieder auf | Wann steht P wieder auf ?

P pflanzt im Frühling *{Tomaten/Gurken/Bohnen} | Was pflanzt P im Frühling ?
E gießt die Beete mit *{Regenwasser/Brunnenwasser/Teichwasser} | Womit gießt P die Beete ?
E verjagt eine freche *{Amsel/Krähe/Schnecke} | Wen verjagt P ?
Im Juli verschenkt E die halbe *{Ernte/Kiste/Schüssel} | Was verschenkt P im Juli ?

P reist mit dem *{Nachtzug/Reisebus/Schiff} nach Norden | Womit reist P nach Norden ?
E schläft unterwegs auf einer harten *{Bank/Pritsche/Matratze} | Worauf schläft P unterwegs ?
E verliert beim Umsteigen den *{Regenschirm/Hut/Handschuh} | Was verliert P beim Umsteigen ?
Am Ziel wartet eine *{Tante/Cousine/Freundin} auf P | Wer wartet am Ziel auf P ?

P repariert ein altes *{Fahrrad/Moped/Radio} | Was repariert P ?
E braucht dafür eine kleine *{Zange/Schraube/Feile} | Was braucht P dafür ?
E schmiert alles mit *{Öl/Fett/Wachs} ein | Womit schmiert P alles ein ?
Nach drei *{Stunden/Tagen/Wochen} ist E endlich fertig | Wann ist P endlich fertig ?

P malt ein großes *{Bild/Plakat/Schild} | Was malt P ?
E nimmt dafür *{Kreide/Wasserfarben/Ölfarben} | Was nimmt P dafür ?
E mischt Rot mit *{Gelb/Weiß/Blau} | Womit mischt P Rot ?
Das Ergebnis schenkt E der *{Großmutter/Lehrerin/Schule} | Wem schenkt P das Ergebnis ?

P angelt am Morgen im *{Teich/Fluss/Stausee} | Wo angelt P am Morgen ?
E wartet dort auf einem *{Klappstuhl/Baumstamm/Steg} | Worauf wartet P dort ?
E fängt nur einen alten *{Stiefel/Schuh/Eimer} | Was fängt P nur ?
Trotzdem pfeift E ein fröhliches *{Lied/Liedchen/Stück} | Was pfeift P trotzdem ?

P räumt den *{Dachboden/Kleiderschrank/Speicher} auf | Was räumt P auf ?
E stößt dort auf eine verstaubte *{Kiste/Puppe/Uhr} | Worauf stößt P dort ?
E niest vor lauter Staub *{dreimal/fünfmal/zehnmal} | Wie oft niest P vor lauter Staub ?
Den Fund zeigt E stolz dem *{Bruder/Großvater/Onkel} | Wem zeigt P stolz den Fund ?

P schreibt der Schwester eine *{Postkarte/Nachricht/Einladung} | Was schreibt P der Schwester ?
E erzählt darin vom *{Urlaub/Umzug/Schulfest} | Wovon erzählt P darin ?
E klebt eine *{Briefmarke/Blume/Feder} darauf | Was klebt P darauf ?
Dann bringt E alles zur *{Post/Nachbarin/Haltestelle} | Wohin bringt P dann alles ?

P besucht am Nachmittag den *{Tierpark/Zirkus/Jahrmarkt} | Was besucht P am Nachmittag ?
E bestaunt dort einen riesigen *{Leoparden/Löwen/Strauß} | Wen bestaunt P dort ?
E nascht eine Tüte *{Popcorn/Lakritze/Mandeln} | Was nascht P ?
Müde fährt E mit der *{Straßenbahn/Seilbahn/Kutsche} heim | Womit fährt P müde heim ?

P strickt einen warmen *{Schal/Pullover/Pulswärmer} | Was strickt P ?
E benutzt dafür *{rote/graue/violette} Wolle | Welche Wolle benutzt P dafür ?
E sitzt dabei am *{Kamin/Fenster/Ofen} | Wo sitzt P dabei ?
Im *{Winter/Januar/Advent} ist E damit fertig | Wann ist P damit fertig ?

P gewinnt beim Turnier einen *{Pokal/Gutschein/Geschenkkorb} | Was gewinnt P beim Turnier ?
E springt vor Freude in die *{Luft/Höhe/Pfütze} | Wohin springt P vor Freude ?
E ruft gleich den *{Trainer/Vater/Freund} an | Wen ruft P gleich an ?
Am Abend feiert E mit *{Limonade/Torte/Feuerwerk} | Womit feiert P am Abend ?

P übernachtet im Wald in einem *{Zelt/Schlafsack/Wohnwagen} | Worin übernachtet P im Wald ?
E sammelt trockenes *{Holz/Laub/Reisig} | Was sammelt P ?
E hört in der Nacht eine *{Eule/Grille/Wildkatze} | Was hört P in der Nacht ?
Vor Schreck versteckt E sich unter der *{Decke/Plane/Fichte} | Wo versteckt P sich vor Schreck ?

P spart lange für eine *{Kamera/Gitarre/Nähmaschine} | Wofür spart P lange ?
E steckt jede Münze in ein *{Sparschwein/Einmachglas/Kästchen} | Wohin steckt P jede Münze ?
E zählt das Ersparte immer am *{Montag/Sonntag/Donnerstag} | Wann zählt P das Ersparte ?
Nach einem *{Jahr/Monat/Halbjahr} reicht es P | Wann reicht es P ?

P verpasst am Morgen die *{Straßenbahn/Fähre/Schnellbahn} | Was verpasst P am Morgen ?
E ärgert sich über den *{Wecker/Fahrplan/Stau} | Worüber ärgert P sich ?
E geht darum zu *{Fuß/zweit/dritt} weiter | Wie geht P darum weiter ?
Der *{Chef/Meister/Kapitän} wartet schon ungeduldig auf P | Wer wartet schon ungeduldig auf P ?
"""

TWO = """
P trifft Q im *{Kaffeehaus/Wirtshaus/Eissalon} | Wo trifft P Q ?
E bestellt einen heißen *{Kakao/Mokka/Punsch} | Was bestellt P ?
F bestellt eine kalte *{Limonade/Buttermilch/Schorle} | Was bestellt Q ?
E redet lange über die *{Arbeit/Politik/Ferien} | Worüber redet P lange ?
F redet lieber über das *{Fernsehen/Essen/Kino} | Worüber redet Q lieber ?

P spielt mit Q *{Mühle/Karten/Domino} | Was spielt P mit Q ?
E gewinnt die erste *{Runde/Partie/Hälfte} | Was gewinnt P ?
F gewinnt später das *{Endspiel/Rückspiel/Finale} | Was gewinnt Q später ?
E freut sich über einen *{Keks/Apfel/Aufkleber} | Worüber freut P sich ?
F freut sich über eine *{Medaille/Tafel/Urkunde} | Worüber freut Q sich ?

P kocht mit Q ein großes *{Abendessen/Mittagessen/Festmahl} | Was kocht P mit Q ?
E schneidet die *{Zwiebeln/Karotten/Paprika} | Was schneidet P ?
F schneidet das *{Fleisch/Weißbrot/Kraut} | Was schneidet Q ?
E wäscht danach die *{Teller/Töpfe/Pfannen} ab | Was wäscht P danach ab ?
F wäscht danach die *{Gläser/Gabeln/Schüsseln} ab | Was wäscht Q danach ab ?

P fährt mit Q in die *{Alpen/Steiermark/Wachau} | Wohin fährt P mit Q ?
E packt warme *{Socken/Handschuhe/Hosen} ein | Was packt P ein ?
F packt eine *{Landkarte/Taschenlampe/Thermoskanne} ein | Was packt Q ein ?
E schläft unten im *{Stockbett/Gästezimmer/Erdgeschoss} | Wo schläft P ?
F schläft oben auf dem *{Heuboden/Balkon/Dach} | Wo schläft Q ?

P hilft Q beim *{Umzug/Hausbau/Putzen} | Wobei hilft P Q ?
E trägt die schweren *{Kisten/Bretter/Matratzen} | Was trägt P ?
F trägt nur eine *{Lampe/Pflanze/Schachtel} | Was trägt Q nur ?
E verlangt dafür ein *{Abendbrot/Bier/Trinkgeld} | Was verlangt P dafür ?
F verlangt nach einer *{Pause/Leiter/Dusche} | Wonach verlangt Q ?

P schenkt Q zum Geburtstag ein *{Buch/Halstuch/Armband} | Was schenkt P Q zum Geburtstag ?
F bedankt sich mit einem *{Lächeln/Handschlag/Kuchen} | Womit bedankt Q sich ?
E singt ein *{Ständchen/Volkslied/Duett} | Was singt P ?
F singt die zweite *{Strophe/Stimme/Zeile} | Was singt Q ?

P sitzt im Zug neben *Q | Neben wem sitzt P im Zug ?
E liest eine dicke *{Zeitung/Zeitschrift/Broschüre} | Was liest P ?
F liest ein dünnes *{Heft/Büchlein/Merkblatt} | Was liest Q ?
E steigt schon in *{Wels/Villach/Bregenz} aus | Wo steigt P aus ?
F steigt erst in *{Bludenz/Kufstein/Leoben} aus | Wo steigt Q aus ?

P streitet mit Q über den *{Zaun/Lärm/Parkplatz} | Worüber streitet P mit Q ?
E schimpft wie ein *{Rohrspatz/Kutscher/Seemann} | Wie schimpft P ?
F schweigt wie ein *{Grab/Stein/Fisch} | Wie schweigt Q ?
E bringt am Abend *{Tulpen/Pralinen/Wein} vorbei | Was bringt P am Abend vorbei ?
F bringt am Morgen *{Semmeln/Eier/Krapfen} vorbei | Was bringt Q am Morgen vorbei ?

P geht mit Q in den *{Zoo/Prater/Streichelzoo} | Wohin geht P mit Q ?
E füttert die *{Ziegen/Affen/Enten} | Wen füttert P ?
F füttert einen *{Esel/Papagei/Seehund} | Wen füttert Q ?
E fotografiert die *{Giraffe/Schlange/Robbe} | Was fotografiert P ?
F fotografiert den *{Bären/Pinguin/Tiger} | Was fotografiert Q ?

P arbeitet mit Q im *{Krankenhaus/Gasthof/Kindergarten} | Wo arbeitet P mit Q ?
E kommt jeden Tag mit dem *{Rad/Motorrad/Roller} | Womit kommt P jeden Tag ?
F kommt jeden Tag mit der *{Bahn/U-Bahn/Fähre} | Womit kommt Q jeden Tag ?
E geht um *{fünf/drei/zwölf} heim | Wann geht P heim ?
F geht um *{acht/neun/zehn} heim | Wann geht Q heim ?

P tanzt mit Q einen *{Tango/Foxtrott/Csárdás} | Was tanzt P mit Q ?
E trägt einen schwarzen *{Gürtel/Umhang/Frack} | Was trägt P ?
F trägt eine goldene *{Kette/Brosche/Maske} | Was trägt Q ?
E stolpert über den *{Teppich/Koffer/Kellner} | Worüber stolpert P ?
F stolpert über die *{Stufe/Schwelle/Katze} | Worüber stolpert Q ?

P sucht mit Q im Wald *{Schwammerl/Heidelbeeren/Kastanien} | Was sucht P mit Q im Wald ?
E findet einen *{Steinpilz/Tannenzapfen/Pfifferling} | Was findet P ?
F findet ein *{Schneckenhaus/Vogelnest/Hufeisen} | Was findet Q ?
E ruft laut nach *{Hilfe/Wasser/Verstärkung} | Wonach ruft P laut ?
F ruft leise nach dem *{Hund/Weg/Echo} | Wonach ruft Q leise ?

P baut mit Q ein *{Baumhaus/Floß/Gartenhaus} | Was baut P mit Q ?
E holt die *{Säge/Bohrmaschine/Axt} | Was holt P ?
F holt den *{Hammer/Hobel/Werkzeugkasten} | Was holt Q ?
E verletzt sich am *{Daumen/Ellbogen/Knie} | Wo verletzt P sich ?
F klebt sofort ein *{Pflaster/Verbandstuch/Tuch} darauf | Was klebt Q sofort darauf ?

P lernt mit Q für die *{Prüfung/Fahrprüfung/Matura} | Wofür lernt P mit Q ?
E versteht nur die *{Einleitung/Überschrift/Tabelle} | Was versteht P nur ?
F versteht das ganze *{Kapitel/Thema/Beispiel} | Was versteht Q ?
E bekommt am Ende einen *{Dreier/Vierer/Trostpreis} | Was bekommt P am Ende ?
F bekommt am Ende eine *{Eins/Auszeichnung/Belohnung} | Was bekommt Q am Ende ?
"""


def scenes(text: str) -> list[list[tuple[str, str]]]:
    return [[tuple(part.strip() for part in line.split("|")) for line in block.splitlines()]
            for block in text.strip().split("\n\n")]


def stories() -> list[list[tuple[str, str]]]:
    """Every story as its sentences, the answer marked, each with its question."""
    out, families = [], iter([f for _ in range(9) for f in FAMILIES])
    turn = [iter(names * 99) for names in (MEN, WOMEN)]
    for told in range(TOLD):
        for i, scene in enumerate([*scenes(ONE), *scenes(TWO)]):
            first = (i + told) % 2  # men and women in turn
            both = (first, 1 - first)[:1 + any("*Q" in s or "Q" in s.split() for s, _ in scene)]
            pair = [{"name": f"{next(turn[w])} {next(families)}", "said": "Sie" if w else "Er"}
                    for w in both]
            who = {k: p[x] for p, keys in zip(pair, ("PE", "QF"), strict=False)
                   for k, x in zip(keys, ("name", "said"), strict=True)}
            out.append([(fill(s, told, who, True), fill(q, told, who, False)) for s, q in scene])
    return out


def fill(text: str, told: int, who: dict[str, str], begins: bool) -> str:
    text = re.sub(r"\{([^}]*)\}", lambda m: m[1].split("/")[told], text)
    words = [who.get(w.removeprefix("*"), w.removeprefix("*")) for w in text.split()]
    for i, word in enumerate(text.split()):
        if word.startswith("*"):
            *front, last = words[i].split()
            words[i] = " ".join([*front, "*" + last])
        elif word in ("E", "F") and (i or not begins):
            words[i] = words[i].lower()
    return " ".join(words)


def facts() -> list[dict]:
    out = []
    for number, story in enumerate(stories(), 1):
        for i, (sentence, question) in enumerate(story):
            before = [s.replace("*", "") + " ." for s, _ in story[max(0, i - BEFORE):i]]
            out.append({"topic": f"stories, sentence {i + 1}", "subject": f"story {number}",
                        "sentence": f"{sentence} .", "questions": [question], "before": before,
                        "answer": tokenize(sentence.split("*")[1])[0]})
    return out


if __name__ == "__main__":
    write("stories", "Kurze Geschichten", facts(), "written by hand")
    print(len(stories()), "stories,", len(facts()), "sentences")
