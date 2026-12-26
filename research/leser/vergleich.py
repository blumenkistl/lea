"""Vergleichslerner auf denselben Lektionen, Texten und Fragen wie ``leser.py`` (braucht torch).

- ``textsuche``: BM25 über die Sätze (im Modus ``pronomen`` mit dem Text davor, wie die Einträge
  des Brains); gesagt wird die Angabe des besten Treffers. Lernt nichts.
- ``suche_transformer``: BM25 holt die drei besten Episoden, ein Transformer liest sie und
  antwortet; geübt auf den Lektionen des Brains (im selben Vorrat stehen 100 Lektionen).
- ``buch_transformer``: ohne Nachschlagen. Übt die Sätze der Lesewelt in vielen Durchgängen und
  dazu eine Lektionswelt mit Fragen, in der die Städte wie in der Lesewelt liegen.

Transformer: zwei Schichten, Breite so, dass die Parameterzahl der des Brains am nächsten ist.

Runde 2: ``textsuche_vektoren`` und ``suche_transformer`` suchen mit demselben weichen
Wortvergleich wie das Brain (hier addiert, ohne die Gleichstand-Regel), und der Transformer hört
dieselben Bedeutungskanäle. Runde 3: mit ``_bezug`` im Namen lesen sie die Texte so, wie bezug.py
sie nach denselben Lektionen für das Brain auflöst.
    .venv/bin/python vergleich.py --founders 0 1 --jobs 4 --out ergebnisse.jsonl
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import bedeutung as bd
import bezug as bz
import texte as tx

K = 3
fx = tx.fx


class Suche:
    """BM25 (k1 1.5, b 0.75) mit stets positivem idf."""

    def __init__(self, texte: list[list[str]], vektoren=None) -> None:
        self.vektoren = vektoren
        self.n = len(texte)
        laenge = np.array([len(t) for t in texte], float)
        norm = 1.5 * (0.25 + 0.75 * laenge / laenge.mean())
        self.posten: dict[str, tuple[list[int], list[float]]] = {}
        for d, t in enumerate(texte):
            for w, c in Counter(t).items():
                ids, tf = self.posten.setdefault(w, ([], []))
                ids.append(d)
                tf.append(c * 2.5 / (c + norm[d]))

    def wort(self, w: str) -> tuple[list[int], np.ndarray]:
        ids, tf = self.posten[w]
        return ids, np.log(1 + (self.n - len(ids) + 0.5) / (len(ids) + 0.5)) * np.array(tf)

    def punkte(self, frage: list[str]) -> np.ndarray:
        s = np.zeros(self.n)
        for w in frage:
            if w in self.posten:
                ids, g = self.wort(w)
                s[ids] += g
            elif self.vektoren is not None and self.vektoren.traegt(w):
                nah = np.zeros(self.n)  # je Text das ähnlichste Wort darin
                for v in self.posten:
                    a = self.vektoren.aehnlich(w, v)
                    if a > 0:
                        ids, g = self.wort(v)
                        nah[ids] = np.maximum(nah[ids], a * g)
                s += nah
        return s


def momente(ctl, lex):
    """``ctl.Moments`` für Wörter mit Hash- und Bedeutungskanälen."""
    class Momente(ctl.Moments):
        def __init__(self) -> None:
            super().__init__(lex)
            weit = np.full((len(self.codes), fx.ON + bd.AN), self.inputs, dtype=np.int64)
            weit[:, : fx.ON] = self.codes
            self.codes = weit

        def id(self, word: str) -> int:
            i = self.ids.get(word)
            if i is None:
                i = self.ids[word] = self.count
                k = lex.kanaele(word)
                self.codes[i, : len(k)] = k
                self.count += 1
            return i
    return Momente()


def woerter(episode: list) -> list[str]:
    return [w for t in episode for w in t.said]


def textsuche(buch: tx.Buch, vektoren=None) -> tuple[list[str], dict]:
    docs, angaben = [], []
    for e in buch.episoden:
        for i, t in enumerate(e):
            if t.turn_at is not None:
                docs.append(woerter(e[: i + 1]))
                angaben.append(t.said[t.turn_at])
    s = Suche(docs, vektoren)
    return [angaben[int(np.argmax(s.punkte(f.turn.said)))] for f in buch.fragen], {"parameter": 0}


def zeile(mo, episoden: list, frage) -> tuple[list[int], list[int]]:
    ids, labels = [], []
    for t in [t for e in episoden for t in e] + [frage]:
        a, b = mo.turn(t)
        ids, labels = ids + a, labels + b
    return ids, labels


def aufgeloest(buch, lehre) -> None:
    """Lernt den Bezug aus den Lektionen und ersetzt alle Texte durch die aufgelösten."""
    bezug = bz.Bezug("gelernt")
    for b in lehre:
        bezug.lerne(b.episoden, b.fragen)
    for b in [buch, *lehre]:
        b.episoden = [teil for e in b.episoden for teil in bezug.lies(e)]


def suche_transformer(buch, founder, modus, lektionen, ctl, lex, breite, minuten, bezug):
    mo, rng = momente(ctl, lex), tx.strom(founder, 1)
    namen = tx.personen()[0]
    lehre = [tx.lektion(namen, modus, rng) for _ in range(lektionen)]
    if bezug:
        aufgeloest(buch, lehre)
    items = []
    for a in range(0, len(lehre), 100):
        docs = [(i, e) for i, b in enumerate(lehre[a:a + 100]) for e in b.episoden]
        texte = [woerter(e) for _, e in docs]
        s = Suche(texte, lex.vektoren)
        eigen = np.array([i for i, _ in docs])
        zeichen = [" ".join(t) for t in texte]
        for i, b in enumerate(lehre[a:a + 100]):
            # Personen und Städte haben in jeder Lektion andere Angaben: fremde Sätze über die
            # Gefragten (Vor- und Nachname, erzählte Stadt) würden der Lektion widersprechen
            staedte = {t.said[t.turn_at - 3] for e in b.episoden for t in e
                       if t.tags.get("art") == "land"}
            for f in b.fragen:
                q = " ".join(f.turn.said)
                gemeint = [n for n in b_namen(b) if n in q] + sorted(staedte)
                fremd = np.array([eigen[d] != i and any(g in zeichen[d] for g in gemeint)
                                  for d in range(len(docs))])
                p = np.where(fremd, -np.inf, s.punkte(f.turn.said))
                top = sorted(np.argsort(-p, kind="stable")[:K])
                items.append(zeile(mo, [docs[int(d)][1] for d in top], f.turn))
    learner = ctl.Learner("transformer", breite, lex, founder, ctl.RATE)
    fit = ctl.fit(learner, mo, items, 64, np.random.default_rng(founder), 100, 60 * minuten)
    s = Suche([woerter(e) for e in buch.episoden], lex.vektoren)
    rows = []
    for f in buch.fragen:
        top = sorted(np.argsort(-s.punkte(f.turn.said), kind="stable")[:K])
        rows.append(zeile(mo, [buch.episoden[int(d)] for d in top], f.turn))
    return sage(learner, mo, rows, lex), {"parameter": ctl.count(learner.net), "training": fit}


def b_namen(b: tx.Buch) -> set[str]:
    vor = set(tx.FRAUEN + tx.MAENNER)
    out = set()
    for e in b.episoden:
        for t in e:
            out |= {f"{v} {n}" for v, n in zip(t.said, t.said[1:]) if v in vor}
    return out


def buch_transformer(buch, founder, modus, ctl, lex, breite, minuten):
    mo, rng = momente(ctl, lex), tx.strom(founder, 3)
    lage = {e[0].said[e[0].turn_at - 3]: e[0].said[e[0].turn_at]
            for e in buch.episoden if e[0].tags.get("art") == "land"}
    assert set(lage) == set(tx.ANTWORTEN["stadt"])
    namen = tx.personen()[0]
    lehre = tx.welt(namen, modus, rng, 10**9, lage)
    items = []
    for e in buch.episoden + lehre.episoden:
        for i, t in enumerate(e):
            if t.turn_at is not None:  # der Satz bis zur Angabe, die Angabe ist die Antwort
                vor = zeile(mo, [], fx.Turn(t.said[: t.turn_at], t.said[t.turn_at]))
                davor = zeile(mo, [e[:i]], fx.Turn([], t.said[t.turn_at]))
                items.append((davor[0][:-2] + vor[0], davor[1][:-2] + vor[1]))
    items += [zeile(mo, [], f.turn) for f in lehre.fragen
              if f.gruppe in ("gemerkt", "zwei", "zwei_klar")]
    learner = ctl.Learner("transformer", breite, lex, founder, ctl.RATE)
    fit = ctl.fit(learner, mo, items, 128, np.random.default_rng(founder), 1000, 60 * minuten)
    return (sage(learner, mo, [zeile(mo, [], f.turn) for f in buch.fragen], lex),
            {"parameter": ctl.count(learner.net), "training": fit})


def sage(learner, mo, rows, lex) -> list[str]:
    out = []
    for r in rows:
        x, _ = mo.batch([r])
        out.append(lex.answers[int(learner.said(x, [len(r[0]) - 1])[0])])
    return out


def run(lerner, founder, modus, personen, fragen, lektionen, ziel, minuten) -> dict:
    lex, buch = bd.Lexikon(bd.Vektoren()), tx.lesewelt(founder, modus, personen, fragen)
    t0 = time.perf_counter()
    if lerner.startswith("textsuche"):
        if lerner.endswith("bezug"):
            rng = tx.strom(founder, 1)
            aufgeloest(buch, [tx.lektion(tx.personen()[0], modus, rng) for _ in range(lektionen)])
        gesagt, extra = textsuche(buch, lex.vektoren if "vektoren" in lerner else None)
    else:
        import encyclopedia_controls as ctl
        import torch
        torch.set_num_threads(2)
        breite = ctl.matched_width("transformer", ziel, lex.inputs, lex.actions)
        if lerner.startswith("suche_transformer"):
            gesagt, extra = suche_transformer(buch, founder, modus, lektionen, ctl, lex, breite,
                                              minuten, lerner.endswith("bezug"))
        else:
            gesagt, extra = buch_transformer(buch, founder, modus, ctl, lex, breite, minuten)
    return {"lerner": lerner, "founder": founder, "modus": modus, "personen": personen,
            "lektionen": lektionen, **extra, "punkte": tx.punkte(buch.fragen, gesagt),
            "sekunden": round(time.perf_counter() - t0, 1)}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--lerner", nargs="+",
                   default=["textsuche", "textsuche_vektoren", "suche_transformer"])
    p.add_argument("--founders", type=int, nargs="+", default=[0, 1, 2, 3, 4, 5])
    p.add_argument("--modi", nargs="+", default=["satz"])
    p.add_argument("--personen", type=int, default=200)
    p.add_argument("--fragen", type=int, default=200)
    p.add_argument("--lektionen", type=int, default=2000)
    p.add_argument("--parameter", type=int, default=537436, help="Parameterzahl des Brains")
    p.add_argument("--minuten", type=float, default=10.0, help="Übungszeit je Transformer")
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    with a.out.open("a") as sink, ProcessPoolExecutor(
            a.jobs, mp_context=multiprocessing.get_context("spawn")) as pool:
        jobs = [pool.submit(run, lern, f, m, a.personen, a.fragen, a.lektionen, a.parameter,
                            a.minuten) for lern in a.lerner for m in a.modi for f in a.founders]
        for done in as_completed(jobs):
            row = done.result()
            print(json.dumps(row, ensure_ascii=False), flush=True)
            sink.write(json.dumps(row, ensure_ascii=False) + "\n")
            sink.flush()


if __name__ == "__main__":
    main()
