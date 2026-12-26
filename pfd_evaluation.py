"""Einstellungen, Kennzahlen und Verdikte (reine Funktionen, ohne Streamlit): jede Verdikt-Funktion gibt (Art, Text) zurück, die App ruft `getattr(st, Art)(Text)`.

Alle Zahlen sind Modellannahmen: erfundene Raten, Zeiten und Fassungen, keine Park- oder Marktdaten."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

import pfd_chain as K
import pfd_constants as C
import pfd_rules as R


def zahl(x: float, stellen: int = 1) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def prozent(anteil: float, stellen: int = 1) -> str:
    """Anteil (0 bis 1) als Prozentzahl mit Dezimalkomma, ohne Prozentzeichen."""
    return zahl(100.0 * anteil, stellen)


@dataclass(frozen=True)
class Settings:
    zeitlage: str = "mitte"
    m_u: float = C.DEFAULT_MU
    w: float = C.DEFAULT_W
    cap: int = C.DEFAULT_CAP
    q: float = C.DEFAULT_Q           # Prozent
    ziel: float = C.DEFAULT_ZIEL     # Prozent
    n: int = C.DEFAULT_N
    form: str = "exp"
    seed: int = C.DEFAULT_SEED

    @property
    def seg(self) -> list:
        return C.ZEITLAGEN[self.zeitlage]

    @property
    def k(self) -> int:
        return C.FORM_K[self.form]

    @property
    def q_anteil(self) -> float:
        return self.q / 100.0

    @property
    def ziel_anteil(self) -> float:
        return self.ziel / 100.0

    @property
    def a_peak(self) -> float:
        """Spitzenangebot: höchste Ausgaberate mal (Gebrauch + Spülzeit), in Bechern (Lehrbuch: Little)."""
        return max(lam for _, lam in self.seg) * (self.m_u + self.w)

    @property
    def erwartete_ausgaben(self) -> float:
        return sum(d * lam for d, lam in self.seg)

    def segs(self, q_anteil: float | None = None) -> list:
        q = self.q_anteil if q_anteil is None else q_anteil
        return [(d, lam, q) for d, lam in self.seg]


def live_n_max(cap: int, k: int) -> int:
    """Größtes N, dessen Kette höchstens `C.MAX_ZUSTAENDE` Zustände hat (so viel rechnet die App live)."""
    n = 1
    while n < C.N_MAX and K.zustandszahl(n + 1, cap, k) <= C.MAX_ZUSTAENDE:
        n += 1
    return n


def restwert_n_max(cap: int) -> int:
    """Größtes N, bis zu dem die Fenster-Zerlegung rechnet (Kette mit exponentieller Spülzeit, höchstens `C.MAX_ZUSTAENDE_ZERLEGUNG` Zustände)."""
    n = 2
    while n < C.N_MAX and K.zustandszahl(n + 1, cap, 1) <= C.MAX_ZUSTAENDE_ZERLEGUNG:
        n += 1
    return n


# ---------------------------------------------------------------- Reiter 1: Verlustkurve, N*, Zielmaße

def kurvenfenster(a: float, ziel: float, live_max: int, lauf_n, n_user: int | None = None, extra_ns=()) -> dict:
    """N* und die Punkte der Verlustkurve. N* kommt aus der Klammersuche der exakten Kette (`pfd_chain.n_stern`, nie über `live_max`); die Kurve läuft von 0,5 bis
    mindestens 1,2 mal Spitzenangebot (und bis N* + 4) mit höchstens etwa 20 Punkten, dazu N* − 1, N*, die Becherzahl des Nutzers und `extra_ns`.
    `lauf_n(N)` liefert das Ergebnis von `pfd_chain.lauf`. Rückgabe: `ergebnisse` (N -> Ergebnis), `nstern`, `nstern_i` (None, wenn das Ziel bis `live_max` nicht erreicht wird)."""
    erg: dict = {}

    def f(n):
        if n not in erg:
            erg[n] = lauf_n(n)
        return erg[n]["frac"]

    start = max(1, min(live_max, int(1.5 * a)))
    nstern, nstern_i = K.n_stern(f, ziel, start=start, nmax=live_max)
    lo = max(1, min(live_max, int(0.5 * a)))
    hi = min(live_max, max(math.ceil(1.2 * a) + 1, (nstern if nstern is not None else live_max) + 4))
    hi = max(hi, lo)
    schritt = max(1, (hi - lo) // 20)
    punkte = set(range(lo, hi + 1, schritt)) | {hi}
    for n in [nstern, None if nstern is None else nstern - 1, n_user, *extra_ns]:
        if n is not None and 1 <= n <= live_max:
            punkte.add(n)
    for n in sorted(punkte):
        f(n)
    return {"ergebnisse": dict(sorted(erg.items())), "nstern": nstern, "nstern_i": nstern_i, "live_max": live_max, "a": a}


def marken(a: float, ziel: float) -> dict:
    """Die Becherzahlen der Faustregeln bei Spitzenangebot a: Little, Poisson-Quantil 0,95 („Newsvendor“) und Erlang B zum Ziel."""
    return {"little": R.n_regel("little", a, None), "poisson": R.n_regel("poisson", a, 0.95), "erlang_b": R.n_regel("erlang_b", a, ziel)}


def zielmasse(fenster: dict, seg, ziel: float, lauf_n) -> dict:
    """N* für dasselbe Ziel (höchstens `ziel`) bei drei Maßen: entgangen je Ausgabe über den Abend, Zeitanteil ohne sauberen Becher, entgangen je Ausgabe nur im
    Andrang (Abschnitt mit der höchsten Rate). Je Maß eine eigene Klammersuche (nie über `fenster['live_max']`); `lauf_n(N)` wie in `kurvenfenster`.
    Rückgabe: `ergebnisse` (alle gerechneten N), `masse` (je Maß N -> Wert), `nstern` (None, wenn das Ziel bis zur Rechengrenze nicht erreicht wird)."""
    erg = dict(fenster["ergebnisse"])
    p = max(range(len(seg)), key=lambda i: seg[i][1])

    def r(n):
        if n not in erg:
            erg[n] = lauf_n(n)
        return erg[n]

    messen = {"ausgabe": lambda n: r(n)["frac"], "zeit": lambda n: r(n)["leer_sum"] / r(n)["dauer"], "andrang": lambda n: r(n)["lost"][p] / r(n)["req"][p]}
    start = max(1, min(fenster["live_max"], int(1.5 * fenster["a"])))
    nstern = {m: K.n_stern(f, ziel, start=start, nmax=fenster["live_max"])[0] for m, f in messen.items()}
    ns = sorted(erg)
    masse = {m: {n: f(n) for n in ns} for m, f in messen.items()}
    n0 = nstern["ausgabe"]
    anteil_andrang = None
    if n0 is not None and r(n0)["lost_sum"] > 1e-12:
        anteil_andrang = r(n0)["lost"][p] / r(n0)["lost_sum"]
    return {"ergebnisse": dict(sorted(erg.items())), "masse": masse, "nstern": nstern, "andrang_anteil": anteil_andrang, "peak": p, "peak_ist_alles": len(seg) == 1}


def spueler_nachschlagen(daten: dict, cap: int, w: float, k: int) -> dict | None:
    """Zeile des gefrorenen Spüler-Rasters (Standardabend) oder None."""
    for z in daten["zeilen"]:
        if z["cap"] == cap and abs(z["w"] - w) < 1e-9 and z["k"] == k:
            return z
    return None


def ist_standardraster(s: Settings) -> bool:
    """Gilt das gefrorene Spüler-Raster für diese Einstellung? (Standardabend-Zeitlage, Gebrauch 15, Souvenir 0, Ziel 2 %)"""
    return s.zeitlage == "mitte" and abs(s.m_u - 15.0) < 1e-9 and s.q == 0 and abs(s.ziel - 2.0) < 1e-9


def verdict_kurve(s: Settings, fenster: dict, marke: dict, loss_marke: dict, spueler: dict | None = None) -> tuple[str, str]:
    """Verdikt zu Reiter 1 (Verlustkurve): was Little, Poisson-Quantil und Erlang B bei dieser Einstellung liefern und wie viele Becher das Ziel braucht.
    `loss_marke`: entgangener Anteil bei den Markenwerten (None, wenn über der Live-Grenze). `spueler`: gefrorenes Raster, nur für den Satz zur anderen Spülzeit-Form."""
    ziel = s.ziel_anteil
    nstern = fenster["nstern"]
    lt = loss_marke.get("little")
    bed = (f"Spülzeit {C.FORM_NAMEN[s.form]}, Fassung {s.cap}, Souvenir {zahl(s.q)} %, {C.ZEITLAGE_NAMEN[s.zeitlage]}")
    if nstern is None:
        return "warning", (f"Bis {fenster['live_max']} Becher (Rechengrenze der App für diese Fassung und Spülzeit-Form) wird das Ziel von höchstens {zahl(s.ziel)} % entgangener "
                           f"Ausgaben nicht erreicht ({bed}). Die vorgerechnete Tabelle im Abschnitt „Spüler als Engpass“ nennt N* für die Raster-Werte.")
    teile = []
    if lt is not None:
        teile.append(f"Die Faustregel Little (Spitzenangebot {zahl(s.a_peak)} aufgerundet = {marke['little']} Becher) lässt {prozent(lt)} % der Ausgaben entgehen")
    teile.append(f"das Ziel von höchstens {zahl(s.ziel)} % braucht N* = {nstern} Becher")
    text = "; ".join(teile) + f" ({bed})."
    if spueler is not None and ist_standardraster(s):
        z_andere = spueler_nachschlagen(spueler, s.cap, s.w, 8 if s.k == 1 else 1)
        if z_andere is not None and z_andere["N"] is not None:
            text += f" Bei Spülzeit {C.FORM_NAMEN['fest' if s.k == 1 else 'exp']}: N* = {z_andere['N']} (gefrorene Tabelle, gleiche übrige Einstellung)."
    kind = "success" if lt is not None and lt <= ziel else "warning"
    return kind, text


def verdict_zielmass(zm: dict, ziel_prozent: float) -> tuple[str, str]:
    """Verdikt zu den drei Zielmaßen: N* hängt am Maß."""
    n = zm["nstern"]
    if any(v is None for v in n.values()):
        return "warning", "Mindestens eines der drei Maße erreicht das Ziel im gerechneten Bereich nicht; die Kurve oben zeigt, wie weit."
    text = (f"Dasselbe Ziel „höchstens {zahl(ziel_prozent)} %“ braucht je nach Maß {n['ausgabe']} (entgangene Ausgaben je Ausgabe, ganzer Abend), "
            f"{n['zeit']} (Zeitanteil ohne sauberen Becher) oder {n['andrang']} Becher (entgangene Ausgaben je Ausgabe nur im Andrang).")
    if zm["peak_ist_alles"]:
        text += " Bei gleichmäßiger Nachfrage gibt es keinen Andrang: das erste und das dritte Maß fallen zusammen."
    elif zm["andrang_anteil"] is not None:
        text += f" Auf den Andrang entfallen {prozent(zm['andrang_anteil'], 0)} % der entgangenen Ausgaben."
    kind = "info" if len(set(n.values())) > 1 else "success"
    return kind, text


# ---------------------------------------------------------------- Reiter 1: Spüler-Raster (gefroren)

def verdict_spueler(daten: dict, w: float = 3.0) -> tuple[str, str]:
    """Verdikt zum Spüler-Raster (Standardabend, Gebrauch 15, Ziel 2 %, Souvenir 0, exponentielle Spülzeit): Fassung 1 gegen Fassung 6 und der Gegenfall mit viel Kapazität."""
    z = {c: spueler_nachschlagen(daten, c, w, 1) for c in C.SPUELER_FASSUNGEN}
    z8 = {c: spueler_nachschlagen(daten, c, w, 8) for c in C.SPUELER_FASSUNGEN}
    if any(v is None or v["N"] is None for v in list(z.values()) + list(z8.values())):
        return "warning", "Das Spüler-Raster ist unvollständig."
    ab3 = [z[c]["N"] for c in C.SPUELER_FASSUNGEN if c >= 3]
    text = (f"Fassung 1 braucht N* = {z[1]['N']} Becher (exponentielle Spülzeit; fast feste Spülzeit {z8[1]['N']}) gegen {z[6]['N']} bei Fassung 6 ({z8[6]['N']}), "
            f"bei Spülzeit {zahl(w, 0)} Minuten. Ab Fassung 3: N* = {', '.join(str(z[c]['N']) for c in C.SPUELER_FASSUNGEN if c >= 3)} "
            f"für Fassung {', '.join(str(c) for c in C.SPUELER_FASSUNGEN if c >= 3)}")
    if max(ab3) - min(ab3) <= 2:
        text += f" (Gegenfall: mehr Kapazität ändert dort wenig, Unterschied höchstens {max(ab3) - min(ab3)})."
    else:
        text += f" (mehr Kapazität senkt N* hier noch um bis zu {max(ab3) - min(ab3)} Becher)."
    return "info", text


# ---------------------------------------------------------------- Reiter 2: Faustregeln (gefroren)

def lade_zeilen(daten: dict, menge: str, form: str) -> list:
    return daten[menge][str(C.FORM_K[form])]


def regel_ergebnis(zeilen_a: list, zeilen_b: list, regel: str, p, q_schluessel: str = "N_0.0") -> dict:
    """Trefferquote auf A und B, Überschuss N − N* auf B (Mittel, 10/50/90 %) und Überschuss nur über die Treffer."""
    ta, _ = R.bewerte(zeilen_a, regel, p, q_schluessel)
    tb, ue = R.bewerte(zeilen_b, regel, p, q_schluessel)
    treffer = ue >= 0
    return {"regel": regel, "p": p, "treffer_a": ta, "treffer_b": tb, "ue_mittel": float(ue.mean()), "ue_p": [float(np.percentile(ue, x)) for x in (10, 50, 90)],
            "ue_treffer": float(ue[treffer].mean()) if treffer.any() else None, "ue": ue}


def regeltabelle(daten: dict, form: str) -> list[dict]:
    """Je Regel Standard und abgestimmt (auf A, mindestens 90 % Treffer) für eine Spülzeit-Form, gemessen auf B."""
    a, b = lade_zeilen(daten, "A", form), lade_zeilen(daten, "B", form)
    zeilen = []
    for regel in R.REGELN:
        std = regel_ergebnis(a, b, regel, R.STANDARD_PARAMETER[regel])
        zeilen.append({"fassung": "Standard", **std})
        if regel != "little":
            p = R.abstimmen(a, regel)
            if p is not None:
                zeilen.append({"fassung": "abgestimmt", **regel_ergebnis(a, b, regel, p)})
    return zeilen


def uebertragung(daten: dict, von: str, nach: str) -> list[dict]:
    """Auf der Spülzeit-Form `von` abgestimmt (Menge A), auf der Form `nach` gemessen (Menge B)."""
    a = lade_zeilen(daten, "A", von)
    b = lade_zeilen(daten, "B", nach)
    zeilen = []
    for regel in R.REGELN:
        if regel == "little":
            continue
        p = R.abstimmen(a, regel)
        if p is not None:
            zeilen.append({"regel": regel, "p": p, **{k: v for k, v in regel_ergebnis(lade_zeilen(daten, "A", nach), b, regel, p).items() if k not in ("regel", "p")}})
    return zeilen


def form_effekt(daten: dict) -> dict:
    """N* bei exponentieller minus N* bei fast fester Spülzeit (Menge B, q = 0): Mittel, Perzentile, Anteil ohne Unterschied."""
    e = lade_zeilen(daten, "B", "exp")
    f = lade_zeilen(daten, "B", "fest")
    d = np.array([x["N_0.0"] - y["N_0.0"] for x, y in zip(e, f)])
    di = np.array([x["Ni_0.0"] - y["Ni_0.0"] for x, y in zip(e, f)])
    return {"mittel": float(d.mean()), "p": [float(np.percentile(d, x)) for x in (10, 50, 90)], "median_i": float(np.median(di)),
            "p_i": [float(np.percentile(di, x)) for x in (10, 90)], "anteil_null": float((d == 0).mean()), "n": len(d)}


def verdict_faustregeln(tab_exp: list, tab_fest: list) -> tuple[str, str]:
    """Verdikt zu den Faustregeln: Standardwerte gegen abgestimmte, in beiden Spülzeit-Formen; mit dem Gegenfall Erlang B bei fast fester Spülzeit."""
    def zeile(tab, regel, fassung):
        return next((z for z in tab if z["regel"] == regel and z["fassung"] == fassung), None)

    p_e, p_f = zeile(tab_exp, "poisson", "Standard"), zeile(tab_fest, "poisson", "Standard")
    p_ea = zeile(tab_exp, "poisson", "abgestimmt")
    eb_f, eb_e = zeile(tab_fest, "erlang_b", "Standard"), zeile(tab_exp, "erlang_b", "Standard")
    l_e, l_f = zeile(tab_exp, "little", "Standard"), zeile(tab_fest, "little", "Standard")
    if None in (p_e, p_f, eb_f, eb_e, l_e, l_f):
        return "warning", "Die Regeltabelle ist unvollständig."
    text = (f"Little trifft das Ziel in {prozent(l_e['treffer_b'])} % (exponentielle Spülzeit) bzw. {prozent(l_f['treffer_b'])} % (fast feste Spülzeit) der {C.N_INSTANZEN} Instanzen der Menge B. "
            f"Das Poisson-Quantil mit α = 0,95 trifft in {prozent(p_e['treffer_b'])} % bzw. {prozent(p_f['treffer_b'])} %")
    if p_ea is not None:
        text += f"; auf Menge A abgestimmt (α = {zahl(p_ea['p'], 3)}) in {prozent(p_ea['treffer_b'])} % mit im Mittel {zahl(p_ea['ue_mittel'])} Bechern Überschuss (exponentielle Spülzeit)"
    text += (f". Gegenfall: Erlang B ohne Abstimmung trifft bei fast fester Spülzeit schon in {prozent(eb_f['treffer_b'])} % (bei exponentieller {prozent(eb_e['treffer_b'])} %). "
             "Eine Abstimmung gilt nur für die Spülzeit-Form, mit der abgestimmt wurde (Tabelle unten).")
    return "info", text


# ---------------------------------------------------------------- Reiter 2: Gegenprobe der Kette (gefroren)

def sim_uebersicht(daten: dict) -> dict:
    """Kette mit Erlang-8-Spülzeit und exponentiellem Gebrauch gegen Simulation mit fester Spülzeit und drei Gebrauchsdauern (Menge B, q = 0)."""
    aus = {"n": len(daten["zeilen"]), "abende": daten["abende"], "fenster": daten["fenster"]}
    for g in ("exp", "erlang4", "fest"):
        diffs = [z[g]["Ns"] - z["Nk"] for z in daten["zeilen"] if z[g]["Ns"] is not None]
        nicht = sum(1 for z in daten["zeilen"] if z[g]["Ns"] is None)
        verl = np.array([z[g]["verlust_bei_Nk"] for z in daten["zeilen"]])
        aus[g] = {"mittel": float(np.mean(diffs)) if diffs else None, "p": [float(np.percentile(diffs, x)) for x in (10, 50, 90)] if diffs else None,
                  "mehr": sum(1 for d in diffs if d > 0), "gleich": sum(1 for d in diffs if d == 0), "weniger": sum(1 for d in diffs if d < 0), "nicht_gefunden": nicht,
                  "verlust_median": float(np.median(verl)), "verlust_p": [float(np.percentile(verl, x)) for x in (10, 90)],
                  "ueber_ziel": int((verl > 0.02).sum())}
    return aus


def verdict_sim(u: dict) -> tuple[str, str]:
    e, g, f = u["exp"], u["erlang4"], u["fest"]
    text = (f"Die Kette (exponentieller Gebrauch, Spülzeit Erlang-8) gegen die Simulation mit fester Spülzeit ({u['abende']} Abende je Zelle, {u['n']} Instanzen der Menge B, q = 0): "
            f"bei exponentiellem Gebrauch braucht die Simulation im Mittel {zahl(abs(e['mittel']), 2)} Becher {'weniger' if e['mittel'] < 0 else 'mehr'} als N* der Kette; "
            f"bei Erlang-4-Gebrauch {zahl(g['mittel'], 2)}, bei festem Gebrauch {zahl(f['mittel'], 2)} Becher mehr (Differenz Simulation minus Kette). "
            f"Beim N* der Kette liegt die Simulation mit festem Gebrauch in {f['ueber_ziel']} von {u['n']} Instanzen über 2 % (Schätzwerte mit Stichprobenunsicherheit; ein Teil davon liegt nahe bei 2 %). "
            f"Die Kette unterschätzt N* bei gleichmäßigerem Gebrauch also im Mittel um {zahl(g['mittel'], 1)} bis {zahl(f['mittel'], 1)} Becher; die Simulation im Expander prüft das für die eigene Einstellung.")
    return "info", text


# ---------------------------------------------------------------- Reiter 3: Souvenirjäger

def zusatz_becher(n0i: float, nqi: float, q_prozent: float, req: float, souv: float) -> dict:
    """Zusatzbecher gegen N*(0), je Prozentpunkt Souvenir-Anteil, und beide Zählweisen der Massenbilanz: q mal alle erwarteten Ausgaben, erwartete Souvenir-Becher."""
    dn = nqi - n0i
    return {"dn": dn, "je_prozentpunkt": dn / q_prozent, "masse_ausgaben": req / 100.0, "masse_souvenir": souv / q_prozent,
            "verhaeltnis_ausgaben": dn / (q_prozent / 100.0 * req), "verhaeltnis_souvenir": dn / souv if souv > 0 else None}


def verdict_zusatz(z: dict, q_prozent: float, zeitlage_name: str) -> tuple[str, str]:
    r = z["verhaeltnis_souvenir"]
    text = (f"{zeitlage_name}: ein Prozentpunkt Souvenirjäger kostet {zahl(z['je_prozentpunkt'], 2)} zusätzliche Becher (gemessen bei {zahl(q_prozent, 0)} % und dem Ziel von N*), "
            f"die Massenbilanz würde {zahl(z['masse_souvenir'], 2)} (erwartete Souvenir-Becher je Prozentpunkt) bzw. {zahl(z['masse_ausgaben'], 2)} (Souvenir-Anteil mal alle erwarteten Ausgaben) verlangen. "
            f"Verhältnis zu den erwarteten Souvenir-Bechern: {zahl(r, 2)}; keine Konstante „Hälfte“.")
    return "info", text


def zeitlagen_verhaeltnis(zeile: dict) -> dict:
    """Zusatzbecher je Prozentpunkt und beide Verhältnisse für eine Zeile der gefrorenen Zeitlagen-Tabelle (Souvenir-Anteil 5 %)."""
    return zusatz_becher(zeile["Ni0"], zeile["Ni5"], 5.0, zeile["req"], zeile["souv5"])


def verdict_zeitlagen(daten: dict) -> tuple[str, str]:
    """Gegenfall: das Verhältnis hängt an der Zeitlage."""
    v = {z["name"]: zeitlagen_verhaeltnis(z)["verhaeltnis_souvenir"] for z in daten["zeilen"]}
    spanne = (min(v.values()), max(v.values()))
    text = (f"Zusatzbecher gegen erwartete Souvenir-Becher (5 %, Fassung 6, Ziel 2 %): Andrang in der Mitte {zahl(v['Andrang in der Mitte (Standard)'], 2)}, "
            f"Andrang am Ende {zahl(v['Andrang am Ende'], 2)}, Andrang am Anfang {zahl(v['Andrang am Anfang'], 2)}. In allen {len(v)} gerechneten Zeitlagen liegt das Verhältnis "
            f"zwischen {zahl(spanne[0], 2)} und {zahl(spanne[1], 2)}; „die Hälfte“ ist kein fester Wert.")
    return "info", text


def verdict_restwert(res: dict, anteil_frei: float | None) -> tuple[str, str]:
    """Verdikt zur Fenster-Zerlegung: wann ein Souvenir-Becher etwas kostet."""
    if res["g0"] <= 1e-9 or res["rho_gesamt"] is None:
        return "info", "Bei dieser Becherzahl entgehen praktisch keine Ausgaben: ein weiterer Becher spart nichts, und ein Souvenir-Becher kostet nichts. Weniger Becher wählen."
    f = res["fenster"]
    frueh = f[0]["rho"]
    text = (f"Wert je verlorenem Becher geteilt durch den Wert eines Zusatzbechers: im ersten Fenster ({zahl(f[0]['von'], 0)} bis {zahl(f[0]['bis'], 0)} min) {zahl(frueh, 2)}, "
            f"im letzten Fenster {zahl(f[-1]['rho'], 2)}; für den ganzen Abend (Souvenir-Anteil in allen Fenstern zugleich) {zahl(res['rho_gesamt'], 2)}.")
    if anteil_frei is not None:
        text += f" {prozent(anteil_frei, 0)} % der Souvenir-Becher gehen in Fenstern verloren, in denen ein Becher weniger als 1 % eines Zusatzbechers kostet."
    if res["g0"] < 0.01:
        text += f" Absolut ist das wenig: Ein Zusatzbecher spart bei dieser Becherzahl nur {zahl(res['g0'], 4)} entgangene Ausgaben je Abend."
    return "info", text


# ---------------------------------------------------------------- Zuschlag für Souvenirjäger (gefroren)

def zuschlag_tabelle(daten: dict, form: str) -> dict:
    a, b = lade_zeilen(daten, "A", form), lade_zeilen(daten, "B", form)
    f_abg = R.zuschlag_abstimmen(a)
    zeilen = []
    for name, f in (("kein Zuschlag", 0.0), ("Massenbilanz (f = 1)", 1.0), ("abgestimmt auf Menge A", f_abg)):
        if f is None:
            continue
        ta, _ = R.zuschlag(a, f)
        tb, ue = R.zuschlag(b, f)
        zeilen.append({"name": name, "f": f, "treffer_a": ta, "treffer_b": tb, "ue_mittel": float(ue.mean()), "ue_p": [float(np.percentile(ue, x)) for x in (10, 50, 90)]})
    dn = np.array([z["Ni_0.05"] - z["Ni_0.0"] for z in b])
    mass = np.array([z["souv_bei_N"] for z in b])
    return {"zeilen": zeilen, "f_abgestimmt": f_abg, "verhaeltnis_p": [float(np.percentile(dn / mass, x)) for x in (10, 50, 90)],
            "verhaeltnis_min": float((dn / mass).min()), "verhaeltnis_max": float((dn / mass).max())}


# ---------------------------------------------------------------- Darstellung

def kurve_daten(fenster: dict) -> dict:
    """Punkte der Verlustkurve (N und Anteil entgangener Ausgaben)."""
    ns = list(fenster["ergebnisse"])
    return {"n": ns, "frac": [fenster["ergebnisse"][n]["frac"] for n in ns]}
