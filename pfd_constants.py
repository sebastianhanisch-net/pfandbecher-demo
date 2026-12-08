"""Konstanten: Regler-Grenzen, feste Annahmen, Zeitlagen, Presets, Farben.

Alle Zahlen des Modells sind Annahmen (erfundene Raten, Zeiten und Kapazitäten), keine Park-, Rummel- oder Marktdaten."""

# --- Regler -------------------------------------------------------------------------------------------------------------------------------
N_MIN, N_MAX, DEFAULT_N = 2, 60, 20             # Becher im Kreislauf
MU_MIN, MU_MAX, DEFAULT_MU = 8.0, 30.0, 15.0    # mittlere Gebrauchsdauer in Minuten
W_MIN, W_MAX, DEFAULT_W = 1.0, 8.0, 3.0         # mittlere Spülzeit je Gang in Minuten
CAP_MIN, CAP_MAX, DEFAULT_CAP = 1, 12, 6        # Fassung des Spülers (Becher je Gang)
Q_MIN, Q_MAX, DEFAULT_Q = 0.0, 10.0, 0.0        # Souvenir-Anteil je Rückgabe in Prozent
ZIEL_MIN, ZIEL_MAX, DEFAULT_ZIEL = 0.5, 10.0, 2.0   # Ziel: höchstens so viel Prozent der Ausgaben entgehen
SEED_MAX, DEFAULT_SEED = 999999, 7
FORMEN = ("exp", "fest")                         # Spülzeit-Form: exponentiell (Erlang-1) oder fast fest (Erlang-8)
FORM_K = {"exp": 1, "fest": 8}
FORM_NAMEN = {"exp": "exponentiell (Erlang-1)", "fest": "fast fest (Erlang-8)"}
ANSICHTEN = ("becher", "faustregeln", "souvenir")
ANSICHT_NAMEN = {"becher": "Wie viele Becher?", "faustregeln": "Faustregeln", "souvenir": "Souvenirjäger"}

# --- Zeitlagen des Abends (210 min, je erwartet 84 Ausgaben) -----------------------------------------------------------------------------
ZEITLAGEN = {
    "mitte": [(60.0, 0.25), (90.0, 0.6), (60.0, 0.25)],
    "ende": [(120.0, 0.25), (90.0, 0.6)],
    "anfang": [(90.0, 0.6), (120.0, 0.25)],
    "gleichmaessig": [(210.0, 0.4)],
}
ZEITLAGE_NAMEN = {
    "mitte": "Andrang in der Mitte (Standardabend)",
    "ende": "Andrang am Ende",
    "anfang": "Andrang am Anfang",
    "gleichmaessig": "gleichmäßige Nachfrage",
}
ZEITLAGEN_TABELLE = {          # die acht Zeitlagen der gefrorenen Tabelle (Fassung 6, Gebrauch 15, Spülzeit 3, Ziel 2 %): Name -> Abschnitte
    "Andrang in der Mitte (Standard)": ZEITLAGEN["mitte"],
    "Andrang am Ende": ZEITLAGEN["ende"],
    "Andrang am Anfang": ZEITLAGEN["anfang"],
    "gleichmäßig (0,40 je min)": ZEITLAGEN["gleichmaessig"],
    "Vorlauf 120 min": [(120.0, 0.25), (90.0, 0.6), (60.0, 0.25)],
    "Vorlauf 240 min": [(240.0, 0.25), (90.0, 0.6), (60.0, 0.25)],
    "Nachlauf 120 min": [(60.0, 0.25), (90.0, 0.6), (120.0, 0.25)],
    "Nachlauf 240 min": [(60.0, 0.25), (90.0, 0.6), (240.0, 0.25)],
}
FENSTER_MIN = 30.0                               # Länge der Fenster der Restwert-Zerlegung
Q_FENSTER = 0.01                                 # Souvenir-Anteil im einzelnen Fenster der Zerlegung (1 %)
Q_ZUSCHLAG = 0.05                                # Souvenir-Anteil der Messung des Zuschlags und der Zusatzbecher (5 %)

# --- Rechenzeit ----------------------------------------------------------------------------------------------------------------------------
MAX_ZUSTAENDE = 60000                            # größte Kette, die die App live rechnet (rund 1,5 s je Auswertung)
MAX_ZUSTAENDE_ZERLEGUNG = 20000                  # größte Kette der Fenster-Zerlegung (Reiter 3: rund 10 Auswertungen mit mehr Abschnitten)
N_SIM = 2000                                     # Abende der Gegenprobe im Expander
SIM_MAX_N = 60

# --- gefrorene Messungen --------------------------------------------------------------------------------------------------------------------
N_INSTANZEN = 120                                # Instanzen je Menge (A: Abstimmen, B: Messen)
SEED_MENGE = {"A": 20261303, "B": 20261304}      # Zufalls-Seeds der beiden Mengen (SplitMix64)
ZIEL_TREFFER = 0.90                              # Abstimmziel: Trefferquote auf Menge A
ZUSCHLAG_F = [round(0.05 * i, 2) for i in range(0, 25)]   # Faktoren f des Souvenir-Zuschlags (0 bis 1,2)
SPUELER_FASSUNGEN = (1, 2, 3, 4, 6, 12)
SPUELER_ZEITEN = (3.0, 5.0)
SIM_ABENDE = 2000                                # Abende je Zelle der gefrorenen Simulationsprobe
SIM_FENSTER = 3                                  # N*(Kette) − 3 bis N*(Kette) + 3
SEED_SIM = 20261305

# --- Farben ---------------------------------------------------------------------------------------------------------------------------------
COLOR_KETTE = "#2F6B65"
COLOR_LITTLE = "#c05a2b"
COLOR_POISSON = "#8f6bb3"
COLOR_ERLANG = "#4c78a8"
COLOR_NSTERN = "#1b1b1b"
COLOR_SAUBER = "#2F6B65"
COLOR_GEBRAUCH = "#4c78a8"
COLOR_SCHMUTZIG = "#c05a2b"
COLOR_OTHER = "rgba(150,150,150,0.55)"

# --- Presets (Schnellstart) -----------------------------------------------------------------------------------------------------------------
PRESETS = {
    "Standardabend": {"zeitlage": "mitte", "m_u": 15.0, "w": 3.0, "cap": 6, "q": 0.0, "ziel": 2.0, "n": 20, "form": "exp"},
    "Andrang am Ende, 5 % Souvenir": {"zeitlage": "ende", "m_u": 15.0, "w": 3.0, "cap": 6, "q": 5.0, "ziel": 2.0, "n": 23, "form": "exp"},
    "Spüler als Engpass (Fassung 1)": {"zeitlage": "mitte", "m_u": 15.0, "w": 3.0, "cap": 1, "q": 0.0, "ziel": 2.0, "n": 39, "form": "exp"},
    "Gleichmäßige Nachfrage": {"zeitlage": "gleichmaessig", "m_u": 15.0, "w": 3.0, "cap": 6, "q": 0.0, "ziel": 2.0, "n": 16, "form": "exp"},
    "Fast feste Spülzeit": {"zeitlage": "mitte", "m_u": 15.0, "w": 3.0, "cap": 6, "q": 0.0, "ziel": 2.0, "n": 18, "form": "fest"},
}
PRESET_HELP = {
    "Standardabend": "210 Minuten, Andrang in der Mitte (0,6 Ausgaben je Minute für 90 Minuten, sonst 0,25), Gebrauch 15 Minuten, Spülzeit 3 Minuten, Fassung 6, kein Souvenir. Alles Modellannahmen.",
    "Andrang am Ende, 5 % Souvenir": "Gegenfall zur „Hälfte der Massenbilanz“: Kommt der Andrang erst am Ende, braucht es je erwartetem Souvenir-Becher 0,77 Zusatzbecher statt 0,52 im Standardabend (5 % Souvenir-Anteil, Modellannahme).",
    "Spüler als Engpass (Fassung 1)": "Der Spüler nimmt nur einen Becher je Gang: Die Spülkapazität liegt unter der Ausgaberate im Andrang, und die Becherzahl für das Ziel steigt.",
    "Gleichmäßige Nachfrage": "Dieselbe Zahl Ausgaben (84 erwartet), aber ohne Andrang: konstant 0,40 je Minute.",
    "Fast feste Spülzeit": "Spülzeit Erlang-8 statt exponentiell: Gegenfall zu „die Faustregeln verfehlen das Ziel“ (siehe Reiter Faustregeln).",
}
