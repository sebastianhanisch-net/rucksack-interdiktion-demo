"""Randfälle der Instanzen, der Auswertung und der Regler (DEMO-PLAYBOOK §12); die Randfälle des Kerns stehen in tests/test_algorithm.py."""

import pytest

import rki_algorithm as A
import rki_constants as C
import rki_evaluation as ev
import rki_presets as P
from rki_scenario import auftrag_name, build_instance, capacity_of, equal_instance, hand_instance, instance_state, make_instance


@pytest.mark.parametrize("family", C.FAMILIES)
def test_erloesfamilien_nach_definition(family):
    for seed in range(25):
        inst = make_instance(14, family, seed)
        assert all(1 <= wi <= 30 for wi in inst.w) and inst.cap == (2 * sum(inst.w)) // 5 and inst.n == 14
        for wi, pi in zip(inst.w, inst.p):
            if family == "unkorreliert":
                assert 1 <= pi <= 30
            elif family == "schwach korreliert":
                assert max(1, wi - 5) <= pi <= wi + 5
            elif family == "stark korreliert":
                assert pi == wi + 10
            else:
                assert pi == wi


def test_kapazitaet_in_ganzer_rechnung():
    assert capacity_of([5, 5, 5]) == 6 and capacity_of([1]) == 0 and capacity_of([30] * 4) == 48 and capacity_of([3, 4]) == 2    # 0,4 · 7 = 2,8


def test_instanz_ist_deterministisch_und_haengt_von_n_familie_seed_ab():
    assert make_instance(12, "unkorreliert", 35) == make_instance(12, "unkorreliert", 35)
    keys = {instance_state(s, n, f) for s in (1, 2) for n in (12, 13) for f in C.FAMILIES}
    assert len(keys) == 2 * 2 * len(C.FAMILIES)
    assert make_instance(12, "unkorreliert", 35).w != make_instance(12, "schwach korreliert", 35).w      # die Familien teilen keine Folge
    with pytest.raises(ValueError):
        make_instance(5, "gibt es nicht", 1)


def test_feste_instanzen_und_build_instance():
    assert build_instance(C.QUELLE_HAND, "stark korreliert", 20, 999) == hand_instance()          # Familie, n und Seed spielen bei der festen Instanz keine Rolle
    assert build_instance(C.QUELLE_GLEICH, "Teilsumme", 20, 1) == equal_instance()
    assert hand_instance().n == 6 and equal_instance().n == 4 == P.fixed_instance_n(C.QUELLE_GLEICH) and P.fixed_instance_n(C.QUELLE_HAND) == 6
    assert P.fixed_instance_n(C.QUELLE_ZUFALL) is None
    assert [auftrag_name(i) for i in range(6)] == list("ABCDEF")


def test_analyse_k_gleich_n_und_k_groesser_n():
    for k in (4, 5):
        a = ev.analyse(ev.Settings(C.QUELLE_GLEICH, C.DEFAULT_FAMILY, 4, k, 1, C.TIE_INDEX))
        assert a.k == 4 and a.opt == 0 and a.best_sets == ((0, 1, 2, 3),)
    a = ev.analyse(ev.Settings(C.QUELLE_ZUFALL, C.DEFAULT_FAMILY, C.N_MIN, C.K_MAX, 1, C.TIE_INDEX))      # n = 4, k = 5 > n
    assert a.k == 4 and a.opt == 0 and a.solved


def test_analyse_kleinste_und_groesste_instanz_laeuft_ohne_fehler():
    for family in C.FAMILIES:
        for n, k in ((C.N_MIN, C.K_MIN), (C.N_MIN, C.K_MAX), (C.N_MAX, C.K_MIN), (C.N_MAX, C.K_MAX)):
            a = ev.analyse(ev.Settings(C.QUELLE_ZUFALL, family, n, k, 3, C.TIE_ZUFALL))
            assert a.solved and a.opt <= a.v0 and set(a.rules) == {"g1", "g2", "g3", "g4"}
            assert all(r.value >= a.opt - 1e-9 for r in a.rules.values())


def test_analyse_ohne_aufzaehlung_wenn_c_n_k_ueber_dem_limit():
    """C(20, 5) = 15 504 liegt über ENUM_LIMIT: die Sperrmenge kommt aus der Verzweigung, `best_sets_complete` ist False."""
    a = ev.analyse(ev.Settings(C.QUELLE_ZUFALL, "unkorreliert", 20, 5, 11, C.TIE_INDEX))
    assert not a.best_sets_complete and a.dp_calls is None and a.solved and len(a.best_sets) == 1
    assert A.value_after(a.inst.w, a.inst.p, a.inst.cap, a.best_sets[0]) == a.opt
    b = ev.analyse(ev.Settings(C.QUELLE_ZUFALL, "unkorreliert", 12, 3, 35, C.TIE_INDEX))
    assert b.best_sets_complete and b.dp_calls == 220


def test_analyse_nicht_geloest_bei_kleinem_budget(monkeypatch):
    monkeypatch.setattr(C, "LIVE_BUDGET", 2)
    monkeypatch.setattr(C, "ENUM_LIMIT", 0)
    a = ev.analyse(ev.Settings(C.QUELLE_ZUFALL, "schwach korreliert", 16, 4, 5, C.TIE_INDEX))
    assert not a.solved and a.opt is None and a.best_sets == () and all(r.share is None and r.ratio is None for r in a.rules.values())
    assert ev.verdict_attack(a)[0] == "warning"


def test_gleichstandsbruch_aendert_nie_den_wert_des_besten_angriffs():
    for seed in range(8):
        for ties in C.TIE_MODES:
            assert ev.analyse(ev.Settings(C.QUELLE_ZUFALL, "Teilsumme", 10, 3, seed, ties)).opt == ev.analyse(ev.Settings(C.QUELLE_ZUFALL, "Teilsumme", 10, 3, seed, C.TIE_INDEX)).opt


def test_eigene_sperrmenge_mit_doppelten_und_leerer_menge():
    inst = hand_instance()
    assert ev.own_attack(inst, [2, 0, 2]).blocked == (0, 2) and ev.own_attack(inst, [0, 2]).value == 12
    assert ev.own_attack(inst, []).value == 18 and ev.own_attack(inst, range(6)).value == 0 and ev.own_attack(inst, range(6)).packing == ()


def test_permalink_werte_werden_begrenzt_und_ungueltige_ignoriert():
    for state_key, spec in P.SETTING_SPECS.items():
        if spec.options is None:
            assert spec.lo <= spec.default <= spec.hi
        else:
            assert spec.default in spec.options and spec.lo in spec.options and spec.hi in spec.options and spec.lo != spec.hi
    assert P.bounds("n_slider") == (C.N_MIN, C.N_MAX) and P.bounds("k_slider") == (C.K_MIN, C.K_MAX)
