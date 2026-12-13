"""Jede Zahl der README und der Verdikte, nachgerechnet aus den eingefrorenen Listen (rki_frozen.json) über dieselben Auswertungsfunktionen wie die App.

Zu jeder Absolutaussage gehört eine Gegenprobe: dieselbe Rechnung dort, wo die Aussage NICHT gilt (damit der Test nicht auch grün bliebe, wenn die Aussage für alles gälte).
Alle Aussagen gelten für diese erfundenen Instanzen (Ladevolumen 1 bis 30, Lkw fasst 40 % des Gesamtvolumens) und diese Verfahren. Keine Rechenzeit wird geprüft."""

import sys
from pathlib import Path

import pytest

import rki_constants as C
import rki_measure as M

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import rki_make_tables as T  # noqa: E402

FROZEN = M.load_frozen()
README = (ROOT / "README.md").read_text(encoding="utf-8")
STARK, UNK, SCHW, TS = "stark korreliert", "unkorreliert", "schwach korreliert", "Teilsumme"


def greedy(family, n, k, rule, tag="idx"):
    return M.greedy_stats(FROZEN["greedy"][M.cell_key(family, n, k)], rule, tag)


def share(family, n, k, rule, tag="idx"):
    return greedy(family, n, k, rule, tag)["share"]


def dual(family, n):
    return M.dual_stats(FROZEN["dual"][M.cell_key(family, n, M.k_of(n))])


def tail(family, n):
    return M.tail_stats(FROZEN["tail"][M.cell_key(family, n, M.k_of(n))])


SIZES = C.GREEDY_SIZES


# ---------------------------------------------------------------------------------------------------------------- README-Tabellen wörtlich

@pytest.mark.parametrize("name", ["tail", "greedy", "methods", "dual"])
def test_jede_tabellenzeile_der_readme_stimmt_mit_den_eingefrorenen_daten(name):
    rows = T.readme_tables(FROZEN)[name]
    assert rows, name
    missing = [r for r in rows if r not in README]
    assert not missing, missing[:3]


def test_readme_tabellenzeilen_sind_vollstaendig_und_jede_nur_einmal():
    tables = T.readme_tables(FROZEN)
    assert [len(tables[n]) for n in ("tail", "greedy", "methods", "dual")] == [len(C.TAIL_CELLS), len(C.FAMILIES) * len(SIZES), len(C.METHODS_CELLS), sum(len(v) for v in C.DUAL_SIZES.values())]
    for rows in tables.values():
        assert all(README.count(r) == 1 for r in rows)


# ---------------------------------------------------------------------------------------------------------------- Experiment 1: Regeln

def test_stark_korreliert_g1_trifft_ins_leere_in_allen_fuenf_groessen():
    assert all(share(STARK, n, k, "g1") <= 0.02 for n, k in SIZES) and max(share(STARK, n, k, "g1") for n, k in SIZES) == pytest.approx(0.011, abs=0.0006)
    assert all(share(STARK, n, k, "g1", "zuf") <= 0.02 for n, k in SIZES)
    # Gegenprobe: bei den anderen Familien trifft g1 durchaus (kleinster Wert über alle Zellen dort)
    assert min(share(f, n, k, "g1") for f in (UNK, SCHW) for n, k in SIZES) >= 0.55


def test_stark_korreliert_g2_fast_optimal_und_g3_darunter_in_allen_zellen():
    assert all(share(STARK, n, k, "g2") >= 0.96 for n, k in SIZES)
    for tag in ("idx", "zuf"):
        assert all(share(STARK, n, k, "g3", tag) < share(STARK, n, k, "g2", tag) for n, k in SIZES)       # Gegenlage: g3 liegt unter g2
    assert 0.82 <= min(share(STARK, n, k, "g3") for n, k in SIZES) and max(share(STARK, n, k, "g3") for n, k in SIZES) <= 0.91
    # Gegenprobe: unkorreliert liegt g3 über g2 (in jeder Zelle)
    assert all(share(UNK, n, k, "g3") > share(UNK, n, k, "g2") for n, k in SIZES)


def test_g3_fast_optimal_nur_mit_familie():
    assert all(share(UNK, n, k, "g3") >= 0.98 for n, k in SIZES)
    assert all(0.94 <= share(SCHW, n, k, "g3") <= 0.98 for n, k in SIZES)
    assert max(share(STARK, n, k, "g3") for n, k in SIZES) < 0.92       # Gegenprobe: nicht für alle Familien
    assert round(greedy(UNK, 20, 5, "g3")["optimal"], 2) == 0.74 and round(greedy(STARK, 20, 5, "g3")["optimal"], 2) == 0.34
    assert round(greedy(STARK, 20, 5, "g2")["optimal"], 2) == 0.91


def test_g4_stark_korreliert_zwischen_038_und_043():
    g4 = [share(STARK, n, k, "g4") for n, k in SIZES]
    assert round(min(g4), 2) == 0.38 and round(max(g4), 2) == 0.43
    assert round(min(share(UNK, n, k, "g1") for n, k in SIZES), 2) == 0.82 and round(max(share(UNK, n, k, "g1") for n, k in SIZES), 2) == 0.88


def test_g4_zufaellig_hoechstens_43_prozent_in_allen_zellen_der_drei_familien():
    assert max(share(f, n, k, "g4") for f in (UNK, SCHW, STARK) for n, k in SIZES) <= 0.43
    assert min(share(f, n, k, "g4") for f in (UNK, SCHW, STARK) for n, k in SIZES) >= 0.26


def test_teilsumme_anteil_der_instanzen_mit_schaden_je_groesse():
    damage = {(n, k): greedy(TS, n, k, "g1")["with_damage"] for n, k in SIZES}
    assert damage == {(12, 3): 28, (16, 4): 2, (20, 3): 0, (20, 5): 0, (24, 6): 1}
    assert all(greedy(f, n, k, "g1")["with_damage"] == 100 for f in (UNK, SCHW, STARK) for n, k in SIZES)      # Gegenprobe: bei den anderen Familien wirkt der Angriff immer


def test_teilsumme_wirkungslos_nur_n_20_nicht_n_12():
    for k in (3, 5):
        cell = FROZEN["greedy"][M.cell_key(TS, 20, k)]
        assert all(o == v for o, v, s in zip(cell["opt"], cell["v0"], cell["solved"]) if s) and sum(cell["solved"]) == 100
    cell12 = FROZEN["greedy"][M.cell_key(TS, 12, 3)]
    assert sum(1 for o, v in zip(cell12["opt"], cell12["v0"]) if o < v) == 28      # Gegenprobe: bei n = 12 wirkt der Angriff in 28 von 100


def test_gleichstandsbruch_verschiebt_die_schadensanteile_um_hoechstens_fuenf_hundertstel_aber_mindestens_drei():
    diffs = [abs(share(f, n, k, r) - share(f, n, k, r, "zuf")) for f in C.FAMILIES for n, k in SIZES for r in ("g1", "g2", "g3") if share(f, n, k, r) is not None]
    assert max(diffs) <= 0.05 and max(diffs) >= 0.03
    assert abs(share(TS, 12, 3, "g2") - share(TS, 12, 3, "g2", "zuf")) == pytest.approx(0.036, abs=0.0006)      # größte Verschiebung bei g2, Teilsumme n = 12


def test_nie_eine_regel_besser_als_das_optimum_und_g3_ist_nicht_exakt():
    for cell in FROZEN["greedy"].values():
        assert all(M.greedy_stats(cell, r, "idx")["below_opt"] == 0 for r in ("g1", "g2", "g3", "g4"))
    assert min(greedy(f, n, k, "g3")["optimal"] for f in (UNK, SCHW, STARK) for n, k in SIZES) < 0.5      # Gegenprobe zu „g3 exakt“


# ---------------------------------------------------------------------------------------------------------------- Experiment 2: Verfahren

def test_alle_verfahren_liefern_den_wert_der_aufzaehlung_in_allen_92_instanzen():
    cells = list(FROZEN["methods"].values())
    stats = [M.methods_stats(c) for c in cells]
    assert sum(s["N"] for s in stats) == 92 and sum(s["dev_rows"] + s["dev_bb"] for s in stats) == 0 and sum(s["rows_unsolved"] for s in stats) == 0


def test_zeilenerzeugung_in_sekunden_mindestens_zweihundertfach_langsamer_als_die_verzweigung():
    ratios = [M.methods_stats(c)["sec_ratio"] for c in FROZEN["methods"].values()]
    assert round(min(ratios)) == 253 and round(max(ratios)) == 4880       # Verhältnis der Mediane in Sekunden (Rechner der Messung): kein Test an einer Laufzeit
    assert min(ratios) < max(ratios)


def test_runden_nicht_ueber_knoten_in_fuenf_von_sechs_zellen():
    le = [(M.methods_stats(c)["rounds_median"] <= M.methods_stats(c)["nodes_median"]) for c in FROZEN["methods"].values()]
    assert sum(le) == 5      # nur unkorreliert n = 20 (6 Instanzen) hat mehr Runden (60,5) als Knoten (54): Gegenprobe zur Aussage „Runden weniger als Knoten“
    s = M.methods_stats(FROZEN["methods"][M.cell_key(UNK, 20)])
    assert (s["rounds_median"], s["nodes_median"]) == (60.5, 54)


def test_aufzaehlung_dp_ist_genau_c_n_k():
    for c in FROZEN["methods"].values():
        assert c["dp_enum"] == __import__("math").comb(c["n"], c["k"])


# ---------------------------------------------------------------------------------------------------------------- Experiment 4: Dualisierung

def test_l_liegt_nie_unter_opt_in_900_instanzen_und_der_loeser_beweist_jeden_lauf():
    stats = [M.dual_stats(c) for c in FROZEN["dual"].values()]
    assert sum(s["N"] for s in stats) == 900 and sum(s["L_below_opt"] for s in stats) == 0 and sum(s["failed"] for s in stats) == 0


def test_l_ueber_opt_in_fast_allen_instanzen_ausser_teilsumme():
    non_ts = [dual(f, n)["L_above"] for f in (UNK, SCHW, STARK) for n in C.DUAL_SIZES[f]]
    assert min(non_ts) >= 0.98 and len(non_ts) == 14
    ts = [dual(TS, n)["L_above"] for n in C.DUAL_SIZES[TS]]
    assert ts == [0.42, 0.02, 0.02, 0.0]       # Gegenprobe: Teilsumme hat (fast) keine Lücke


def test_loeser_sperrmenge_schlechter_in_spanne_je_zelle_nicht_einzelzelle():
    worse = {f: [dual(f, n)["plan_worse"] for n in C.DUAL_SIZES[f]] for f in C.FAMILIES}
    non_ts = [x for f in (UNK, SCHW, STARK) for x in worse[f]]
    assert round(min(non_ts), 2) == 0.04 and round(max(non_ts), 2) == 0.42 and len(non_ts) == 14
    assert worse[TS] == [0.42, 0.02, 0.02, 0.0]
    assert [round(x, 2) for x in worse[SCHW]] == [0.40, 0.42, 0.36, 0.32, 0.28]      # die Zelle n = 12 ist hier nicht die auffälligste


def test_mittlere_luecke_in_erloeseinheiten_zwischen_1_7_und_5_5_ausser_teilsumme():
    gaps = [dual(f, n)["gap_mean"] for f in (UNK, SCHW, STARK) for n in C.DUAL_SIZES[f]]
    pcts = [dual(f, n)["gap_pct_mean"] for f in (UNK, SCHW, STARK) for n in C.DUAL_SIZES[f]]
    assert round(min(gaps), 1) == 1.7 and round(max(gaps), 1) == 5.5 and round(min(pcts), 2) == 1.00 and round(max(pcts), 2) == 5.17
    assert max(dual(TS, n)["gap_mean"] for n in C.DUAL_SIZES[TS]) < 0.6      # Gegenprobe: bei Teilsumme ist die Lücke klein


def test_luecke_in_prozent_von_opt_sinkt_mit_n_in_den_drei_familien():
    for f in (UNK, SCHW, STARK):
        gaps = [dual(f, n)["gap_pct_mean"] for n in C.DUAL_SIZES[f]]
        assert gaps[0] > gaps[-1]
    assert round(dual(UNK, 12)["gap_pct_mean"], 2) == 5.17 and round(dual(UNK, 28)["gap_pct_mean"], 2) == 1.59 and round(dual(UNK, 12)["gap_mean"], 2) == 3.77


def test_milp_der_relaxation_trifft_den_dantzig_wert_der_aufzaehlung_in_400_von_400():
    cells = [dual(f, n) for f in C.FAMILIES for n in C.DUAL_SIZES[f] if n <= C.DUAL_ENUM_N_MAX]
    assert len(cells) == 8 and sum(s["enum_match"] for s in cells) == 400 and sum(s["enum_N"] for s in cells) == 400


def test_big_m_100_aendert_nie_und_0_4_in_244_von_400():
    cells = [dual(f, n) for f in C.FAMILIES for n in C.DUAL_SIZES[f] if n <= C.DUAL_ENUM_N_MAX]
    assert sum(s["m100_changes"] for s in cells) == 0
    assert sum(s["m04_changes"] for s in cells) == 244
    assert sum(dual(TS, n)["m04_changes"] for n in (12, 16)) == 0 and dual(UNK, 12)["m04_changes"] == 50      # Gegenprobe: bei Teilsumme schneidet 0,4 nichts ab


def test_gleichstaende_der_relaxation_teilsumme_in_allen_instanzen():
    assert dual(TS, 12)["ties"] == 50 and dual(TS, 16)["ties"] == 50      # alle Instanzen: mehrere Mengen mit demselben L (je Zelle 50 Instanzen: README „in allen 50 Instanzen je Zelle“)
    assert "in allen 50 Instanzen je Zelle (n = 12 und n = 16)" in README
    assert [dual(f, n)["ties"] for f in (UNK, SCHW, STARK) for n in (12, 16)] == [1, 1, 2, 6, 9, 7]
    assert dual(TS, 12)["tie_spread"] == 21 and dual(TS, 16)["tie_spread"] == 1      # wahre Werte der gleich guten Relaxationsmengen weichen auseinander


def test_readme_nennt_vier_verfahren_nicht_als_gleichwertig_exakt():
    """Die Methodik-Einleitung trennt die drei exakten Verfahren von der Dualisierung (L ≥ OPT, in 14 Zellen ohne Teilsumme L > OPT in mindestens 98 % der Instanzen)."""
    assert "Die drei exakten Verfahren (1 bis 3) liefern auf allen Instanzen" in README and "Die Dualisierung (4) rechnet nur die Relaxation und liefert L ≥ OPT." in README
    assert "Die vier Verfahren liefern" not in README
    zellen = [dual(f, n) for f in (UNK, SCHW, STARK) for n in C.DUAL_SIZES[f]]
    assert len(zellen) == 14 and min(s["L_above"] for s in zellen) >= 0.98


def test_teilsumme_n_24_keine_luecke():
    s = dual(TS, 24)
    assert (s["L_above"], s["plan_worse"], s["gap_max"]) == (0.0, 0.0, 0.0)


# ---------------------------------------------------------------------------------------------------------------- Experiment 3: Aufwand je Erlösfamilie

def test_median_bei_n_24_je_familie_und_verhaeltnis():
    med = {f: tail(f, 24)["median"] for f in C.FAMILIES}
    assert med == {UNK: 191, SCHW: 2134, STARK: 15914, TS: 7030}
    assert round(med[STARK] / med[UNK]) == 83 and round(med[SCHW] / med[UNK]) == 11 and round(med[TS] / med[UNK]) == 37
    assert [tail(f, 24)["N"] for f in C.FAMILIES] == [100, 100, 50, 50]


def test_n_40_ist_nur_mit_familie_schnell():
    unk, schw = tail(UNK, 40), tail(SCHW, 40)
    assert (unk["median"], unk["p99"], unk["max"], unk["unsolved"], unk["N"]) == (4825, 25910, 34499, 0, 100)
    assert (schw["unsolved"], schw["N"], schw["median"], schw["median_censored"], schw["p90_censored"]) == (15, 30, 285053, False, True)
    assert schw["median"] / unk["median"] > 50          # Gegenprobe zur Schlagzeile: gleiches n, gleiche Verzweigung, mehr als das Fünfzigfache
    assert tail(SCHW, 36)["unsolved"] == 0 and tail(SCHW, 36)["N"] == 40 and tail(SCHW, 36)["median"] == 85134


def test_n_40_zensurgrenze_zweitgroesster_wert_und_wilson_intervall():
    """README: 99-%-Wert 25 910 ist bei 100 Instanzen der zweitgrößte Wert; 285 053 ist der 15. von 30 Werten (der letzte gelöste); 15 von 30 ungelöst: 50 %, Wilson-Intervall 33 bis 67 %."""
    unk = sorted(FROZEN["tail"][M.cell_key(UNK, 40, M.k_of(40))]["nodes"])
    assert len(unk) == 100 and unk[-2] == 25910
    cell = FROZEN["tail"][M.cell_key(SCHW, 40, M.k_of(40))]
    gelost = sorted(x for x, s in zip(cell["nodes"], cell["solved"]) if s)
    assert len(cell["nodes"]) == 30 and len(gelost) == 15 and gelost[-1] == 285053
    n, x, z = 30, 15, 1.96
    p = x / n
    mitte = (p + z * z / (2 * n)) / (1 + z * z / n)
    halb = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    assert round(mitte - halb, 2) == 0.33 and round(mitte + halb, 2) == 0.67
    assert "(50 %, Unsicherheit 33 bis 67 %)" in README and "Median mindestens 285 053" in README


def test_wachstum_k_waechst_mit_n_und_die_letzten_mediane_haben_weniger_instanzen():
    assert [M.k_of(n) for n in (24, 28, 32, 36, 40)] == [6, 7, 8, 9, 10]
    assert [tail(SCHW, n)["N"] for n in (24, 28, 32, 36, 40)] == [100, 100, 100, 40, 30]
    assert "bei gleichzeitig wachsendem k = n ÷ 4" in README


def test_wachstum_schwach_korreliert_faktor_3_bis_4_je_vier_auftraege():
    meds = [tail(SCHW, n)["median"] for n in (24, 28, 32, 36, 40)]
    ratios = [b / a for a, b in zip(meds, meds[1:])]
    assert [round(r, 1) for r in ratios] == [2.8, 4.2, 3.5, 3.3] and 2.7 <= min(ratios) and max(ratios) <= 4.3
    # Gegenprobe: unkorreliert wächst langsamer je vier Aufträge (kleiner als schwach korreliert in jeder Stufe)
    unk = [tail(UNK, n)["median"] for n in (24, 28, 32, 36, 40)]
    assert all(u2 / u1 < s2 / s1 for (u1, u2), (s1, s2) in zip(zip(unk, unk[1:]), zip(meds, meds[1:])))


def test_anteil_ueber_dem_live_budget_20000():
    over = {(f, n): round(tail(f, n)["over_live"], 2) for f, n, _ in C.TAIL_CELLS}
    assert over[(UNK, 40)] == 0.04 and over[(SCHW, 28)] == 0.06 and over[(SCHW, 32)] == 0.67 and over[(STARK, 24)] == 0.18 and over[(TS, 24)] == 0.0
    assert tail(SCHW, 36)["over_live"] == 39 / 40 and over[(SCHW, 40)] == 1.0
    assert all(v == 0.0 for (f, n), v in over.items() if f == UNK and n <= 36)      # Gegenprobe: in diesen unkorrelierten Zellen bricht das Live-Budget nie ab


def test_live_grenze_n_16_liegt_unter_dem_live_budget_in_allen_familien():
    """Live nur n ≤ 16: die Zellen n = 16 der Tabellen (stark, Teilsumme) bleiben weit unter 20 000 Knoten; n = 24 stark nicht."""
    assert tail(STARK, 16)["max"] < C.LIVE_BUDGET and tail(TS, 16)["max"] < C.LIVE_BUDGET and tail(STARK, 24)["over_live"] > 0
    assert (tail(STARK, 16)["median"], tail(TS, 16)["median"]) == (651, 322)


def test_alle_verzweigungswerte_sind_in_geloesten_zellen_nie_ueber_dem_wert_ohne_angriff():
    for cell in FROZEN["tail"].values():
        assert all(o <= v for o, v, s in zip(cell["opt"], cell["v0"], cell["solved"]) if s)
