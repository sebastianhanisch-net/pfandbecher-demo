"""README: Aufbau, Testverweise, Dateistruktur und derselbe Grenzen-Text wie in der App (zwei Fassungen werden verglichen, nicht von Hand synchron gehalten)."""

import re
from pathlib import Path

import pfd_constants as C
import pfd_texts as T

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
ABSCHNITTE = ["Warum dieses Problem", "Befunde und Korrekturen", "Modell", "Methodik", "Befunde (gemessen, keine Behauptungen)", "Ehrliche Grenzen", "Verifikation", "Tests",
              "Dateistruktur", "Bewusst nicht umgesetzt", "Quellen", "Lokal ausführen", "Tests ausführen"]


def _glatt(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def test_readme_hat_alle_abschnitte_in_dieser_reihenfolge():
    titel = re.findall(r"^## (.+)$", README, flags=re.M)
    positionen = [titel.index(a) for a in ABSCHNITTE]
    assert positionen == sorted(positionen)


def test_readme_ohne_platzhalter_und_verbotene_woerter():
    for wort in ("TODO", "__TESTS__", "geplant", "Saatwert", "or True", "trägt", "tragen", "Schwanz", "garantiert"):
        assert wort not in README, wort
    assert "typischer Souvenir-Anteil" in README           # nur als Verneinung (keine Voreinstellung)
    assert "Faustregeln verfehlen immer" not in README


def test_readme_beginnt_mit_titel_und_live_link_und_endet_mit_dem_footer():
    zeilen = README.splitlines()
    assert zeilen[0].startswith("# Wie viele Becher braucht ein Abend?") and zeilen[2].startswith("**[→ Demo live ausprobieren](https://sebastianhanisch-pfandbecher-demo.streamlit.app/)**")
    assert "Anwendungsbeispiel, keine Beratung; alle Raten, Zeiten, Fassungen und Anteile sind erfundene Modellannahmen" in README
    assert "keine eigene Erfahrung" in README or "behauptet keine eigene Erfahrung" in README


def test_grenzen_der_app_stehen_wortgleich_in_der_readme():
    abschnitt = README.split("## Ehrliche Grenzen", 1)[1].split("\n## ", 1)[0]
    glatt = _glatt(abschnitt)
    punkte = [p for p in re.split(r"(?m)^\* ", T.GRENZEN) if p.strip()]
    assert len(punkte) >= 8
    for p in punkte:
        assert _glatt(p) in glatt, p[:60]


def test_jeder_testverweis_der_readme_gibt_es():
    namen = set()
    for datei in (ROOT / "tests").glob("test_*.py"):
        namen |= set(re.findall(r"^def (test_\w+)\(", datei.read_text(encoding="utf-8"), flags=re.M))
    verwiesen = set(re.findall(r"`(?:test_\w+\.py::)?(test_\w+)`", README))
    assert len(verwiesen) >= 25
    assert not verwiesen - namen, sorted(verwiesen - namen)


def test_jede_zeile_der_befundtabelle_nennt_einen_test():
    tabelle = README.split("## Befunde (gemessen, keine Behauptungen)", 1)[1].split("\n## ", 1)[0]
    zeilen = [z for z in tabelle.splitlines() if z.startswith("| ") and not z.startswith("| Frage") and not z.startswith("|---")]
    assert len(zeilen) >= 18
    for z in zeilen:
        assert re.search(r"`test_\w+\.py::test_\w+`", z), z[:60]


def test_jede_testdatei_und_jedes_modul_steht_in_der_dateistruktur():
    ignoriert = {".git", "__pycache__", ".ruff_cache", ".pytest_cache", "venv", ".venv", "_teile", ".claude"}
    tabelle = README.split("## Dateistruktur", 1)[1].split("\n## ", 1)[0]
    fehlend = []
    for p in sorted(ROOT.iterdir()):
        if p.name in ignoriert or p.name.endswith(".log"):
            continue
        if f"`{p.name}`" not in tabelle and f"`{p.name}/" not in tabelle:
            fehlend.append(p.name)
    assert not fehlend, fehlend
    assert "`.github/workflows/tests.yml`" in tabelle


def test_bedienelement_namen_der_app_stimmen_mit_den_texten_ueberein():
    """Die Reiter heißen in README, Konstanten und App gleich."""
    for name in C.ANSICHT_NAMEN.values():
        assert name in README, name
    assert "Zufalls-Seed" in README and "Saatwert" not in README


def test_quellen_mit_lesestufe_und_ohne_erfundene_titel():
    quellen = _glatt(README.split("## Quellen", 1)[1].split("\n## ", 1)[0])
    for unbelegt in ("Abruf-Werkzeug", "nur Abstract", "keine Quelle gelesen", "nicht gelesen"):
        assert unbelegt not in quellen, unbelegt
    for name in ("Toktay", "Zukerman", "Green", "Lo Cigno"):
        assert name in quellen, name
    assert "Sustainability 13(1):247" in quellen and "kein Souvenir-Anteil der Demo stammt daraus" in quellen
    assert "eine Quote wird nicht erfunden" in quellen


def test_nachbarn_stehen_in_der_abgrenzung():
    abschnitt = README.split("## Bewusst nicht umgesetzt", 1)[1].split("\n## ", 1)[0]
    for demo in ("erlang-b-demo", "pull-push-demo", "leercontainer-demo", "newsvendor-evpi-demo", "newsvendor-direkt-demo", "kai-entkopplung-demo", "phantombestand-demo", "time-varying-arrivals-demo"):
        assert f"`{demo}`" in abschnitt, demo
    assert "Eine Aussage zu Rechtspflichten (Mehrwegangebot) macht die Demo nicht" in abschnitt
