# Plan: eine Spielwelt, in der ein Brain Folgen lernt

Stand 30.12.2026. Stufe 1 bis 3 sind gebaut und bestanden (Ergebnisse am Ende), Stufe 4 ist Entwurf.

## Frage

Kann ein Cadence-Brain aus eigenem Ausprobieren lernen, was passiert, und das auf Dinge übertragen, mit denen es diese
Handlung nie erlebt hat? Und kann es darüber mit Wörtern Auskunft geben, die es dabei gehört hat?

Lea kann das nicht: Sie findet Sätze wieder. Dieser Versuch bekommt darum ein eigenes, kleines Brain. Leas Leben bleibt
unberührt.

## Was es schon gibt

`vendor/cadence/benchmarks/playroom` ist die Spielwelt des Cadence-Projekts: ein Raum mit Dingen (Art, Farbe, Form, Größe,
Material), eine Bezugsperson, die zeigt, benennt, fragt und belohnt, dazu eine Nachschlagetabelle und ein einfacher Lerner
als Vergleich. Was fehlt: Das Brain kann dort nichts bewegen und keine Folgen erleben. Dinge, die es selbst bewegt, sind im
Fahrplan des Projekts erst Schritt 9 (#408). Wir nehmen Raum, Dinge und Sinne von dort und ergänzen nur Handlungen und Folgen.

Cadence hat kein eingebautes Lernen, wie sich die Umgebung verändert. Wir prüfen zuerst, ob die vorhandenen Teile reichen:
Die Vorhersage ist eine Antwort des Brains, und was wirklich geschah, ist die Lektion.

## Die Welt

| Handlung | Folge | entscheidend |
|---|---|---|
| schieben | rollt / rutscht | Form: rund oder nicht |
| fallen lassen | zerbricht / springt / bleibt liegen | Material: Glas, Gummi, anderes |
| ins Wasser legen | schwimmt / sinkt | Material: Holz und Gummi schwimmen, Glas und Metall sinken |

Farbe und Größe sind nie entscheidend; das muss das Brain selbst herausfinden. Die Regeln kennt nur die Welt, nicht das Brain.

Ein Moment: Das Brain sieht ein Ding und die gewählte Handlung, sagt die Folge voraus, erlebt die wirkliche Folge und lernt
aus dem Unterschied. Vorhergesagt wird immer, bevor die Folge zu sehen ist.

## Stufen

Jede Stufe hat eine Prüfung mit freien Antworten. Die nächste beginnt erst, wenn die vorige bestanden ist.

1. **Folgen vorhersagen, ohne Wörter.** Geprüft mit Dingen, die das Brain kennt, aber mit dieser Handlung nie erlebt hat
   (etwa: Glaskugel oft geschoben, nie fallen gelassen; andere Glasdinge fielen).
   Bestanden: mindestens 80 % auf solchen Paaren, bei 5 von 6 Brains.
2. **Wörter dazu.** Die Bezugsperson sagt beim Erleben kurze Sätze ("Ball rollt"). Geprüft: Das Brain hört nur
   "Glas fallen", sieht nichts und nennt die Folge, auch für nie gehörte Paare.
   Bestanden: mindestens 70 % auf nie gehörten Paaren, bei 5 von 6 Brains.
3. **Umlernen.** Eine Regel ändert sich (die Gläser sind jetzt aus Kunststoff). Gemessen: wie viele Erlebnisse es bis zur
   richtigen Vorhersage braucht und ob die übrigen Regeln erhalten bleiben (höchstens 5 Punkte Verlust).
4. **Selbst aussuchen.** Das Brain wählt Ding und Handlung selbst (`live`). Gemessen: ob es mit eigener Wahl schneller lernt
   als mit derselben Zahl zufälliger Erlebnisse.

Danach, falls 1 bis 3 bestehen: überlegen, wie Lea und dieses Brain zusammenkommen. Leas Sätze einfach vorzulesen zählt
nicht als Verstehen.

## Vergleiche

- **Nachschlagetabelle:** merkt sich jedes erlebte Paar. Sie muss bei neuen Paaren scheitern, sonst ist die Prüfung zu leicht.
- **Einfacher Lerner** (`arms.py`, ein Ausleser ohne Gleichgewicht): Ist er so gut wie das Brain, zeigt die Aufgabe nichts
  Besonderes an Cadence. Das wird so berichtet.
- **Vertauschte Folgen:** gleich viele Erlebnisse, aber die Folge gehört zu einem anderen Ding. Hier muss das Brain auf
  Raten fallen.

## Regeln

- Nur vorhandene Teile von Cadence, keine neue Option. Scheitert Stufe 1, erst Erfahrung und Einstellungen prüfen.
- Kein Hilfsprogramm nennt dem Brain, welche Eigenschaft zählt.
- Einstellen auf den Brains 100 und 101, Schlussprüfung einmal auf 0 bis 5. Alle Ergebnisse bleiben, auch schlechte.

## Bekanntes Risiko

Die Folge hängt von Handlung UND Eigenschaft ab. Genau dieses Verknüpfen gelang Cadence bisher schlecht: "the conjunction of
a question with the thing seen does not form" (Fahrplan #109, Schritt 4, #338). Stufe 1 kann also scheitern. Dann wissen wir
das nach kurzer Zeit und haben noch nichts Großes gebaut.

## Dauer (Schätzung, Rechenzeit mit Bau)

| Stufe | Dauer |
|---|---|
| 1 | etwa 20 bis 30 Minuten |
| 2 | etwa 30 Minuten |
| 3 | etwa 15 Minuten |
| 4 | etwa 30 Minuten |

Grundlage: Ein Moment im Playroom braucht rund 12 bis 15 ms, 3.000 Erlebnisse also unter einer Minute je Brain. Unsicher ist,
wie viele Erlebnisse nötig sind.

## Dateien

`playworld/world.py` (Dinge, Handlungen, Folgen), `playworld/brain.py`, `playworld/arms.py` (Vergleiche),
`playworld/run.py` (Stufen und Prüfungen), Ergebnisse in `playworld/results/`.

## Ergebnis Stufe 1 (30.12.2026)

`python playworld/run.py --founders 0 1 2 3 4 5 --out playworld/results/stage1.jsonl`, 6.000 Erlebnisse je Brain, 27 von 108
Paaren aus Ding und Handlung nie erlebt, je 4 Fragen dazu mit zufälliger Farbe und Größe. Mittel über 6 Brains in Prozent:

| | eigene Folgen je Handlung (Plan) | gemeinsame Folgen (schwer) |
|---|---|---|
| Brain | 99,1 (alle 6 über 80) | 91,5 (97, 96, 100, 89, 87, 80; 5 über 80, das sechste 79,6) |
| Nachschlagetabelle | 40,1 | 40,1 |
| einfacher Lerner (zählt nur zusammen) | 100 | 78,1 (3 über 80) |
| Netz mit Backpropagation, 128 verborgene Neuronen | 100 | 98,2 (alle 6) |
| Brain mit vertauschten Folgen | 43,0 | 41,5 |

- Der Plan war in einem Punkt zu leicht: Kommt jede Folge nur bei einer Handlung vor, genügt Zusammenzählen. Darum die schwere
  Fassung mit weg / bleibt / kaputt; sie kam vor der ersten Messung dazu. Die Grenze von 80 % liegt dort nur knapp über dem
  einfachen Lerner, der Abstand im Mittel ist 13 Punkte.
- Das Verknüpfen von Handlung und Eigenschaft gelingt hier. Das Netz mit Backpropagation ist genauer und rund 30-mal schneller;
  ein Vorteil von Cadence ist damit nicht gezeigt.
- Das Brain schwankt zwischen den Prüfungen (schwere Fassung im Mittel 87, 93, 94, 93, 97, 92). Gewertet ist die letzte.
- Einzige Einstellung: `learning_surprise=False`, gewählt auf den Brains 100 und 101. Sonst unverändertes Cadence.
- Jedes Erlebnis ist ein Moment für sich, das Gedächtnis des Brains wird nicht gefragt. Die Handlung bekommt es vorgegeben, und
  Form und Material sieht es als fertige Messwerte, nicht als Bild.

## Ergebnis Stufe 2 (30.12.2026)

`python playworld/run_words.py --founders 0 1 2 3 4 5 --out playworld/results/stage2.jsonl`, 3.000 Erlebnisse je Brain und in
den ersten 600 dazu je ein Ding und eine Handlung mit Namen. Gefragt wird nur mit Wörtern ("Kugel, Glas, fallen"), nach den 27
nie erlebten Paaren. Jedes Wort ist ein Zufallsmuster ohne Bedeutung. Mittel über 6 Brains in Prozent:

- **zusammen** (Plan): Beim Erleben hört das Brain die Wörter mit.
- **getrennt** (schwer): Dinge und Handlungen werden einzeln benannt, ohne Folge; Folgen erlebt es stumm. Kein Wort war je
  zusammen mit einer Folge zu hören, auch nicht das Wort einer Handlung mit dem eines Dings.

| | zusammen, eigene Folgen | zusammen, gemeinsame | getrennt, eigene | getrennt, gemeinsame |
|---|---|---|---|---|
| Brain | 99,4 | 96,9 | 98,2 | **89,5** (82 bis 96) |
| ohne Aufzeichnungen (`bound=None`) | 100 | 95,1 | 13,6 | 43,2 |
| falsche Namen | 12,3 | 38,2 | 8,0 | 28,4 |
| zwei Netze, Aufbau von Hand vorgegeben | 98,8 | 85,8 | 98,8 | 85,8 |

- Bestanden: alle 6 Brains über 70 % in allen vier Fassungen.
- Die Fassung des Plans belegt keine Verbindung zum Gesehenen: Sie gelingt auch ohne Aufzeichnungen, als reine Wortregel.
  Erst "getrennt" zeigt den Weg vom Wort über das Gesehene zur Folge; ohne Aufzeichnungen bleibt dort Raten.
- Das leistet ein vorhandener Teil von Cadence (`bound`, records of bound moments): Das Wort bringt zurück, was mit ihm zu
  sehen war, und das Brain antwortet darauf. Die Verbindung Wort-Ding steckt in diesen Aufzeichnungen, nicht in den Synapsen.
- Die zwei Netze hatten gleich viele Erlebnisse; in Stufe 1 kam das Netz mit doppelt so vielen auf 98 %. Sie rechnen rund
  200-mal schneller. Ein Vorteil von Cadence ist damit nicht belegt.
- Grenzen: 15 Wörter, die eines Moments zugleich gehört, keine Sätze und keine Reihenfolge. Alle 36 Dinge wurden benannt.
  Die Folge ist eine Auswahl aus 3 oder 7 Antworten, kein gesprochenes Wort.

## Ergebnis Stufe 3 (30.12.2026)

`python playworld/run_change.py --founders 0 1 2 3 4 5 --out playworld/results/stage3.jsonl`. Ein Brain aus Stufe 2 mit 3.000
Erlebnissen lebt weiter, aber Glas springt beim Fallen jetzt hoch, statt zu zerbrechen. Fallen erlebt es nur 3 der 6 Glasdinge;
nach den anderen 3 wird nur gefragt. Bestanden heißt: mindestens 80 % zu fallendem Glas (alle 6 Dinge) und höchstens 5 Punkte
Verlust beim Übrigen, nach 1.600 Erlebnissen im Alltag, bei 5 von 6 Brains. Die 80 % kamen nach den Einstell-Läufen
und vor der Schlussprüfung dazu, der Plan nannte nur den Verlust.

**Alltag:** Das Leben geht weiter, etwa jedes 26. Erlebnis ist fallendes Glas. Mittel über 6 Brains in Prozent, gesehen:

| Erlebnisse nach dem Wechsel | 0 | 200 | 400 | 800 | 1.600 |
|---|---|---|---|---|---|
| eigene Folgen: erlebtes Glas | 0 | 28 | 54 | 99 | 100 |
| eigene Folgen: übriges Glas | 0 | 19 | 31 | 87 | 88 |
| eigene Folgen: alles andere | 99 | 97 | 98 | 99 | 99 |
| gemeinsame Folgen: erlebtes Glas | 0 | 13 | 27 | 83 | 100 |
| gemeinsame Folgen: übriges Glas | 0 | 9 | 9 | 73 | 91 |
| gemeinsame Folgen: alles andere | 98 | 96 | 98 | 97 | 98 |

- Bestanden: 5 von 6 Brains (eigene Folgen; das sechste 67 %) und 6 von 6 (gemeinsame). Größter Verlust 2,5 Punkte.
- 800 Erlebnisse sind rund 30 Mal fallendes Glas. Die alte Regel hält lange, dann kippt die Antwort.
- Nur mit Wörtern gefragt: übriges Glas 83 und 72 %, größter Verlust beim Übrigen 5,8 Punkte.
- Gleich lang weitergelebt ohne Wechsel: höchstens 1,5 Punkte Verlust, wenn es das Ding sieht.

**Nur noch fallendes Glas:** Nach 20 (eigene) bis 40 (gemeinsame Folgen) Erlebnissen ist die neue Regel da, aber das Übrige
fällt von 99 auf 75 und von 98 auf 45 %. **Zur Hälfte Glas, zur Hälfte Alltag:** nach 40 Erlebnissen gelernt, das Übrige fällt
zwischendurch auf 85 und 79 % und steht nach 320 bei 95 und 91 %; die Grenze von 5 Punkten ist auch dort verfehlt.

| Vergleich, Alltag nach 1.600 | bestanden, eigene | bestanden, gemeinsame |
|---|---|---|
| Brain | 5 von 6 | 6 von 6 |
| Netz mit Backpropagation (nicht eingestellt) | 6 von 6 | 3 von 6 |
| Nachschlagetabelle | 0 | 0 |

- Das Netz vergisst bei einseitigem Üben ebenso (88 und 46 %), lernt aber aus weniger Beispielen um.
- Umlernen ohne Schaden braucht hier also gemischte Erfahrung. Schnell und schadlos zugleich gelang nicht.
- Einstell-Läufe auf 100 und 101 in `stage3-settings.jsonl`: Lernen nur aus Fehlern (`learning_surprise` an) war schlechter;
  ein Lauf mit 512 verborgenen Neuronen lief in die Zeitgrenze und fehlt.

## Die Seite "Spielwelt"

`python server.py`, dann "Spielwelt" im Menü: üben, ausprobieren, nur mit Wörtern fragen. Das Brain ist das aus Stufe 2
(Fassung "getrennt", eigene Folgen je Handlung) und lebt in `life-playworld/` neben Lea weiter. Beim Üben kommen 27 Paare nie vor;
probiert man eines davon selbst aus, ist es erlebt und fällt aus der Prüfung. Fehlt in einer Frage ein Wort, fragt die Seite
(nicht das Brain) danach.
