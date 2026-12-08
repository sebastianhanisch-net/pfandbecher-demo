"""Zweite, unabhängige Rechenwege für die Orakel-Tests (nur unter tests/, nie von der App importiert).

* `dichte_kette`: Zustände per `itertools.product` aufgezählt, Erzeuger als dichte Matrix, `scipy.linalg.expm` statt `expm_multiply`.
* `produktform`: Gordon-Newell-Lösung des geschlossenen Netzes (Faltung) für Fassung 1, q = 0, exponentielle Zeiten, konstante Rate, stationär.
* `ereignisfolge`: deterministische Ereignissimulation mit vorgegebenen Souvenir-Entscheidungen (gegen die Zweig-Aufzählung des Handbeispiels)."""

import heapq
import itertools
from fractions import Fraction
from math import exp, lgamma, log

import numpy as np
import scipy.linalg as sla


def dichte_kette(N, cap, m_u, w, q, segs, k=1):
    """Anteil entgangener Ausgaben und erwartete Souvenir-Becher; `segs`: Liste (Dauer, lam). Rückgabe (Anteil, Souvenir-Becher, Zahl der Zustände)."""
    zust = []
    for c, u, d, wsz in itertools.product(range(N + 1), range(N + 1), range(N + 1), range(cap + 1)):
        if c + u + d + wsz > N or (wsz == 0 and d > 0):
            continue
        for ph in range(k if wsz > 0 else 1):
            zust.append((c, u, d, wsz, ph))
    idx = {s: i for i, s in enumerate(zust)}
    n = len(zust)
    mu_u, nu = 1.0 / m_u, k / w
    G0, Gl = np.zeros((n, n)), np.zeros((n, n))
    verl, souv = np.zeros(n), np.zeros(n)
    for s, i in idx.items():
        c, u, d, wsz, ph = s
        if c > 0:
            Gl[i, idx[(c - 1, u + 1, d, wsz, ph)]] += 1.0
            Gl[i, i] -= 1.0
        else:
            verl[i] = 1.0
        if u > 0:
            r = u * mu_u
            G0[i, idx[(c, u - 1, d, wsz, ph)]] += r * q
            G0[i, i] -= r * q
            souv[i] = r * q
            ziel = (c, u - 1, 0, 1, 0) if wsz == 0 else (c, u - 1, d + 1, wsz, ph)
            G0[i, idx[ziel]] += r * (1 - q)
            G0[i, i] -= r * (1 - q)
        if wsz > 0:
            if ph < k - 1:
                ziel = (c, u, d, wsz, ph + 1)
            else:
                nb = min(cap, d)
                ziel = (c + wsz, u, d - nb, nb, 0) if d > 0 else (c + wsz, u, 0, 0, 0)
            G0[i, idx[ziel]] += nu
            G0[i, i] -= nu
    p = np.zeros(n)
    p[idx[(N, 0, 0, 0, 0)]] = 1.0
    lost = req = sv = 0.0
    for dur, lam in segs:
        M = np.zeros((n + 2, n + 2))
        M[:n, :n] = G0 + lam * Gl
        M[:n, n] = lam * verl
        M[:n, n + 1] = souv
        v = np.concatenate([p, [0.0, 0.0]]) @ sla.expm(M * dur)
        p, lost, sv, req = v[:n], lost + v[n], sv + v[n + 1], req + lam * dur
    return lost / req, sv, n


def produktform(N, lam, m_u, w):
    """Stationärer Anteil entgangener Ausgaben: Pool (Rate lam), Gebrauch als Infinite Server (Mittel m_u), ein Spüler (Mittel w). Verlust = 1 − X/lam, X = G(N−1)/G(N)."""
    D1, D2, D3 = 1.0 / lam, m_u, w

    def logG(n):
        terme = [c * log(D1) + u * log(D2) - lgamma(u + 1) + (n - c - u) * log(D3) for c in range(n + 1) for u in range(n + 1 - c)]
        mx = max(terme)
        return mx + log(sum(exp(t - mx) for t in terme))

    return 1.0 - exp(logG(N - 1) - logG(N)) / lam


def ereignisfolge(anfragen, n, gebrauch, spuel, entscheidungen):
    """Deterministische Simulation mit Fassung 1: `entscheidungen[i]` ist 1, wenn die i-te Rückgabe (in Zeitreihenfolge) ein Souvenir ist. Rückgabe (entgangen, Souvenir-Becher).
    Ereignisse: heapq nach (Zeit, Rang) mit Rang 0 Spülende, 1 Rückgabe, 2 Ausgabe; andere Datenstruktur als die Rekursion in `pfd_handbeispiel`."""
    ev = [(t, 2, i) for i, t in enumerate(anfragen)]
    heapq.heapify(ev)
    sauber, schmutzig, waschend = n, 0, False
    entgangen = souvenir = 0
    nr = 0
    while ev:
        t, rang, _ = heapq.heappop(ev)
        if rang == 0:
            sauber += 1
            waschend = False
            if schmutzig:
                schmutzig -= 1
                waschend = True
                heapq.heappush(ev, (t + spuel, 0, -1))
        elif rang == 1:
            if entscheidungen[nr]:
                souvenir += 1
            elif waschend:
                schmutzig += 1
            else:
                waschend = True
                heapq.heappush(ev, (t + spuel, 0, -1))
            nr += 1
        else:
            if sauber:
                sauber -= 1
                heapq.heappush(ev, (t + gebrauch, 1, -1))
            else:
                entgangen += 1
    return entgangen, souvenir


def erwartung_ueber_entscheidungen(anfragen, n, gebrauch, spuel, q, max_rueck=5):
    """Erwartung über alle 2^max_rueck Entscheidungsvektoren mit Gewicht Π p_i (nicht benutzte Stellen kürzen sich heraus)."""
    q = Fraction(q)
    e_lost = e_souv = Fraction(0)
    for vektor in itertools.product((0, 1), repeat=max_rueck):
        gew = Fraction(1)
        for b in vektor:
            gew *= q if b else 1 - q
        lost, souv = ereignisfolge(anfragen, n, gebrauch, spuel, vektor)
        e_lost += gew * lost
        e_souv += gew * souv
    return e_lost, e_souv
