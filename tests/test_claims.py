"""Claims: jede Zahl der Tabelle „Befunde“ der README („Zahl → Test“, Spalte „Test“) wird hier aus derselben Rechnung wie in der App nachgerechnet.

Exakte Zahlen (Kette) gegen den gerundeten Wert der README; gefrorene Messungen (Regelraster, Spüler-Raster, Zeitlagen, Simulationsprobe) als Aussagen über die Dateien,
dazu eine Neuberechnung einzelner Zellen gegen die Datei (die Datei ist kein Orakel, sondern eingefrorene Rechnung; die Neuberechnung findet Drift)."""

import numpy as np
import pytest

import pfd_chain as K
import pfd_constants as C
import pfd_evaluation as E
import pfd_frozen as F
import pfd_restwert as RW
import pfd_rules as R
import pfd_sim as S

STD = E.Settings()                                  # Standardabend: Andrang in der Mitte, m_u 15, w 3, Fassung 6, Ziel 2 %
SEG0 = STD.segs(0.0)


def rund(x, n=1):
    return round(100 * x, n)


@pytest.fixture(scope="module")
def regeln():
    return F.laden_regeln()


@pytest.fixture(scope="module")
def tab(regeln):
    return {f: E.regeltabelle(regeln, f) for f in C.FORMEN}


def zeile(tabelle, regel, fassung):
    return next(x for x in tabelle if x["regel"] == regel and x["fassung"] == fassung)


# ---------------------------------------------------------------- Reiter 1: Standardabend, exakt gerechnet
def test_standardabend_n_stern_20_exponentiell_und_18_fast_fest():
    n, ni = K.n_stern_kette(6, 15.0, 3.0, SEG0, 0.02, start=15, nmax=40, k=1)
    assert (n, round(ni, 2)) == (20, 19.82)
    nf, nfi = K.n_stern_kette(6, 15.0, 3.0, SEG0, 0.02, start=15, nmax=20, k=8)
    assert (nf, round(nfi, 2)) == (18, 17.09)


def test_standardabend_verlust_bei_19_20_21_bechern():
    werte = {n: rund(K.lauf(n, 6, 15.0, 3.0, SEG0, 1)["frac"], 1) for n in (19, 20, 21)}
    assert werte == {19: 2.6, 20: 1.9, 21: 1.4}
    assert rund(K.lauf(20, 6, 15.0, 3.0, SEG0, 1)["frac"], 2) == 1.88


def test_faustregeln_im_standardabend_lassen_17_6_5_9_und_3_4_prozent_entgehen():
    marke = E.marken(STD.a_peak, STD.ziel_anteil)
    assert round(STD.a_peak, 2) == 10.80 and marke == {"little": 11, "poisson": 16, "erlang_b": 18}
    verlust = {k: rund(K.lauf(n, 6, 15.0, 3.0, SEG0, 1)["frac"]) for k, n in marke.items()}
    assert verlust == {"little": 17.6, "poisson": 5.9, "erlang_b": 3.4}


def test_little_bei_fast_fester_spuelzeit_laesst_14_2_prozent_entgehen():
    assert rund(K.lauf(11, 6, 15.0, 3.0, SEG0, 8)["frac"]) == 14.2


def test_zielmasse_20_19_22_und_der_andrang_verursacht_96_prozent():
    fe = E.kurvenfenster(STD.a_peak, STD.ziel_anteil, 40, lambda n: K.lauf(int(n), 6, 15.0, 3.0, SEG0, 1))
    zm = E.zielmasse(fe, STD.seg, STD.ziel_anteil, lambda n: K.lauf(int(n), 6, 15.0, 3.0, SEG0, 1))
    assert zm["nstern"] == {"ausgabe": 20, "zeit": 19, "andrang": 22}
    assert rund(zm["andrang_anteil"], 0) == 96
    assert (rund(zm["masse"]["ausgabe"][20], 2), rund(zm["masse"]["zeit"][20], 2), rund(zm["masse"]["andrang"][20], 2)) == (1.88, 1.32, 2.80)


def test_spueler_raster_fassung_1_gegen_6_und_12():
    d = F.laden_spueler()
    n = {(z["cap"], z["w"], z["k"]): z["N"] for z in d["zeilen"]}
    assert [n[(c, 3.0, 1)] for c in C.SPUELER_FASSUNGEN] == [39, 24, 21, 21, 20, 20]
    assert [n[(c, 3.0, 8)] for c in C.SPUELER_FASSUNGEN] == [36, 19, 18, 18, 18, 18]
    assert [n[(c, 5.0, 1)] for c in C.SPUELER_FASSUNGEN] == [56, 39, 31, 28, 26, 25]
    assert [n[(c, 5.0, 8)] for c in C.SPUELER_FASSUNGEN] == [53, 33, 23, 21, 20, 20]
    assert n[(1, 3.0, 1)] / n[(6, 3.0, 1)] == pytest.approx(1.95)           # Fassung 1 fast verdoppelt N*


def test_spueler_raster_zellen_gegen_neu_gerechnet():
    d = F.laden_spueler()
    for cap, w, k in ((1, 3.0, 1), (2, 5.0, 8), (12, 3.0, 8)):
        z = next(x for x in d["zeilen"] if (x["cap"], x["w"], x["k"]) == (cap, w, k))
        neu = F.spueler_zelle(cap, w, k)
        assert neu["N"] == z["N"] and neu["Ni"] == pytest.approx(z["Ni"], rel=1e-9)


def test_fassung_1_ist_ein_engpass_die_spuelkapazitaet_liegt_unter_der_ausgaberate():
    assert 1 / 3.0 < 0.6 <= 6 / 3.0 and 1 / 5.0 < 0.6


def test_zustandszahlen_und_live_grenzen():
    assert (K.zustandszahl(26, 6, 1), K.zustandszahl(26, 6, 8)) == (15274, 119546)
    assert {c: (E.live_n_max(c, 1), E.live_n_max(c, 8)) for c in (1, 6, 12)} == {1: (60, 34), 6: (40, 20), 12: (35, 19)}
    assert E.live_n_max(1, 8) < 36                                           # N* der Tabelle für Fassung 1, fast fest: über der Rechengrenze
    assert E.restwert_n_max(6) == 28


# ---------------------------------------------------------------- Reiter 2: Regelraster (gefroren)
def test_regelraster_umfang_und_instanzmengen(regeln):
    assert regeln["n_instanzen"] == C.N_INSTANZEN == 120 and set(regeln["seed"].values()) == set(C.SEED_MENGE.values())
    for menge in "AB":
        for k in ("1", "8"):
            assert len(regeln[menge][k]) == 120


def test_instanzmengen_gegen_neu_erzeugt(regeln):
    for menge in "AB":
        neu = R.instanzen(menge)
        for alt, n in zip(regeln[menge]["1"], neu):
            assert alt["a_peak"] == pytest.approx(n["a_peak"], rel=1e-12) and alt["cap"] == n["cap"]
        assert [z["a_peak"] for z in regeln[menge]["1"]] == [z["a_peak"] for z in regeln[menge]["8"]]


def test_regelraster_zellen_gegen_neu_gerechnet(regeln):
    for menge, k, idx in (("B", 1, 3), ("A", 8, 7)):
        alt = regeln[menge][str(k)][idx]
        neu = F.regel_zeile(idx, R.instanzen(menge)[idx], k)
        for schluessel in ("N_0.0", "N_0.05"):
            assert neu[schluessel] == alt[schluessel]
        assert neu["Ni_0.0"] == pytest.approx(alt["Ni_0.0"], rel=1e-9)


def test_little_trifft_nie(tab):
    for f in C.FORMEN:
        z = zeile(tab[f], "little", "Standard")
        assert z["treffer_a"] == 0.0 and z["treffer_b"] == 0.0
    assert round(zeile(tab["exp"], "little", "Standard")["ue_mittel"], 2) == -6.85 and round(zeile(tab["fest"], "little", "Standard")["ue_mittel"], 2) == -5.13


def test_poisson_quantil_standard_trifft_7_5_prozent_exponentiell_und_32_5_prozent_fast_fest(tab):
    e, f = zeile(tab["exp"], "poisson", "Standard"), zeile(tab["fest"], "poisson", "Standard")
    assert (rund(e["treffer_b"]), round(e["ue_mittel"], 2)) == (7.5, -2.70)
    assert (rund(f["treffer_b"]), round(f["ue_mittel"], 2)) == (32.5, -0.98)


def test_poisson_quantil_abgestimmt(tab):
    e, f = zeile(tab["exp"], "poisson", "abgestimmt"), zeile(tab["fest"], "poisson", "abgestimmt")
    assert (e["p"], rund(e["treffer_a"]), rund(e["treffer_b"]), round(e["ue_mittel"], 2), e["ue_p"]) == (0.999, 97.5, 93.3, 2.21, [0.0, 2.0, 5.0])
    assert (f["p"], rund(f["treffer_a"]), rund(f["treffer_b"]), round(f["ue_mittel"], 2)) == (0.98, 91.7, 85.0, 0.40)


def test_erlang_b_standard_trifft_44_2_prozent_exponentiell_und_88_3_prozent_fast_fest(tab):
    e, f = zeile(tab["exp"], "erlang_b", "Standard"), zeile(tab["fest"], "erlang_b", "Standard")
    assert (rund(e["treffer_b"]), round(e["ue_mittel"], 2)) == (44.2, -1.30)
    assert (rund(f["treffer_b"]), round(f["ue_mittel"], 2), f["ue_p"]) == (88.3, 0.42, [-1.0, 1.0, 2.0])


def test_erlang_b_abgestimmt(tab):
    e, f = zeile(tab["exp"], "erlang_b", "abgestimmt"), zeile(tab["fest"], "erlang_b", "abgestimmt")
    assert (round(e["p"], 5), rund(e["treffer_a"]), rund(e["treffer_b"]), round(e["ue_mittel"], 2)) == (0.00384, 90.0, 86.7, 1.09)
    assert (round(f["p"], 4), rund(f["treffer_a"]), rund(f["treffer_b"]), round(f["ue_mittel"], 2)) == (0.0238, 90.0, 85.0, 0.13)


def test_sicherheitszuschlag(tab):
    e, f = zeile(tab["exp"], "sicherheit", "Standard"), zeile(tab["fest"], "sicherheit", "Standard")
    assert (rund(e["treffer_b"]), rund(f["treffer_b"])) == (10.0, 46.7)
    ea, fa = zeile(tab["exp"], "sicherheit", "abgestimmt"), zeile(tab["fest"], "sicherheit", "abgestimmt")
    assert (ea["p"], rund(ea["treffer_b"]), round(ea["ue_mittel"], 2)) == (2.9, 83.3, 0.94)
    assert (fa["p"], rund(fa["treffer_b"]), round(fa["ue_mittel"], 2)) == (2.05, 85.0, 0.41)


def test_abgestimmte_regeln_erreichen_auf_menge_b_nicht_durchweg_die_90_prozent(tab):
    """Abgestimmt wird auf mindestens 90 % auf Menge A; auf der anderen Menge B liegen die Quoten zwischen 83,3 und 93,3 %."""
    b = [z["treffer_b"] for f in C.FORMEN for z in tab[f] if z["fassung"] == "abgestimmt"]
    assert rund(min(b)) == 83.3 and rund(max(b)) == 93.3 and min(b) < C.ZIEL_TREFFER


def test_abstimmung_gilt_nur_fuer_die_form(regeln):
    ef = {z["regel"]: z for z in E.uebertragung(regeln, "exp", "fest")}
    fe = {z["regel"]: z for z in E.uebertragung(regeln, "fest", "exp")}
    assert all(rund(z["treffer_b"]) == 98.3 for z in ef.values())
    assert [round(ef[r]["ue_mittel"], 2) for r in ("poisson", "erlang_b", "sicherheit")] == [3.92, 2.81, 2.66]
    assert [rund(fe[r]["treffer_b"]) for r in ("poisson", "erlang_b", "sicherheit")] == [37.5, 30.0, 38.3]
    assert [round(fe[r]["ue_mittel"], 2) for r in ("poisson", "erlang_b", "sicherheit")] == [-1.32, -1.58, -1.31]


def test_spuelzeit_form_aendert_nstern_um_1_7_becher_im_mittel(regeln):
    fe = E.form_effekt(regeln)
    assert round(fe["mittel"], 2) == 1.72 and fe["p"] == [1.0, 1.0, 3.0] and rund(fe["anteil_null"]) == 3.3 and fe["n"] == 120


def test_zuschlag_fuer_souvenir(regeln):
    z = {f: {x["name"]: x for x in E.zuschlag_tabelle(regeln, f)["zeilen"]} for f in C.FORMEN}
    assert (rund(z["exp"]["kein Zuschlag"]["treffer_b"]), rund(z["fest"]["kein Zuschlag"]["treffer_b"])) == (11.7, 5.8)
    assert (rund(z["exp"]["Massenbilanz (f = 1)"]["treffer_b"]), round(z["exp"]["Massenbilanz (f = 1)"]["ue_mittel"], 1), round(z["fest"]["Massenbilanz (f = 1)"]["ue_mittel"], 1)) == (100.0, 1.7, 1.6)
    a_e, a_f = z["exp"]["abgestimmt auf Menge A"], z["fest"]["abgestimmt auf Menge A"]
    assert (a_e["f"], rund(a_e["treffer_a"]), rund(a_e["treffer_b"]), round(a_e["ue_mittel"], 2)) == (0.3, 91.7, 81.7, -0.02)
    assert (a_f["f"], rund(a_f["treffer_a"]), rund(a_f["treffer_b"]), round(a_f["ue_mittel"], 2)) == (0.4, 90.8, 92.5, 0.11)


def test_zuschlag_verhaeltnis_zusatzbecher_zu_souvenir_bechern_streut(regeln):
    zt = E.zuschlag_tabelle(regeln, "exp")
    assert [round(x, 2) for x in zt["verhaeltnis_p"]] == [0.42, 0.52, 0.60]
    assert (round(zt["verhaeltnis_min"], 2), round(zt["verhaeltnis_max"], 2)) == (0.21, 0.67)
    zf = E.zuschlag_tabelle(regeln, "fest")
    assert [round(x, 2) for x in zf["verhaeltnis_p"]] == [0.53, 0.59, 0.66] and (round(zf["verhaeltnis_min"], 2), round(zf["verhaeltnis_max"], 2)) == (0.24, 0.70)


# ---------------------------------------------------------------- Reiter 3: Zeitlagen und Restwert
def test_zeitlagen_verhaeltnis_zu_den_souvenir_bechern():
    d = F.laden_zeitlagen()
    v = {z["name"]: round(E.zeitlagen_verhaeltnis(z)["verhaeltnis_souvenir"], 2) for z in d["zeilen"]}
    assert v == {"Andrang in der Mitte (Standard)": 0.52, "Andrang am Ende": 0.77, "Andrang am Anfang": 0.34, "gleichmäßig (0,40 je min)": 0.66,
                 "Vorlauf 120 min": 0.62, "Vorlauf 240 min": 0.74, "Nachlauf 120 min": 0.44, "Nachlauf 240 min": 0.36}


def test_zusatzbecher_je_prozentpunkt_im_standardabend_0_41_gegen_massenbilanz_0_84_und_0_79():
    mitte = next(z for z in F.laden_zeitlagen()["zeilen"] if z["name"] == "Andrang in der Mitte (Standard)")
    zus = E.zeitlagen_verhaeltnis(mitte)
    assert (round(zus["je_prozentpunkt"], 2), round(zus["masse_ausgaben"], 2), round(zus["masse_souvenir"], 2)) == (0.41, 0.84, 0.79)
    assert (round(zus["verhaeltnis_ausgaben"], 2), round(zus["verhaeltnis_souvenir"], 2)) == (0.49, 0.52)
    assert (mitte["N0"], mitte["N5"]) == (20, 22) and round(mitte["souv5"], 2) == 3.93


def test_zeitlagen_zellen_gegen_neu_gerechnet():
    d = F.laden_zeitlagen()
    for name in ("Andrang am Ende", "Vorlauf 120 min"):
        alt = next(z for z in d["zeilen"] if z["name"] == name)
        neu = F.zeitlage_zeile(name, C.ZEITLAGEN_TABELLE[name])
        assert (neu["N0"], neu["N5"]) == (alt["N0"], alt["N5"]) and neu["souv5"] == pytest.approx(alt["souv5"], rel=1e-9)


def test_restwert_fenster_des_standardabends():
    res = RW.restwert(20, 6, 15.0, 3.0, C.ZEITLAGEN["mitte"], 1)
    assert [round(f["rho"], 2) for f in res["fenster"]] == [1.14, 1.14, 1.02, 0.63, 0.15, 0.00, 0.00]
    assert round(res["fenster"][5]["rho"], 3) == 0.002
    assert [round(100 * f["anteil"]) for f in res["fenster"]] == [5, 9, 17, 22, 22, 15, 10]
    assert (round(res["g0"], 3), round(res["spart"], 3), round(res["kostet"], 3)) == (0.502, 0.434, 0.570)
    assert round(res["rho_gesamt"], 3) == 0.531 and round(100 * res["additivitaet"], 1) == 4.1
    assert round(sum(f["rho"] * f["anteil"] for f in res["fenster"]), 3) == 0.508                 # gewichtetes Mittel der Fensterwerte, nicht rho_gesamt
    assert round(100 * RW.anteil_ohne_kosten(res)) == 25


def test_restwert_anteil_je_fenster_summiert_zu_eins_und_ist_der_massenanteil():
    res = RW.restwert(20, 6, 15.0, 3.0, C.ZEITLAGEN["mitte"], 1)
    assert sum(f["anteil"] for f in res["fenster"]) == pytest.approx(1.0, abs=1e-9)
    ganz = K.lauf(20, 6, 15.0, 3.0, [(d, lam, 0.01) for d, lam in C.ZEITLAGEN["mitte"]], 1)
    assert res["M_alle"] == pytest.approx(ganz["souv_sum"], rel=0.05)


def test_zusatzbecher_im_standardabend_aus_der_kette_und_nicht_nur_aus_der_datei():
    n0, i0 = K.n_stern_kette(6, 15.0, 3.0, SEG0, 0.02, start=15, nmax=40, k=1)
    n5, i5 = K.n_stern_kette(6, 15.0, 3.0, STD.segs(0.05), 0.02, start=15, nmax=40, k=1)
    assert (n0, n5, round(i5 - i0, 2)) == (20, 22, 2.05)
    souv = K.lauf(22, 6, 15.0, 3.0, STD.segs(0.05), 1)["souv_sum"]
    assert round((i5 - i0) / souv, 2) == 0.52


# ---------------------------------------------------------------- Simulationsprobe
def test_simulationsprobe_fester_spuelzeit_gegen_die_kette_erlang_8():
    u = E.sim_uebersicht(F.laden_sim())
    assert u["n"] == 120 and u["abende"] == 2000
    assert (round(u["exp"]["mittel"], 2), u["exp"]["mehr"], u["exp"]["gleich"], u["exp"]["weniger"]) == (-0.26, 0, 91, 29)
    assert (round(u["erlang4"]["mittel"], 2), u["erlang4"]["ueber_ziel"]) == (0.14, 26)
    assert (round(u["fest"]["mittel"], 2), u["fest"]["ueber_ziel"], u["fest"]["mehr"], u["fest"]["gleich"], u["fest"]["weniger"]) == (0.28, 36, 36, 79, 5)
    assert u["fest"]["nicht_gefunden"] == 0 and u["fest"]["p"][2] == 1.0


def test_fassung_1_mit_souvenir_simulation_bestaetigt_die_kette():
    """Offene Frage des Plans (eine Abweichung z = −3,12 bei Fassung 1, N = 24, q = 5 %): zwölf unabhängige Läufe zu je 3000 Abenden, Mittel der z-Werte."""
    seg = C.ZEITLAGEN["mitte"]
    kette = K.lauf(24, 1, 15.0, 3.0, [(d, lam, 0.05) for d, lam in seg], 1)["frac"]
    assert rund(kette, 3) == 13.152
    zs = []
    for i in range(12):
        s = S.simuliere(24, 1, 15.0, 3.0, 0.05, seg, 3000, 7919 * (i + 1))
        zs.append((s["frac"] - kette) / s["se"])
    assert abs(np.mean(zs)) < 1.0                       # der Mittelwert von zwölf z-Werten hat Standardabweichung 0,29
    assert max(abs(z) for z in zs) < 3.5
