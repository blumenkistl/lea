# Plan: ein gemeinsames Brain für Sätze und Erlebtes

Stand 31.12.2026. Schritt 1 (die Option im Fork) ist gebaut, Schritt 2 im zweiten Anlauf bestanden (3 von 4 Brains). Schritt 3
und 4 sind Entwurf.

## Frage

Kann ein einziges Cadence-Brain Sätze lernen wie Lea und Folgen erleben wie das Brain der Spielwelt, ohne dass eins das andere
stört? Und antwortet es auf eine Frage, zu der es keinen Satz kennt, aus dem, was es erlebt hat?

Zwei Brains, zwischen denen das Programm wählt, zählen nicht: Dann entschiede ein Hilfsprogramm, wer antwortet.

## Vorversuche

| Geprüft | Ergebnis |
|---|---|
| Leas Einstellungen mit Augen und Handlung als weiteren Sinnen | lässt sich bauen, 6.260 Neuronen (Lea: 5.925) |
| dazu die Aufzeichnungen der Spielwelt (`bound`), wie Cadence sie heute erlaubt | lässt sich bauen, aber Lea findet 0 von 8 Sätzen (sonst 8 von 8) |
| dasselbe, die Verschlüsselung nur für die Aufzeichnungen (Wegwerfkopie von Cadence) | 8 von 8 Sätzen; 36 von 36 Mal bringen die Namen Form und Material zurück |

Der Grund: `bound` braucht eine Verschlüsselung (`code=`) des Eingangs, und dann hört auch Leas Satzgedächtnis nur noch diese.
Seine Kanäle für den Redewechsel und die eigene Stimme bedeuten dort etwas anderes. `cortex_reads="observation"` ließe den
Eingang, wie er ist, wird aber zusammen mit `message` abgelehnt.

Nicht geprüft: Lernen, Speichern und Laden, und ob beides nach längerem Üben nebeneinander besteht.

## Aufbau

- **Ein Brain, neu geboren.** Leas jetziges Leben kann nicht umziehen: `grow` und `graft` lehnen solche Brains ab.
- **Sinne:** `heard` (Leas Gehör, unverändert), `eyes` und `act` aus der Spielwelt. Die Wörter der Spielwelt sind gewöhnliche
  Wörter in Leas Gehör, keine eigenen Muster.
- **Sprechen:** Die Folge ist ein gesprochenes Wort ("zerbricht") über dieselben 8 mal 4 Motorplätze wie Leas Sätze.
- **Gedächtnis:** Sätze in den Langzeiteinträgen, Benanntes in `bound`. Beide lesen in dasselbe Gleichgewicht.
- **Änderung an Cadence:** eine zuschaltbare Erlaubnis im Fork, `cortex_reads="observation"` auch mit `message`. Kein neuer
  Mechanismus: Beide Gedächtnisse gibt es schon. Ohne sie bleibt jedes Brain, wie es war. Nötig sind Tests für unverändertes
  Verhalten, Speichern und Laden, und die Doku.

## Schritte

Jeder beginnt erst, wenn der vorige bestanden ist. Einstellen auf Brains 100 und 101, Schlussprüfung einmal auf 0 bis 3.

1. **Fork:** die Erlaubnis mit Tests. Erledigt.
2. **Nebeneinander:** kleine Satzmenge und 1.500 Erlebnisse, gemischt geübt. Bestanden, bei 3 von 4 Brains:
   - Fragen zu Sätzen höchstens 5 Punkte schlechter als ein Brain, das nur Sätze übt;
   - nie erlebte Paare, nur mit Wörtern gefragt: mindestens 70 %.
3. **In einer echten Frage:** "Was passiert, wenn eine Kugel aus Glas herunterfällt?" Gemessen wird, ob es aus Erlebtem
   antwortet, wenn kein Satz dazu da ist, und aus dem Satz, wenn einer da ist. Bestanden: beides mindestens 70 %, 3 von 4.
4. **Einbau:** neue Lea mit Augen, die Seite "Spielwelt" gehört dann ihr. Erst nach eigener Zustimmung, weil Lea dafür
   zurückgesetzt wird.

## Vergleiche

- Nur Sätze, nur Spielwelt: gleiches Brain, gleich viel Übung. Der Abstand zeigt die Störung.
- Nacheinander statt gemischt: nach Stufe 3 der Spielwelt zu erwarten, dass das Zweite das Erste verdrängt.
- Ohne `bound` und mit falschen Namen: Die Antworten aus Erlebtem müssen auf Raten fallen.
- Erlebnisse weggelassen: Antwortet es trotzdem richtig, kam die Antwort aus den Sätzen.

## Risiken

1. **Störung beim Sprechen.** Beide üben dieselben Verbindungen zu den Motoren. Leas Umformen verdarb früher schon Antworten.
2. **Das Satzgedächtnis drängt sich vor.** Fehlt ein passender Satz, findet es oft einen ähnlichen und antwortet daraus.
   Wahrscheinlichste Stelle zum Scheitern, darum ein eigener Schritt.
3. **Lange Fragen verwässern die Namen.** In der Spielwelt hörte das Brain genau drei Wörter auf einmal, Lea hört Wort für Wort.
4. **Tempo.** Ein gehörter Moment dauert hier rund 30 ms, im kleinen Brain 3 bis 10.

Scheitert Schritt 2 oder 3, bleiben es zwei Brains, und das wird so berichtet.

## Dauer (Schätzung)

Schritt 1 rund 30 Minuten. Schritt 2 mit Bau rund 60 Minuten, davon 20 bis 40 Rechenzeit; vorher misst ein kurzer Probelauf,
ob das stimmt. Schritt 3 ähnlich. Über 40 Minuten Rechenzeit läuft nichts ohne Rückfrage.

## Einstell-Läufe zu Schritt 2 (30.12.2026)

`playworld/run_joint.py`, Brains 100 und 101, 512 statt 1.024 Neuronen in der Mitte, Geografie. Sätze: Mittel aus gewohnter und
neuer Frageform (je Prüfung 30 Fakten, darum rund 8 Punkte Zufall). Rohdaten in `playworld/results/joint-settings.jsonl`.

| | Sätze: nur Sätze | Sätze: gemischt | nie Erlebtes, nur Wörter: gemischt |
|---|---|---|---|
| 234 Fragen, 1.200 Erlebnisse | 73 / 82 | 13 / 75 | 91 / 89 |
| 594 Fragen, 1.500 Erlebnisse | 78 / 85 | 75 / 65 | 87 / 74 |

- Erlebtes hält die Grenze von 70 %, ohne `bound` fällt es auf 7 und 4 %.
- Sätze: Brain 100 holt auf (3 Punkte Abstand), Brain 101 nicht (20 Punkte). Schritt 2 ist damit nicht bestanden.

**Größe und Lernen nur aus Fehlern**, 594 Fragen und 1.500 Erlebnisse, Brains 100 / 101, Sätze in Prozent:

| | letzte Prüfung | Mittel der letzten drei | nie Erlebtes, nur Wörter |
|---|---|---|---|
| 512, nur Sätze | 78 / 85 | 77 / 79 | |
| 512, gemischt, jedes Erlebnis | 75 / 65 | 64 / 59 | 87 / 74 |
| 512, gemischt, nur falsch Vorhergesagtes | 67 / 90 | 56 / 81 | 89 / 70 |
| 1.024, nur Sätze | 77 / 87 | 86 / 74 | |
| 1.024, gemischt, jedes Erlebnis | 65 / 70 | 78 / 57 | 78 / 76 |
| 1.024, gemischt, nur falsch Vorhergesagtes | 68 / 92 | 61 / 84 | 85 / 74 |

- Nur aus Fehlern zu lernen hilft im Mittel, die Größe nicht erkennbar. Kein Aufbau hält bei beiden Brains die 5 Punkte.
- Die Prüfungen springen stark (512, nur Fehler, Brain 100: 55, 82, 18, 67).
- **Versprecher sind knapp:** Ab Frage 300 war bei richtig erinnertem Wort in 100 von 101 Fällen in den gemischten Brains genau
  einer der 8 Wortteile falsch, sonst zwei. Nur mit Sätzen (1.024) kam das 4 Mal vor.

**Ein Lehrer, der auch Wackeliges übt** (`--sure`): Ein richtig erinnertes und richtig gesagtes Wort wird einmal nachgeübt, wenn in
einem der 8 Teile der beste Laut weniger als die Grenze vor dem zweiten liegt. 512, Erlebnisse nur aus Fehlern, Brains 100 / 101:

| Grenze | nur Sätze, Mittel der letzten drei | gemischt, Mittel der letzten drei | nie Erlebtes, nur Wörter |
|---|---|---|---|
| keine | 77 / 79 | 56 / 81 | 89 / 70 |
| 0,3 | 92 / 84 | 94 / 87 | 80 / 74 |
| 0,45 | 96 / 94 | 96 / 94 | 85 / 67 |

- Versprecher bei richtig erinnertem Wort nach Frage 300: keine mehr, in allen acht Brains.
- Festgelegt für die Schlussprüfung: Grenze 0,3, weil dort bei beiden Brains auch das Erlebte über 70 % liegt. Gewertet wird bei
  den Sätzen das Mittel der letzten drei Prüfungen, weil einzelne mit 30 Fakten zu stark schwanken.

## Schlussprüfung zu Schritt 2 (30.12.2026): nicht bestanden

`python playworld/run_joint.py --founders 0 1 2 3 --workers 8 --arms mixed sentences "no records" "wrong names" --out
playworld/results/joint.jsonl`, 512 Neuronen in der Mitte, 594 Fragen, 1.500 Erlebnisse, 300 Benennungen. Bestanden hieß: 3 von 4
gemischten Brains höchstens 5 Punkte hinter ihrem reinen Satz-Brain (Mittel der letzten drei Prüfungen) und mindestens 70 % auf
nie erlebten Paaren, nur mit Wörtern (letzte Prüfung, 54 Fragen).

| Brain | nur Sätze | gemischt | nie Erlebtes, gesehen | nur Wörter | |
|---|---|---|---|---|---|
| 0 | 92,8 | 93,3 | 89 | 66,7 | nein |
| 1 | 92,2 | 96,7 | 80 | 63,0 | nein |
| 2 | 93,3 | 88,9 | 85 | 77,8 | ja |
| 3 | 71,1 | 87,2 | 100 | 83,3 | ja |

- Die Sätze halten bei allen vier. Das Erlebte hält nur bei zweien; im Mittel 73 %.
- Nur Wörter ohne `bound`: 0 % bei allen; mit falschen Namen 4, 0, 4 und 15 %. Die Antworten kommen aus dem Erlebten.
- In Stufe 2 der Spielwelt hatte das Brain doppelt so viele Erlebnisse und Benennungen (3.000 und 600) und kam auf 98 %. Ob das
  der Grund ist, ist nicht geprüft.
- Ein erster Lauf mit 20 Brains zugleich brach ohne Ergebnis ab, weil der Speicher nicht reichte; "nacheinander" entfiel darum.
- Die Brains 0 bis 3 sind damit verbraucht; eine neue Schlussprüfung braucht andere.

## Mehr Erlebnisse und Benennungen (31.12.2026)

Gemischt, sonst wie in der Schlussprüfung, Einstell-Brains 100 / 101:

| Erlebnisse | Benennungen | Sätze, Mittel der letzten drei | nie Erlebtes, nur Wörter |
|---|---|---|---|
| 1.500 | 300 | 94 / 87 | 80 / 74 |
| 1.500 | 600 | 92 / 90 | 93 / 78 |
| 3.000 | 600 | 90 / 96 | 89 / 82 |
| nur Sätze | | 92 / 84 | |

- Beide Fassungen mit 600 Benennungen halten bei beiden Brains beide Grenzen. Zwischen ihnen ist auf zwei Brains nichts
  zu entscheiden; festgelegt für die nächste Schlussprüfung ist 3.000 und 600, wie in Stufe 2 der Spielwelt, auf den Brains 4 bis 7.

## Zweite Schlussprüfung zu Schritt 2 (31.12.2026): bestanden, 3 von 4

`python playworld/run_joint.py --founders 4 5 6 7 --workers 8 --arms mixed sentences --out
playworld/results/joint-second.jsonl`; 3.000 Erlebnisse, 600 Benennungen, Grenzen und Wertung wie in der ersten.

| Brain | nur Sätze | gemischt | Abstand | nie Erlebtes, gesehen | nur Wörter | |
|---|---|---|---|---|---|---|
| 4 | 88,9 | 88,3 | 0,6 | 91 | 88,9 | ja |
| 5 | 89,4 | 81,7 | 7,8 | 96 | 63,0 | nein |
| 6 | 90,6 | 87,2 | 3,3 | 96 | 92,6 | ja |
| 7 | 95,6 | 92,2 | 3,3 | 82 | 85,2 | ja |

- Das ist der zweite Anlauf: Der erste (Brains 0 bis 3, halb so viel Spielwelt) scheiterte mit 2 von 4.
- Alle vier liegen etwas hinter dem reinen Satz-Brain, im Mittel 3,8 Punkte. Brain 5 fiel in der letzten Prüfung bei beidem ab
  (Sätze 97, 87, 62; Wörter 85, 78, 63). Die Schwankungen sind also nicht ganz weg.
- Gemessen mit 512 Neuronen in der Mitte, nur Geografie und ohne Umformen. Leas volle Größe und ihr ganzes Wissen sind offen.
- Kontrollen ohne `bound` und mit falschen Namen liefen nur im ersten Anlauf.

## Schritt 3, Vorversuche (31.12.2026): Fragen gehen, aber nicht aus dem Erlebten

Ohne Sätze, 256 Neuronen in der Mitte, Einstell-Brains 100 / 101, Fragen Wort für Wort gehört. Skripte und Ausgaben in
`playworld/pilots/` (`step3`, `step3b`, `step3c`).

1. Nur erlebt und benannt: nie erlebte Paare nacheinander gesehen 81 / 93 %, als Frage 19 / 7 %. Ein einzelnes Wort bringt sein
   eigenes Merkmal immer richtig zurück (6 von 6 Formen und Materialien), aber bei 5 oder 6 von 6 auch ein fremdes: zu "Kugel"
   irgendein Material.
2. Hört es bei jedem zweiten Mal die Frage und erfährt die Folge: 100 / 100 % auf nie erlebten Paaren in der einen geübten
   Frageform, 22 / 7 % in einer neuen. Ohne Benennen ebenso 100 %.
3. Sechs Frageformen je Handlung, zwei weitere zur Prüfung; nach Porzellan und Kork wird beim Üben nie gefragt (1.600 Übungen,
   20 und 24 Prüffragen):

| | nie Erlebtes, bekannte Form | neue Form | Porzellan/Kork gesehen | Porzellan/Kork gefragt |
|---|---|---|---|---|
| erlebt, benannt, gefragt | 73 / 88 | 30 / 45 | 62 / 92 | 17 / 33 |
| erlebt, gefragt, nicht benannt | 87 / 75 | 30 / 15 | 79 / 96 | 8 / 0 |
| nur gefragt | 90 / 92 | 40 / 25 | 0 / 0 | 17 / 25 |

- Entscheidend ist die letzte Spalte: Was das Brain nur gesehen und benannt hat, beantwortet es als Frage kaum besser als ein
  Brain, das nie etwas erlebt hat. Die richtigen Antworten stammen aus geübten Fragen, nicht aus dem Erlebten.
- Der Probelauf mit Sätzen ist darum nicht gestartet. Ein bestandenes "nie Erlebtes" als Frage genügt künftig nicht; Material,
  nach dem nie gefragt wurde, gehört in die Prüfung.

## Schritt 3, strengeres Zurückholen (31.12.2026): besser, reicht nicht

`playworld/pilots/step3d_recall.py`, `step3e_match.py`, `step3f.py` (Ausgabe `step3f.txt`). Nur vorhandene Werte von `BoundRecords`
geändert, im Versuch, nicht im Fork: `MATCH` 0,15 -> 0,45, `HEADS` 8 -> 16, `MOST` 0,3 -> 0,7.

- Wörter bringen nun ihr eigenes Merkmal (12 von 12) und bei Brain 100 / 101 noch 0 / 3 von 12 Mal ein fremdes; "Was", "wenn", "aus",
  "eine", "passiert" bringen nichts mehr.
- Dazu eine zweite Erfahrung: Bei der Hälfte der Erlebnisse werden die Teile eines Dings und die Handlung nacheinander angesehen.

Brains 100 / 101 nach 1.600 Übungen, sonst wie im dritten Vorversuch (Vergleich: "nur gefragt" 17 / 25 in der letzten Spalte):

| | nie Erlebtes, bekannte Form | neue Form | Porzellan/Kork gesehen | Porzellan/Kork gefragt |
|---|---|---|---|---|
| im Ganzen, nie gefragt | 13 / 15 | 0 / 20 | 58 / 96 | 33 / 0 |
| im Ganzen, gefragt | 93 / 92 | 33 / 65 | 67 / 92 | 17 / 42 |
| Stück für Stück, nie gefragt | 37 / 30 | 17 / 20 | 58 / 96 | 17 / 0 |
| Stück für Stück, gefragt | 100 / 92 | 77 / 40 | 83 / 96 | 58 / 33 |

- Die letzte Fassung ist die beste, erreicht die nötigen 70 % aber nicht; der Wert schwankt auch zwischen den Prüfungen
  (Brain 101 erst 50, dann 33 %). Zwei Brains, 24 Fragen auf 12 verschiedene Paare: ein Hinweis, kein Beleg.
- Offen ist, warum Gesehenes gelingt und dasselbe Gehörte nicht, obwohl jedes Wort sein Merkmal zurückbringt. Nicht untersucht.

## Schritt 3, das bleibende Bild (31.12.2026): Antworten aus dem Erlebten

Ursache (`step3g_overlap.py`, ein Brain): Die held message hält je Moment einen Code des ganzen Moments. Dasselbe Ereignis zweimal
gesehen hat dort 7,8 von 10 Einheiten gemeinsam, einmal gesehen und einmal gehört 0,5 (ein anderes Paar 0,25). Was ein Wort
zurückbringt, ist beim nächsten Wort schon fast weg.

`step3h.py` (im Versuch eingesetzt, noch keine Option im Fork): Was ein Moment in Augen und Handlung sieht oder zurückbringt, bleibt
stehen, bis Neueres an seine Stelle tritt oder die Episode endet. Aufgezeichnet wird weiter nur, was die Sinne gaben. Am Ende der
Frage steht dasselbe Bild da wie beim Sehen (Kosinus 1,0 bei Form, Material, Handlung; 36 Dinge, ein Brain). Werte sonst wie in
`step3f`, Brains 100 / 101, 1.600 Übungen:

| | nie Erlebtes, bekannte Form | neue Form | Porzellan/Kork gesehen | Porzellan/Kork gefragt |
|---|---|---|---|---|
| im Ganzen, nie gefragt | 27 / 32 | 60 / 20 | 83 / 100 | 17 / 25 |
| im Ganzen, gefragt | 93 / 82 | 73 / 40 | 92 / 100 | 75 / 58 |
| **Stück für Stück, nie gefragt** | 80 / 80 | 80 / 70 | 83 / 100 | **92 / 92** |
| Stück für Stück, gefragt | 87 / 100 | 63 / 45 | 58 / 100 | 50 / 67 |
| im Ganzen, gefragt, nie benannt | 97 / 88 | 37 / 30 | 75 / 88 | 0 / 0 |

- Die beste Fassung hat beim Üben keine einzige Frage gehört, nur erlebt und benannt. Für sie sind alle Frageformen neu.
- Ohne Benennen 0 / 0: Die Antwort kommt über die Wörter aus dem Erlebten. Ohne das bleibende Bild kam dieselbe Fassung auf 17 / 0.
- Vorbehalte: zwei Einstell-Brains, die Fassung unter vieren ausgesucht, 24 Fragen auf 12 Paare, keine Sätze daneben. Die Fassungen
  mit Fragen hatten nur halb so viele Erlebnisse; der Vergleich mit ihnen ist also nicht gleich.

## Schritt 3 mit Leas Sätzen (31.12.2026): Fragen gelingen, die Sätze leiden

Die Option ist im Fork: `bound_scene`, `bound_match`, `bound_heads`, `bound_most`. `playworld/run_asked.py`: 512 Neuronen in der
Mitte, 594 Satzfragen, 1.600 Erlebnisse (jedes geübt, die Hälfte Stück für Stück), 600 Benennungen; gefragt auf Leas eigenem Weg in
acht Frageformen, die beim Üben nie vorkommen. Einstell-Brains 100 / 101, nie erlebte Paare, 54 Fragen:

| | Sätze, Mittel der letzten drei | gesehen | gefragt |
|---|---|---|---|
| gemischt | 75,6 / 62,2 | 93 / 100 | **93 / 98** |
| nur Sätze | 92,2 / 83,9 | | |
| nur Spielwelt | | 91 / 89 | 89 / 76 |

- Beim Erlebten bestanden, bei den Sätzen nicht: 17 und 22 Punkte Abstand, erlaubt sind 5.
- Anders als in Schritt 2 wurde hier jedes Erlebnis geübt, auch das richtig vorhergesagte. Ob das der Grund ist, ist nicht geprüft.
- Ein erster Lauf (`results/asked-not-completed.jsonl`) zählt nicht: Leas Momente kamen als eine Zahlenreihe an, die Cadence nicht
  aus den Aufzeichnungen ergänzt; gefragt 0 % in allen Fassungen. Jetzt nimmt sie jeden Moment Sinn für Sinn.

### Nur aus Fehlern (31.12.2026): die Sätze halten, das Erlebte wird knapp

Vor jeder Lektion sagt das Brain die Folge voraus und wird nur bei einem Fehler belehrt; sonst wie oben, nur gemischt, Brains
100 / 101:

| Grenze des Lehrers | Sätze gemischt | nur Sätze | gesehen | gefragt | Lektionen aus Erlebtem |
|---|---|---|---|---|---|
| 0,3 | 88,3 / 88,3 | 92,2 / 83,9 | 78 / 57 | 76 / 57 | 532 / 617 |
| 0,45 | 90,0 / 91,1 | 96 / 94 (früherer Lauf, ohne die neue Option) | 83 / 68 | 74 / 65 | 496 / 612 |

- Gefragt liegt es fast gleichauf mit gesehen: Der Weg über die Wörter verliert kaum noch etwas; es fehlt am Lernen der Folgen.
- Drei der vier Läufe wurden beim Erlebten bis zuletzt besser. Schritt 2 brauchte 3.000 Erlebnisse, hier waren es 1.600.

### 3.000 Erlebnisse (31.12.2026): die Sätze bestehen, die Namen werden vergessen

Grenze 0,45, sonst wie oben, Brains 100 / 101:

| | Sätze | gesehen, letzte Prüfung | gefragt, die vier Prüfungen |
|---|---|---|---|
| gemischt | 94,5 / 94,4 | 76 / 70 | 68, 78, 67, **7** / 54, 56, 63, **26** |
| nur Sätze | 95,6 / 94,4 | | |

- Ursache: Eine einmal gemachte Aufzeichnung vergisst Cadence nach 8 mal `bound` = 32.768 Momenten; benannt wurde nur am Anfang,
  jedes Mal ein etwas anderes Ding. Was achtmal wiederkehrt, bleibt für immer (`BoundRecords.KEEP`).
- Abhilfe ohne Eingriff in Cadence: Es werden immer dieselben 36 Spielsachen benannt. 600 Benennungen ergeben 82 Aufzeichnungen, alle
  auf Dauer; nach 60.000 weiteren Momenten bringen alle 12 Wörter ihr Bild noch (`pilots/step3j_forgetting.py`, ein Brain, Momente nur gezählt).

### Feste Spielsachen (31.12.2026): kein Vergessen mehr, knapp nicht bestanden

Gemischt, 3.000 Erlebnisse, Grenze 0,45, Brains 100 / 101; "nur Sätze" 95,6 / 94,4:

| Geübt wird ein Erlebnis | Sätze | gefragt, die vier Prüfungen | gesehen, letzte | Lektionen |
|---|---|---|---|---|
| nur bei Fehlern | 88,9 / 90,6 | 65, 74, 78, 70 / 54, 52, 72, 67 | 80 / 68 | 627 / 906 |
| auch bei knappem Vorsprung (`--sure-play 0.45`) | 72,2 / 51,1 | 74, 85, 87, 85 / 57, 67, 80, 70 | 89 / 82 | 1.145 / 1.542 |

- Der Einbruch am Ende ist weg. Keine Fassung hält bei beiden Brains beide Bedingungen.
- In allen Läufen dieser Art gilt: Mehr Lektionen aus dem Erlebten heben das Erlebte und senken die Sätze.

### Kleinere Lernschritte (31.12.2026): nicht bestanden

Auch bei knappem Vorsprung geübt, Lektionen aus dem Erlebten mit einem Teil der Lernrate (`--gentle`), sonst wie oben:

| Rate | Sätze | gefragt, die vier Prüfungen | gesehen, letzte |
|---|---|---|---|
| 0,5 | 80,6 / 65,5 | 83, 91, 91, 87 / 59, 65, 78, 78 | 91 / 93 |
| 0,25 | 81,7 / 75,0 | 72, 91, 91, 87 / 57, 67, 80, 70 | 89 / 85 |

- Das Erlebte besteht bei beiden Brains, die Sätze liegen 14 bis 29 Punkte zurück. Besser als mit voller Rate (72,2 / 51,1), aber
  schlechter als "nur bei Fehlern" (88,9 / 90,6 bei 70 / 67). Das bleibt der beste Stand.
- Alles mit 512 Neuronen in der Mitte. Leas echte Größe, 1.024, ist hier nicht gemessen; in Schritt 2 half sie nicht erkennbar.

## Einbau in Lea (31.12.2026): ein einziges Brain

Auf Geralds Entscheidung eingebaut, obwohl Schritt 3 seine Bedingungen knapp verfehlt (bester Stand 88,9 / 90,6 bei 70 / 67) und
keine Schlussprüfung hat. `seeing.py` ist der Teil von Lea, der sieht und erlebt.

- Eine neu geborene Lea hat Augen und Handlungen (`state["sees"]`), 1.024 mittlere Neuronen, die Fassung "nur bei Fehlern, 45 %,
  feste Spielsachen". Ein älteres Leben geht mit seinem Körper ohne Augen weiter; ein Zurücksetzen gibt den neuen.
- Training: je Wissensfrage fünf Erlebnisse (`trainer.PLAYED`), die Prüfung fragt auch nach nie erlebten Paaren.
- Die Seite "Spielwelt" läuft auf Lea selbst (`play.Shared`), nur bei einer Lea ohne Augen auf dem kleinen Brain daneben.
- Antwortet sie auf der Seite "Fragen" mit einem der sieben Folgen-Wörter, prüft `doubt` statt des Satzes, ob Ding, Material und
  Handlung vor ihr standen. Fehlt eines, fragt die Seite nach. Das ändert weder ihr Bild noch ihre Antwort.
- Beim Einbau gefunden: Der stille Moment nach dem Bild galt im Fork als erzählt. Jedes Erlebnis schrieb so mindestens einen Eintrag
  ins Satzgedächtnis und verschob die Zuordnung der Sätze. Behoben: Die Langzeiteinträge hören mit `bound_scene` nur, was die Sinne
  gaben. Alle Läufe oben zu Schritt 3 mit bleibendem Bild hatten den Fehler noch; ihre Zahlen sind danach nicht wiederholt.

### Probelauf nach dem Einbau (31.12.2026)

Leas eigener Trainer, nur Geografie, Umfang klein, 366 Fragen, je Frage 5 Erlebnisse, ein Einstell-Brain (100), 30 Fakten je Prüfung:

| Mitte | Sätze (vertraut / neu) | gesehen | gefragt, die drei Prüfungen | Dauer |
|---|---|---|---|---|
| 1.024, nur Sätze | 97 / 97 | | | 24 min |
| 1.024, gemischt | 97 / 97 | 96 | 52, 78, 67 | 34 min |
| 512, gemischt | 93 / 93 | 96 | 48, 59, 59 | 26 min |

- Ein einziges Brain und wenige Sätze: ein Hinweis, keine Schlussprüfung. Alle Gebiete zugleich und das Umformen sind nicht gemessen.
- Wo sie falsch antwortet, stimmt das Bild (108 von 108 Fragen, ein Brain nach 750 Erlebnissen). Sie mischt die Teile zweier Wörter,
  vor allem "zerbricht" mit "liegt", und sagt dann kein Wort. Die Seite sagt das jetzt so.

### Mit allen Wissensgebieten (31.12.2026): Fragen nach Erlebtem gelingen nicht, die Ursache

Geralds Lea (1.024, alle Gebiete, Umformen, je Frage 5 Erlebnisse) nach 1.206 Fragen: Sätze 97 bis 100 %, gesehen 100 %, gefragt 4 %.

- An einer Kopie, 27 nie erlebte Paare: Das Bild stimmt bei 21, gesehen spricht sie 24 richtig aus, mit nur drei Wörtern gefragt 17, mit
  der ganzen Frage 1. Einzelne Gedächtnisregionen abzuschalten hilft höchstens auf 4 von 27.
- Schluss: Sie übt die Spielwelt nur mit den Augen. "Was", "Wenn", "ein" führen seit tausenden Wissensfragen zu Sätzen.
- Versuch an der Kopie (`pilots/step3k_asked_too.py`): auch nach Erlebtem fragen, zwei Frageformen, Lektion nur bei Fehlern. Nie erlebte Paare:

| Fragen | Lernrate 1: geübte Formen / nie geübte Form | Lernrate 0,25 |
|---|---|---|
| 0 | 7, 0 / 11 | 7, 0 / 11 |
| 150 | 56, 52 / 44 | 37, 15 / 37 |
| 300 | 81, 93 / 52 | 81, 59 / 48 |
| 600 | 89, 93 / 56 | 81, 59 / 52 |

- Sätze (40 bekannte Fakten) und Gesehenes blieben bei 100 %, das Umformen wurde nicht gemessen. Eine Kopie, keine Schlussprüfung.

### Nach Erlebtem fragen und Ja/Nein im Trainer (1.1.2027)

Eingebaut: nach jedem zweiten Erlebnis eine Frage nach etwas Erlebtem (vier Frageformen, eine fünfte nur in der Prüfung), je Runde acht
Ja/Nein-Fragen (`judging.py`). Zwei Einstell-Brains, 512, vier Gebiete (klein), erst 282, dann mit geändertem Trainer 252 Fragen weiter:

| | 100 | 101 |
|---|---|---|
| Sätze, letzte Prüfung | 98 / 95 | 98 / 88 |
| nie Erlebtes gefragt, geübte Frageformen | 89 | 93 |
| dasselbe, nie geübte Form | 59 | 67 |
| Ja/Nein, drei Prüfungen danach (Mittel) | 37 | 78 |
| Ja/Nein nach weiteren 192 Fragen mit Nachüben | **81** | **94** |

- Erst sollte sie nach jeder Antwort selbst wählen zwischen "ja", "nein" und nichts. Das lernte sie kaum (3 bis 36 % nach 240 Fragen).
  Jetzt wird nur auf ein Urteil gehört, wenn die Frage kein Fragewort enthält (`lea.OPEN`). Das entscheidet das Programm.
- Seitdem bekommt ein knapp richtiges Urteil eine Lektion mehr (`SURE`). Einen Lauf ohne diese Lektion zum Vergleich gibt es nicht.
- **Messfehler:** Die Ja/Nein-Zahlen während der Läufe (21 bis 84 %) sind falsch. Das Programm hörte bei "von", "Maler" und anderen Wörtern
  aus `ASKING` nicht auf ihr Urteil. Jetzt gilt die kurze Liste `BIDDING`; die Zahlen oben sind mit ihr neu gemessen (dieselben Brains, ohne
  Training). Die 3 bis 36 % im ersten Punkt sind davon nicht betroffen, dort gab es diese Regel noch nicht.
- "Ja" und "nein" verwechselt sie selten; meist fehlt ein klares Wort. Ausnahme: Ein Wert, den sie nie gehört hat, fehlt auch in
  `longterm_missing`, und sie sagt "ja" (50 von 58). Auf der Seite steht davor die Nachfrage.
- Wahres, das ihr nie erzählt wurde: Sie sagt in 42 von 100 Fällen "nein". `Lea.speaks_against` hält die meisten zurück, 6 bleiben
  ("Ist Baku die Hauptstadt von Aserbaidschan?", gefunden: "Die Stadt Baku liegt in Aserbaidschan."). Das ist eine Prüfung des Programms.
- Bei Namen, die nie vorkamen, fragt die Seite immer nach (40 von 40).
- Ein Brain mit 1.024 kam in 45 Minuten nur auf 162 Fragen; dazu ist nichts zu sagen.

### Zwei Denkbereiche in einem Brain (Versuch, 1.1.2027)

`playworld/pilots/step4_regions.py`, Ergebnisse in `step4_regions.txt`. Cadence unverändert, 697.000 von 3,03 Mio. Verbindungen stillgelegt.
Brains 100/101, 512, 138 Fragen und 690 Erlebnisse gemischt, dann 150 Erlebnisse allein mit voller Lernrate. Prüfung an 60 nie geübten
Fakten, Mittel aus vertrauter und neuer Frageform, in Prozent:

| | Sätze vorher | nach der Spielwelt allein | nie Erlebtes vorher | nachher |
|---|---|---|---|---|
| ein Bereich | 73 / 37 | 51 / 31 | 74 / 33 | 63 / 33 |
| zwei Regionen | 83 / 68 | 81 / 64 | 67 / 41 | 85 / 44 |
| zufällig ausgedünnt | 79 / 63 | 78 / 56 | 52 / 37 | 74 / 44 |

- Die Vorgabe (Regionen verlieren bei beiden Brains weniger als beide Vergleiche) ist **nicht erfüllt**: Bei Brain 100 verliert das zufällig
  ausgedünnte genauso wenig.
- Beide ausgedünnten Varianten liegen bei den Sätzen vor dem einen Bereich. Das spricht für das Ausdünnen, kaum für die Aufteilung.
- Nur zwei Brains und wenig Übung; kein Brain war fertig gelernt. Warum das Ausdünnen hilft, ist nicht geprüft.

Dieselben sechs Leben nach weiteren 240 Fragen und 1.200 Erlebnissen, dann wieder 150 Erlebnisse allein:

| | Sätze vorher | nach der Spielwelt allein | nie Erlebtes vorher | nachher |
|---|---|---|---|---|
| ein Bereich | 96 / 95 | 94 / 85 | 59 / 78 | 93 / 52 |
| zwei Regionen | 93 / 100 | 91 / 92 | 85 / 85 | 78 / 85 |
| zufällig ausgedünnt | 89 / 98 | 91 / 90 | 85 / 93 | 89 / 93 |

- Der Vorsprung bei den Sätzen ist weg: Der eine Bereich holt auf, und alle verlieren ähnlich viel. Die Aufteilung allein bringt dafür nichts.
- 23 % weniger Verbindungen kosteten bei diesem Stand nichts Erkennbares. Nie Erlebtes schwankte beim einen Bereich stärker (zwei Brains).

### Bereiche und Wachstum eingebaut (1.1.2027)

Auf Geralds Entscheidung ohne Wachstumstest: `growing.py`, im Fork `Brain.grow(association=n)`.

- Eine neu geborene Lea hat zwei Bereiche zu je 512: Sprache sowie Sehen und Erleben (Verdrahtung wie im Versuch oben).
- Auf der Seite "Training" bekommt sie weitere zu 128, 256 oder 512. Ein neuer nimmt alles wahr und ist zuerst stumm. Auch eine ältere Lea kann
  wachsen, ohne Zurücksetzen.
- Geprüft an einer Kopie von Geralds Lea (1.024, 36 Sätze): nach dem Wachsen um 256 sind 25 von 25 Antworten gleich, Unterschied der
  Motoren 0,0; 21 s; Antworten danach etwa 16 % langsamer.
- "Bisheriges schonen": Synapsen ohne Verbindung zum neuesten Bereich lernen mit einem Viertel ihres Schritts.
- **Nicht gemessen:** ob Altes dadurch besser erhalten bleibt, wenn sie danach Neues lernt, und ob sie Neues so noch gut genug lernt.
