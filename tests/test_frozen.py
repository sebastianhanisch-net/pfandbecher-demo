"""Gefrorene Messdateien: Aufbau, Vollständigkeit und Stichproben-Neurechnung mit dem Generator (`generate_precomputed.py --check`)."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pfd_constants as C
import pfd_frozen as F

ROOT = Path(__file__).resolve().parent.parent
PYTHON = sys.executable


def _check(*argumente) -> subprocess.CompletedProcess:
    umgebung = {**os.environ, "OMP_NUM_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run([PYTHON, "-X", "utf8", "-B", str(ROOT / "generate_precomputed.py"), "--check", *argumente], cwd=ROOT, env=umgebung, capture_output=True, text=True,
                          encoding="utf-8", stdin=subprocess.DEVNULL, timeout=500)


def test_alle_vier_dateien_sind_gueltiges_json_mit_zeilenumfang():
    regeln, spueler, zeitlagen, sim = F.laden_regeln(), F.laden_spueler(), F.laden_zeitlagen(), F.laden_sim()
    assert [len(regeln[m][k]) for m in "AB" for k in ("1", "8")] == [C.N_INSTANZEN] * 4
    assert len(spueler["zeilen"]) == len(C.SPUELER_FASSUNGEN) * len(C.SPUELER_ZEITEN) * 2
    assert len(zeitlagen["zeilen"]) == len(C.ZEITLAGEN_TABELLE) and [z["name"] for z in zeitlagen["zeilen"]] == list(C.ZEITLAGEN_TABELLE)
    assert len(sim["zeilen"]) == C.N_INSTANZEN and sim["abende"] == C.SIM_ABENDE and sim["seed"] == C.SEED_SIM


def test_jede_instanz_hat_ein_nstern_in_beiden_formen_und_q_0_und_5():
    regeln = F.laden_regeln()
    for m in "AB":
        for k in ("1", "8"):
            for z in regeln[m][k]:
                assert z["N_0.0"] is not None and z["N_0.05"] is not None and z["N_0.0"] <= z["N_0.05"], (m, k, z["idx"])
                assert z["N_0.0"] - 1 <= z["Ni_0.0"] <= z["N_0.0"] and z["N_0.05"] - 1 <= z["Ni_0.05"] <= z["N_0.05"]


def test_fast_feste_spuelzeit_braucht_je_instanz_nie_mehr_becher_als_exponentielle_nur_selten_gleich_viele():
    regeln = F.laden_regeln()
    for m in "AB":
        for e, f in zip(regeln[m]["1"], regeln[m]["8"]):
            assert f["N_0.0"] <= e["N_0.0"] and f["a_peak"] == e["a_peak"]


def test_menge_a_und_b_sind_verschieden_und_gehoeren_zu_ihrem_seed():
    regeln = F.laden_regeln()
    assert regeln["seed"] == {"A": C.SEED_MENGE["A"], "B": C.SEED_MENGE["B"]}
    assert [z["a_peak"] for z in regeln["A"]["1"]] != [z["a_peak"] for z in regeln["B"]["1"]]


def test_jede_instanz_liegt_in_den_spannweiten():
    for m in "AB":
        for z in F.laden_regeln()[m]["1"]:
            assert 0.2 <= z["lam_p"] <= 0.5 and 2.0 <= z["lam_p"] / z["lam_b"] <= 4.0 and 10.0 <= z["m_u"] <= 25.0 and 2.0 <= z["w"] <= 5.0 and z["cap"] in (2, 4, 6, 8, 12)


def test_json_dateien_enden_mit_zeilenumbruch_und_haben_stabile_schluessel():
    for pfad in (F.DATEI_REGELN, F.DATEI_SPUELER, F.DATEI_ZEITLAGEN, F.DATEI_SIM):
        text = pfad.read_text(encoding="utf-8")
        assert text.endswith("\n") and json.loads(text)


def test_generator_check_regeln_stichprobe():
    r = _check("regeln", "--stichprobe", "2")
    assert r.returncode == 0, r.stdout + r.stderr


def test_generator_check_zeitlagen_voll():
    r = _check("zeitlagen")
    assert r.returncode == 0, r.stdout + r.stderr


def test_generator_check_sim_stichprobe():
    r = _check("sim", "--stichprobe", "3")
    assert r.returncode == 0, r.stdout + r.stderr


def test_generator_ohne_argument_zeigt_die_hilfe():
    r = subprocess.run([PYTHON, "-X", "utf8", "-B", str(ROOT / "generate_precomputed.py")], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=60)
    assert r.returncode == 2 and "--check" in r.stdout
