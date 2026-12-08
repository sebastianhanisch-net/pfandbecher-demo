"""Ereignisgesteuerte Simulation des Becherkreislaufs: dasselbe Modell wie die exakte Kette (`pfd_chain.py`), aber mit wählbaren Verteilungen.

Gebrauchsdauer: `exp` (exponentiell, wie in der Kette), `erlang4` (Erlang-4, quadrierter Variationskoeffizient 0,25) oder `fest`.
Spülzeit: `exp` (wie die Kette mit k = 1) oder `fest` (die Kette mit k = 8 ist ihre Näherung).
Zufall: SplitMix64 (`pfd_zufall.Strom`); die Exponentialzahlen entstehen aus den Gleichverteilten mit `math.log` (siehe Hinweis dort).
Nach der letzten Ausgabe werden die Rückgaben bis zum Ende des Abends noch abgearbeitet, damit die Souvenir-Becher im selben Zeitraum gezählt werden wie in der Kette."""

from __future__ import annotations

import heapq
import math
from bisect import bisect_right

import numpy as np

from pfd_tafeln import poisson_cdf_table
from pfd_zufall import Strom

GEBRAUCH = ("exp", "erlang4", "fest")
SPUELZEIT = ("exp", "fest")                    # Auswahl in der App
SPUELZEIT_ALLE = SPUELZEIT + ("erlang8",)      # "erlang8": dieselbe Verteilung wie die Kette mit k = 8 (für den Orakel-Test)


class _Zieher:
    """Gleichverteilte Zahlen aus dem Strom, in Blöcken geholt."""

    def __init__(self, seed: int):
        self.strom = Strom(seed)
        self.puffer: list[float] = []
        self.pos = 0

    def u(self) -> float:
        if self.pos >= len(self.puffer):
            self.puffer = self.strom.uniform(8192).tolist()
            self.pos = 0
        v = self.puffer[self.pos]
        self.pos += 1
        return v


def _exp(z: _Zieher, mittel: float) -> float:
    return -mittel * math.log(1.0 - z.u())


def simuliere(N: int, cap: int, m_u: float, w: float, q: float, segs, laeufe: int, seed: int,
              gebrauch: str = "exp", spuel: str = "exp", spur: bool = False) -> dict:
    """Simuliert `laeufe` Abende. `segs`: Liste (Dauer, lam). Rückgabe: `frac` (Summe entgangener / Summe aller Ausgaben), `se` (Standardfehler über die
    Läufe), `souv` (mittlere Souvenir-Becher je Abend), `lost`, `req` (Summen) und bei `spur=True` (ein Lauf) die Zustandsfolge `spur`."""
    if gebrauch not in GEBRAUCH or spuel not in SPUELZEIT_ALLE:
        raise ValueError("unbekannte Verteilung")
    z = _Zieher(seed)
    t_ende = float(sum(d for d, _ in segs))
    tabellen = [(d, lam, poisson_cdf_table(lam * d).tolist()) for d, lam in segs]

    def dauer_gebrauch():
        if gebrauch == "exp":
            return _exp(z, m_u)
        if gebrauch == "erlang4":
            return sum(_exp(z, m_u / 4.0) for _ in range(4))
        return m_u

    def dauer_spuel():
        if spuel == "exp":
            return _exp(z, w)
        if spuel == "erlang8":
            return sum(_exp(z, w / 8.0) for _ in range(8))
        return w

    anteile, lost_sum, req_sum, souv_sum = [], 0, 0, 0
    spur_liste: list = []
    for _ in range(laeufe):
        zeiten: list[float] = []
        start = 0.0
        for d, _lam, cdf in tabellen:
            k = bisect_right(cdf, z.u())
            zeiten.extend(sorted(start + d * z.u() for _ in range(k)))
            start += d
        sauber, schmutzig, waschend = N, 0, 0
        wasch_ende = None
        rueck: list[float] = []
        verloren, souvenirs = 0, 0
        if spur:
            spur_liste = [(0.0, N, 0, 0, 0, "start")]

        def bis(t):
            """Alle Rückgaben und Spülenden bis zum Zeitpunkt t abarbeiten (Rückgabe vor Spülende bei Gleichstand)."""
            nonlocal sauber, schmutzig, waschend, wasch_ende, souvenirs
            while True:
                nr = rueck[0] if rueck else None
                if nr is not None and (wasch_ende is None or nr <= wasch_ende):
                    if nr > t:
                        break
                    te = heapq.heappop(rueck)
                    if z.u() < q:
                        souvenirs += 1
                        art = "souvenir"
                    else:
                        art = "schmutzig"
                        if waschend == 0:
                            waschend = 1
                            wasch_ende = te + dauer_spuel()
                        else:
                            schmutzig += 1
                    if spur:
                        spur_liste.append((te, sauber, len(rueck), schmutzig + waschend, verloren, art))
                elif wasch_ende is not None:
                    if wasch_ende > t:
                        break
                    te = wasch_ende
                    sauber += waschend
                    waschend = 0
                    wasch_ende = None
                    if schmutzig > 0:
                        waschend = min(cap, schmutzig)
                        schmutzig -= waschend
                        wasch_ende = te + dauer_spuel()
                    if spur:
                        spur_liste.append((te, sauber, len(rueck), schmutzig + waschend, verloren, "sauber"))
                else:
                    break

        for t in zeiten:
            bis(t)
            if sauber > 0:
                sauber -= 1
                heapq.heappush(rueck, t + dauer_gebrauch())
                art = "ausgabe"
            else:
                verloren += 1
                art = "entgangen"
            if spur:
                spur_liste.append((t, sauber, len(rueck), schmutzig + waschend, verloren, art))
        bis(t_ende)
        anteile.append((verloren, len(zeiten)))
        lost_sum += verloren
        req_sum += len(zeiten)
        souv_sum += souvenirs
    # Standardfehler des Verhältnisses (Summe entgangen / Summe Ausgaben) nach der Delta-Methode: Residuen verloren_i − frac · Ausgaben_i
    frac = lost_sum / max(1, req_sum)
    if laeufe > 1:
        v = np.array([a for a, _ in anteile], dtype=float)
        r = np.array([b for _, b in anteile], dtype=float)
        se = float(math.sqrt(float(((v - frac * r) ** 2).sum()) / (laeufe - 1)) / (math.sqrt(laeufe) * max(1.0, float(r.mean()))))
    else:
        se = float("nan")
    res = dict(frac=frac, se=se, souv=souv_sum / laeufe, lost=lost_sum, req=req_sum, laeufe=laeufe)
    if spur:
        res["spur"] = spur_liste
        res["t_ende"] = t_ende
    return res
