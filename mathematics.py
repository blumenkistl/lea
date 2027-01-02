"""Write the category ``knowledge/mathematics``: tables, shapes, units and terms.

    .venv/bin/python mathematics.py

Lea remembers these results; she does not calculate (for that see ``reckoning.py``). She finds a
sentence by its words and not by their order. So a result is written the other way than its operands
(3 mal 4 ist zwölf, drei mal vier ist 12): otherwise "2 mal 6" would also be found in "3 mal 2 ist
6". For the same reason a number times itself is told as a square, and a wording such as "hat",
which many questions use, is kept out of the sentences.
"""

from __future__ import annotations

from collections import Counter

from knowledge import write

SMALL = """null eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn
fünfzehn sechzehn siebzehn achtzehn neunzehn""".split()
TENS = "- - zwanzig dreißig vierzig fünfzig sechzig siebzig achtzig neunzig".split()


def spoken(n: int) -> str:
    if n < 20:
        return SMALL[n]
    if n >= 100:
        rest = n % 100
        return ("ein" if n < 200 else SMALL[n // 100]) + "hundert" + (spoken(rest) if rest else "")
    ones = n % 10
    return ("" if not ones else ("ein" if ones == 1 else SMALL[ones]) + "und") + TENS[n // 10]


def fact(topic: str, sentence: str, *questions: str) -> dict:
    answer = sentence.split("*")[1].split()[0]
    return {"topic": topic, "sentence": sentence, "questions": list(questions), "answer": answer}


def tables() -> list[dict]:
    out = []
    pairs = sorted(((a, b) for a in range(2, 11) for b in range(a + 1, 11)), key=lambda p: p[0] * p[1])
    jobs = ([("times", "mal", a, b, a * b, True) for a, b in pairs]
            + [("plus", "plus", a, b, a + b, True) for a, b in pairs]
            + [("minus", "minus", b, a, b - a, False) for a, b in pairs]
            + [("divided", "geteilt durch", a * b, a, b, False) for a, b in pairs]
            + [("divided", "geteilt durch", a * b, b, a, False) for a, b in pairs])
    for topic, sign, a, b, result, either_order in jobs:
        for left, right, value in ((str(a), str(b), spoken(result)),
                                   (spoken(a), spoken(b), str(result))):
            other = (right, left) if either_order else (left, right)
            out.append(fact(topic, f"{left} {sign} {right} ist *{value} .",
                            f"Was ist {left} {sign} {right} ?",
                            f"Wie viel ist {other[0]} {sign} {other[1]} ?"))
    for n in range(2, 21):
        out += [fact("square", f"Das Quadrat von {n} ist *{spoken(n * n)} .",
                     f"Was ist das Quadrat von {n} ?", f"Wie groß ist das Quadrat von {n} ?"),
                fact("root", f"Die Wurzel aus {n * n} ist *{spoken(n)} .",
                     f"Was ist die Wurzel aus {n * n} ?", f"Wie groß ist die Wurzel aus {n * n} ?"),
                fact("double", f"Das Doppelte von {n} ist *{spoken(2 * n)} .",
                     f"Was ist das Doppelte von {n} ?", f"Wie groß ist das Doppelte von {n} ?"),
                fact("half", f"Die Hälfte von {2 * n} ist *{spoken(n)} .",
                     f"Was ist die Hälfte von {2 * n} ?", f"Wie groß ist die Hälfte von {2 * n} ?")]
    primes = [n for n in range(2, 102) if all(n % d for d in range(2, n))]
    out += [fact("prime", f"Die nächste Primzahl nach {a} ist *{spoken(b)} .",
                 f"Was ist die nächste Primzahl nach {a} ?", f"Welche Primzahl kommt nach {a} ?")
            for a, b in zip(primes, primes[1:], strict=False)]
    return out


def roman(n: int) -> str:
    out = ""
    for value, sign in ((100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"),
                        (4, "IV"), (1, "I")):
        while n >= value:
            out, n = out + sign, n - value
    return out


SHAPES = {"Dreieck": 3, "Viereck": 4, "Fünfeck": 5, "Sechseck": 6, "Siebeneck": 7, "Achteck": 8,
          "Neuneck": 9, "Zehneck": 10, "Zwölfeck": 12}
SOLIDS = {"Würfel": (8, 12, 6), "Quader": (8, 12, 6), "Tetraeder": (4, 6, 4),
          "Oktaeder": (6, 12, 8), "Dodekaeder": (20, 30, 12), "Ikosaeder": (12, 30, 20)}
UNITS = [("Eine Stunde", 60, "Minuten"), ("Eine Minute", 60, "Sekunden"), ("Ein Tag", 24, "Stunden"),
         ("Eine Woche", 7, "Tage"), ("Ein Jahr", 12, "Monate"), ("Ein Kilometer", 1000, "Meter"),
         ("Ein Meter", 100, "Zentimeter"), ("Ein Zentimeter", 10, "Millimeter"),
         ("Ein Kilogramm", 1000, "Gramm"), ("Eine Tonne", 1000, "Kilogramm"),
         ("Ein Liter", 1000, "Milliliter"), ("Ein Jahrzehnt", 10, "Jahre"),
         ("Ein Jahrhundert", 100, "Jahre"), ("Ein Jahrtausend", 1000, "Jahre"),
         ("Ein Dutzend", 12, "Stück"), ("Ein Hektar", 10000, "Quadratmeter")]
ZEROS = {"Hundert": 2, "Tausend": 3, "Million": 6, "Milliarde": 9, "Billion": 12, "Billiarde": 15,
         "Trillion": 18}
TERMS = [("das Ergebnis einer Addition", "Summe"), ("das Ergebnis einer Subtraktion", "Differenz"),
         ("das Ergebnis einer Multiplikation", "Produkt"), ("das Ergebnis einer Division", "Quotient"),
         ("die obere Zahl in einem Bruch", "Zähler"), ("die untere Zahl in einem Bruch", "Nenner"),
         ("die längste Seite im rechtwinkligen Dreieck", "Hypotenuse"),
         ("eine kurze Seite im rechtwinkligen Dreieck", "Kathete"),
         ("den Abstand vom Mittelpunkt zum Kreisrand", "Radius"),
         ("den doppelten Radius", "Durchmesser"), ("die Länge des Kreisrands", "Umfang"),
         ("die Zahl aus Kreisumfang geteilt durch Durchmesser", "Pi"),
         ("ein Viereck mit vier gleichen Seiten und rechten Winkeln", "Quadrat"),
         ("ein Dreieck mit drei gleichen Seiten", "gleichseitig"),
         ("ein Dreieck mit zwei gleichen Seiten", "gleichschenklig"),
         ("einen Winkel kleiner als 90 Grad", "spitz"), ("einen Winkel größer als 90 Grad", "stumpf"),
         ("eine nur durch sich selbst teilbare Zahl", "Primzahl"),
         ("eine durch zwei teilbare Zahl", "gerade"),
         ("Geraden ohne gemeinsamen Schnittpunkt", "parallel"),
         ("die Wissenschaft von den Formen", "Geometrie"),
         ("die Wissenschaft vom Zufall", "Stochastik"), ("das Rechnen mit Buchstaben", "Algebra")]


def others() -> list[dict]:
    out = [fact("corners", f"Die Anzahl der Ecken bei einem {s} ist *{spoken(n)} .",
                f"Wie viele Ecken hat ein {s} ?", f"Was ist die Anzahl der Ecken bei einem {s} ?")
           for s, n in [*SHAPES.items(), *((s, c[0]) for s, c in SOLIDS.items())]]
    for i, part in ((1, "Kanten"), (2, "Flächen")):
        out += [fact("solids", f"Die Anzahl der {part} bei einem {s} ist *{spoken(c[i])} .",
                     f"Wie viele {part} hat ein {s} ?",
                     f"Was ist die Anzahl der {part} bei einem {s} ?") for s, c in SOLIDS.items()]
    out += [fact("angles", f"Die Winkelsumme bei einem {s} ist *{180 * (n - 2)} Grad .",
                 f"Was ist die Winkelsumme bei einem {s} ?", f"Wie groß ist die Winkelsumme bei einem {s} ?")
            for s, n in SHAPES.items()]
    for whole, n, part in UNITS:
        small = whole[0].lower() + whole[1:]
        out.append(fact("units", f"{whole} sind *{n} {part} .", f"Wie viele {part} hat {small} ?",
                        f"Wie viele {part} sind {small} ?"))
    out += [fact("zeros", f"Die Anzahl der Nullen bei der Zahl {s} ist *{spoken(n)} .",
                 f"Wie viele Nullen hat die Zahl {s} ?",
                 f"Was ist die Anzahl der Nullen bei der Zahl {s} ?") for s, n in ZEROS.items()]
    out += [fact("roman", f"Die römische Zahl {roman(n)} bedeutet *{n} .",
                 f"Was bedeutet die römische Zahl {roman(n)} ?",
                 f"Wie viel bedeutet die römische Zahl {roman(n)} ?")
            for n in [*range(1, 21), 30, 40, 50, 60, 70, 80, 90, 100]]
    out += [fact("terms", f"{what[0].upper() + what[1:]} nennt man *{name} .",
                 f"Wie nennt man {what} ?", f"Sag mir : wie nennt man {what} ?") for what, name in TERMS]
    return out


if __name__ == "__main__":
    facts = [*others(), *tables()]
    write("mathematics", "Mathematik", facts, "generated by mathematics.py")
    print(len(facts), "facts,", len({f["answer"] for f in facts}), "answers")
    print(dict(Counter(f["topic"] for f in facts)))
