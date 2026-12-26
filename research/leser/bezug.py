"""Wen meint "er" oder "sie"? Aus den Lektionen gelernt, ohne Pronomen- oder Namensliste.

Nur Kontrolle, keine zulässige Cadence-Erweiterung: wirkt außerhalb des Gleichgewichts
(Regelprüfung in CLAUDE.md).

Das Brain hält sonst den ganzen Text in einem Eintrag. Hier wird Satz für Satz gelesen, und vor
einem Satz ohne eigene Person werden die Namenswörter der gemeinten Person noch einmal gehört
("greta schneider sie trinkt bier ."). Der Eintrag hält dann genau Satz und Person; an Cadence
ändert sich nichts.

Gelernt wird aus den beantworteten Lektionsfragen durch Zählen. Der Satz mit der Antwort steht
fest; ein Wort der Frage, das dort fehlt, aber vorher im Text stand, wurde gemeint:

- ``traegt(w)``: wie oft ``w``, stand es vorher im Text und fehlt im Satz, gemeint war. Namen
  erreichen im gemischten Text etwa ein Drittel, "wohnt" null;
- ``passt``: wie wahrscheinlich die Wörter des Satzes sind, wenn ``w`` gemeint ist ("sie" bei
  "anna", "er" bei "paul"). Es zählen nur Satzwörter, deren Häufigkeit nachweislich davon
  abhängt, wer gemeint ist (``verraet``).

Arme: ``ganz`` (der Text als eine Episode wie bisher), ``letzte`` (die zuletzt erwähnte Person),
``gelernt`` (die zuletzt erwähnte, außer eine andere passt besser).
"""

from __future__ import annotations

from collections import Counter

import numpy as np
import texte as tx

fx = tx.fx
TRAEGT, DEUTLICH, ABHAENGIG = 0.3, 0.0, 2.0


class Bezug:
    def __init__(self, arm: str, merken=None) -> None:
        assert arm in ("ganz", "letzte", "gelernt")
        self.arm = arm
        self.merken = merken  # Modus frei: findet die Angaben (merken.py)
        self.da: Counter = Counter()  # Wort stand vorher im Text und fehlt im Antwortsatz
        self.gemeint: Counter = Counter()
        self.paar: Counter = Counter()
        self.satz: Counter = Counter()  # Grundhäufigkeit der Satzwörter über alle Gemeinten
        self.n = 0
        self._verraet: dict[str, bool] = {}

    def lerne(self, episoden: list, fragen: list) -> None:
        """Eine Lektion nach ihren Antworten. Liest Wörter, Merkzeichen und Lehrerantwort."""
        self._verraet = {}
        saetze = [(e, i, t) for e in episoden for i, t in enumerate(e)
                  if t.turn_at is not None or self.merken]
        for f in fragen:
            if f.gruppe != "gemerkt":
                continue
            treffer = [s for s in saetze if (f.turn.answer in s[2].said if self.merken
                                             else s[2].said[s[2].turn_at] == f.turn.answer)]
            if len(treffer) != 1:
                continue
            e, i, t = treffer[0]
            satz, frage = set(t.said), set(f.turn.said)
            for w in {w for vor in e[:i] for w in vor.said} - satz:
                self.da[w] += 1
                if w in frage:
                    self.gemeint[w] += 1
                    self.paar.update((p, w) for p in satz)
                    self.satz.update(satz)
                    self.n += 1

    def traegt(self, w: str) -> bool:
        return self.da[w] >= 3 and self.gemeint[w] >= TRAEGT * self.da[w]

    def verraet(self, p: str) -> bool:
        """Hängt das Satzwort ``p`` davon ab, wer gemeint ist? Chi-Quadrat je Wort der Gemeinten:
        um 1 bei Zufall ("trinkt"), weit darüber bei "er" und "sie"."""
        if p not in self._verraet:
            grund = self.satz[p] / max(self.n, 1)
            wert = [(self.paar[p, w] - n * grund) ** 2 / (n * grund * (1 - grund))
                    for w, n in self.gemeint.items() if n >= 3] if 0 < grund < 1 else []
            self._verraet[p] = len(wert) >= 5 and float(np.mean(wert)) > ABHAENGIG
        return self._verraet[p]

    def passt(self, person: tuple[str, ...], satz: list[str]) -> float:
        """Log-Verhältnis zur Grundhäufigkeit über die verräterischen Satzwörter."""
        wert = 0.0
        for p in set(satz):
            if self.verraet(p):
                grund = self.satz[p] / self.n
                for w in person:
                    wert += float(np.log((self.paar[p, w] + grund)
                                         / ((self.gemeint[w] + 1.0) * grund)))
        return wert

    def lies(self, episode: list) -> list[list]:
        """Der Text als Episoden, wie das Brain sie hört."""
        if self.arm == "ganz":
            return [episode]
        if self.merken:  # jede gefundene Angabe wird ein Satz mit selbst gesetztem Merkzeichen
            episode = [fx.Turn([*worte, angabe], None, len(worte), t.tags)
                       for t in episode for worte, angabe in self.merken.zerlege(t)]
        out, personen = [], []
        for t in episode:
            eigene = tuple(w for w in t.said if self.traegt(w))
            if t.turn_at is None:
                out.append([t])
                continue
            vor: tuple[str, ...] = ()
            if not eigene and personen:
                eigene = vor = personen[-1]
                if self.arm == "gelernt":
                    wert = {p: self.passt(p, t.said) for p in personen}
                    beste = max(wert, key=lambda p: wert[p])
                    if wert[beste] > wert[vor] + DEUTLICH:
                        eigene = vor = beste
            if eigene:
                personen = [p for p in personen if p != eigene] + [eigene]
            out.append([fx.Turn(list(vor) + t.said, None, t.turn_at + len(vor), t.tags)])
        return out


def genau(episoden: list) -> float | None:
    """Anteil der Personensätze ohne eigenen Namen, vor denen die richtige Person steht."""
    hit = [" ".join(e[0].said).startswith(e[0].tags["wer"] + " ") for e in episoden
           if len(e) == 1 and "wer" in e[0].tags
           and ({"er", "sie"} & set(e[0].said) or e[0].said[0] == "und")]
    return round(float(np.mean(hit)), 4) if hit else None
