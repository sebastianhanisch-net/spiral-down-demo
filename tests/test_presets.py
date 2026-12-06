"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen; jedes Preset zeigt, was sein Name sagt."""

import spd_constants as C
import spd_evaluation as ev
import spd_presets as P

KEYS = {"l": "l", "f": "f", "h": "h", "preis": "preis", "start": "start", "anlauf": "anlauf", "fassung": "fassung", "zeit": "zeit",
        "abfahrten": "abfahrten", "seed": "seed"}


def settings(name) -> ev.Settings:
    return ev.Settings(**{KEYS[k]: v for k, v in C.PRESETS[name].items()})


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_liegen_in_den_grenzen():
    for preset in C.PRESETS.values():
        for key, wert in preset.items():
            spec = P.SETTING_SPECS[P.PRESET_KEYS[key]]
            if spec.choices:
                assert wert in spec.choices, (key, wert)
            else:
                assert spec.lo <= wert <= spec.hi, (key, wert)


def test_das_erste_preset_ist_die_standardeinstellung():
    assert settings(next(iter(C.PRESETS))) == ev.Settings()


def test_setting_specs_decken_jeden_preset_schluessel_ab():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def _spirale(name):
    s = settings(name)
    tafel = ev.tafel_von(s)
    return s, tafel, ev.spirale(tafel, s.fassung, ev.start_y(s, tafel))


def test_basisfall_endet_bei_17_mit_99_prozent():
    s, tafel, sp = _spirale("Basisfall (Voreinstellung)")
    assert (tafel.y_best, sp.ende) == (21, 17)
    art, text = ev.verdict_wovon(s.f, 21, sp.ende, tafel.y_best, sp.anteil_ende, sp.endpunkte, sp.fest)
    assert art == "warning" and "bei 17" in text and "99,0 %" in text and "zwischen 8 und 17" in text


def test_duenne_billige_nachfrage_ist_der_teure_fall():
    s, tafel, sp = _spirale("Billige Nachfrage dünn")
    assert tafel.y_best == C.CAPACITY and 100 - sp.anteil_ende > 15
    assert ev.verdict_wovon(s.f, tafel.y_best, sp.ende, tafel.y_best, sp.anteil_ende, sp.endpunkte, sp.fest)[0] == "warning"


def test_ohne_flexible_kunden_kostet_die_schleife_wenig():
    s, tafel, sp = _spirale("Keine flexiblen Kunden")
    art, text = ev.verdict_wovon(s.f, tafel.y_best, sp.ende, tafel.y_best, sp.anteil_ende, sp.endpunkte, sp.fest)
    assert art == "success" and "Ohne flexible Kunden" in text and 100 - sp.anteil_ende < 0.5


def test_ohne_anlauf_zeigt_weniger_erloes_als_mit_zehn_abfahrten_anlauf():
    s = settings("Ohne Anlauf")
    assert s.anlauf == 1
    av = ev.anlauf_vergleich(s, ev.tafel_von(s))
    assert av["anlaeufe"] == (1, C.DEFAULT_ANLAUF)
    assert av["werte"][(s.naiv, 1)]["anteil"] < av["werte"][(s.naiv, C.DEFAULT_ANLAUF)]["anteil"] - 0.5
    art, text = ev.verdict_anlauf(av["anlaeufe"], (av["werte"][(s.naiv, 1)]["anteil"], av["werte"][(s.naiv, 10)]["anteil"]), s.fassung)
    assert art == "info" and "ohne Anlauf" in text


def test_spaete_teure_kunden_verletzen_die_zeitannahme():
    s = settings("Teure Kunden kommen spät")
    tafel = ev.tafel_von(s)
    z = ev.zeit_lauf(s, tafel)
    art, text = ev.verdict_zeit(s.zeit, s.h, z["wahl"]["anteil"], z[s.naiv]["anteil"])
    assert art == "warning" and "schlechter als die naive Regel" in text
