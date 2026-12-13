"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, und jedes Preset zeigt, was sein Name sagt (an den Zahlen der Auswertung)."""

import rki_constants as C
import rki_evaluation as ev
import rki_presets as P

P_STARK = "Stark korreliert (größter Erlös trifft ins Leere)"
P_TS12 = "Teilsumme, n = 12 (Angriff wirkt)"
P_TS20 = "Teilsumme, n = 20 (Angriff wirkungslos)"
P_HAND = "Handbeispiel (sechs Aufträge)"
P_GLEICH = "Vier gleiche Aufträge (Gleichstand)"


def _settings(name):
    return ev.Settings(**C.PRESETS[name])


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_slider_bounds_and_options():
    for name, preset in C.PRESETS.items():
        assert C.N_MIN <= preset["n"] <= C.N_MAX and C.K_MIN <= preset["k"] <= C.K_MAX and 0 <= preset["seed"] <= C.SEED_MAX, name
        assert preset["quelle"] in C.QUELLEN and preset["family"] in C.FAMILIES and preset["ties"] in C.TIE_MODES, name


def test_feste_instanzen_stehen_mit_ihrer_groesse_im_preset():
    """Der n-Regler wird bei einer festen Instanz auf deren Größe gezwungen; das Preset muss dieselbe Zahl nennen, sonst bliebe es nie hervorgehoben."""
    for name, preset in C.PRESETS.items():
        fixed = P.fixed_instance_n(preset["quelle"])
        assert fixed is None or fixed == preset["n"], name


def test_default_preset_equals_the_default_settings():
    assert _settings(next(iter(C.PRESETS))) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_preset_namen_nennen_nur_was_die_zahlen_zeigen():
    """Je Preset: das, was der Name verspricht, steht in der Auswertung (Zahlen im Test, damit eine Änderung der Instanzen es nicht stumm bricht)."""
    stark = ev.analyse(_settings(P_STARK))
    assert stark.opt < stark.v0 and stark.rules["g1"].share is not None
    assert stark.rules["g1"].share <= 0.25 and stark.rules["g3"].share > stark.rules["g1"].share      # „trifft ins Leere“: g1 holt höchstens ein Viertel des möglichen Schadens heraus
    assert stark.rules["g2"].share >= 0.95 and stark.rules["g3"].share < stark.rules["g2"].share      # und g2 trifft fast alles, g3 liegt darunter (Gegenlage)
    ts12 = ev.analyse(_settings(P_TS12))
    assert ts12.solved and (ts12.v0, ts12.opt) == (82, 80)                                             # der Angriff wirkt
    assert all(ts12.rules[r].value > ts12.opt for r in ("g1", "g2", "g3"))                             # und keine Regel g1 bis g3 findet ihn (so sagt es die Hilfe des Presets)
    ts20 = ev.analyse(_settings(P_TS20))
    assert ts20.solved and ts20.opt == ts20.v0                                                         # der Angriff ändert den Wert nicht
    hand = ev.analyse(_settings(P_HAND))
    assert (hand.v0, hand.opt, hand.best_sets) == (18, 12, ((0, 2),))
    gleich = ev.analyse(_settings(P_GLEICH))
    assert gleich.opt == 3 and len(gleich.best_sets) == 4


def test_verdikte_der_presets_sagen_dasselbe_wie_der_name():
    assert ev.verdict_attack(ev.analyse(_settings(P_TS20)))[0] == "info" and "ändert hier nichts" in ev.verdict_attack(ev.analyse(_settings(P_TS20)))[1]
    assert ev.verdict_attack(ev.analyse(_settings(P_TS12)))[0] == "success"
    assert "4 gleich gute Sperrmengen" in ev.verdict_attack(ev.analyse(_settings(P_GLEICH)))[1]
