"""Messzellen und Kennzahlen der eingefrorenen Tabellen (rki_frozen.json). Erzeuger: tools/rki_make_tables.py, Prüfung: `--check`.

Die Zellenfunktionen rechnen Instanz für Instanz (Zufalls-Seed = Basis + Instanznummer, Basen in rki_constants.SEED_BASE) und geben nur Ganzzahlen und
Sekunden zurück; die Kennzahlen (Median, Schadensanteil usw.) werden immer aus diesen Listen berechnet, nie getrennt gespeichert. Knoten, Runden, DP und
Werte sind ganzzahlig und plattformunabhängig; Sekunden sind nur eine Verteilung auf dem Rechner der Messung."""

import json
import math
import time
from fractions import Fraction
from pathlib import Path

import rki_algorithm as A
import rki_constants as C
from rki_scenario import make_instance

FROZEN_PATH = Path(__file__).resolve().parent / "rki_frozen.json"


def k_of(n: int) -> int:
    """k = n / 4, gerundet (Python rundet 0,5 zur geraden Zahl: n = 22 gibt k = 6; die Raster nutzen nur n mit ganzem n / 4 oder n = 18, 30)."""
    return round(n / 4)


def cell_key(family: str, n: int, k: int | None = None) -> str:
    return f"{family}|{n}|{k_of(n) if k is None else k}"


# ---------------------------------------------------------------------------------------------------------------- Zellen rechnen

def measure_tail(family: str, n: int, count: int, k: int | None = None, budget: int = C.TAIL_BUDGET, first: int = 0) -> dict:
    """Knotenzahl der Verzweigung je Instanz (Zähleinheit: gelöste Folger-DP); nicht gelöste Instanzen tragen das Budget und solved = 0."""
    k = k_of(n) if k is None else k
    cell = {"family": family, "n": n, "k": k, "count": count, "budget": budget, "seed_base": C.SEED_BASE["tail"], "v0": [], "opt": [], "nodes": [], "solved": [], "sec": []}
    for i in range(first, first + count):
        inst = make_instance(n, family, C.SEED_BASE["tail"] + i)
        v0 = A.value_after(inst.w, inst.p, inst.cap, ())
        t0 = time.perf_counter()
        r = A.branch_attack(inst.w, inst.p, inst.cap, k, budget)
        dt = time.perf_counter() - t0
        cell["v0"].append(v0)
        cell["opt"].append(-1 if r.value is None else r.value)
        cell["nodes"].append(r.nodes)
        cell["solved"].append(int(r.solved))
        cell["sec"].append(round(dt, 4))
    return cell


RULE_COLUMNS = ("g1_idx", "g1_zuf", "g2_idx", "g2_zuf", "g3_idx", "g3_zuf", "g4")


def greedy_values(inst, k: int, seed: int) -> dict:
    """Wert nach den Regeln g1 bis g3 mit Gleichstand nach Index und nach Zufallsordnung (aus dem Zufalls-Seed), und g4 (Mittel über 20 Ziehungen)."""
    out = {}
    for tag, rnd in (("idx", False), ("zuf", True)):
        order = A.tie_order(inst.n, rnd, seed)
        for name, rule in (("g1", A.attack_g1), ("g2", A.attack_g2), ("g3", A.attack_g3)):
            out[f"{name}_{tag}"] = A.value_after(inst.w, inst.p, inst.cap, rule(inst.w, inst.p, inst.cap, k, order))
    out["g4"] = round(A.attack_g4_mean(inst.w, inst.p, inst.cap, k, seed), 3)
    return out


def measure_greedy(family: str, n: int, k: int, count: int, budget: int = C.GREEDY_BUDGET, first: int = 0, seed_base: int | None = None) -> dict:
    """Angriffsregeln gegen den exakten Angriff (Verzweigung), je Instanz die Werte nach jeder Regel. `seed_base` nur für die Live-Läufe der App."""
    base = C.SEED_BASE["greedy"] if seed_base is None else seed_base
    cell = {"family": family, "n": n, "k": k, "count": count, "budget": budget, "seed_base": base, "v0": [], "opt": [], "nodes": [], "solved": []}
    for col in RULE_COLUMNS:
        cell[col] = []
    for i in range(first, first + count):
        seed = base + i
        inst = make_instance(n, family, seed)
        r = A.branch_attack(inst.w, inst.p, inst.cap, k, budget)
        cell["v0"].append(A.value_after(inst.w, inst.p, inst.cap, ()))
        cell["opt"].append(-1 if r.value is None else r.value)
        cell["nodes"].append(r.nodes)
        cell["solved"].append(int(r.solved))
        vals = greedy_values(inst, k, seed)
        for col in RULE_COLUMNS:
            cell[col].append(vals[col])
    return cell


def measure_methods(family: str, n: int, count: int, k: int | None = None, first: int = 0) -> dict:
    """Drei exakte Verfahren nebeneinander: Aufzählung (DP = C(n, k)), Verzweigung (Knoten), Zeilenerzeugung (Runden); Sekunden nur als Verteilung."""
    k = k_of(n) if k is None else k
    cell = {"family": family, "n": n, "k": k, "count": count, "seed_base": C.SEED_BASE["methods"], "dp_enum": math.comb(n, k),
            "enum": [], "bb_value": [], "bb_nodes": [], "bb_sec": [], "rows_value": [], "rows_rounds": [], "rows_solved": [], "rows_sec": []}
    for i in range(first, first + count):
        inst = make_instance(n, family, C.SEED_BASE["methods"] + i)
        cell["enum"].append(A.enumerate_attacks(inst.w, inst.p, inst.cap, k).value)
        t0 = time.perf_counter()
        b = A.branch_attack(inst.w, inst.p, inst.cap, k)
        cell["bb_sec"].append(round(time.perf_counter() - t0, 5))
        cell["bb_value"].append(b.value)
        cell["bb_nodes"].append(b.nodes)
        rr = A.rows_attack(inst.w, inst.p, inst.cap, k, max_rounds=C.METHODS_MAX_ROUNDS)
        cell["rows_value"].append(-1 if rr.value is None else rr.value)
        cell["rows_rounds"].append(rr.rounds)
        cell["rows_solved"].append(int(rr.solved))
        cell["rows_sec"].append(round(rr.seconds, 3))
    return cell


def measure_dual(family: str, n: int, count: int, k: int | None = None, first: int = 0) -> dict:
    """Dualisierung der Relaxation gegen den wahren Wert: L (MILP), OPT (Verzweigung), wahrer Wert der Löser-Sperrmenge; bis n = 16 zusätzlich die
    Aufzählung der Dantzig-Werte (L als Bruch, Zahl der Mengen mit diesem L, kleinster und größter wahrer Wert darunter) und L mit Big-M-Faktor 0,4 und 100."""
    k = k_of(n) if k is None else k
    cell = {"family": family, "n": n, "k": k, "count": count, "seed_base": C.SEED_BASE["dual"], "opt": [], "opt_solved": [], "L": [], "milp_status": [], "v_xL": [], "milp_sec": [],
            "enum_L": [], "enum_ties": [], "enum_min_true": [], "enum_max_true": [], "L_m04": [], "L_m100": []}
    for i in range(first, first + count):
        inst = make_instance(n, family, C.SEED_BASE["dual"] + i)
        b = A.branch_attack(inst.w, inst.p, inst.cap, k, C.TAIL_BUDGET)
        cell["opt"].append(-1 if b.value is None else b.value)
        cell["opt_solved"].append(int(b.solved))
        t0 = time.perf_counter()
        rel = A.relax_dual_milp(inst.w, inst.p, inst.cap, k, time_limit=60.0)
        cell["milp_sec"].append(round(time.perf_counter() - t0, 3))
        cell["milp_status"].append(rel.status)
        cell["L"].append(-1.0 if rel.value is None else round(rel.value, 6))
        cell["v_xL"].append(-1 if rel.value is None else A.value_after(inst.w, inst.p, inst.cap, rel.blocked))
        if n <= C.DUAL_ENUM_N_MAX:
            en = A.relax_enumerate(inst.w, inst.p, inst.cap, k)
            true_vals = [A.value_after(inst.w, inst.p, inst.cap, X) for X in en.sets]
            cell["enum_L"].append(f"{en.value.numerator}/{en.value.denominator}")
            cell["enum_ties"].append(len(en.sets))
            cell["enum_min_true"].append(min(true_vals))
            cell["enum_max_true"].append(max(true_vals))
            for tag, fac in (("L_m04", 0.4), ("L_m100", 100.0)):
                r2 = A.relax_dual_milp(inst.w, inst.p, inst.cap, k, big_m_factor=fac, time_limit=60.0)
                cell[tag].append(-1.0 if r2.value is None else round(r2.value, 6))
    return cell


# ---------------------------------------------------------------------------------------------------------------- Kennzahlen aus den Listen

def tail_stats(cell: dict) -> dict:
    """Median, 90 %, 99 %, Maximum der Knotenzahl (nicht gelöste zählen mit dem Budget als untere Schranke; `*_censored` heißt: nur "mindestens"),
    Zahl der nicht gelösten Instanzen und Anteil über 20 000 Knoten (= Abbruchrate beim Live-Budget der App)."""
    nodes, solved, n_inst = cell["nodes"], cell["solved"], len(cell["nodes"])
    out = {"N": n_inst, "unsolved": n_inst - sum(solved), "over_live": sum(1 for x, s in zip(nodes, solved) if (not s) or x > C.LIVE_BUDGET) / n_inst}
    for tag, q in (("median", 0.5), ("p90", 0.9), ("p99", 0.99)):
        out[tag], out[tag + "_censored"] = A.quantile_censored(nodes, solved, q)
    out["max"], out["max_censored"] = A.quantile_censored(nodes, solved, 1.0)
    return out


def greedy_stats(cell: dict, rule: str, ties: str = "idx") -> dict:
    """Schadensanteil (v0 - Wert nach Regel) / (v0 - OPT), Mittel über die gelösten Instanzen mit v0 > OPT; Anteil der Instanzen mit Regelwert = OPT;
    größtes Verhältnis Regelwert / OPT. `rule` ist g1, g2, g3 oder g4 (g4 ohne `ties`)."""
    col = "g4" if rule == "g4" else f"{rule}_{ties}"
    rows = [(v0, o, g) for v0, o, g, s in zip(cell["v0"], cell["opt"], cell[col], cell["solved"]) if s]
    shares = [(v0 - g) / (v0 - o) for v0, o, g in rows if v0 > o]
    ratios = [g / o for v0, o, g in rows if o > 0]
    return {"N": len(rows), "with_damage": len(shares), "share": sum(shares) / len(shares) if shares else None,
            "optimal": sum(1 for v0, o, g in rows if g == o) / len(rows) if rows else None, "worst_ratio": max(ratios) if ratios else None,
            "below_opt": sum(1 for v0, o, g in rows if g < o - 1e-9)}


def methods_stats(cell: dict) -> dict:
    """Runden und Knoten nebeneinander (Zähleinheiten nie addiert), Abweichungen der Werte untereinander, Sekunden als Verteilung."""
    n_inst = cell["count"]
    rounds, nodes = cell["rows_rounds"], cell["bb_nodes"]
    dev_rows = sum(1 for e, r, s in zip(cell["enum"], cell["rows_value"], cell["rows_solved"]) if s and e != r)
    dev_bb = sum(1 for e, b in zip(cell["enum"], cell["bb_value"]) if e != b)
    return {"N": n_inst, "dp_enum": cell["dp_enum"], "rounds_median": _median(rounds), "rounds_max": max(rounds), "nodes_median": _median(nodes), "nodes_max": max(nodes),
            "rows_unsolved": n_inst - sum(cell["rows_solved"]), "dev_rows": dev_rows, "dev_bb": dev_bb,
            "rows_sec_median": _median(cell["rows_sec"]), "rows_sec_max": max(cell["rows_sec"]), "bb_sec_median": _median(cell["bb_sec"]),
            "sec_ratio": _median(cell["rows_sec"]) / max(_median(cell["bb_sec"]), 1e-9), "rounds_le_nodes": sum(1 for r, b in zip(rounds, nodes) if r <= b)}


def _median(xs):
    s = sorted(xs)
    m = len(s)
    return s[m // 2] if m % 2 else (s[m // 2 - 1] + s[m // 2]) / 2


def dual_stats(cell: dict) -> dict:
    """Anteil der Instanzen mit L > OPT, Lücke L - OPT (Mittel, Maximum, in % von OPT), Anteil mit wahrem Wert der Löser-Sperrmenge > OPT, Lücke dort;
    mit Aufzählung (n <= 16): Übereinstimmung von L mit dem kleinsten Dantzig-Wert, Gleichstände der Relaxation, Spannweite der wahren Werte darunter."""
    ok = [i for i in range(cell["count"]) if cell["opt_solved"][i] and cell["milp_status"][i] == 0]
    gap = [cell["L"][i] - cell["opt"][i] for i in ok]
    plan = [cell["v_xL"][i] - cell["opt"][i] for i in ok]
    rel = [100.0 * g / cell["opt"][i] for g, i in zip(gap, ok) if cell["opt"][i] > 0]
    out = {"N": len(ok), "failed": cell["count"] - len(ok), "L_above": sum(1 for g in gap if g > 1e-6) / len(ok) if ok else None,
           "gap_mean": sum(gap) / len(gap) if gap else None, "gap_max": max(gap) if gap else None, "gap_pct_mean": sum(rel) / len(rel) if rel else None,
           "plan_worse": sum(1 for g in plan if g > 0) / len(ok) if ok else None, "plan_mean": sum(plan) / len(plan) if plan else None,
           "plan_max": max(plan) if plan else None, "L_below_opt": sum(1 for g in gap if g < -1e-6)}
    if cell["enum_L"]:
        en = [i for i in ok if i < len(cell["enum_L"])]
        out["enum_match"] = sum(1 for i in en if abs(float(Fraction(cell["enum_L"][i])) - cell["L"][i]) < 1e-4)
        out["enum_N"] = len(en)
        out["ties"] = sum(1 for i in en if cell["enum_ties"][i] > 1)
        out["tie_spread"] = sum(1 for i in en if cell["enum_min_true"][i] < cell["enum_max_true"][i])
        out["m04_changes"] = sum(1 for i in en if cell["L_m04"][i] > cell["L"][i] + 1e-6)
        out["m100_changes"] = sum(1 for i in en if abs(cell["L_m100"][i] - cell["L"][i]) > 1e-6)
    return out


# ---------------------------------------------------------------------------------------------------------------- Datei

def load_frozen(path: Path = FROZEN_PATH) -> dict:
    if not path.exists():
        return {"tail": {}, "greedy": {}, "methods": {}, "dual": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def save_frozen(data: dict, path: Path = FROZEN_PATH) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8", newline="\n")
