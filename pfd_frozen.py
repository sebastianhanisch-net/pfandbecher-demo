"""Gefrorene Messungen: Regelraster (Mengen A und B), Spüler-Raster, Zeitlagen und die Simulationsprobe gegen die Kette.

Erzeugt von `generate_precomputed.py` (`--check` rechnet nach und vergleicht). Die App liest nur die JSON-Dateien. Alle Zahlen sind Modellannahmen:
erfundene Raten, Zeiten und Fassungen. Die Kette rechnet exakt (Gleitkomma, plattformabhängig im letzten Bit); die Simulation zieht mit SplitMix64
und bildet die Exponentialzahlen mit `math.log`: Neumessungen werden deshalb als Band verglichen, nicht bitgleich."""

from __future__ import annotations

import json
from pathlib import Path

import pfd_chain as K
import pfd_constants as C
import pfd_rules as R
import pfd_sim as S
from pfd_zufall import strom_seed

HIER = Path(__file__).resolve().parent
DATEI_REGELN = HIER / "pfd_tab_regeln.json"
DATEI_SPUELER = HIER / "pfd_tab_spueler.json"
DATEI_ZEITLAGEN = HIER / "pfd_tab_zeitlagen.json"
DATEI_SIM = HIER / "pfd_tab_sim.json"
STANDARD = dict(m_u=15.0, w=3.0, cap=6)


def mit_q(seg, q):
    return [(d, lam, q) for d, lam in seg]


# ---------------------------------------------------------------- Regelraster

def regel_zeile(idx: int, inst: dict, k: int) -> dict:
    """N* (q = 0 und q = 5 %) einer Zufallsinstanz mit Erlang-k-Spülzeit, ganz und linear interpoliert, dazu die erwarteten Souvenir-Becher bei N*(5 %)."""
    aus = dict(idx=idx, k=k, lam_p=inst["lam_p"], lam_b=inst["lam_b"], m_u=inst["m_u"], w=inst["w"], cap=inst["cap"], seg=[list(s) for s in inst["seg"]],
               a_peak=inst["a_peak"], req=inst["req"])
    for q in (0.0, 0.05):
        seg = mit_q(inst["seg"], q)
        N, Ni = K.n_stern_kette(inst["cap"], inst["m_u"], inst["w"], seg, 0.02, start=int(inst["a_peak"] * 1.5), nmax=60, k=k)
        aus[f"N_{q}"] = N
        aus[f"Ni_{q}"] = Ni
        if q == 0.05 and N is not None:
            r = K.lauf(N, inst["cap"], inst["m_u"], inst["w"], seg, k)
            aus["souv_bei_N"] = r["souv_sum"]
            aus["bedient_bei_N"] = r["req_sum"] - r["lost_sum"]
    return aus


def regeln_teil(menge: str, k: int, start: int, stop: int) -> list[dict]:
    inst = R.instanzen(menge)
    return [regel_zeile(i, inst[i], k) for i in range(start, min(stop, len(inst)))]


# ---------------------------------------------------------------- Spüler-Raster

def spueler_zelle(cap: int, w: float, k: int) -> dict:
    N, Ni = K.n_stern_kette(cap, STANDARD["m_u"], w, mit_q(C.ZEITLAGEN["mitte"], 0.0), 0.02, start=20, nmax=90, k=k)
    return dict(cap=cap, w=w, k=k, N=N, Ni=Ni)


def spueler_rechnen() -> dict:
    return {"m_u": STANDARD["m_u"], "zeitlage": "mitte", "ziel": 0.02, "q": 0.0,
            "zeilen": [spueler_zelle(cap, w, k) for w in C.SPUELER_ZEITEN for cap in C.SPUELER_FASSUNGEN for k in (1, 8)]}


# ---------------------------------------------------------------- Zeitlagen

def zeitlage_zeile(name: str, seg: list) -> dict:
    req = sum(d * lam for d, lam in seg)
    n0, n0i = K.n_stern_kette(STANDARD["cap"], STANDARD["m_u"], STANDARD["w"], mit_q(seg, 0.0), 0.02, start=15)
    n5, n5i = K.n_stern_kette(STANDARD["cap"], STANDARD["m_u"], STANDARD["w"], mit_q(seg, C.Q_ZUSCHLAG), 0.02, start=15)
    r = K.lauf(n5, STANDARD["cap"], STANDARD["m_u"], STANDARD["w"], mit_q(seg, C.Q_ZUSCHLAG))
    return dict(name=name, seg=[list(s) for s in seg], req=req, N0=n0, Ni0=n0i, N5=n5, Ni5=n5i, souv5=r["souv_sum"], bedient5=r["req_sum"] - r["lost_sum"])


def zeitlagen_rechnen() -> dict:
    return {"cap": STANDARD["cap"], "m_u": STANDARD["m_u"], "w": STANDARD["w"], "ziel": 0.02, "q": C.Q_ZUSCHLAG,
            "zeilen": [zeitlage_zeile(n, s) for n, s in C.ZEITLAGEN_TABELLE.items()]}


# ---------------------------------------------------------------- Simulationsprobe (Kette Erlang-8 gegen Simulation mit fester Spülzeit)

GEBRAUCH_ID = {"exp": 1, "erlang4": 2, "fest": 3}


def sim_zeile(zeile_b8: dict) -> dict:
    """Instanz der Menge B mit N* der Kette (Erlang-8-Spülzeit, exponentieller Gebrauch, q = 0): kleinstes N im Fenster N*−3 .. N*+3, bei dem die Simulation
    mit fester Spülzeit und der angegebenen Gebrauchsdauer höchstens 2 % entgangene Ausgaben hat."""
    seg = [tuple(s) for s in zeile_b8["seg"]]
    nk = zeile_b8["N_0.0"]
    aus = dict(idx=zeile_b8["idx"], Nk=nk)
    for gebrauch in S.GEBRAUCH:
        sims = {}
        for N in range(max(1, nk - C.SIM_FENSTER), nk + C.SIM_FENSTER + 1):
            seed = strom_seed(C.SEED_SIM, zeile_b8["idx"], N, GEBRAUCH_ID[gebrauch])
            r = S.simuliere(N, zeile_b8["cap"], zeile_b8["m_u"], zeile_b8["w"], 0.0, seg, C.SIM_ABENDE, seed, gebrauch=gebrauch, spuel="fest")
            sims[N] = (r["frac"], r["se"])
        ns = next((N for N in sorted(sims) if sims[N][0] <= 0.02), None)
        aus[gebrauch] = dict(Ns=ns, verlust_bei_Nk=sims[nk][0], se=sims[nk][1])
    return aus


# ---------------------------------------------------------------- Ein-/Ausgabe

def schreiben(pfad: Path, daten) -> None:
    pfad.write_text(json.dumps(daten, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _laden(pfad: Path):
    return json.loads(pfad.read_text(encoding="utf-8"))


def laden_regeln() -> dict:
    return _laden(DATEI_REGELN)


def laden_spueler() -> dict:
    return _laden(DATEI_SPUELER)


def laden_zeitlagen() -> dict:
    return _laden(DATEI_ZEITLAGEN)


def laden_sim() -> dict:
    return _laden(DATEI_SIM)
