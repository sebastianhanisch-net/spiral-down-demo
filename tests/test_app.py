"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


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
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


# --- Zusätzliche Oberflächenprüfungen dieser Demo ------------------------------------------------------------------------------------------

import pytest  # noqa: E402

import spd_constants as C  # noqa: E402
import spd_evaluation as ev  # noqa: E402


def _run(at):
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _texte(at):
    return [e.value for art in (at.success, at.info, at.warning) for e in art]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_zeigt_alle_abschnitte(name):
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{name}").click()
    _run(at)
    ueberschriften = [h.value for h in at.subheader]
    assert len([u for u in ueberschriften if u.startswith("🔬 Experiment")]) == 5 and "🚧 Wo die Annahmen enden" in ueberschriften
    assert [e.label for e in at.expander][-1] == "📐 Mathematische Formulierung"


@pytest.mark.parametrize("regel", ev.GEGENMITTEL)
def test_jede_rechenregel_in_experiment_vier(regel):
    at = _fresh_app()
    at.selectbox(key="regel_wahl").set_value(regel)
    _run(at)
    assert len([t for t in _texte(at) if t.startswith("Start ")]) == 3


@pytest.mark.parametrize("zeit", C.ZEITEN)
def test_jedes_zeitprofil(zeit):
    at = _fresh_app()
    at.sidebar.selectbox(key="zeit_select").set_value(zeit)
    _run(at)
    assert any("Zeitannahme" in t or "Zeitprofil" in t for t in _texte(at))


@pytest.mark.parametrize("fassung", C.FASSUNGEN)
@pytest.mark.parametrize("start", [0, C.CAPACITY])
def test_jede_fassung_von_den_raendern(fassung, start):
    at = _fresh_app()
    at.sidebar.radio(key="fassung_radio").set_value(fassung)
    at.sidebar.select_slider(key="start_slider").set_value(start)
    _run(at)


@pytest.mark.parametrize("billig,flexibel,teuer", [(0, 0, 0), (0, 40, 0), (80, 0, 0), (0, 0, 40), (80, 40, 40)])
@pytest.mark.parametrize("preis", [C.PREISE[0], C.PREISE[-1]])
def test_raender_der_nachfrage(billig, flexibel, teuer, preis):
    at = _fresh_app()
    at.sidebar.slider(key="l_slider").set_value(billig)
    at.sidebar.slider(key="f_slider").set_value(flexibel)
    at.sidebar.slider(key="h_slider").set_value(teuer)
    at.sidebar.select_slider(key="preis_slider").set_value(preis)
    _run(at)


def test_anlauf_nicht_kuerzer_als_der_lauf_wird_gesagt():
    at = _fresh_app()
    at.sidebar.slider(key="anlauf_slider").set_value(C.ANLAUF_MAX)
    at.sidebar.slider(key="abfahrten_slider").set_value(C.ABFAHRTEN_MIN)
    _run(at)
    assert any("kein neu bestimmtes y" in t for t in _texte(at))


def test_permalink_wird_begrenzt_und_uebernommen():
    at = AppTest.from_file(APP_PATH)
    at.query_params["l"] = "999"
    at.query_params["start"] = "7"
    at.query_params["zeit"] = "danach"
    at.query_params["fassung"] = "unsinn"
    _run(at)
    assert at.sidebar.slider(key="l_slider").value == C.L_MAX
    assert at.sidebar.select_slider(key="start_slider").value == 7
    assert at.sidebar.selectbox(key="zeit_select").value == "danach"
    assert at.sidebar.radio(key="fassung_radio").value == "empirisch"
