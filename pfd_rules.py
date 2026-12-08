"""Faustregeln für die Becherzahl, Zufallsinstanzen und ihre Bewertung gegen das exakte N*.

Alle Zahlen sind Modellannahmen. Eine Regel liefert aus dem Spitzenangebot a = lam_Spitze · (m_u + w) ein N; sie TRIFFT, wenn N >= N* gilt
(N* = kleinstes ganzes N, bei dem höchstens 2 % der Ausgaben entgehen, exakte Kette). Überschuss = N − N*; negativ heißt zu wenig Becher.
Abgestimmt wird auf Menge A, gemessen auf Menge B (zwei getrennte Zufallsmengen)."""

from __future__ import annotations

import math

import numpy as np

import pfd_constants as C
from pfd_chain import erlang_b
from pfd_rng import SplitMix64
from pfd_tafeln import poisson_quantil

REGELN = ("little", "poisson", "erlang_b", "sicherheit")
REGEL_NAMEN = {
    "little": "Little (Spitzenangebot aufgerundet)",
    "poisson": "Poisson-Quantil („Newsvendor“)",
    "erlang_b": "Erlang B (stationär)",
    "sicherheit": "Spitzenangebot + z · √Spitzenangebot",
}
STANDARD_PARAMETER = {"little": None, "poisson": 0.95, "erlang_b": 0.02, "sicherheit": 1.645}
PARAMETER_NAMEN = {"little": "", "poisson": "α (Wahrscheinlichkeit, in einem Zyklus keinen Fehlbestand zu haben)", "erlang_b": "Ziel ε der Erlang-B-Formel",
                   "sicherheit": "Sicherheitsfaktor z"}


def parameterliste(regel: str) -> list:
    """Geordnete Parameterwerte, aus denen abgestimmt wird (aufsteigender Aufwand)."""
    if regel == "little":
        return [None]
    if regel == "poisson":
        return [round(float(x), 4) for x in np.arange(0.50, 0.99, 0.01)] + [0.99, 0.995, 0.999, 0.9995, 0.9999]
    if regel == "erlang_b":
        return [float(x) for x in np.geomspace(1e-4, 0.3, 80)][::-1]
    if regel == "sicherheit":
        return [round(float(x), 3) for x in np.arange(0.0, 5.01, 0.05)]
    raise ValueError(regel)


def n_regel(regel: str, a: float, p) -> int:
    """Becherzahl, die die Regel bei Spitzenangebot a und Parameter p vorschlägt."""
    if regel == "little":
        return int(math.ceil(a - 1e-12))
    if regel == "poisson":
        return poisson_quantil(a, p)
    if regel == "erlang_b":
        n = 1
        while erlang_b(n, a) > p:
            n += 1
        return n
    if regel == "sicherheit":
        return int(math.ceil(a + p * math.sqrt(a) - 1e-12))
    raise ValueError(regel)


# ---------------------------------------------------------------- Zufallsinstanzen

def instanz(rng: SplitMix64) -> dict:
    """Eine Zufallsinstanz im Bereich der Vormessung: Spitzenrate 0,2 bis 0,5, Verhältnis Spitze zu Grundlast 2 bis 4, Gebrauch 10 bis 25 min, Spülzeit 2 bis 5 min,
    Fassung aus {2, 4, 6, 8, 12}, Grundlast 45/60/90 min (vor und nach dem Andrang je gleich lang), Andrang 60/90/120 min."""
    lam_p = 0.2 + 0.3 * rng.random()
    ratio = 2.0 + 2.0 * rng.random()
    m_u = 10.0 + 15.0 * rng.random()
    w = 2.0 + 3.0 * rng.random()
    cap = (2, 4, 6, 8, 12)[rng.below(5)]
    t_base = (45.0, 60.0, 90.0)[rng.below(3)]
    t_peak = (60.0, 90.0, 120.0)[rng.below(3)]
    lam_b = lam_p / ratio
    seg = [(t_base, lam_b), (t_peak, lam_p), (t_base, lam_b)]
    return dict(lam_p=lam_p, lam_b=lam_b, m_u=m_u, w=w, cap=cap, seg=seg, a_peak=lam_p * (m_u + w), req=sum(d * lam for d, lam in seg))


def instanzen(menge: str) -> list[dict]:
    """Die 120 Zufallsinstanzen der Menge A (Abstimmen) oder B (Messen); je Menge ein eigener Zufalls-Seed."""
    rng = SplitMix64(C.SEED_MENGE[menge])
    return [instanz(rng) for _ in range(C.N_INSTANZEN)]


# ---------------------------------------------------------------- Bewertung

def bewerte(zeilen: list[dict], regel: str, p, q_schluessel: str = "N_0.0") -> tuple[float, np.ndarray]:
    """Trefferquote und Überschuss N − N* je Instanz (Zeilen aus der gefrorenen Datei, `q_schluessel` wählt N* bei q = 0 oder 5 %)."""
    ist = np.array([z[q_schluessel] for z in zeilen])
    n = np.array([n_regel(regel, z["a_peak"], p) for z in zeilen])
    return float((n >= ist).mean()), n - ist


def abstimmen(zeilen_a: list[dict], regel: str, ziel_treffer: float = C.ZIEL_TREFFER):
    """Parameter mit Trefferquote >= `ziel_treffer` auf Menge A und kleinstem mittleren Überschuss; None, wenn keiner das Ziel erreicht.
    Bei Gleichstand im mittleren Überschuss gewinnt der erste Wert der (nach Aufwand geordneten) Liste."""
    beste = None
    for p in parameterliste(regel):
        tq, ue = bewerte(zeilen_a, regel, p)
        if tq >= ziel_treffer and (beste is None or ue.mean() < beste[2]):
            beste = (p, tq, float(ue.mean()))
    return None if beste is None else beste[0]


def zuschlag(zeilen: list[dict], f: float, q: float = C.Q_ZUSCHLAG) -> tuple[float, np.ndarray]:
    """Souvenir-Zuschlag: N̂ = N*(q = 0) + aufgerundet(f · q · erwartete Ausgaben). Trefferquote und Überschuss N̂ − N*(q)."""
    ist = np.array([z["N_0.05"] for z in zeilen])
    n0 = np.array([z["N_0.0"] for z in zeilen])
    add = np.ceil(f * q * np.array([z["req"] for z in zeilen]) - 1e-12).astype(int)
    return float(((n0 + add) >= ist).mean()), n0 + add - ist


def zuschlag_abstimmen(zeilen_a: list[dict], ziel_treffer: float = C.ZIEL_TREFFER, q: float = C.Q_ZUSCHLAG):
    beste = None
    for f in C.ZUSCHLAG_F:
        tq, ue = zuschlag(zeilen_a, f, q)
        if tq >= ziel_treffer and (beste is None or ue.mean() < beste[1]):
            beste = (f, float(ue.mean()))
    return None if beste is None else beste[0]
