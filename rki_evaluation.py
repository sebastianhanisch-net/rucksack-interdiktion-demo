"""Kennzahlen, Live-Läufe und Verdikte. Jedes Verdikt ist eine reine Funktion (Art, Text): die App ruft st.<Art>(Text), tests/test_verdicts.py prüft
Schwellen und jede Zahl im Text an handgesetzten Werten (DEMO-PLAYBOOK §12)."""

import math
from dataclasses import dataclass
from functools import lru_cache

import rki_algorithm as A
import rki_constants as C
import rki_measure as M
from rki_scenario import Instance, auftrag_name, build_instance


# ---------------------------------------------------------------------------------------------------------------- Formate

def de(x: float, digits: int = 2) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{digits}f}".replace(".", ",")


def gnum(x: float) -> str:
    """Kürzeste Darstellung mit Dezimalkomma (44,5; 12)."""
    return f"{x:g}".replace(".", ",")


def zahl(x: int) -> str:
    """Ganzzahl mit geschütztem Leerzeichen als Tausendertrenner (14 355)."""
    return f"{x:,}".replace(",", " ")


def pct(x: float, digits: int = 0) -> str:
    """Anteil 0 bis 1 als Prozentangabe."""
    return de(100.0 * x, digits) + " %"


def names(blocked) -> str:
    """Sperrmenge als {A, C}; leere Menge als {}."""
    return "{" + ", ".join(auftrag_name(i) for i in blocked) + "}"


def cell_label(cell: dict) -> str:
    return f"{cell['family']}, n = {cell['n']}, k = {cell['k']}"


# ---------------------------------------------------------------------------------------------------------------- Hauptansicht

@dataclass(frozen=True)
class Settings:
    quelle: str = C.QUELLE_ZUFALL
    family: str = C.DEFAULT_FAMILY
    n: int = C.DEFAULT_N
    k: int = C.DEFAULT_K
    seed: int = C.DEFAULT_SEED
    ties: str = C.TIE_ZUFALL


@dataclass(frozen=True)
class RuleResult:
    blocked: tuple[int, ...]
    value: float             # g4: Mittel über 20 Ziehungen
    ratio: float | None      # Wert ÷ OPT (None, wenn nicht gelöst oder OPT = 0)
    share: float | None      # Schadensanteil (None, wenn nicht gelöst oder der beste Angriff keinen Schaden macht)


@dataclass(frozen=True)
class Analysis:
    inst: Instance
    k: int                                  # wirksames k (höchstens n)
    v0: int
    packing0: tuple[int, ...]
    solved: bool                            # Verzweigung innerhalb des Knotenbudgets fertig
    opt: int | None
    nodes: int
    best_sets: tuple[tuple[int, ...], ...]  # aus der Aufzählung (alle) oder die eine Menge der Verzweigung
    best_sets_complete: bool                # True: alle optimalen Sperrmengen mit genau k Aufträgen
    dp_calls: int | None                    # C(n, k), wenn aufgezählt wurde
    packing_after: tuple[int, ...]          # Ladung nach dem ersten besten Angriff
    rules: dict


def analyse(settings: Settings) -> Analysis:
    inst = build_instance(settings.quelle, settings.family, settings.n, settings.seed)
    k = min(settings.k, inst.n)
    v0, packing0 = A.follower_dp(inst.w, inst.p, inst.cap, range(inst.n))
    br = A.branch_attack(inst.w, inst.p, inst.cap, k, C.LIVE_BUDGET)
    best_sets, complete, dp_calls, opt = (), False, None, br.value
    if math.comb(inst.n, k) <= C.ENUM_LIMIT:
        en = A.enumerate_attacks(inst.w, inst.p, inst.cap, k)
        best_sets, complete, dp_calls, opt = en.sets, True, en.dp_calls, en.value
    elif br.solved:
        best_sets = (br.blocked,)
    packing_after = A.follower_dp(inst.w, inst.p, inst.cap, [i for i in range(inst.n) if best_sets and i not in best_sets[0]])[1] if best_sets else ()
    order = A.tie_order(inst.n, settings.ties == C.TIE_ZUFALL, settings.seed)
    rules = {}
    for name, rule in (("g1", A.attack_g1), ("g2", A.attack_g2), ("g3", A.attack_g3)):
        X = rule(inst.w, inst.p, inst.cap, k, order)
        v = A.value_after(inst.w, inst.p, inst.cap, X)
        rules[name] = _rule_result(X, v, v0, opt)
    g4 = A.attack_g4_mean(inst.w, inst.p, inst.cap, k, settings.seed)
    rules["g4"] = _rule_result((), g4, v0, opt)
    return Analysis(inst, k, v0, packing0, opt is not None, opt, br.nodes, best_sets, complete, dp_calls, packing_after, rules)


def _rule_result(blocked, value, v0, opt) -> RuleResult:
    ratio = None if opt is None or opt <= 0 else value / opt
    share = None if opt is None else A.damage_share(v0, value, opt)
    return RuleResult(tuple(blocked), value, ratio, share)


@dataclass(frozen=True)
class Own:
    blocked: tuple[int, ...]
    value: int
    packing: tuple[int, ...]


def own_attack(inst: Instance, blocked) -> Own:
    """Wert und Ladung nach einer selbst gewählten Sperrmenge."""
    blocked = tuple(sorted(set(blocked)))
    v, packing = A.follower_dp(inst.w, inst.p, inst.cap, [i for i in range(inst.n) if i not in blocked])
    return Own(blocked, v, packing)


def verdict_attack(a: Analysis) -> tuple[str, str]:
    if not a.solved:
        return "warning", (f"**Nicht gelöst:** Die Verzweigung hat das Knotenbudget von {zahl(C.LIVE_BUDGET)} Knoten erreicht (n = {a.inst.n}, k = {a.k}). "
                           "Es gibt hier keinen Wert für den besten Angriff; „nicht gelöst“ ist kein Ergebnis.")
    if a.opt >= a.v0:
        return "info", (f"**Der Angriff ändert hier nichts:** Auch nach dem besten Angriff mit höchstens {a.k} gesperrten Aufträgen erreicht der Lkw {a.v0}, "
                        "genauso viel wie ohne Angriff.")
    drop = (a.v0 - a.opt) / a.v0
    text = (f"Der beste Angriff mit höchstens {a.k} gesperrten Aufträgen senkt den Erlös des Lkw von {a.v0} auf **{a.opt}** "
            f"(um {pct(drop, 1)} des Erlöses ohne Angriff). Sperrmenge: **{names(a.best_sets[0])}**.")
    if a.best_sets_complete:
        text += " Sie ist die einzige optimale." if len(a.best_sets) == 1 else f" Es gibt {len(a.best_sets)} gleich gute Sperrmengen (alle mit dem Wert {a.opt}), gezeigt ist die erste."
    else:
        text += " (Ob es weitere gleich gute Mengen gibt, zählt die App hier nicht: C(n, k) liegt über dem Limit der Aufzählung.)"
    return "success", text


def verdict_rules(a: Analysis) -> tuple[str, str]:
    """Verdikt zu den Angriffsregeln auf dieser einen Instanz (keine Aussage über viele Instanzen: dafür Experiment 1)."""
    if not a.solved:
        return "info", "Ohne den Wert des besten Angriffs gibt es keinen Schadensanteil; die Regeln sind trotzdem unten mit ihrem Wert aufgeführt."
    if a.opt >= a.v0:
        return "info", (f"Auf dieser Instanz macht schon der beste Angriff keinen Schaden (Wert {a.v0} wie ohne Angriff): Schadensanteile sind nicht definiert "
                        "(Nenner 0), und keine Regel kann hier etwas verlieren.")
    shares = {r: a.rules[r].share for r in ("g1", "g2", "g3", "g4")}
    parts = ", ".join(f"{r} {de(shares[r])}" for r in ("g1", "g2", "g3", "g4"))
    best = max(("g1", "g2", "g3"), key=lambda r: (shares[r], r == "g3"))
    exact = [r for r in ("g1", "g2", "g3") if a.rules[r].value == a.opt]
    text = (f"**Auf dieser einen Instanz** (Schadensanteil = (Wert ohne Angriff − Wert nach Regel) ÷ (Wert ohne Angriff − Wert des besten Angriffs)): {parts}. "
            f"Am nächsten kommt {best}. ")
    text += (f"Genau den Wert des besten Angriffs ({a.opt}) erreicht {', '.join(exact)}." if exact else f"Keine der Regeln g1 bis g3 erreicht den Wert des besten Angriffs ({a.opt}).")
    return "info", text


def verdict_own(a: Analysis, own: Own) -> tuple[str, str]:
    """Verdikt zur selbst gewählten Sperrmenge."""
    if not own.blocked:
        return "info", f"Keine Sperrmenge gewählt: Der Lkw erreicht {a.v0} (Ladung {names(a.packing0)})."
    if not a.solved:
        return "info", f"Ihre Sperrmenge {names(own.blocked)}: Der Lkw erreicht {own.value}; der beste Angriff ist hier nicht gelöst, der Vergleich fehlt."
    if own.value == a.opt:
        return "success", f"Ihre Sperrmenge {names(own.blocked)}: Der Lkw erreicht {own.value}, genau den Wert des besten Angriffs."
    if own.value >= a.v0:
        return "info", f"Ihre Sperrmenge {names(own.blocked)}: Der Lkw erreicht {own.value}, ohne Angriff {a.v0}: Ihre Sperrung hat keine Wirkung. Der beste Angriff erreicht {a.opt}."
    return "info", f"Ihre Sperrmenge {names(own.blocked)}: Der Lkw erreicht {own.value} (ohne Angriff {a.v0}); der beste Angriff erreicht {a.opt}."


# ---------------------------------------------------------------------------------------------------------------- Experiment 1: Angriffsregeln

@lru_cache(maxsize=64)
def live_rules(family: str, n: int, k: int, count: int = C.LIVE_INSTANCES) -> dict:
    """Experiment 1 live: Angriffsregeln gegen den exakten Angriff auf `count` neuen Instanzen (Zufalls-Seeds LIVE_SEED_BASE + i), Budget LIVE_BUDGET je Instanz."""
    return M.measure_greedy(family, n, k, count, budget=C.LIVE_BUDGET, seed_base=C.LIVE_SEED_BASE)


def rule_stats(cell: dict, ties: str) -> dict:
    """Kennzahlen der Regeln g1 bis g4 einer Zelle; `ties` ist TIE_INDEX oder TIE_ZUFALL."""
    tag = "idx" if ties == C.TIE_INDEX else "zuf"
    return {r: M.greedy_stats(cell, r, tag) for r in ("g1", "g2", "g3", "g4")}


def verdict_rules_cell(cell: dict, ties: str, source: str) -> tuple[str, str]:
    """Verdikt einer Regel-Zelle (eingefroren oder live): Schadensanteile je Regel, Gegenlage g3 gegen g2, Gegenfall ohne Wirkung."""
    st = rule_stats(cell, ties)
    head = f"{cell_label(cell)} ({source}, Gleichstand {C.TIE_LABELS[ties]})"
    N = st["g1"]["N"]
    unsolved = cell["count"] - N
    tail = f" {unsolved} Instanzen waren nicht gelöst und zählen nicht mit." if unsolved else ""
    if N == 0:
        return "warning", f"{head}: keine Instanz gelöst, es gibt keine Kennzahl.{tail}"
    if st["g1"]["with_damage"] == 0:
        return "info", (f"{head}: Der beste Angriff senkt den Wert in **0 von {N}** Instanzen. Schadensanteile sind nicht definiert, "
                        f"und keine Regel hat etwas zu verlieren: Der Angriff ist hier wirkungslos.{tail}")
    s = {r: st[r]["share"] for r in st}
    text = (f"{head}, {N} Instanzen, davon {st['g1']['with_damage']} mit Schaden: Schadensanteil g1 **{de(s['g1'])}**, g2 **{de(s['g2'])}**, "
            f"g3 **{de(s['g3'])}**, g4 (zufällig) **{de(s['g4'])}**. g3 trifft den Wert des besten Angriffs in {pct(st['g3']['optimal'])} der Instanzen genau.")
    if s["g3"] < s["g2"] - 1e-12:
        text += " **Gegenlage:** g3 liegt hier unter g2."
    if s["g1"] < 0.05:
        text += " g1 (größter Erlös) trifft hier fast nichts."
    return "info", text + tail


# ---------------------------------------------------------------------------------------------------------------- Experiment 2: drei exakte Verfahren

@dataclass(frozen=True)
class MethodsLive:
    n: int
    k: int
    enum_value: int | None
    dp_calls: int
    enum_done: bool
    bb_value: int | None
    bb_nodes: int
    bb_solved: bool
    rows: A.RowsResult | None     # None: nicht gerechnet (n über der Live-Grenze)


def live_methods(inst: Instance, k: int) -> MethodsLive:
    k = min(k, inst.n)
    dp_calls = math.comb(inst.n, k)
    enum_done = dp_calls <= C.ENUM_LIMIT
    en = A.enumerate_attacks(inst.w, inst.p, inst.cap, k) if enum_done else None
    br = A.branch_attack(inst.w, inst.p, inst.cap, k, C.LIVE_BUDGET)
    rows = A.rows_attack(inst.w, inst.p, inst.cap, k, max_rounds=C.ROWS_MAX_ROUNDS, master_time_limit=C.MILP_TIME_LIMIT, max_seconds=C.ROWS_MAX_SECONDS) \
        if inst.n <= C.E2_ROWS_N_MAX else None
    return MethodsLive(inst.n, k, None if en is None else en.value, dp_calls, enum_done, br.value, br.nodes, br.solved, rows)


def verdict_methods(m: MethodsLive) -> tuple[str, str]:
    values = {}
    if m.enum_value is not None:
        values["Aufzählung"] = m.enum_value
    if m.bb_value is not None:
        values["Verzweigung"] = m.bb_value
    if m.rows is not None and m.rows.solved:
        values["Zeilenerzeugung"] = m.rows.value
    parts = [f"Aufzählung: **{zahl(m.dp_calls)} DP**" + ("" if m.enum_done else " (nicht gerechnet, C(n, k) über dem Limit)"),
             f"Verzweigung: **{zahl(m.bb_nodes)} Knoten**" + ("" if m.bb_solved else " (Budget erreicht, nicht gelöst)")]
    if m.rows is None:
        parts.append(f"Zeilenerzeugung: nicht live gerechnet (n = {m.n} über {C.E2_ROWS_N_MAX}; eingefrorene Tabelle unten)")
    elif m.rows.solved:
        parts.append(f"Zeilenerzeugung: **{m.rows.rounds} Runden** (Master-MILP-Aufrufe)")
    else:
        parts.append(f"Zeilenerzeugung: nicht gelöst nach {m.rows.rounds} Runden ({m.rows.status})")
    line = "; ".join(parts) + ". Das sind drei verschiedene Zähleinheiten, sie werden nicht addiert."
    if len(set(values.values())) > 1:
        return "error", "**Die Verfahren liefern verschiedene Werte** (" + ", ".join(f"{k} {v}" for k, v in values.items()) + "): Das ist ein Fehler. " + line
    if not values:
        return "warning", "Kein Verfahren hat einen Wert geliefert. " + line
    return "success", f"Alle gerechneten Verfahren ({', '.join(values)}) liefern denselben Wert **{next(iter(values.values()))}**. " + line


def verdict_methods_cells(stats: list[dict]) -> tuple[str, str]:
    """Verdikt der eingefrorenen Zellen: Abweichungen, Sekunden-Verhältnis der Mediane, Runden gegen Knoten (je Zelle der Mediane)."""
    total = sum(s["N"] for s in stats)
    dev = sum(s["dev_rows"] + s["dev_bb"] for s in stats)
    lo, hi = min(s["sec_ratio"] for s in stats), max(s["sec_ratio"] for s in stats)
    le = sum(1 for s in stats if s["rounds_median"] <= s["nodes_median"])
    return "info", (f"In {len(stats)} Zellen mit zusammen {total} Instanzen weichen Zeilenerzeugung und Verzweigung in **{dev}** Fällen von der Aufzählung ab. "
                    f"Die Zeilenerzeugung (mit `milp`) braucht in Sekunden das **{zahl(round(lo))}- bis {zahl(round(hi))}-Fache** der Verzweigung (Verhältnis der Mediane je Zelle, "
                    f"Rechner der Messung). In {le} von {len(stats)} Zellen liegt der Median der Runden nicht über dem Median der Knoten; "
                    "eine Runde ist aber ein MILP, ein Knoten nur ein DP.")


# ---------------------------------------------------------------------------------------------------------------- Experiment 3: Aufwand je Erlösfamilie

def tail_over_budget(cell: dict, budget: int) -> int:
    """Zahl der Instanzen, die bei diesem Knotenbudget nicht fertig wären (Knotenzahl größer als das Budget; nicht gelöste bei 300 000 zählen immer mit)."""
    return sum(1 for x, s in zip(cell["nodes"], cell["solved"]) if (not s) or x > budget)


def verdict_tail(unk: dict, schw: dict) -> tuple[str, str]:
    """Verdikt zur Falle „n = 40 ist schnell“: zwei Zellen gleicher Größe, verschiedene Erlösfamilien."""
    a, b = M.tail_stats(unk), M.tail_stats(schw)
    return "warning", (f"**Gleiches n, gleiche Verzweigung, anderer Aufwand.** {cell_label(unk)} ({a['N']} Instanzen): Median {zahl(a['median'])}, 99 % {zahl(a['p99'])} Knoten, "
                       f"{a['unsolved']} nicht gelöst bei {zahl(C.TAIL_BUDGET)}. {cell_label(schw)} ({b['N']} Instanzen): {b['unsolved']} nicht gelöst bei {zahl(C.TAIL_BUDGET)} Knoten, "
                       f"Median mindestens {zahl(b['median'])}. „n = 40 ist schnell“ gilt nur mit Erlösfamilie.")


def verdict_family_ratio(cells: dict, n: int = 24) -> tuple[str, str]:
    """Median der Knoten bei gleichem n in allen vier Erlösfamilien (mit dieser Verzweigung); der Faktor gilt für diese Verzweigung, bei anderer Suchreihenfolge oder Schranke ist er nicht gemessen."""
    med = {c["family"]: M.tail_stats(c) for c in cells.values() if c["n"] == n}
    if set(med) != set(C.FAMILIES):
        return "info", f"Für n = {n} liegen nicht alle vier Familien vor."
    lo, hi = min(med, key=lambda f: med[f]["median"]), max(med, key=lambda f: med[f]["median"])
    parts = ", ".join(f"{zahl(med[f]['median'])} ({f}, {med[f]['N']} Instanzen)" for f in C.FAMILIES)
    return "info", (f"**Median bei n = {n}, k = {M.k_of(n)}, mit dieser Verzweigung:** {parts}. Zwischen {lo} und {hi} liegt der Faktor {de(med[hi]['median'] / med[lo]['median'], 0)}; "
                    "der Faktor gilt für diese Verzweigung (Suchreihenfolge und Startschranke); ob er bei anderer Suchreihenfolge oder Schranke bleibt, ist nicht gemessen.")


def verdict_growth(cells: dict) -> tuple[str, str]:
    """Wachstum des Medians je +4 Aufträge für schwach korreliert (nur die gelösten Mediane), als Messung in diesen Zellen."""
    sizes = sorted(c["n"] for c in cells.values() if c["family"] == "schwach korreliert")
    meds = {c["n"]: M.tail_stats(c) for c in cells.values() if c["family"] == "schwach korreliert"}
    ok = [n for n in sizes if not meds[n]["median_censored"]]
    ratios = [meds[b]["median"] / meds[a]["median"] for a, b in zip(ok, ok[1:])]
    if not ratios:
        return "info", "Für schwach korreliert liegen zu wenige gelöste Mediane vor."
    top = max((c for c in cells.values() if c["family"] == "schwach korreliert"), key=lambda c: c["n"])
    stats_top = meds[top["n"]]
    more = (f" Bei n = {top['n']} sind {stats_top['unsolved']} von {stats_top['N']} Instanzen nach {zahl(C.TAIL_BUDGET)} Knoten nicht gelöst."
            if stats_top["unsolved"] else "")
    return "info", (f"**Wachstum dieser Verzweigung, kein Beleg für Σ₂ᵖ:** Schwach korreliert wächst der Median der Knoten je 4 zusätzliche Aufträge (bei gleichzeitig wachsendem k = n ÷ 4) um den Faktor "
                    f"{', '.join(de(r, 1) for r in ratios)} (n = {ok[0]} bis {ok[-1]}).{more} Das ist eine Messung dieser Verzweigung auf diesen Instanzen. "
                    "Σ₂ᵖ ist eine Aussage der Literatur über den schlimmsten Fall: Aus diesen Zahlen lässt sie sich weder ablesen noch widerlegen.")


# ---------------------------------------------------------------------------------------------------------------- Experiment 4: Dualisierung der Relaxation

@dataclass(frozen=True)
class RelaxLive:
    opt: int | None
    milp: A.RelaxResult
    enum: A.RelaxEnum | None
    v_xl: int | None
    tied_true: tuple[int, ...]    # wahre Werte aller Mengen mit dem Relaxationswert L (nur mit Aufzählung)


def live_relax(inst: Instance, k: int, big_m_factor: float) -> RelaxLive:
    k = min(k, inst.n)
    opt = A.branch_attack(inst.w, inst.p, inst.cap, k, C.LIVE_BUDGET).value
    rel = A.relax_dual_milp(inst.w, inst.p, inst.cap, k, big_m_factor, C.MILP_TIME_LIMIT)
    en = A.relax_enumerate(inst.w, inst.p, inst.cap, k) if inst.n <= C.E4_N_MAX else None
    v_xl = A.value_after(inst.w, inst.p, inst.cap, rel.blocked) if rel.value is not None else None
    tied = tuple(A.value_after(inst.w, inst.p, inst.cap, X) for X in en.sets) if en is not None else ()
    return RelaxLive(opt, rel, en, v_xl, tied)


def verdict_relax(r: RelaxLive, big_m_factor: float) -> tuple[str, str]:
    if r.milp.value is None:
        return "warning", f"**Der Löser hat keinen Wert bewiesen** (Status {r.milp.status}: {r.milp.message}). Das ist kein Ergebnis und kein Beleg für „unzulässig“."
    if r.opt is None:
        return "warning", f"L = {de(r.milp.value)}; der wahre Wert ist nicht gelöst (Knotenbudget), der Vergleich fehlt."
    fac = "" if big_m_factor == 1.0 else f" (Big-M-Faktor {de(big_m_factor, 1)}, nicht der gültige Wert 1)"
    if r.milp.value < r.opt - 1e-6:
        return "error", f"**L = {de(r.milp.value)} liegt unter dem wahren Wert {r.opt}{fac}:** Das darf bei gültigem M nicht passieren."
    if r.milp.value > r.opt + 1e-6:
        text = (f"Die Dualisierung liefert **L = {de(r.milp.value)}**{fac}, der wahre Wert ist **{r.opt}**: L liegt um {de(r.milp.value - r.opt)} darüber, "
                f"der Angreifer rechnet mit einem schwächeren Angriff, als er wählen könnte. Die Löser-Sperrmenge hat den wahren Wert {r.v_xl}")
        text += " (der beste Angriff erreicht ihn)." if r.v_xl == r.opt else f" (schlechter als der beste Angriff {r.opt})."
        if r.tied_true and len(r.tied_true) > 1:
            text += f" {len(r.tied_true)} Mengen haben den Relaxationswert L, ihre wahren Werte liegen zwischen {min(r.tied_true)} und {max(r.tied_true)}: welche der Löser liefert, ist Zufall des Lösers."
        return "warning", text
    return "info", f"Hier fällt L ({de(r.milp.value)}) mit dem wahren Wert {r.opt} zusammen{fac}: Die Relaxation hat auf dieser Instanz keine Lücke."


def verdict_dual_span(cells: list[dict]) -> tuple[str, str]:
    """Spanne über die Zellen einer Familie statt einer Einzelzelle: Anteil mit L > OPT und Anteil mit schlechterer Löser-Sperrmenge (je Zelle)."""
    stats = [M.dual_stats(c) for c in cells if M.dual_stats(c)["N"] > 0]
    if not stats:
        return "warning", "Kein gültiger Lauf in diesen Zellen."
    fam = cells[0]["family"]
    above = [s["L_above"] for s in stats]
    worse = [s["plan_worse"] for s in stats]
    span = lambda xs: f"{pct(min(xs))} bis {pct(max(xs))}" if min(xs) != max(xs) else pct(min(xs))  # noqa: E731
    return "info", (f"**{fam}, über {len(stats)} Zellen (je {stats[0]['N']} Instanzen, n = {min(c['n'] for c in cells)} bis {max(c['n'] for c in cells)}):** L liegt in {span(above)} der Instanzen "
                    f"über OPT; die Sperrmenge des Lösers ist in {span(worse)} schlechter als die exakte. Die Spanne gilt über die Zellen, keine einzelne Zelle steht für die Familie.")


def verdict_dual_cell(cell: dict) -> tuple[str, str]:
    s = M.dual_stats(cell)
    label = f"{cell_label(cell)} ({s['N']} Instanzen)"
    if s["N"] == 0:
        return "warning", f"{label}: kein gültiger Lauf."
    if s["L_below_opt"]:
        return "error", f"{label}: **Achtung: L < OPT in {s['L_below_opt']} Instanzen** (Modellfehler, das darf bei gültigem M nicht passieren)."
    if s["L_above"] == 0 and s["plan_worse"] == 0:
        return "info", f"{label}: L liegt in **0 von {s['N']}** Instanzen über OPT: Die Relaxation hat hier keine Lücke."
    n_above = round(s["L_above"] * s["N"])
    n_worse = round(s["plan_worse"] * s["N"])
    text = (f"{label}: L liegt in **{n_above} von {s['N']}** Instanzen über OPT, im Mittel um {de(s['gap_mean'])} ({de(s['gap_pct_mean'])} % von OPT); "
            f"die Sperrmenge des Lösers ist in **{n_worse} von {s['N']}** schlechter als die exakte (v(x_L) > OPT).")
    if s["L_below_opt"]:
        return "error", text + f" **Achtung: L < OPT in {s['L_below_opt']} Instanzen** (Modellfehler)."
    return "warning" if n_above * 2 > s["N"] else "info", text
