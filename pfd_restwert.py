"""Restwert eines Souvenir-Bechers: Zerlegung des Abends in Fenster (exakte Kette).

Frage: Warum kostet ein Prozentpunkt Souvenirjäger weniger zusätzliche Becher als die Massenbilanz (erwartete Souvenir-Becher)? Hypothese: Ein Souvenir-Becher
schadet nur der Nachfrage, die NACH seinem Verlust kommt; ein zusätzlicher Becher zu Beginn hilft allen. Messung je Fenster j des Abends:
  Wert eines Zusatzbechers  g0 = (V(N−1) − V(N+1)) / 2     (V = erwartete entgangene Ausgaben bei N Bechern ohne Souvenir; zentrale Differenz)
  Mehrverlust des Fensters  dV_j = V_j(q) − V(N)           (Souvenir-Anteil q nur im Fenster j)
  Souvenir-Becher           M_j  = erwartete Zahl der Souvenir-Becher im Fenster j
  Restwert                  rho_j = (dV_j / M_j) / g0       (1 = ein verlorener Becher kostet so viel wie ein Zusatzbecher spart)
Die Fenster sind höchstens 30 Minuten lang (jeder Abschnitt des Abends wird gleichmäßig geteilt)."""

from __future__ import annotations

import math

import pfd_chain as K
import pfd_constants as C


def zerlege(seg, maxd: float = C.FENSTER_MIN):
    """Abschnitte (Dauer, lam) in Stücke von höchstens `maxd` Minuten teilen (gleich lang je Abschnitt)."""
    aus = []
    for d, lam in seg:
        n = int(math.ceil(d / maxd - 1e-9))
        aus += [(d / n, lam)] * n
    return aus


def restwert(N: int, cap: int, m_u: float, w: float, seg, k: int = 1, q: float = C.Q_FENSTER, lauf=None) -> dict:
    """Restwert je Fenster bei N Bechern. `lauf(N, segs)` darf ein zwischengespeicherter Ersatz für `K.lauf(N, cap, m_u, w, segs, k)` sein.
    Rückgabe: `g0` (Wert eines Zusatzbechers), `spart` (eine Becher mehr), `kostet` (einer weniger), `fenster` (Liste mit Beginn, Ende, M_j, dV_j, rho_j,
    Anteil an den Souvenir-Bechern), `rho_gesamt`, `additivitaet` (Abstand der Summe der Fenster vom Lauf mit q in allen Fenstern, relativ), `V0`."""
    if N < 2:
        raise ValueError("N muss mindestens 2 sein (N − 1 Becher müssen noch rechnen)")
    lauf = lauf or (lambda n, segs: K.lauf(n, cap, m_u, w, segs, k))
    st = zerlege(seg)
    nw = len(st)

    def segs_mit(qs):
        return [(d, lam, qq) for (d, lam), qq in zip(st, qs)]

    basis = lauf(N, segs_mit([0.0] * nw))
    v0 = basis["lost_sum"]
    vm = lauf(N - 1, segs_mit([0.0] * nw))["lost_sum"]
    vp = lauf(N + 1, segs_mit([0.0] * nw))["lost_sum"]
    g0 = (vm - vp) / 2.0
    alle = lauf(N, segs_mit([q] * nw))
    m_alle = alle["souv_sum"]
    zeilen, summe_dv, beginn = [], 0.0, 0.0
    for j in range(nw):
        qs = [0.0] * nw
        qs[j] = q
        r = lauf(N, segs_mit(qs))
        dv, m = r["lost_sum"] - v0, r["souv"][j]
        rho = (dv / m) / g0 if g0 > 1e-12 and m > 0 else None
        zeilen.append({"von": beginn, "bis": beginn + st[j][0], "M": m, "dV": dv, "rho": rho, "anteil": alle["souv"][j] / m_alle if m_alle > 0 else 0.0})
        summe_dv += dv
        beginn += st[j][0]
    dv_alle = alle["lost_sum"] - v0
    return {"N": N, "g0": g0, "spart": v0 - vp, "kostet": vm - v0, "V0": v0, "fenster": zeilen,
            "rho_gesamt": (dv_alle / m_alle) / g0 if g0 > 1e-12 and m_alle > 0 else None,
            "additivitaet": abs(dv_alle - summe_dv) / dv_alle if dv_alle > 1e-12 else None,
            "dV_alle": dv_alle, "M_alle": m_alle, "q": q}


def anteil_ohne_kosten(res: dict, schwelle: float = 0.01) -> float | None:
    """Anteil der Souvenir-Becher (q in allen Fenstern gleich), die in Fenstern mit Restwert unter `schwelle` verloren gehen (kosten praktisch nichts)."""
    if any(z["rho"] is None for z in res["fenster"]):
        return None
    return sum(z["anteil"] for z in res["fenster"] if z["rho"] < schwelle)
