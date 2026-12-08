"""Plotly-Abbildungen (alle Achsen fest, `fixedrange`). Beschriftungen als Annotationen, nicht als Textspuren."""

from __future__ import annotations

import plotly.graph_objects as go

import pfd_constants as C

_LAYOUT = dict(margin=dict(l=55, r=20, t=40, b=50), height=380, legend=dict(orientation="h", y=-0.22), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")


def _achsen(fig, x_titel, y_titel, y_prozent=False):
    fig.update_xaxes(title=x_titel, fixedrange=True, showgrid=True, gridcolor="rgba(128,128,128,0.2)")
    fig.update_yaxes(title=y_titel, fixedrange=True, showgrid=True, gridcolor="rgba(128,128,128,0.2)", ticksuffix=" %" if y_prozent else "")
    return fig


def _marke(fig, x, text, farbe, ypos):
    fig.add_vline(x=x, line=dict(color=farbe, width=1.5, dash="dot"))
    fig.add_annotation(x=x, y=ypos, text=text, showarrow=False, yref="paper", bgcolor="rgba(255,255,255,0.88)", font=dict(color="#222", size=11), bordercolor=farbe, borderwidth=1)


def build_kurve(kurve: dict, ziel_prozent: float, marke: dict, nstern: int | None, n_user: int | None) -> go.Figure:
    """Anteil entgangener Ausgaben gegen die Becherzahl; Ziel als waagerechte Linie; Marken der Faustregeln und N*."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=kurve["n"], y=[100 * f for f in kurve["frac"]], mode="lines+markers", name="entgangene Ausgaben (exakte Kette)",
                             line=dict(color=C.COLOR_KETTE, width=2.5), marker=dict(size=5), hovertemplate="N = %{x}: %{y:.2f} %<extra></extra>"))
    fig.add_hline(y=ziel_prozent, line=dict(color="#555", dash="dash", width=1))
    fig.add_annotation(x=1, xref="paper", y=ziel_prozent, text=f"Ziel {ziel_prozent:.1f} %".replace(".", ","), showarrow=False, xanchor="right", yanchor="bottom", font=dict(size=11))
    spuren = [("Little", marke.get("little"), C.COLOR_LITTLE, 0.97), ("Poisson 0,95", marke.get("poisson"), C.COLOR_POISSON, 0.84), ("Erlang B", marke.get("erlang_b"), C.COLOR_ERLANG, 0.71)]
    for name, n, farbe, y in spuren:
        if n is not None and kurve["n"] and kurve["n"][0] <= n <= kurve["n"][-1]:
            _marke(fig, n, f"{name}: {n}", farbe, y)
    if nstern is not None:
        _marke(fig, nstern, f"N* = {nstern}", C.COLOR_NSTERN, 0.58)
    if n_user is not None and kurve["n"] and kurve["n"][0] <= n_user <= kurve["n"][-1]:
        fig.add_trace(go.Scatter(x=[n_user], y=[100 * kurve["frac"][kurve["n"].index(n_user)]], mode="markers", name="Ihre Becherzahl", marker=dict(size=13, symbol="diamond", color="#e8a317",
                                 line=dict(color="#222", width=1))))
    fig.update_layout(**_LAYOUT)
    return _achsen(fig, "Becher im Kreislauf N", "entgangene Ausgaben", True)


def build_abend(spur: list, n_becher: int, t_ende: float) -> go.Figure:
    """Ein simulierter Abend: sauber, in Gebrauch, schmutzig oder im Spülgang (Zahl der Becher über der Zeit); Kreuze: entgangene Ausgaben."""
    t = [z[0] for z in spur]
    sauber = [z[1] for z in spur]
    gebrauch = [z[2] for z in spur]
    schmutzig = [z[3] for z in spur]
    fig = go.Figure()
    for name, ys, farbe in (("sauber", sauber, C.COLOR_SAUBER), ("in Gebrauch", gebrauch, C.COLOR_GEBRAUCH), ("schmutzig oder im Spülgang", schmutzig, C.COLOR_SCHMUTZIG)):
        fig.add_trace(go.Scatter(x=t, y=ys, mode="lines", name=name, line=dict(color=farbe, width=2, shape="hv")))
    verloren = [z[0] for z in spur if z[5] == "entgangen"]
    if verloren:
        fig.add_trace(go.Scatter(x=verloren, y=[0] * len(verloren), mode="markers", name="entgangene Ausgabe", marker=dict(symbol="x", size=9, color="#c00000")))
    fig.update_layout(**_LAYOUT)
    fig.update_xaxes(range=[0, t_ende])
    fig.update_yaxes(range=[-0.8, n_becher + 1])
    return _achsen(fig, "Minuten seit Beginn", f"Becher (von {n_becher})")


def build_spueler(daten: dict, w_markiert: float | None = None) -> go.Figure:
    """N* gegen die Fassung des Spülers, je Spülzeit und Spülzeit-Form (gefrorenes Raster, Standardabend)."""
    fig = go.Figure()
    farben = {(3.0, 1): "#2F6B65", (3.0, 8): "#7fb7ae", (5.0, 1): "#c05a2b", (5.0, 8): "#e3a98a"}
    for w in C.SPUELER_ZEITEN:
        for k in (1, 8):
            zs = [z for z in daten["zeilen"] if abs(z["w"] - w) < 1e-9 and z["k"] == k]
            fig.add_trace(go.Scatter(x=[z["cap"] for z in zs], y=[z["N"] for z in zs], mode="lines+markers", name=f"Spülzeit {w:.0f} min, {C.FORM_NAMEN['exp' if k == 1 else 'fest']}".replace(".", ","),
                                     line=dict(color=farben[(w, k)], width=2.5 if (w_markiert is not None and abs(w - w_markiert) < 1e-9) else 1.5, dash="solid" if k == 1 else "dash"),
                                     hovertemplate="Fassung %{x}: N* = %{y}<extra></extra>"))
    fig.update_layout(**_LAYOUT)
    fig.update_xaxes(tickvals=list(C.SPUELER_FASSUNGEN))
    return _achsen(fig, "Fassung des Spülers (Becher je Gang)", "N* für höchstens 2 % entgangene Ausgaben")


def build_zielmasse(zm: dict, ziel_prozent: float) -> go.Figure:
    """Die drei Maße gegen N: entgangen je Ausgabe, Zeitanteil ohne sauberen Becher, entgangen je Ausgabe nur im Andrang."""
    ns = sorted(zm["ergebnisse"])
    fig = go.Figure()
    for schl, name, farbe in (("zeit", "Zeitanteil ohne sauberen Becher", "#8f6bb3"), ("ausgabe", "je Ausgabe, ganzer Abend", C.COLOR_KETTE), ("andrang", "je Ausgabe, nur im Andrang", C.COLOR_LITTLE)):
        fig.add_trace(go.Scatter(x=ns, y=[100 * zm["masse"][schl][n] for n in ns], mode="lines", name=name, line=dict(color=farbe, width=2.2)))
        n_st = zm["nstern"][schl]
        if n_st is not None:
            fig.add_trace(go.Scatter(x=[n_st], y=[100 * zm["masse"][schl][n_st]], mode="markers", showlegend=False, marker=dict(size=10, color=farbe, line=dict(color="#222", width=1)),
                                     hovertemplate=f"N* = {n_st}<extra></extra>"))
    fig.add_hline(y=ziel_prozent, line=dict(color="#555", dash="dash", width=1))
    fig.update_layout(**_LAYOUT)
    return _achsen(fig, "Becher im Kreislauf N", "Maß in Prozent", True)


def build_regelquoten(tab_exp: list, tab_fest: list, namen: dict) -> go.Figure:
    """Trefferquote auf Menge B je Regel und Fassung (Standard, abgestimmt), für beide Spülzeit-Formen."""
    fig = go.Figure()
    for tab, form, farbe in ((tab_exp, "exponentiell", C.COLOR_KETTE), (tab_fest, "fast fest", C.COLOR_LITTLE)):
        xs = [f"{namen[z['regel']].split(' (')[0]}, {z['fassung']}" for z in tab]
        fig.add_trace(go.Bar(x=xs, y=[100 * z["treffer_b"] for z in tab], name=f"Spülzeit {form}", marker_color=farbe, hovertemplate="%{x}: %{y:.0f} %<extra></extra>"))
    fig.update_layout(barmode="group", **_LAYOUT)
    fig.update_yaxes(range=[0, 105])
    return _achsen(fig, "", "Treffer auf Menge B", True)


def build_ueberschuss(ue, titel: str) -> go.Figure:
    """Verteilung des Überschusses N − N* (negativ: zu wenig Becher) über die 120 Instanzen der Menge B."""
    fig = go.Figure(go.Histogram(x=list(ue), xbins=dict(size=1), marker_color=C.COLOR_KETTE, hovertemplate="Überschuss %{x}: %{y} Instanzen<extra></extra>"))
    fig.add_vline(x=-0.5, line=dict(color="#c00000", dash="dash", width=1))
    fig.add_annotation(x=-0.5, y=1, yref="paper", text="links davon: Ziel verfehlt", showarrow=False, xanchor="right", font=dict(size=11, color="#c00000"))
    fig.update_layout(title=dict(text=titel, font=dict(size=13)), **_LAYOUT)
    return _achsen(fig, "Überschuss N − N* (Becher)", "Instanzen")


def build_zeitlagen(zeilen: list[dict]) -> go.Figure:
    """Zusatzbecher gegen erwartete Souvenir-Becher je Zeitlage (gefrorene Tabelle)."""
    fig = go.Figure(go.Bar(x=[z["name"] for z in zeilen], y=[z["v"] for z in zeilen], marker_color=C.COLOR_KETTE, hovertemplate="%{x}: %{y:.2f}<extra></extra>"))
    fig.update_layout(**{**_LAYOUT, "margin": dict(l=55, r=20, t=40, b=110)})
    fig.update_xaxes(tickangle=-30)
    return _achsen(fig, "", "Zusatzbecher / erwartete Souvenir-Becher")


def build_restwert(res: dict) -> go.Figure:
    """Restwert je Fenster (Balken) und Anteil der Souvenir-Becher je Fenster (Linie)."""
    f = res["fenster"]
    mitte = [(z["von"] + z["bis"]) / 2 for z in f]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=mitte, y=[z["rho"] if z["rho"] is not None else 0 for z in f], width=[(z["bis"] - z["von"]) * 0.9 for z in f], name="Restwert (Wert je verlorenem Becher / Wert eines Zusatzbechers)",
                         marker_color=C.COLOR_KETTE, hovertemplate="Minute %{x:.0f}: %{y:.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=mitte, y=[z["anteil"] for z in f], name="Anteil der Souvenir-Becher im Fenster", mode="lines+markers", line=dict(color=C.COLOR_LITTLE, width=2), yaxis="y2"))
    fig.update_layout(**_LAYOUT, yaxis2=dict(overlaying="y", side="right", range=[0, 0.5], tickformat=".0%", fixedrange=True, title="Anteil der Souvenir-Becher"))
    return _achsen(fig, "Minuten seit Beginn (Fenstermitte)", "Restwert")
