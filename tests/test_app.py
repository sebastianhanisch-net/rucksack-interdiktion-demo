"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: lädt app.py mit den Standardeinstellungen, klickt jeden Preset-Button, fährt jeden Regler
an seine Grenzen, schaltet jede Auswahl der Experimente um und prüft, dass kein Python-Fehler auftritt (insbesondere `StreamlitDuplicateElementId` bei mehreren
st.plotly_chart ohne key= und `StreamlitAPIException` bei Reglern mit berechneten Grenzen). Dazu: die Texte der Hauptansicht stimmen mit den Zahlen der Auswertung."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import rki_constants as C
import rki_evaluation as ev
import rki_measure as M

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "▶"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _ok(at: AppTest, what=""):
    assert not at.exception, (what, [str(e) for e in at.exception])


def test_app_loads_without_exception():
    at = _fresh_app()
    assert at.title[0].value
    assert len(at.get("plotly_chart")) >= 7                  # Hauptfigur, Regeln, Experiment 1 bis 4 (mit dem Wachstumsdiagramm)


def test_texte_nach_der_aussagenpruefung_sind_eingeschraenkt():
    """Behauptungen der App (nach unabhängiger Prüfung): keine Ursachenbehauptung zur Härte, kein Cloud-Faktor, Dualisierung nur mit dem kompakten Dual, Härtungsspiel mit Einheitsgewichten."""
    at = _fresh_app()
    md = " ".join(m.value for m in at.markdown)
    assert "Die Aufzählung rechnet je Sperrmenge einen DP, das sind C(n, k); die Verzweigung spart davon viele, die Aufgabe bleibt nach der Literatur im Worst Case Σ₂ᵖ-schwer." in md
    assert "Das Problem ist schwer, weil jede Sperrmenge einen eigenen DP kostet" not in md
    assert "kompakte LP-Dual (polynomielle Größe) gilt nur für seine" in md and "pseudopolynomielle Größe" in md
    assert "die Cloud-Zeit ist nicht gemessen" in md and "dreimal langsamer" not in md
    assert "dreistufiges Interdiktions-Rucksack-Problem mit Einheitsgewichten für Härtung und Angriff" in md
    assert any(s.value == "🔬 Experiment 4: Das kompakte Dual rechnet nur die Relaxation" for s in at.subheader)
    quelle = open(APP_PATH, encoding="utf-8").read()
    assert "dreimal so lang" not in quelle and "dreimal langsamer" not in quelle and quelle.count("in der Cloud nicht gemessen") == 4         # die Spinnertexte nennen keinen Cloud-Faktor


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        _ok(at, label)


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            _ok(at, (label, edge))


def _raw_options():
    """Die Werte (nicht die Beschriftungen) jeder Auswahl der App, je Schlüssel."""
    cells = [M.cell_key(f, n, M.k_of(n)) for f, n, _ in C.TAIL_CELLS]
    return {"quelle_select": C.QUELLEN, "family_select": C.FAMILIES, "e1_family": C.FAMILIES, "e1_size": C.GREEDY_SIZES, "e3_cell": cells, "e4_family": C.FAMILIES}


def test_jede_auswahl_jedes_selectbox_laeuft_ohne_fehler():
    """Alle Optionen jeder Auswahl (Instanz, Familie, Experimente) einmal gesetzt, auch die großen Größen, die nur eingefroren angezeigt werden."""
    raw = _raw_options()
    keys = [sb.key for sb in _fresh_app().selectbox]
    assert set(keys) == set(raw)
    for key in keys:
        for value in raw[key]:
            at = _fresh_app()
            at.selectbox(key=key).select(value).run(timeout=TIMEOUT)
            _ok(at, (key, value))


def test_gleichstandsregler_und_select_slider_laufen():
    at = _fresh_app()
    at.radio[0].set_value(C.TIE_INDEX).run(timeout=TIMEOUT)
    _ok(at, "radio")
    options = {"e3_budget": (1000, 3000, 10000, 20000, 100000, 300000), "e4_factor": (0.4, 1.0, 100.0)}
    assert set(options) == {ss.key for ss in _fresh_app().select_slider}
    for key, values in options.items():
        for value in values:
            at2 = _fresh_app()
            at2.select_slider(key=key).set_value(value).run(timeout=TIMEOUT)
            _ok(at2, (key, value))


def test_feste_instanz_erzwingt_n_und_sperrt_die_zufallsregler():
    at = _fresh_app()
    at.selectbox(key="quelle_select").select(C.QUELLE_HAND).run(timeout=TIMEOUT)
    _ok(at)
    assert at.slider(key="n_slider").value == 6 and at.slider(key="n_slider").proto.disabled
    assert at.number_input(key="seed_input").proto.disabled and at.selectbox(key="family_select").proto.disabled
    at.slider(key="k_slider").set_value(2).run(timeout=TIMEOUT)
    _ok(at)
    assert any("Sperrmenge: **{A, C}**" in s.value and "von 18 auf **12**" in s.value for s in at.success)      # Handbeispiel: bester Angriff {A, C} mit Wert 12


def test_eigene_sperrmenge_wirkt_und_leere_menge_zeigt_ohne_angriff():
    at = _fresh_app()
    at.selectbox(key="quelle_select").select(C.QUELLE_HAND).run(timeout=TIMEOUT)
    at.slider(key="k_slider").set_value(2).run(timeout=TIMEOUT)
    ms = [m for m in at.multiselect if m.key and m.key.startswith("eigen_")][0]
    ms.select(0).select(2).run(timeout=TIMEOUT)
    _ok(at)
    texts = " ".join(e.value for e in list(at.success) + list(at.info))
    assert "Ihre Sperrmenge {A, C}: Der Lkw erreicht 12, genau den Wert des besten Angriffs" in texts


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft_und_zeigt_sein_verdikt(name):
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
    _ok(at, name)
    assert at.sidebar.button(key=f"preset_{name}").proto.type == "primary"
    settings = ev.Settings(**C.PRESETS[name])
    kind, text = ev.verdict_attack(ev.analyse(settings))
    shown = [e.value for e in getattr(at, kind)]
    assert text in shown, (name, kind)


def test_zufalls_seed_neue_instanz_aendert_den_seed():
    at = _fresh_app()
    alt = at.number_input(key="seed_input").value
    next(b for b in at.sidebar.button if "Neue Instanz" in b.label).click().run(timeout=TIMEOUT)
    _ok(at)
    assert at.number_input(key="seed_input").value != alt


def test_regler_extreme_k_groesser_n_und_n_minimum():
    at = _fresh_app()
    at.slider(key="n_slider").set_value(C.N_MIN).run(timeout=TIMEOUT)
    at.slider(key="k_slider").set_value(C.K_MAX).run(timeout=TIMEOUT)     # k = 5 > n = 4: alle Aufträge fallen weg
    _ok(at)
    assert any("auf **0**" in e.value for e in at.success)
