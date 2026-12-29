"""The category "Gleiches anders gesagt": everyday sentences said with words of the same meaning.

    .venv/bin/python rewordings.py

A group is a line of words that mean the same, then sentences with a gap for them and the question
to each. Lea is told most sentences with every word of the group, so she can notice that these
words are used alike; nobody tells her so. The last two sentences of a group she is told with one
word only: asked with another one, they show whether she has noticed (``asked_otherwise``).
"""

from __future__ import annotations

from knowledge import tokenize, write

ALONE = 2  # sentences per group told with one of the words only

REWORDINGS = """
= ein Auto / ein Wagen / ein Pkw
{} steht nachts in der *Garage | Wo steht {} nachts ?
{} parkt am *Straßenrand | Wo parkt {} ?
{} braucht regelmäßig *Benzin | Was braucht {} regelmäßig ?
{} muss zum *Mechaniker | Zu wem muss {} ?
{} hat vorne eine *Windschutzscheibe | Was hat {} vorne ?
{} fährt schnell auf der *Autobahn | Wo fährt {} schnell ?
{} verliert im Winter die *Haftung | Was verliert {} im Winter ?
{} hat hinten einen *Kofferraum | Was hat {} hinten ?

= Kartoffeln / Erdäpfel
{} wachsen unter dem *Ackerboden | Wo wachsen {} ?
{} kocht man in *Salzwasser | Worin kocht man {} ?
{} enthalten viel *Stärke | Was enthalten {} ?
{} schält man mit dem *Schälmesser | Womit schält man {} ?
{} lagert man im kühlen *Vorratsraum | Wo lagert man {} ?
{} kamen einst aus den *Anden | Woher kamen {} einst ?
{} werden im Herbst maschinell *geerntet | Was passiert mit {} im Herbst ?
{} verarbeitet man gern zu *Püree | Wozu verarbeitet man {} gern ?

= Tomaten / Paradeiser
{} reifen am liebsten in der *Sonne | Wo reifen {} am liebsten ?
{} passen gut zu *Mozzarella | Wozu passen {} gut ?
{} werden beim Reifen *rot | Wie werden {} beim Reifen ?
{} schneidet man in dünne *Scheiben | Worin schneidet man {} ?
{} züchtet man oft im *Gewächshaus | Wo züchtet man {} oft ?
{} würzt man gern mit *Basilikum | Womit würzt man {} gern ?
{} püriert man für *Ketchup | Wofür püriert man {} ?
{} stützt man mit einem *Holzstab | Womit stützt man {} ?

= ein Brötchen / eine Semmel / ein Weckerl
{} kommt frisch vom *Bäcker | Woher kommt {} frisch ?
{} schmeckt gut mit *Marmelade | Womit schmeckt {} gut ?
{} liegt morgens im *Brotkorb | Wo liegt {} morgens ?
{} hat außen eine knusprige *Kruste | Was hat {} außen ?
{} bestreicht man mit *Butter | Womit bestreicht man {} ?
{} besteht meist aus *Weizenmehl | Woraus besteht {} meist ?
{} belegt man mit *Schinken | Womit belegt man {} ?
{} wird nach zwei Tagen *trocken | Wie wird {} nach zwei Tagen ?

= ein Arzt / ein Doktor / ein Mediziner
{} untersucht seine *Patienten | Wen untersucht {} ?
{} arbeitet oft im *Spital | Wo arbeitet {} oft ?
{} verschreibt gegen Husten *Hustensaft | Was verschreibt {} gegen Husten ?
{} trägt im Dienst einen *Kittel | Was trägt {} im Dienst ?
{} horcht am Brustkorb mit dem *Stethoskop | Womit horcht {} am Brustkorb ?
{} lernt an der *Universität | Wo lernt {} ?
{} misst mit der Manschette den *Blutdruck | Was misst {} mit der Manschette ?
{} näht nach dem Unfall die *Wunde | Was näht {} nach dem Unfall ?

= ein Beruf / ein Job
{} bringt jeden Monat *Lohn | Was bringt {} jeden Monat ?
{} beginnt oft mit einer *Bewerbung | Womit beginnt {} oft ?
{} verlangt eine gute *Ausbildung | Was verlangt {} ?
{} kostet jeden Tag *Kraft | Was kostet {} jeden Tag ?
{} endet meist mit der *Pension | Womit endet {} meist ?
{} macht mit netten Kollegen *Spaß | Was macht {} mit netten Kollegen ?
{} steht in jedem *Lebenslauf | Wo steht {} ?
{} braucht manchmal eine *Uniform | Was braucht {} manchmal ?

= ein Fernseher / ein Fernsehgerät / ein TV-Gerät
{} hängt im *Wohnzimmer | Wo hängt {} ?
{} zeigt abends den *Krimi | Was zeigt {} abends ?
{} hat einen flachen *Bildschirm | Was hat {} ?
{} bedient man mit der *Fernbedienung | Womit bedient man {} ?
{} empfängt über die Antenne viele *Sender | Was empfängt {} über die Antenne ?
{} verbraucht nachts wenig *Strom | Was verbraucht {} nachts ?
{} steht auf einem niedrigen *Schränkchen | Worauf steht {} ?
{} bringt um acht die *Nachrichten | Was bringt {} um acht ?

= ein Handy / ein Smartphone / ein Mobiltelefon
{} passt in jede *Hosentasche | Wohin passt {} ?
{} lädt man über ein *Kabel | Worüber lädt man {} ?
{} empfängt unterwegs *Textnachrichten | Was empfängt {} unterwegs ?
{} schützt man mit einer *Hülle | Womit schützt man {} ?
{} braucht eine kleine *Chipkarte | Was braucht {} ?
{} macht auf Reisen schöne *Schnappschüsse | Was macht {} auf Reisen ?
{} klingelt laut im *Unterricht | Wo klingelt {} laut ?
{} sperrt man mit dem *Fingerabdruck | Womit sperrt man {} ?

= Samstag / Sonnabend
Am {} öffnet der *Wochenmarkt | Was öffnet am {} ?
Am {} beginnt das *Wochenende | Was beginnt am {} ?
Am {} mäht der Nachbar den *Rasen | Was mäht der Nachbar am {} ?
Am {} haben Schüler *frei | Was haben Schüler am {} ?
Am {} spielt der *Fußballverein | Wer spielt am {} ?
Am {} feiern viele eine *Hochzeit | Was feiern viele am {} ?
Am {} badet die Familie im *Freibad | Wo badet die Familie am {} ?
Am {} putzt der Vater die *Fenster | Was putzt der Vater am {} ?

= Jungen / Buben / Burschen
{} raufen gern auf dem *Schulhof | Wo raufen {} gern ?
{} tragen im Sommer kurze *Hosen | Was tragen {} im Sommer ?
{} klettern gern auf *Obstbäume | Worauf klettern {} gern ?
{} sammeln oft *Fußballbilder | Was sammeln {} oft ?
{} bekommen im Stimmbruch eine tiefe *Stimme | Was bekommen {} im Stimmbruch ?
{} bauen am Bach einen *Staudamm | Was bauen {} am Bach ?
{} schnitzen im Lager *Pfeile | Was schnitzen {} im Lager ?
{} werden einmal erwachsene *Männer | Was werden {} einmal ?

= essen / futtern / verspeisen
Hasen {} jeden Tag *Karotten | Was {} Hasen jeden Tag ?
Affen {} jeden Tag *Bananen | Was {} Affen jeden Tag ?
Mäuse {} heimlich *Speck | Was {} Mäuse heimlich ?
Kinder {} gern *Pudding | Was {} Kinder gern ?
Bären {} im Sommer *Beeren | Was {} Bären im Sommer ?
Gäste {} am Abend *Schnitzel | Was {} Gäste am Abend ?
Pandas {} fast nur *Bambus | Was {} Pandas fast nur ?
Eichhörnchen {} im Winter *Nüsse | Was {} Eichhörnchen im Winter ?

= wohnen / leben
Dachse {} in einem *Bau | Wo {} Dachse ?
Mönche {} im *Kloster | Wo {} Mönche ?
Störche {} auf dem *Schornstein | Wo {} Störche ?
Studenten {} im *Studentenheim | Wo {} Studenten ?
Inuit {} in der *Arktis | Wo {} Inuit ?
Nomaden {} in einem *Zelt | Wo {} Nomaden ?
Gorillas {} tief im *Regenwald | Wo {} Gorillas ?
Murmeltiere {} hoch in den *Alpen | Wo {} Murmeltiere ?

= sprechen / reden / plaudern
Freunde {} stundenlang über *Urlaub | Worüber {} Freunde stundenlang ?
Politiker {} im *Parlament | Wo {} Politiker ?
Nachbarn {} über den *Gartenzaun | Worüber {} Nachbarn ?
Reisende {} im *Zugabteil | Wo {} Reisende ?
Omas {} beim *Kaffeekränzchen | Wobei {} Omas ?
Fischer {} über den *Fang | Worüber {} Fischer ?
Kollegen {} in der *Mittagspause | Wann {} Kollegen ?
Papageien {} mit ihrem *Besitzer | Mit wem {} Papageien ?

= beginnen / starten
Rennen {} mit einem *Startschuss | Womit {} Rennen ?
Konzerte {} pünktlich am *Abend | Wann {} Konzerte pünktlich ?
Briefe {} mit einer *Anrede | Womit {} Briefe ?
Märchen {} mit es war *einmal | Womit {} Märchen ?
Schuljahre {} im *September | Wann {} Schuljahre ?
Mahlzeiten {} oft mit einer *Vorspeise | Womit {} Mahlzeiten oft ?
Baustellen {} mit dem *Aushub | Womit {} Baustellen ?
Wanderungen {} am *Parkplatz | Wo {} Wanderungen ?

= bekommen / kriegen / erhalten
Sieger {} am Ende einen *Pokal | Was {} Sieger am Ende ?
Geburtstagskinder {} viele *Geschenke | Was {} Geburtstagskinder ?
Schüler {} im Juli ein *Zeugnis | Was {} Schüler im Juli ?
Arbeiter {} am Monatsende *Gehalt | Was {} Arbeiter am Monatsende ?
Falschparker {} einen *Strafzettel | Was {} Falschparker ?
Babys {} mit sechs Monaten *Zähne | Was {} Babys mit sechs Monaten ?
Kellner {} von Gästen *Trinkgeld | Was {} Kellner von Gästen ?
Soldaten {} für Mut einen *Orden | Was {} Soldaten für Mut ?

= malen / zeichnen
Kinder {} mit bunten *Stiften | Womit {} Kinder ?
Künstler {} oft *Landschaften | Was {} Künstler oft ?
Architekten {} vor dem Bau *Pläne | Was {} Architekten vor dem Bau ?
Straßenkünstler {} mit *Kreide | Womit {} Straßenkünstler ?
Schüler {} im Unterricht *Porträts | Was {} Schüler im Unterricht ?
Grafiker {} für Firmen *Logos | Was {} Grafiker für Firmen ?
Tätowierer {} auf der *Haut | Worauf {} Tätowierer ?
Karikaturisten {} lustige *Gesichter | Was {} Karikaturisten ?

= schnell / rasch / flink
Gazellen laufen {} vor dem *Löwen davon | Vor wem laufen Gazellen {} davon ?
Eidechsen huschen {} über die *Mauer | Worüber huschen Eidechsen {} ?
Köche schneiden {} die *Zwiebeln | Was schneiden Köche {} ?
Wiesel verschwinden {} im *Gebüsch | Wo verschwinden Wiesel {} ?
Feuerwehrleute rutschen {} an der *Stange hinunter | Woran rutschen Feuerwehrleute {} hinunter ?
Kassierer tippen {} den *Betrag ein | Was tippen Kassierer {} ein ?
Schwalben fliegen {} über die *Felder | Worüber fliegen Schwalben {} ?
Boten bringen {} die *Pakete | Was bringen Boten {} ?

= klug / schlau / gescheit
Raben öffnen {} jede *Nuss | Was öffnen Raben {} ?
Füchse umgehen {} die *Falle | Was umgehen Füchse {} ?
Detektive lösen {} jeden *Fall | Was lösen Detektive {} ?
Schachspieler planen {} den nächsten *Zug | Was planen Schachspieler {} ?
Händler verhandeln {} über den *Preis | Worüber verhandeln Händler {} ?
Kraken öffnen {} ein *Schraubglas | Was öffnen Kraken {} ?
Diplomaten vermeiden {} einen *Streit | Was vermeiden Diplomaten {} ?
Sparer planen {} ihre *Ausgaben | Was planen Sparer {} ?
"""


def groups() -> list[tuple[list[str], list[tuple[str, str]]]]:
    out = []
    for block in REWORDINGS.split("\n= ")[1:]:
        words, *lines = [line for line in block.strip().splitlines() if line.strip()]
        out.append(([w.strip() for w in words.split("/")],
                    [tuple(part.strip() for part in line.split("|")) for line in lines]))
    return out


def told() -> list[tuple[str, str, bool]]:
    """Every sentence she is told, its question, and whether it is told with one word only."""
    out = []
    for words, lines in groups():
        for at, (sentence, question) in enumerate(lines):
            alone = at >= len(lines) - ALONE
            for word in ([words[at % len(words)]] if alone else words):
                out.append((begin(sentence.format(word)), question.format(word), alone))
    return out


def begin(sentence: str) -> str:
    return sentence[0].upper() + sentence[1:]


def asked_otherwise() -> list[tuple[str, list[str]]]:
    """Questions with a word of the same meaning that no sentence with this answer holds, and the
    sentence that answers them."""
    out = []
    for words, lines in groups():
        for at in range(len(lines) - ALONE, len(lines)):
            sentence, question = lines[at]
            word = words[at % len(words)]
            right = tokenize(begin(sentence.format(word)).replace("*", "") + " .")
            out += [(question.format(other), right) for other in words if other != word]
    return out


def facts() -> list[dict]:
    return [{"topic": "rewordings", "subject": sentence.replace("*", ""),
             "sentence": f"{sentence} .", "questions": [question],
             "answer": tokenize(sentence.split("*")[1])[0]} for sentence, question, _ in told()]


if __name__ == "__main__":
    write("rewordings", "Gleiches anders gesagt", facts(), "written by hand")
    print(len(facts()), "facts,", len(asked_otherwise()), "questions with another word")
