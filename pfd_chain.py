"""Exakte Markov-Kette des Becherkreislaufs (Pfandbecher, Spüler, Souvenirjäger).

Modell (alle Zahlen sind Modellannahmen, Zeit in Minuten):
  N Becher, zu Beginn alle sauber. Ausgaben als Poisson-Strom mit stückweise konstanter Rate lam(t). Eine Ausgabe braucht einen sauberen Becher, sonst
  entgeht sie. Gebrauchsdauer exponentiell mit Mittel m_u. Bei der Rückgabe behält der Gast den Becher mit Wahrscheinlichkeit q (Souvenir, der Becher
  verlässt den Kreislauf), sonst wird er schmutzig. Ein Spüler mit Fassung `cap` startet sofort mit min(cap, schmutzige Becher), sobald er frei ist; die
  Spülzeit ist Erlang-k mit Mittel w (k = 1 exponentiell, k = 8 fast fest).
Zustand (c, u, d, wsz, ph): sauber, in Gebrauch, schmutzig wartend, im Spülgang (Zahl der Becher), Phase des Spülgangs. Übergangsrechnung mit
`expm_multiply` über die Abschnitte des Abends; die Belohnungszeilen zählen entgangene Ausgaben, Zeit ohne sauberen Becher und Souvenir-Becher mit."""

from __future__ import annotations

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import expm_multiply

_MODELLE: dict = {}


def zustandszahl(N: int, cap: int, k: int = 1) -> int:
    """Zahl der Zustände der Kette (ohne sie aufzubauen); Grundlage der Rechenzeit-Grenze der App."""
    def paare(m):               # Paare (c, u) mit c + u <= m
        return (m + 1) * (m + 2) // 2

    n = paare(N)                # Spüler frei: d = 0, eine Phase
    for wsz in range(1, min(cap, N) + 1):
        for d in range(0, N - wsz + 1):
            n += paare(N - wsz - d) * k
    return n


def baue(N: int, cap: int, m_u: float, w: float, q: float, k: int = 1):
    """Zustandsraum und die beiden Erzeuger-Anteile (ohne Nachfrage, je Einheit Nachfragerate), transponiert für `expm_multiply`.
    Rückgabe (Zustände, Index, QrestT, QnachfT)."""
    zustaende, index = [], {}
    for wsz in range(0, cap + 1):
        for d in range(0, N + 1):
            if wsz == 0 and d > 0:
                continue
            for u in range(0, N + 1 - wsz - d):
                for c in range(0, N + 1 - wsz - d - u):
                    for ph in range(0, k if wsz > 0 else 1):
                        index[(c, u, d, wsz, ph)] = len(zustaende)
                        zustaende.append((c, u, d, wsz, ph))
    n = len(zustaende)
    mu_u, mu_w = 1.0 / m_u, k / w
    r_rest, c_rest, v_rest = [], [], []
    r_req, c_req, v_req = [], [], []
    for i, (c, u, d, wsz, ph) in enumerate(zustaende):
        if c > 0:                                               # Ausgabe: sauberer Becher geht in Gebrauch
            j = index[(c - 1, u + 1, d, wsz, ph)]
            r_req += [i, i]
            c_req += [i, j]
            v_req += [-1.0, 1.0]
        if u > 0:                                               # Rückgabe
            rate = u * mu_u
            if q > 0:                                           # Souvenir: der Becher verlässt den Kreislauf
                j = index[(c, u - 1, d, wsz, ph)]
                r_rest += [i, i]
                c_rest += [i, j]
                v_rest += [-rate * q, rate * q]
            if q < 1:                                           # schmutzig zurück: Spüler startet, wenn frei
                j = index[(c, u - 1, 0, 1, 0)] if wsz == 0 else index[(c, u - 1, d + 1, wsz, ph)]
                r_rest += [i, i]
                c_rest += [i, j]
                v_rest += [-rate * (1 - q), rate * (1 - q)]
        if wsz > 0:                                             # Spülgang: nächste Phase oder fertig
            if ph < k - 1:
                j = index[(c, u, d, wsz, ph + 1)]
            else:
                c2 = c + wsz
                if d > 0:
                    nb = min(cap, d)
                    j = index[(c2, u, d - nb, nb, 0)]
                else:
                    j = index[(c2, u, 0, 0, 0)]
            r_rest += [i, i]
            c_rest += [i, j]
            v_rest += [-mu_w, mu_w]
    Qr = sp.csr_matrix((v_rest, (r_rest, c_rest)), shape=(n, n))
    Qq = sp.csr_matrix((v_req, (r_req, c_req)), shape=(n, n))
    return zustaende, index, Qr.T.tocsr(), Qq.T.tocsr()


def _modell(N, cap, m_u, w, q, k):
    schluessel = (N, cap, round(m_u, 12), round(w, 12), round(q, 12), k)
    if schluessel not in _MODELLE:
        if len(_MODELLE) > 24:
            _MODELLE.clear()
        _MODELLE[schluessel] = baue(N, cap, m_u, w, q, k)
    return _MODELLE[schluessel]


def lauf(N: int, cap: int, m_u: float, w: float, segs, k: int = 1) -> dict:
    """Exakte Erwartungen über den Abend. `segs`: Liste (Dauer, lam, q) mit eigener Nachfragerate und eigenem Souvenir-Anteil je Abschnitt.
    Start: alle N Becher sauber. Rückgabe (Listen je Abschnitt): `lost` erwartete entgangene Ausgaben, `req` erwartete Nachfrage, `leer` erwartete Zeit ohne
    sauberen Becher (min), `souv` erwartete Souvenir-Becher; dazu Summen, `frac` (entgangen je Ausgabe) und `kreislauf_ende` (erwartete Becher im Kreislauf am Ende)."""
    zustaende, index = _modell(N, cap, m_u, w, segs[0][2], k)[:2]
    n = len(zustaende)
    cvec = np.array([s[0] for s in zustaende], dtype=float)
    uvec = np.array([s[1] for s in zustaende], dtype=float)
    imkreislauf = np.array([s[0] + s[1] + s[2] + s[3] for s in zustaende], dtype=float)
    kein_sauberer = (cvec == 0).astype(float)
    x = np.zeros(n + 3)
    x[index[(N, 0, 0, 0, 0)]] = 1.0
    res = dict(lost=[], req=[], leer=[], souv=[])
    mu_u = 1.0 / m_u
    for dauer, lam, q in segs:
        mod = _modell(N, cap, m_u, w, q, k)
        A = (mod[2] + lam * mod[3]).tocsr()
        oben = sp.hstack([A, sp.csr_matrix((n, 3))])
        zeilen = [sp.hstack([sp.csr_matrix(v.reshape(1, -1)), sp.csr_matrix((1, 3))]) for v in (lam * kein_sauberer, kein_sauberer, q * mu_u * uvec)]
        M = sp.vstack([oben] + zeilen).tocsr()
        neu = expm_multiply(M * dauer, x)
        res["lost"].append(float(neu[n] - x[n]))
        res["leer"].append(float(neu[n + 1] - x[n + 1]))
        res["souv"].append(float(neu[n + 2] - x[n + 2]))
        res["req"].append(lam * dauer)
        x = neu
    res["lost_sum"] = float(sum(res["lost"]))
    res["req_sum"] = float(sum(res["req"]))
    res["frac"] = res["lost_sum"] / res["req_sum"]
    res["souv_sum"] = float(sum(res["souv"]))
    res["leer_sum"] = float(sum(res["leer"]))
    res["dauer"] = float(sum(d for d, _, _ in segs))
    res["kreislauf_ende"] = float(x[:n] @ imkreislauf)
    res["n_zustaende"] = n
    return res


def verlust(N, cap, m_u, w, segs, k=1) -> float:
    """Anteil entgangener Ausgaben über den ganzen Abend."""
    return lauf(N, cap, m_u, w, segs, k)["frac"]


def n_stern(messgroesse, ziel: float, start: int = 10, nmax: int = 60, cache: dict | None = None):
    """Kleinstes ganzes N mit `messgroesse(N) <= ziel` (die Messgröße fällt in N nicht ab: Klammer, dann Halbierung).
    Rückgabe (N*, interpoliertes N*); (None, None), wenn auch `nmax` das Ziel verfehlt. Das interpolierte N* ist linear zwischen N*-1 und N* in der Messgröße."""
    cache = {} if cache is None else cache

    def f(N):
        if N not in cache:
            cache[N] = messgroesse(N)
        return cache[N]

    N = max(1, int(start))
    if f(N) <= ziel:
        hi, lo = N, None
        while hi > 1:
            nxt = max(1, hi - max(1, hi // 4))
            if f(nxt) <= ziel:
                hi = nxt
            else:
                lo = nxt
                break
        if lo is None:
            return hi, float(hi)
    else:
        lo, hi = N, None
        while lo < nmax:
            nxt = min(nmax, lo + max(1, lo // 4))
            if f(nxt) <= ziel:
                hi = nxt
                break
            lo = nxt
        if hi is None:
            return None, None
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if f(mid) <= ziel:
            hi = mid
        else:
            lo = mid
    a, b = f(hi - 1), f(hi)
    inter = (hi - 1) + (a - ziel) / (a - b) if a > b else float(hi)
    return hi, inter


def n_stern_kette(cap, m_u, w, segs, ziel, start=10, nmax=60, k=1, cache=None):
    """N* für das Ziel „höchstens `ziel` entgangene Ausgaben je Ausgabe über den Abend“ (exakte Kette)."""
    return n_stern(lambda N: verlust(N, cap, m_u, w, segs, k), ziel, start, nmax, cache)


def erlang_b(N: int, a: float) -> float:
    """Erlang-B-Formel (Rekursion): Verlustwahrscheinlichkeit bei N Plätzen und Angebot a."""
    b = 1.0
    for j in range(1, N + 1):
        b = a * b / (j + a * b)
    return b
