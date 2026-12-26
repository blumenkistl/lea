"""Deutsche Kurztexte und Fragen für den Leser-Prototyp.

Eine Welt hat Personen (Vor- und Nachname, je fünf Angaben) und Städte (jede in einem
erfundenen Land). Ein Text erzählt eine Person in kurzen Sätzen mit wechselnder Satzform und
Füllsätzen. Modus ``satz``: jeder Satz nennt den Namen und ist eine eigene Episode. Modus
``pronomen``: nur der erste Satz nennt den Namen, danach steht "er" oder "sie"; der ganze Text
ist eine Episode. Modus ``zweier``: ebenso, aber ein Text mischt die Sätze einer Frau und eines
Mannes, also muss "er" oder "sie" der richtigen Person zugeordnet werden. Modus
``frei`` (Runde 4): wie ``zweier``, aber ohne Merkzeichen, mit der Angabe auch am Satzanfang, mit
zwei Angaben in einem Satz und mit Störsätzen, in denen Angabewörter vorkommen, ohne eine Angabe
zu sein. In der Lesewelt steht ein Teil der Angaben in Satzformen, die keine Lektion hatte.

Wie in ``benchmarks/encyclopedia`` ist von Hand gebaut: jedes Wort hat einen Hash-Code (keine
Bedeutung), vor der wichtigen Angabe eines Satzes steht ein Merkzeichen (``Turn.turn_at``), und
eine Antwort ist ein Wort aus einer festen Liste. Alle Lerner bekommen dieselben Hilfen.

Die vier Prüfungen (``gruppen``): ``gemerkt`` geübte Formulierung; ``neu`` ungeübte Formulierung
mit demselben Verb; ``synonym`` das Verb durch ein nie gehörtes Wort ersetzt; ``zwei`` zwei Sätze
aus verschiedenen Texten nötig (Person -> Stadt -> Land). Personen der Lektionen kommen in der
Lesewelt nicht vor, und die Länder der Städte werden je Lektion und für die Lesewelt neu gelost.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2] / "vendor" / "cadence"
sys.path.insert(0, str(REPO / "benchmarks" / "encyclopedia"))
import encyclopedia_facts as fx  # noqa: E402

FRAUEN = "anna lena marie sophie julia laura eva klara ida nora greta paula emma lisa hanna".split()
MAENNER = "paul max felix jonas lukas david simon moritz jakob anton emil oskar karl hugo leo".split()
NACHNAMEN = ("gruber huber bauer wagner müller pichler steiner moser mayer hofer leitner berger "
             "fuchs eder fischer schmid winkler weber schwarz maier schneider reiter mayr "
             "schmidt wimmer egger brunner lang baumgartner auer binder lechner wolf wallner "
             "aigner ebner koller lehner haas schuster").split()
ANTWORTEN = {
    "stadt": ("talheim seeburg waldau steinfurt birkenau rosental lindberg mühlbach kirchfeld "
              "sonnenau eichstedt grünwald neudorf altmarkt hochstein brückental marienfeld "
              "falkenau silbertal ahornberg erlenbach königsau moosdorf weidenfels").split(),
    "instrument": "klavier geige gitarre flöte trompete harfe cello orgel schlagzeug akkordeon".split(),
    "getränk": "kaffee tee milch wasser saft bier wein kakao limonade most".split(),
    "essen": "pizza suppe nudeln reis salat brot fisch knödel gulasch käse kuchen eintopf".split(),
    "sprache": "deutsch englisch italienisch spanisch polnisch dänisch türkisch finnisch".split(),
    "land": "nordland südland westland ostland bergland waldland küstenland inselland".split(),
}
PERSON = ("stadt", "instrument", "getränk", "essen", "sprache")
SAGEN = {
    "stadt": ("{s} wohnt in {o} .", "seit jahren wohnt {s} in {o} ."),
    "instrument": ("{s} spielt {o} .", "abends spielt {s} gern {o} ."),
    "getränk": ("{s} trinkt {o} .", "morgens trinkt {s} meist {o} ."),
    "essen": ("{s} isst {o} .", "mittags isst {s} oft {o} ."),
    "sprache": ("{s} spricht {o} .", "daheim spricht {s} nur {o} ."),
    "land": ("{s} liegt in {o} .", "die stadt {s} liegt in {o} ."),
}
VORN = {
    "stadt": "in {o} wohnt {s} .", "instrument": "{o} spielt {s} am liebsten .",
    "getränk": "{o} trinkt {s} jeden tag .", "essen": "{o} isst {s} besonders gern .",
    "sprache": "{o} spricht {s} seit der kindheit .", "land": "in {o} liegt {s} .",
}
DOPPELT = {"stadt": "wohnt in {o}", "instrument": "spielt {o}", "getränk": "trinkt {o}",
           "essen": "isst {o}", "sprache": "spricht {o}"}
STOER = (("stadt", "in {o} regnet es heute ."), ("stadt", "{o} ist eine schöne stadt ."),
         ("getränk", "{o} ist heute teuer ."), ("essen", "{o} gibt es hier oft ."),
         ("instrument", "überall hört man {o} ."), ("sprache", "{o} ist nicht leicht ."))
# Nur in der Lesewelt; festgelegt vor dem Bau von merken.py, ausgewertet erst im Schlusslauf.
NEUFORM = {
    "stadt": ("wie jeder weiß , wohnt {s} mit der familie in {o} .", "{s} wohnt schon lange nahe {o} ."),
    "instrument": ("im verein spielt {s} mit freude {o} .", "{o} ist das , was {s} spielt ."),
    "getränk": ("zum frühstück trinkt {s} immer {o} .", "{o} ist das , was {s} trinkt ."),
    "essen": ("am sonntag isst {s} immer {o} .", "{o} ist das , was {s} isst ."),
    "sprache": ("mit freunden spricht {s} fließend {o} .", "{o} ist das , was {s} spricht ."),
    "land": ("bekanntlich liegt {s} mitten in {o} .", "{s} liegt ganz im süden von {o} ."),
}
FRAGEN = {
    "gemerkt": {
        "stadt": ("wo wohnt {s} ?", "in welcher stadt wohnt {s} ?"),
        "instrument": ("was spielt {s} ?", "welches instrument spielt {s} ?"),
        "getränk": ("was trinkt {s} ?", "welches getränk trinkt {s} ?"),
        "essen": ("was isst {s} ?", "welches essen isst {s} ?"),
        "sprache": ("was spricht {s} ?", "welche sprache spricht {s} ?"),
        "land": ("wo liegt {s} ?", "in welchem land liegt {s} ?"),
    },
    "neu": {
        "stadt": ("weißt du , wo {s} wohnt ?", "{s} wohnt in welcher stadt ?"),
        "instrument": ("weißt du , was {s} spielt ?", "{s} spielt welches instrument ?"),
        "getränk": ("weißt du , was {s} trinkt ?", "{s} trinkt welches getränk ?"),
        "essen": ("weißt du , was {s} isst ?", "{s} isst welches essen ?"),
        "sprache": ("weißt du , was {s} spricht ?", "{s} spricht welche sprache ?"),
        "land": ("weißt du , wo {s} liegt ?", "{s} liegt in welchem land ?"),
    },
    "synonym": {
        "stadt": ("wo lebt {s} ?", "wo ist {s} zuhause ?"),
        "instrument": ("was musiziert {s} ?", "welches musikinstrument beherrscht {s} ?"),
        "getränk": ("was schlürft {s} ?", "womit löscht {s} den durst ?"),
        "essen": ("was verspeist {s} ?", "welche speise mag {s} ?"),
        "sprache": ("was redet {s} ?", "welche muttersprache hat {s} ?"),
        "land": ("wo befindet sich {s} ?", "zu welchem staat gehört {s} ?"),
    },
}
# Zwei Formulierungen, beide geübt. Die Wörter "die stadt" der ersten stehen auch in Stadt-Sätzen
# und lenken wortbasiertes Nachschlagen ab; die zweite wurde auf dem Entwicklungs-Founder 100 aus
# vier Kandidaten gewählt, weil das Brain dort die Kette am häufigsten fand.
# Festgelegt vor dem Einstellen der Runde 2, geprüft nur im Schlusslauf (Founder 0 bis 5).
FRAGEN["neu2"] = {
    "stadt": ("wo genau wohnt {s} eigentlich ?", "man fragt , in welcher stadt {s} wohnt ."),
    "instrument": ("was genau spielt {s} eigentlich ?", "man fragt , welches instrument {s} spielt ."),
    "getränk": ("was genau trinkt {s} eigentlich ?", "man fragt , welches getränk {s} trinkt ."),
    "essen": ("was genau isst {s} eigentlich ?", "man fragt , welches essen {s} isst ."),
    "sprache": ("was genau spricht {s} eigentlich ?", "man fragt , welche sprache {s} spricht ."),
    "land": ("wo genau liegt {s} eigentlich ?", "man fragt , in welchem land {s} liegt ."),
}
FRAGEN["synonym2"] = {
    "stadt": ("wo residiert {s} ?", "an welchem ort haust {s} ?"),
    "instrument": ("worauf klimpert {s} ?", "auf welchem klangkörper übt {s} ?"),
    "getränk": ("woran nippt {s} ?", "welche flüssigkeit schluckt {s} ?"),
    "essen": ("was futtert {s} ?", "welches gericht verzehrt {s} ?"),
    "sprache": ("was plaudert {s} ?", "in welcher mundart plappert {s} ?"),
    "land": ("wo steht {s} ?", "in welchem reich findet man {s} ?"),
}
# Festgelegt vor dem Bau der Runde 3 (Gleichstand-Regel), geprüft nur in deren Schlusslauf.
_WER = {"stadt": ("wo", "wohnt"), "instrument": ("was", "spielt"), "getränk": ("was", "trinkt"),
        "essen": ("was", "isst"), "sprache": ("was", "spricht"), "land": ("wo", "liegt")}
FRAGEN["neu3"] = {a: (f"{w} {v} {{s}} normalerweise ?",
                      f"könntest du kurz nachsehen , {w} {{s}} {v} ?") for a, (w, v) in _WER.items()}
FRAGEN["synonym3"] = {
    "stadt": ("wo hat sich {s} niedergelassen ?", "wo ist {s} ansässig ?"),
    "instrument": ("worauf fiedelt {s} ?", "welches musikgerät bedient {s} ?"),
    "getränk": ("was süffelt {s} ?", "welchen durstlöscher bevorzugt {s} ?"),
    "essen": ("was mampft {s} ?", "welche mahlzeit genießt {s} ?"),
    "sprache": ("was quasselt {s} ?", "welche fremdsprache kann {s} ?"),
    "land": ("wo erstreckt sich {s} ?", "in welcher region findet sich {s} ?"),
}
ZWEI = {"zwei": "in welchem land liegt die stadt , in der {s} wohnt ?",
        "zwei_klar": "in welchem land liegt der ort , wo {s} wohnt ?"}
# Nur in Lektionen, nie geprüft. In Runde 1 endeten allein die Land-Fragen auf ein Verb, und das
# Brain sagte auf jede Frage mit Verb am Ende ein Land. Hier endet jede Art auch auf ein Verb,
# und Fragen über zwei Sätze enden auch anders.
LEHRE = {
    "stadt": "kennst du den ort , an dem {s} wohnt ?",
    "instrument": "kennst du das instrument , das {s} spielt ?",
    "getränk": "kennst du das getränk , das {s} trinkt ?",
    "essen": "kennst du das essen , das {s} isst ?",
    "sprache": "kennst du die sprache , die {s} spricht ?",
    "land": "kennst du das land , in dem {s} liegt ?",
    "zwei": "der ort , wo {s} wohnt , liegt in welchem land ?",
}
# Einleitungen verschiedener Länge vor der Hälfte der Lektionsfragen: das Brain hält Wörter nach
# ihrer Stelle (vier Phasen) und lernte sonst, dass ein Komma an dritter Stelle "Land" heißt.
EINLEITUNG = ("bitte :", "sag mal ,", "ach ,", "eine frage :", "nun gut , jetzt :", "hallo !",
              "also", "noch etwas anderes ,")
FUELL = ("heute scheint die sonne .", "das wetter ist schön .", "der tag war lang .",
         "alle freuen sich .", "es ist noch früh .", "draußen regnet es .")
GRUPPEN = ("gemerkt", "neu", "neu2", "neu3", "synonym", "synonym2", "synonym3",
           "zwei", "zwei_klar")
NEU = 0.2  # Anteil der Einzelsätze der Lesewelt in unbekannter Satzform
EINFACH = tuple(g for g in GRUPPEN if g not in ZWEI)


@dataclass
class Frage:
    turn: fx.Turn
    gruppe: str
    art: str  # die Art der Antwort (Schlüssel von ANTWORTEN)
    satzart: str | None = None  # wie die Angabe erzählt wurde (Modus frei), nur zum Messen


@dataclass
class Buch:
    """``episoden``: Texte als Listen von Sätzen; ``fragen`` dazu."""

    episoden: list[list[fx.Turn]] = field(default_factory=list)
    fragen: list[Frage] = field(default_factory=list)


def wortschatz() -> list[str]:
    """Jedes Wort, das in Texten oder Fragen vorkommen kann."""
    muster = [m for v in SAGEN.values() for m in v] + list(ZWEI.values()) + list(FUELL)
    muster += list(LEHRE.values()) + list(EINLEITUNG)
    muster += list(VORN.values()) + [m for _, m in STOER] + [m for v in NEUFORM.values() for m in v]
    muster += [m for g in FRAGEN.values() for v in g.values() for m in v]
    alle = {w for m in muster for w in m.split() if not w.startswith("{")} | {"er", "sie", "und"}
    alle |= set(FRAUEN + MAENNER + NACHNAMEN) | {a for v in ANTWORTEN.values() for a in v}
    return sorted(alle)


def lexikon() -> fx.Lexicon:
    return fx.Lexicon([a for liste in ANTWORTEN.values() for a in liste])


def personen() -> tuple[list[str], list[str]]:
    """(Lektionen, Lesewelt): getrennte Namen; Vor- und Nachnamen kommen in beiden vor."""
    alle = [f"{v} {n}" for v in FRAUEN + MAENNER for n in NACHNAMEN]
    order = np.random.default_rng(2026).permutation(len(alle))
    return [alle[i] for i in order[:400]], [alle[i] for i in order[400:]]


def satz(art: str, subjekt: str, objekt: str, form: int) -> fx.Turn:
    said = SAGEN[art][form].format(s=subjekt, o="\0").split()
    at = said.index("\0")
    said[at] = objekt
    return fx.Turn(said, None, at, {"art": art})


def gehoert() -> set[str]:
    """Die Wörter der Lektionen: nur was hier fehlt, ist in einer Prüfung ein neues Wort."""
    muster = [m for v in SAGEN.values() for m in v] + list(FUELL) + list(EINLEITUNG)
    muster += [m for v in FRAGEN["gemerkt"].values() for m in v]
    muster += list(LEHRE.values()) + list(ZWEI.values()) + ["und"]
    muster += list(VORN.values()) + [m for _, m in STOER]
    return ({w for m in muster for w in m.split() if not w.startswith("{")}
            | {a for v in ANTWORTEN.values() for a in v} | {"er", "sie"}
            | {w for n in personen()[0] for w in n.split()})


def frau(name: str) -> bool:
    return name.split()[0] in FRAUEN


def text(akten: list[tuple[str, list[tuple[str, str]]]], modus: str, rng) -> list[list[fx.Turn]]:
    """Ein Text über eine oder zwei Personen als Episoden (``satz``: eine je Satz)."""
    fakten = [(name, art, objekt) for name, f in akten for art, objekt in f]
    genannt: set[str] = set()
    turns = []
    for i, k in enumerate(rng.permutation(len(fakten))):
        name, art, objekt = fakten[int(k)]
        if i and rng.random() < 0.3:
            turns.append(fx.Turn(FUELL[int(rng.integers(len(FUELL)))].split()))
        subjekt = name
        if modus != "satz" and name in genannt:
            subjekt = "sie" if frau(name) else "er"
        genannt.add(name)
        turns.append(satz(art, subjekt, objekt, int(rng.integers(2))))
        turns[-1].tags["wer"] = name  # nur zum Messen, kein Lerner liest es
    return [[t] for t in turns] if modus == "satz" else [turns]


def freier_satz(muster: str, name: str, subjekt: str, werte: list[tuple[str, str]],
                satzart: str) -> fx.Turn:
    """Ein Satz ohne Merkzeichen. Die Tags sind nur zum Messen und für den Arm ``orakel``."""
    said = muster.format(s=subjekt, o="\0", o2="\1").split()
    stellen = []
    for zeichen, (_, objekt) in zip("\0\1", werte):
        stellen.append(said.index(zeichen))
        said[stellen[-1]] = objekt
    return fx.Turn(said, None, None, {"wer": name, "werte": sorted(stellen), "satzart": satzart,
                                      "arten": [a for a, _ in werte]})


def einfacher_satz(name: str, subjekt: str, art: str, objekt: str, rng, neu: float) -> fx.Turn:
    if rng.random() < neu:
        return freier_satz(NEUFORM[art][int(rng.integers(2))], name, subjekt, [(art, objekt)], "neu")
    if rng.random() < 1 / 3:
        return freier_satz(VORN[art], name, subjekt, [(art, objekt)], "vorn")
    return freier_satz(SAGEN[art][int(rng.integers(2))], name, subjekt, [(art, objekt)], "alt")


def freier_text(akten: list[tuple[str, list[tuple[str, str]]]], rng, neu: float) -> list:
    fakten = [(n, a, o) for n, f in akten for a, o in f]
    fakten = [fakten[int(k)] for k in rng.permutation(len(fakten))]
    genannt: set[str] = set()
    turns = []
    while fakten:
        name, art, objekt = fakten.pop(0)
        if turns and rng.random() < 0.2:
            turns.append(fx.Turn(FUELL[int(rng.integers(len(FUELL)))].split()))
        if turns and rng.random() < 0.2:
            a, m = STOER[int(rng.integers(len(STOER)))]
            turns.append(fx.Turn(m.format(o=ziehe(a, rng)).split()))
        subjekt = ("sie" if frau(name) else "er") if name in genannt else name
        genannt.add(name)
        weitere = [f for f in fakten if f[0] == name]
        if weitere and rng.random() < 0.3:
            fakten.remove(weitere[0])
            muster = "{s} " + DOPPELT[art] + " und " + DOPPELT[weitere[0][1]].replace("{o}", "{o2}")
            turns.append(freier_satz(muster + " .", name, subjekt,
                                     [(art, objekt), weitere[0][1:]], "doppelt"))
        else:
            turns.append(einfacher_satz(name, subjekt, art, objekt, rng, neu))
    return [turns]


def gruppiert(akten: list[tuple[str, list]], modus: str) -> list[list[tuple[str, list]]]:
    """Welche Personen sich einen Text teilen: im Modus ``zweier`` je eine Frau und ein Mann."""
    if modus not in ("zweier", "frei"):
        return [[a] for a in akten]
    f, m = [a for a in akten if frau(a[0])], [a for a in akten if not frau(a[0])]
    n = min(len(f), len(m))
    return [[a, b] for a, b in zip(f, m)] + [[a] for a in f[n:] + m[n:]]


def frage(gruppe: str, art: str, s: str, antwort: str, form: int) -> Frage:
    if form == 2:  # die Formulierung nur für Lektionen
        muster = LEHRE["zwei" if gruppe in ZWEI else art]
    else:
        muster = ZWEI[gruppe] if gruppe in ZWEI else FRAGEN[gruppe][art][form % 2]
    return Frage(fx.Turn(muster.format(s=s).split(), antwort, None, {"wording": gruppe}),
                 gruppe, art)


def ziehe(art: str, rng) -> str:
    return str(rng.choice(ANTWORTEN[art]))


def lektion(namen: list[str], modus: str, rng, zwei: float = 0.5) -> Buch:
    """Drei Personen mit je zwei Angaben und eine Stadt; dann Fragen in geübter Formulierung."""
    b = Buch()
    teile, akten = [], []
    kette = rng.random() < zwei
    for i, p in enumerate(rng.choice(len(namen), 3, replace=False)):
        arten = [str(a) for a in rng.permutation(PERSON)[:2]]
        if i == 0 and kette and "stadt" not in arten:
            arten[0] = "stadt"
        fakten = [(a, ziehe(a, rng)) for a in arten]
        akten.append((namen[int(p)], fakten))
        b.fragen += [frage("gemerkt", a, namen[int(p)], o, int(rng.integers(3)))
                     for a, o in fakten]
        if i == 0:
            stadt = dict(fakten)["stadt"] if kette else ziehe("stadt", rng)
            land = ziehe("land", rng)
            teile.append([[einfacher_satz(stadt, stadt, "land", land, rng, 0.0) if modus == "frei"
                           else satz("land", stadt, land, int(rng.integers(2)))]])
            b.fragen.append(frage(str(rng.choice(list(ZWEI))), "land", namen[int(p)], land,
                                 2 * int(rng.random() < 1 / 3)) if kette
                            else frage("gemerkt", "land", stadt, land, int(rng.integers(3))))
    teile += [freier_text(g, rng, 0.0) if modus == "frei" else text(g, modus, rng)
              for g in gruppiert(akten, modus)]
    b.episoden = [e for i in rng.permutation(len(teile)) for e in teile[int(i)]]
    b.fragen = [b.fragen[int(i)] for i in rng.permutation(len(b.fragen))]
    for f in b.fragen:
        if rng.random() < 0.5:
            f.turn.said[:0] = EINLEITUNG[int(rng.integers(len(EINLEITUNG)))].split()
    return b


def welt(namen: list[str], modus: str, rng, fragen: int, lage: dict | None = None) -> Buch:
    """Alle ``namen`` mit fünf Angaben und alle Städte; ``fragen`` je Prüfung."""
    lage = lage or {c: ziehe("land", rng) for c in ANTWORTEN["stadt"]}
    akten = {n: {a: ziehe(a, rng) for a in PERSON} for n in namen}
    teile = [freier_text(g, rng, NEU) if modus == "frei" else text(g, modus, rng)
             for g in gruppiert([(n, list(f.items())) for n, f in akten.items()], modus)]
    teile += [[[einfacher_satz(c, c, "land", o, rng, NEU) if modus == "frei"
                else satz("land", c, o, int(rng.integers(2)))]] for c, o in lage.items()]
    b = Buch([e for i in rng.permutation(len(teile)) for e in teile[int(i)]])
    form = {(t.tags["wer"], a): t.tags["satzart"] for e in b.episoden for t in e
            for a in t.tags.get("arten", ())}
    fakten = [(a, n, o) for n, f in akten.items() for a, o in f.items()]
    fakten += [("land", c, o) for c, o in lage.items()]
    for g in EINFACH:
        wahl = rng.choice(len(fakten), min(fragen, len(fakten)), replace=False)
        b.fragen += [frage(g, *fakten[int(k)], form=i) for i, k in enumerate(wahl)]
        for f, k in zip(b.fragen[-len(wahl):], wahl, strict=True):
            f.satzart = form.get((fakten[int(k)][1], fakten[int(k)][0]))
    wahl = rng.permutation(len(namen))[:fragen]  # beide Formulierungen fragen dieselben Personen
    b.fragen += [frage(g, "land", namen[int(k)], lage[akten[namen[int(k)]]["stadt"]], 0)
                 for g in ZWEI for k in wahl]
    return b


def strom(founder: int, teil: int):
    return np.random.default_rng(np.random.SeedSequence([founder, 4711, teil]))


def lesewelt(founder: int, modus: str, anzahl: int, fragen: int) -> Buch:
    rng = strom(founder, 2)
    _, lesen = personen()
    namen = [lesen[int(i)] for i in rng.permutation(len(lesen))[:anzahl]]
    return welt(namen, modus, rng, fragen)


def punkte(fragen: list[Frage], gesagt: list[str]) -> dict:
    """Je Prüfung: Anteil richtig und Anteil der Antworten von der passenden Art."""
    out = {}
    for g in GRUPPEN:
        paare = [(f, a) for f, a in zip(fragen, gesagt, strict=True) if f.gruppe == g]
        out[g] = {"richtig": round(float(np.mean([a == f.turn.answer for f, a in paare])), 4),
                  "art": round(float(np.mean([a in ANTWORTEN[f.art] for f, a in paare])), 4),
                  "fragen": len(paare),
                  "je_form": [round(float(np.mean([a == f.turn.answer for f, a in paare[i::2]])), 4)
                              for i in (0, 1)]}  # Formulierung 0 und 1, abwechselnd gefragt
    # die Fragen in vertrauten Worten, getrennt nach der Satzform der Angabe
    for form in ("alt", "vorn", "doppelt", "neu"):
        paare = [(f, a) for f, a in zip(fragen, gesagt, strict=True)
                 if f.satzart == form and f.gruppe in ("gemerkt", "neu", "neu2", "neu3")]
        if paare:
            out["satz " + form] = {
                "richtig": round(float(np.mean([a == f.turn.answer for f, a in paare])), 4),
                "fragen": len(paare)}
    return out


if __name__ == "__main__":
    for m in ("zweier", "frei"):
        b = lektion(personen()[0], m, strom(0, 1), 1.0)
        print(f"--- {m}")
        for e in b.episoden:
            print("  ", " ".join(" ".join(t.said) for t in e))
        for f in b.fragen:
            print("   ?", f.gruppe, " ".join(f.turn.said), "->", f.turn.answer)
