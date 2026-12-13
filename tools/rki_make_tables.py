"""Erzeuger der eingefrorenen Tabellen (rki_frozen.json) der Demo „Rucksack-Interdiktion“.

Entscheidungskriterien, VOR dem Lauf festgelegt (siehe README, „Befunde und Korrekturen“):
  * Wahrheit ist die Aufzählung aller Sperrmengen (ein DP je Menge); Verzweigung und Zeilenerzeugung müssen sie in jeder Instanz treffen (Abweichung = Fehler).
  * Knoten (gelöste Folger-DP), DP der Aufzählung (C(n, k)), Runden (Master-MILP = DP = Zeilen) und Sekunden sind verschiedene Zähleinheiten und werden nie addiert.
  * Abbruch der Verzweigung nach Knoten (Budget 300 000), nicht nach Zeit; nicht gelöste Instanzen zählen mit dem Budget als untere Schranke.
  * Eine Kernaussage der README gilt nur, wenn sie in ALLEN Zellen des genannten Bereichs hält; sonst wird die Aussage geändert, nicht die Messung.
  * Die Dualisierung gilt als "zu gut/zu hoch" nur, wenn L > OPT in der Mehrheit der Instanzen der Zelle liegt; L < OPT wäre ein Modellfehler.
  * Messung und Abstimmung getrennt: Zufalls-Seeds je Tabelle eigene Basis (rki_constants.SEED_BASE); das Big-M (M = p_i gültig, 0,4 · p_i und 100 · p_i als
    Vergleich) wird nicht abgestimmt, sondern als Regler gezeigt.

Aufruf (im Demo-Ordner, mit dem Python des Test-venv, OMP_NUM_THREADS=1):
  python tools/rki_make_tables.py run <tail|greedy|methods|dual>   rechnet alle Zellen, die in rki_frozen.json noch fehlen (fortsetzbar, speichert nach jeder Zelle)
  python tools/rki_make_tables.py check                            rechnet die ersten Instanzen kleiner Zellen neu und vergleicht sie mit der Datei (Exit 1 bei Abweichung)
  python tools/rki_make_tables.py summary                          druckt alle Kennzahlen als Markdown-Tabellen (Arbeitsansicht)
  python tools/rki_make_tables.py readme                           druckt die Zeilen der README-Tabellen (tests/test_claims.py prüft sie wörtlich gegen die README)
"""

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

import rki_constants as C  # noqa: E402
import rki_measure as M  # noqa: E402

CHECK_SAMPLE = 4   # Instanzen je Zelle bei --check
SOLVER_DEPENDENT = ("rows_rounds", "v_xL")   # hängen an der Wahl des Lösers (HiGHS) bei Gleichständen im Master bzw. in der Relaxation


def cells_of(table: str):
    if table == "tail":
        return [(f, n, M.k_of(n), cnt) for f, n, cnt in C.TAIL_CELLS]
    if table == "greedy":
        return [(f, n, k, C.GREEDY_INSTANCES) for f in C.FAMILIES for n, k in C.GREEDY_SIZES]
    if table == "methods":
        return [(f, n, M.k_of(n), cnt) for f, n, cnt in C.METHODS_CELLS]
    if table == "dual":
        return [(f, n, M.k_of(n), C.DUAL_INSTANCES) for f in C.FAMILIES for n in C.DUAL_SIZES[f]]
    raise SystemExit(f"unbekannte Tabelle {table}")


def compute(table: str, family: str, n: int, k: int, count: int, first: int = 0) -> dict:
    if table == "tail":
        return M.measure_tail(family, n, count, k, first=first)
    if table == "greedy":
        return M.measure_greedy(family, n, k, count, first=first)
    if table == "methods":
        return M.measure_methods(family, n, count, k, first=first)
    return M.measure_dual(family, n, count, k, first=first)


def run(table: str) -> None:
    data = M.load_frozen()
    data.setdefault(table, {})
    for family, n, k, count in cells_of(table):
        key = M.cell_key(family, n, k)
        if key in data[table]:
            continue
        t0 = time.perf_counter()
        data[table][key] = compute(table, family, n, k, count)
        M.save_frozen(data)
        print(f"{table} {key}: {count} Instanzen in {time.perf_counter() - t0:.0f} s", flush=True)
    print("fertig", table)


def check() -> int:
    data = M.load_frozen()
    bad = 0
    # Nur die schnellen Zellen: kleine n, wenige Instanzen; verglichen werden alle ganzzahligen Listen (Sekunden und Gleitkommawerte nicht).
    for table in ("tail", "greedy", "methods", "dual"):
        for family, n, k, count in cells_of(table):
            key = M.cell_key(family, n, k)
            if key not in data.get(table, {}):
                print(f"FEHLT {table} {key}")
                bad += 1
                continue
            if n > 20 or (table == "methods" and n > 12) or (table == "dual" and n > 20):
                continue
            fresh = compute(table, family, n, k, min(CHECK_SAMPLE, count))
            frozen = data[table][key]
            for col, vals in fresh.items():
                if not isinstance(vals, list) or col in ("sec", "bb_sec", "rows_sec", "milp_sec") or (vals and isinstance(vals[0], float)):
                    continue
                if col in SOLVER_DEPENDENT:    # Löser-Wahl bei Gleichständen: nur ein Band (Runden), die Sperrmenge des Lösers gar nicht
                    if col == "rows_rounds" and not all(0.5 * a - 2 <= b <= 2 * a + 2 for a, b in zip(frozen[col][:len(vals)], vals)):
                        print(f"ABWEICHUNG {table} {key} Spalte {col}: {frozen[col][:len(vals)]} gegen neu {vals} (außerhalb des Bandes)")
                        bad += 1
                    continue
                if frozen[col][:len(vals)] != vals:
                    print(f"ABWEICHUNG {table} {key} Spalte {col}: {frozen[col][:len(vals)]} gegen neu {vals}")
                    bad += 1
    print("check:", "ohne Abweichung" if not bad else f"{bad} Abweichungen")
    return 1 if bad else 0


def fmt(x, d=2):
    return "-" if x is None else f"{x:.{d}f}"


def summary() -> None:
    data = M.load_frozen()
    print("## Knotenzahl der Verzweigung (tail)")
    print("| Familie | n | k | N | Median | 90 % | 99 % | Maximum | nicht gelöst bei 300 000 | Anteil über 20 000 |\n|---|---|---|---|---|---|---|---|---|---|")
    for key, cell in data.get("tail", {}).items():
        s = M.tail_stats(cell)
        c = lambda tag: f"{'≥ ' if s[tag + '_censored'] else ''}{s[tag]}"  # noqa: E731
        print(f"| {cell['family']} | {cell['n']} | {cell['k']} | {s['N']} | {c('median')} | {c('p90')} | {c('p99')} | {c('max')} | {s['unsolved']} | {fmt(s['over_live'])} |")
    print("\n## Angriffsregeln (greedy), Schadensanteil Mittel; Anteil optimal; schlechtestes Verhältnis")
    print("| Familie | n | k | N gelöst | Instanzen mit Schaden | Regel | Gleichstand nach Index | Gleichstand Zufallsordnung | Anteil optimal (Index) | schlechtestes Verhältnis |\n|---|---|---|---|---|---|---|---|---|---|")
    for key, cell in data.get("greedy", {}).items():
        for rule in ("g1", "g2", "g3", "g4"):
            a = M.greedy_stats(cell, rule, "idx")
            b = M.greedy_stats(cell, rule, "zuf") if rule != "g4" else a
            print(f"| {cell['family']} | {cell['n']} | {cell['k']} | {a['N']} | {a['with_damage']} | {rule} | {fmt(a['share'], 3)} | {fmt(b['share'], 3)} | {fmt(a['optimal'])} | {fmt(a['worst_ratio'], 3)} |")
    print("\n## Drei exakte Verfahren (methods)")
    print("| Familie | n | k | N | DP Aufzählung | Runden Median (Max) | Knoten Median (Max) | nicht gelöst (Zeilenerz.) | Abweichungen Zeilenerz. / Verzweigung | Sekunden Zeilenerz. Median [Max] | Sekunden Verzweigung Median | Verhältnis der Mediane | Runden ≤ Knoten |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for key, cell in data.get("methods", {}).items():
        s = M.methods_stats(cell)
        print(f"| {cell['family']} | {cell['n']} | {cell['k']} | {s['N']} | {s['dp_enum']} | {s['rounds_median']:g} ({s['rounds_max']}) | {s['nodes_median']:g} ({s['nodes_max']}) | {s['rows_unsolved']} | "
              f"{s['dev_rows']} / {s['dev_bb']} | {s['rows_sec_median']:.3f} [{s['rows_sec_max']:.1f}] | {s['bb_sec_median']:.5f} | {s['sec_ratio']:.0f} | {s['rounds_le_nodes']} von {s['N']} |")
    print("\n## Dualisierung der Relaxation (dual)")
    print("| Familie | n | k | N | L > OPT | Lücke L - OPT Mittel / Max | in % von OPT (Mittel) | v(x_L) > OPT | Lücke Plan Mittel / Max | Aufzählung: L stimmt | Gleichstände | Spannweite | Big-M 0,4 ändert L | Big-M 100 ändert L | nicht bewiesen |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for key, cell in data.get("dual", {}).items():
        s = M.dual_stats(cell)
        en = f"{s['enum_match']} von {s['enum_N']}" if "enum_match" in s else "-"
        ties = f"{s['ties']} von {s['enum_N']}" if "ties" in s else "-"
        spread = f"{s['tie_spread']} von {s['enum_N']}" if "tie_spread" in s else "-"
        m04 = f"{s['m04_changes']} von {s['enum_N']}" if "m04_changes" in s else "-"
        m100 = f"{s['m100_changes']} von {s['enum_N']}" if "m100_changes" in s else "-"
        print(f"| {cell['family']} | {cell['n']} | {cell['k']} | {s['N']} | {fmt(s['L_above'])} | {fmt(s['gap_mean'])} / {fmt(s['gap_max'], 1)} | {fmt(s['gap_pct_mean'])} | {fmt(s['plan_worse'])} | "
              f"{fmt(s['plan_mean'])} / {s['plan_max']} | {en} | {ties} | {spread} | {m04} | {m100} | {s['failed']} |")


def readme_tables(data: dict | None = None) -> dict[str, list[str]]:
    """Zeilen der README-Tabellen, ausschließlich aus den eingefrorenen Listen berechnet. tests/test_claims.py prüft, dass jede Zeile wörtlich in der README steht."""
    import rki_evaluation as ev
    data = M.load_frozen() if data is None else data
    out: dict[str, list[str]] = {"tail": [], "greedy": [], "methods": [], "dual": []}
    for family, n, k, _ in cells_of("tail"):
        c = data["tail"][M.cell_key(family, n, k)]
        s = M.tail_stats(c)
        q = lambda tag: ("≥ " if s[tag + "_censored"] else "") + ev.zahl(s[tag])  # noqa: E731
        out["tail"].append(f"| {family} | {n} | {k} | {s['N']} | {q('median')} | {q('p90')} | {q('p99')} | {q('max')} | {s['unsolved']} | {ev.pct(s['over_live'])} |")
    for family, n, k, _ in cells_of("greedy"):
        c = data["greedy"][M.cell_key(family, n, k)]
        st = {r: M.greedy_stats(c, r, "idx") for r in ("g1", "g2", "g3", "g4")}
        g3z = M.greedy_stats(c, "g3", "zuf")
        sh = lambda x: "–" if x is None else ev.de(x)  # noqa: E731
        out["greedy"].append(f"| {family} | {n} | {k} | {st['g1']['with_damage']} von {st['g1']['N']} | {sh(st['g1']['share'])} | {sh(st['g2']['share'])} | {sh(st['g3']['share'])} | "
                             f"{sh(g3z['share'])} | {sh(st['g4']['share'])} | {ev.pct(st['g3']['optimal'])} |")
    for family, n, k, _ in cells_of("methods"):
        c = data["methods"][M.cell_key(family, n, k)]
        s = M.methods_stats(c)
        out["methods"].append(f"| {family} | {n} | {k} | {s['N']} | {ev.zahl(s['dp_enum'])} | {ev.gnum(s['rounds_median'])} ({s['rounds_max']}) | {ev.gnum(s['nodes_median'])} ({s['nodes_max']}) | "
                              f"{s['dev_rows'] + s['dev_bb']} | {ev.zahl(round(s['sec_ratio']))} |")
    for family, n, k, _ in cells_of("dual"):
        c = data["dual"][M.cell_key(family, n, k)]
        s = M.dual_stats(c)
        out["dual"].append(f"| {family} | {n} | {k} | {s['N']} | {ev.pct(s['L_above'])} | {ev.de(s['gap_mean'])} ({ev.de(s['gap_pct_mean'])} %) | {ev.pct(s['plan_worse'])} |")
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "run" and len(sys.argv) > 2:
        run(sys.argv[2])
    elif cmd == "check":
        sys.exit(check())
    elif cmd == "summary":
        summary()
    elif cmd == "readme":
        for name, rows in readme_tables().items():
            print(f"\n## {name}")
            print("\n".join(rows))
    else:
        print(__doc__)
        sys.exit(2)
