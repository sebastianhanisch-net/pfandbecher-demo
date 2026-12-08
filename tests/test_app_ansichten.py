"""Die drei Ansichten (Reiter) und ihre Bedienelemente laufen mit Standardwerten und an den Grenzen der Regler ohne Fehler; Adresszeile und Expander."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import pfd_constants as C
import pfd_presets as P
import pfd_rules as R

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))

GRENZFAELLE = [
    {},
    {"pfd_cap": C.CAP_MIN, "pfd_w": C.W_MAX, "pfd_n": C.N_MAX, "pfd_ziel": C.ZIEL_MIN},                 # größte Kette, Ziel nie erreicht
    {"pfd_cap": C.CAP_MAX, "pfd_w": C.W_MIN, "pfd_n": C.N_MIN, "pfd_q": C.Q_MAX, "pfd_ziel": C.ZIEL_MAX},
    {"pfd_form": "fest", "pfd_zeitlage": "ende", "pfd_q": 5.0, "pfd_n": 40},
    {"pfd_zeitlage": "gleichmaessig", "pfd_mu": C.MU_MAX, "pfd_form": "fest", "pfd_cap": C.CAP_MAX},
]


def _app(ansicht="becher", **werte) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.session_state[P.ANSICHT_KEY] = ansicht
    for k, v in werte.items():
        at.session_state[k] = v
    at.run()
    assert not at.exception, (ansicht, werte, [str(e) for e in at.exception])
    return at


@pytest.mark.parametrize("ansicht", C.ANSICHTEN)
def test_jede_ansicht_laeuft_mit_den_standardwerten(ansicht):
    at = _app(ansicht)
    assert at.title[0].value
    assert any("N*" in m.label or "Zusatzbecher" in m.label or "Treffer" in m.label for m in at.metric)


@pytest.mark.parametrize("ansicht", C.ANSICHTEN)
@pytest.mark.parametrize("werte", GRENZFAELLE[1:], ids=lambda w: "+".join(w) or "std")
def test_jede_ansicht_laeuft_an_den_grenzen(ansicht, werte):
    _app(ansicht, **werte)


def test_ansicht_aus_der_adresszeile():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.query_params["ansicht"] = "souvenir"
    at.query_params["zeitlage"] = "ende"
    at.query_params["q"] = "5"
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.session_state[P.ANSICHT_KEY] == "souvenir" and at.session_state["pfd_zeitlage"] == "ende" and at.session_state["pfd_q"] == 5.0


def test_unbrauchbare_adresse_wird_ignoriert():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.query_params["cap"] = "abc"
    at.query_params["n"] = "9999"
    at.query_params["form"] = "quadratisch"
    at.run()
    assert not at.exception
    assert at.session_state["pfd_cap"] == C.DEFAULT_CAP and at.session_state["pfd_n"] == C.N_MAX and at.session_state["pfd_form"] == "exp"


def test_regel_auswahl_in_den_faustregeln():
    at = _app("faustregeln")
    for regel in [r for r in R.REGELN if r != "little"]:
        at.selectbox(key="regel_wahl").set_value(regel).run()
        assert not at.exception, (regel, [str(e) for e in at.exception])
        assert at.select_slider(key=f"regel_p_{regel}")


def test_simulation_im_expander_laeuft_und_zeigt_den_standardfehler():
    at = _app("becher")
    at.button(key="sim_start").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    texte = " ".join(c.value for c in at.caption)
    assert "Standardfehler" in texte and "Abstand zur Kette" in texte
    for spuel in ("fest",):
        at.radio(key="sim_spuel").set_value(spuel).run()
        at.button(key="sim_start").click().run()
        assert not at.exception, [str(e) for e in at.exception]


def test_neue_zufallszahlen_aendern_den_seed():
    at = _app("becher")
    alt = at.session_state["pfd_seed"]
    at.sidebar.button[-1].click().run()
    assert not at.exception
    assert at.session_state["pfd_seed"] != alt


def test_kopf_einleitung_und_expander_vorhanden():
    at = _app("becher")
    titel = [e.label for e in at.expander]
    assert any("Wie wir das erreichen" in t for t in titel) and any("Annahmen, Grenzen" in t for t in titel) and any("Mathematische Formulierung" in t for t in titel)
    assert any("Anwendungsbeispiel" in m.value for m in at.markdown)


def test_zustandszahl_im_expander_ist_mit_tausenderpunkt_und_ohne_zerstoerte_kommas():
    """Fehlerklasse: ein `.replace(",", ".")` über den ganzen Satz machte aus den Kommas des Satzes Punkte."""
    at = _app("becher")
    satz = next(c.value for c in at.caption if "hat die Kette" in c.value)
    assert satz == "Bei Ihrer Einstellung (N = 20, Fassung 6, exponentiell (Erlang-1)) hat die Kette 6.706 Zustände."
