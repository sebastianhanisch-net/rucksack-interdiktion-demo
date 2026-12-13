"""Permalink (Begrenzen), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio, DEMO-PLAYBOOK §2 und §3).

`apply_preset` setzt JEDEN Regler (`.get(key, Standard)`), auch den, zu dem das Preset nichts sagt: Markierung und angezeigter Fall passen so zusammen."""

import random
from dataclasses import dataclass

import streamlit as st

import rki_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: object | None = None          # Zahlen: Grenzen; Auswahl: zwei verschiedene Werte, mit denen der Test die Änderung des Reglers prüft
    hi: object | None = None
    options: tuple | None = None      # Auswahlregler: erlaubte Werte


SETTING_SPECS = {
    "quelle_select": SettingSpec("q", str, C.QUELLE_ZUFALL, C.QUELLE_ZUFALL, C.QUELLE_HAND, C.QUELLEN),
    "family_select": SettingSpec("f", str, C.DEFAULT_FAMILY, C.FAMILIES[0], C.FAMILIES[-1], C.FAMILIES),
    "n_slider": SettingSpec("n", int, C.DEFAULT_N, C.N_MIN, C.N_MAX),
    "k_slider": SettingSpec("k", int, C.DEFAULT_K, C.K_MIN, C.K_MAX),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
    "ties_radio": SettingSpec("t", str, C.TIE_ZUFALL, C.TIE_ZUFALL, C.TIE_INDEX, C.TIE_MODES),
}
PRESET_KEYS = {"quelle": "quelle_select", "family": "family_select", "n": "n_slider", "k": "k_slider", "seed": "seed_input", "ties": "ties_radio"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt; Auswahlwerte nur, wenn sie erlaubt sind."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if spec.options is not None:
                if value not in spec.options:
                    continue
            else:
                value = min(spec.hi, max(spec.lo, value))
            st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS,
    dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def fixed_instance_n(quelle: str) -> int | None:
    """Zahl der Aufträge der festen Lehrinstanz (None bei Zufallsinstanzen): der n-Regler zeigt sie gesperrt an."""
    return {C.QUELLE_HAND: len(C.HAND_W), C.QUELLE_GLEICH: 4}.get(quelle)


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
