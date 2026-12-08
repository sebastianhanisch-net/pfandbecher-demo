"""Zufallsströme: gleiche Zahlen wie SplitMix64, feste Anker (auf jeder Plattform bitgleich), Poisson-Zahlen gegen ihre Tafel."""

import numpy as np

from pfd_rng import SplitMix64
from pfd_tafeln import poisson_cdf_table, poisson_pmf
from pfd_zufall import Strom, strom_seed


def test_uniform_gleicht_der_folge_von_splitmix64():
    for seed in (0, 1, 42, 20261305, 2**63 + 5):
        r = SplitMix64(seed)
        erwartet = [r.random() for _ in range(50)]
        assert Strom(seed).uniform(50).tolist() == erwartet


def test_stuecke_beliebiger_laenge_ergeben_dieselbe_folge():
    s = Strom(7)
    teile = np.concatenate([s.uniform(3), s.uniform(1), s.uniform(11)])
    assert teile.tolist() == Strom(7).uniform(15).tolist()


def test_anker_bitgleich():
    """Feste Ausgaben: gleiche Bits auf jeder Plattform und Python-Version."""
    assert Strom(0).uniform(1)[0] == (0xE220A8397B1DCDAF >> 11) / float(1 << 53)
    assert [x.hex() for x in Strom(42).uniform(2)] == ["0x1.7bae644c5fd6dp-1", "0x1.477f199d93378p-3"]
    assert Strom(strom_seed(7, 1)).poisson(1.0, 12).tolist() == Strom(strom_seed(7, 1)).poisson(1.0, 12).tolist()


def test_strom_seed_ist_deterministisch_und_trennt_zwecke():
    assert strom_seed(7, 1) == strom_seed(7, 1)
    assert len({strom_seed(7, 1), strom_seed(7, 2), strom_seed(8, 1), strom_seed(7, 1, 1)}) == 4


def test_poisson_gegen_die_tafel():
    """Häufigkeiten von 400.000 Ziehungen gegen P(X = k): jede Abweichung unter 4 Standardfehlern."""
    n = 400_000
    for mu in (0.3, 1.0, 3.0, 24.0):
        x = Strom(strom_seed(11, int(mu * 10))).poisson(mu, n)
        pmf = poisson_pmf(mu, int(mu + 10 * mu ** 0.5 + 10))
        for k in range(0, int(mu + 3 * mu ** 0.5 + 3)):
            p = pmf[k]
            h = float((x == k).mean())
            assert abs(h - p) < 4 * np.sqrt(p * (1 - p) / n), (mu, k, h, p)


def test_verteilungsfunktion_endet_bei_eins_und_waechst():
    for mu in (0.3, 5.0, 36.0, 90.0):
        cdf = poisson_cdf_table(mu)
        assert cdf[-1] == 1.0 and np.all(np.diff(cdf) >= 0)
        assert abs(cdf[0] - np.exp(-mu)) < 1e-15 * max(1.0, np.exp(-mu)) + 1e-300


def test_pmf_summe_ist_eins():
    for mu in (0.3, 5.0, 36.0):
        assert abs(poisson_pmf(mu, int(mu + 14 * mu ** 0.5 + 40)).sum() - 1.0) < 1e-12
