"""Randfälle der Kernroutinen: leere Nachfrage, ganz offene und ganz geschlossene billige Klasse, fehlende Kundenarten, kein „geschlossen“."""

import numpy as np
import pytest

import spd_chain
import spd_choice
import spd_evaluation as ev
import spd_formel
import spd_rules
import spd_world


def test_ohne_nachfrage_ist_jedes_y_gleich_und_die_anteile_sind_hundert():
    tafel = spd_chain.tafel(10, (0.0, 0.0, 0.0), 2.5)
    assert tafel.y_best == 0 and (tafel.erloes == 0).all() and (tafel.anteil() == 100).all()
    for fassung in ("empirisch", "poisson", "normal"):
        assert ev.spirale(tafel, fassung, 7).ende <= 1


def test_billig_ganz_offen_und_ganz_zu():
    """y = 0: billig schließt nie, wer flexibel ist, kauft nie teuer. y = C: billig ist nie offen, wer nur billig zahlt, kauft nichts."""
    strom = spd_world.baue_strom((5.0, 4.0, 3.0), "0")
    typ, t, _ = spd_world.ziehe_abfahrt(strom, 1, 1, 300)
    auf = spd_world.abfahrt(typ, t, 0, 40)
    assert (auf.teuer_zu == 0).all() and (auf.tau_c == 0).all() and (auf.tau_o == 1).all()
    assert (auf.billig == (typ <= 1).sum(axis=1)).all() and (auf.teuer == (typ == 2).sum(axis=1)).all()
    zu = spd_world.abfahrt(typ, t, 40, 40)
    assert (zu.billig == 0).all() and (zu.tau_o == 0).all() and (zu.teuer == ((typ == 1) | (typ == 2)).sum(axis=1)).all()


@pytest.mark.parametrize("lam", [(0.0, 4.0, 3.0), (6.0, 0.0, 3.0), (6.0, 4.0, 0.0)])
def test_fehlende_kundenart_ist_in_formel_und_kette_gleich(lam):
    tafel = spd_chain.tafel(8, lam, 2.5)
    np.testing.assert_allclose(spd_formel.erloes_formel(8, 2.5, *lam)[0], tafel.erloes, atol=1e-8)


def test_ohne_geschlossene_zeit_sind_die_raten_nicht_bestimmbar():
    r = spd_choice.raten_aus_zeiten(8.0, 2.0, 0.0, 1.0, 0.0)
    assert not r.bestimmbar[0] and r.offen_ok[0] and not r.zu_ok[0] and r.F[0] == 0


def test_ohne_offene_zeit_ist_alles_offene_null():
    r = spd_choice.raten_aus_zeiten(0.0, 0.0, 9.0, 0.0, 1.0)
    assert not r.bestimmbar[0] and r.H[0] == 0 and r.L[0] == 0 and r.F[0] == 0


def test_f_wird_auf_null_und_auf_die_billigen_begrenzt():
    unten = spd_choice.raten_aus_zeiten(4.0, 3.0, 1.0, 1.0, 1.0)                 # nach dem Schließen weniger teure als davor
    assert unten.F[0] == 0 and unten.L[0] == 4
    oben = spd_choice.raten_aus_zeiten(2.0, 0.0, 9.0, 1.0, 1.0)                  # mehr Ausweichen als billige Käufe
    assert oben.F[0] == 2 and oben.L[0] == 0


def test_pfad_bricht_bei_zyklus_ab():
    f = np.array([1, 2, 1])
    assert spd_rules.pfad(f, 0) == [0, 1, 2, 1] and spd_rules.fixpunkte(f) == []


def test_littlewood_verlangt_echt_groesser():
    """P(Wert >= 1) = r genau: Gleichstand, die Regel schützt nicht."""
    zaehler = np.array([[3.0, 2.0]])                                              # P(>= 1) = 0,4
    assert spd_rules.schutz_empirisch(zaehler, 0.4, 1)[0] == 0
    assert spd_rules.schutz_empirisch(zaehler, 0.39, 1)[0] == 1


def test_zeitprofil_erhaelt_die_erwarteten_zahlen():
    for zeit in ("0", "0.25", "1", "danach"):
        summe = np.sum([teil[2] for teil in spd_world.phasen((7.0, 3.0, 5.0), zeit)], axis=0)
        np.testing.assert_allclose(summe, (7.0, 3.0, 5.0), atol=1e-12)
        assert min(min(teil[2]) for teil in spd_world.phasen((7.0, 3.0, 5.0), zeit)) >= 0
