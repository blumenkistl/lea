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
