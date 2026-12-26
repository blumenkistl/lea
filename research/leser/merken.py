"""Welche Wörter eines Satzes sind eine Angabe, die man sich merken muss?

Nur Kontrolle, keine zulässige Cadence-Erweiterung: wirkt außerhalb des Gleichgewichts
(Regelprüfung in CLAUDE.md).

Bis Runde 3 stand vor jeder Angabe ein Merkzeichen im Text. Im Modus ``frei`` fehlt es. Hier lernt
ein einzelnes Neuron (Delta-Regel, Summe über Merkmale) aus den beantworteten Lektionsfragen: Kommt
die Antwort in genau einem Satz vor, war sie dort die Angabe. Merkmale einer Stelle: das Wort, sein
Vorgänger und Nachfolger, die übrigen Wörter des Satzes.

``zerlege`` macht aus einem Satz je Angabe ein Stück; das Brain hört dann die Wörter des Stücks,
gibt sich selbst das Merkzeichen und hört die Angabe. Ein Satz ohne Angabe ergibt nichts.

Arme: ``orakel`` (die wahren Stellen, die Obergrenze), ``letztes`` (stets das letzte Wort),
``wort`` (nur das Wort selbst als Merkmal), ``gelernt``.
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np

RATE = 0.2


class Merken:
    def __init__(self, arm: str) -> None:
        assert arm in ("orakel", "letztes", "wort", "gelernt")
        self.arm = arm
        self.w: defaultdict = defaultdict(float)

    def merkmale(self, said: list[str], i: int) -> list[tuple]:
        out = [("grund",), ("wort", said[i])]
        if self.arm == "gelernt":
            out.append(("vor", said[i - 1] if i else ""))
            out.append(("nach", said[i + 1] if i + 1 < len(said) else ""))
            out += [("satz", w) for w in sorted(set(said[:i] + said[i + 1:]))]
        return out

    def wert(self, said: list[str], i: int) -> float:
        return float(1 / (1 + np.exp(-sum(self.w.get(m, 0.0) for m in self.merkmale(said, i)))))

    def lerne(self, episoden: list, fragen: list) -> None:
        if self.arm in ("orakel", "letztes"):
            return
        saetze = [t.said for e in episoden for t in e]
        ziel: list[set[int]] = [set() for _ in saetze]
        unklar: set[int] = set()
        for antwort in {f.turn.answer for f in fragen}:
            wo = [(k, i) for k, s in enumerate(saetze) for i, w in enumerate(s) if w == antwort]
            if len(wo) == 1:
                ziel[wo[0][0]].add(wo[0][1])
            else:  # mehrere Sätze nennen das Wort: welcher gemeint war, verrät die Antwort nicht
                unklar |= {k for k, _ in wo}
        for k, said in enumerate(saetze):
            if k in unklar:
                continue
            for i in range(len(said)):
                fehler = (i in ziel[k]) - self.wert(said, i)
                for m in self.merkmale(said, i):
                    self.w[m] += RATE * fehler

    def stellen(self, turn) -> list[int]:
        said = turn.said
        if self.arm == "orakel":
            return list(turn.tags.get("werte", ()))
        if self.arm == "letztes":
            return [max(i for i, w in enumerate(said) if w not in ".?!")]
        return [i for i in range(len(said)) if self.wert(said, i) > 0.5]

    def zerlege(self, turn) -> list[tuple[list[str], str]]:
        """(Wörter ohne die Angabe, Angabe) je Angabe; mehrere Angaben teilen den Satz nach jeder."""
        orte, out, anfang = self.stellen(turn), [], 0
        for n, i in enumerate(orte):
            ende = len(turn.said) if n == len(orte) - 1 else i + 1
            out.append((turn.said[anfang:i] + turn.said[i + 1:ende], turn.said[i]))
            anfang = ende
        return out


def guete(merken: Merken, episoden: list) -> dict:
    """Anteil der Sätze, deren Angaben genau getroffen sind, je Satzform."""
    hit = defaultdict(list)
    for e in episoden:
        for t in e:
            form = t.tags.get("satzart") or "ohne Angabe"
            hit[form].append(merken.stellen(t) == list(t.tags.get("werte", ())))
    return {f: round(float(np.mean(v)), 4) for f, v in hit.items()}
