"""Orakel-Test rucksack-interdiktion-demo: Aufzählung gegen die Definition, ohne den Kern.

Die Wahrheit ist die Definition: v(X) = größter Erlös aller Teilmengen S der Aufträge außerhalb X mit Volumen höchstens W, OPT = kleinstes v(X) über alle X
mit höchstens k Aufträgen. Das Orakel unten rechnet das mit `itertools` und ohne die DP, ohne Verzweigung, ohne Schranke. Der Kern wird an ihm gemessen:
DP, Aufzählung, Verzweigung, Zeilenerzeugung (HiGHS), Dualisierung (MILP gegen Dantzig-Brüche mit `fractions`) und die drei Regeln (g1 bis g3 neu von Hand
programmiert, nicht aus dem Kern)."""

import itertools
from fractions import Fraction

import pytest

import rki_algorithm as A
from conftest import random_small
from rki_rng import SplitMix64


def oracle_value(w, p, cap, blocked):
    """Definition des Folgers: alle Teilmengen der freien Aufträge."""
    free = [i for i in range(len(w)) if i not in blocked]
    best = 0
    for r in range(len(free) + 1):
        for S in itertools.combinations(free, r):
            if sum(w[i] for i in S) <= cap:
                best = max(best, sum(p[i] for i in S))
    return best


def oracle_opt(w, p, cap, k):
    """Definition des Führers: alle Mengen mit höchstens k Aufträgen (nicht nur genau k, das ist die Monotonie-Behauptung des Kerns)."""
    n = len(w)
    return min(oracle_value(w, p, cap, set(X)) for r in range(min(k, n) + 1) for X in itertools.combinations(range(n), r))


def oracle_dantzig(w, p, cap, free):
    """Wert der Relaxation: Erlös je Volumen absteigend füllen, der letzte Auftrag als Bruchteil (exakte Brüche)."""
    left, total = Fraction(cap), Fraction(0)
    for i in sorted(free, key=lambda i: (-Fraction(p[i], w[i]), i)):
        take = min(Fraction(1), left / w[i])
        total += take * p[i]
        left -= take * w[i]
        if left <= 0:
            break
    return total


def _cases():
    rng = SplitMix64(20261213)
    for _ in range(60):
        n = 3 + rng.below(6)
        yield random_small(rng, n, wmax=7, pmax=10) + (1 + rng.below(3),)


def test_folger_dp_gegen_teilmengenaufzaehlung():
    for w, p, cap, k in _cases():
        for X in ((), (0,), (len(w) - 1,), (0, len(w) - 1)):
            assert A.value_after(w, p, cap, X) == oracle_value(w, p, cap, set(X))


def test_aufzaehlung_gegen_die_definition_mit_hoechstens_k():
    for w, p, cap, k in _cases():
        assert A.enumerate_attacks(w, p, cap, k).value == oracle_opt(w, p, cap, k)


def test_optimale_mengen_der_aufzaehlung_sind_alle_und_nur_die_optimalen():
    for w, p, cap, k in list(_cases())[:25]:
        k = min(k, len(w))
        opt = oracle_opt(w, p, cap, k)
        alle = tuple(X for X in itertools.combinations(range(len(w)), k) if oracle_value(w, p, cap, set(X)) == opt)
        assert A.enumerate_attacks(w, p, cap, k).sets == alle


def test_verzweigung_und_zeilenerzeugung_gegen_die_definition():
    for w, p, cap, k in list(_cases())[:30]:
        opt = oracle_opt(w, p, cap, k)
        b = A.branch_attack(w, p, cap, k)
        assert b.solved and b.value == opt and oracle_value(w, p, cap, set(b.blocked)) == opt
        r = A.rows_attack(w, p, cap, k)
        assert r.solved and r.value == opt


def test_dualisierung_gegen_exakte_dantzig_bruecher_und_untere_schranke():
    for w, p, cap, k in list(_cases())[:30]:
        n = len(w)
        L_enum = min(oracle_dantzig(w, p, cap, [i for i in range(n) if i not in X]) for X in itertools.combinations(range(n), min(k, n)))
        m = A.relax_dual_milp(w, p, cap, k)
        assert m.status == 0 and abs(m.value - float(L_enum)) < 1e-6
        assert A.relax_enumerate(w, p, cap, k).value == L_enum
        assert m.value >= oracle_opt(w, p, cap, k) - 1e-6          # die Relaxation erlaubt dem Folger mehr: L liegt nie unter dem wahren Wert


def test_regeln_neu_programmiert_gegen_den_kern():
    """g1 und g2 sperren die k größten nach Erlös (bzw. Erlös je Volumen, Gleichstand nach Index), hier neu geschrieben. Für g3 prüft das Orakel Eigenschaften:
    k Aufträge, nie besser als das Optimum, der erste gesperrte Auftrag liegt in einer besten Ladung (die genaue Ladung bei Gleichständen ist DP-Sache)."""
    for w, p, cap, k in list(_cases())[:40]:
        n = len(w)
        order = A.tie_order(n, False, 0)
        assert A.attack_g1(w, p, cap, k, order) == tuple(sorted(sorted(range(n), key=lambda i: (-p[i], i))[:k]))
        assert A.attack_g2(w, p, cap, k, order) == tuple(sorted(sorted(range(n), key=lambda i: (-Fraction(p[i], w[i]), i))[:k]))
        X3 = A.attack_g3(w, p, cap, k, order)
        assert len(X3) <= min(k, n) and oracle_value(w, p, cap, set(X3)) >= oracle_opt(w, p, cap, k)
        assert len(X3) == min(k, n) or oracle_value(w, p, cap, set(X3)) == 0      # weniger als k nur, wenn die Ladung schon leer ist (Wert 0, mehr Sperren hilft nicht)
        first = A.attack_g3(w, p, cap, 1, order)[0]
        assert first in {i for S in _optimal_loads(w, p, cap) for i in S}      # der erste gesperrte Auftrag liegt in einer besten Ladung


def _optimal_loads(w, p, cap):
    best = oracle_value(w, p, cap, set())
    return [S for r in range(len(w) + 1) for S in itertools.combinations(range(len(w)), r) if sum(w[i] for i in S) <= cap and sum(p[i] for i in S) == best]


def test_orakel_selbst_am_handbeispiel():
    w, p, cap = (2, 5, 3, 6, 1, 4), (5, 8, 6, 4, 4, 3), 9
    assert oracle_value(w, p, cap, set()) == 18 and oracle_opt(w, p, cap, 2) == 12 and oracle_opt(w, p, cap, 1) == 14
    assert oracle_dantzig(w, p, cap, [0, 3, 4, 5]) == Fraction(40, 3)


@pytest.mark.parametrize("k", [0, 1])
def test_orakel_k_klein(k):
    w, p, cap = (2, 5, 3), (5, 8, 6), 5
    assert A.enumerate_attacks(w, p, cap, k).value == oracle_opt(w, p, cap, k)
