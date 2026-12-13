"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier.

Ein Verdikt ist eine reine Funktion (Art, Text) und bekommt Zeilen, nicht Seeds. Damit prüft der Test die Grenzen und jede genannte Zahl direkt."""

import rki_algorithm as A
import rki_evaluation as ev
from rki_scenario import Instance

INST = Instance((2, 5, 3, 6, 1, 4), (5, 8, 6, 4, 4, 3), 9, "Handbeispiel")


def _analysis(v0=18, opt=12, solved=True, sets=((0, 2),), complete=True, k=2, rules=None):
    rules = rules or {"g1": ev.RuleResult((1, 2), 13, 13 / 12, 5 / 6), "g2": ev.RuleResult((0, 4), 14, 14 / 12, 4 / 6),
                      "g3": ev.RuleResult((2, 4), 13, 13 / 12, 5 / 6), "g4": ev.RuleResult((), 15.5, 15.5 / 12, 2.5 / 6)}
    return ev.Analysis(INST, k, v0, (1, 2, 4), solved, opt if solved else None, 7, sets if solved else (), complete, 15 if complete else None, (1, 3, 4, 5), rules)


# ---------------------------------------------------------------------------------------------------------------- Hauptansicht

def test_verdict_attack_success_nennt_werte_prozent_und_menge():
    kind, text = ev.verdict_attack(_analysis())
    assert kind == "success"
    assert "von 18 auf **12**" in text and "33,3 %" in text and "**{A, C}**" in text and "einzige optimale" in text   # (18 - 12) / 18


def test_verdict_attack_mehrere_gleich_gute_mengen():
    kind, text = ev.verdict_attack(_analysis(v0=5, opt=3, sets=((0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)), k=3))
    assert kind == "success" and "4 gleich gute Sperrmengen" in text and "(alle mit dem Wert 3)" in text


def test_verdict_attack_ohne_aufzaehlung_sagt_das():
    kind, text = ev.verdict_attack(_analysis(complete=False))
    assert kind == "success" and "zählt die App hier nicht" in text


def test_verdict_attack_schwelle_wert_gleich_ohne_angriff_ist_wirkungslos():
    kind, text = ev.verdict_attack(_analysis(v0=12, opt=12))
    assert kind == "info" and "ändert hier nichts" in text and "erreicht der Lkw 12" in text
    assert ev.verdict_attack(_analysis(v0=13, opt=12))[0] == "success"        # ein Punkt Unterschied genügt


def test_verdict_attack_nicht_geloest_ist_kein_wert():
    kind, text = ev.verdict_attack(_analysis(solved=False))
    assert kind == "warning" and "Nicht gelöst" in text and "20 000" in text and "kein Ergebnis" in text


def test_verdict_rules_zahlen_und_bester():
    kind, text = ev.verdict_rules(_analysis())
    assert kind == "info"
    assert "g1 0,83, g2 0,67, g3 0,83, g4 0,42" in text and "Am nächsten kommt g3" in text      # Gleichstand g1 = g3: g3 gewinnt den Vergleich
    assert "Keine der Regeln g1 bis g3 erreicht den Wert des besten Angriffs (12)" in text


def test_verdict_rules_regel_trifft_das_optimum():
    rules = {"g1": ev.RuleResult((1, 2), 13, 13 / 12, 5 / 6), "g2": ev.RuleResult((0, 2), 12, 1.0, 1.0), "g3": ev.RuleResult((0, 2), 12, 1.0, 1.0), "g4": ev.RuleResult((), 15, 1.25, 0.5)}
    text = ev.verdict_rules(_analysis(rules=rules))[1]
    assert "Genau den Wert des besten Angriffs (12) erreicht g2, g3." in text


def test_verdict_rules_ohne_schaden_und_nicht_geloest():
    kind, text = ev.verdict_rules(_analysis(v0=12, opt=12))
    assert kind == "info" and "Nenner 0" in text
    assert "keinen Schadensanteil" in ev.verdict_rules(_analysis(solved=False))[1]


def test_verdict_own_zweige():
    a = _analysis()
    keine = ev.own_attack(INST, ())
    assert keine.value == 18 and "Keine Sperrmenge gewählt: Der Lkw erreicht 18 (Ladung {B, C, E})" in ev.verdict_own(a, keine)[1]
    best = ev.own_attack(INST, (0, 2))
    assert ev.verdict_own(a, best)[0] == "success" and "genau den Wert des besten Angriffs" in ev.verdict_own(a, best)[1]
    wirkungslos = ev.own_attack(INST, (3,))               # D sperren: D liegt nicht in der Ladung, Wert bleibt 18
    kind, text = ev.verdict_own(a, wirkungslos)
    assert kind == "info" and "keine Wirkung" in text and "Der beste Angriff erreicht 12" in text
    mittel = ev.own_attack(INST, (1,))                    # B sperren: Wert 15
    assert "erreicht 15 (ohne Angriff 18); der beste Angriff erreicht 12" in ev.verdict_own(a, mittel)[1]
    assert "Vergleich fehlt" in ev.verdict_own(_analysis(solved=False), mittel)[1]


# ---------------------------------------------------------------------------------------------------------------- Experiment 1

def _greedy_cell(rows, family="stark korreliert", n=16, k=4):
    """rows: (v0, opt, g1, g2, g3, g4, solved); die Spalten für Gleichstand nach Index und Zufallsordnung sind gleich."""
    cell = {"family": family, "n": n, "k": k, "count": len(rows), "v0": [], "opt": [], "nodes": [], "solved": []}
    for col in ("g1_idx", "g1_zuf", "g2_idx", "g2_zuf", "g3_idx", "g3_zuf", "g4"):
        cell[col] = []
    for v0, opt, g1, g2, g3, g4, s in rows:
        cell["v0"].append(v0), cell["opt"].append(opt), cell["nodes"].append(10), cell["solved"].append(s)
        for col, g in (("g1", g1), ("g2", g2), ("g3", g3)):
            cell[col + "_idx"].append(g), cell[col + "_zuf"].append(g)
        cell["g4"].append(g4)
    return cell


def test_verdict_rules_cell_zahlen_und_gegenlage():
    # Instanz 1: v0 20, opt 10: g1 18 (Anteil 0,2), g2 12 (0,8), g3 11 (0,9); Instanz 2: v0 10, opt 10 (kein Schaden); Instanz 3 nicht gelöst
    cell = _greedy_cell([(20, 10, 18, 12, 11, 15, 1), (10, 10, 10, 10, 10, 10, 1), (30, -1, 30, 30, 30, 30, 0)])
    kind, text = ev.verdict_rules_cell(cell, "index", "eingefroren, 3 Instanzen")
    assert kind == "info"
    assert "2 Instanzen, davon 1 mit Schaden" in text and "g1 **0,20**" in text and "g2 **0,80**" in text and "g3 **0,90**" in text and "g4 (zufällig) **0,50**" in text
    assert "in 50 % der Instanzen genau" in text           # g3 trifft in Instanz 2 (10 = 10), in Instanz 1 nicht
    assert "1 Instanzen waren nicht gelöst" in text
    assert "Gegenlage" not in text


def test_verdict_rules_cell_gegenlage_g3_unter_g2_und_g1_trifft_nichts():
    cell = _greedy_cell([(20, 10, 20, 14, 17, 18, 1)])      # g1 Anteil 0; g2 0,6; g3 0,3
    text = ev.verdict_rules_cell(cell, "zufall", "live")[1]
    assert "**Gegenlage:** g3 liegt hier unter g2" in text and "g1 (größter Erlös) trifft hier fast nichts" in text
    ok = ev.verdict_rules_cell(_greedy_cell([(20, 10, 12, 12, 11, 12, 1)]), "zufall", "live")[1]     # g1 Anteil 0,8, g3 0,9
    assert "Gegenlage" not in ok and "trifft hier fast nichts" not in ok


def test_verdict_rules_cell_wirkungslos_und_nichts_geloest():
    kind, text = ev.verdict_rules_cell(_greedy_cell([(10, 10, 10, 10, 10, 10, 1)] * 3, "Teilsumme", 20, 5), "index", "eingefroren")
    assert kind == "info" and "**0 von 3**" in text and "wirkungslos" in text
    kind, text = ev.verdict_rules_cell(_greedy_cell([(10, -1, 10, 10, 10, 10, 0)]), "index", "live")
    assert kind == "warning" and "keine Instanz gelöst" in text


def test_rule_stats_waehlt_die_spalten_nach_dem_gleichstandsbruch():
    cell = _greedy_cell([(20, 10, 18, 12, 11, 15, 1)])
    cell["g1_zuf"] = [14]
    assert ev.rule_stats(cell, "index")["g1"]["share"] == 0.2 and ev.rule_stats(cell, "zufall")["g1"]["share"] == 0.6


# ---------------------------------------------------------------------------------------------------------------- Experiment 2

def _rows(solved=True, value=12, rounds=5):
    return A.RowsResult(value if solved else None, rounds, tuple(), solved, "Status 0 (Löser meldet optimal)" if solved else "Rundengrenze", 0.1)


def test_verdict_methods_gleiche_werte_und_einheiten():
    m = ev.MethodsLive(6, 2, 12, 15, True, 12, 7, True, _rows())
    kind, text = ev.verdict_methods(m)
    assert kind == "success" and "denselben Wert **12**" in text
    assert "**15 DP**" in text and "**7 Knoten**" in text and "**5 Runden**" in text and "nicht addiert" in text


def test_verdict_methods_verschiedene_werte_sind_ein_fehler():
    kind, text = ev.verdict_methods(ev.MethodsLive(6, 2, 12, 15, True, 11, 7, True, None))
    assert kind == "error" and "Aufzählung 12, Verzweigung 11" in text and "Fehler" in text


def test_verdict_methods_ausstiege():
    kind, text = ev.verdict_methods(ev.MethodsLive(16, 4, None, 1820, False, None, 20000, False, None))
    assert kind == "warning" and "Kein Verfahren hat einen Wert" in text and "nicht gerechnet" in text and "Budget erreicht, nicht gelöst" in text
    kind, text = ev.verdict_methods(ev.MethodsLive(12, 3, 9, 220, True, 9, 40, True, _rows(solved=False, rounds=400)))
    assert kind == "success" and "nicht gelöst nach 400 Runden (Rundengrenze)" in text and "Alle gerechneten Verfahren (Aufzählung, Verzweigung)" in text
    assert "nicht live gerechnet (n = 16 über 12" in ev.verdict_methods(ev.MethodsLive(16, 4, 9, 1820, True, 9, 40, True, None))[1]


def _mstat(ratio, rounds, nodes, N=20, dev_rows=0, dev_bb=0):
    return {"N": N, "dev_rows": dev_rows, "dev_bb": dev_bb, "sec_ratio": ratio, "rounds_median": rounds, "nodes_median": nodes}


def test_verdict_methods_cells_zaehlt_abweichungen_und_spanne():
    kind, text = ev.verdict_methods_cells([_mstat(400.4, 12, 40), _mstat(2999.6, 30, 20, dev_rows=1), _mstat(1000, 5, 5)])
    assert kind == "info" and "In 3 Zellen mit zusammen 60 Instanzen" in text and "in **1** Fällen" in text
    assert "400- bis 3 000-Fache" in text and "In 2 von 3 Zellen liegt der Median der Runden nicht über dem Median der Knoten" in text


# ---------------------------------------------------------------------------------------------------------------- Experiment 3

def _tail_cell(family, n, nodes, solved=None, k=None):
    solved = solved or [1] * len(nodes)
    return {"family": family, "n": n, "k": k or n // 4, "count": len(nodes), "nodes": nodes, "solved": solved}


def test_tail_over_budget_zaehlt_nicht_geloeste_mit():
    cell = _tail_cell("schwach korreliert", 32, [100, 20000, 20001, 300000], [1, 1, 1, 0])
    assert ev.tail_over_budget(cell, 20000) == 2 and ev.tail_over_budget(cell, 100) == 3 and ev.tail_over_budget(cell, 300000) == 1


def test_verdict_tail_zwei_familien():
    unk = _tail_cell("unkorreliert", 40, [10, 20, 30, 40, 5000])
    schw = _tail_cell("schwach korreliert", 40, [1000, 300000, 300000, 300000], [1, 0, 0, 0])
    kind, text = ev.verdict_tail(unk, schw)
    assert kind == "warning" and "Median 30" in text and "0 nicht gelöst" in text and "3 nicht gelöst" in text and "„n = 40 ist schnell“ gilt nur mit Erlösfamilie" in text
    assert "Median mindestens" in text


def test_verdict_family_ratio_nennt_alle_familien_und_den_faktor():
    cells = {f: _tail_cell(f, 24, [m] * 3, k=6) for f, m in (("unkorreliert", 100), ("schwach korreliert", 1500), ("stark korreliert", 8000), ("Teilsumme", 500))}
    kind, text = ev.verdict_family_ratio(cells)
    assert kind == "info" and "n = 24, k = 6" in text and "100 (unkorreliert, 3 Instanzen)" in text and "8 000 (stark korreliert, 3 Instanzen)" in text
    assert "Zwischen unkorreliert und stark korreliert liegt der Faktor 80" in text
    assert "der Faktor gilt für diese Verzweigung" in text and "ob er bei anderer Suchreihenfolge oder Schranke bleibt, ist nicht gemessen" in text and "das Verhältnis ist die Aussage" not in text
    del cells["Teilsumme"]
    assert "nicht alle vier Familien" in ev.verdict_family_ratio(cells)[1]


def test_verdict_growth_faktor_je_vier_auftraege_und_kein_beleg_fuer_sigma2():
    cells = {f"s|{n}": _tail_cell("schwach korreliert", n, [m] * 5, k=n // 4) for n, m in ((24, 100), (28, 400), (32, 1200))}
    kind, text = ev.verdict_growth(cells)
    assert kind == "info" and "Faktor 4,0, 3,0 (n = 24 bis 32)" in text and "weder ablesen noch widerlegen" in text and "kein Beleg für Σ₂ᵖ" in text
    assert "je 4 zusätzliche Aufträge (bei gleichzeitig wachsendem k = n ÷ 4) um den Faktor" in text
    assert "Bei n =" not in text                                   # die größte Zelle ist gelöst: kein Satz über nicht gelöste Instanzen
    cells["x"] = _tail_cell("schwach korreliert", 36, [300000, 300000, 5, 300000], [0, 0, 1, 0], k=9)
    assert "Bei n = 36 sind 3 von 4 Instanzen nach 300 000 Knoten nicht gelöst." in ev.verdict_growth(cells)[1]
    zensiert = {"a": _tail_cell("schwach korreliert", 36, [300000] * 3, [0] * 3, 9)}
    assert "zu wenige gelöste Mediane" in ev.verdict_growth(zensiert)[1]


# ---------------------------------------------------------------------------------------------------------------- Experiment 4

def _relax(value, opt, v_xl=13, tied=(), status=0, message="ok"):
    return ev.RelaxLive(opt, A.RelaxResult(value, (1, 2), status, message), None, v_xl, tuple(tied))


def test_verdict_relax_zweige():
    kind, text = ev.verdict_relax(_relax(40 / 3, 12), 1.0)
    assert kind == "warning" and "L = 13,33" in text and "um 1,33 darüber" in text and "wahren Wert 13 (schlechter als der beste Angriff 12)" in text
    assert "Big-M-Faktor" not in text
    assert "(der beste Angriff erreicht ihn)" in ev.verdict_relax(_relax(40 / 3, 12, v_xl=12), 1.0)[1]
    assert "2 Mengen haben den Relaxationswert L, ihre wahren Werte liegen zwischen 12 und 14" in ev.verdict_relax(_relax(40 / 3, 12, tied=(12, 14)), 1.0)[1]
    kind, text = ev.verdict_relax(_relax(12.0, 12), 1.0)
    assert kind == "info" and "keine Lücke" in text
    kind, text = ev.verdict_relax(_relax(11.0, 12), 1.0)
    assert kind == "error" and "liegt unter dem wahren Wert 12" in text
    assert "Big-M-Faktor 0,4, nicht der gültige Wert 1" in ev.verdict_relax(_relax(15.5, 12), 0.4)[1]
    kind, text = ev.verdict_relax(_relax(None, 12, status=1, message="Zeitgrenze"), 1.0)
    assert kind == "warning" and "Status 1: Zeitgrenze" in text and "kein Beleg für „unzulässig“" in text
    assert "Knotenbudget" in ev.verdict_relax(_relax(13.0, None), 1.0)[1]


def _dual_cell(L, opt, v_xl, status=None, family="unkorreliert", n=12, k=3):
    c = len(L)
    return {"family": family, "n": n, "k": k, "count": c, "opt": opt, "opt_solved": [1] * c, "L": L, "milp_status": status or [0] * c, "v_xL": v_xl,
            "enum_L": [], "enum_ties": [], "enum_min_true": [], "enum_max_true": [], "L_m04": [], "L_m100": []}


def test_verdict_dual_cell_zahlen_und_schwelle():
    cell = _dual_cell([14.0, 10.0, 12.5, 20.0], [12, 10, 12, 18], [13, 10, 12, 18])      # L > OPT in 3 von 4, Lücken 2, 0, 0,5, 2
    kind, text = ev.verdict_dual_cell(cell)
    assert kind == "warning" and "**3 von 4**" in text and "im Mittel um 1,12" in text and "**1 von 4**" in text      # Mittel 4,5 / 4
    assert ev.verdict_dual_cell(_dual_cell([14.0, 10.0, 10.5, 12.0], [12, 10, 10, 12], [12, 10, 10, 12]))[0] == "info"      # genau die Hälfte (2 von 4): nicht mehr als die Hälfte
    kind, text = ev.verdict_dual_cell(_dual_cell([12.0, 10.0], [12, 10], [12, 10]))
    assert kind == "info" and "**0 von 2**" in text and "keine Lücke" in text
    kind, text = ev.verdict_dual_cell(_dual_cell([11.0, 10.0], [12, 10], [12, 10]))
    assert kind == "error" and "L < OPT in 1 Instanzen" in text
    assert ev.verdict_dual_cell(_dual_cell([-1.0], [12], [-1], status=[4]))[0] == "warning"


def test_verdict_dual_span_ueber_die_zellen():
    c1 = _dual_cell([14.0, 10.0, 12.5, 20.0], [12, 10, 12, 18], [13, 10, 12, 18])           # L > OPT in 3 von 4 (75 %), schlechter in 1 von 4 (25 %)
    c2 = _dual_cell([13.0, 11.0, 12.0, 20.0], [12, 10, 12, 18], [12, 12, 12, 19], n=16, k=4)  # L > OPT in 3 von 4 (75 %), schlechter in 2 von 4 (50 %)
    kind, text = ev.verdict_dual_span([c1, c2])
    assert kind == "info" and "über 2 Zellen (je 4 Instanzen, n = 12 bis 16)" in text and "in 75 % der Instanzen über OPT" in text and "in 25 % bis 50 % schlechter" in text
    assert "in 25 % schlechter" in ev.verdict_dual_span([c1])[1]
    assert ev.verdict_dual_span([_dual_cell([-1.0], [12], [-1], status=[4])])[0] == "warning"


def test_formate():
    assert ev.de(1.005, 2) in ("1,00", "1,01") and ev.de(3.0, 1) == "3,0"
    assert ev.zahl(1234567) == "1 234 567" and ev.pct(0.3333, 1) == "33,3 %" and ev.names((0, 2)) == "{A, C}" and ev.names(()) == "{}"
