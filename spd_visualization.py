"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import spd_constants as C


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", yanchor="top", y=-0.18, x=0),
                      plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_verlauf(lauf, y_best: int, anlauf: int):
    """Oben: Schutzniveau über die Abfahrten (Mittel, 10-%- bis 90-%-Quantil, erster Lauf, bestes y). Unten: Verkäufe des ersten Laufs."""
    x = np.arange(1, len(lauf.y_mittel) + 1)
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.6, 0.4], vertical_spacing=0.08,
                        subplot_titles=("Schutzniveau y", "Verkäufe je Abfahrt (erster Lauf)"))
    xs = x.tolist()
    fig.add_trace(go.Scatter(x=xs + xs[::-1], y=np.round(lauf.y_q90, 2).tolist() + np.round(lauf.y_q10, 2).tolist()[::-1], fill="toself",
                             fillcolor="rgba(192,80,77,0.15)", line=dict(width=0), hoverinfo="skip", name="10-%- bis 90-%-Quantil der Läufe"), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=np.round(lauf.y_mittel, 2), mode="lines", line=dict(color=C.COLOR_NAIV, width=3), name="Mittel über die Läufe",
                             hovertemplate="Abfahrt %{x}: y %{y:.1f}<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=lauf.y_lauf, mode="lines", line=dict(color=C.COLOR_GRAU, width=1, shape="hv"), name="erster Lauf",
                             hovertemplate="Abfahrt %{x}: y %{y}<extra></extra>"), row=1, col=1)
    fig.add_hline(y=y_best, line_dash="dash", line_color=C.COLOR_BEST, row=1, col=1, annotation_text=f"bestes festes y = {y_best}",
                  annotation_position="top right")
    if anlauf > 1:
        fig.add_vrect(x0=0.5, x1=min(anlauf, len(x)) + 0.5, fillcolor="rgba(130,130,130,0.12)", line_width=0, row=1, col=1,
                      annotation_text="Anlauf", annotation_position="bottom left")
    fig.add_trace(go.Scatter(x=x, y=lauf.teuer_lauf, mode="lines", line=dict(color=C.COLOR_TEUER, width=1.5), name="teure Verkäufe",
                             hovertemplate="Abfahrt %{x}: %{y} teuer<extra></extra>"), row=2, col=1)
    fig.add_trace(go.Scatter(x=x, y=lauf.billig_lauf, mode="lines", line=dict(color=C.COLOR_BILLIG, width=1.5), name="billige Verkäufe",
                             hovertemplate="Abfahrt %{x}: %{y} billig<extra></extra>"), row=2, col=1)
    voll = x[lauf.voll_lauf]
    if voll.size:
        fig.add_trace(go.Scatter(x=voll, y=lauf.teuer_lauf[lauf.voll_lauf], mode="markers", marker=dict(symbol="x", color=C.COLOR_NAIV, size=6),
                                 name="ausgebucht", hovertemplate="Abfahrt %{x}: ausgebucht<extra></extra>"), row=2, col=1)
    fig.update_yaxes(range=[-1, C.CAPACITY + 3], row=1, col=1)
    fig.update_yaxes(range=[-1, C.CAPACITY + 3], row=2, col=1)
    fig.update_xaxes(title_text="Abfahrt", row=2, col=1)
    return _base(fig, 560)


def build_abbildung(spirale, y_best: int, start: int):
    """Die Abbildung y -> nächstes y ohne Stichprobenfehler mit Diagonale, Fixpunkten und dem Weg vom Start."""
    f = spirale.abbildung
    n = len(f) - 1
    x = np.arange(n + 1)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, n], y=[0, n], mode="lines", line=dict(color=C.COLOR_GRAU, dash="dot"), name="nächstes y = y", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=x, y=f, mode="lines", line=dict(color=C.COLOR_NAIV, width=2, shape="hv"), name="nächstes y",
                             hovertemplate="y %{x} → %{y}<extra></extra>"))
    px, py = [], []
    for a, b in zip(spirale.pfad[:-1], spirale.pfad[1:]):
        px += [a, a, b]
        py += [a, b, b]
    if px:
        fig.add_trace(go.Scatter(x=px, y=py, mode="lines", line=dict(color=C.COLOR_TEUER, width=1.5), name=f"Weg vom Start {start}", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=spirale.fixpunkte, y=spirale.fixpunkte, mode="markers", marker=dict(color=C.COLOR_NAIV, size=8, symbol="circle-open"),
                             name="Fixpunkte", hovertemplate="Fixpunkt %{x}<extra></extra>"))
    fig.add_trace(go.Scatter(x=[spirale.ende], y=[spirale.ende], mode="markers", marker=dict(color=C.COLOR_TEUER, size=12), name="Ende vom Start aus",
                             hovertemplate="Ende %{x}<extra></extra>"))
    fig.add_vline(x=y_best, line_dash="dash", line_color=C.COLOR_BEST, annotation_text=f"bestes y {y_best}", annotation_position="top")
    fig.update_xaxes(title_text="benutztes y", range=[-1, n + 1])
    fig.update_yaxes(title_text="nächstes y", range=[-1, n + 1])
    return _base(fig, 440)


def build_flaeche(daten: dict, punkt=None):
    """Verlust am Ende der Abbildung (eingefroren) über L und den flexiblen Anteil; `punkt` = (L, Anteil) markiert, falls er im Raster liegt."""
    fig = go.Figure(go.Heatmap(x=[str(v) for v in daten["L"]], y=[f"{p:.1f}".replace(".", ",") for p in daten["phi"]], z=daten["verlust"],
                               colorscale="Reds", zmin=0, colorbar=dict(title=dict(text="Verlust<br>(Punkte)", side="top")),
                               customdata=daten["diff"],
                               hovertemplate="L = %{x}, Anteil flexibel %{y}<br>Verlust %{z:.2f} Punkte, Ende − bestes y = %{customdata}<extra></extra>"))
    if punkt is not None:
        L, phi = punkt
        if L in daten["L"] and round(phi, 1) in daten["phi"] and abs(phi - round(phi, 1)) < 1e-9:
            fig.add_trace(go.Scatter(x=[str(L)], y=[f"{phi:.1f}".replace(".", ",")], mode="markers", marker=dict(symbol="square-open", size=22, color="black",
                                     line=dict(width=2)), name="Ihre Einstellung", hoverinfo="skip"))
    fig.update_xaxes(title_text="nur billige Kunden L", type="category")
    fig.update_yaxes(title_text="Anteil flexibler Kunden an F + H = 25", type="category")
    return _base(fig, 420)


def build_zeit(werte: dict, namen: dict, farben: dict, y_best: int):
    """Mittleres Schutzniveau über die Abfahrten für die gezeigten Regeln."""
    fig = go.Figure()
    for schluessel, w in werte.items():
        x = np.arange(1, len(w["y_verlauf"]) + 1)
        fig.add_trace(go.Scatter(x=x, y=np.round(w["y_verlauf"], 2), mode="lines", line=dict(color=farben[schluessel], width=2.5), name=namen[schluessel],
                                 hovertemplate="Abfahrt %{x}: y %{y:.1f}<extra></extra>"))
    fig.add_hline(y=y_best, line_dash="dash", line_color=C.COLOR_BEST, annotation_text=f"bestes festes y = {y_best}", annotation_position="top right")
    fig.update_xaxes(title_text="Abfahrt")
    fig.update_yaxes(title_text="y (Mittel über die Läufe)", range=[-1, C.CAPACITY + 3])
    return _base(fig, 340)
