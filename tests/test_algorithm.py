"""Kern gegen Handrechnung: das Handbeispiel (sechs Aufträge), Randfälle, Zählidentitäten und die Löser-Fallen.

Handbeispiel: Aufträge A bis F mit Ladevolumen 2 5 3 6 1 4 und Erlös 5 8 6 4 4 3, der Lkw fasst 9, höchstens k = 2 Aufträge fallen weg. Alle Zahlen unten sind
von Hand nachgerechnet (jede Teilmenge von höchstens zwei gesperrten Aufträgen, 15 Paare)."""

import itertools
from fractions import Fraction
from math import comb

import pytest

import rki_algorithm as A
from conftest import random_small
from rki_rng import SplitMix64

A_, B_, C_, D_, E_, F_ = range(6)
PAIRS = {(0, 1): 13, (0, 2): 12, (0, 3): 18, (0, 4): 14, (0, 5): 18, (1, 2): 13, (1, 3): 15, (1, 4): 14, (1, 5): 15,
         (2, 3): 17, (2, 4): 13, (2, 5): 17, (3, 4): 14, (3, 5): 18, (4, 5): 14}
SINGLE = {0: 18, 1: 15, 2: 17, 3: 18, 4: 14, 5: 18}


def _hand(hand):
    return hand.w, hand.p, hand.cap


def test_beste_ladung_ohne_angriff_ist_B_C_E_mit_erloes_18(hand):
    w, p, cap = _hand(hand)
    assert A.follower_dp(w, p, cap, range(6)) == (18, (B_, C_, E_))   # Volumen 5 + 3 + 1 = 9, Erlös 8 + 6 + 4 = 18, die einzige Ladung mit 18


def test_wert_nach_wegnahme_eines_auftrags(hand):
    w, p, cap = _hand(hand)
    assert {i: A.value_after(w, p, cap, (i,)) for i in range(6)} == SINGLE


def test_wert_nach_wegnahme_zweier_auftraege_alle_15_paare(hand):
    w, p, cap = _hand(hand)
    assert {X: A.value_after(w, p, cap, X) for X in itertools.combinations(range(6), 2)} == PAIRS


def test_bester_angriff_ist_A_C_mit_wert_12_und_eindeutig(hand):
    w, p, cap = _hand(hand)
    e = A.enumerate_attacks(w, p, cap, 2)
    assert (e.value, e.sets, e.dp_calls) == (12, ((A_, C_),), comb(6, 2))
    assert A_ not in (B_, C_, E_)   # der beste Angriff trifft auch den Auftrag A, der in der ersten Ladung gar nicht steckt


def test_ein_einzelner_schlag_erreicht_den_wert_des_doppelschlags_nicht(hand):
    w, p, cap = _hand(hand)
    assert min(SINGLE.values()) == 14 > 12


def test_regeln_g1_g2_g3_von_hand(hand):
    w, p, cap = _hand(hand)
    order = A.tie_order(6, False, 1)
    g1, g2, g3 = (r(w, p, cap, 2, order) for r in (A.attack_g1, A.attack_g2, A.attack_g3))
    assert (g1, A.value_after(w, p, cap, g1)) == ((B_, C_), 13)      # die zwei größten Erlöse 8 und 6
    assert (g2, A.value_after(w, p, cap, g2)) == ((A_, E_), 14)      # Erlös je Volumen: E 4, A 2,5, C 2
    assert (g3, A.value_after(w, p, cap, g3)) == ((C_, E_), 13)      # Schritt 1 sperrt E (14), Schritt 2 C
    assert all(A.value_after(w, p, cap, g) > 12 for g in (g1, g2, g3))


def test_g3_schritt_1_werte_der_ladung(hand):
    w, p, cap = _hand(hand)
    assert {i: SINGLE[i] for i in (B_, C_, E_)} == {1: 15, 2: 17, 4: 14}   # nach Sperren von B, C, E: der kleinste Wert gehört E


def test_verzweigung_findet_12_mit_7_knoten_und_dieselbe_menge(hand):
    w, p, cap = _hand(hand)
    r = A.branch_attack(w, p, cap, 2)
    assert (r.value, r.solved, r.nodes) == (12, True, 7)
    assert r.blocked == (A_, C_)
    assert r.nodes < comb(6, 2) + 1   # weniger gelöste DP als die Aufzählung (15)


def test_zeilenerzeugung_findet_12_und_jede_zeile_ist_gueltig(hand):
    w, p, cap = _hand(hand)
    r = A.rows_attack(w, p, cap, 2)
    assert (r.value, r.solved) == (12, True)
    assert 3 <= r.rounds <= 8 and len(r.rows) == r.rounds     # HiGHS wählt bei Gleichständen im Master; 5 Runden gemessen, ein Band genügt
    assert r.rows[0] == (B_, C_, E_)                           # die erste Zeile ist die beste Ladung ohne Angriff
    assert all(A.row_is_valid(w, p, cap, 2, P) for P in r.rows)


def test_dualisierung_der_relaxation_40_drittel_bei_B_C(hand):
    w, p, cap = _hand(hand)
    rel = A.relax_enumerate(w, p, cap, 2)
    assert (rel.value, rel.sets) == (Fraction(40, 3), ((B_, C_),))     # nach {B, C}: frei A, D, E, F; der Dantzig-Wert wird im nächsten Test von Hand gerechnet
    m = A.relax_dual_milp(w, p, cap, 2)
    assert m.status == 0 and abs(m.value - 40 / 3) < 1e-6 and m.blocked == (B_, C_)
    assert A.value_after(w, p, cap, m.blocked) == 13 > 12              # der Plan der Relaxation ist als Angriff schlechter als der beste


def test_dantzig_wert_nach_B_C_von_hand(hand):
    w, p, cap = _hand(hand)
    # frei: A (2/5), D (6/4), E (1/4), F (4/3); nach Erlös je Volumen: E 4, A 2,5, F 0,75, D 0,667. Auffüllen bis 9: E (1) + A (2) = 3, Rest 6: F (4) -> 7, Rest 2: D zu 2/6.
    assert A.dantzig_value(w, p, cap, [A_, D_, E_, F_]) == 4 + 5 + 3 + Fraction(4 * 2, 6)
    assert A.dantzig_value(w, p, cap, [A_, D_, E_, F_]) == Fraction(40, 3)


def test_big_m_100_aendert_den_wert_nicht_und_0_4_schneidet_ab(hand):
    w, p, cap = _hand(hand)
    base = A.relax_dual_milp(w, p, cap, 2).value
    assert abs(A.relax_dual_milp(w, p, cap, 2, big_m_factor=100.0).value - base) < 1e-6
    assert A.relax_dual_milp(w, p, cap, 2, big_m_factor=0.4).value > base + 1e-6     # zu kleines M schneidet gültige Lösungen ab: L steigt


def test_das_ausgleichszertifikat_fuer_wert_12(hand):
    """Wer „Wert höchstens 12“ behauptet, nennt X = {A, C}; der Prüfer muss ALLE Ladungen der übrigen Aufträge kennen (∃∀-Form, kein Zertifikat im NP-Sinn)."""
    w, p, cap = _hand(hand)
    rest = [B_, D_, E_, F_]
    feasible = [S for r in range(5) for S in itertools.combinations(rest, r) if sum(w[i] for i in S) <= cap]
    assert len(feasible) == 9 and max(sum(p[i] for i in S) for S in feasible) == 12
    falsch = [S for r in range(5) for S in itertools.combinations([A_, C_, E_, F_], r) if sum(w[i] for i in S) <= cap]   # falsche Behauptung: X = {B, D}
    assert max(sum(p[i] for i in S) for S in falsch) > 12


def test_vier_gleiche_auftraege_wert_eindeutig_menge_nicht(equal4):
    e = A.enumerate_attacks(equal4.w, equal4.p, equal4.cap, 3)
    assert e.value == 3 and len(e.sets) == 4 and e.dp_calls == comb(4, 3)
    assert A.branch_attack(equal4.w, equal4.p, equal4.cap, 3).value == 3


# ---------------------------------------------------------------------------------------------------------------- Randfälle

def test_k_null_und_alle_weg(small_instances):
    for w, p, cap in small_instances[:60]:
        v0 = A.value_after(w, p, cap, ())
        assert A.enumerate_attacks(w, p, cap, 0).value == v0 == A.branch_attack(w, p, cap, 0).value
        assert A.value_after(w, p, cap, range(len(w))) == 0
        assert A.enumerate_attacks(w, p, cap, len(w) + 3).value == 0     # k > n wird auf n begrenzt


def test_ladevolumen_gross_wert_ist_summe_minus_die_k_groessten_erloese(small_instances):
    for w, p, cap in small_instances[:60]:
        n = len(w)
        k = 1 + (sum(w) % min(3, n - 1))
        assert A.enumerate_attacks(w, p, sum(w), k).value == sum(p) - sum(sorted(p, reverse=True)[:k])


def test_gleiche_auftraege_formel():
    for k in range(7):
        assert A.enumerate_attacks([3] * 7, [5] * 7, 10, k).value == 5 * min(7 - k, 10 // 3)


def test_ladevolumen_kleiner_als_jedes_volumen_gibt_wert_null():
    assert A.follower_dp([5, 6, 7], [9, 9, 9], 4, range(3)) == (0, ())
    assert A.enumerate_attacks([5, 6, 7], [9, 9, 9], 4, 1).value == 0
    assert A.branch_attack([5, 6, 7], [9, 9, 9], 4, 1).value == 0
    assert A.rows_attack([5, 6, 7], [9, 9, 9], 4, 1).value == 0


def test_n_eins_und_n_zwei():
    assert A.enumerate_attacks([2], [7], 3, 1).value == 0
    assert A.branch_attack([2], [7], 3, 1).value == 0
    assert A.enumerate_attacks([2, 2], [7, 4], 3, 1).value == 4
    assert A.branch_attack([2, 2], [7, 4], 3, 1).value == 4
    assert A.rows_attack([2, 2], [7, 4], 3, 1).value == 4


def test_nullkapazitaet():
    assert A.follower_dp([1, 2], [5, 5], 0, range(2)) == (0, ())


# ---------------------------------------------------------------------------------------------------------------- Zählidentitäten

def test_dp_gleich_teilmengenaufzaehlung(small_instances):
    for w, p, cap in small_instances[:120]:
        for X in ((), (0,), (0, len(w) - 1)):
            assert A.value_after(w, p, cap, X) == A.all_packings_value(w, p, cap, X)


def test_ladung_der_dp_ist_zulaessig_und_hat_den_wert(small_instances):
    for w, p, cap in small_instances[:120]:
        v, packing = A.follower_dp(w, p, cap, range(len(w)))
        assert A.check_packing(w, p, cap, (), packing) and sum(p[i] for i in packing) == v


def test_aufzaehlung_hat_genau_c_n_k_dp():
    for n, k in ((8, 2), (10, 3), (12, 4)):
        w, p, cap = random_small(SplitMix64(n * 31 + k), n)
        assert A.enumerate_attacks(w, p, cap, k).dp_calls == comb(n, k)
    assert comb(22, 6) == 74613 and comb(40, 10) == 847_660_528


def test_monotonie_ein_auftrag_mehr_weg_laesst_den_wert_nie_steigen(small_instances):
    rng = SplitMix64(5)
    for w, p, cap in small_instances[:120]:
        X = tuple({rng.below(len(w)) for _ in range(2)})
        i = rng.below(len(w))
        assert A.value_after(w, p, cap, set(X) | {i}) <= A.value_after(w, p, cap, X)


def test_verzweigung_gleich_aufzaehlung(small_instances):
    rng = SplitMix64(9)
    for w, p, cap in small_instances:
        k = 1 + rng.below(3)
        assert A.branch_attack(w, p, cap, k).value == A.enumerate_attacks(w, p, cap, k).value


def test_zeilenerzeugung_gleich_aufzaehlung(small_instances):
    rng = SplitMix64(11)
    for w, p, cap in small_instances[:40]:
        k = 1 + rng.below(3)
        r = A.rows_attack(w, p, cap, k)
        assert r.solved and r.value == A.enumerate_attacks(w, p, cap, k).value


def test_milp_der_relaxation_gleich_aufzaehlung_der_dantzig_werte_und_nie_unter_dem_optimum(small_instances):
    rng = SplitMix64(13)
    for w, p, cap in small_instances[:40]:
        k = 1 + rng.below(3)
        L = A.relax_dual_milp(w, p, cap, k).value
        assert abs(L - float(A.relax_enumerate(w, p, cap, k).value)) < 1e-6
        assert L >= A.enumerate_attacks(w, p, cap, k).value - 1e-6


def test_zu_kleines_big_m_wird_gefunden(small_instances):
    """Zweig-Test: Das zu kleine M (0,4 · p_i) liefert auf mindestens einer Instanz ein anderes L als das gültige M = p_i; das zu große ändert nie etwas."""
    changed = 0
    for w, p, cap in small_instances[:40]:
        base = A.relax_dual_milp(w, p, cap, 2).value
        changed += int(A.relax_dual_milp(w, p, cap, 2, 0.4).value > base + 1e-6)
        assert abs(A.relax_dual_milp(w, p, cap, 2, 100.0).value - base) < 1e-6
    assert changed >= 1


# ---------------------------------------------------------------------------------------------------------------- Fehlerfinder und Zweige

def test_die_absichtlich_falsche_verzweigung_wird_von_der_aufzaehlung_gefunden():
    rng = SplitMix64(2026121307)
    bad_first = bad_g3 = 0
    for _ in range(150):
        n = 6 + rng.below(6)
        w, p, cap = random_small(rng, n, wmax=9, pmax=12)
        k = 1 + rng.below(3)
        truth = A.enumerate_attacks(w, p, cap, k).value
        assert A.branch_attack(w, p, cap, k).value == truth
        bad_first += int(A.branch_attack(w, p, cap, k, only_first_packing=True).value != truth)
        X3 = A.attack_g3(w, p, cap, k, A.tie_order(n, False, 0))
        bad_g3 += int(A.value_after(w, p, cap, X3) != truth)
    assert bad_first >= 1 and bad_g3 >= 1     # die Prüfung findet eingebaute Fehler; g3 ist nicht exakt


def test_keine_regel_ist_besser_als_das_optimum(small_instances):
    for w, p, cap in small_instances[:80]:
        k = 2
        opt = A.enumerate_attacks(w, p, cap, k).value
        order = A.tie_order(len(w), True, 3)
        for rule in (A.attack_g1, A.attack_g2, A.attack_g3):
            assert A.value_after(w, p, cap, rule(w, p, cap, k, order)) >= opt
        assert A.attack_g4_mean(w, p, cap, k, 3) >= opt


def test_zweig_g1_g2_g3_g4_weichen_untereinander_ab(small_instances):
    """Jede Regel weicht irgendwo von jeder anderen ab (eine Variante, die nie abweicht, liefe nie)."""
    seen = set()
    for w, p, cap in small_instances:
        order = A.tie_order(len(w), False, 0)
        vals = {name: A.value_after(w, p, cap, rule(w, p, cap, 2, order)) for name, rule in (("g1", A.attack_g1), ("g2", A.attack_g2), ("g3", A.attack_g3))}
        for a, b in (("g1", "g2"), ("g1", "g3"), ("g2", "g3")):
            if vals[a] != vals[b]:
                seen.add((a, b))
    assert seen == {("g1", "g2"), ("g1", "g3"), ("g2", "g3")}


def test_gleichstandsbruch_aendert_die_regeln_auf_mindestens_einer_instanz():
    """Gleichstandsbruch nach Index gegen Zufallsordnung: g3 weicht irgendwo ab (der Bruch ist Regler und Test, nicht Nebensache)."""
    diff = 0
    for seed in range(60):
        rng = SplitMix64(1000 + seed)
        w = [1 + rng.below(6) for _ in range(8)]
        p = list(w)                                                 # Teilsumme: viele Gleichstände
        cap = sum(w) * 4 // 10
        a = A.attack_g3(w, p, cap, 3, A.tie_order(8, False, seed))
        b = A.attack_g3(w, p, cap, 3, A.tie_order(8, True, seed))
        diff += int(A.value_after(w, p, cap, a) != A.value_after(w, p, cap, b) or a != b)
    assert diff >= 1


def test_ergebnis_haengt_nicht_von_der_auftragsreihenfolge_ab_nur_der_wert(small_instances):
    """Gleichstandstest: Die Werte von Aufzählung, Verzweigung, Zeilenerzeugung und L bleiben bei einer Umordnung der Aufträge gleich (Mengen werden umbenannt)."""
    rng = SplitMix64(17)
    for w, p, cap in small_instances[:25]:
        n = len(w)
        perm = list(range(n))
        rng.shuffle(perm)
        w2, p2 = [w[i] for i in perm], [p[i] for i in perm]
        k = 1 + rng.below(3)
        e1, e2 = A.enumerate_attacks(w, p, cap, k), A.enumerate_attacks(w2, p2, cap, k)
        assert e1.value == e2.value and len(e1.sets) == len(e2.sets)
        assert A.branch_attack(w2, p2, cap, k).value == e1.value
        assert A.rows_attack(w2, p2, cap, k).value == e1.value
        assert abs(A.relax_dual_milp(w2, p2, cap, k).value - A.relax_dual_milp(w, p, cap, k).value) < 1e-6


def test_verzweigung_mit_zu_kleinem_budget_ist_nicht_geloest_und_kein_wert():
    w, p, cap = random_small(SplitMix64(3), 14, wmax=9, pmax=12)
    full = A.branch_attack(w, p, cap, 4)
    assert full.solved and full.nodes > 3
    cut = A.branch_attack(w, p, cap, 4, budget=3)
    assert (cut.value, cut.solved, cut.nodes, cut.blocked) == (None, False, 3, ())
    assert A.branch_attack(w, p, cap, 4, budget=full.nodes).solved and not A.branch_attack(w, p, cap, 4, budget=full.nodes - 1).solved


def test_quantile_mit_zensierten_instanzen():
    nodes, solved = [5, 1, 9, 100, 100], [1, 1, 1, 0, 0]     # zwei nicht gelöst, Abbruchwert 100
    assert A.quantile_censored(nodes, solved, 0.5) == (9, False)
    assert A.quantile_censored(nodes, solved, 0.9) == (100, True)
    assert A.quantile_censored(nodes, solved, 1.0) == (100, True)
    assert A.damage_share(18, 14, 12) == pytest.approx(4 / 6) and A.damage_share(12, 12, 12) is None and A.damage_share(10, 9, 12) is None


# ---------------------------------------------------------------------------------------------------------------- Löser-Fallen

class _FakeResult:
    def __init__(self, status, message="Zeitgrenze oder numerisches Problem"):
        self.status, self.message, self.x, self.fun = status, message, None, None


@pytest.mark.parametrize("status", [1, 2, 4])
def test_loeser_ohne_status_0_ist_ein_eigener_ausgang_nie_ein_ergebnis(monkeypatch, hand, status):
    import scipy.optimize
    monkeypatch.setattr(scipy.optimize, "milp", lambda *a, **k: _FakeResult(status))
    w, p, cap = hand.w, hand.p, hand.cap
    r = A.rows_attack(w, p, cap, 2)
    assert r.value is None and not r.solved and f"Status {status}" in r.status
    rel = A.relax_dual_milp(w, p, cap, 2)
    assert rel.value is None and rel.status == status and rel.blocked == ()


def test_zeilenerzeugung_mit_rundengrenze_meldet_nicht_gelöst(hand):
    r = A.rows_attack(hand.w, hand.p, hand.cap, 2, max_rounds=2)
    assert not r.solved and r.value is None and r.rounds == 2 and "Rundengrenze" in r.status
