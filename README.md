# Wie viele Becher braucht ein Abend? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-pfandbecher-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`), Gruppe „Freizeit & Veranstaltungen“. *Anwendungsbeispiel, keine Beratung; alle Raten, Zeiten, Fassungen und Anteile sind erfundene Modellannahmen.*

Ein erfundener Abend auf einem Weihnachtsmarkt oder Rummel: **Pfandbecher laufen im Kreis** (Ausgabe, Gebrauch, Rückgabe, **Spülen**), und ein Teil der Besucher behält den Becher als **Souvenir**. Gefragt ist, wie viele Becher nötig sind, damit höchstens ein Zielanteil der Ausgaben entgeht, weil kein sauberer Becher da ist. Die Demo rechnet das mit einer **exakten Markov-Kette**, vergleicht die **Faustregeln** Little, Poisson-Quantil („Newsvendor“) und Erlang B mit dem exakten Ergebnis und zerlegt den Abend in 30-Minuten-Fenster, um zu zeigen, **wann ein Souvenir-Becher etwas kostet**. Drei Reiter: *Wie viele Becher?*, *Faustregeln*, *Souvenirjäger*. Die Kette ist exakt (kein Zufall, kein Zufalls-Seed); das Diagramm „Ein Abend“, die Simulation im Expander und die gefrorenen Messungen benutzen SplitMix64-Zufall (die gleichverteilten Zahlen bitgleich, die Exponentialzahlen über `math.log` nur bis auf das letzte Bit).

## Warum dieses Problem

Wie viele Becher ein Abend braucht, bestimmt nicht allein das Spitzenangebot (Ausgaberate mal Umlaufzeit), sondern auch die Form der Spülzeit und der Spüler als Engpass; die Zeitlage des Andrangs ändert N\* ohne Souvenir wenig, entscheidet aber, wie viele Zusatzbecher Souvenirjäger kosten. Die üblichen Faustregeln werden aus Mittelwerten oder stationären Formeln gebildet; ob sie ein Ziel wie „höchstens 2 % der Ausgaben entgehen“ treffen, lässt sich nur an der exakten Kette sehen. Und ein Souvenir-Becher ist kein verlorener Becher unter vielen: Er schadet nur der Nachfrage, die **nach** seinem Verlust kommt. Die Kernfragen: **Wie viele Becher? Treffen die Faustregeln das Ziel? Was kostet ein Prozentpunkt Souvenirjäger, und wann geht ein Becher verloren, der etwas kostet?** Die Demo zeigt auch die Fälle, in denen die einfache Antwort nicht gilt.

## Befunde und Korrekturen

Die Pläne und Vorrechnungen dieser Demo (Messreihe, Handbeispiele) lieferten Erwartungen. Alle Zahlen unten stammen aus dem Code **dieser** Demo, neu gemessen; sie weichen an folgenden Stellen von den Erwartungen ab:

* **Neue Instanzmengen.** Die zwei Mengen zu je 120 Zufallsinstanzen (Menge A zum Abstimmen, Menge B zum Messen) werden hier mit SplitMix64 gezogen (Zufalls-Seeds 20261303 und 20261304), nicht mit dem Zufallsgenerator der Vorrechnung. Die Spannweiten sind dieselben, die Instanzen andere. Trefferquoten verschieben sich dadurch um einige Prozentpunkte: Poisson-Quantil mit α = 0,95 trifft hier 7,5 % (Vorrechnung 5 %), Erlang B ohne Abstimmung 44,2 % (38 %), das auf Menge A abgestimmte Poisson-Quantil 93,3 % (97 %). Die Aussagen bleiben, die Einzelzahlen gelten für diese Mengen.
* **Abgestimmte Regeln liegen auf Menge B unter 90 %.** Abgestimmt wird auf mindestens 90 % Treffer auf Menge A; auf der anderen Menge B treffen die abgestimmten Regeln zwischen 83,3 und 93,3 %, in fünf von sechs Fällen weniger als 90 %. Bei 120 Instanzen liegt die Unsicherheit einer Trefferquote bei etwa ±3 Prozentpunkten, und ein Teil des Abstands ist Auswahlverzerrung der Abstimmung (die auf A gewählten Werte sind nach oben verzerrt). Die Abstimmung hält ihr Versprechen also nicht zuverlässig.
* **Zwei Massenbilanzen, kein Faktor 0,98.** Je Prozentpunkt Souvenir-Anteil verlangt die Massenbilanz im Standardabend entweder 0,84 Becher (Souvenir-Anteil mal alle erwarteten 84 Ausgaben) oder 0,79 Becher (erwartete Souvenir-Becher des Abends bei N*). Die Vorrechnung rechnete mit 0,82 (Faktor 0,98 auf die Ausgaben). Gemessen werden 0,41 Zusatzbecher je Prozentpunkt (Mittel über 0 bis 5 %, aus linear interpolierten N\*; mit ganzzahligen N\* 0,40); das Verhältnis zu den erwarteten Souvenir-Bechern ist 0,52.
* **Streuung des Verhältnisses.** Aus den 120 Instanzen der Menge B (N* linear interpoliert, q = 5 %) liegt das Verhältnis Zusatzbecher zu erwarteten Souvenir-Bechern zwischen 0,21 und 0,67 (Median 0,52, 10 und 90 % bei 0,42 und 0,60). Die Vorrechnung nannte mit 400 Instanzen 0,27 bis 0,68. Die 400 Instanzen und der Versuch, die Streuung durch Treiber (Spülzeit, N*) zu erklären, sind **nicht** nachgebaut: Die Streuung bleibt unerklärt.
* **Simulationsprobe.** Die Kette mit Erlang-8-Spülzeit gegen die Simulation mit fester Spülzeit (Menge B, 2000 Abende je Zelle, N* der Kette ± 3): bei exponentiellem Gebrauch braucht die Simulation im Mittel 0,26 Becher weniger (Vorrechnung 0,22), bei Erlang-4-Gebrauch 0,14 mehr (0,11), bei festem Gebrauch 0,28 mehr (0,30); bei N* der Kette liegt die Simulation mit festem Gebrauch in 36 von 120 Instanzen über 2 % (Vorrechnung 32 %; davon liegen 13 innerhalb von zwei Standardfehlern um 2 %).
* **Fassung 1 mit Souvenir, die Abweichung der Vorrechnung (z = −3,12).** Die Vorrechnung fand bei N = 24, Fassung 1, q = 5 % eine Abweichung von drei Standardfehlern zwischen Simulation und Kette (Kette 13,152 %) und konnte sie nicht ausschließen. In dieser Demo liefern zwölf unabhängige Läufe zu je 3000 Abenden (siehe `test_fassung_1_mit_souvenir_simulation_bestaetigt_die_kette`) keine Abweichung: Das Mittel der z-Werte liegt unter einem Standardfehler. Eine Abweichung von unter 0,2 Prozentpunkten ist damit nicht ausgeschlossen, nur nicht gefunden.
* **Standardfehler der Simulation** ist der Standardfehler des Verhältnisses (Summe entgangener Ausgaben durch Summe aller Ausgaben, Delta-Methode), nicht die Streuung der Abendanteile; die Vorrechnung rechnete mit der Streuung der Abendanteile.
* **Exponentialzahlen der Simulation** entstehen aus den gleichverteilten SplitMix64-Zahlen mit `math.log` (C-Bibliothek, kann sich plattformabhängig im letzten Bit unterscheiden); gefrorene Simulationsdateien werden deshalb als Band neu gerechnet, nicht bitgleich. Poisson-Zahlen und Tafeln der Regeln sind bitgleich (`decimal`).

## Modell

Minuten. N Becher, zu Beginn alle sauber. Ausgaben kommen als Poisson-Strom mit stückweise konstanter Rate (Grundlast, Andrang, Grundlast); eine Ausgabe braucht einen sauberen Becher, sonst **entgeht** sie. Der Becher bleibt im Mittel `m_u` Minuten in Gebrauch (exponentiell). Bei der Rückgabe behält der Besucher ihn mit Wahrscheinlichkeit `q` (Souvenir: Der Becher verlässt den Kreislauf), sonst wird er schmutzig. Ein Spüler mit Fassung `F` startet sofort mit bis zu `F` schmutzigen Bechern, sobald er frei ist; die Spülzeit ist Erlang-`k` mit Mittel `w` (`k = 1` exponentiell, `k = 8` fast fest). **Standardabend:** 210 Minuten, 0,25 Ausgaben je Minute in den ersten und letzten 60 Minuten, 0,6 in den 90 Minuten dazwischen (erwartet 84 Ausgaben), `m_u` = 15, `w` = 3, Fassung 6, Ziel höchstens 2 % entgangene Ausgaben je Ausgabe über den ganzen Abend. Alle Zahlen sind Modellannahmen. Herleitung und Formeln stehen im Expander 📐 der App.

**Exakte Kette.** Zustand = (sauber, in Gebrauch, schmutzig wartend, im Spülgang, Phase des Gangs). Die Wahrscheinlichkeiten der Zustände über den Abend folgen aus einer Matrix-Exponentialrechnung (`scipy.sparse.linalg.expm_multiply`, ein Abschnitt je Rate des Zeitprofils); mitgerechnet werden die erwarteten entgangenen Ausgaben, die erwartete Zeit ohne sauberen Becher und die erwarteten Souvenir-Becher. **N\*** ist die kleinste ganze Becherzahl, bei der höchstens der Zielanteil der Ausgaben entgeht; das **interpolierte N\*** ist linear zwischen N\* − 1 und N\* im Verlust gerechnet. **Zähleinheit:** Wo es nicht anders steht, heißt „x % entgangen“ der erwartete Anteil entgangener Ausgaben an allen erwarteten Ausgaben des Abends.

## Methodik

| Verfahren | Was es tut | Wo |
|---|---|---|
| Exakte Kette (Erlang-k) | rechnet den erwarteten Anteil entgangener Ausgaben, die Zeit ohne sauberen Becher und die Souvenir-Becher exakt; live bis 60 000 Zustände | Reiter 1 und 3, `pfd_chain.py` |
| Little | `N = ⌈a⌉` mit Spitzenangebot `a = λ_Spitze · (m_u + w)` | Reiter 1 und 2, `pfd_rules.py` |
| Poisson-Quantil („Newsvendor“) | kleinstes `N` mit `P(X ≤ N) ≥ α`, `X ~ Poisson(a)` | dito |
| Erlang B | kleinstes `N` mit `B(N, a) ≤ ε` (stationär, Spülen als Teil der Belegung) | dito |
| Spitzenangebot + z·√ | `N = ⌈a + z√a⌉` | Reiter 2 |
| Abstimmung | Parameter mit mindestens 90 % Treffern auf Menge A (120 Instanzen) und kleinstem mittleren Überschuss; gemessen auf Menge B (120 andere) | Reiter 2, `pfd_tab_regeln.json` |
| Fenster-Zerlegung | Souvenir-Anteil 1 % nur in einem 30-Minuten-Fenster, Wert je verlorenem Becher geteilt durch den Wert eines Zusatzbechers (zentrale Differenz) | Reiter 3, `pfd_restwert.py` |
| Simulation | Ereignissimulation mit SplitMix64: ein einzelner Abend, 2000 Abende als Gegenprobe, nicht exponentielle Gebrauchsdauern | Reiter 1 und Expander, `pfd_sim.py` |

**Treffer** heißt: Die Regel liefert `N ≥ N*`, also erreicht das Ziel (exakte Kette); **Überschuss** ist `N − N*`, negativ heißt zu wenig Becher. Das Poisson-Quantil misst etwas anderes als das Ziel: α ist die Wahrscheinlichkeit, in einem Zyklus keinen Fehlbestand zu haben, nicht der Anteil entgangener Ausgaben (Handbeispiel H4).

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen sind Modellannahmen (erfundene Raten, Zeiten, Fassungen) und gelten nur unter den genannten Voraussetzungen; die Spalte „Test“ nennt den Beleg. Standardabend: Andrang in der Mitte, `m_u` = 15, `w` = 3, Fassung 6, Ziel höchstens 2 % je Ausgabe, kein Souvenir, exponentielle Spülzeit, wo nichts anderes steht. „Treffer“ und „Überschuss“ gelten für die 120 Instanzen der Menge B (q = 0, Ziel 2 % je Ausgabe).

| Frage | Befund | Test |
|---|---|---|
| Wie viele Becher braucht der Standardabend? | N\* = 20 (interpoliert 19,82), 1,9 % entgehen bei 20, 2,6 % bei 19; bei fast fester Spülzeit N\* = 18 (17,09) | `test_claims.py::test_standardabend_n_stern_20_exponentiell_und_18_fast_fest`, `test_claims.py::test_standardabend_verlust_bei_19_20_21_bechern` |
| Was liefern die Faustregeln dort? | Spitzenangebot 10,8: Little 11 Becher (17,6 % entgehen), Poisson-Quantil 0,95 16 Becher (5,9 %), Erlang B 18 Becher (3,4 %); Little bei fast fester Spülzeit 14,2 % | `test_claims.py::test_faustregeln_im_standardabend_lassen_17_6_5_9_und_3_4_prozent_entgehen`, `test_claims.py::test_little_bei_fast_fester_spuelzeit_laesst_14_2_prozent_entgehen` |
| Wie weit hängt N\* am Zielmaß? | 20 (je Ausgabe, ganzer Abend), 19 (Zeitanteil ohne sauberen Becher), 22 (je Ausgabe nur im Andrang); bei N = 20 sind es 1,88 %, 1,32 % und 2,80 %; der Andrang verursacht 96 % der entgangenen Ausgaben | `test_claims.py::test_zielmasse_20_19_22_und_der_andrang_verursacht_96_prozent` |
| Spüler als Engpass? | Spülzeit 3: Fassung 1, 2, 3, 4, 6, 12 braucht N\* = 39, 24, 21, 21, 20, 20 (fast fest 36, 19, 18, 18, 18, 18); Spülzeit 5: 56, 39, 31, 28, 26, 25 (fast fest 53, 33, 23, 21, 20, 20). Fassung 1 liegt mit 1/3 Becher je Minute unter der Ausgaberate im Andrang (0,6); **Gegenfall:** ab Fassung 3 bei 3 Minuten ändert mehr Kapazität höchstens um 1 Becher | `test_claims.py::test_spueler_raster_fassung_1_gegen_6_und_12`, `test_claims.py::test_fassung_1_ist_ein_engpass_die_spuelkapazitaet_liegt_unter_der_ausgaberate`, `test_verdicts.py::test_verdict_spueler_nennt_die_rasterwerte` |
| Wie groß sind die Ketten? | Standardabend, Fassung 6, N = 26: 15 274 Zustände (Erlang-1), 119 546 (Erlang-8); live bis 60 000 Zustände (Fassung 6: N = 40 bzw. 20) | `test_claims.py::test_zustandszahlen_und_live_grenzen` |
| Trifft Little das Ziel? | nie (in der Spannweite der Instanzen): 0 % auf beiden Mengen, im Mittel 6,85 (exponentiell) bzw. 5,13 Becher (fast fest) zu wenig | `test_claims.py::test_little_trifft_nie` |
| Trifft das Poisson-Quantil 0,95 („Newsvendor“) das Ziel? | 7,5 % (exponentiell, im Mittel 2,7 Becher zu wenig) bzw. 32,5 % (fast fest); abgestimmt α = 0,999: 93,3 % mit +2,2 Bechern, α = 0,98 bei fast fester Spülzeit: 85,0 % mit +0,4 | `test_claims.py::test_poisson_quantil_standard_trifft_7_5_prozent_exponentiell_und_32_5_prozent_fast_fest`, `test_claims.py::test_poisson_quantil_abgestimmt` |
| Trifft Erlang B das Ziel? | ohne Abstimmung 44,2 % (exponentiell) bzw. **88,3 % bei fast fester Spülzeit** (Überschuss +0,4); abgestimmt: ε = 0,0038: 86,7 % mit +1,1 Bechern, bei fast fester Spülzeit ε = 0,0238: 85,0 % mit +0,1 | `test_claims.py::test_erlang_b_standard_trifft_44_2_prozent_exponentiell_und_88_3_prozent_fast_fest`, `test_claims.py::test_erlang_b_abgestimmt` |
| Spitzenangebot + z·√ ? | z = 1,645: 10,0 % (exponentiell) bzw. 46,7 %; abgestimmt z = 2,9: 83,3 % mit +0,9, z = 2,05 bei fast fester Spülzeit: 85,0 % mit +0,4 | `test_claims.py::test_sicherheitszuschlag` |
| Halten abgestimmte Regeln auf der anderen Menge, was sie auf A versprechen? | nicht zuverlässig: Auf Menge A mindestens 90 %, auf Menge B 83,3 bis 93,3 %, in fünf von sechs Fällen unter 90 %; die Unsicherheit einer Trefferquote liegt bei 120 Instanzen bei etwa ±3 Prozentpunkten, ein Teil des Abstands ist Auswahlverzerrung der Abstimmung | `test_claims.py::test_abgestimmte_regeln_erreichen_auf_menge_b_nicht_durchweg_die_90_prozent` |
| Gilt eine Abstimmung für die andere Spülzeit-Form? | nein: mit exponentieller Spülzeit abgestimmt, bei fast fester gemessen: 98,3 % Treffer, aber +2,7 bis +3,9 Becher Überschuss; umgekehrt nur 30,0 bis 38,3 % Treffer (Überschuss −1,6 bis −1,3) | `test_claims.py::test_abstimmung_gilt_nur_fuer_die_form` |
| Was ändert die Spülzeit-Form an N\*? | exponentiell braucht im Mittel 1,7 Becher mehr als fast fest (10 / 50 / 90 %: 1 / 1 / 3); nur 3,3 % der Instanzen ohne Unterschied | `test_claims.py::test_spuelzeit_form_aendert_nstern_um_1_7_becher_im_mittel`, `test_frozen.py::test_fast_feste_spuelzeit_braucht_je_instanz_nie_mehr_becher_als_exponentielle_nur_selten_gleich_viele` |
| Was kostet ein Prozentpunkt Souvenirjäger im Standardabend? | 0,41 Zusatzbecher (Mittel über 0 bis 5 %, aus linear interpolierten N\* 19,82 → 21,87 bei 5 %; mit ganzzahligen N\* 0,40); die Massenbilanz verlangt 0,84 (Anteil mal alle Ausgaben) bzw. 0,79 (erwartete Souvenir-Becher); Verhältnis zu den Souvenir-Bechern 0,52 | `test_claims.py::test_zusatzbecher_je_prozentpunkt_im_standardabend_0_41_gegen_massenbilanz_0_84_und_0_79`, `test_claims.py::test_zusatzbecher_im_standardabend_aus_der_kette_und_nicht_nur_aus_der_datei` |
| Ist das Verhältnis „die Hälfte“? | nein, es hängt an der Zeitlage: Andrang in der Mitte 0,52, **am Ende 0,77**, **am Anfang 0,34**, gleichmäßig 0,66, Vorlauf 120 / 240 Minuten 0,62 / 0,74, Nachlauf 120 / 240 Minuten 0,44 / 0,36 (Fassung 6, 5 %, exponentielle Spülzeit) | `test_claims.py::test_zeitlagen_verhaeltnis_zu_den_souvenir_bechern`, `test_verdicts.py::test_verdict_zeitlagen_gegen_die_gefrorene_tabelle` |
| Wann geht ein Becher verloren, der etwas kostet? | Fenster 1 bis 7 des Standardabends (N = 20): Wert je verlorenem Becher geteilt durch den Wert eines Zusatzbechers 1,14 / 1,14 / 1,02 / 0,63 / 0,15 / 0,002 / 0,000; Anteil der Souvenir-Becher je Fenster 5 / 9 / 17 / 22 / 22 / 15 / 10 %; **25 % der Souvenir-Becher gehen in den letzten beiden Fenstern verloren und kosten praktisch nichts (Wert je Becher unter 0,01 des Wertes eines Zusatzbechers)**; Wert eines Zusatzbechers 0,502, ein Becher weniger kostet 0,570; Restwert für den ganzen Abend (Souvenir-Anteil in allen Fenstern zugleich) 0,531, mit den Anteilen gewichtetes Mittel der Fensterwerte 0,508; Additivität erster Ordnung: Abstand 4,1 % | `test_claims.py::test_restwert_fenster_des_standardabends`, `test_claims.py::test_restwert_anteil_je_fenster_summiert_zu_eins_und_ist_der_massenanteil` |
| Reicht ein Zuschlag auf N\*? | Zuschlag `N*(0)` + aufgerundet `f · q · Ausgaben`, q = 5 %: ohne Zuschlag 11,7 % (exponentiell) bzw. 5,8 % Treffer; f = 1 (Massenbilanz) 100 % mit +1,7 bzw. +1,6 Bechern Überschuss; auf Menge A abgestimmt f = 0,3 (81,7 % auf B, −0,02) bzw. f = 0,4 (92,5 %, +0,11); Verhältnis Zusatzbecher zu Souvenir-Bechern 10 / 50 / 90 %: 0,42 / 0,52 / 0,60, Spanne 0,21 bis 0,67 | `test_claims.py::test_zuschlag_fuer_souvenir`, `test_claims.py::test_zuschlag_verhaeltnis_zusatzbecher_zu_souvenir_bechern_streut` |
| Wie gut stimmt die Kette mit einer fest gerechneten Spülzeit überein? | Kette Erlang-8, Simulation mit fester Spülzeit (120 Instanzen, N\* ± 3, 2000 Abende): bei exponentiellem Gebrauch 0,26 Becher weniger; bei Erlang-4-Gebrauch +0,14 (26 von 120 über 2 %), bei festem Gebrauch +0,28 (36 von 120 über 2 %, davon 13 innerhalb von zwei Standardfehlern um 2 %) | `test_claims.py::test_simulationsprobe_fester_spuelzeit_gegen_die_kette_erlang_8` |
| Stimmt die Simulation bei Fassung 1 mit Souvenir mit der Kette? | N = 24, q = 5 %: Kette 13,152 %; zwölf Läufe zu 3000 Abenden, Mittel der z-Werte unter einem Standardfehler | `test_claims.py::test_fassung_1_mit_souvenir_simulation_bestaetigt_die_kette` |
| Handbeispiele von Hand? | ein Becher: im Gleichgewicht (lange Abende; bei 210 Minuten 79,0 %) entgehen 4/5 der Ausgaben; zwei Becher, fünf Ausgaben: erwartete entgangene Ausgaben `1 + 2q` (6/5 bei q = 10 %), erwartete Souvenir-Becher `q(4 − 2q)`, Verhältnis der Steigungen bei q = 0: 1/2; Erlang B bei a = 2: 9,52 / 3,67 / 1,21 % für N = 4, 5, 6, Poisson-Quantil 0,95 ist 5 | `test_handbeispiele.py::test_h1_ein_becher`, `test_handbeispiele.py::test_h2_zwei_becher_fuenf_ausgaben`, `test_handbeispiele.py::test_h3_souvenir_becher_und_ihre_kosten`, `test_handbeispiele.py::test_h4_erlang_b_gegen_poisson_quantil` |

Das **Verhältnis „etwa die Hälfte“** gilt also für den Andrang in der Mitte eines 210-Minuten-Abends, nicht allgemein. Warum es zwischen Instanzen streut (0,21 bis 0,67 auf Menge B), ist nicht erklärt.

## Ehrliche Grenzen

* Alle Raten, Zeiten, Fassungen und Souvenir-Anteile sind Modellannahmen (erfundener Abend), keine Park-, Rummel- oder Marktdaten; kein Wert gilt als typisch für eine Veranstaltung. Anwendungsbeispiel, keine Beratung; die Demo behauptet keine eigene Erfahrung im Veranstaltungsgewerbe.
* Das Modell hat einen Spüler mit fester Fassung, Poisson-Nachfrage mit Stufenprofil, eine Souvenir-Entscheidung je Rückgabe unabhängig von allem anderen, keine Nachbestellung im Lauf des Abends und keine Becher, die verloren gehen oder kaputtgehen, außer als Souvenir.
* Die exakte Kette rechnet mit exponentieller Gebrauchsdauer. Bei gleichmäßigerem Gebrauch braucht die Simulation mit fester Spülzeit etwas mehr Becher als die Kette (gefrorene Probe im Expander „Wie wir das erreichen“): die Kette unterschätzt N* dann im Mittel um 0,1 bis 0,3 Becher, in 22 bis 30 % der Instanzen um einen, selten um zwei.
* „Höchstens x % entgangene Ausgaben“ ist ein Maß unter mehreren: N* hängt an der Zähleinheit (je Ausgabe über den Abend, Zeitanteil ohne sauberen Becher, je Ausgabe nur im Andrang). Jede Zahl der App nennt ihre Zähleinheit.
* Das Poisson-Quantil („Newsvendor“) misst etwas anderes als das Ziel: die Wahrscheinlichkeit, in einem Zyklus keinen Fehlbestand zu haben. Ein Teil des Verfehlens ist ein Maßunterschied, keine Schwäche der Regel.
* Trefferquoten und Überschüsse der Faustregeln gelten für zwei Mengen zu je 120 Zufallsinstanzen in festen Spannweiten (Spitzenrate, Verhältnis zur Grundlast, Gebrauch, Spülzeit, Fassung, Dauer von Grundlast und Andrang), nicht für alle Abende. Eine Abstimmung gilt nur für die Spülzeit-Form, mit der abgestimmt wurde.
* Das Verhältnis von Zusatzbechern zu Souvenir-Bechern ist keine Konstante; es hängt an der Zeitlage des Andrangs und streut zwischen Instanzen, ohne dass die Streuung erklärt ist. Die Fenster-Zerlegung ist eine Näherung erster Ordnung.
* Nicht gemessen: Souvenir-Anteile über 5 % in den gefrorenen Tabellen, mehrere Spüler, Nachbestellung, Kosten und Pfandhöhe (ob das Pfand den Souvenir-Anteil ändert, ist nicht modelliert), Rechtsfragen, Wetter, Gedränge. Für Rücklauf- und Verlustquoten von Mehrwegbechern liegt hier keine auf Weihnachtsmärkte übertragbare Quelle mit Souvenir-Anteil vor; darum gibt es keine Voreinstellung „typischer Souvenir-Anteil“.
* Die Kette läuft live nur bis zu 60.000 Zuständen; für größere Fälle (zum Beispiel Fassung 1 mit fast fester Spülzeit) gilt nur die vorgerechnete Tabelle. Die gefrorenen Simulationen bilden die Exponentialzahlen mit `math.log`: eine Neurechnung stimmt auf anderen Plattformen als Band, nicht bitgleich.

## Verifikation

- **Kern:** die dünn besetzte Kette gegen eine zweite, unabhängige Bauweise (Zustände per `itertools.product`, dichte Matrix, `scipy.linalg.expm`), gegen die Produktform des geschlossenen Netzes (Gordon–Newell, Fassung 1, q = 0, stationär) und bei fast sofortigem Spülen gegen die Erlang-B-Summenformel; die Zweig-Aufzählung des Handbeispiels gegen eine Ereignisfolge mit `heapq`; Simulation gegen Kette innerhalb von drei Standardfehlern.
- **Definitionen:** erwartete Souvenir-Becher gleich N minus erwartete Becher im Kreislauf; drei Zielmaße je Ausgabe, Zeitanteil, nur Andrang; Poisson-Tafeln und Quantile gegen `scipy.stats.poisson`.
- **Eigenschaften:** Verlust fällt mit N, wird mit größerer Fassung nicht größer und steigt mit q; die Suche nach N\* findet dasselbe wie die lineare Suche.
- **Zahl → Test:** jede Zahl der Tabelle „Befunde“ (`tests/test_claims.py`), dazu das Neurechnen einzelner Zellen der gefrorenen Dateien; das vollständige Neurechnen ist `generate_precomputed.py --check`.
- **Verdikte:** jede Aussage der App in Text und Art gegen die Zahlen, aus denen sie entsteht (`tests/test_verdicts.py`).
- **Oberfläche:** AppTest-Rauchtest (jeder Knopf, jeder Regler am Minimum und Maximum, jede Ansicht, Grenzfälle, Adresszeile), Layout (Schnellstart oben, aktives Preset hervorgehoben; jede Änderung eines Reglers hebt die Markierung auf), Footer, Laufzeit-Importe, `modul_frisch`, README.

## Tests

216 Tests (gemessen rund 7 bis 8 Minuten, ein Rechenkern; grün unter Windows und Linux (Python 3.12), für andere Bibliotheksstände nicht geprüft), darunter:

- **Orakel** (`tests/test_oracle_pfandbecher.py`, jeweils ein anderer Rechenweg): Kette gegen dichte Kette, Produktform, Erlang-B-Summenformel, Ereignisfolge mit `heapq`, Simulation gegen Kette (3 Standardfehler), Definitionen, Eigenschaften, Poisson-Tafeln gegen `scipy.stats.poisson`.
- **Handbeispiele** (`tests/test_handbeispiele.py`): H1 bis H4 aus dem Plan (ein Becher von Hand, zwei Becher mit vier Zweigen, die „Hälfte“ von Hand, Erlang B gegen Poisson-Quantil).
- **Zahl → Test** (`tests/test_claims.py`): jede Zahl der Tabelle „Befunde“, dazu das Neurechnen einzelner Zellen der gefrorenen Dateien; das vollständige Neurechnen ist `generate_precomputed.py --check`.
- **Verdikte und Gefrorenes** (`tests/test_verdicts.py`, `tests/test_frozen.py`): jede Aussage der App an den Zahlen, aus denen sie entsteht; Aufbau der Messdateien und Stichproben-Neurechnung mit dem Generator.
- **Oberfläche:** Presets (`tests/test_presets.py`, dazu die Aussagen der Preset-Texte an der Kette), Layout (`tests/test_layout.py`), AppTest-Rauchtest (`tests/test_app.py`, `tests/test_app_ansichten.py`), Footer, Laufzeit-Importe, `modul_frisch`, Zufall (`tests/test_zufall.py`) und README (`tests/test_readme.py`).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets, Zwischenstände des Generators |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: drei Reiter, Expander „Wie wir das erreichen“, Annahmen und Grenzen, Mathematische Formulierung |
| `BAUSTAND.md` | Baustand: was gebaut ist, Testzahlen, Zahlen gegen den Plan, Entscheidungen, Offenes |
| `generate_precomputed.py` | Generator und Prüfung (`--check`) der gefrorenen Messdateien |
| `modul_frisch.py` | lädt nach einem Update veränderte Hilfsmodule neu (Streamlit Cloud) |
| `pfd_chain.py` | exakte Markov-Kette (Erlang-k-Spülzeit, Souvenir), N\*, Erlang-B-Rekursion |
| `pfd_constants.py` | Regler-Grenzen, feste Annahmen, Zeitlagen, Presets, Farben |
| `pfd_evaluation.py` | Einstellungen, Kennzahlen und Verdikt-Funktionen (ohne Streamlit) |
| `pfd_frozen.py` | Rechnung und Laden der gefrorenen Messungen |
| `pfd_handbeispiel.py` | Zwei Becher von Hand: Zweig-Aufzählung in Brüchen |
| `pfd_layout.py` | Fester Kopf (Stylesheet) |
| `pfd_presets.py` | Permalink (Begrenzen), Presets (Schnellstart, aktives Preset hervorgehoben), Zufalls-Seed-Button |
| `pfd_restwert.py` | Fenster-Zerlegung des Souvenir-Bechers |
| `pfd_rng.py` | SplitMix64 (plattformfest) |
| `pfd_rules.py` | Faustregeln, Zufallsinstanzen, Bewertung, Abstimmung, Zuschlag |
| `pfd_sim.py` | Ereignissimulation (ein Abend, Gegenprobe) |
| `pfd_tab_regeln.json` | gefroren: 2 × 120 Instanzen, N\* je Spülzeit-Form und q |
| `pfd_tab_sim.json` | gefroren: Simulationsprobe gegen die Kette |
| `pfd_tab_spueler.json` | gefroren: N\* je Fassung und Spülzeit |
| `pfd_tab_zeitlagen.json` | gefroren: acht Zeitlagen mit und ohne Souvenir |
| `pfd_tafeln.py` | Poisson-Tafeln aus `decimal` (bitgleich) |
| `pfd_texts.py` | Texte der App, die auch in der README stehen |
| `pfd_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `pfd_zufall.py` | vektorisierte Zufallsströme aus SplitMix64 |
| `README.md` | diese Datei |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken |
| `tests/` | Orakel- und Handbeispiel-Tests, Claims, Verdikte, Presets, Layout, AppTest, Footer, Laufzeit-Importe, README |

## Bewusst nicht umgesetzt

* **Mehrere Spüler, Nachbestellung im Lauf des Abends, Kosten und Pfandhöhe.** Die Demo misst nur den Bedarf an Bechern; Kosten und die Wirkung der Pfandhöhe auf den Souvenir-Anteil sind nicht modelliert und nicht gemessen. Eine Aussage zu Rechtspflichten (Mehrwegangebot) macht die Demo nicht; wer sie braucht, muss sie selbst prüfen.
* **Eine Faustformel „Hälfte“** für den Zuschlag. Das Verhältnis streut (0,21 bis 0,67 auf Menge B) und hängt an der Zeitlage; die App zeigt stattdessen die Zerlegung je Fenster.
* **Eine Voreinstellung „typischer Souvenir-Anteil“.** Für Mehrwegbecher auf Veranstaltungen liegt hier keine auf Weihnachtsmärkte übertragbare Quelle mit Souvenir-Anteil vor (siehe Quellen); der Regler hat keinen Standard außer 0.
* **Die 400 Instanzen und die Erklärung der Streuung** der Vorrechnung sind nicht nachgebaut; die Demo misst zwei Mengen zu je 120.
* **Nicht exponentielle Gebrauchsdauern in der Kette.** Sie sind nur in der Simulation möglich (Gegenprobe im Expander).

**Abgrenzung zu Nachbar-Demos:**

| Demo | Was dort ist | Was hier anders ist |
|---|---|---|
| `erlang-b-demo` | Verlustsystem ohne Rückführung; Unempfindlichkeit gegen die Dauerverteilung | Rückführschleife mit Leck (Souvenir), Spüler-Engpass, Tagesprofil; Erlang B ist hier Prüfgröße und Faustregel im Vergleich |
| `pull-push-demo` | geschlossenes Netz (CONWIP, MVA), kein Leck, keine Ablehnung beim leeren Pool | Leck, Verlust bei leerem Pool, instationär |
| `leercontainer-demo` | deterministischer Fluss, Vorschau | stochastischer Kreislauf, Verlust von Einheiten |
| `newsvendor-evpi-demo`, `newsvendor-direkt-demo` | Bestellmenge ohne Rücklauf | Bemessung eines umlaufenden Bestands; Maß „Zyklus“ gegen „Anteil entgangen“ |
| `kai-entkopplung-demo` | feste Zahl umlaufender Einheiten | Leck |
| `phantombestand-demo` | anderer Gegenstand: unbemerkter Schwund im Regal | Becher im Kreislauf |
| `time-varying-arrivals-demo` | Andrang als Zeitprofil | Zeitprofil nur als Eingabe des Kreislaufs |

## Quellen

| Quelle | Gelesen | Verwendet für |
|---|---|---|
| Šuškevičė, Kruopienė 2021, Sustainability 13(1):247 (Verlagsfassung aus dem Archiv der TU Kaunas) | die Stellen zu den Modellen und Verlusten | Hintergrund: Pilotstudie an sieben litauischen Sommerfestivals (2019); Modelle mit Rückerstattung hatten niedrigere Anteile beschädigter und verlorener Becher, Verluste werden dort vor allem mit der Mitnahme als Andenken erklärt; die Verlustwerte zählen auch Bruch, eine Pfandhöhe nennt die Studie nicht; die Übertragbarkeit auf Weihnachtsmärkte ist nicht belegt (eigene Einordnung); **kein Souvenir-Anteil der Demo stammt daraus** |
| Toktay, van der Laan, de Brito 2003, ERIM Report ERS-2003-023-LIS (Erasmus-Universität Rotterdam) | die Stellen zu Kelle und Silver | Kelle und Silver (1989) sagen danach Rückläufe wiederverwendbarer Behälter aus früheren Verkäufen voraus und leiten daraus Bestellmengen neuer Behälter ab; Nachbarliteratur, keine Neuheitsaussage |
| Weihnachtsmarkt-Souvenirquote | keine gemessene Quote gefunden | nichts; eine Quote wird nicht erfunden |
| Zukerman, Introduction to Queueing Theory and Stochastic Teletraffic Models, arXiv 1307.2968 | Abschnitte zu Little und Erlang B | Formel von Little (eingeschwungener Zustand) und Erlang B |
| Green, Kolesar, Whitt 2007, Production and Operations Management 16(1) (Vorabfassung, Columbia University) | die Stellen zum Modell mit unbegrenzt vielen Plätzen | Poisson-verteilte Zahl belegter Plätze (Poisson-Quantil) und der Zuschlag `a + z√a` |
| Lo Cigno, Queuing Networks, Vorlesungsfolien, Universität Trient | die Folien zu geschlossenen Netzen | Produktform nach Gordon und Newell (Vergleichsrechnung im Test) |

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zum Thema: [Freizeit und Veranstaltungen](https://sebastianhanisch.net/freizeit-veranstaltungen.html).
