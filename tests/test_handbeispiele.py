"""Handbeispiele H1 bis H4 (aus dem Plan): von Hand gerechnete Fälle, gegen die Kette, die Zweig-Aufzählung und die Regeln der App."""

from fractions import Fraction
from math import exp, factorial

import pytest
from orakel_ketten import produktform

import pfd_chain as K
import pfd_rules as R
from pfd_handbeispiel import ANFRAGEN, beispiel, erwartung


def test_h1_ein_becher():
    """H1: ein Becher, Ausgabe alle 4 min (λ = 1/4), Gebrauch 12 min, Spülen 4 min: Anteil entgangener Ausgaben 1 − 4/20 = 4/5."""
    lam, m_u, w = Fraction(1, 4), Fraction(12), Fraction(4)
    hand = 1 - (1 / lam) / (1 / lam + m_u + w)
    assert hand == Fraction(4, 5)
    assert produktform(1, float(lam), float(m_u), float(w)) == pytest.approx(0.8, abs=1e-12)
    r = K.lauf(1, 1, float(m_u), float(w), [(2000.0, float(lam), 0.0), (3000.0, float(lam), 0.0)])
    assert r["lost"][1] / r["req"][1] == pytest.approx(0.8, abs=1e-7)


@pytest.mark.parametrize("q", [Fraction(1, 10), Fraction(1, 4), Fraction(0), Fraction(1)])
def test_h2_zwei_becher_fuenf_ausgaben(q):
    """H2: zwei Becher, Ausgaben bei 0, 1, 16, 17, 19 min, Gebrauch 10, Spülen 4 (Fassung 1): erwartete entgangene Ausgaben 1 + 2q."""
    e_lost, e_souv, e_rueck = erwartung(ANFRAGEN, 2, 10, 4, q)
    assert e_lost == 1 + 2 * q
    assert e_rueck == 5 - e_lost            # jede bediente Ausgabe führt zu einer Rückgabe
    assert e_souv == q * e_rueck


def test_h2_vier_zweige_von_hand():
    q = Fraction(1, 10)
    von_hand = (1 - q) ** 2 * 1 + 2 * q * (1 - q) * 2 + q ** 2 * 3
    assert von_hand == 1 + 2 * q == Fraction(6, 5)
    assert beispiel(q)["von_hand"] == von_hand == beispiel(q)["entgangen"]


def test_h3_souvenir_becher_und_ihre_kosten():
    """H3: erwartete Souvenir-Becher q(4 − 2q), erwartete entgangene Ausgaben 1 + 2q: Verhältnis der Steigungen bei q = 0 gleich 1/2."""
    def souv(q):
        return erwartung(ANFRAGEN, 2, 10, 4, q)[1]

    def lost(q):
        return erwartung(ANFRAGEN, 2, 10, 4, q)[0]

    for q in (Fraction(1, 10), Fraction(1, 3)):
        assert souv(q) == q * (4 - 2 * q)
        assert lost(q) == 1 + 2 * q
    eps = Fraction(1, 10 ** 6)
    steig_souv = (souv(eps) - souv(0)) / eps
    steig_lost = (lost(eps) - lost(0)) / eps
    assert abs(steig_souv - 4) < Fraction(1, 10 ** 5) and steig_lost == 2
    assert abs(steig_lost / steig_souv - Fraction(1, 2)) < Fraction(1, 10 ** 5)


def test_h4_erlang_b_gegen_poisson_quantil():
    """H4: a = 2 Becher im Umlauf: Erlang B für N = 4, 5, 6 ist 9,52 %, 3,67 %, 1,21 %; kleinstes N für 2 % ist 6; das 0,95-Quantil ist 5."""
    a = 2.0
    summe = lambda N: sum(a ** j / factorial(j) for j in range(N + 1))  # noqa: E731
    assert K.erlang_b(4, a) == pytest.approx(2 / 3 / 7, abs=1e-12)
    assert K.erlang_b(5, a) == pytest.approx((4 / 15) / (7 + 4 / 15), abs=1e-12)
    assert K.erlang_b(6, a) == pytest.approx((4 / 45) / (7 + 4 / 15 + 4 / 45), abs=1e-12)
    for N in range(0, 8):
        assert K.erlang_b(N, a) == pytest.approx((a ** N / factorial(N)) / summe(N), abs=1e-12)
    assert K.erlang_b(5, a) > 0.02 >= K.erlang_b(6, a)
    assert R.n_regel("erlang_b", a, 0.02) == 6
    pois = lambda n: exp(-a) * a ** n / factorial(n)  # noqa: E731
    cdf5 = sum(pois(n) for n in range(6))
    assert cdf5 >= 0.95 and sum(pois(n) for n in range(5)) < 0.95
    assert R.n_regel("poisson", a, 0.95) == 5
    assert (1 - cdf5) == pytest.approx(0.0166, abs=5e-4)
    assert K.erlang_b(5, a) == pytest.approx(0.0367, abs=5e-4)
    assert K.erlang_b(5, a) == pytest.approx(pois(5) / cdf5, abs=1e-12)
