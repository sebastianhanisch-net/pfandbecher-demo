"""Orakel-Tests: die Kette (`pfd_chain`) gegen unabhängige Rechenwege.

Unabhängig heißt: andere Zustandsaufzählung (`itertools.product`), dichte Matrix und `scipy.linalg.expm` (`tests/orakel_ketten.py`), die Produktform
des geschlossenen Netzes (Gordon-Newell), die Erlang-B-Summenformel, `scipy.stats.poisson`, eine Ereignissimulation mit `heapq` und die Simulation `pfd_sim`.
Die Orakel kennen nur die Definitionen aus der README, nicht den Code der App."""

import itertools
from fractions import Fraction
from math import factorial

import numpy as np
import pytest
from orakel_ketten import dichte_kette, erwartung_ueber_entscheidungen, produktform
from scipy import stats

import pfd_chain as K
import pfd_sim as S
import pfd_tafeln as T
from pfd_handbeispiel import ANFRAGEN, beispiel, erwartung

SEGS = [(30.0, 0.3, 0.1), (20.0, 0.8, 0.1)]
SEGS_OHNE_Q = [(d, lam) for d, lam, _ in SEGS]


# --- die Kette gegen die dichte Kette -------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("N,cap,k", [(3, 2, 1), (4, 1, 1), (3, 2, 3), (4, 3, 2), (2, 2, 4)])
def test_kette_gleich_dichte_kette(N, cap, k):
    """Verlust und erwartete Souvenir-Becher der dünn besetzten Kette gleich der dichten Matrixexponentialfunktion."""
    r = K.lauf(N, cap, 9.0, 4.0, SEGS, k)
    frac, souv, n = dichte_kette(N, cap, 9.0, 4.0, 0.1, SEGS_OHNE_Q, k)
    assert r["n_zustaende"] == n
    assert r["frac"] == pytest.approx(frac, rel=1e-8)
    assert r["souv_sum"] == pytest.approx(souv, rel=1e-8)


def test_kette_gleich_dichte_kette_mit_wechselndem_q():
    """Der Souvenir-Anteil darf je Abschnitt wechseln (dann bauen die beiden Wege den Erzeuger je Abschnitt neu)."""
    segs = [(25.0, 0.5, 0.0), (25.0, 0.5, 0.2)]
    r = K.lauf(3, 2, 8.0, 3.0, segs, 1)
    f0, s0, _ = dichte_kette(3, 2, 8.0, 3.0, 0.0, [(25.0, 0.5)], 1)
    assert r["souv"][0] == pytest.approx(s0, rel=1e-9) and r["souv"][0] == pytest.approx(0.0, abs=1e-12)
    assert r["lost"][0] / r["req"][0] == pytest.approx(f0, rel=1e-8)


# --- Produktform ----------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("N", [1, 2, 3, 5, 8])
def test_produktform_fassung1_stationaer(N):
    """Fassung 1, q = 0, exponentielle Zeiten, konstante Rate: nach langer Zeit gleich der Gordon-Newell-Lösung (geschlossenes Netz, ein Spüler)."""
    lam, m_u, w = 0.5, 10.0, 3.0
    r = K.lauf(N, 1, m_u, w, [(1500.0, lam, 0.0), (3000.0, lam, 0.0)], 1)
    messung = r["lost"][1] / r["req"][1]
    assert messung == pytest.approx(produktform(N, lam, m_u, w), abs=2e-7)


def test_produktform_eine_tasse_von_hand():
    """Ein Becher: 1 − (1/λ)/(1/λ + m_u + w) = 4/5 für λ = 1/4, m_u = 12, w = 4."""
    assert produktform(1, 0.25, 12.0, 4.0) == pytest.approx(0.8, abs=1e-12)


# --- Erlang B -------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("N,a", [(0, 1.0), (1, 0.5), (4, 2.0), (6, 4.5), (12, 8.0), (25, 20.0)])
def test_erlang_b_rekursion_gleich_summenformel(N, a):
    summe = sum(a ** j / factorial(j) for j in range(N + 1))
    assert K.erlang_b(N, a) == pytest.approx((a ** N / factorial(N)) / summe, rel=1e-12)


def test_erlang_b_ist_abgeschnittene_poisson():
    a = 3.0
    for N in range(0, 10):
        p = stats.poisson.pmf(N, a) / stats.poisson.cdf(N, a)
        assert K.erlang_b(N, a) == pytest.approx(p, rel=1e-12)


@pytest.mark.parametrize("N,lam,m_u", [(3, 0.4, 5.0), (6, 0.8, 5.0), (9, 1.0, 8.0)])
def test_kette_ohne_spuelzeit_gleich_erlang_b(N, lam, m_u):
    """Spülzeit gegen 0 und Fassung groß: der Kreislauf wird zum Erlang-Verlustsystem mit Angebot a = λ·m_u."""
    r = K.lauf(N, N, m_u, 1e-3, [(600.0, lam, 0.0), (900.0, lam, 0.0)], 1)
    assert r["lost"][1] / r["req"][1] == pytest.approx(K.erlang_b(N, lam * m_u), rel=2e-3, abs=2e-5)


# --- Handbeispiel gegen unabhängige Ereignisfolge -------------------------------------------------------------------------------------------
@pytest.mark.parametrize("q", [Fraction(0), Fraction(1, 10), Fraction(1, 4), Fraction(1, 2), Fraction(1)])
def test_zweigaufzaehlung_gleich_heapq_ereignisfolge(q):
    """Zwei verschiedene Programme (Rekursion mit Listen gegen `heapq`-Schleife mit Entscheidungsvektoren) liefern dieselben Brüche."""
    e_lost, e_souv = erwartung_ueber_entscheidungen(list(ANFRAGEN), 2, 10, 4, q)
    entg, souv, _ = erwartung(ANFRAGEN, 2, 10, 4, q)
    assert e_lost == entg == 1 + 2 * q
    assert e_souv == souv


def test_beispiel_zweige_von_hand():
    q = Fraction(1, 10)
    b = beispiel(q)
    von_hand = sum(z["p"] * z["entgangen"] for z in b["zweige"])
    assert von_hand == b["entgangen"] == b["von_hand"] == Fraction(6, 5)
    assert sum(z["p"] for z in b["zweige"]) == 1


# --- Simulation gegen die Kette -------------------------------------------------------------------------------------------------------------
FAELLE = [
    (12, 6, 15.0, 3.0, 0.00, [(60.0, 0.25), (90.0, 0.6), (60.0, 0.25)], "exp", "exp", 1),
    (9, 1, 12.0, 4.0, 0.03, [(120.0, 0.4)], "exp", "exp", 1),
    (14, 4, 15.0, 3.0, 0.05, [(120.0, 0.25), (90.0, 0.6)], "exp", "exp", 1),
    (13, 6, 15.0, 3.0, 0.02, [(60.0, 0.25), (90.0, 0.6), (60.0, 0.25)], "exp", "erlang8", 8),
]


@pytest.mark.parametrize("N,cap,m_u,w,q,segs,gebrauch,spuel,k", FAELLE)
def test_simulation_gleich_kette_innerhalb_drei_standardfehlern(N, cap, m_u, w, q, segs, gebrauch, spuel, k):
    """Die Ereignissimulation (andere Methode, 2000 Abende) trifft den exakten Anteil innerhalb von drei Standardfehlern; Souvenir-Becher innerhalb 3 %."""
    r = K.lauf(N, cap, m_u, w, [(d, lam, q) for d, lam in segs], k)
    s = S.simuliere(N, cap, m_u, w, q, segs, 2000, 424242 + N, gebrauch, spuel)
    assert abs(s["frac"] - r["frac"]) <= 3 * s["se"]
    if q > 0:
        assert s["souv"] == pytest.approx(r["souv_sum"], rel=0.03)


def test_feste_spuelzeit_liegt_unter_erlang8_und_nahe_dran():
    """Feste Spülzeit ist der Grenzfall von Erlang-k für k → ∞: etwas weniger Verlust als Erlang-8, Abstand unter 10 % des Anteils (Näherung der App-Aussage)."""
    segs = [(60.0, 0.25), (90.0, 0.6), (60.0, 0.25)]
    r = K.lauf(14, 6, 15.0, 3.0, [(d, lam, 0.0) for d, lam in segs], 8)
    s = S.simuliere(14, 6, 15.0, 3.0, 0.0, segs, 2000, 9, "exp", "fest")
    assert s["frac"] < r["frac"] + 3 * s["se"]
    assert abs(s["frac"] - r["frac"]) <= 0.10 * r["frac"] + 3 * s["se"]


# --- Definitionen ---------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("N,cap,k,q", [(8, 3, 1, 0.05), (10, 6, 1, 0.1), (6, 2, 3, 0.02)])
def test_souvenir_becher_sind_n_minus_kreislauf(N, cap, k, q):
    """Jeder Becher ist am Ende im Kreislauf oder behalten worden: erwartete Souvenir-Becher = N − erwartete Becher im Kreislauf."""
    r = K.lauf(N, cap, 15.0, 3.0, [(100.0, 0.4, q), (80.0, 0.7, q)], k)
    assert r["souv_sum"] == pytest.approx(N - r["kreislauf_ende"], rel=1e-9)
    assert 0 <= r["souv_sum"] <= N


def test_ohne_souvenir_bleibt_der_kreislauf_voll():
    r = K.lauf(8, 3, 15.0, 3.0, [(100.0, 0.4, 0.0)], 1)
    assert r["souv_sum"] == pytest.approx(0.0, abs=1e-12)
    assert r["kreislauf_ende"] == pytest.approx(8.0, abs=1e-9)


def test_massenbilanz_erwartete_ausgaben():
    """Erwartete bediente Ausgaben plus entgangene gleich erwartete Nachfrage λ·Dauer; Rückgaben bis Ende sind bediente Ausgaben minus noch in Gebrauch."""
    r = K.lauf(10, 4, 15.0, 3.0, [(90.0, 0.5, 0.0), (60.0, 0.9, 0.0)], 1)
    assert r["req_sum"] == pytest.approx(90 * 0.5 + 60 * 0.9)
    assert 0.0 <= r["lost_sum"] <= r["req_sum"]


def test_zeit_ohne_sauberen_becher_ist_beschraenkt():
    r = K.lauf(3, 1, 15.0, 3.0, [(100.0, 0.5, 0.0)], 1)
    assert 0.0 <= r["leer_sum"] <= r["dauer"]
    # bei einem Becher: Zeit ohne sauberen Becher = Gebrauch + Spülen (+ Wartezeit): über 80 % der Zeit
    r1 = K.lauf(1, 1, 12.0, 4.0, [(400.0, 0.25, 0.0)], 1)
    assert r1["leer_sum"] / r1["dauer"] > 0.7


# --- Eigenschaften --------------------------------------------------------------------------------------------------------------------------
def test_verlust_faellt_mit_n_und_steigt_mit_q():
    segs0 = [(60.0, 0.25, 0.0), (90.0, 0.6, 0.0), (60.0, 0.25, 0.0)]
    werte = [K.lauf(N, 6, 15.0, 3.0, segs0, 1)["frac"] for N in range(2, 25)]
    assert all(a > b for a, b in zip(werte, werte[1:]))
    segs5 = [(d, lam, 0.05) for d, lam, _ in segs0]
    for N in (8, 14, 20):
        assert K.lauf(N, 6, 15.0, 3.0, segs5, 1)["frac"] > K.lauf(N, 6, 15.0, 3.0, segs0, 1)["frac"]


def test_verlust_faellt_mit_groesserer_fassung():
    segs = [(60.0, 0.25, 0.0), (90.0, 0.6, 0.0), (60.0, 0.25, 0.0)]
    werte = [K.lauf(14, cap, 15.0, 3.0, segs, 1)["frac"] for cap in (1, 2, 3, 4, 6, 12)]
    assert all(a >= b - 1e-12 for a, b in zip(werte, werte[1:]))


def test_n_stern_gleich_lineare_suche():
    """Die Klammer-und-Halbierungs-Suche findet dasselbe kleinste N wie die Suche von N = 1 an."""
    segs = [(60.0, 0.25, 0.0), (90.0, 0.6, 0.0), (60.0, 0.25, 0.0)]
    f = lambda N: K.lauf(N, 6, 15.0, 3.0, segs, 1)["frac"]  # noqa: E731
    linear = next(N for N in range(1, 60) if f(N) <= 0.02)
    for start in (3, 10, 40):
        assert K.n_stern(f, 0.02, start=start)[0] == linear
    n, inter = K.n_stern(f, 0.02, start=10)
    assert n - 1 <= inter <= n and f(n - 1) > 0.02 >= f(n)


def test_n_stern_nicht_erreichbar():
    assert K.n_stern(lambda N: 0.5, 0.02, start=5, nmax=20) == (None, None)


def test_zustandszahl_gleich_aufzaehlung():
    for N, cap, k in [(3, 2, 1), (4, 1, 3), (5, 3, 2)]:
        zust = 0
        for c, u, d, wsz in itertools.product(range(N + 1), range(N + 1), range(N + 1), range(cap + 1)):
            if c + u + d + wsz > N or (wsz == 0 and d > 0):
                continue
            zust += k if wsz > 0 else 1
        assert K.zustandszahl(N, cap, k) == zust


# --- Poisson-Tafeln -------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("mu", [0.3, 2.0, 7.5, 31.0, 90.0])
def test_poisson_tafeln_gleich_scipy(mu):
    kmax = int(mu + 8 * mu ** 0.5 + 20)
    assert np.allclose(T.poisson_pmf(mu, kmax), stats.poisson.pmf(np.arange(kmax + 1), mu), rtol=1e-12, atol=1e-300)
    for alpha in (0.5, 0.9, 0.95, 0.99):
        assert T.poisson_quantil(mu, alpha) == int(stats.poisson.ppf(alpha, mu))


def test_exp_exakt_gleich_math_exp():
    import math
    for x in (-30.0, -2.5, -0.1, 0.0, 1.0, 4.0):
        assert T.exact_exp(x) == pytest.approx(math.exp(x), rel=1e-15)
