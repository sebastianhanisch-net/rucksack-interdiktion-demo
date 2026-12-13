"""Eingefrorene Tabellen (rki_frozen.json): vollständig, in sich stimmig, und der Erzeuger rechnet kleine Zellen bitgleich neu (Ganzzahlen, keine Sekunden).

Der volle Vergleich läuft per `python tools/rki_make_tables.py check` (vier Instanzen je Zelle bis n = 20); hier ein kleiner Ausschnitt, damit jede Suite die
Datei gegen den Code prüft."""

import sys
from pathlib import Path

import pytest

import rki_algorithm as A
import rki_constants as C
import rki_measure as M
from rki_scenario import make_instance

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import rki_make_tables as T  # noqa: E402

FROZEN = M.load_frozen()


def test_alle_zellen_der_raster_sind_da_mit_der_richtigen_zahl_instanzen():
    for table in ("tail", "greedy", "methods", "dual"):
        for family, n, k, count in T.cells_of(table):
            cell = FROZEN[table][M.cell_key(family, n, k)]
            assert (cell["family"], cell["n"], cell["k"], cell["count"]) == (family, n, k, count)
            assert all(len(v) in (0, count) for v in cell.values() if isinstance(v, list))      # leer nur die Aufzählungsspalten der dual-Zellen mit n > 16


def test_keine_zelle_ist_zu_viel_in_der_datei():
    for table in ("tail", "greedy", "methods", "dual"):
        assert set(FROZEN[table]) == {M.cell_key(f, n, k) for f, n, k, _ in T.cells_of(table)}


def test_k_ist_n_durch_vier_gerundet_in_allen_rastern_ausser_greedy():
    assert [M.k_of(n) for n in (12, 16, 20, 24, 28, 32, 36, 40)] == [3, 4, 5, 6, 7, 8, 9, 10]
    for table in ("tail", "methods", "dual"):
        assert all(k == M.k_of(n) for _, n, k, _ in T.cells_of(table))


def test_tail_listen_sind_in_sich_stimmig():
    for cell in FROZEN["tail"].values():
        for v0, opt, nodes, solved in zip(cell["v0"], cell["opt"], cell["nodes"], cell["solved"]):
            assert solved in (0, 1) and (solved == 1) == (opt >= 0) and 1 <= nodes <= cell["budget"]
            assert (opt <= v0) if solved else nodes == cell["budget"]


def test_greedy_regeln_nie_besser_als_das_optimum_in_der_datei():
    for cell in FROZEN["greedy"].values():
        for col in M.RULE_COLUMNS:
            assert all(g >= o - 1e-9 for g, o, s in zip(cell[col], cell["opt"], cell["solved"]) if s), (cell["family"], cell["n"], col)
        for v0, o, s in zip(cell["v0"], cell["opt"], cell["solved"]):
            assert (not s) or o <= v0


def test_methods_verfahren_stimmen_in_der_datei_ueberein():
    for cell in FROZEN["methods"].values():
        s = M.methods_stats(cell)
        assert s["dev_rows"] == 0 and s["dev_bb"] == 0 and s["rows_unsolved"] == 0


def test_dual_nie_unter_dem_optimum_und_ohne_unbewiesene_laeufe():
    for cell in FROZEN["dual"].values():
        s = M.dual_stats(cell)
        assert s["L_below_opt"] == 0 and s["failed"] == 0, (cell["family"], cell["n"])
        if "enum_match" in s:
            assert s["enum_match"] == s["enum_N"]      # das MILP trifft in jeder Instanz den Dantzig-Wert der Aufzählung


@pytest.mark.parametrize("table", ["tail", "greedy", "methods", "dual"])
def test_erste_instanzen_kleiner_zellen_werden_bitgleich_neu_gerechnet(table):
    """Die kleinste Zelle je Tabelle, zwei Instanzen: alle Listen aus Ganzzahlen müssen mit der Datei übereinstimmen (Sekunden und Gleitkomma nicht)."""
    family, n, k, count = sorted(T.cells_of(table), key=lambda c: (c[1], C.FAMILIES.index(c[0])))[0]
    fresh = T.compute(table, family, n, k, 2)
    frozen = FROZEN[table][M.cell_key(family, n, k)]
    for col, vals in fresh.items():
        if not isinstance(vals, list) or col.endswith("sec") or (vals and isinstance(vals[0], float)):
            continue
        if col == "rows_rounds":      # HiGHS wählt bei Gleichständen im Master versionsabhängig: nur ein Band
            assert all(0.5 * a - 2 <= b <= 2 * a + 2 for a, b in zip(frozen[col][:2], vals)), (table, col, frozen[col][:2], vals)
            continue
        if col == "v_xL":             # die Sperrmenge des Lösers unter mehreren gleich guten Mengen ist Sache des Lösers
            continue
        assert frozen[col][:2] == vals, (table, col)


def test_erste_instanz_einer_mittleren_tail_zelle_stimmt_mit_der_datei():
    cell = FROZEN["tail"][M.cell_key("unkorreliert", 24)]
    inst = make_instance(24, "unkorreliert", C.SEED_BASE["tail"])
    r = A.branch_attack(inst.w, inst.p, inst.cap, 6, C.TAIL_BUDGET)
    assert (r.value, r.nodes, int(r.solved)) == (cell["opt"][0], cell["nodes"][0], cell["solved"][0])
