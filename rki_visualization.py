"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import math

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import rki_constants as C
from rki_scenario import auftrag_name


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360, legend=True):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), plot_bgcolor="rgba(0,0,0,0)", showlegend=legend,
                      legend=dict(orientation="h", y=-0.22) if legend else None)
    return lock_axes(fig)


def build_instance(inst, packing_before, blocked, packing_after):
    """Zwei Zeilen: oben die beste Ladung ohne Angriff, unten nach dem Angriff. Balkenhöhe = Erlös; geladen grün, gesperrt rot, nicht geladen grau."""
    labels = [f"{auftrag_name(i)}<br>Vol. {inst.w[i]}" for i in range(inst.n)]
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.14,
                        subplot_titles=(f"Ohne Angriff: beste Ladung (Lkw fasst {inst.cap})", "Nach dem Angriff: beste Ladung der übrigen Aufträge"))
    for row, (pack, gone) in enumerate(((set(packing_before), set()), (set(packing_after), set(blocked))), start=1):
        for status, color, text in (("geladen", C.COLOR_PACKED, lambda i: i in pack), ("gesperrt", C.COLOR_BLOCKED, lambda i: i in gone),
                                    ("nicht geladen", C.COLOR_OTHER, lambda i: i not in pack and i not in gone)):
            idx = [i for i in range(inst.n) if text(i)]
            fig.add_trace(go.Bar(x=[labels[i] for i in idx], y=[inst.p[i] for i in idx], name=status, marker_color=color, showlegend=row == 1,
                                 legendgroup=status, hovertemplate="%{x}: Erlös %{y}<extra>" + status + "</extra>"), row=row, col=1)
    fig.update_yaxes(title_text="Erlös", row=1, col=1)
    fig.update_yaxes(title_text="Erlös", row=2, col=1)
    fig.update_xaxes(categoryorder="array", categoryarray=labels)
    return _base(fig, height=470)


def build_rules(shares: dict[str, float | None]):
    """Schadensanteil je Regel (0 = wirkungslos, 1 = so gut wie der beste Angriff)."""
    rules = ["g1", "g2", "g3", "g4"]
    descr = {"g1": "g1 größter Erlös", "g2": "g2 größter Erlös je Volumen", "g3": "g3 schrittweise mit Neupacken", "g4": "g4 zufällig"}
    ys = [0 if shares.get(r) is None else shares[r] for r in rules]
    fig = go.Figure(go.Bar(x=[descr[r] for r in rules], y=ys, marker_color=[C.COLOR_RULES[r] for r in rules], text=[("–" if shares.get(r) is None else f"{shares[r]:.2f}".replace(".", ",")) for r in rules],
                           textposition="outside", hovertemplate="%{x}: %{y:.2f}<extra></extra>"))
    fig.update_yaxes(title_text="Schadensanteil", range=[0, 1.15])
    return _base(fig, height=320, legend=False)


def build_counts(counts: list[tuple[str, int | None, str]]):
    """Zähler nebeneinander, log-Achse. `counts`: (Beschriftung, Zahl oder None, Einheit). Verschiedene Einheiten, nie addiert."""
    items = [(lab, val, unit) for lab, val, unit in counts if val is not None and val > 0]
    fig = go.Figure(go.Bar(y=[f"{lab} ({unit})" for lab, _, unit in items], x=[val for _, val, _ in items], orientation="h",
                           marker_color=[C.COLOR_LINE, C.COLOR_PACKED, C.COLOR_RULES["g2"]][:len(items)],
                           text=[f"{val:,}".replace(",", " ") for _, val, _ in items], textposition="auto", hovertemplate="%{y}: %{x}<extra></extra>"))
    fig.update_xaxes(type="log", title_text="Anzahl (logarithmisch)")
    fig.update_yaxes(autorange="reversed")
    return _base(fig, height=230, legend=False)


def build_histogram(cell: dict, budget: int):
    """Histogramm der Knotenzahl (log10); nicht gelöste Instanzen (Abbruch bei 300 000) in eigener Farbe; senkrechte Linie beim gewählten Budget."""
    solved = [math.log10(max(1, x)) for x, s in zip(cell["nodes"], cell["solved"]) if s]
    unsolved = [math.log10(max(1, x)) for x, s in zip(cell["nodes"], cell["solved"]) if not s]
    bins = dict(start=0, end=6, size=0.25)
    fig = go.Figure()
    fig.add_trace(go.Histogram(x=solved, xbins=bins, name="gelöst", marker_color=C.COLOR_LINE, hovertemplate="10^%{x:.2f} Knoten: %{y} Instanzen<extra></extra>"))
    if unsolved:
        fig.add_trace(go.Histogram(x=unsolved, xbins=bins, name=f"nicht gelöst bei {cell['budget']:,}".replace(",", " "), marker_color=C.COLOR_BLOCKED,
                                   hovertemplate="nicht gelöst: %{y} Instanzen<extra></extra>"))
    fig.add_vline(x=math.log10(budget), line_dash="dash", line_color="#555", annotation_text="Budget", annotation_position="top")
    fig.update_xaxes(title_text="Knoten der Verzweigung (Folger-DP), logarithmisch", tickvals=[0, 1, 2, 3, 4, 5, 6], ticktext=["1", "10", "100", "1 000", "10 000", "100 000", "1 000 000"], range=[0, 6.2])
    fig.update_yaxes(title_text="Instanzen")
    fig.update_layout(barmode="stack")
    return _base(fig, height=330)


def build_growth(series: dict[str, list[tuple[int, int, bool]]]):
    """Median der Knotenzahl über n je Familie (log-Achse); „zensiert“ = mindestens (nicht gelöste Instanzen am Median): offener Punkt."""
    colors = {"unkorreliert": "#4c78a8", "schwach korreliert": "#e45756", "stark korreliert": "#54a24b", "Teilsumme": "#b279a2"}
    fig = go.Figure()
    for fam, pts in series.items():
        fig.add_trace(go.Scatter(x=[p[0] for p in pts], y=[p[1] for p in pts], mode="lines+markers", name=fam, line=dict(color=colors[fam], width=2),
                                 marker=dict(size=9, color=[("rgba(255,255,255,0)" if p[2] else colors[fam]) for p in pts], line=dict(color=colors[fam], width=2)),
                                 hovertemplate=fam + ", n = %{x}: Median %{y} Knoten<extra></extra>"))
    fig.update_xaxes(title_text="Aufträge n (k = n ÷ 4)", dtick=4)
    fig.update_yaxes(type="log", title_text="Median der Knoten (offen: mindestens)")
    return _base(fig, height=340)


def build_relax(opt: int | None, L: float | None, v_xl: int | None):
    """OPT (wahrer Wert des besten Angriffs), L (Dualisierung der Relaxation), wahrer Wert der Löser-Sperrmenge."""
    items = [("OPT: wahrer Wert des besten Angriffs", opt, C.COLOR_PACKED), ("L: Wert der Dualisierung (Relaxation)", L, C.COLOR_RULES["g3"]),
             ("v(x_L): wahrer Wert der Löser-Sperrmenge", v_xl, C.COLOR_BLOCKED)]
    items = [it for it in items if it[1] is not None]
    fig = go.Figure(go.Bar(y=[i[0] for i in items], x=[i[1] for i in items], orientation="h", marker_color=[i[2] for i in items],
                           text=[f"{i[1]:.2f}".replace(".", ",") if isinstance(i[1], float) else str(i[1]) for i in items], textposition="auto"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title_text="Erlös des Lkw (Profiteinheiten)", rangemode="tozero")
    return _base(fig, height=230, legend=False)
