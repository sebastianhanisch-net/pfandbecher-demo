"""Verdikte: jede Aussage in Text und Art gegen die Zahlen, aus denen sie entsteht (reine Funktionen, die App zeigt nur ihr Ergebnis)."""

import pytest

import pfd_chain as K
import pfd_constants as C
import pfd_evaluation as E
import pfd_frozen as F
import pfd_restwert as RW


def _lauf_fn(s):
    return lambda n: K.lauf(int(n), s.cap, s.m_u, s.w, s.segs(), s.k)


def _kurve(s):
    marke = E.marken(s.a_peak, s.ziel_anteil)
    fe = E.kurvenfenster(s.a_peak, s.ziel_anteil, E.live_n_max(s.cap, s.k), _lauf_fn(s), n_user=s.n, extra_ns=tuple(marke.values()))
    loss = {k: (fe["ergebnisse"][v]["frac"] if v in fe["ergebnisse"] else None) for k, v in marke.items()}
    return fe, marke, loss


# ---------------------------------------------------------------- Zahlenformate
def test_zahl_und_prozent_mit_dezimalkomma():
    assert E.zahl(2.0) == "2,0" and E.zahl(0.126, 2) == "0,13" and E.zahl(12345.0, 0) == "12345"
    assert E.prozent(0.0188, 1) == "1,9" and E.prozent(0.5, 0) == "50"


# ---------------------------------------------------------------- Reiter 1
def test_verdict_kurve_standardabend():
    s = E.Settings()
    fe, marke, loss = _kurve(s)
    kind, text = E.verdict_kurve(s, fe, marke, loss)
    assert fe["nstern"] == 20 and marke["little"] == 11
    assert kind == "warning"                                           # Little verfehlt das Ziel
    assert "N* = 20" in text and f"= {marke['little']} Becher" in text
    assert f"lässt {E.prozent(loss['little'])} % der Ausgaben entgehen" in text
    assert loss["little"] > s.ziel_anteil


def test_verdict_kurve_zeigt_success_wenn_little_das_ziel_haelt():
    s = E.Settings()
    fe, marke, _ = _kurve(s)
    kind, text = E.verdict_kurve(s, fe, marke, {"little": 0.01, "poisson": 0.01, "erlang_b": 0.01})
    assert kind == "success" and "lässt 1,0 % der Ausgaben entgehen" in text


def test_verdict_kurve_ohne_nstern_ist_eine_warnung():
    s = E.Settings(zeitlage="mitte", cap=1, w=8.0, ziel=0.5)
    fe, marke, loss = _kurve(s)
    kind, text = E.verdict_kurve(s, fe, marke, loss)
    assert fe["nstern"] is None and kind == "warning"
    assert f"Bis {fe['live_max']} Becher" in text and "nicht erreicht" in text


def test_verdict_kurve_nennt_die_andere_spuelzeit_form_aus_der_gefrorenen_tabelle():
    s = E.Settings()
    fe, marke, loss = _kurve(s)
    sp = F.laden_spueler()
    _, text = E.verdict_kurve(s, fe, marke, loss, sp)
    n_fest = E.spueler_nachschlagen(sp, 6, 3.0, 8)["N"]
    assert f"Bei Spülzeit fast fest (Erlang-8): N* = {n_fest} (gefrorene Tabelle" in text
    # andere Einstellung (Gebrauch 20): das Raster gilt nicht, der Satz fehlt
    s2 = E.Settings(m_u=20.0)
    fe2, marke2, loss2 = _kurve(s2)
    assert "gefrorene Tabelle" not in E.verdict_kurve(s2, fe2, marke2, loss2, sp)[1]


def test_kurvenfenster_enthaelt_nstern_und_den_vorgaenger():
    s = E.Settings()
    fe, _, _ = _kurve(s)
    erg = fe["ergebnisse"]
    n = fe["nstern"]
    assert erg[n]["frac"] <= s.ziel_anteil < erg[n - 1]["frac"]
    assert n - 1 <= fe["nstern_i"] <= n
    assert len(erg) <= 40 and s.n in erg


@pytest.mark.parametrize("kw,erwartet", [({}, (20, 19, 22)), ({"zeitlage": "gleichmaessig"}, (16, 16, 16)), ({"form": "fest"}, (18, 17, 19))])
def test_verdict_zielmass_nennt_die_drei_massen(kw, erwartet):
    s = E.Settings(**kw)
    fe, _, _ = _kurve(s)
    zm = E.zielmasse(fe, s.seg, s.ziel_anteil, _lauf_fn(s))
    assert (zm["nstern"]["ausgabe"], zm["nstern"]["zeit"], zm["nstern"]["andrang"]) == erwartet
    kind, text = E.verdict_zielmass(zm, s.ziel)
    assert all(f"{n}" in text for n in erwartet)
    assert (kind == "success") == (len(set(erwartet)) == 1)
    if zm["peak_ist_alles"]:
        assert "keinen Andrang" in text
    else:
        assert 0.9 < zm["andrang_anteil"] <= 1.0 and f"{E.prozent(zm['andrang_anteil'], 0)} %" in text


def test_zielmass_definitionen_gegen_die_kette():
    """Maß 2: Zeit ohne sauberen Becher durch Dauer; Maß 3: entgangen im Andrang durch Ausgaben im Andrang."""
    s = E.Settings()
    fe, _, _ = _kurve(s)
    zm = E.zielmasse(fe, s.seg, s.ziel_anteil, _lauf_fn(s))
    r = K.lauf(20, s.cap, s.m_u, s.w, s.segs(), 1)
    assert zm["masse"]["zeit"][20] == pytest.approx(r["leer_sum"] / 210.0)
    assert zm["masse"]["andrang"][20] == pytest.approx(r["lost"][1] / (90.0 * 0.6))
    assert zm["masse"]["ausgabe"][20] == pytest.approx(r["lost_sum"] / 84.0)
    assert zm["peak"] == 1


def test_ist_standardraster():
    assert E.ist_standardraster(E.Settings())
    assert E.ist_standardraster(E.Settings(cap=1, w=5.0, form="fest", n=50))
    assert not E.ist_standardraster(E.Settings(zeitlage="ende"))
    assert not E.ist_standardraster(E.Settings(m_u=14.0))
    assert not E.ist_standardraster(E.Settings(q=1.0))
    assert not E.ist_standardraster(E.Settings(ziel=3.0))


def test_verdict_spueler_nennt_die_rasterwerte():
    d = F.laden_spueler()
    for w in C.SPUELER_ZEITEN:
        kind, text = E.verdict_spueler(d, w)
        z = {c: E.spueler_nachschlagen(d, c, w, 1)["N"] for c in C.SPUELER_FASSUNGEN}
        assert kind == "info"
        assert f"N* = {z[1]} Becher" in text and f"gegen {z[6]} bei Fassung 6" in text
        diff = max(z[c] for c in (3, 4, 6, 12)) - min(z[c] for c in (3, 4, 6, 12))
        assert (f"Unterschied höchstens {diff}" in text) == (diff <= 2)
        assert (f"um bis zu {diff} Becher" in text) == (diff > 2)


def test_verdict_spueler_unvollstaendiges_raster():
    kind, text = E.verdict_spueler({"zeilen": []}, 3.0)
    assert kind == "warning" and "unvollständig" in text


# ---------------------------------------------------------------- Reiter 2
def test_verdict_faustregeln_nennt_trefferquoten_und_den_gegenfall():
    d = F.laden_regeln()
    tab = {f: E.regeltabelle(d, f) for f in C.FORMEN}
    kind, text = E.verdict_faustregeln(tab["exp"], tab["fest"])
    assert kind == "info"

    def z(form, regel, fassung):
        return next(x for x in tab[form] if x["regel"] == regel and x["fassung"] == fassung)

    assert f"Little trifft das Ziel in {E.prozent(z('exp', 'little', 'Standard')['treffer_b'])} %" in text
    assert f"trifft bei fast fester Spülzeit schon in {E.prozent(z('fest', 'erlang_b', 'Standard')['treffer_b'])} %" in text
    assert f"(bei exponentieller {E.prozent(z('exp', 'erlang_b', 'Standard')['treffer_b'])} %)" in text
    assert "trifft in 7,5 % bzw. 32,5 %" in text and "88,3 %" in text and "44,2 %" in text
    # der Gegenfall gilt wirklich: Erlang B ohne Abstimmung trifft bei fast fester Spülzeit häufiger als bei exponentieller
    assert z("fest", "erlang_b", "Standard")["treffer_b"] > z("exp", "erlang_b", "Standard")["treffer_b"]
    assert z("exp", "poisson", "Standard")["treffer_b"] < 0.5


def test_verdict_faustregeln_unvollstaendig():
    assert E.verdict_faustregeln([], [])[0] == "warning"


def test_regeltabelle_abgestimmt_erreicht_das_abstimmziel_auf_menge_a():
    d = F.laden_regeln()
    for form in C.FORMEN:
        for zl in E.regeltabelle(d, form):
            if zl["fassung"] == "abgestimmt":
                assert zl["treffer_a"] >= C.ZIEL_TREFFER - 1e-12, (form, zl["regel"])


def test_form_effekt_und_uebertragung_gegen_neu_gerechnete_summen():
    d = F.laden_regeln()
    fe = E.form_effekt(d)
    e, f = E.lade_zeilen(d, "B", "exp"), E.lade_zeilen(d, "B", "fest")
    diffs = [x["N_0.0"] - y["N_0.0"] for x, y in zip(e, f)]
    assert fe["n"] == len(diffs) == C.N_INSTANZEN
    assert fe["mittel"] == pytest.approx(sum(diffs) / len(diffs))
    assert fe["anteil_null"] == pytest.approx(sum(1 for x in diffs if x == 0) / len(diffs))
    assert fe["mittel"] > 0                                                     # exponentielle Spülzeit braucht im Mittel mehr Becher


# ---------------------------------------------------------------- Reiter 3
def test_zusatz_becher_rechnet_beide_massenbilanzen():
    zus = E.zusatz_becher(19.8, 21.9, 5.0, 84.0, 3.9)
    assert zus["dn"] == pytest.approx(2.1) and zus["je_prozentpunkt"] == pytest.approx(0.42)
    assert zus["masse_ausgaben"] == pytest.approx(0.84) and zus["masse_souvenir"] == pytest.approx(0.78)
    assert zus["verhaeltnis_ausgaben"] == pytest.approx(2.1 / 4.2) and zus["verhaeltnis_souvenir"] == pytest.approx(2.1 / 3.9)
    assert E.zusatz_becher(19.8, 21.9, 5.0, 84.0, 0.0)["verhaeltnis_souvenir"] is None


def test_verdict_zusatz_nennt_zahlen_und_keine_haelfte_als_konstante():
    kind, text = E.verdict_zusatz(E.zusatz_becher(19.8, 21.9, 5.0, 84.0, 3.9), 5.0, "Andrang in der Mitte")
    assert kind == "info" and "keine Konstante" in text and "0,54" in text and "0,42" in text


def test_verdict_zeitlagen_gegen_die_gefrorene_tabelle():
    d = F.laden_zeitlagen()
    kind, text = E.verdict_zeitlagen(d)
    v = {z["name"]: E.zeitlagen_verhaeltnis(z)["verhaeltnis_souvenir"] for z in d["zeilen"]}
    assert len(v) == len(C.ZEITLAGEN_TABELLE) == 8
    assert f"Andrang am Ende {E.zahl(v['Andrang am Ende'], 2)}" in text and f"zwischen {E.zahl(min(v.values()), 2)} und {E.zahl(max(v.values()), 2)}" in text
    assert min(v.values()) < 0.5 < max(v.values())          # „die Hälfte“ ist kein fester Wert


def test_verdict_restwert_nennt_fenster_und_anteil():
    seg = C.ZEITLAGEN["mitte"]
    res = RW.restwert(20, 6, 15.0, 3.0, seg, 1)
    anteil = RW.anteil_ohne_kosten(res)
    kind, text = E.verdict_restwert(res, anteil)
    assert kind == "info" and f"für den ganzen Abend (Souvenir-Anteil in allen Fenstern zugleich) {E.zahl(res['rho_gesamt'], 2)}" in text
    assert "gewichtet" not in text                                                                # rho_gesamt ist nicht das gewichtete Mittel der Fensterwerte
    assert res["fenster"][0]["rho"] > 1.0 > res["fenster"][3]["rho"] > res["fenster"][-1]["rho"]       # früh kostet ein verlorener Becher mehr als ein Zusatzbecher spart, am Ende nichts
    assert res["fenster"][-1]["rho"] < 0.01 and "Absolut ist das wenig" not in text               # g0 = 0,50 ist nicht klein
    assert f"{E.prozent(anteil, 0)} % der Souvenir-Becher gehen in Fenstern verloren" in text


def test_verdict_restwert_ohne_verluste_sagt_gratis():
    res = RW.restwert(30, 12, 8.0, 1.0, C.ZEITLAGEN["gleichmaessig"], 1)
    kind, text = E.verdict_restwert(res, None)
    assert res["g0"] <= 1e-9 and "kostet nichts" in text


def test_verdict_restwert_bei_winzigem_wert_nennt_die_absolute_groesse():
    res = RW.restwert(40, 6, 15.0, 3.0, C.ZEITLAGEN["mitte"], 1)
    assert 1e-9 < res["g0"] < 0.01
    kind, text = E.verdict_restwert(res, RW.anteil_ohne_kosten(res))
    assert f"nur {E.zahl(res['g0'], 4)} entgangene Ausgaben je Abend" in text


def test_zuschlag_tabelle_massenbilanz_trifft_immer_aber_mit_ueberschuss():
    d = F.laden_regeln()
    for form in C.FORMEN:
        zt = E.zuschlag_tabelle(d, form)
        namen = {z["name"]: z for z in zt["zeilen"]}
        assert namen["Massenbilanz (f = 1)"]["treffer_b"] == 1.0 and namen["Massenbilanz (f = 1)"]["ue_mittel"] > 1.0
        assert namen["kein Zuschlag"]["treffer_b"] < 0.2
        assert 0.0 < zt["verhaeltnis_min"] < zt["verhaeltnis_p"][1] < zt["verhaeltnis_max"] < 1.0


def test_verdict_sim_gegen_die_gefrorene_probe():
    d = F.laden_sim()
    u = E.sim_uebersicht(d)
    kind, text = E.verdict_sim(u)
    assert kind == "info"
    assert f"{u['abende']} Abende je Zelle, {u['n']} Instanzen der Menge B" in text
    assert f"im Mittel {E.zahl(abs(u['exp']['mittel']), 2)} Becher {'weniger' if u['exp']['mittel'] < 0 else 'mehr'} als N* der Kette" in text
    assert f"in {u['fest']['ueber_ziel']} von {u['n']} Instanzen über 2 %" in text
    # die Aussage „Kette unterschätzt N* bei gleichmäßigerem Gebrauch“ stimmt mit den Daten: positiver Mittelwert, 90-%-Perzentil höchstens ein Becher
    assert u["erlang4"]["mittel"] > 0 and u["fest"]["mittel"] > u["erlang4"]["mittel"] > 0 and u["fest"]["p"][2] <= 1.0


def test_sim_zeilen_gehoeren_zu_den_instanzen_der_menge_b_mit_fast_fester_spuelzeit():
    regeln = F.laden_regeln()
    for sz, rz in zip(F.laden_sim()["zeilen"], regeln["B"]["8"]):
        assert sz["idx"] == rz["idx"] and sz["Nk"] == rz["N_0.0"]
