"""Handbeispiel zweier Becher von Hand: Zweig-Aufzählung über alle Souvenir-Entscheidungen, exakt in Brüchen.

Zwei Becher, fünf Ausgaben zu festen Zeiten (0, 1, 16, 17, 19 min), Gebrauch 10 min, Spülzeit 4 min, Fassung 1 (ein Becher je Gang); Rückgaben und Spülenden
bei festen Zeiten, nur das Souvenir ist zufällig. Von Hand: vier Zweige (Rückgabe von A bei 10 min, von B bei 11 min):
  keiner behält (Wahrscheinlichkeit (1−q)²): A sauber ab 14, B ab 18; Ausgabe 16 bedient, 17 entgeht, 19 bedient       -> 1 entgangen
  nur A behält (q(1−q)):                     B sauber ab 15; Ausgabe 16 bedient, 17 und 19 entgehen                    -> 2
  nur B behält (q(1−q)):                     A sauber ab 14; Ausgabe 16 bedient, 17 und 19 entgehen                    -> 2
  beide behalten (q²):                       Ausgaben 16, 17, 19 entgehen                                              -> 3
Erwartung (1−q)² + 4q(1−q) + 3q² = 1 + 2q. Erwartete Souvenir-Becher: jede der vier Rückgaben (10, 11 und die Rückgaben der Ausgaben 16, 17, 19, soweit bedient) zählt."""

from __future__ import annotations

from fractions import Fraction

ANFRAGEN = (0, 1, 16, 17, 19)
N, GEBRAUCH, SPUELEN = 2, 10, 4


def erwartung(anfragen, n, gebrauch, spuel, q):
    """Exakte Erwartung über alle Souvenir-Entscheidungen. Ein Spüler mit Fassung 1, Zeiten fest, Ereignisse in Zeitreihenfolge (Spülende, Rückgabe, Ausgabe;
    keine Gleichzeitigkeit in den Beispielen). Rückgabe (erwartete entgangene Ausgaben, erwartete Souvenir-Becher, erwartete Zahl der Rückgaben) als Brüche."""
    q = Fraction(q)

    def rekursiv(offen, sauber, in_gebrauch, wasch_ende, schmutzig):
        kandidaten = []
        if offen:
            kandidaten.append((offen[0], 2, "ausgabe"))
        for rz in in_gebrauch:
            kandidaten.append((rz, 1, "rueck"))
        if wasch_ende is not None:
            kandidaten.append((wasch_ende, 0, "spuel"))
        if not kandidaten:
            return Fraction(0), Fraction(0), Fraction(0)
        kandidaten.sort()
        zeit, _, art = kandidaten[0]
        if art == "ausgabe":
            rest = offen[1:]
            if sauber > 0:
                return rekursiv(rest, sauber - 1, in_gebrauch + [zeit + gebrauch], wasch_ende, schmutzig)
            e = rekursiv(rest, sauber, in_gebrauch, wasch_ende, schmutzig)
            return e[0] + 1, e[1], e[2]
        if art == "spuel":
            if schmutzig > 0:
                return rekursiv(offen, sauber + 1, in_gebrauch, zeit + spuel, schmutzig - 1)
            return rekursiv(offen, sauber + 1, in_gebrauch, None, schmutzig)
        neu = [x for x in in_gebrauch if x != zeit]
        s = rekursiv(offen, sauber, neu, wasch_ende, schmutzig)                        # Souvenir: der Becher bleibt beim Gast
        if wasch_ende is None:
            nn = rekursiv(offen, sauber, neu, zeit + spuel, schmutzig)                 # schmutzig zurück, Spüler frei: Gang startet
        else:
            nn = rekursiv(offen, sauber, neu, wasch_ende, schmutzig + 1)               # schmutzig zurück, Spüler belegt: wartet
        return q * s[0] + (1 - q) * nn[0], q * (s[1] + 1) + (1 - q) * nn[1], q * (s[2] + 1) + (1 - q) * (nn[2] + 1)

    return rekursiv(sorted(anfragen), n, [], None, 0)


def zweige(q) -> list[dict]:
    """Die vier Zweige des Handbeispiels mit Wahrscheinlichkeit und Zahl entgangener Ausgaben (fest von Hand gerechnet, siehe Kopf der Datei)."""
    q = Fraction(q)
    return [
        {"zweig": "keiner behält den Becher", "p": (1 - q) ** 2, "entgangen": 1, "ablauf": "A sauber ab 14, B ab 18: Ausgabe 16 bedient, 17 entgeht, 19 bedient"},
        {"zweig": "nur A behält", "p": q * (1 - q), "entgangen": 2, "ablauf": "B sauber ab 15: Ausgabe 16 bedient, 17 und 19 entgehen"},
        {"zweig": "nur B behält", "p": q * (1 - q), "entgangen": 2, "ablauf": "A sauber ab 14: Ausgabe 16 bedient, 17 und 19 entgehen"},
        {"zweig": "beide behalten", "p": q * q, "entgangen": 3, "ablauf": "Ausgaben 16, 17 und 19 entgehen"},
    ]


def beispiel(q) -> dict:
    """Erwartungen des Handbeispiels bei Souvenir-Anteil q (Bruch oder Zahl), aufgezählt und von Hand (1 + 2q)."""
    entg, souv, rueck = erwartung(ANFRAGEN, N, GEBRAUCH, SPUELEN, q)
    return {"entgangen": entg, "souvenir": souv, "rueckgaben": rueck, "von_hand": 1 + 2 * Fraction(q), "zweige": zweige(q)}
