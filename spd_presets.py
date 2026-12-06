"""Permalink (Begrenzen), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio)."""

import random
from dataclasses import dataclass

import streamlit as st

import spd_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    choices: tuple = ()


def _start_wert(text):
    return C.BESTES if str(text) == C.BESTES else int(text)


SETTING_SPECS = {
    "l_slider": SettingSpec("l", int, C.DEFAULT_L, C.L_MIN, C.L_MAX),
    "f_slider": SettingSpec("f", int, C.DEFAULT_F, C.F_MIN, C.F_MAX),
    "h_slider": SettingSpec("h", int, C.DEFAULT_H, C.H_MIN, C.H_MAX),
    "preis_slider": SettingSpec("preis", float, C.DEFAULT_PREIS, choices=C.PREISE),
    "start_slider": SettingSpec("start", _start_wert, C.BESTES, choices=C.STARTS),
    "anlauf_slider": SettingSpec("anlauf", int, C.DEFAULT_ANLAUF, C.ANLAUF_MIN, C.ANLAUF_MAX),
    "fassung_radio": SettingSpec("fassung", str, "empirisch", choices=C.FASSUNGEN),
    "zeit_select": SettingSpec("zeit", str, "0", choices=C.ZEITEN),
    "abfahrten_slider": SettingSpec("abfahrten", int, C.DEFAULT_ABFAHRTEN, C.ABFAHRTEN_MIN, C.ABFAHRTEN_MAX),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
}
PRESET_KEYS = {
    "l": "l_slider", "f": "f_slider", "h": "h_slider", "preis": "preis_slider", "start": "start_slider", "anlauf": "anlauf_slider",
    "fassung": "fassung_radio", "zeit": "zeit_select", "abfahrten": "abfahrten_slider", "seed": "seed_input",
}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt; unbekannte Auswahlwerte bleiben unbeachtet."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if spec.choices:
                if value not in spec.choices:
                    continue
            else:
                if spec.lo is not None:
                    value = max(spec.lo, value)
                if spec.hi is not None:
                    value = min(spec.hi, value)
                if state_key == "abfahrten_slider":
                    value = C.ABFAHRTEN_MIN + (value - C.ABFAHRTEN_MIN) // C.ABFAHRTEN_SCHRITT * C.ABFAHRTEN_SCHRITT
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
        if key in C.PRESETS[name]:
            st.session_state[state_key] = C.PRESETS[name][key]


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


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
