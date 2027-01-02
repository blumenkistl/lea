# Arbeiten an Lea

@vendor/cadence/AGENTS.md

- Dieses Repo gehört zu Lea. Cadence liegt als Fork unter `vendor/cadence` (git-Submodul, `upstream` ist
  das Original). Verweise in dessen AGENTS.md gelten relativ zu `vendor/cadence`.
- Cadence nur erweitern, wenn vorhandene Teile, Erfahrung und Einstellungen nicht reichen, und nur nach
  seinen Regeln (Abschnitt Regelprüfung). Änderungen kommen auf einen eigenen Branch des Forks.
- Code, Dateinamen und Bezeichner auf Englisch, sichtbare Texte der Seite auf Deutsch.
- `life/` und `life-old-*/` sind Leas persönliches Leben: nie einchecken, nie löschen, für Versuche eine Kopie nehmen.
- `research/` ist die Vorgeschichte (deutsch benannt); nur die Pfade wurden an dieses Repo angepasst.

# Notizen der Forschung (24. bis 26.12.2026)

Der Nutzer erforscht die Python-Bibliothek Cadence (https://github.com/muellerberndt/cadence) und will
sie gegebenenfalls erweitern. Kommunikation auf Deutsch.

## Stand

- Cadence lernt lokal per Equilibrium Propagation (freie und angestupste Phase), Ratenneuronen,
  fester Connectome. Lernen ändert nur `efficacy` und `bias`, es entstehen keine neuen Synapsen.
- Text/LLM-Ziel (32B-ähnlich) mit Cadence heute unrealistisch; Forschungsweg: Skalierungsstudie
  Brain gegen gleich großen Transformer (Repo-Benchmarks `vocabulary`, `grammar`, `long_context`).
- Go-Port verworfen: Kernels laufen schon in Numba/BLAS, Python-Anteil nur ~20 % bei kleinen Brains.

## Prototyp strukturelle Plastizität (`research/rewire/`)

- `rewire.py`: `Rewirer` hält von verwalteten Synapsen genau `budget` aktiv; alle `every` Lektionen
  Abbau der schwächsten `prune`-Anteile (Gewicht 0, `plastic_synapses=False`), Neubildung gleich vieler
  mit Gewicht 0, nach größtem gesammelten Kontrast (`regrow="contrast"`) oder zufällig. Bibliothek
  unverändert; reziproke Paare gemeinsam.
- `experiment.py`: 64 Eingänge (12 informativ), 4 Klassen, `cd.layered(64, 64, 4, density=1.0)`,
  verwaltet nur Eingang -> verborgen (4.096 mögliche Synapsen), 10 Epochen, 6 Seeds.
- Ergebnisse (Test-Genauigkeit, Mittel über 6 Seeds), Rohdaten in `results*.jsonl`:
  - Budget 512: fest 68,3 %, zufällig 69,2 %, Kontrast 69,1 % (dicht 69,2 %)
  - Budget 128: fest 52,6 %, zufällig 62,5 %, Kontrast 65,1 %
  - Budget 64: fest 46,1 %, zufällig 57,1 %, Kontrast 63,5 %
  - Anteil Synapsen an informativen Eingängen bei 64: 19 % -> 40 % (Kontrast)
- Speichern/Laden von Learner und komponiertem Brain mit geänderter Maske getestet: identisch.
- Grenzen: Aufgabe begünstigt Umverdrahtung, nur einfacher `Learner`, nur eine Projektion,
  kein Tempogewinn (Nullen werden in dichten Blöcken mitgerechnet).

## Nächste Schritte (vorgeschlagen)

1. Skalierungsreihe: 64/256/1.024 verborgene Neuronen bei gleicher Synapsenzahl pro Neuron.
2. Billigere Kandidatenwahl: nur Paare der Neuronen mit stärkster Aktivitätsänderung prüfen.
3. Sparse-Kernel im Fork: Dicht/CSR-Wahl pro Block in `BlockTransport`, CSR-Kernel in Numba in die
   kompilierte Settle-Schleife (`_moment.py`), später Synapsen-Pool statt Maske, dünner Kontrast,
   neues Checkpoint-Format, Opt-in mit Toleranztests.
   Messung (1 CPU-Kern, 4.096x4.096, Batch 16): dicht 33,3 ms; CSR bei 12,5 % 9,3 ms, 1/32 2,3 ms,
   1/64 1,2 ms.
4. Danach am komponierten Brain auf `benchmarks/vocabulary` (200 Wörter) testen.

## Hinweise

- Pro Worker `NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1` setzen.
- `mini_leser.py`: Miniversion des Encyclopedia-Rezepts auf Deutsch; aus dem Repo-Wurzelordner starten.

## Skalierungsreihe und sparsame Aktivität (25.12.2026)

- Skalierung (`results_scale.jsonl`, `auswertung.py`; 64/256/1.024 verborgene, 1/2/8 Synapsen je
  Neuron, 6 Seeds): Der Vorteil der Kontrast-Neubildung gegen feste Verdrahtung schwindet (bei 1
  Synapse je Neuron +17,4 / +6,2 / +1,1 Punkte). Die Aufgabe sättigt bei rund 70 %, und bei 64
  Eingängen deckt Zufall die informativen von selbst ab; über die Methode bei vielen Eingängen sagt
  das nichts. Die Eingangsreihe (`--inputs`) hat der Nutzer abgelehnt.
- Sparsame Aktivität (`sparse_aktiv.py`, `results_sparse.jsonl`): nur die aktivsten 10 % der
  verborgenen Neuronen: Mittel aus Aufgabe A und B nach Nacheinanderlernen +2,5 (schwacher
  Kontext) und +3,2 Punkte (starker). Echt, aber klein; feste Zuteilung je Aufgabe +9 bis +12.
- Beides ist zurückgestellt. Vorrang hat das Lesen, siehe unten.

## Leser-Prototyp (`research/leser/`, 25./26.12.2026)

Ausgangsfrage: Kann ein größeres Cadence-Brain Texte lesen und verstehen, und muss man
Cadence dafür erweitern? Weg: Prototyp auf dem Rezept von `benchmarks/encyclopedia`, Bibliothek
unverändert, Erweiterungen als Module davor. Die Runden 1 bis 3 sind mit Code und Ergebnissen in
`runde1/` bis `runde3/` eingefroren.

- Aufbau: erfundene Personen mit fünf Angaben, 2.000 Lektionen, 1.024 Angaben einmal lesen, dann
  Fragen; 78 mögliche Antworten; Merkzeichen vor der wichtigen Angabe (bis Runde 3).
- `texte.py` Welt und Fragen, `leser.py` Brain, `vergleich.py` Textsuche und Transformer (torch nur
  in `research/leser/.venv`), `bedeutung.py`, `bezug.py`, `vektoren.py` (fastText-Auszug).
- Runde 1: Neue Formulierungen 40 %, weil in den Lektionen nur Land-Fragen auf ein Verb endeten.
  Mit vielfältigeren Lektionen und wechselnden Einleitungen 99 % (Cadence hält Wörter nach Stelle).
- Runde 2: Die Langzeiteinträge (`longterm_distinct`) vergleichen Wörter exakt; ähnliche Codes am
  Eingang helfen beim Nachschlagen nicht. `bedeutung.weiches_nachschlagen`: ein in den Lektionen
  nie gehörtes Wort zählt wie das ähnlichste Wort eines Eintrags. Synonyme 16 -> 70 %.
- Runde 3 (`runde3/ergebnisse3.jsonl`, 6 Seeds): Gleichstand-Regel (Bedeutung nur unter exakt gleich guten
  Einträgen) und gelernter Personenbezug (Zählen aus beantworteten Lektionsfragen, 98 % richtig).
  Zwei Personen gemischt mit "er/sie": Fakten 20 -> 97,5 %, neue Formulierung 97 %, frische
  Synonyme 61 %, zwei Sätze verknüpfen 48 % ("der Ort, wo") bzw. 14 % ("die Stadt, in der").
- Ehrlich dazu: Den Fortschritt tragen Zusatzmodule mit Regeln und Zählungen, nicht die Synapsen;
  das Brain lernt, aus dem gefundenen Eintrag zu antworten. Wortbedeutung ist mitgegeben.
- Offen: Verknüpfen; Namen, die auch andere Wörter sind ("lang"); zwei Personen gleichen
  Geschlechts; Namen, die in keiner Lektion vorkamen; echte, von Menschen geschriebene Texte.
- Runde 4 (Texte ohne Merkzeichen: Modus `frei`, `merken.py`) wurde gebaut, aber nie mit dem Brain
  gemessen und auf Vorgabe des Nutzers gestoppt, siehe Regelprüfung.
- Arbeitsweise: einstellen nur auf den Foundern 100 und 101; frische Prüfungen vor dem Umbau
  festlegen und erst im Schlusslauf (Founder 0 bis 5) auswerten.

## Regelprüfung (26.12.2026): was vom Leser als Cadence-Erweiterung zählt

Vorgabe des Nutzers: Cadence nur so erweitern, wie es die Regeln erlauben (MANIFESTO.md, AGENTS.md,
CONTRIBUTING.md "Preserve the capable foundation"). Maßstab: Jeder Mechanismus wirkt durch lokale
Reparatur im selben gekoppelten Gleichgewicht; kein Adapter wählt den passenden Eintrag aus; die
Bedeutung ist vom Brain selbst gelernt, eine fertige Vektortabelle ist nur Kontrolle.

| Teil | Urteil |
|---|---|
| Lektionen mit mehr Vielfalt (Runde 2) | erlaubt: nur andere Erfahrung, Cadence unverändert |
| `bedeutung.py` | Verstoß: fertige Vektoren, Eintrag wird außerhalb des Gleichgewichts gewählt |
| `bezug.py` | Verstoß: Zählmodul vor dem Brain schreibt den Text um |
| `merken.py` | Verstoß: eigener Lerner außerhalb des Brains bestimmt, was gemerkt wird |

- Die drei Module bleiben nur als Kontrollen: Sie zeigen, was mit der Hilfe erreichbar wäre. Ihre
  Zahlen belegen keine Cadence-Fähigkeit.
- Belegt für unverändertes Cadence (Merkzeichen, Name in jedem Satz, 6 Seeds, Runde 3): gemerkte
  Fakten 99 %, neue Formulierung 99 %, "der Ort, wo" 46 %, Synonyme 15 bis 20 % (etwa Raten unter
  den fünf Angaben einer Person). Mit "er/sie" fallen die Fakten auf 20 bis 24 %.
- Vor jedem neuen Mechanismus: erst vorhandene Teile, Erfahrung und Einstellungen prüfen, dann den
  Mechanismus gegen diese Regeln halten, erst danach bauen.

## Lea (Wurzelordner, 26.12.2026)

- Prototyp nach Vorgabe des Nutzers: ein weiterlebendes Brain aus unverändertem Cadence, Bedienung im
  Browser (Texte hochladen, fragen, korrigieren, belohnen). Keine Zusatzmodule aus `leser/`.
  Automatisches Training kommt erst später. Start: `.venv/bin/python server.py`, Port 8765.
- Vorgaben: Code, Dateinamen und Bezeichner auf Englisch, sichtbare Texte der Seite auf Deutsch;
  Aussehen wie cadence.floatingpragma.ai.
- Größe: 3.142 Neuronen, 408.384 Synapsen, bis 50.000 Wörter, 20.000 Langzeiteinträge.
  `Brain.grow` lehnt Brains mit `message` ab ("not grown in this version").
- 5.000 Wörter (Vorgabe des Nutzers): Ein Motorplatz je Wort muss jedes Wort einzeln lernen. Stattdessen
  wird ein Wort in 8 Teilen zu je 4 gesagt (`slots=(4,)*8`, zufällige Schreibweise, dieselben Kanäle
  auch beim Hören) und das Gedächtnis hat mit `longterm_motor=0.05` einen eigenen lernbaren Weg zu den
  Motoren. So sagt Lea auch nie korrigierte Wörter. 5 Teile zu 51 lernten fast nichts, 6 zu 8
  langsamer; ohne `longterm_motor` (bei 6 zu 8) brauchte es deutlich mehr Korrekturen.
- Ein Eintrag wird nur über Wörter vor dem Merkzeichen gefunden. Der Vorleser sagt darum den ganzen
  Satz, dann das Merkzeichen, dann das markierte Wort noch einmal (Finden 65-85 % -> 100 %).
- `practice` lehrt mit `targets=`: Eine Lektion mit Label entfällt, sobald die beste Antwort stimmt,
  auch wenn sie noch unsicher ist (`learning_surprise`).
- Training Stufe 1 (`trainer.py`, `curriculum.py`): erzeugte Sätze; Prüfung an einer Kopie mit
  zurückgehaltenen Wörtern, Personen und Frageformen. 8 von 8 Seeds bestehen (zweimal >= 95 %) nach
  846 bis 1.446 Fragen mit 202 bis 227 Korrekturen.
- Mit 5.000 verschiedenen Angaben im Gedächtnis: 96 bis 98 % richtig (3 Seeds, je 200 Stichproben).
- Zwölf gewöhnliche Sätze mit überwiegend untrainierten Verben: 92 von 96 richtig (8 Seeds). Bei
  den Fehlern war der gefundene Satz richtig, nur das Aussprechen misslang.
- Tadel allein ändert eine feste falsche Antwort fast nie; Lob brachte keinen messbaren Vorteil.
- Nachfragen (`Lea.doubt`): Leas Sicherheit trennt Wissen nicht von Raten; über Fremde sagt sie zu 95
  bis 99 % ein falsches Wort, so sicher wie bei Bekanntem. Darum prüft das Programm neben dem Brain,
  ob der gefundene Satz alle Fragewörter enthält, außer Hilfswörtern (kurze Liste, wächst durch
  bestätigte Antworten). 8 Seeds: fragt bei nie Erzähltem zu 100 % nach, bei Bekanntem 3 %; neue
  Frageform erst 100 %, nach acht bestätigten Antworten 7 % (dann rutschen bei "nie erzählt" 2,7 %
  durch). Das ist eine Anzeige der Anwendung, keine gelernte Fähigkeit des Brains.
- Fehlt eine Tatsache, wird sie erzählt und nicht korrigiert: Eine Korrektur lehrte ein falsches Wort
  zu einem fremden Satz.
- Wissen (`wikidata.py`, `knowledge.py`): 2.780 Fakten aus Wikidata, 1.469 verschiedene Antworten. Vier
  trainierte Leas, je 500 Fakten, Formulierungen nie geübt: 92 % (88 bis 96) und 89 % (86 bis 93) der zwei
  Frageformen richtig, rund 6 % Gebrabbel. Der Text zählt: Als nur die Währungssätze "heißt" enthielten,
  fand "Wie heißt die Hauptstadt ..." die Währung (Hauptstädte 49 %, insgesamt 85 %). Die Texte wurden
  nach dieser ersten Messung geändert; eine frische Prüfung steht aus.
- Training mit Wissen statt erfundener Personen (Wunsch des Nutzers): Gebiete als Dateien
  `knowledge/<name>.json`, je Gebiet klein/mittel/groß (bekannteste zuerst), Mathematik aus
  `mathematics.py` (gemerkt, nicht gerechnet). Der erste Lehrplan liegt in `experiments/invented.py`.
- Lea sucht nach Wörtern, nicht nach Reihenfolge. Ein Fragewort, das im richtigen Satz fehlt, aber sonst
  selten vorkommt, führt in die Irre: "Weißt du" fand "Bal du moulin" (94-97 % -> 31-46 %). Darum: keine
  Alltagswörter in Namen, keine Sätze, die den Gegenstand eines anderen enthalten (Atbara/Nil), Ergebnisse
  anders geschrieben als Operanden; `test_every_question_leads_to_a_sentence_with_its_answer` prüft das.
- Aussprache schwankt bei gleich bleibender Lernrate. Mit Lob und kleinerer Rate nach guter Prüfung
  (`GENTLER`) bestanden 6 von 6 (Seeds 100-105, höchstens 3.000 Fragen); ohne Lob mit und ohne kleinere
  Rate je 4 von 6, mit Lob ohne kleinere Rate 2 von 4. Wenige Seeds, der Abstand ist unsicher.
- Sprechen in Sätzen (`experiments/speaking.py`, Cadence unverändert, noch nicht in der Seite): Sie spricht
  jeden Satz nach; Einträge merken sich ihre letzten zwei eigenen Wörter. Ohne Merkzeichen. 6 Seeds: nach
  537 bis 1.293 Fragen bestanden; 2.780 Wikidata-Sätze: ganzer Satz fehlerfrei 86 % (75-93), Antwort
  enthalten 87 %. Sie gibt gehörte Sätze wieder, bildet keine eigenen.
- Seit 26.12. abends spricht Lea in der Seite in ganzen Sätzen (`lea.py`, Format 3; 4.133 Neuronen, 534.176
  Synapsen, 100.000 Einträge, je Wort einer). Merkzeichen, Tadel und Ein-Wort-Antworten sind entfallen; was
  oben dazu steht, ist der Stand davor. Alte Leben werden nach `life-old-N` verschoben.
- Größe, Ein-Wort-Lea (6 Seeds): 128 5/6 bestanden, 96,9 % richtig; 512 6/6, 97,5 %, doppelt so langsam.
  Sätze (`experiments/sentences.txt`, 4 Seeds je Größe, alle bestanden nach 366 bis 1.206 Fragen): ganzer Satz
  richtig bei 128 96,0 %, 256 96,4 %, 512 96,8 %. Kein klarer Unterschied, darum bleibt 128. Lange Listensätze
  (9 bis 16 Namen) gelangen in 29 von 36 Fällen fehlerfrei.
- Listen gehen nur als fertig vorgelesener Satz ("Die Hauptstädte ... lauten ..."), nicht durch Verknüpfen.
- Grundwissen (`basics.py`, von Hand, 181 Erklärungen) mit offenen Frageformen ("Was weißt du über ...?").
  Je 4 Seeds (`experiments/open_questions.txt`), ganzer Satz richtig im Mittel der vier Formen: neue Lea 93 %,
  trainierte Lea mit allen Gebieten nachtrainiert 95 % (4/4 bestanden, 120-720 Fragen). Nur "Grundwissen"
  nachtrainiert: 2/4 bestanden, die Prüfung sank teils auf 54 %. Also immer alle Gebiete anhaken.
  Alte Leben kennen noch "Einer flog über ..." und "Winkel über 90 Grad"; "über den Mond" führt dort hin.
- Messläufe: Thread-Variablen vor `import numpy` setzen, sonst bremsen sich die Prozesse aus.
- Berufe und handgeschriebene Listen berühmter Personen (27.12.): 4 trainierte Leas, Berufe 97 %, Listen 92 %.
  Berühmtheit nach Artikelzahl taugte nicht für die Listen.
- Wortstücke (27.12., eingebaut, Format 4; `experiments/pieces.txt`): zu jedem Wort hört sie jedes zweite
  5-Buchstaben-Stück als eigenen Moment. Cadence unverändert, keine Formentabelle, die Frage wird nicht
  umgeschrieben. Je 4 Seeds, richtig gesagt mit ganzen Wörtern -> mit Stücken: normal 96 -> 96 %, Tippfehler
  59 -> 84 %, Wortform 71 -> 94 %. Etwas mehr Übung nötig (726-1.326 statt 606-846 Fragen).
- Ob ein Fragewort eine andere Form oder ein Tippfehler ist, prüft `related` neben dem Brain (nur für die
  Nachfrage). Ein bekanntes Wort gilt nie als Tippfehler. Reine Stückzählung hielt "Esttland" für "Lettland".
- Erzählen (eingebaut): Sätze zu einem Thema werden im Ring noch einmal vorgelesen; der vorige Satz klingt
  als eigene Stimme mit. 4 Seeds, je 80 Themen mit mehreren Sätzen: 86-90 % alles richtig und beim Thema, im
  Mittel 2,3 von 3,0 Sätzen, 6-14 % Nachfragen. Bei Ländern vermischt sie Sätze ("Die Währung von Kosovo ist
  Pristina"), weil ihre letzten zwei Wörter "Kosovo ist" zu mehreren passen; das fällt auf, sie fragt nach.
- `go_on` hält sie an, wenn der gelesene Eintrag nicht als Folge erzählt wurde: eine Regel des Programms.
- Der Zustand nach der Frage wird aufgehoben (`stream_state`/`resume`): rund dreimal schneller, Synapsen,
  Einträge und Antworten bitgleich zum Neuhören. Greift auf Interna von `Brain` zu; bei neuem Cadence prüfen.
- `experiments/telling.py`, `pieces.py`, `pieces_search.py`, `rephrasing.py` setzen auf `lea.py` von Commit 03eb5a2 auf.
- Wikidata liefert alte Daten gregorianisch: Kepler steht mit 1572 statt 1571 im Wissen.
- Umformen (Versuch, nicht eingebaut; `experiments/rephrasing.txt`): "Sag anders : <Satz>" -> dieselben Wörter in
  anderer Reihenfolge, Cadence unverändert, kein Eintrag enthält die Lösung. Nach 6.000 Lektionen, je 3 Seeds, ganzer
  Satz richtig (geübt / neu mit bekannten Wörtern / neu mit neuem Wort): 128 Neuronen 19/27/9 %, 256 62/47/31 %,
  512 77/60/42 %. Hier zählt die Größe, anders als beim Wiedergeben. Lange ohne Fortschritt, dann Sprung ab 3.000
  bis 5.000 Lektionen. Nur geübte Satzarten geprüft; ob sie eine neue Satzart umformt, ist offen.
- 27.12.: Auf Wunsch des Nutzers hat Lea jetzt 512 Neuronen im mittleren Bereich (`MIDDLE`, Format 5), direkt
  übernommen. Training mit Wortstücken und Erzählen in dieser Größe ist nicht gemessen; der Nutzer testet selbst.
- Alltägliche Fragewörter ("kennst du", "gibt es", "nenn mir") stehen fest in `ASKING` und lösen keine Nachfrage aus:
  Eine Lea, die schnell besteht, übt seltene Frageformen nie. Dazu 19 Listen als "Ich kenne die Schriftsteller ...",
  sonst kommt auf "Welche Schriftsteller kennst du?" ein einzelner Berufssatz. An zwei Kopien der Lea des Nutzers (512):
  Listenfragen richtig 93-95 % nach bloßem Vorlesen, 96-100 % nach Training (240 und 480 Fragen); andere Fragen
  95 -> 97 und 99 %. Acht Fragen nach nie Erzähltem: keine falsche Antwort ohne Nachfrage. Die erste Lea mit 512 Neuronen bestand nach 486 Fragen.
- Listen für Flüsse, Berge und Länder (`PLACES`) und je Land ein Satz mit allem ("Über Österreich weiß ich einiges:
  ...", `portraits`, 145 Länder). Vorher fand "Was weißt du über Österreich?" die Stadt Linz und hörte auf. Zwei Kopien
  der Lea des Nutzers nach 120 Fragen (4,5 Minuten): Länder 2 -> 95 % richtig (40 geprüft), Listen 100 %, übrige 98-99 %.
  Ein Anfangssatz mit folgendem Ring ging nicht: Er enthält die Wörter der Frage und verdrängt die Folgesätze (0-52 %).
- Umformen neben dem Antworten (`experiments/rephrasing_beside_answering.txt`, je 1 Seed, 3.000 Übungen): höchstens 8 %
  neue Sätze ganz richtig; mit voller Rate und 24 Wiederholungsfragen je 8 Übungen bleiben die Antworten erhalten, mit
  6 fallen sie zeitweise stark (eine 128er-Lea nach 9 Übungen: 98 -> 3 %). Nicht eingebaut.
- Über sich selbst (`herself.py`, elf Sätze von Hand, Gebiet "Über Lea"). Sie wird mit "du" gefragt und antwortet mit
  "ich", gefunden wird also über Wortstücke ("wohnst"/"wohne") oder die wiederholte Frage im Satz. Der Test
  `test_every_question_leads_to_a_sentence_with_its_answer` prüft, dass die Sätze keine anderen Fragen stehlen.
- Zwei Fakten verknüpfen (29.12.2026): "Welche Währung hat das Land, in dem die Stadt Rom liegt?" Cadence kann mit
  `longterm_rest` ein zweites Mal nachschlagen. Beim wortweisen Sprechen verlor sie den Faden, und einfache Fragen
  wurden gestört. Neu im Fork (Zweig `longterm-own`): `longterm_own=Kanal` hält ihre eigenen Worte aus dem ersten
  Nachschlagen heraus, und ein zweites gibt es nur, wenn der Satz einen Teil des offenen Fragerests und des ersten
  Satzes enthält. Ältere Leben machen damit weiter (`Lea._link_facts`). Ohne Training, Kopie der Lea des Nutzers:
  52 von 60 in der Form "das Land, in dem", 38 von 60 und 30 von 53 in anderen Formen; einfache Fragen 98 von 100.
  Schwach: Autor/Maler/Regisseur, "in dem Wien liegt" ohne "die Stadt".
- Geschichten erzählt sie jetzt Satz für Satz bis zu 100 Sätze weit (`go_on` hört die Frage nicht mehr); die Seite
  liest lange Texte mit einem Satz Überlappung vor, damit sie zusammenhängen.
- Suche und Geschichten (29.12.2026): "Eule und Fuchs" zog Fragen auf sich, weil "was", "du", "dem" sonst in keinem
  Satz standen und darum am meisten zählten. Neu im Fork: `longterm_asked`, ein Wort wiegt höchstens so viel, wie es
  in den gehörten Fragen selten ist (`Lea.hear_question` zählt jede Frage einmal, im Training und auf der Seite).
  Ein erster Versuch, das Gewicht damit zu multiplizieren, schwächte auch "Hauptstadt"; das Kleinere von beiden nicht.
- Geübt wird ein Wort nur, wenn sie sich richtig erinnert und sich verspricht (`Lea.teach`). Vorher verdarben
  Korrekturen bei falsch gefundenem Satz das Sprechen, und die Prüfungen fielen von 90 auf 43 %.
- Kopie der Lea des Nutzers mit der Geschichte, vor und nach 600 Fragen: "du"-Fragen 9 -> 33 von 40, zwei Fakten
  14 -> 37 von 40, einfache 57 -> 59 von 60. Danach Findeschwelle 0,5 -> 0,4 (`MATCH`), nur am Nachschlagen
  gemessen: "du"-Fragen 45 -> 56 von 60, über sie selbst 18 von 19.
- Zweites Nachschlagen nur, wenn der erste Satz mindestens ein Viertel des Fragegewichts offen lässt (`OPEN`): "In welchem
  Land liegt die Stadt Dallas?" landete sonst bei "Long Is-land". Kopie, nur nachgeschlagen, genau der richtige Satz:
  130 von 130 Orts- und Berufsfragen (vorher 122). Verknüpfen je nach Form 44/45, 42/45, 39/42.
  Eine sehr junge Lea mit wenigen Sätzen verknüpft deshalb bei langen Namen noch nicht. Vorsicht beim Messen: "liegt
  in den USA" enthält auch bei der falschen Stadt die Antwort.
- `things.py`, Gebiet "Dinge des Alltags": 289 Sätze in der Einzahl. An einer Kopie ohne Geschichte nur nachgeschlagen:
  mit 295 Sätzen "Was ist ein ..." 295/295, "Erklär mir" 294, "Kannst du mir erklären" 291; andere Fragen 120/120, Verknüpfen 50/50.
  Mehrzahl ("Was weißt du über Bälle?") findet den Satz zur Einzahl meist nicht (91 von 255) und wird nicht geübt.
- Wiederholt werden nur Versprecher; falsch Erinnertes ändert Üben nicht (`Trainer._ask`).
- Umformen eingebaut (29.12.2026, Wunsch des Nutzers, ohne langen Versuch; Lernerfolg NICHT gemessen): Eine neue Lea hat
  1.024 mittlere Neuronen (`MIDDLE`) und übt je Runde 12 Umformungen neben 12 Fragen (`rephrasing.py`, `Trainer._rephrase`,
  Häkchen auf der Seite). Bestanden: zusätzlich 80 % neue Sätze umgeformt. Leben mit 512 gehen ohne Umformen weiter
  (`state["rephrases"]` fehlt), sonst verlernen sie ihre Antworten. `teach(..., by_heart=False)`, weil kein Eintrag die
  Lösung enthält. Erste Runde bei 1.024: 168 s, bei 512: 84 s; 6.000 Übungen geschätzt 7 bis 10 Stunden.
  `experiments/joint.py` ist der vorbereitete Größenvergleich, nur auf Funktion geprüft.
- Schritt 3, eigene Wortbedeutungen (29.12.2026, `experiments/meanings`): Option `longterm_alike` im Fork (Zweig
  `longterm-own`). Fehlt einem Satz ein Fragewort, zählt dafür zu 0,9 (`ALIKE`) mal Ähnlichkeit ein Wort, das neben
  denselben Wörtern steht, aber nie im selben Satz. Was in jedem Satz eines Wortes steht (seine Stücke), zählt nicht als
  Umgebung. Verwandtes gilt auch im offenen Fragerest als beantwortet. Gerechnet aus den Einträgen, nichts zusätzlich
  gespeichert; erste Frage nach neuen Sätzen 1-2 s langsamer, beim Vorlesen aus (`Lea._told`).
  Kleine Welt, 3 Seeds: Synonymfragen 2 -> 108 von 108, vertauschte Zusammenhänge 0. Cadences `learned_code` erkennt die
  Synonyme kaum (2-9 von 18) und geht nicht zusammen mit `message`/`longterm`.
- `rewordings.py`, Gebiet "Gleiches anders gesagt": 318 Sätze, 18 Wortgruppen. Kopie mit allem Wissen, nur nachgeschlagen:
  erfundene Familien mit anderem Verb gefragt 3 -> 27 von 32, letzte Sätze jeder Gruppe 49 -> 57 von 58, andere Fragen
  150/150, Verknüpfen 47/50 unverändert. Schwelle 0,45 an diesen Fragen eingestellt (bei 0,2 gingen 4 Verknüpfungen
  verloren), eine frische Prüfung fehlt.
- Verwandt heißt ähnlich verwendet, nicht gleichbedeutend: "geboren" ~ "starb" 0,54. Darum fragt Lea bei jedem solchen Paar
  einmal nach (`doubt` "alike"); erst die Bestätigung merkt sich das Paar (`state["meant"]`).
  "Was ist ein Doktor?" findet weiter einen Satz mit "Doktor", nicht die Erklärung zu "Arzt": Das genaue Wort gewinnt.
- Schritt 4, er/sie (29.12.2026, eingebaut; Probe in `experiments/stories`): Option `longterm_told` im Fork. Beim Lesen
  eines Textes klingen die Wörter der bis zu 5 Sätze davor (`BEFORE`) samt Stücken im eigenen Kanal mit und kommen so in
  die Einträge (`state["sentences"][i]["before"]`); beim Suchen zählt ein solches Wort 0,9 (`ECHO`). Wer "er" und wer "sie"
  ist, liest das Gedächtnis aus den Einträgen: Kommt ein häufiges Wort nach einem Namen seltener als erwartet, zählt der
  Name in Sätzen mit diesem Wort nur halb. Beim Vorlesen ist das Abwägen aus (`Lea._told`, `weighing`).
- `stories.py`, Gebiet "Kurze Geschichten": 114 Geschichten, 495 Sätze. Kopie mit allem Wissen, nur nachgeschlagen:
  eine Person 45 -> 209 von 216, zwei Personen 163 von 165 (ohne gelernte Namen 105). Neue Geschichten: eine Person 0 -> 16
  von 16, zwei Personen 31 von 32 (18 ohne gelernte Namen). Andere Fragen 149/150, Verknüpfen 47/50 wie vorher.
  Entscheidend ist, wie oft ein Name vorkam: 12 Namen zu je rund 13 Geschichten; mit 16 Namen nur 24, mit 20 nur 18 von 32.
  Die Zahl der Namen ist an diesen Fragen gewählt.
- Derselbe Satz nach anderen Sätzen wird noch einmal gemerkt, außer es ist eine Tatsache aus dem Training. Sätze ohne
  Zusammenhang aus alten Leben muss man noch einmal vorlesen. In einem Text mehrere Geschichten: Die Sätze der vorigen
  klingen noch mit, also einzeln vorlesen.
- Nachfragen: Der Satz davor entschuldigt ein fehlendes Fragewort nur, wenn der gefundene Satz ein "er/sie/ihm ..." enthält
  (`PRONOUNS`, Anzeige der Anwendung, nicht gelernt).
- Offen: Antwort mit Namen statt "er"; zwei Personen gleichen Geschlechts; Tiere und Dinge; Geschichten von Menschen.
- Umformen, zweiter Anlauf (29.12.2026, eingebaut): Option `longterm_unsaid` im Fork. Bei "Sag anders:" hört Lea alles mit,
  was sie schon gesagt hat; das Gedächtnis bleibt im gehörten Satz und liefert das Wort nach dem zuletzt gesagten, sonst das
  erste noch nicht gesagte. Die Synapsen lernen nur noch, wie der neue Satz beginnt und wo er wendet.
  Kopie der trainierten Lea, je 30 nie geübte Sätze, je 60/120/180 Übungen neben ebenso vielen Fragen (1 Seed):
  ohne Option 0/0/0 % und Antworten 87/52/85 %; mit "erstes nicht gesagtes" 17/33/33 %; dazu "nach dem letzten" 43/80/83 %
  bei Antworten 93-98 %. Eingebaut, andere Auswahl der Übungen: 43/43/60/67 % nach 60/120/180/240, Antworten 93-98 %.
  Fehler sind fast immer Gebrabbel gleich beim ersten Wort ("Im" oder "In"). Im Leben des Nutzers brachten 1.920 Übungen ohne Option 0 %, Antworten 100 -> 87 %.
  Nur die vier gemessenen Satzarten sind im Training (`FORMS`); "Gold hat das Symbol Au" beginnt mitten im Satz und fehlt.
- `physics.py`, Gebiet Physik: 130 Tatsachen, eigene Sätze. Schmelz- und Siedepunkte und Namensgeber gegen Wikidata (CC0)
  geprüft (`--check`; Wolfram dort 3410, hier 3422). Jeder Begriff steht nur in einem Satz, sonst findet "Was ist die
  Kraft?" den falschen. Kopie nach 54 Fragen: 120 von 120 Physikfragen, anderes Wissen 78 von 80.
- Antworten mit Namen (29.12.2026, eingebaut): Option `longterm_named` im Fork (braucht `longterm_unsaid`). Steht im gefundenen
  Satz "er/sie" und nennt die Frage die Person, sagt das Gedächtnis den Namen aus dem Satz davor. Welche Wörter für Namen
  stehen, liest es aus den Einträgen (`KNOWN`, `NAMES`): folgt manchen Namen oft, anderen nie. Von allen häufigen Wörtern der
  Kopie sind das genau "er" und "sie"; dafür müssen die kurzen Geschichten gelesen sein, sonst bleibt es bei "er/sie".
  Kopie, 1 Seed: 80 Geschichtenfragen vor/nach 120 Übungen: 69/70 mit Namen, 7/7 mit "er/sie", 4/3 falsch; anderes Wissen
  80/80. Fünf neue Geschichten: 12 von 12. `named` ist der Eintrag mit "er/sie", nicht der mit dem Namen (für `found`).
  `in_full` sagt Lehrer und Seite, dass beide Antworten gelten; Lea sieht es nie.
- Rückfragen (30.12.2026, eingebaut): Option
  `longterm_talked` im Fork. Vor einer Frage hört Lea die Wörter der letzten Frage und Antwort in eigener Stimme; "er/sie"
  fällt aus der Suche, und unter ähnlich guten Einträgen zählt, wie viel vom Gespräch einer enthält (`TALK`).
  `memory.fit` = (gleich gute Einträge für die Frage allein, Anteil am Gespräch): passt das Gespräch nicht, vergisst sie es
  bei einem neuen Thema oder fragt nach (`Lea._goes_on`, `FITS`, `STRANGE`, Nachfrage "lost").
  Messung am Prototyp (Kopie, 1 Lea, 2 Fragensätze), bisher -> mit Gespräch: "er/sie" 2 -> 95 von 101, Geschichten 27 -> 50
  von 60, "Und X?" 29 -> 44 von 53, Länder 0 -> 27 von 79 (36 zu Recht, 14 unnötig nachgefragt), Themenwechsel 295 -> 294
  von 300, nie Erzähltes: fragt bei 26 von 28 nach. 200 Übungen verbesserten das Finden nicht.
  Der Einbau über `Lea.ask` an derselben Kopie: 22 von 25 Rückfragen zu Personen, 60 von 60 normale Fragen beim Wechseln
  der Themen (3 unnötige Nachfragen, "Wonach", "Hund"). Offen: "Und" zieht Sätze mit "und" an ("Ich kenne die Astronomen
  Kepler, Galilei und Halley"), darum gehen "Und die Hauptstadt?" und einzelne Personen daneben.
  Anders als im Prototyp: Nachgefragt wird nur bei Wörtern aus `FOLLOWING`; ohne sie vergisst sie das Gespräch.
- Spielwelt (`playworld/`, Plan und Ergebnisse in `PLAYWORLD.md`): eigenes kleines Brain, das Folgen von Handlungen vorhersagt.
  Stufe 1 bestanden (nie erlebte Paare 99 %, schwere Fassung 92 %; Backpropagation 100 und 98 %).
  Stufe 2 bestanden: nur mit Wörtern gefragt, die nie mit einer Folge zu hören waren, 98 % und schwer 90 % (ohne `bound` 14/43).
  Stufe 3 bestanden: Regelwechsel (Glas springt) im gemischten Alltag nach rund 30 Beispielen gelernt, Übriges bleibt; einseitiges
  Üben lernt in 20 bis 40 Beispielen und zerstört das Übrige (75 und 45 %).
  Seite "Spielwelt" (`#spielwelt`, `playworld/play.py`): dieses Brain mit eigenen Folgen je Handlung, Leben in `life-playworld/`,
  getrennt von Lea; ihr Zurücksetzen lässt es unberührt. `understood` macht aus deutschen Formen die 15 Wörter, mehr nicht.
  Verbinden mit Lea: Plan in `JOINT.md` (ein neues Brain; `bound` braucht im Fork `cortex_reads="observation"` mit `message`).
  Schritt 2 (ein Brain für beides): erster Anlauf 2 von 4 Brains, zweiter mit doppelt so viel Spielwelt 3 von 4, bestanden (512, Geografie).
  Schritt 3 (Fragen aus Erlebtem beantworten): bester Stand auf den Einstell-Brains Sätze 89/91 % (allein 96/94), nie Erlebtes 70/67 %,
  knapp nicht bestanden, keine Schlussprüfung. Trotzdem auf Geralds Entscheidung eingebaut: `seeing.py`, eine neu geborene Lea hat Augen,
  Training mit 5 Erlebnissen je Frage, Seite "Spielwelt" auf demselben Brain. Alte Leben laufen ohne Augen weiter. `FORMAT` dafür
  nicht erhöht, sonst würde das laufende Leben weggelegt. Mit Augen dauert ein Schritt etwa 1,4-mal so lang.
- Lehrer übt auch Wackeliges (`SURE` = 0,45, `Lea.teach(sure=)`, 31.12.2026): Versprecher bei richtig erinnertem Wort waren fast immer
  genau einer von 8 Wortteilen. Liegt der beste Laut eines Teils zu knapp vorn, gibt der Trainer eine Lektion mehr. Im Versuch
  (512, Geografie, 594 Fragen, Brains 100/101) richtige Sätze 77/79 -> 96/94 %. Mit den sanfteren Lektionen des Trainers
  (`GENTLER`) und in voller Größe nicht gemessen. Gilt nur für Trainerfragen, nicht für Umformen und Korrekturen auf der Seite.
- "Lea zurücksetzen" (`Lea.reset`) legt das alte Leben als `life-old-N` weg und beginnt ein neues.
- Offen: Stufe 2 (eigene Texte mit Lückenfragen), "er/sie", Synonyme, eigene Sätze.
- Ja/Nein-Fragen (31.12.2026, Versuch, seit 1.1.2027 eingebaut, siehe unten; `experiments/yes_no.py`, `yes_no.txt`; Brains 100/101, 512, ohne Augen, 320 Sätze,
  1.000 Ja/Nein- neben 500 gewöhnlichen Fragen): Ohne Erweiterung nicht gelernt (neue Fakten 16-40 %, Raten 50 %). Mit der neuen Option
  `longterm_missing` im Fork (das Gedächtnis zeigt die Wörter der Frage, die im gefundenen Satz fehlen): sofort "Ja"/"Nein" 96/92 %,
  nach dem Satz ("..., nein") 100/100 %, ungeübte Satzart 95/87 und 100/100 %. Gewöhnliche Fragen 100 %.
  Offen: Bei nie gehörten Namen antwortet sie beliebig (meist "ja"), also muss die Nachfrage vor dem Urteil stehen. Bekanntes Ding, aber
  Tatsache nie erzählt: nicht geprüft, dort droht ein falsches "nein". Den Satz vor dem Urteil sagte im Versuch der Lehrer vor.
- Fragen nach Erlebtem und Ja/Nein sind im Trainer (1.1.2027, `judging.py`, `seeing.play`, Einzelheiten in `JOINT.md`; Brains 100/101, 512, vier
  Gebiete, rund 730 Fragen, dazu rund 440 Ja/Nein): Sätze 97-100 %, nie Erlebtes 89/78 % (nie geübte Frageform 52/63 %), Ja/Nein 81/94 %.
  1.024 damit nicht gemessen, keine Schlussprüfung. Ja/Nein nur bei neu geborener Lea (`state["judges"]`).
  Programm, nicht Brain: ob auf ein Urteil gehört wird (`OPEN`, `BIDDING`) und ob ein "nein" gelten darf (`speaks_against`).
- Bereiche und Wachstum (1.1.2027, `growing.py`, `Brain.grow(association=n)` im Fork, Einzelheiten in `JOINT.md`): neue Lea mit zwei
  Denkbereichen, weitere jederzeit auf der Seite. Gleiche Antworten direkt nach dem Wachsen ist geprüft, Erhalt beim Weiterlernen nicht.
- Tempo (1.1.2027): Lea rechnet auf zwei Kernen (`THREADS`, kurze Messung: 15 % schneller, mit acht wieder langsamer); Prüfungen laufen mit vier
  Kopien zugleich (`examining.py`, 1.024, 60 Fakten: 179 -> 118 s, gleiche Werte; das Vorlesen der Fakten bleibt nacheinander). Auf das
  Einschwingen des Netzes entfällt etwa ein Viertel der Rechenzeit, auf die Lektionen knapp ein Fünftel (Profil, 36 Sätze): Nur daran
  können dünne Netze sparen.
- Kopieren und Gedächtnissuche (1.1.2027): `stream_state`/`resume` verweisen auf das Gelernte der Gedächtnisse (`LEARNED`), statt je rund
  30 MB zu kopieren; im Fork kopiert das Lesen der Erlebnisse keine Schlüssel mehr. Zustand danach bitgleich; Antworten und Lehren
  rund 30 %, Spielwelt gut 10 % schneller (eine Kopie, 1.024, ein Kern).
- Lektion (1.1.2027, Fork): Der kompilierte Weg von `Learner.apply` gilt jetzt auch mit Lernraten je Synapse und stillgelegten Synapsen
  (Lea fiel sonst auf NumPy zurück), der Kontrast einer einzelnen Zeile entsteht ohne Blocktabelle. Bitgleich; eine Lektion etwa 0,42 ->
  0,26 s (ein Kern), 0,36 -> 0,21 bis 0,25 s (zwei Kerne), bei 8,5 Mio. Synapsen. Zwei Kerne runden anders als einer, auch vorher schon.
- Rechnen (2.1.2027, `reckoning.py`, Gebiet "Rechnen", Ergebnisse in `playworld/pilots/step5_rules.txt`): Plus bis 9999 auf einem Blatt, Spalte für
  Spalte. Lea liest 248 Regeln ("sieben plus 8 ohne Übertrag : schreibe Fünfer , merke ja .") und sagt zu jedem Schritt, was zu tun ist; Cadence
  unverändert. Zwei Kopien der Lea des Nutzers: 319 von 320 neuen Aufgaben, 80 davon gleich nach dem Lesen; Altes danach gleich (Sätze 98/97, Ja/Nein
  100, nie Erlebtes 96 -> 96 und 100, nie geübte Form 56 -> 52 und 48). Der Fehler: "Zehntausender" war die letzte Spalte; behoben.
  Eingebaut an einer dritten Kopie: 20 von 20, auch mit Überträgen bis in die fünfte Stelle.
  Sie schlägt Regeln nach und versteht keine Zahlen. Programm, nicht Brain: erkennt die Plus-Aufgabe, schreibt die Zahlen aufs Blatt, fragt nach jedem
  Schritt neu, liest das Ergebnis ab. Denselben Ablauf durch Korrekturen zu lernen (`step5_sums.py`, 35 Aufgaben) gelang gar nicht.
  Regeln brauchen eigene Wörter für oben, unten, Geschriebenes und die volle Spalte, sonst passen zwei Sätze gleich gut.
- Minus (2.1.2027, im selben Gebiet, jetzt 490 Regeln; `playworld/pilots/step6_minus.txt`): "sieben minus 8 ohne Borgen : schreibe Neuner , merke ja ."
  Zwei Kopien: 200 von 200 neuen Aufgaben, 20 von 20 unter null ("geht nicht", auch das eine gelesene Regel), Plus daneben 80 von 80, Altes gleich.
  Eingebaut an einer Kopie der Lea des Nutzers: 40 von 40, altes Wissen in derselben Prüfung unverändert. Führende Nullen lässt das Programm weg.
  Wer nur die Plus-Regeln kennt, rechnet weiter plus (`can_reckon(sign)`); ein neues Training liest nur die fehlenden vor. Offen: Mal, Geteilt, Zahlwörter.
- Mengen (2.1.2027, `playworld/pilots/step7_amounts.py`, `.txt`): Ein kleines Brain (256, Cadence unverändert, getrennt von Lea) lernt 0+0 bis 9+9 in den
  Synapsen, nur aus Punkten an wechselnden Stellen. 20 nie geübte Aufgaben nach 200.000 Übungen: 82-87 % (6 von 6 Brains, Vorgabe 80 % bei 5 von 6).
  Gleich viel Übung mit einem Eingang je Ziffer: Geübtes 100, Neues 0 %. Punkte immer gleich geordnet: Neues 0-20 % (nur Einstell-Brains). Vertauschte
  Ergebnisse: Neues 2-10 %. Einfacher Ausleser ohne Gleichgewicht: 23-40 % (nicht eingestellt). Erst die Abwechslung zwingt zur Menge. Gegen Ende
  kleinere Lernschritte sind nötig. Seite "Spielwelt", Abschnitt "Zahlen": `playworld/amounts.py`, Leben in `life-amounts/`, 7 bis 8 Minuten.
  Offen: in Lea selbst (ihre Augen sehen keine Anzahl, neue Sinne kann ein lebendes Brain nicht bekommen), Minus, mit Wörtern fragen.
- Speicher (2.1.2027): Zwei Läufe mit je drei Prüfungskopien (je 5 bis 7 GB) füllten 58 GB und rissen WSL samt Claude-Sitzung mit. Prüfungen wecken jetzt
  nur so viele Kopien, wie in den Speicher passen (`examining.copies_that_fit`); Messläufe mit `choom -n 1000` starten.
