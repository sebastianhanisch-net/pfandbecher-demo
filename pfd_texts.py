"""Texte der App, die auch in der README stehen (zwei Fassungen werden von einem Test verglichen, nicht von Hand synchron gehalten).

Alle Zahlen sind Modellannahmen. Anwendungsbeispiel, keine Beratung."""

import pfd_constants as C

EINLEITUNG = """
Ein erfundener Abend auf einem Weihnachtsmarkt oder Rummel: **Pfandbecher laufen im Kreis** (Ausgabe, Gebrauch, Rückgabe, **Spülen**), und ein Teil der Besucher behält den Becher als **Souvenir**.
Gefragt ist, **wie viele Becher** nötig sind, damit höchstens ein Zielanteil der Ausgaben entgeht, weil kein sauberer Becher da ist. Die App rechnet das mit einer **exakten Markov-Kette**, vergleicht die
**Faustregeln** (Little, Poisson-Quantil, Erlang B) mit dem exakten Ergebnis und zerlegt den Abend in Fenster, um zu zeigen, **wann ein Souvenirjäger etwas kostet**. Alle Raten, Zeiten, Fassungen und
Anteile sind **Modellannahmen**, keine Betriebs- oder Marktdaten; Anwendungsbeispiel, keine Beratung.

Weiter unten: der Expander **🔧 Wie wir das erreichen – vollständiger Methodenvergleich**, die **🚧 Annahmen, Grenzen und bekannte Probleme** und die **📐 Mathematische Formulierung**. Wer zuerst ohne Fachbegriffe lesen will, öffnet **💬 In einfachen Worten**.
"""

KETTE_TEXT = """
**Modell.** Minuten; N Becher, zu Beginn alle sauber. Ausgaben kommen als Poisson-Strom mit stückweise konstanter Rate (Grundlast, Andrang, Grundlast). Eine Ausgabe braucht einen sauberen Becher,
sonst **entgeht** sie. Der Becher bleibt im Mittel `m_u` Minuten in Gebrauch (exponentiell). Bei der Rückgabe behält der Gast ihn mit Wahrscheinlichkeit `q` (Souvenir: der Becher verlässt den Kreislauf),
sonst wird er schmutzig. Ein Spüler mit Fassung `F` startet sofort mit bis zu `F` schmutzigen Bechern, sobald er frei ist; die Spülzeit ist Erlang-`k` mit Mittel `w` (`k = 1` exponentiell, `k = 8` fast fest).

**Exakt gerechnet.** Zustand = (sauber, in Gebrauch, schmutzig wartend, im Spülgang, Phase des Gangs). Die Wahrscheinlichkeiten der Zustände über den Abend folgen aus einer Matrix-Exponentialrechnung
(`scipy.sparse.linalg.expm_multiply`, ein Abschnitt je Rate des Zeitprofils); mitgerechnet werden die erwarteten entgangenen Ausgaben, die erwartete Zeit ohne sauberen Becher und die erwarteten Souvenir-Becher.
Kein Zufall, kein Zufalls-Seed. Die Zahl der Zustände wächst schnell mit N (Standardabend, Fassung 6: Erlang-1 N = 26 rund 15 000 Zustände, Erlang-8 N = 26 rund 120 000); die App rechnet live nur bis
zu """ + f"{C.MAX_ZUSTAENDE:,}".replace(",", ".") + """ Zuständen, darüber nur vorgerechnet (Spüler-Raster).

**Ein Abend (Simulation).** Das Diagramm „Ein Abend“ zieht einen einzelnen Abend mit dem Zufalls-Seed der Seitenleiste (SplitMix64): eine Ziehung, kein Mittel.
"""

FAUSTREGELN_TEXT = """
Alle Regeln bekommen das **Spitzenangebot** `a = λ_Spitze · (m_u + w)` (Becher im Umlauf bei höchster Ausgaberate, ohne Souvenir) und liefern ein N:

* **Little:** `N = ⌈a⌉`. Rechnet mit einem Mittelwert und hat keine Reserve für Schwankungen.
* **Poisson-Quantil („Newsvendor“):** kleinstes N mit `P(X ≤ N) ≥ α`, `X ~ Poisson(a)`. Das Maß ist ein anderes: α ist die Wahrscheinlichkeit, in einem Zyklus keinen Fehlbestand zu haben, nicht der Anteil entgangener Ausgaben.
* **Erlang B:** kleinstes N mit `B(N, a) ≤ ε`, `B` die Verlustwahrscheinlichkeit des Erlang-Verlustsystems (stationär, Spülen als Teil der Belegung, Spülzeit und Gebrauch nicht getrennt); Standard: `ε` = Ziel.
* **Spitzenangebot + z·√Spitzenangebot:** `N = ⌈a + z√a⌉`.

**Treffer** heißt: die Regel liefert `N ≥ N*`, also erreicht das Ziel (exakte Kette). **Überschuss** ist `N − N*`; negativ heißt zu wenig Becher. **Abgestimmt** wird auf Menge A (120 Zufallsinstanzen),
**gemessen** auf Menge B (120 andere): der Parameter mit mindestens 90 % Treffern auf A und kleinstem mittleren Überschuss. Beide Mengen sind in `pfd_tab_regeln.json` gefroren.
"""

RESTWERT_TEXT = """
Ein Souvenir-Becher schadet nur der Nachfrage, die **nach** seinem Verlust kommt; ein zusätzlicher Becher zu Beginn hilft allen. Die Zerlegung in Fenster von höchstens 30 Minuten misst das (exakte Kette):

* **Wert eines Zusatzbechers** `g0 = (V(N−1) − V(N+1)) / 2`, `V` = erwartete entgangene Ausgaben bei N Bechern ohne Souvenir (zentrale Differenz).
* **Mehrverlust des Fensters j** `ΔV_j`: der Souvenir-Anteil von 1 % gilt nur im Fenster j; `M_j` = erwartete Souvenir-Becher im Fenster j.
* **Restwert** `ρ_j = (ΔV_j / M_j) / g0`: 1 heißt, ein in Fenster j verlorener Becher kostet so viel wie der Mittelwert aus Nutzen und Kosten eines Bechers über den ganzen Abend (zentrale Differenz).

Der Restwert für den ganzen Abend kommt aus dem Lauf mit dem Souvenir-Anteil in allen Fenstern zugleich; das mit den Souvenir-Anteilen gewichtete Mittel der Fensterwerte gibt ihn nur in erster Näherung wieder. Die Zerlegung ist eine Näherung erster Ordnung (Summe der Fenster gegen den Lauf mit q in allen Fenstern: Abstand wird angezeigt).
"""

HANDBEISPIEL_TEXT = """
**Zwei Becher von Hand.** Fünf Ausgaben bei 0, 1, 16, 17 und 19 Minuten, Gebrauch 10 Minuten, Spülen 4 Minuten, Fassung 1, alle Zeiten fest, nur das Souvenir ist zufällig. Becher A kommt bei 10, B bei 11 Minuten zurück:
"""

FORMEL_HINWEIS = ("Die Formeln beschreiben das Modell vollständig bis auf die Randbedingungen der Rechnung (Matrix-Exponentialrechnung je Abschnitt des Abends); die Erlang-B-Formel und das Poisson-Quantil stehen "
                  "als Lehrbuchregeln da und sind nicht aus dem Modell hergeleitet.")

GRENZEN = f"""
* Alle Raten, Zeiten, Fassungen und Souvenir-Anteile sind Modellannahmen (erfundener Abend), keine Park-, Rummel- oder Marktdaten; kein Wert gilt als typisch für eine Veranstaltung. Anwendungsbeispiel, keine Beratung; die Demo behauptet keine eigene Erfahrung im Veranstaltungsgewerbe.
* Das Modell hat einen Spüler mit fester Fassung, Poisson-Nachfrage mit Stufenprofil, eine Souvenir-Entscheidung je Rückgabe unabhängig von allem anderen, keine Nachbestellung im Lauf des Abends und keine Becher, die verloren gehen oder kaputtgehen, außer als Souvenir.
* Die exakte Kette rechnet mit exponentieller Gebrauchsdauer. Bei gleichmäßigerem Gebrauch braucht die Simulation mit fester Spülzeit etwas mehr Becher als die Kette (gefrorene Probe im Expander „Wie wir das erreichen“): die Kette unterschätzt N* dann im Mittel um 0,1 bis 0,3 Becher, in 22 bis 30 % der Instanzen um einen, selten um zwei.
* „Höchstens x % entgangene Ausgaben“ ist ein Maß unter mehreren: N* hängt an der Zähleinheit (je Ausgabe über den Abend, Zeitanteil ohne sauberen Becher, je Ausgabe nur im Andrang). Jede Zahl der App nennt ihre Zähleinheit.
* Das Poisson-Quantil („Newsvendor“) misst etwas anderes als das Ziel: die Wahrscheinlichkeit, in einem Zyklus keinen Fehlbestand zu haben. Ein Teil des Verfehlens ist ein Maßunterschied, keine Schwäche der Regel.
* Trefferquoten und Überschüsse der Faustregeln gelten für zwei Mengen zu je {C.N_INSTANZEN} Zufallsinstanzen in festen Spannweiten (Spitzenrate, Verhältnis zur Grundlast, Gebrauch, Spülzeit, Fassung, Dauer von Grundlast und Andrang), nicht für alle Abende. Eine Abstimmung gilt nur für die Spülzeit-Form, mit der abgestimmt wurde.
* Das Verhältnis von Zusatzbechern zu Souvenir-Bechern ist keine Konstante; es hängt an der Zeitlage des Andrangs und streut zwischen Instanzen, ohne dass die Streuung erklärt ist. Die Fenster-Zerlegung ist eine Näherung erster Ordnung.
* Nicht gemessen: Souvenir-Anteile über 5 % in den gefrorenen Tabellen, mehrere Spüler, Nachbestellung, Kosten und Pfandhöhe (ob das Pfand den Souvenir-Anteil ändert, ist nicht modelliert), Rechtsfragen, Wetter, Gedränge. Für Rücklauf- und Verlustquoten von Mehrwegbechern liegt hier keine auf Weihnachtsmärkte übertragbare Quelle mit Souvenir-Anteil vor; darum gibt es keine Voreinstellung „typischer Souvenir-Anteil“.
* Die Kette läuft live nur bis zu {f"{C.MAX_ZUSTAENDE:,}".replace(",", ".")} Zuständen; für größere Fälle (zum Beispiel Fassung 1 mit fast fester Spülzeit) gilt nur die vorgerechnete Tabelle. Die gefrorenen Simulationen bilden die Exponentialzahlen mit `math.log`: eine Neurechnung stimmt auf anderen Plattformen als Band, nicht bitgleich.
"""
