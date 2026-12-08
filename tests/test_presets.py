"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, Adresszeile; und was die Presets behaupten (an der exakten Kette geprüft)."""

import pytest

import pfd_chain as K
import pfd_constants as C
import pfd_evaluation as ev
import pfd_frozen as F
import pfd_presets as P

NAME_STANDARD = "Standardabend"


def _settings(name) -> ev.Settings:
    return ev.Settings(**C.PRESETS[name])


def _nstern(s: ev.Settings, q_anteil=None):
    return K.n_stern_kette(s.cap, s.m_u, s.w, s.segs(q_anteil), s.ziel_anteil, start=max(2, int(s.a_peak)), nmax=ev.live_n_max(s.cap, s.k), k=s.k)[0]


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS) - {"seed"}, name        # der Zufalls-Seed gehört zu keinem Szenario
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_slider_bounds():
    for name, preset in C.PRESETS.items():
        for key, wert in preset.items():
            spec = P.SETTING_SPECS[P.PRESET_KEYS[key]]
            if spec.auswahl is not None:
                assert wert in spec.auswahl, (name, key)
            else:
                assert spec.lo <= wert <= spec.hi, (name, key)


def test_default_preset_equals_the_default_settings():
    assert ev.Settings(**C.PRESETS[NAME_STANDARD]) == ev.Settings()
    assert next(iter(C.PRESETS)) == NAME_STANDARD


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_adresse_wird_begrenzt_gerundet_und_unbrauchbares_verworfen():
    spec = P.SETTING_SPECS
    assert P.aus_adresse(spec["pfd_mu"], "99") == C.MU_MAX
    assert P.aus_adresse(spec["pfd_mu"], "0.04") == C.MU_MIN
    assert P.aus_adresse(spec["pfd_mu"], "12.34") == 12.3
    assert P.aus_adresse(spec["pfd_cap"], "100") == C.CAP_MAX
    assert P.aus_adresse(spec["pfd_n"], "7") == 7 and isinstance(P.aus_adresse(spec["pfd_n"], "7"), int)
    assert P.aus_adresse(spec["pfd_seed"], "-4") == 0
    assert P.aus_adresse(spec["pfd_q"], "nan") is None
    assert P.aus_adresse(spec["pfd_w"], "abc") is None
    assert P.aus_adresse(spec["pfd_w"], "") is None
    assert P.aus_adresse(spec["pfd_zeitlage"], "ende") == "ende"
    assert P.aus_adresse(spec["pfd_zeitlage"], "irgendwas") is None
    assert P.aus_adresse(spec["pfd_form"], "fest") == "fest" and P.aus_adresse(spec["pfd_form"], "x") is None


def test_defaults_der_regler_liegen_in_den_grenzen():
    for key, sp in P.SETTING_SPECS.items():
        if sp.auswahl is not None:
            assert sp.default in sp.auswahl, key
        else:
            assert sp.lo <= sp.default <= sp.hi, key
        assert isinstance(sp.default, sp.caster), key


# ---------------------------------------------------------------- was die Presets behaupten

def test_standardabend_hat_genau_nstern_becher():
    """Das Standard-Preset steht auf N*: eine Becherzahl weniger verfehlt das Ziel."""
    s = _settings(NAME_STANDARD)
    n = _nstern(s)
    assert s.n == n
    assert K.lauf(n, s.cap, s.m_u, s.w, s.segs(), s.k)["frac"] <= s.ziel_anteil < K.lauf(n - 1, s.cap, s.m_u, s.w, s.segs(), s.k)["frac"]


def test_preset_ende_mit_souvenir_steht_auf_nstern_und_braucht_mehr_als_ohne_souvenir():
    s = _settings("Andrang am Ende, 5 % Souvenir")
    assert s.q == 5.0 and s.zeitlage == "ende"
    assert s.n == _nstern(s)
    assert _nstern(s, 0.0) < s.n


def test_preset_engpass_fassung_1_ist_wirklich_ein_engpass():
    s = _settings("Spüler als Engpass (Fassung 1)")
    assert s.cap == 1
    kapazitaet = s.cap / s.w                                    # Becher je Minute
    assert kapazitaet < max(lam for _, lam in s.seg)             # unter der Ausgaberate im Andrang
    assert s.n == _nstern(s)
    assert s.n > 1.5 * _nstern(_settings(NAME_STANDARD))         # deutlich mehr Becher als beim Standardabend


def test_preset_gleichmaessig_hat_dieselbe_nachfrage_und_braucht_weniger_becher():
    s, std = _settings("Gleichmäßige Nachfrage"), _settings(NAME_STANDARD)
    assert s.erwartete_ausgaben == pytest.approx(std.erwartete_ausgaben) == pytest.approx(84.0)
    assert s.n == _nstern(s) < std.n


def test_preset_fast_feste_spuelzeit_braucht_weniger_als_exponentiell_und_erlang_b_trifft():
    s = _settings("Fast feste Spülzeit")
    assert s.form == "fest"
    n_fest = _nstern(s)
    assert s.n == n_fest < _nstern(_settings(NAME_STANDARD))
    assert ev.marken(s.a_peak, s.ziel_anteil)["erlang_b"] == n_fest          # der Gegenfall: Erlang B trifft hier genau


def test_presets_angaben_im_hilfetext_stehen_in_den_gefrorenen_daten():
    """Der Hilfetext des Ende-Presets nennt 0,77 und 0,52: gegen die gefrorene Zeitlagen-Tabelle geprüft."""
    v = {z["name"]: ev.zeitlagen_verhaeltnis(z)["verhaeltnis_souvenir"] for z in F.laden_zeitlagen()["zeilen"]}
    assert f"{v['Andrang am Ende']:.2f}".replace(".", ",") in C.PRESET_HELP["Andrang am Ende, 5 % Souvenir"]
    assert f"{v['Andrang in der Mitte (Standard)']:.2f}".replace(".", ",") in C.PRESET_HELP["Andrang am Ende, 5 % Souvenir"]
