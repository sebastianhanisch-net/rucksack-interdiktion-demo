"""Kern der Demo: Rucksack-Interdiktion (der Führer sperrt höchstens k Aufträge, der Folger packt den Rest optimal).

Jede Regel ist eine eigene Funktion mit expliziten Ein- und Ausgaben (DEMO-PLAYBOOK §1b); kein versteckter Zustand, Zufall nur über einen
übergebenen Zufalls-Seed. Aufgabe: Aufträge mit Ladevolumen w und Erlös p, Lkw mit Ladevolumen `cap`. v(X) = Wert der besten Ladung ohne die
gesperrten Aufträge X. Der Führer minimiert v(X) über |X| <= k. Wegnehmen lässt den Wert nie steigen, deshalb gilt "höchstens k" = "genau k".

Zähleinheiten (nie mischen): Knoten der Verzweigung = gelöste Folger-DP; DP der Aufzählung = C(n, k); Runden der Zeilenerzeugung = Master-MILP-Aufrufe =
Folger-DP = Zeilen. `scipy` wird erst in den Funktionen importiert, die es brauchen (Kaltstart)."""

import itertools
import math
import time
from dataclasses import dataclass
from fractions import Fraction

import numpy as np

from rki_rng import SplitMix64

STATUS_OK = "Status 0 (Löser meldet optimal)"   # kein Beweis: der Wert wird gegen Verzweigung und Aufzählung geprüft


# ---------------------------------------------------------------------------------------------------------------- Folger (DP)

def follower_dp(w, p, cap: int, avail) -> tuple[int, tuple[int, ...]]:
    """Folger: Wert und eine optimale Ladung (Rückverfolgung von hinten) über die Aufträge `avail`, in der Reihenfolge von `avail`.
    Bei mehreren optimalen Ladungen hängt die gelieferte Ladung von dieser Reihenfolge ab; der Wert nie."""
    avail = list(avail)
    tab = [np.zeros(cap + 1, dtype=np.int64)]
    for i in avail:
        prev = tab[-1]
        cur = prev.copy()
        if w[i] <= cap:
            np.maximum(prev[w[i]:], prev[: cap + 1 - w[i]] + p[i], out=cur[w[i]:])
        tab.append(cur)
    value = int(tab[-1][cap])
    packing, c = [], cap
    for j in range(len(avail), 0, -1):
        if tab[j][c] != tab[j - 1][c]:
            i = avail[j - 1]
            packing.append(i)
            c -= w[i]
    return value, tuple(sorted(packing))


def value_after(w, p, cap: int, blocked) -> int:
    """v(X): Wert der besten Ladung, wenn die Aufträge `blocked` gesperrt sind."""
    gone = set(blocked)
    return follower_dp(w, p, cap, [i for i in range(len(w)) if i not in gone])[0]


def check_packing(w, p, cap: int, blocked, packing) -> bool:
    """Unabhängiger Prüfer: eine Ladung ist zulässig, wenn sie nur freie, verschiedene Aufträge nimmt und ins Ladevolumen passt."""
    packing = tuple(packing)
    return (len(set(packing)) == len(packing) and all(0 <= i < len(w) and i not in set(blocked) for i in packing)
            and sum(w[i] for i in packing) <= cap)


def all_packings_value(w, p, cap: int, blocked) -> int:
    """Zweites Verfahren für den Folger: Aufzählung aller Teilmengen (nur für kleine n, Orakel der Tests)."""
    free = [i for i in range(len(w)) if i not in set(blocked)]
    best = 0
    for r in range(len(free) + 1):
        for subset in itertools.combinations(free, r):
            if sum(w[i] for i in subset) <= cap:
                best = max(best, sum(p[i] for i in subset))
    return best


# ---------------------------------------------------------------------------------------------------------------- Aufzählung

@dataclass(frozen=True)
class EnumResult:
    value: int
    sets: tuple[tuple[int, ...], ...]   # alle Sperrmengen mit genau k Aufträgen und dem Wert `value`
    dp_calls: int                       # C(n, k): ein DP je Menge


def enumerate_attacks(w, p, cap: int, k: int) -> EnumResult:
    """Wahrheit: alle Mengen mit genau k Aufträgen, ein DP je Menge (k wird auf n begrenzt)."""
    n = len(w)
    k = min(k, n)
    best, sets, calls = None, [], 0
    for X in itertools.combinations(range(n), k):
        v = value_after(w, p, cap, X)
        calls += 1
        if best is None or v < best:
            best, sets = v, [X]
        elif v == best:
            sets.append(X)
    return EnumResult(int(best), tuple(sets), calls)


# ---------------------------------------------------------------------------------------------------------------- Verzweigung

@dataclass(frozen=True)
class BranchResult:
    value: int | None                   # None: Knotenbudget erreicht, nicht gelöst
    nodes: int                          # gelöste Folger-DP (bei nicht gelöst: das Budget)
    solved: bool
    blocked: tuple[int, ...]            # eine Sperrmenge mit höchstens k Aufträgen, die den Wert erreicht (leer, wenn nicht gelöst)


class _BudgetReached(Exception):
    pass


def branch_attack(w, p, cap: int, k: int, budget: int | None = None, only_first_packing: bool = False) -> BranchResult:
    """Verzweigung auf den Aufträgen der aktuellen besten Ladung. Schranke: Wert minus die r größten Erlöse der noch sperrbaren Ladungsaufträge
    (enthält die gesuchte Menge keinen neuen Auftrag der aktuellen Ladung, bleibt sie gleich gut). Suchreihenfolge: größter Erlös zuerst, Gleichstand nach
    Index; der Wert hängt nicht davon ab, die Knotenzahl schon. `only_first_packing=True` ist die absichtlich FALSCHE Variante für den Fehlerfinder-Test."""
    n = len(w)
    k = min(k, n)
    removed = [False] * n
    state = {"nodes": 0, "best": None, "set": (), "first": None}

    def rec(protected: set, depth: int) -> None:
        if budget is not None and state["nodes"] >= budget:
            raise _BudgetReached
        avail = [i for i in range(n) if not removed[i]]
        v, packing = follower_dp(w, p, cap, avail)
        state["nodes"] += 1
        if state["first"] is None:
            state["first"] = packing
        if state["best"] is None or v < state["best"]:
            state["best"] = v
            state["set"] = tuple(i for i in range(n) if removed[i])
        if depth == k:
            return
        source = state["first"] if only_first_packing else packing
        cand = sorted((i for i in source if i not in protected and not removed[i]), key=lambda i: (-p[i], i))
        r = k - depth
        if v - sum(sorted((p[i] for i in cand), reverse=True)[:r]) >= state["best"]:
            return
        protected = set(protected)
        for i in cand:
            removed[i] = True
            rec(protected, depth + 1)
            removed[i] = False
            protected.add(i)
            rest = [j for j in cand if j not in protected]
            if v - sum(sorted((p[j] for j in rest), reverse=True)[:r]) >= state["best"]:
                break

    try:
        rec(set(), 0)
    except _BudgetReached:
        return BranchResult(None, state["nodes"], False, ())
    return BranchResult(int(state["best"]), state["nodes"], True, state["set"])


# ---------------------------------------------------------------------------------------------------------------- Zeilenerzeugung

@dataclass(frozen=True)
class RowsResult:
    value: int | None
    rounds: int                         # Master-MILP-Aufrufe = Folger-DP = Zeilen
    rows: tuple[tuple[int, ...], ...]   # die erzeugten Zeilen (je eine Ladung)
    solved: bool
    status: str                         # "optimal bewiesen" oder der Grund für den Abbruch
    seconds: float


def rows_attack(w, p, cap: int, k: int, max_rounds: int = 3000, master_time_limit: float = 30.0, max_seconds: float | None = None) -> RowsResult:
    """Zeilenerzeugung (Row Generation): Master  min z  mit Σx <= k, x binär und je Zeile eine Ladung P:  z + Σ_{i in P} p_i x_i >= Σ_{i in P} p_i
    (gültig, weil der Folger P ohne die gesperrten Aufträge immer packen kann). Folger per DP. Abbruch, wenn v(x*) <= z*. `scipy.optimize.milp` mit
    mip_rel_gap = 0; ein Master ohne Status 0 beendet den Lauf mit dem Status als Grund (kein Ergebnis, nie "unzulässig" geraten)."""
    from scipy.optimize import Bounds, LinearConstraint, milp

    t0 = time.perf_counter()
    n = len(w)
    k = min(k, n)
    cuts = [follower_dp(w, p, cap, range(n))[1]]
    c = np.zeros(n + 1)
    c[n] = 1.0
    integrality = np.array([1] * n + [0])
    bounds = Bounds(np.zeros(n + 1), np.array([1.0] * n + [np.inf]))
    for rnd in range(1, max_rounds + 1):
        rows, lo, hi = [np.array([1.0] * n + [0.0])], [-np.inf], [float(k)]
        for packing in cuts:
            a = np.zeros(n + 1)
            a[n] = 1.0
            for i in packing:
                a[i] = p[i]
            rows.append(a)
            lo.append(float(sum(p[i] for i in packing)))
            hi.append(np.inf)
        res = milp(c, constraints=LinearConstraint(np.array(rows), np.array(lo), np.array(hi)), integrality=integrality, bounds=bounds,
                   options={"mip_rel_gap": 0.0, "time_limit": float(master_time_limit)})
        if res.status != 0 or res.x is None:
            return RowsResult(None, rnd, tuple(cuts), False, f"Master ohne Beweis (Status {res.status}: {res.message})", time.perf_counter() - t0)
        blocked = {i for i in range(n) if res.x[i] > 0.5}
        v, packing = follower_dp(w, p, cap, [i for i in range(n) if i not in blocked])
        if v <= res.x[n] + 1e-6:
            return RowsResult(int(v), rnd, tuple(cuts), True, STATUS_OK, time.perf_counter() - t0)
        cuts.append(packing)
        if max_seconds is not None and time.perf_counter() - t0 > max_seconds:
            return RowsResult(None, rnd, tuple(cuts), False, f"Zeitgrenze {max_seconds:g} s der App erreicht", time.perf_counter() - t0)
    return RowsResult(None, max_rounds, tuple(cuts), False, f"Rundengrenze {max_rounds} erreicht", time.perf_counter() - t0)


def row_is_valid(w, p, cap: int, k: int, packing) -> bool:
    """Prüfer einer Zeile: für alle Angriffe mit höchstens k Aufträgen gilt v(X) >= Σ_{i in P, i nicht in X} p_i (Aufzählung, nur kleine n)."""
    n = len(w)
    for r in range(min(k, n) + 1):
        for X in itertools.combinations(range(n), r):
            if value_after(w, p, cap, X) < sum(p[i] for i in packing if i not in X):
                return False
    return True


# ---------------------------------------------------------------------------------------------------------------- Dualisierung der Relaxation

def dantzig_value(w, p, cap: int, avail) -> Fraction:
    """Wert der LP-Relaxation (Bruchteile erlaubt, Greedy nach Erlös je Volumen), exakt als Bruch."""
    left, total = cap, Fraction(0)
    for i in sorted(avail, key=lambda i: (-Fraction(p[i], w[i]), i)):
        if w[i] <= left:
            left -= w[i]
            total += p[i]
        else:
            total += Fraction(p[i] * left, w[i])
            break
    return total


@dataclass(frozen=True)
class RelaxEnum:
    value: Fraction                      # L = min über alle Mengen X vom Dantzig-Wert nach X
    sets: tuple[tuple[int, ...], ...]    # alle Mengen mit genau diesem Relaxationswert


def relax_enumerate(w, p, cap: int, k: int) -> RelaxEnum:
    """Zweites Verfahren für L: alle Mengen mit genau k Aufträgen, je der Dantzig-Wert der Relaxation (exakte Brüche)."""
    n = len(w)
    k = min(k, n)
    best, sets = None, []
    for X in itertools.combinations(range(n), k):
        d = dantzig_value(w, p, cap, [i for i in range(n) if i not in X])
        if best is None or d < best:
            best, sets = d, [X]
        elif d == best:
            sets.append(X)
    return RelaxEnum(best, tuple(sets))


@dataclass(frozen=True)
class RelaxResult:
    value: float | None                  # L; None, wenn der Löser nichts bewiesen hat
    blocked: tuple[int, ...]             # die vom Löser gelieferte Sperrmenge x_L
    status: int
    message: str


def relax_dual_milp(w, p, cap: int, k: int, big_m_factor: float = 1.0, time_limit: float = 60.0) -> RelaxResult:
    """Dualisierung der Relaxation des Folgers als kompaktes MILP. Folger mit Bruchteilen: max Σ p_i y_i, Σ w_i y_i <= cap, 0 <= y_i <= 1 - x_i;
    Dual: min cap·λ + Σ μ_i (1 - x_i), λ w_i + μ_i >= p_i. Das Produkt μ_i x_i wird durch s_i >= μ_i - M_i x_i ersetzt; M_i = p_i ist gültig
    (im Optimum ist μ_i = max(0, p_i - λ w_i) <= p_i). `big_m_factor` skaliert M_i: 1 gültig, kleiner schneidet ab, größer ändert den Wert nicht.
    Berechnet L = min_x (Wert der Relaxation nach x) >= OPT, nicht OPT."""
    from scipy.optimize import Bounds, LinearConstraint, milp

    n = len(w)
    k = min(k, n)
    nv = 1 + 3 * n
    i_lam, i_mu, i_s = n, n + 1, 2 * n + 1
    c = np.zeros(nv)
    c[i_lam] = cap
    c[i_s:i_s + n] = 1.0
    rows, lo, hi = [], [], []
    for i in range(n):
        a = np.zeros(nv)
        a[i_lam] = w[i]
        a[i_mu + i] = 1.0
        rows.append(a)
        lo.append(float(p[i]))
        hi.append(np.inf)
        a = np.zeros(nv)
        a[i_s + i] = 1.0
        a[i_mu + i] = -1.0
        a[i] = big_m_factor * p[i]
        rows.append(a)
        lo.append(0.0)
        hi.append(np.inf)
    a = np.zeros(nv)
    a[:n] = 1.0
    rows.append(a)
    lo.append(-np.inf)
    hi.append(float(k))
    integrality = np.zeros(nv)
    integrality[:n] = 1
    ub = np.full(nv, np.inf)
    ub[:n] = 1.0
    res = milp(c, constraints=LinearConstraint(np.array(rows), np.array(lo), np.array(hi)), integrality=integrality, bounds=Bounds(np.zeros(nv), ub),
               options={"mip_rel_gap": 0.0, "time_limit": float(time_limit)})
    if res.status != 0 or res.x is None:
        return RelaxResult(None, (), int(res.status), str(res.message))
    return RelaxResult(float(res.fun), tuple(i for i in range(n) if res.x[i] > 0.5), 0, STATUS_OK)


# ---------------------------------------------------------------------------------------------------------------- Angriffsregeln

def tie_order(n: int, mode_random: bool, seed: int) -> tuple[int, ...]:
    """Reihenfolge für Gleichstände: nach Index (0, 1, 2 ...) oder eine Zufallsordnung aus dem Zufalls-Seed (SplitMix64, Fisher-Yates).
    Wer in der Reihenfolge früher steht, gewinnt den Gleichstand."""
    order = list(range(n))
    if mode_random:
        SplitMix64(seed * 7919 + n).shuffle(order)
    return tuple(order)


def attack_g1(w, p, cap: int, k: int, order) -> tuple[int, ...]:
    """Regel g1 (ignoriert die Reaktion): die k Aufträge mit dem größten Erlös; Gleichstand nach `order`."""
    pos = {i: r for r, i in enumerate(order)}
    return tuple(sorted(sorted(range(len(w)), key=lambda i: (-p[i], pos[i]))[:min(k, len(w))]))


def attack_g2(w, p, cap: int, k: int, order) -> tuple[int, ...]:
    """Regel g2 (ignoriert die Reaktion): die k Aufträge mit dem größten Erlös je Ladevolumen; Gleichstand nach `order`."""
    pos = {i: r for r, i in enumerate(order)}
    return tuple(sorted(sorted(range(len(w)), key=lambda i: (-Fraction(p[i], w[i]), pos[i]))[:min(k, len(w))]))


def attack_g3(w, p, cap: int, k: int, order) -> tuple[int, ...]:
    """Regel g3 (rechnet die Reaktion einen Schritt voraus): je Schritt von der aktuellen besten Ladung den Auftrag sperren, nach dem die neue beste
    Ladung am kleinsten ist. Gleichstände (Auftrag und auch die gelieferte Ladung) nach `order`."""
    n = len(w)
    pos = {i: r for r, i in enumerate(order)}
    blocked: list[int] = []
    for _ in range(min(k, n)):
        free = sorted((i for i in range(n) if i not in blocked), key=lambda i: pos[i])
        _, packing = follower_dp(w, p, cap, free)
        if not packing:
            break
        best_v, best_i = None, None
        for i in sorted(packing, key=lambda i: pos[i]):
            v = value_after(w, p, cap, blocked + [i])
            if best_v is None or v < best_v:
                best_v, best_i = v, i
        blocked.append(best_i)
    return tuple(sorted(blocked))


def attack_g4_mean(w, p, cap: int, k: int, seed: int, draws: int = 20) -> float:
    """Regel g4 (zufällig): Mittel des Wertes über `draws` zufällige Sperrmengen mit k Aufträgen."""
    n = len(w)
    k = min(k, n)
    rng = SplitMix64(seed * 104729 + n)
    total = 0
    for _ in range(draws):
        idx = list(range(n))
        rng.shuffle(idx)
        total += value_after(w, p, cap, idx[:k])
    return total / draws


def damage_share(v0: int, v_rule: float, opt: int) -> float | None:
    """Schadensanteil (v0 - Wert nach der Regel) / (v0 - OPT); None, wenn der beste Angriff gar keinen Schaden macht (Nenner 0)."""
    if v0 <= opt:
        return None
    return (v0 - v_rule) / (v0 - opt)


def quantile_censored(values, solved, q: float):
    """Quantil über alle Instanzen; nicht gelöste Instanzen zählen mit ihrem Abbruchwert als untere Schranke.
    Gibt (Wert, zensiert) zurück; zensiert = True heißt: das Quantil liegt in den nicht gelösten Instanzen, der Wert ist nur "mindestens"."""
    order = sorted(range(len(values)), key=lambda i: (values[i], 0 if solved[i] else 1))
    j = min(len(order) - 1, max(0, math.ceil(q * len(order)) - 1))
    return values[order[j]], not solved[order[j]]
