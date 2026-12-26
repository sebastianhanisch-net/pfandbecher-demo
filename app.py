"""Wie viele Becher braucht ein Abend? – interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein erfundener Abend mit Pfandbechern im Kreislauf (Ausgabe, Gebrauch, Rückgabe, Spülen) und Souvenirjägern. Verglichen werden die exakte Markov-Kette, die
Faustregeln Little, Poisson-Quantil und Erlang B und die Zerlegung des Abends in Fenster (Restwert eines Souvenir-Bechers). Anwendungsbeispiel, keine Beratung;
alle Zahlen sind Modellannahmen.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import pfd_chain as K
import pfd_constants as C
import pfd_evaluation as E
import pfd_frozen as F
import pfd_handbeispiel as HB
import pfd_presets as P
import pfd_restwert as RW
import pfd_rules as R
import pfd_sim as S
import pfd_texts as T
import pfd_visualization as V
from pfd_layout import dunkles_design, kopf_css
from pfd_tafeln import poisson_cdf_table
from pfd_zufall import strom_seed

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Wie viele Becher braucht ein Abend? – Sebastian Hanisch", layout="wide")

z, pz = E.zahl, E.prozent


# --- Rechnungen mit Zwischenspeicher -------------------------------------------------------------------------------------------------------

@st.cache_data(show_spinner=False, max_entries=800)
def _lauf(N, cap, m_u, w, k, segs):
    return K.lauf(N, cap, m_u, w, [tuple(s) for s in segs], k)


def _lauf_fn(s, q_anteil=None):
    segs = tuple(s.segs(q_anteil))
    return lambda n: _lauf(int(n), s.cap, s.m_u, s.w, s.k, segs)


@st.cache_data(show_spinner=False, max_entries=24)
def _fenster(s):
    marke = E.marken(s.a_peak, s.ziel_anteil)
    live = E.live_n_max(s.cap, s.k)
    return E.kurvenfenster(s.a_peak, s.ziel_anteil, live, _lauf_fn(s), n_user=s.n, extra_ns=tuple(marke.values()))


@st.cache_data(show_spinner=False, max_entries=24)
def _zielmasse(s):
    return E.zielmasse(_fenster(s), s.seg, s.ziel_anteil, _lauf_fn(s))


@st.cache_data(show_spinner=False, max_entries=24)
def _nstern_exp(zeitlage, cap, m_u, w, q_anteil, ziel_anteil):
    """N* (ganz und interpoliert) der Kette mit exponentieller Spülzeit (Reiter 3 rechnet nur mit ihr)."""
    segs = [(d, lam, q_anteil) for d, lam in C.ZEITLAGEN[zeitlage]]
    live = E.live_n_max(cap, 1)
    a = max(lam for _, lam in C.ZEITLAGEN[zeitlage]) * (m_u + w)
    return K.n_stern_kette(cap, m_u, w, segs, ziel_anteil, start=max(1, min(live, int(1.5 * a))), nmax=live, k=1)


@st.cache_data(show_spinner=False, max_entries=12)
def _restwert(N, zeitlage, cap, m_u, w):
    seg = C.ZEITLAGEN[zeitlage]
    return RW.restwert(N, cap, m_u, w, seg, 1, lauf=lambda n, segs: _lauf(n, cap, m_u, w, 1, tuple(segs)))


@st.cache_data(show_spinner=False, max_entries=24)
def _abend(s):
    seg = [(d, lam) for d, lam in s.seg]
    return S.simuliere(s.n, s.cap, s.m_u, s.w, s.q_anteil, seg, 1, strom_seed(s.seed, 1), gebrauch="exp", spuel="exp" if s.form == "exp" else "fest", spur=True)


@st.cache_data(show_spinner=False, max_entries=8)
def _gegenprobe(s, gebrauch, spuel):
    seg = [(d, lam) for d, lam in s.seg]
    return S.simuliere(s.n, s.cap, s.m_u, s.w, s.q_anteil, seg, C.N_SIM, strom_seed(s.seed, 2), gebrauch=gebrauch, spuel=spuel)


@st.cache_resource(show_spinner=False)
def _regeln_daten():
    return F.laden_regeln()


@st.cache_resource(show_spinner=False)
def _spueler_daten():
    return F.laden_spueler()


@st.cache_resource(show_spinner=False)
def _zeitlagen_daten():
    return F.laden_zeitlagen()


@st.cache_resource(show_spinner=False)
def _sim_daten():
    return F.laden_sim()


# --- Kopf, Einleitung, Seitenleiste ----------------------------------------------------------------------------------------------------------

st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🥤 Wie viele Becher braucht ein Abend?")
st.markdown(T.EINLEITUNG)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/pfandbecher-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Stellen Sie sich einen Glühweinstand vor, an dem Pfandbecher im Kreis laufen: Der Gast trinkt, gibt den Becher zurück, die Spülmaschine reinigt ihn, und er geht wieder an den Tresen. Manche Gäste behalten den Becher als Andenken (Souvenir). Ist kein sauberer Becher da, entgeht die Ausgabe. Die Demo rechnet an einem erfundenen Abend, wie viele Becher nötig sind, damit nur ein kleiner, vorher festgelegter Anteil der Ausgaben entgeht. Sie vergleicht die genaue Rechnung mit einfachen Faustregeln, zeigt, wie stark Spülmaschine und Spülzeit mitbestimmen, und fragt, wann ein mitgenommener Becher wirklich etwas kostet. Alle Raten, Zeiten und Anteile sind erfunden; es ist ein Anwendungsbeispiel, keine Beratung.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/pfandbecher-erklaert.html)
        """
    )
# erklaerseite:einfach:end
st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

P.load_permalink_settings()
P.init_session_state_defaults()

with st.sidebar:
    P.sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Abend**")
    zeitlage = st.selectbox("Zeitlage des Andrangs", C.ZEITLAGEN, format_func=C.ZEITLAGE_NAMEN.get, key="pfd_zeitlage",
                            help="Alle vier Zeitlagen haben 210 Minuten und im Mittel 84 Ausgaben; sie unterscheiden sich nur darin, wann der Andrang (0,6 je Minute gegen 0,25) liegt. Gleichmäßig: 0,40 je Minute.")
    m_u = st.slider("Gebrauchsdauer m_u (Minuten)", *P.bounds("pfd_mu"), step=0.5, key="pfd_mu", help="Mittlere Zeit, die ein Becher beim Besucher bleibt (exponentiell verteilt). Modellannahme.")
    st.markdown("**Spüler**")
    w = st.slider("Spülzeit w (Minuten je Gang)", *P.bounds("pfd_w"), step=0.5, key="pfd_w", help="Mittlere Dauer eines Spülgangs. Modellannahme.")
    cap = st.slider("Fassung des Spülers (Becher je Gang)", *P.bounds("pfd_cap"), key="pfd_cap", help="Wie viele Becher ein Gang aufnimmt. Der Spüler startet sofort, sobald er frei ist und Schmutziges wartet.")
    form = st.radio("Spülzeit-Form", C.FORMEN, format_func=C.FORM_NAMEN.get, key="pfd_form", horizontal=True,
                    help="Exponentiell (Erlang-1) oder fast fest (Erlang-8) bei gleichem Mittel. In Reiter 3 rechnet die Kette immer mit exponentieller Spülzeit.")
    st.markdown("**Becher, Souvenir und Ziel**")
    n = st.slider("Becher im Kreislauf N", *P.bounds("pfd_n"), key="pfd_n", help="Zahl der Pfandbecher; alle sind zu Beginn sauber.")
    q = st.slider("Souvenir-Anteil q (Prozent je Rückgabe)", *P.bounds("pfd_q"), step=0.5, key="pfd_q",
                  help="Anteil der Rückgaben, bei denen der Besucher den Becher behält. Modellannahme, kein Wert aus einer Veranstaltung. Bei q = 0 misst Reiter 3 mit 5 %.")
    ziel = st.slider("Ziel: höchstens so viel Prozent der Ausgaben entgehen", *P.bounds("pfd_ziel"), step=0.5, key="pfd_ziel",
                     help="Anteil der Ausgaben über den ganzen Abend, die entgehen dürfen, weil kein sauberer Becher da ist (Zähleinheit: je Ausgabe).")
    st.markdown("**Zufall**")
    seed = st.number_input("Zufalls-Seed", *P.bounds("pfd_seed"), key="pfd_seed", step=1, help="Startwert der Zufallszahlen für das Diagramm „Ein Abend“ und die Simulation im Expander.")
    st.button("🎲 Neue Zufallszahlen", width="stretch", on_click=P.randomize_seed)

st.segmented_control("Ansicht", C.ANSICHTEN, key=P.ANSICHT_KEY, format_func=C.ANSICHT_NAMEN.get, label_visibility="collapsed")
ansicht = st.session_state.get(P.ANSICHT_KEY) or C.ANSICHTEN[0]
P.sync_query_params()

s = E.Settings(zeitlage, float(m_u), float(w), int(cap), float(q), float(ziel), int(n), form, int(seed))


# --- Reiter 1: Wie viele Becher? ---------------------------------------------------------------------------------------------------------------

def _tab_becher():
    st.caption("Reiter 1: Wie viele Becher braucht der Abend für das Ziel, und was ändern Spülzeit-Form, Spüler und das Zielmaß? Die Kette ist exakt (kein Zufall); nur „Ein Abend“ ist eine Ziehung.")
    live_max = E.live_n_max(s.cap, s.k)
    with st.spinner("Rechne die exakte Kette bei mehreren Becherzahlen (beim ersten Aufruf einer Einstellung einige Sekunden) …"):
        fenster = _fenster(s)
    marke = E.marken(s.a_peak, s.ziel_anteil)
    erg = fenster["ergebnisse"]
    loss_marke = {name: (erg[nn]["frac"] if nn in erg else None) for name, nn in marke.items()}
    st.markdown("## 🎯 Ergebnis: Wie viele Becher braucht der Abend?")
    cols = st.columns(4)
    cols[0].metric("N* (kleinste Becherzahl für das Ziel)", str(fenster["nstern"]) if fenster["nstern"] is not None else f"über {fenster['live_max']}",
                   delta=f"Spülzeit {C.FORM_NAMEN[s.form]}", delta_color="off")
    cols[1].metric(f"Little: {marke['little']} Becher", f"{pz(loss_marke['little'])} % entgangen" if loss_marke["little"] is not None else "–", delta="Spitzenangebot aufgerundet", delta_color="off")
    cols[2].metric(f"Poisson-Quantil 0,95: {marke['poisson']} Becher", f"{pz(loss_marke['poisson'])} % entgangen" if loss_marke["poisson"] is not None else "–", delta="„Newsvendor“", delta_color="off")
    if s.n <= live_max:
        cols[3].metric(f"Ihre Becherzahl: {s.n}", f"{pz(erg[s.n]['frac'])} % entgangen", delta="Ziel erreicht" if erg[s.n]["frac"] <= s.ziel_anteil else "Ziel verfehlt", delta_color="off")
    else:
        cols[3].metric(f"Ihre Becherzahl: {s.n}", "über der Rechengrenze", delta=f"live bis N = {live_max}", delta_color="off")
    st.caption(f"Anteil entgangener Ausgaben über den ganzen Abend (erwartet {z(s.erwartete_ausgaben, 0)} Ausgaben, Spitzenangebot {z(s.a_peak)} Becher). Rechengrenze für diese Fassung und Spülzeit-Form: N = {live_max}.")
    kind, text = E.verdict_kurve(s, fenster, marke, loss_marke, _spueler_daten())
    getattr(st, kind)(text)
    kurve = E.kurve_daten(fenster)
    st.plotly_chart(V.build_kurve(kurve, s.ziel, marke, fenster["nstern"], s.n if s.n in erg else None), width="stretch", key="chart_kurve")
    st.caption("Exakte Kette; die Punkte sind die gerechneten Becherzahlen. Senkrechte Linien: Becherzahl der Faustregeln Little, Poisson-Quantil und Erlang B (Ziel = Ihr Ziel) und N*. Raute: Ihre Becherzahl.")

    st.markdown("#### Ein Abend")
    if s.n <= C.SIM_MAX_N:
        ab = _abend(s)
        st.plotly_chart(V.build_abend(ab["spur"], s.n, ab["t_ende"]), width="stretch", key="chart_abend")
        verloren = sum(1 for e in ab["spur"] if e[5] == "entgangen")
        st.caption(f"Eine Ziehung mit Zufalls-Seed {s.seed} und {s.n} Bechern (Gebrauch exponentiell, Spülzeit {C.FORM_NAMEN[s.form]}): {verloren} von {ab['req']} Ausgaben entgangen. "
                   "Die Kette oben ist ein Erwartungswert über alle Abende, dieses Diagramm ein einzelner.")

    st.markdown("---")
    st.markdown("## 🧽 Spüler als Engpass")
    sp = _spueler_daten()
    st.plotly_chart(V.build_spueler(sp, s.w if any(abs(s.w - w_) < 1e-9 for w_ in C.SPUELER_ZEITEN) else None), width="stretch", key="chart_spueler")
    kind, text = E.verdict_spueler(sp, 3.0)
    getattr(st, kind)(text)
    st.caption("Vorgerechnetes Raster (`pfd_tab_spueler.json`): Standardabend (Andrang in der Mitte), Gebrauch 15 Minuten, kein Souvenir, Ziel höchstens 2 % je Ausgabe; "
               "es gilt nur für diese Voreinstellungen, die Regler der Seitenleiste ändern es nicht. Spülkapazität = Fassung / Spülzeit: Fassung 1 bei 3 Minuten ergibt 0,33 Becher je Minute, die Ausgaberate im Andrang liegt bei 0,6 je Minute.")
    zeile = E.spueler_nachschlagen(sp, s.cap, s.w, s.k)
    if zeile is not None and E.ist_standardraster(s):
        st.info(f"Ihre Einstellung (Fassung {s.cap}, Spülzeit {z(s.w, 0)} min, {C.FORM_NAMEN[s.form]}) steht im Raster: N* = {zeile['N']} (interpoliert {z(zeile['Ni'], 2)}).")

    st.markdown("---")
    st.markdown("## ❓ Was heißt „höchstens 2 %“?")
    with st.spinner("Rechne die drei Maße (beim ersten Aufruf einer Einstellung einige Sekunden) …"):
        zm = _zielmasse(s)
    st.plotly_chart(V.build_zielmasse(zm, s.ziel), width="stretch", key="chart_zielmasse")
    kind, text = E.verdict_zielmass(zm, s.ziel)
    getattr(st, kind)(text)
    st.caption("Dieselbe Kette, dasselbe Ziel, drei Zähleinheiten: entgangene Ausgaben je Ausgabe über den ganzen Abend, erwarteter Zeitanteil des Abends ohne sauberen Becher, "
               "entgangene Ausgaben je Ausgabe nur im Abschnitt mit der höchsten Rate (Andrang). Punkte: N* je Maß. Eine Zahl wie „2 %“ gehört mit ihrer Zähleinheit genannt.")


# --- Reiter 2: Faustregeln -----------------------------------------------------------------------------------------------------------------------

def _tab_faustregeln():
    st.caption("Reiter 2: Wie oft treffen die Faustregeln das Ziel, wenn man sie nicht abstimmt, und was kostet die Abstimmung? Alles vorgerechnet (zwei Mengen zu je 120 Zufallsinstanzen, exakt gerechnet).")
    daten = _regeln_daten()
    tab = {f: E.regeltabelle(daten, f) for f in C.FORMEN}
    st.markdown("## 🎯 Ergebnis: Treffen die Faustregeln das Ziel?")
    kind, text = E.verdict_faustregeln(tab["exp"], tab["fest"])
    getattr(st, kind)(text)
    st.plotly_chart(V.build_regelquoten(tab["exp"], tab["fest"], R.REGEL_NAMEN), width="stretch", key="chart_regelquoten")
    st.caption("Trefferquote auf Menge B (120 Zufallsinstanzen, q = 0, Ziel höchstens 2 % je Ausgabe). „Abgestimmt“: der Parameter mit mindestens 90 % Treffern auf Menge A (andere 120 Instanzen) und kleinstem mittleren Überschuss.")

    wahl_form = st.radio("Spülzeit-Form der Tabelle", C.FORMEN, format_func=C.FORM_NAMEN.get, horizontal=True, key="regeln_form")
    reihe = []
    for zl in tab[wahl_form]:
        p_text = "–" if zl["p"] is None else (z(zl["p"], 4) if zl["regel"] == "erlang_b" else z(zl["p"], 3))
        reihe.append({"Regel": R.REGEL_NAMEN[zl["regel"]], "Parameter": f"{zl['fassung']}: {p_text}", "Treffer A": f"{pz(zl['treffer_a'])} %", "Treffer B": f"{pz(zl['treffer_b'])} %",
                      "Überschuss N − N* (Mittel)": z(zl["ue_mittel"], 2), "10 / 50 / 90 %": " / ".join(f"{x:+.0f}" for x in zl["ue_p"])})
    st.dataframe(reihe, hide_index=True, width="stretch")
    st.caption("Überschuss in Bechern: negativ = zu wenig Becher (Ziel verfehlt). Parameter: α beim Poisson-Quantil, ε bei Erlang B, z beim Sicherheitszuschlag.")

    st.markdown("#### Ihre Regel")
    regel = st.selectbox("Regel", [r for r in R.REGELN if r != "little"], format_func=R.REGEL_NAMEN.get, key="regel_wahl")
    plist = R.parameterliste(regel)
    std = R.STANDARD_PARAMETER[regel]
    start_p = min(plist, key=lambda x: abs(x - std))           # der Wert der Liste, der dem Standardwert am nächsten liegt
    p = st.select_slider(R.PARAMETER_NAMEN[regel], options=plist, value=start_p, format_func=lambda x: z(x, 4 if regel == "erlang_b" else 3), key=f"regel_p_{regel}")
    a_, b_ = E.lade_zeilen(daten, "A", wahl_form), E.lade_zeilen(daten, "B", wahl_form)
    erg = E.regel_ergebnis(a_, b_, regel, p)
    c1, c2, c3 = st.columns(3)
    c1.metric("Treffer auf Menge B", f"{pz(erg['treffer_b'])} %", delta=f"auf Menge A: {pz(erg['treffer_a'])} %", delta_color="off")
    c2.metric("Überschuss N − N* (Mittel)", z(erg["ue_mittel"], 2), delta=f"10 / 50 / 90 %: {' / '.join(f'{x:+.0f}' for x in erg['ue_p'])}", delta_color="off")
    c3.metric("Überschuss nur über die Treffer", z(erg["ue_treffer"], 2) if erg["ue_treffer"] is not None else "–", delta="Mittel von N − N* bei N ≥ N*", delta_color="off")
    st.plotly_chart(V.build_ueberschuss(erg["ue"], f"{R.REGEL_NAMEN[regel]}, Spülzeit {C.FORM_NAMEN[wahl_form]}"), width="stretch", key="chart_ueberschuss")

    st.markdown("#### Gilt die Abstimmung auch für die andere Spülzeit-Form?")
    for von, nach in (("exp", "fest"), ("fest", "exp")):
        zeilen = E.uebertragung(daten, von, nach)
        st.markdown(f"Abgestimmt mit Spülzeit {C.FORM_NAMEN[von]}, gemessen mit {C.FORM_NAMEN[nach]} (Menge B):")
        st.dataframe([{"Regel": R.REGEL_NAMEN[x["regel"]], "Parameter": z(x["p"], 4 if x["regel"] == "erlang_b" else 3), "Treffer B": f"{pz(x['treffer_b'])} %",
                       "Überschuss (Mittel)": z(x["ue_mittel"], 2), "10 / 50 / 90 %": " / ".join(f"{v:+.0f}" for v in x["ue_p"])} for x in zeilen], hide_index=True, width="stretch")
    fe = E.form_effekt(daten)
    st.info(f"Die Spülzeit-Form ändert N*: Menge B, q = 0, N* (exponentiell) minus N* (fast fest) im Mittel {z(fe['mittel'], 2)} Becher (10 / 50 / 90 %: {' / '.join(f'{x:.0f}' for x in fe['p'])}); "
            f"{pz(fe['anteil_null'])} % der {fe['n']} Instanzen ohne Unterschied. Die Voreinstellung der Faustregeln kennt die Form nicht.")
    st.markdown("#### Warum die Newsvendor-Zahl nicht dasselbe misst")
    a_h = 2.0
    nb = {n_: K.erlang_b(n_, a_h) for n_ in (4, 5, 6)}
    cdf = poisson_cdf_table(a_h)
    st.caption(f"Handbeispiel a = 2 Becher im Umlauf: Erlang B für N = 4, 5, 6 ergibt {z(100 * nb[4], 2)} %, {z(100 * nb[5], 2)} %, {z(100 * nb[6], 2)} % entgangene Ausgaben (kleinstes N für 2 %: 6). "
               f"Das 0,95-Quantil der Poisson-Verteilung ist 5; bei N = 5 hat ein Zyklus eine Wahrscheinlichkeit von {z(100 * (1 - cdf[5]), 2)} % für einen Fehlbestand, entgangen werden aber {z(100 * nb[5], 2)} % der Ausgaben.")


# --- Reiter 3: Souvenirjäger -----------------------------------------------------------------------------------------------------------------

def _tab_souvenir():
    st.caption("Reiter 3: Was kostet ein Prozentpunkt Souvenirjäger, und wann kostet ein Souvenir-Becher überhaupt etwas? Die Kette rechnet hier mit exponentieller Spülzeit.")
    q_mess = s.q if s.q > 0 else 5.0
    if s.q <= 0:
        st.info("Souvenir-Anteil q = 0 in der Seitenleiste: Reiter 3 misst mit q = 5 % (Modellannahme, kein typischer Wert).")
    live = E.live_n_max(s.cap, 1)
    with st.spinner("Rechne N* ohne und mit Souvenir (einige Sekunden) …"):
        n0, n0i = _nstern_exp(s.zeitlage, s.cap, s.m_u, s.w, 0.0, s.ziel_anteil)
        nq, nqi = _nstern_exp(s.zeitlage, s.cap, s.m_u, s.w, q_mess / 100.0, s.ziel_anteil)
    st.markdown("## 🎯 Ergebnis: Was kostet ein Prozentpunkt Souvenirjäger?")
    if n0 is None or nq is None:
        st.warning(f"Das Ziel von {z(s.ziel)} % wird bis N = {live} (Rechengrenze für diese Fassung) nicht erreicht; die Messung braucht ein N*. Zielwert erhöhen oder die Fassung vergrößern.")
    else:
        lq = _lauf(nq, s.cap, s.m_u, s.w, 1, tuple(s.segs(q_mess / 100.0)))
        zus = E.zusatz_becher(n0i, nqi, q_mess, s.erwartete_ausgaben, lq["souv_sum"])
        c = st.columns(4)
        c[0].metric("N* ohne Souvenir", f"{n0}", delta=f"interpoliert {z(n0i, 2)}", delta_color="off")
        c[1].metric(f"N* bei q = {z(q_mess)} %", f"{nq}", delta=f"interpoliert {z(nqi, 2)}", delta_color="off")
        c[2].metric("Zusatzbecher je Prozentpunkt", z(zus["je_prozentpunkt"], 2), delta=f"Massenbilanz: {z(zus['masse_souvenir'], 2)} (erwartete Souvenir-Becher)", delta_color="off")
        c[3].metric("Verhältnis", z(zus["verhaeltnis_souvenir"], 2), delta="Zusatzbecher / erwartete Souvenir-Becher", delta_color="off")
        kind, text = E.verdict_zusatz(zus, q_mess, C.ZEITLAGE_NAMEN[s.zeitlage])
        getattr(st, kind)(text)
        st.caption(f"Zusatzbecher = N* bei q minus N* ohne Souvenir (jeweils linear zwischen zwei Becherzahlen interpoliert), geteilt durch q in Prozentpunkten. Zwei Massenbilanzen: erwartete Souvenir-Becher im Abend "
                   f"(Kette, bei N = {nq}) und q mal alle erwarteten Ausgaben ({z(zus['masse_ausgaben'], 2)} je Prozentpunkt, Verhältnis {z(zus['verhaeltnis_ausgaben'], 2)}).")

    st.markdown("#### Dieselbe Frage bei anderer Zeitlage (vorgerechnet)")
    zl_daten = _zeitlagen_daten()
    zeilen = []
    for zl in zl_daten["zeilen"]:
        v = E.zeitlagen_verhaeltnis(zl)
        zeilen.append({"name": zl["name"], "v": v["verhaeltnis_souvenir"], "je": v["je_prozentpunkt"], "va": v["verhaeltnis_ausgaben"], "req": zl["req"], "N0": zl["Ni0"], "N5": zl["Ni5"]})
    st.plotly_chart(V.build_zeitlagen(zeilen), width="stretch", key="chart_zeitlagen")
    st.dataframe([{"Zeitlage": r["name"], "erwartete Ausgaben": z(r["req"], 0), "N* ohne Souvenir": z(r["N0"], 2), "N* bei 5 %": z(r["N5"], 2), "Zusatzbecher je Prozentpunkt": z(r["je"], 3),
                   "Verhältnis zu den Souvenir-Bechern": z(r["v"], 2), "Verhältnis zu q · Ausgaben": z(r["va"], 2)} for r in zeilen], hide_index=True, width="stretch")
    kind, text = E.verdict_zeitlagen(zl_daten)
    getattr(st, kind)(text)
    st.caption("Fassung 6, Gebrauch 15 Minuten, Spülzeit 3 Minuten (exponentiell), Ziel höchstens 2 % je Ausgabe, Souvenir-Anteil 5 % (Modellannahme); „Vorlauf“ und „Nachlauf“ verlängern die Grundlast vor bzw. nach dem Andrang.")

    st.markdown("---")
    st.markdown("## 🔍 Wann geht ein Becher verloren, der etwas kostet?")
    n_max = E.restwert_n_max(s.cap)
    n_rest = max(2, min(s.n, n_max))
    if s.n > n_max:
        st.info(f"Die Zerlegung rechnet nur bis N = {n_max} (höchstens {f'{C.MAX_ZUSTAENDE_ZERLEGUNG:,}'.replace(',', '.')} Zustände, Rechenzeit); sie nimmt N = {n_rest} statt Ihrer {s.n} Becher.")
    with st.spinner("Zerlege den Abend in Fenster (einige Sekunden) …"):
        res = _restwert(n_rest, s.zeitlage, s.cap, s.m_u, s.w)
    anteil_frei = RW.anteil_ohne_kosten(res)
    kind, text = E.verdict_restwert(res, anteil_frei)
    getattr(st, kind)(text)
    if res["g0"] > 1e-9 and res["rho_gesamt"] is not None:
        st.plotly_chart(V.build_restwert(res), width="stretch", key="chart_restwert")
        st.dataframe([{"Fenster (Minuten)": f"{z(r['von'], 0)} bis {z(r['bis'], 0)}", "Souvenir-Becher M": z(r["M"], 4), "Mehrverlust ΔV": z(r["dV"], 5), "Restwert ρ": z(r["rho"], 3), "Anteil der Souvenir-Becher": f"{pz(r['anteil'], 0)} %"}
                      for r in res["fenster"]], hide_index=True, width="stretch")
        st.caption(f"{n_rest} Becher, Souvenir-Anteil {pz(C.Q_FENSTER, 0)} % nur im jeweiligen Fenster. Ein zusätzlicher Becher zu Beginn spart im Mittel {z(res['spart'], 3)} entgangene Ausgaben, einer weniger kostet {z(res['kostet'], 3)}; "
                   f"Wert eines Zusatzbechers (zentrale Differenz) {z(res['g0'], 3)}. Restwert für den ganzen Abend (Souvenir-Anteil in allen Fenstern zugleich): {z(res['rho_gesamt'], 3)}. Additivität erster Ordnung: Die Summe der Fenster weicht vom Lauf mit 1 % in allen Fenstern um {pz(res['additivitaet'])} % ab.")
    with st.expander("Handbeispiel: zwei Becher von Hand (die „Hälfte“ im Kleinen)"):
        st.markdown(T.HANDBEISPIEL_TEXT)
        hb = HB.beispiel("1/10")
        st.dataframe([{"Zweig": zw["zweig"], "Wahrscheinlichkeit bei q = 10 %": z(float(zw["p"]), 2), "entgangene Ausgaben": zw["entgangen"], "Ablauf": zw["ablauf"]} for zw in hb["zweige"]], hide_index=True, width="stretch")
        st.markdown(f"Erwartung entgangener Ausgaben: (1−q)² · 1 + 2q(1−q) · 2 + q² · 3 = 1 + 2q, bei q = 10 % also {z(float(hb['entgangen']), 2)} von 5. "
                    f"Erwartete Souvenir-Becher: q(4 − 2q) = {z(float(hb['souvenir']), 2)}. Je Einheit q (nahe 0, q als Anteil von 0 bis 1) entsprechen 4 erwartete Souvenir-Becher im Mittel 2 entgangenen Ausgaben, also je Souvenir-Becher 1/2 Ausgabe: zwei der vier Rückgaben "
                    "(bei 26 und 29 Minuten, wenn die letzten Becher zurückkommen) liegen nach der letzten Ausgabe und schaden nie. Dieselbe Ursache wie in der Zerlegung oben, im Kleinen; "
                    "die Zahl 1/2 gilt nur für dieses Beispiel.")

    st.markdown("---")
    st.markdown("## 🧮 Reicht ein Zuschlag auf die Becherzahl?")
    zt = E.zuschlag_tabelle(_regeln_daten(), s.form)
    st.dataframe([{"Zuschlag auf N*(q = 0)": zl["name"], "Faktor f": z(zl["f"], 2), "Treffer A": f"{pz(zl['treffer_a'])} %", "Treffer B": f"{pz(zl['treffer_b'])} %",
                   "Überschuss N̂ − N* (Mittel)": z(zl["ue_mittel"], 2), "10 / 50 / 90 %": " / ".join(f"{v:+.0f}" for v in zl["ue_p"])} for zl in zt["zeilen"]], hide_index=True, width="stretch")
    st.caption(f"Becherzahl N̂ = N*(0) + aufgerundet(f · q · erwartete Ausgaben), q = 5 %, Spülzeit {C.FORM_NAMEN[s.form]} (Seitenleiste), Menge A zum Abstimmen, Menge B zum Messen (je 120 Zufallsinstanzen). "
               f"Verhältnis Zusatzbecher zu erwarteten Souvenir-Bechern auf Menge B: 10 / 50 / 90 % = {' / '.join(z(x, 2) for x in zt['verhaeltnis_p'])}, Spanne {z(zt['verhaeltnis_min'], 2)} bis {z(zt['verhaeltnis_max'], 2)}. "
               "Ein abgestimmtes f gilt nur für diese Mischung von Zeitlagen, nicht für jeden Abend.")


{"becher": _tab_becher, "faustregeln": _tab_faustregeln, "souvenir": _tab_souvenir}[ansicht]()

st.markdown("---")

# --- Expander --------------------------------------------------------------------------------------------------------------------------------

with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    tab_kette, tab_regeln, tab_sim, tab_rest, tab_hand = st.tabs(["🧮 Exakte Kette", "Faustregeln", "Simulation", "Restwert", "Handbeispiel"])
    with tab_kette:
        st.markdown(T.KETTE_TEXT)
        st.caption(f"Bei Ihrer Einstellung (N = {s.n}, Fassung {s.cap}, {C.FORM_NAMEN[s.form]}) hat die Kette {f'{K.zustandszahl(s.n, s.cap, s.k):,}'.replace(',', '.')} Zustände.")
    with tab_regeln:
        st.markdown(T.FAUSTREGELN_TEXT)
    with tab_sim:
        st.markdown("Die exakte Kette gegen eine Simulation derselben Regeln: Die Simulation zieht Ausgaben, Gebrauchsdauern, Souvenir-Entscheidungen und Spülzeiten mit SplitMix64 und kennt zusätzlich Gebrauchsdauern, die nicht exponentiell sind.")
        gebrauch = st.radio("Gebrauchsdauer in der Simulation", S.GEBRAUCH, horizontal=True, key="sim_gebrauch",
                            format_func=lambda g: {"exp": "exponentiell (wie die Kette)", "erlang4": "Erlang-4 (gleichmäßiger)", "fest": "fest"}[g])
        spuel = st.radio("Spülzeit in der Simulation", S.SPUELZEIT, horizontal=True, key="sim_spuel", format_func=lambda x: {"exp": "exponentiell (Kette Erlang-1)", "fest": "fest (Kette Erlang-8 als Näherung)"}[x])
        if st.button(f"Simuliere {C.N_SIM} Abende", key="sim_start"):
            st.session_state["sim_fertig"] = (s, gebrauch, spuel)
        if st.session_state.get("sim_fertig") == (s, gebrauch, spuel):
            with st.spinner(f"Simuliere {C.N_SIM} Abende (einige Sekunden) …"):
                g = _gegenprobe(s, gebrauch, spuel)
            k_kette = 1 if spuel == "exp" else 8
            if s.n <= E.live_n_max(s.cap, k_kette):
                kette = _lauf(s.n, s.cap, s.m_u, s.w, k_kette, tuple(s.segs()))
                abstand = (g["frac"] - kette["frac"]) / g["se"] if g["se"] > 0 else float("nan")
                st.metric("Entgangene Ausgaben, Simulation", f"{pz(g['frac'], 2)} %", delta=f"Kette (Erlang-{k_kette}): {pz(kette['frac'], 2)} %", delta_color="off")
                st.caption(f"Standardfehler {pz(g['se'], 2)} %; Abstand zur Kette {z(abstand, 2)} Standardfehler ({s.n} Becher, {C.N_SIM} Abende, Zufalls-Seed {s.seed}). Bei übereinstimmenden Modellen "
                           f"(exponentieller Gebrauch und exponentielle Spülzeit) liegt der Abstand meist unter 2 Standardfehlern; bei anderen Verteilungen ist ein Unterschied zu erwarten. "
                           f"Souvenir-Becher je Abend: Simulation {z(g['souv'], 2)}, Kette {z(kette['souv_sum'], 2)}.")
            else:
                st.metric("Entgangene Ausgaben, Simulation", f"{pz(g['frac'], 2)} %")
                st.caption(f"Die Kette ist bei {s.n} Bechern über der Rechengrenze; Standardfehler der Simulation {pz(g['se'], 2)} % ({C.N_SIM} Abende, Zufalls-Seed {s.seed}).")
        st.markdown("**Gefrorene Probe: Kette gegen Simulation mit fester Spülzeit** (Menge B, q = 0, Ziel höchstens 2 %)")
        u = E.sim_uebersicht(_sim_daten())
        kind, text = E.verdict_sim(u)
        getattr(st, kind)(text)
        st.dataframe([{"Gebrauchsdauer der Simulation": nm, "N*(Simulation) − N*(Kette), Mittel": z(u[g_]["mittel"], 2), "10 / 50 / 90 %": " / ".join(f"{x:+.0f}" for x in u[g_]["p"]),
                       "mehr / gleich / weniger": f"{u[g_]['mehr']} / {u[g_]['gleich']} / {u[g_]['weniger']}", "Verlust der Simulation bei N*(Kette), Median": f"{pz(u[g_]['verlust_median'], 2)} %",
                       "Instanzen über 2 %": u[g_]["ueber_ziel"]} for g_, nm in (("exp", "exponentiell"), ("erlang4", "Erlang-4"), ("fest", "fest"))], hide_index=True, width="stretch")
    with tab_rest:
        st.markdown(T.RESTWERT_TEXT)
    with tab_hand:
        st.markdown("**Eine Tasse, eine Rechnung von Hand.** Ein Becher, Ausgabe alle 4 Minuten (Rate 1/4), Gebrauch 12 Minuten, Spülen 4 Minuten, keine Wartezeiten sonst: im Gleichgewicht (lange Abende) ist der Becher einen Anteil "
                    "(1/4)⁻¹ / ((1/4)⁻¹ + 12 + 4) = 4/20 der Zeit sauber, also entgehen 1 − 4/20 = 4/5 der Ausgaben. Die Kette gibt dasselbe (Test `test_h1_ein_becher`).")
        st.markdown("**Erlang B von Hand, a = 2:** B(N, a) = (aᴺ/N!) / Σⱼ aʲ/j!, also B(4) = 0,0952, B(5) = 0,0367, B(6) = 0,0121; die Poisson-Wahrscheinlichkeit P(X = N) geteilt durch P(X ≤ N) ist dieselbe Zahl.")

with st.expander("🚧 Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(T.GRENZEN)

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/pfandbecher-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Ausgaberate $\lambda(t)$ (stückweise konstant), die mittlere Gebrauchsdauer $m_u$, die mittlere Spülzeit $w$ mit Form $k$, die Fassung $F$, der Souvenir-Anteil $q$ und die Becherzahl $N$. Gesucht sind der erwartete Anteil entgangener Ausgaben und die kleinste Becherzahl $N^*$, die ein Ziel $\varepsilon$ einhält.

| Symbol | Bedeutung |
|---|---|
| $c, u, d, g, \varphi$ | Zustand: saubere Becher, Becher in Gebrauch, schmutzige wartende Becher, Becher im Spülgang, Phase des Gangs |
| $\lambda(t)$ | Ausgaberate zur Zeit $t$ (Becher je Minute) |
| $m_u$, $w$, $k$, $F$ | Gebrauchsdauer, Spülzeit, Phasenzahl der Spülzeit (Erlang-$k$), Fassung |
| $q$ | Anteil der Rückgaben, bei denen der Besucher den Becher behält (Souvenir) |
| $V$ | erwartete Zahl entgangener Ausgaben über den Abend $[0, T]$ |
| $a$ | Spitzenangebot $\lambda_{\max}(m_u + w)$ |
| $\varepsilon$ | Ziel: höchstens dieser Anteil der Ausgaben entgeht |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/pfandbecher-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown("**Zustandsänderungen** (Übergangsraten der Kette; $c + u + d + g \\le N$, die Differenz zu $N$ sind Souvenir-Becher):")
    st.markdown("$$\\text{Ausgabe: } (c, u) \\to (c-1,\\, u+1) \\text{ mit Rate } \\lambda(t) \\text{ falls } c > 0; \\quad \\text{sonst entgeht die Ausgabe}$$")
    st.markdown("$$\\text{Rückgabe mit Rate } u / m_u: \\quad \\text{Souvenir } (u \\to u-1) \\text{ mit Wahrscheinlichkeit } q, \\quad \\text{sonst schmutzig: } d \\to d+1 \\text{ oder, wenn der Spüler frei ist, ein Gang mit einem Becher}$$")
    st.markdown("$$\\text{Spülgang: } \\varphi \\to \\varphi+1 \\text{ mit Rate } k/w; \\quad \\text{nach Phase } k: \\; c \\to c+g, \\text{ danach neuer Gang mit } \\min(F, d) \\text{ Bechern, falls } d > 0$$")
    st.markdown("**Kennzahlen:** Wahrscheinlichkeiten $p_x(t)$ der Zustände aus $\\dot p = p\\,G(t)$ (Matrix-Exponentialrechnung je Abschnitt); erwartete entgangene Ausgaben und Anteil:")
    st.markdown("$$V = \\int_0^T \\lambda(t)\\, \\Pr[c(t) = 0]\\, dt, \\qquad \\text{Anteil} = \\frac{V}{\\int_0^T \\lambda(t)\\, dt}$$")
    st.markdown("$$N^* = \\min\\{N : \\text{Anteil}(N) \\le \\varepsilon\\}$$")
    st.markdown("**Faustregeln** (Lehrbuch, nicht aus dem Modell hergeleitet): Little $N = \\lceil a \\rceil$; Poisson-Quantil $N = \\min\\{n : \\Pr[X \\le n] \\ge \\alpha\\}$ mit $X \\sim \\mathrm{Poisson}(a)$; "
                "Erlang B $N = \\min\\{n : B(n, a) \\le \\varepsilon\\}$ mit")
    st.markdown("$$B(n, a) = \\frac{a^n / n!}{\\sum_{j=0}^{n} a^j / j!}$$")
    st.markdown("**Restwert** eines Souvenir-Bechers im Fenster $j$ (Wert eines Zusatzbechers $g_0$, Mehrverlust $\\Delta V_j$, Souvenir-Becher $M_j$):")
    st.markdown("$$g_0 = \\frac{V(N-1) - V(N+1)}{2}, \\qquad \\rho_j = \\frac{\\Delta V_j / M_j}{g_0}$$")
    st.caption(T.FORMEL_HINWEIS)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zum Thema: [Freizeit und Veranstaltungen](https://sebastianhanisch.net/freizeit-veranstaltungen.html)."
)
