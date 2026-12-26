"""Wortbedeutung aus fertigen Vektoren (vektoren.npz) für den Leser-Prototyp.

Nur Kontrolle, keine zulässige Cadence-Erweiterung: wirkt außerhalb des Gleichgewichts
(Regelprüfung in CLAUDE.md).

Zwei getrennte Teile, einzeln schaltbar:

1. ``Lexikon``: ein Wort wird als Hash-Code (5 von 256 Kanälen, seine Identität) und zusätzlich
   als Bedeutungscode gehört (die 5 stärksten von 256 festen Zufallsrichtungen seines Vektors).
   Ähnliche Wörter teilen Bedeutungskanäle.
2. ``weiches_nachschlagen``: Cadences Langzeiteinträge vergleichen Wörter exakt, und ein Wort,
   das kein Eintrag enthält, zählt nichts. Hier zählt ein Wort, das auch in den Lektionen nie
   vorkam (``texte.gehoert``), bei einem Eintrag so viel wie das ähnlichste Wort darin:
   Ähnlichkeit mal dessen Seltenheitsgewicht. Gleichstand-Regel (Runde 3): zuerst entscheiden
   die bekannten Inhaltswörter der Frage exakt, die Bedeutung nur unter gleich guten Einträgen,
   zuletzt der jüngere. In Runde 2 wurde addiert, und "genau" überstimmte "trinkt". Sehr häufige
   Wörter (Rang unter ``RANG``: "in", "die", "was") entscheiden im ersten Schritt nicht mit und
   haben keine Bedeutung im zweiten.

Die Bibliothek bleibt unverändert: ``_turn_slots`` wird nur am einzelnen Gedächtnis ersetzt.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import texte as tx

fx = tx.fx
KANAELE, AN = 256, 5
SCHWELLE, RANG = 0.35, 300  # gewählt auf den Foundern 100 und 101, Prüfungen neu und synonym


class Vektoren:
    def __init__(self, schwelle: float = SCHWELLE, rang: int = RANG) -> None:
        z = np.load(Path(__file__).with_name("vektoren.npz"))
        v = z["vektoren"].astype(float)
        self.index = {str(w): i for i, w in enumerate(z["woerter"])}
        self.rang = {str(w): int(r) for w, r in zip(z["woerter"], z["rang"], strict=True)}
        self.v = v / np.linalg.norm(v, axis=1, keepdims=True)
        self.schwelle, self.minrang = schwelle, rang
        self.gehoert = tx.gehoert()
        self._paare: dict[tuple[str, str], float] = {}
        richtung = np.random.default_rng(311).normal(size=(v.shape[1], KANAELE))
        mitte = v - v.mean(0)
        self.code = np.sort(np.argsort(-(mitte @ richtung), axis=1)[:, :AN], axis=1)

    def traegt(self, wort: str) -> bool:
        return wort not in self.gehoert and self.rang.get(wort, -1) >= self.minrang

    def aehnlich(self, a: str, b: str) -> float:
        """Kosinus, 0 unter der Schwelle oder ohne Vektor."""
        s = self._paare.get((a, b))
        if s is None:
            i, j = self.index.get(a), self.index.get(b)
            s = 0.0 if i is None or j is None else float(self.v[i] @ self.v[j])
            s = self._paare[(a, b)] = s if s >= self.schwelle else 0.0
        return s


class Lexikon(fx.Lexicon):
    def __init__(self, vektoren: Vektoren) -> None:
        super().__init__(tx.lexikon().answers)
        self.vektoren = vektoren

    @property
    def inputs(self) -> int:
        return fx.WIDTH + 1 + KANAELE

    def kanaele(self, wort: str) -> list[int]:
        out = [int(k) for k in fx.form(wort)]
        i = self.vektoren.index.get(wort)
        return out if i is None else out + [fx.WIDTH + 1 + int(k) for k in self.vektoren.code[i]]

    def moment(self, wort: str | None) -> np.ndarray:
        if wort is None:
            return np.zeros(self.inputs)
        x = self._moments.get(wort)
        if x is None:
            x = np.zeros(self.inputs)
            x[[fx.WIDTH] if wort == fx.TURN else self.kanaele(wort)] = 1.0
            self._moments[wort] = x
        return x


def weiches_nachschlagen(brain, lex: fx.Lexicon, vektoren: Vektoren) -> None:
    kept = brain.longterm
    exakt = kept._turn_slots
    wort_von: dict[int, str] = {}
    code_wort = {}
    for w in tx.wortschatz():
        code = np.asarray(brain.message.code(lex.moment(w)[None])[0], dtype=np.uint8).tobytes()
        assert code_wort.setdefault(code, w) == w, f"gleicher Code: {w}, {code_wort[code]}"

    def wort(e: int) -> str:
        if e not in wort_von:
            wort_von[e] = code_wort[np.asarray(kept._codes[e], dtype=np.uint8).tobytes()]
        return wort_von[e]

    def turn_slots(row: int, cue: np.ndarray) -> list[int]:
        postings = kept._postings[row]
        fremd = [wort(int(e)) for e in cue if int(e) not in postings]
        fremd = [w for w in fremd if vektoren.traegt(w)]
        gewicht = kept.weights(row, cue)
        if not fremd or not gewicht.any():
            return exakt(row, cue)
        gewicht = gewicht * (gewicht >= kept.distinct * gewicht.max() - 1e-12)
        punkte: dict[int, float] = {}
        inhalt: dict[int, float] = {}  # derselbe Wert ohne die sehr häufigen Wörter
        for e, g in zip(cue, gewicht, strict=True):
            if g > 0:
                haeufig = 0 <= vektoren.rang.get(wort(int(e)), -1) < vektoren.minrang
                for slot in postings[int(e)]:
                    punkte[slot] = punkte.get(slot, 0.0) + float(g)
                    inhalt[slot] = inhalt.get(slot, 0.0) + (0.0 if haeufig else float(g))
        punkte = {s: p for s, p in punkte.items() if p >= kept.match * gewicht.sum() - 1e-9}
        alle = np.fromiter(postings, dtype=np.int64)
        seltenheit = dict(zip(alle.tolist(), kept.weights(row, alle).tolist(), strict=True))
        nah = [{e: s * seltenheit[e] for e in seltenheit
                if (s := vektoren.aehnlich(w, wort(e))) > 0} for w in fremd]
        if not punkte:
            return exakt(row, cue)
        voll = max(inhalt[s] for s in punkte)
        punkte = {s: sum(max((n.get(e, 0.0) for e in kept._members[row][s].tolist()), default=0.0)
                         for n in nah) for s in punkte if inhalt[s] >= voll - 1e-9}
        # der jüngste der besten Einträge, danach die Kette wie in der Bibliothek
        hoch = max(punkte.values())
        slots = [max((s for s, p in punkte.items() if p >= hoch - 1e-9),
                     key=lambda s: kept.stamps[row, s])]
        for _ in range(1, max(kept.heads, 2)):
            slots.append(kept._rest(row, slots, cue))
        kette = [s for s in slots if s >= 0][::-1]
        return (kette + [-1] * len(slots))[: kept.heads]

    kept._turn_slots = turn_slots
