"""Verdikte als reine Funktionen: jede Schwelle und jede Zahl im Text an handgesetzten Werten."""

import spd_evaluation as ev


def test_spirale_basisfall_satz_und_andere_starts():
    art, text = ev.verdict_spirale(21, 17, 21, 99.03, [8, 17])
    assert art == "warning"
    assert "vom Start 21 aus bei 17" in text and "bestes festes y: 21" in text and "99,0 %" in text
    assert "zwischen 8 und 17" in text


def test_spirale_schwelle_halber_punkt():
    art, text = ev.verdict_spirale(21, 17, 21, 99.51, [17])
    assert art == "info" and "kostet hier nur 0,49 %" in text and "woanders" not in text
    assert ev.verdict_spirale(21, 17, 21, 99.50, [17])[0] == "warning"


def test_spirale_beim_besten_und_darueber():
    art, text = ev.verdict_spirale(21, 21, 21, 100.0, [21])
    assert art == "info" and "ändert die Schleife nichts" in text
    assert "beim besten Niveau 21" in ev.verdict_spirale(30, 21, 21, 100.0, [21])[1]
    art, text = ev.verdict_spirale(10, 25, 21, 98.0, [25])
    assert art == "warning" and "über dem besten: bei 25 statt 21" in text
    assert ev.verdict_spirale(10, 22, 21, 99.9, [22])[0] == "info"


def test_spirale_pendelt():
    art, text = ev.verdict_spirale(0, 4, 6, 97.0, [3, 4], fest=False)
    assert art == "warning" and "pendelt" in text


def test_anlauf_saetze():
    _, text = ev.verdict_anlauf((10, 1), (98.4, 96.8), "empirisch")
    assert "mit Anlauf 10" in text and "98,4 %" in text and "ohne Anlauf bei 96,8 %" in text and "empirisches Quantil" in text
    _, text = ev.verdict_anlauf((1, 10), (96.8, 98.4), "poisson")
    assert "ohne Anlauf" in text and "mit 10 Abfahrten Anlauf bei 98,4 %" in text and "Poisson-Mittel" in text


def test_wovon_ohne_flexible_kunden():
    art, text = ev.verdict_wovon(0, 26, 26, 26, 100.0, [20, 26])
    assert art == "success" and "Ohne flexible Kunden" in text and "beim besten Niveau 26" in text
    art, text = ev.verdict_wovon(0, 26, 20, 26, 98.0, [20])
    assert art == "warning" and "bei 20 (bestes festes y: 26" in text
    assert ev.verdict_wovon(5, 21, 17, 21, 99.0, [17]) == ev.verdict_spirale(21, 17, 21, 99.0, [17])


def test_gegenmittel_schwelle_zwei_zehntel():
    art, text = ev.verdict_gegenmittel("R", 99.0, "naive Regel", 98.81, "best")
    assert art == "info" and "kein Unterschied über 0,2 Punkte" in text
    art, text = ev.verdict_gegenmittel("R", 99.1, "naive Regel", 98.8, "null")
    assert art == "success" and "R 99,1 %" in text and "naive Regel 98,8 %" in text and "ohne Schutz" in text
    art, text = ev.verdict_gegenmittel("R", 79.7, "naive Regel", 98.4, "C")
    assert art == "warning" and "schlechter als die naive Regel (79,7 gegen 98,4 %)" in text


def test_zeit_saetze_je_zweig():
    assert ev.verdict_zeit("0", 10, 99.9, 98.4)[1].startswith("Die Zeitannahme gilt hier")
    art, text = ev.verdict_zeit("0.5", 10, 99.0, 98.4)
    assert art == "success" and "trotzdem vorn" in text and "später (d = 0,5)" in text
    art, text = ev.verdict_zeit("danach", 10, 79.7, 98.4)
    assert art == "warning" and "von diesem Start aus schlechter als die naive Regel (79,7 gegen 98,4 %)" in text and "erst nach allen anderen" in text
    assert "keinen Unterschied über 0,2 Punkte" in ev.verdict_zeit("1", 10, 98.5, 98.4)[1]
    assert "ändert dieses Zeitprofil nichts" in ev.verdict_zeit("1", 0, 99.0, 99.0)[1]
    _, text = ev.verdict_zeit("danach", 0, 99.0, 98.0)
    assert "verletzt" in text and "L und F kommen nur in der ersten Hälfte" in text and "nur teuer kaufende Kunden" not in text


def test_wahlmodell_wird_mit_probierregel_benannt():
    for zeit, h, x, y in (("0", 10, 99.9, 98.4), ("1", 10, 93.0, 87.7), ("1", 10, 91.0, 98.3), ("1", 10, 98.5, 98.4), ("1", 0, 99.0, 99.0)):
        assert "Wahlmodell (mit Probierregel)" in ev.verdict_zeit(zeit, h, x, y)[1], (zeit, h, x, y)


def test_je_nach_start_nur_bei_mehreren_endpunkten():
    for text in (ev.verdict_spirale(21, 17, 21, 99.0, [8, 17])[1], ev.verdict_wovon(0, 26, 26, 26, 100.0, [20, 26])[1]):
        assert text.endswith(f" Je nach Start endet sie zwischen {8 if '17' in text else 20} und {17 if '17' in text else 26}."), text
    assert "Je nach Start" not in ev.verdict_wovon(0, 26, 26, 26, 100.0, [26])[1]


def test_ergebnissatz():
    art, text = ev.verdict_ergebnis(200, 16.04, 21, 98.34)
    assert art == "warning" and "Nach 200 Abfahrten" in text and "bei 16,0" in text and "98,3 %" in text
    assert ev.verdict_ergebnis(200, 20.9, 21, 99.9)[0] == "info"


def test_bereiche():
    assert ev.bereiche([8, 9, 10, 17]) == "8 bis 10, 17" and ev.bereiche([]) == "keines" and ev.bereiche([3]) == "3"
    assert ev.de(-0.04) == "0,0" and ev.de(3.14159, 2) == "3,14"
