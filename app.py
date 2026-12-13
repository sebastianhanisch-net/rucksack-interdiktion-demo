"""Rucksack-Interdiktion – wenn die untere Ebene ganzzahlig ist - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein Wettbewerber oder eine Störung (der Führer) sperrt vorab höchstens k Frachtaufträge, der Lkw (der Folger) packt den Rest exakt per dynamischer
Programmierung. Gezeigt: der beste Angriff, drei exakte Verfahren in getrennten Zähleinheiten, Angriffsregeln, der Aufwand je Erlösfamilie und die
Dualisierung, die mit dem kompakten LP-Dual nur für die Relaxation des Folgers geht. Alle Daten sind erfunden.

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import rki_constants as C
import rki_evaluation as E
import rki_measure as M
import rki_presets as P
import rki_visualization as V
from rki_layout import dunkles_design, kopf_css
from rki_scenario import auftrag_name, build_instance

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Rucksack-Interdiktion – Sebastian Hanisch", layout="wide")


@st.cache_resource(show_spinner=False)
def _frozen():
    """Eingefrorene Messtabellen (rki_frozen.json), nur lesen."""
    return M.load_frozen()


@st.cache_data(show_spinner="Rechnet die Instanz: Aufzählung, Verzweigung, Regeln (lokal meist unter 2 s, in der Cloud nicht gemessen) …")
def _analysis(settings):
    return E.analyse(settings)


@st.cache_data(show_spinner="Rechnet 20 neue Instanzen mit exakter Verzweigung und vier Regeln (lokal meist unter 1 s, in der Cloud nicht gemessen) …")
def _live_rules(family, n, k):
    return E.live_rules(family, n, k)


@st.cache_data(show_spinner="Rechnet Aufzählung, Verzweigung und Zeilenerzeugung (lokal bis etwa 2 s, in der Cloud nicht gemessen) …")
def _live_methods(inst, k):
    return E.live_methods(inst, k)


@st.cache_data(show_spinner="Löst das MILP der Dualisierung und zählt alle Sperrmengen auf (lokal meist unter 1 s, in der Cloud nicht gemessen) …")
def _live_relax(inst, k, factor):
    return E.live_relax(inst, k, factor)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in rki_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Rucksack-Interdiktion – wenn die untere Ebene ganzzahlig ist")
st.markdown(
    """
Ein Lkw hat Ladevolumen und wählt aus Frachtaufträgen die beste Ladung (ein **Rucksackproblem**, der **Folger**). Ein Wettbewerber oder eine Störung (der **Führer**) sperrt
vorab **höchstens k Aufträge** und will den besten Erlös des Lkw klein machen: der Worst Case für den Lkw. Weil der Lkw nach der Sperrung neu packt, ist der Angriff selbst
ein Optimierungsproblem mit einer Optimierung darin (ein **Bilevel-Problem**). Bei einem stetigen Folger macht die LP-Dualität daraus eine einzige Ebene; hier ist der Folger
**ganzzahlig**, und das kompakte LP-Dual (polynomielle Größe) gilt nur für seine **Relaxation**. Eine exakte Dualisierung über das DP-Netz hat pseudopolynomielle Größe und ist hier nicht gebaut. Alle Daten sind **erfunden**; das Anwendungsbeispiel aus der Logistik ist keine Beratung.

Weiter unten: die Hauptansicht **So wirkt ein Angriff auf die Ladung** und vier Experimente (**🔬**) mit Verdikt, der Abschnitt **🚧 Wo die Annahmen enden** und der Expander
**📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert Rucksack-Interdiktion", expanded=True):
    st.markdown(
        f"""
1. **Der Folger packt exakt.** Aus den freien Aufträgen (Ladevolumen w, Erlös p) wählt der Lkw die Ladung mit dem größten Erlös, die ins Ladevolumen passt
   (dynamische Programmierung, ein DP je Rechnung).
2. **Der Führer sperrt vorab.** Er nimmt höchstens k Aufträge weg. Sein Ziel ist der kleinste Wert v(X), den der Lkw danach noch erreicht. Wegnehmen lässt den Wert nie steigen,
   deshalb ist „höchstens k“ dasselbe wie „genau k“. Der Wert ist für optimistische und pessimistische Annahme gleich (Nullsumme); mehrdeutig ist nur die Sperrmenge.
3. **Die Aufzählung rechnet je Sperrmenge einen DP, das sind C(n, k); die Verzweigung spart davon viele, die Aufgabe bleibt nach der Literatur im Worst Case Σ₂ᵖ-schwer.** Die **Aufzählung** rechnet alle C(n, k) Mengen (Wahrheit für kleine Instanzen). Die **Verzweigung**
   (Branch-and-Bound) sperrt nur Aufträge der aktuellen besten Ladung und bricht mit einer Schranke ab. Die **Zeilenerzeugung** (Row Generation) löst ein Master-MILP und
   ergänzt je Runde eine Ladung als Ungleichung. Die **Dualisierung** ersetzt den Folger durch sein kompaktes LP-Dual, rechnet damit aber nur dessen Relaxation.
4. **Drei Einheiten, nie addiert:** DP der Aufzählung (genau C(n, k)), Knoten der Verzweigung (je ein DP) und Runden der Zeilenerzeugung (je ein MILP, ein DP, eine Zeile).
   Sekunden sind nur eine Verteilung auf dem Rechner der Messung.
5. **Grenzen der App:** Live rechnet sie nur, was lokal in etwa 2 Sekunden fertig ist (Verzweigung höchstens {E.zahl(C.LIVE_BUDGET)} Knoten, „nicht gelöst“ ist kein Ergebnis);
   alles Größere steht eingefroren in `rki_frozen.json` (Erzeuger `tools/rki_make_tables.py`, Prüfung `--check`).
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

P.load_permalink_settings()
P.init_session_state_defaults()

with st.sidebar:
    P.sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Instanz**")
    quelle = st.selectbox("Instanz", C.QUELLEN, format_func=C.QUELLE_LABELS.get, key="quelle_select",
                          help="Zufallsinstanz oder eine der beiden festen Lehrinstanzen (Handbeispiel von Hand nachrechenbar, vier gleiche Aufträge für den Gleichstand).")
    fixed_n = P.fixed_instance_n(quelle)
    if fixed_n is not None:
        st.session_state["n_slider"] = fixed_n   # der gesperrte n-Regler zeigt die Größe der festen Instanz
    zufall = quelle == C.QUELLE_ZUFALL
    family = st.selectbox("Erlösfamilie", C.FAMILIES, key="family_select", disabled=not zufall,
                          help="Wie der Erlös p vom Ladevolumen w abhängt: unkorreliert (p zufällig), schwach korreliert (p = w ± 5), stark korreliert (p = w + 10), Teilsumme (p = w). Gilt nur für Zufallsinstanzen.")
    n = st.slider("Aufträge n", *P.bounds("n_slider"), key="n_slider", disabled=not zufall, help="Zahl der Frachtaufträge der Zufallsinstanz (Ladevolumen 1 bis 30).")
    seed = st.number_input("Zufalls-Seed der Instanz", *P.bounds("seed_input"), key="seed_input", step=1, disabled=not zufall)
    st.button("🎲 Neue Instanz generieren", width="stretch", on_click=P.randomize_seed, disabled=not zufall)
    st.markdown("**Angriff**")
    k = st.slider("Höchstens k gesperrte Aufträge", *P.bounds("k_slider"), key="k_slider", help="Wie viele Aufträge der Führer vorab sperren darf. k ab n heißt: alle Aufträge fallen weg (Wert 0).")
    ties = st.radio("Gleichstände der Regeln brechen", C.TIE_MODES, format_func=C.TIE_LABELS.get, key="ties_radio",
                    help="Bei gleichem Erlös oder gleichem Wert entscheidet die Reihenfolge: nach Index oder eine Zufallsordnung aus dem Zufalls-Seed. Das verschiebt die Regeln g1 bis g3 (Experiment 1).")

P.sync_query_params({"quelle_select": quelle, "family_select": family, "n_slider": int(n), "k_slider": int(k), "seed_input": int(seed), "ties_radio": ties})

settings = E.Settings(quelle, family, int(n), int(k), int(seed), ties)
inst = build_instance(quelle, family, int(n), int(seed))
a = _analysis(settings)
frozen = _frozen()

# --- Hauptansicht -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 So wirkt ein Angriff auf die Ladung")
st.caption(f"Instanz: {inst.family}, {inst.n} Aufträge, Lkw fasst {inst.cap}" + (f" (⌊0,4 · Σw⌋ = ⌊0,4 · {sum(inst.w)}⌋)" if quelle == C.QUELLE_ZUFALL else "") + f"; höchstens {a.k} gesperrt.")
m1, m2, m3 = st.columns(3)
m1.metric("Erlös des Lkw ohne Angriff", a.v0, delta=f"Ladung {E.names(a.packing0)}", delta_color="off")
m2.metric("Erlös nach dem besten Angriff", a.opt if a.solved else "nicht gelöst",
          delta=(("±0" if a.opt == a.v0 else f"{a.opt - a.v0:+d}") + " gegen ohne Angriff") if a.solved else None, delta_color="off")
m3.metric("Beste Sperrmenge", E.names(a.best_sets[0]) if a.best_sets else "–",
          delta=(f"{len(a.best_sets)} gleich gute" if a.best_sets_complete and len(a.best_sets) > 1 else "eindeutig" if a.best_sets_complete and a.best_sets else None), delta_color="off")
st.plotly_chart(V.build_instance(inst, a.packing0, a.best_sets[0] if a.best_sets else (), a.packing_after), width="stretch", key="main_chart")
st.caption("Balkenhöhe = Erlös, darunter das Ladevolumen. Grün: in der Ladung, rot: gesperrt, grau: nicht geladen. Unten zeigt die beste Ladung der übrigen Aufträge.")
kind, text = E.verdict_attack(a)
getattr(st, kind)(text)

st.markdown("**Eigene Sperrmenge ausprobieren**")
own_blocked = st.multiselect(f"Aufträge sperren (höchstens {a.k})", list(range(inst.n)), format_func=auftrag_name, max_selections=a.k,
                             key=f"eigen_{quelle}_{family}_{inst.n}_{seed}_{a.k}", help="Leer heißt: kein Angriff.")
own = E.own_attack(inst, own_blocked)
kind, text = E.verdict_own(a, own)
getattr(st, kind)(text)

st.dataframe(
    [{"Auftrag": auftrag_name(i), "Ladevolumen": inst.w[i], "Erlös": inst.p[i], "Erlös je Volumen": inst.p[i] / inst.w[i],
      "Ohne Angriff": "geladen" if i in a.packing0 else "–",
      "Nach dem besten Angriff": ("gesperrt" if i in a.best_sets[0] else "geladen" if i in a.packing_after else "–") if a.best_sets else "–",
      "Nach Ihrer Sperrmenge": "gesperrt" if i in own.blocked else "geladen" if i in own.packing else "–"} for i in range(inst.n)],
    hide_index=True, width="stretch", column_config={"Erlös je Volumen": st.column_config.NumberColumn(format="%.2f")},
)

st.markdown("**Angriffsregeln auf dieser Instanz**")
rule_names = {"g1": "g1 größter Erlös (ignoriert die Reaktion)", "g2": "g2 größter Erlös je Volumen (ignoriert die Reaktion)",
              "g3": "g3 schrittweise, rechnet die Reaktion einen Schritt voraus", "g4": "g4 zufällig (Mittel über 20 Ziehungen)"}
st.dataframe(
    [{"Regel": rule_names[r], "Sperrmenge": E.names(res.blocked) if r != "g4" else "–", "Wert nach der Regel": res.value,
      "Wert ÷ OPT": res.ratio, "Schadensanteil": res.share} for r, res in a.rules.items()],
    hide_index=True, width="stretch",
    column_config={"Wert nach der Regel": st.column_config.NumberColumn(format="%.2f"), "Wert ÷ OPT": st.column_config.NumberColumn(format="%.3f"),
                   "Schadensanteil": st.column_config.NumberColumn(format="%.2f")},
)
st.plotly_chart(V.build_rules({r: res.share for r, res in a.rules.items()}), width="stretch", key="rules_chart")
kind, text = E.verdict_rules(a)
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 1 -----------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Was kostet es, die Reaktion zu ignorieren?")
st.caption("Vier Regeln gegen den besten Angriff, je Erlösfamilie. Schadensanteil = (Wert ohne Angriff − Wert nach Regel) ÷ (Wert ohne Angriff − Wert des besten Angriffs), "
           "Mittel über die Instanzen, in denen der beste Angriff überhaupt etwas senkt. g1 und g2 rechnen die Reaktion des Lkw nicht ein, g3 einen Schritt weit, g4 würfelt.")
c1, c2 = st.columns(2)
e1_family = c1.selectbox("Erlösfamilie", C.FAMILIES, index=C.FAMILIES.index("stark korreliert"), key="e1_family")
e1_size = c2.selectbox("Größe", C.GREEDY_SIZES, index=C.GREEDY_SIZES.index((16, 4)), format_func=lambda s: f"n = {s[0]}, k = {s[1]}", key="e1_size")
cell1 = frozen["greedy"].get(M.cell_key(e1_family, e1_size[0], e1_size[1]))
if cell1 is not None:
    kind, text = E.verdict_rules_cell(cell1, ties, "eingefroren")
    getattr(st, kind)(text)
    st.plotly_chart(V.build_rules({r: s["share"] for r, s in E.rule_stats(cell1, ties).items()}), width="stretch", key="e1_chart")
    st.dataframe(
        [{"Familie": f, **{r.upper(): E.rule_stats(frozen["greedy"][M.cell_key(f, e1_size[0], e1_size[1])], ties)[r]["share"] for r in ("g1", "g2", "g3", "g4")},
          "Instanzen mit Schaden": E.rule_stats(frozen["greedy"][M.cell_key(f, e1_size[0], e1_size[1])], ties)["g1"]["with_damage"]} for f in C.FAMILIES],
        hide_index=True, width="stretch", column_config={r.upper(): st.column_config.NumberColumn(format="%.2f") for r in ("g1", "g2", "g3", "g4")},
    )
    st.caption(f"Alle vier Familien bei n = {e1_size[0]}, k = {e1_size[1]} (je {cell1['count']} Instanzen, Gleichstand: {C.TIE_LABELS[ties].split(' (')[0]}). Leer heißt: kein Angriff senkt den Wert.")
if e1_size[0] <= C.E1_N_MAX:
    live1 = _live_rules(e1_family, e1_size[0], e1_size[1])
    kind, text = E.verdict_rules_cell(live1, ties, f"live, neue Instanzen mit Zufalls-Seeds {C.LIVE_SEED_BASE} bis {C.LIVE_SEED_BASE + live1['count'] - 1}")
    getattr(st, kind)(text)
else:
    st.caption(f"Live nur bis n = {C.E1_N_MAX} (der exakte Gegner braucht sonst zu viele Knoten); diese Größe steht nur in der eingefrorenen Tabelle.")

st.markdown("---")

# --- Experiment 2 -----------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Drei exakte Verfahren, drei Einheiten")
st.caption("Dieselbe Instanz der Seitenleiste, dreimal exakt gelöst. Die Zahlen zählen Verschiedenes und werden nicht addiert: DP der Aufzählung, Knoten der Verzweigung (je ein DP), "
           f"Runden der Zeilenerzeugung (je ein MILP). Die Zeilenerzeugung rechnet live nur bis n = {C.E2_ROWS_N_MAX}, die Aufzählung nur bis C(n, k) = {E.zahl(C.ENUM_LIMIT)}.")
m = _live_methods(inst, a.k)
kind, text = E.verdict_methods(m)
getattr(st, kind)(text)
st.plotly_chart(V.build_counts([("Aufzählung", m.dp_calls, "DP"), ("Verzweigung", m.bb_nodes, "Knoten"), ("Zeilenerzeugung", m.rows.rounds if m.rows and m.rows.solved else None, "Runden")]),
                width="stretch", key="e2_chart")
if m.rows is not None:
    st.caption(f"Zeilenerzeugung: {m.rows.status}; {E.de(m.rows.seconds)} s auf diesem Rechner (nur eine Verteilung, nie ein Messwert für die Cloud).")
st.markdown("**Eingefroren: sechs Zellen mit zusammen mehr als 90 Instanzen**")
method_cells = [frozen["methods"][M.cell_key(f, n_, M.k_of(n_))] for f, n_, _ in C.METHODS_CELLS]
method_stats = [M.methods_stats(c) for c in method_cells]
st.dataframe(
    [{"Familie": c["family"], "n": c["n"], "k": c["k"], "Instanzen": s["N"], "DP der Aufzählung": s["dp_enum"], "Runden Median (Max)": f"{E.gnum(s['rounds_median'])} ({s['rounds_max']})",
      "Knoten Median (Max)": f"{E.gnum(s['nodes_median'])} ({s['nodes_max']})", "nicht gelöst (Zeilenerz.)": s["rows_unsolved"],
      "Abweichungen vom Aufzählungswert": s["dev_rows"] + s["dev_bb"], "Sekunden Zeilenerz. Median [Max]": f"{s['rows_sec_median']:.2f} [{s['rows_sec_max']:.1f}]",
      "Sekunden Verzweigung Median": f"{s['bb_sec_median']:.4f}", "Verhältnis der Sekunden-Mediane": round(s["sec_ratio"])} for c, s in zip(method_cells, method_stats)],
    hide_index=True, width="stretch")
kind, text = E.verdict_methods_cells(method_stats)
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 3 -----------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Falle „n = 40 ist schnell“")
st.caption("Die Knotenzahl der Verzweigung hängt an der Erlösfamilie, nicht nur an n. Eingefroren: je Zelle 30 bis 100 Instanzen, k = n ÷ 4, Abbruch nach "
           f"{E.zahl(C.TAIL_BUDGET)} Knoten (nicht gelöste Instanzen zählen mit dem Budget als untere Schranke).")
tail_cells = frozen["tail"]
kind, text = E.verdict_tail(tail_cells[M.cell_key("unkorreliert", 40)], tail_cells[M.cell_key("schwach korreliert", 40)])
getattr(st, kind)(text)
t1, t2 = st.columns([3, 2])
cell_keys = [M.cell_key(f, n_, M.k_of(n_)) for f, n_, _ in C.TAIL_CELLS]
sel = t1.selectbox("Zelle", cell_keys, index=cell_keys.index(M.cell_key("schwach korreliert", 32)), format_func=lambda key: E.cell_label(tail_cells[key]) + f" ({tail_cells[key]['count']} Instanzen)", key="e3_cell")
budget = t2.select_slider("Knotenbudget", options=[1000, 3000, 10000, 20000, 100000, 300000], value=20000, key="e3_budget", format_func=E.zahl)
cell3 = tail_cells[sel]
s3 = M.tail_stats(cell3)
st.plotly_chart(V.build_histogram(cell3, budget), width="stretch", key="e3_hist")
over = E.tail_over_budget(cell3, budget)
ge = lambda tag: ("≥ " if s3[tag + "_censored"] else "") + E.zahl(s3[tag])  # noqa: E731
st.caption(f"{E.cell_label(cell3)}, {s3['N']} Instanzen: Median {ge('median')}, 90 % {ge('p90')}, 99 % {ge('p99')}, Maximum {ge('max')} Knoten; "
           f"**{over} von {s3['N']}** Instanzen wären bei einem Budget von {E.zahl(budget)} Knoten nicht fertig ({s3['unsolved']} nicht einmal bei {E.zahl(C.TAIL_BUDGET)}).")
growth = {}
for fam in C.FAMILIES:
    pts = []
    for f, n_, _ in C.TAIL_CELLS:
        if f == fam:
            st_ = M.tail_stats(tail_cells[M.cell_key(f, n_, M.k_of(n_))])
            pts.append((n_, st_["median"], st_["median_censored"]))
    growth[fam] = sorted(pts)
st.plotly_chart(V.build_growth(growth), width="stretch", key="e3_growth")
kind, text = E.verdict_growth(tail_cells)
getattr(st, kind)(text)
kind, text = E.verdict_family_ratio(tail_cells)
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 4 -----------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Das kompakte Dual rechnet nur die Relaxation")
st.caption("Kontrast zum stetigen Folger: Dort macht die Dualität aus zwei Ebenen eine. Hier lässt sich mit dem kompakten LP-Dual nur der Folger mit Bruchteilen dualisieren; das MILP berechnet L = den besten Angriff "
           "gegen die Relaxation, und L ≥ OPT. Big-M ist M = Faktor · p_i; der Faktor 1 ist beweisbar gültig (im Optimum ist μ_i = max(0, p_i − λ w_i) ≤ p_i).")
factor = st.select_slider("Big-M-Faktor (M_i = Faktor · p_i)", options=[0.4, 1.0, 100.0], value=1.0, key="e4_factor", format_func=lambda x: f"{x:g}".replace(".", ","),
                          help="1 ist gültig, 0,4 schneidet ab (L steigt), 100 ändert den Wert nicht.")
if inst.n <= C.E4_N_MAX:
    r = _live_relax(inst, a.k, float(factor))
    kind, text = E.verdict_relax(r, float(factor))
    getattr(st, kind)(text)
    st.plotly_chart(V.build_relax(r.opt, r.milp.value, r.v_xl), width="stretch", key="e4_chart")
    if r.enum is not None:
        st.caption(f"Aufzählung aller C({inst.n}, {a.k}) Sperrmengen mit dem Dantzig-Wert der Relaxation (exakte Brüche): kleinster Wert {r.enum.value} ≈ {float(r.enum.value):.3f}"
                   .replace(".", ",") + f", erreicht von {len(r.enum.sets)} Menge(n): {', '.join(E.names(X) for X in r.enum.sets[:6])}" + (" …" if len(r.enum.sets) > 6 else "") + ".")
else:
    st.caption(f"Live nur bis n = {C.E4_N_MAX} (MILP und Aufzählung der Dantzig-Werte); größere Instanzen stehen in der eingefrorenen Tabelle.")
e4_family = st.selectbox("Erlösfamilie der eingefrorenen Tabelle", C.FAMILIES, key="e4_family")
dual_cells = [frozen["dual"][M.cell_key(e4_family, n_, M.k_of(n_))] for n_ in C.DUAL_SIZES[e4_family]]
rows4 = []
for c in dual_cells:
    s = M.dual_stats(c)
    rows4.append({"n": c["n"], "k": c["k"], "Instanzen": s["N"], "L > OPT": s["L_above"], "Lücke L − OPT (Mittel)": s["gap_mean"], "in % von OPT (Mittel)": s["gap_pct_mean"],
                  "v(x_L) > OPT": s["plan_worse"], "Gleichstände der Relaxation": (f"{s['ties']} von {s['enum_N']}" if "ties" in s else "–")})
st.dataframe(rows4, hide_index=True, width="stretch", column_config={"L > OPT": st.column_config.NumberColumn(format="%.2f"), "v(x_L) > OPT": st.column_config.NumberColumn(format="%.2f"),
                                                                    "Lücke L − OPT (Mittel)": st.column_config.NumberColumn(format="%.2f"), "in % von OPT (Mittel)": st.column_config.NumberColumn(format="%.2f")})
kind, text = E.verdict_dual_span(dual_cells)
getattr(st, kind)(text)
for n_show in (12, 20):
    kind, text = E.verdict_dual_cell(frozen["dual"][M.cell_key(e4_family, n_show, M.k_of(n_show))])
    getattr(st, kind)(text)
st.caption("Spalten „L > OPT“ und „v(x_L) > OPT“: Anteil der Instanzen. Ein Wert unter dem wahren Wert (L < OPT) wäre ein Modellfehler und kommt in keiner Zeile vor.")

st.markdown("---")

# --- Grenzen ------------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    f"""
| Annahme | Was passiert, wenn sie verletzt ist | Wo es steht |
|---|---|---|
| **Ladevolumen ⌊0,4 · Σw⌋, Ladevolumen der Aufträge 1 bis 30** | Nur diese Einstellung ist gemessen; ein anderer Anteil oder Bereich kann die Tabellen verschieben. Der Anteil ist kein Regler. | alle Tabellen |
| **k = n ÷ 4 in den eingefrorenen Tabellen** | Andere k sind nur live (n ≤ {C.E1_N_MAX}) oder gar nicht gemessen. | Experimente 1 bis 4 |
| **Erlösfamilie ist ein Regler** | Jede Aussage über Aufwand oder Regeln gilt für die genannte Familie; „nicht gemessen“ heißt nicht „kein Fall“. | Experiment 1 und 3 |
| **Erfundene Zufallsinstanzen** | Echte Frachtaufträge haben andere Verteilungen; nichts hier ist eine Beratung. | überall |
| **Die Verzweigung ist die gemessene Verzweigung** | Knotenzahlen gelten für diese Schranke und diese Suchreihenfolge (größter Erlös zuerst, Gleichstand nach Index); ein anderes Verfahren zählt anders. Der Wert hängt nicht davon ab. | Experiment 3 |
| **Σ₂ᵖ ist Literatur, keine Messung** | Aus den Knotenzahlen lässt sich die Worst-Case-Härte weder ablesen noch widerlegen. | Experiment 3 |
| **Einfache Zeilen der Zeilenerzeugung** | Gemessen sind nur die Zeilen „eine Ladung je Runde“ bis n = 20; stärkere Zeilen (Interdiction Cuts, Fischetti u. a.) sind nicht gemessen und brauchen einen Callback, den `milp` nicht hat. | Experiment 2 |
| **Dualisierung nur der Relaxation (kompaktes LP-Dual), Erlöse ganzzahlig ≥ 1** | L ist ein Wert für das Problem mit Bruchteilen; er ist kein Wert des ganzzahligen Problems. Eine exakte Dualisierung über das DP-Netz hat pseudopolynomielle Größe und ist hier nicht gebaut. | Experiment 4 |
| **Härtung (drei Ebenen) ist nicht behandelt** | Die Literatur behandelt Härtungsspiele, darunter ein dreistufiges Interdiktions-Rucksack-Problem mit Einheitsgewichten für Härtung und Angriff, als Σ₂ᵖ- oder Σ₃ᵖ-vollständig (Boggio Tomasaz u. a., Lesestufe: Abstract; welche Aufgabe in welcher Klasse liegt, nennt der Abstract nicht). Hier gibt es dazu keine Messung. | nur Literatur |

**Bekannte Probleme und Unsicherheiten.** „Nicht gelöst (Budget erreicht)“ ist kein Ergebnis und nie ein Wert. Der Status 0 des Lösers (HiGHS über `scipy.optimize.milp`, `mip_rel_gap = 0`)
ist kein Beweis: Jeder MILP-Wert wird gegen Verzweigung und Aufzählung geprüft, und ein Löser ohne Status 0 steht als eigener Ausgang da (Zeitgrenze, numerisches Problem), nie als „unzulässig“.
Sekunden hängen vom Rechner ab und sind nur eine Verteilung; die Cloud-Zeit ist nicht gemessen. Gleichstände der Sperrmenge (mehrere gleich gute) und der
Regeln werden nach Index oder Zufallsordnung gebrochen und ausgewiesen; ein anderer Gleichstandsbruch verschiebt g3 (Experiment 1). Die App ist mit AppTest geprüft, nicht mit echtem Mausklick im Browser.
    """
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind $n$ Aufträge mit Ladevolumen $w_i$ und Erlös $p_i$, ein Lkw mit Ladevolumen $W$ und eine Zahl $k$. Gesucht ist die Sperrmenge $X$ mit höchstens $k$
Aufträgen, die den Wert $v(X)$ der besten Ladung des Lkw minimiert.

| Symbol | Bedeutung |
|---|---|
| $N = \{1,\dots,n\}$ | die Aufträge |
| $w_i,\ p_i,\ W$ | Ladevolumen, Erlös, Ladevolumen des Lkw (hier $W = \lfloor 0{,}4 \cdot \sum_i w_i \rfloor$) |
| $X \subseteq N$ | vom Führer gesperrte Aufträge, $\lvert X \rvert \le k$ |
| $y_i$ | Folger: Auftrag $i$ wird geladen |
| $v(X)$ | bester Erlös des Lkw ohne die Aufträge in $X$ |
| $\mathrm{OPT}$ | $\min_{\lvert X\rvert \le k} v(X)$, der Wert des besten Angriffs |
| $L$ | Wert der Dualisierung (Relaxation), $L \ge \mathrm{OPT}$ |

**Folger (ganzzahlig, 0/1-Rucksack):**

$$ v(X) = \max \Big\{ \sum_{i \in N} p_i\, y_i \;:\; \sum_{i \in N} w_i\, y_i \le W,\ \ y_i \in \{0,1\},\ \ y_i = 0 \ \text{für } i \in X \Big\} $$

**Führer (Angriff):**

$$ \mathrm{OPT} = \min_{X \subseteq N,\ \lvert X \rvert \le k} v(X) $$

**Wegnehmen lässt den Wert nie steigen**, deshalb ist „höchstens $k$“ dasselbe wie „genau $k$“:

$$ X \subseteq X' \ \Longrightarrow\ v(X') \le v(X) $$

**Schadensanteil einer Regel** mit Sperrmenge $X_h$, gerechnet nur, wenn der beste Angriff den Wert senkt ($v(\emptyset) > \mathrm{OPT}$):

$$ \frac{v(\emptyset) - v(X_h)}{v(\emptyset) - \mathrm{OPT}} $$

**Zeilenerzeugung (Row Generation).** Master mit den bisherigen Ladungen $P_1, \dots, P_r$ als Zeilen:

$$ \min_{x,\,z}\ z \quad \text{u. d. N.} \quad \sum_{i \in N} x_i \le k,\quad x \in \{0,1\}^n $$

$$ z + \sum_{i \in P_j} p_i\, x_i \ \ge\ \sum_{i \in P_j} p_i \qquad (j = 1,\dots,r) $$

Jede Zeile ist gültig: Der Folger kann $P_j$ ohne die gesperrten Aufträge immer laden, sein Wert ist also mindestens $\sum_{i \in P_j} p_i (1 - x_i)$. Nach dem Master löst ein DP den Folger zu $x^*$;
gilt $v(x^*) \le z^*$, ist $z^* = v(x^*) = \mathrm{OPT}$. Sonst kommt die Ladung dieses DP als neue Zeile dazu.

**Dualisierung der Relaxation.** Der Folger mit Bruchteilen $0 \le y_i \le 1 - x_i$ hat das Dual

$$ \min_{\lambda,\,\mu \ge 0}\ W\lambda + \sum_{i \in N} \mu_i\,(1 - x_i) \quad \text{u. d. N.} \quad \lambda\, w_i + \mu_i \ge p_i $$

Das Produkt $\mu_i x_i$ wird mit $s_i \ge \mu_i - M_i\, x_i$, $s_i \ge 0$ linearisiert; $M_i = p_i$ ist gültig, weil im Optimum $\mu_i = \max(0,\ p_i - \lambda w_i) \le p_i$ gilt:

$$ L = \min_{x,\,\lambda,\,\mu,\,s}\ W\lambda + \sum_{i \in N} s_i \quad \text{u. d. N.} \quad \lambda\, w_i + \mu_i \ge p_i,\ \ s_i \ge \mu_i - p_i\, x_i,\ \ \sum_{i \in N} x_i \le k,\ \ x \in \{0,1\}^n $$

L ist der beste Angriff gegen die **Relaxation** des Folgers. Weil die Relaxation dem Folger mehr erlaubt, gilt $L \ge \mathrm{OPT}$; die Gleichheit ist nicht garantiert.
Für ein $X$ ist der Wert der Relaxation der Dantzig-Wert (Auffüllen nach Erlös je Volumen, der letzte Auftrag als Bruchteil).

**Literatur** (aus der Literatur, nur Zusammenfassungen gelesen; vor Veröffentlichung am Original prüfen): S. DeNegre führt die Rucksack-Interdiktion ein (nach Zweitquellen; DeNegre und
Ralphs, Branch-and-Cut für ganzzahlige Bilevel-Programme). A. Caprara, M. Carvalho, A. Lodi, G. J. Woeginger, „A study on the computational complexity of the bilevel knapsack
problem“, SIAM J. Optim. 24(2), 2014, 823–838: drei Varianten des Bilevel-Rucksacks sind Σ₂ᵖ-vollständig; welche Variante der Interdiktion hier entspricht, ist nicht geprüft. Dieselben Autoren, „Bilevel knapsack with interdiction
constraints“, INFORMS J. Comput. 28(2), 2016: nach Zweitquellen ist die Interdiktionsvariante Σ₂ᵖ-vollständig (Lesestufe: Zweitquelle, am Original zu prüfen).
Jeroslow 1985: das binäre Bilevel-Programm ist Σ₂ᵖ-vollständig (Lesestufe: über eine Zweitquelle). M. Fischetti, I. Ljubić, M. Monaci, M. Sinnl, „Interdiction games and monotonicity,
with application to knapsack problems“, INFORMS J. Comput. 31(2), 2019: exakter Branch-and-Cut mit Interdiction Cuts (nicht nachgebaut, braucht einen Callback).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
