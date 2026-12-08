"""Poisson-Tafeln nur aus den vier Grundrechenarten und `decimal`: auf jeder Plattform dieselben Bits.

Weder `scipy` noch `math.exp` (C-Bibliothek) kommen vor. Die Tafeln speisen die Zufallszahlen (`pfd_zufall.py`) und das Poisson-Quantil der
Faustregel (`pfd_rules.py`); der Test `tests/test_oracle_pfandbecher.py` vergleicht beide gegen `scipy.stats.poisson`."""

from __future__ import annotations

import decimal
from functools import lru_cache

import numpy as np

_CTX = decimal.Context(prec=45)


def exact_exp(x: float) -> float:
    """e^x auf jeder Plattform bitgleich (45 Stellen, einmal auf double gerundet)."""
    return float(_CTX.exp(decimal.Decimal(x)))


@lru_cache(maxsize=256)
def poisson_pmf(mu: float, kmax: int) -> np.ndarray:
    """P(X = k) für k = 0..kmax, X ~ Poisson(mu); Rekursion p_k = p_{k-1} mu / k. Nur lesen, nie ändern."""
    if mu < 0:
        raise ValueError("mu muss >= 0 sein")
    p = np.zeros(kmax + 1)
    p[0] = exact_exp(-mu)
    for k in range(1, kmax + 1):
        p[k] = p[k - 1] * mu / k
    p.setflags(write=False)
    return p


@lru_cache(maxsize=256)
def poisson_cdf_table(mu: float) -> np.ndarray:
    """Verteilungsfunktion F[k] = P(X <= k), vorn abgeschnitten, sobald 1 - F unter 1e-17 liegt; das letzte Element ist genau 1."""
    kmax = int(mu + 12.0 * max(mu, 1.0) ** 0.5 + 40)
    p = poisson_pmf(mu, kmax)
    cdf = []
    acc = 0.0
    for k in range(kmax + 1):
        acc += float(p[k])
        cdf.append(acc)
        if acc >= 1.0 - 1e-17:
            break
    cdf[-1] = 1.0
    out = np.array(cdf)
    out.setflags(write=False)
    return out


def poisson_quantil(mu: float, alpha: float) -> int:
    """Kleinstes ganzes N mit P(X <= N) >= alpha (Poisson-Quantil)."""
    cdf = poisson_cdf_table(float(mu))
    return int(np.searchsorted(cdf, alpha - 1e-15, side="left"))
