# Plan: ein gemeinsames Brain für Sätze und Erlebtes

Stand 30.12.2026. Schritt 1 (die Option im Fork) ist gebaut und getestet; gemessen sind sonst nur die Vorversuche unten
(je ein Brain).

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
