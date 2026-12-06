"""Eigenschaften, Randfälle und Zweig-Test (jede Regel weicht irgendwo von den anderen ab)."""

import itertools

import numpy as np
import pytest

import spd_chain
import spd_evaluation as ev
import spd_loop
import spd_raster
import spd_rules
import spd_world

AUFGABEN = spd_raster.aufgaben(12, 555)


@pytest.mark.parametrize("a", AUFGABEN)
def test_teure_verkaeufe_wachsen_stochastisch_mit_y(a):
    tafel = spd_chain.tafel(a.C, a.lam, a.preis)
    ueber = np.cumsum(tafel.pmf_teuer[:, ::-1], axis=1)[:, ::-1]              # P(teuer >= v) je y
    assert (np.diff(ueber, axis=0) >= -1e-10).all()
    f = spd_rules.abbildung(tafel, "empirisch")
    assert (np.diff(f) >= 0).all()                                            # also ist die empirische Abbildung monoton
    assert np.all(spd_rules.pfad(f, a.C)[-1] == f[spd_rules.pfad(f, a.C)[-1]])


def test_ohne_flexible_kunden_ist_die_teure_nachfrage_unabhaengig_von_y():
    """Bei so viel Platz, dass nichts ausverkauft ist, sind teure Verkäufe = Nachfrage: für jedes y dieselbe Verteilung."""
    tafel = spd_chain.tafel(60, (8.0, 0.0, 9.0), 2.5)
    for y in (30, 40, 50):
        np.testing.assert_allclose(tafel.pmf_teuer[y], tafel.pmf_teuer[30], atol=1e-9)
    tafel_f = spd_chain.tafel(60, (8.0, 4.0, 9.0), 2.5)
    assert np.abs(tafel_f.pmf_teuer[50] - tafel_f.pmf_teuer[55]).max() > 1e-3   # mit flexiblen Kunden nicht


@pytest.mark.parametrize("a", AUFGABEN)
def test_nachfuehren_steigt_genau_dort_wo_die_abbildung_nicht_unter_y_liegt(a):
    """Drift des Nachführens: P(teure Verkäufe unter y >= y) > r genau dann, wenn F(y) >= y (für y >= 1)."""
    tafel = spd_chain.tafel(a.C, a.lam, a.preis)
    f = spd_rules.abbildung(tafel, "empirisch")
    for y in range(1, a.C + 1):
        assert (tafel.pmf_teuer[y, y:].sum() > tafel.verhaeltnis + 1e-9) == (f[y] >= y), y


@pytest.mark.parametrize("a", AUFGABEN)
@pytest.mark.parametrize("zeit", ["0", "danach"])
def test_teure_verkaeufe_sind_pfadweise_nicht_fallend_in_y(a, zeit):
    """Dieselben Anfragen, mehr Schutz: nie weniger teure und nie mehr billige Verkäufe (Grundlage der Monotonie)."""
    strom = spd_world.baue_strom(a.lam, zeit)
    typ, t, _ = spd_world.ziehe_abfahrt(strom, 5, 1, 200)
    vorher = spd_world.abfahrt(typ, t, 0, a.C)
    for y in range(1, a.C + 1):
        b = spd_world.abfahrt(typ, t, y, a.C)
        assert (b.teuer >= vorher.teuer).all() and (b.billig <= vorher.billig).all(), y
        vorher = b


@pytest.mark.parametrize("zeit", ["0", "0.75", "danach"])
def test_gesamtverkaeufe_nie_ueber_der_kapazitaet(zeit):
    strom = spd_world.baue_strom((30.0, 20.0, 15.0), zeit)
    typ, t, _ = spd_world.ziehe_abfahrt(strom, 2, 3, 400)
    for y in (0, 7, 20, 40):
        b = spd_world.abfahrt(typ, t, y, 40)
        assert (b.billig + b.teuer <= 40).all() and (b.billig <= 40 - y).all()
        assert (b.tau_o >= 0).all() and (b.tau_o <= 1).all() and (b.tau_c >= 0).all() and (b.tau_o + b.tau_c <= 1 + 1e-12).all()


@pytest.mark.parametrize("lam", [(0.0, 15.0, 10.0), (40.0, 0.0, 10.0), (40.0, 15.0, 0.0), (0.0, 0.0, 0.0), (80.0, 40.0, 40.0)])
@pytest.mark.parametrize("zeit", ["0", "danach"])
def test_randfaelle_der_nachfrage_laufen_durch(lam, zeit):
    a = spd_raster.Aufgabe(20, 2.5, lam, 0.5)
    kombis = [(n, s, 1) for n in ("naiv_emp", "naiv_poisson", "naiv_normal", "em", "wahl", "nach_c2", "wahl_f0") for s in spd_raster.STARTS]
    tafel, y = spd_raster.messe(a, 1, kombis, zeit=zeit, abfahrten=15, laeufe=12)
    for k, werte in y.items():
        assert werte.min() >= 0 and werte.max() <= 20, k
    assert np.isfinite(tafel.anteil()).all()


def test_probieren_bei_fehlender_phase_und_der_vergleich_ohne_probieren():
    """Bei y = C gibt es nie eine offene Zeit, bei y = 0 und wenig Nachfrage nie eine geschlossene: dann probiert das Wahlmodell einen Slot.
    Ohne Probieren (F = 0 annehmen) hat es bei y = C gar nichts über billig und teuer-offen gesehen und öffnet ganz (y = 0)."""
    a = spd_raster.Aufgabe(20, 2.5, (15.0, 6.0, 5.0), 0.5)
    tafel = spd_chain.tafel(20, a.lam, a.preis)
    v = spd_loop.lauf({"x": (spd_loop.Wahlmodell(8, 20, tafel), 1)}, 20, a.lam, "0", 1, 3, 8)["x"]
    assert v.y[0].tolist() == [20] * 8 and v.y[1].tolist() == [19] * 8
    v = spd_loop.lauf({"x": (spd_loop.Wahlmodell(8, 0, tafel), 1)}, 20, (3.0, 1.0, 1.0), "0", 1, 3, 8)["x"]
    assert v.y[1].tolist() == [1] * 8
    v = spd_loop.lauf({"x": (spd_loop.Wahlmodell(8, 20, tafel, probieren=False), 1)}, 20, a.lam, "0", 1, 3, 8)["x"]
    assert v.y[1].tolist() == [0] * 8


def test_offen_halten_schliesst_billig_nie_ganz():
    a = spd_raster.Aufgabe(20, 2.5, (4.0, 8.0, 8.0), 0.5)
    tafel = spd_chain.tafel(20, a.lam, a.preis)
    assert tafel.y_best == 20
    v = spd_loop.lauf({"x": (spd_loop.Wahlmodell(10, 10, tafel, offen_halten=True), 1)}, 20, a.lam, "0", 1, 30, 10)["x"]
    assert v.y[1:].max() <= 19


def test_anlauf_laeuft_mit_dem_startwert():
    a = spd_raster.Aufgabe(30, 2.5, (20.0, 8.0, 6.0), 0.57)
    kombis = [(n, "best", 7) for n in ("naiv_emp", "naiv_poisson", "em", "wahl", "nach_c2")]
    tafel, y = spd_raster.messe(a, 1, kombis, abfahrten=20, laeufe=30)
    for k, werte in y.items():
        assert (werte[:7] == tafel.y_best).all(), k
        assert (werte[7:] != tafel.y_best).any(), k                           # ab Abfahrt 8 darf sich etwas bewegen


def test_jede_regel_weicht_auf_irgendeiner_aufgabe_ab():
    """Zweig-Test: je zwei verschiedene Einstellungen führen auf mindestens einer Aufgabe zu verschiedenen y; das gewählte Wahlmodell ist genau seine Variante."""
    namen = ["naiv_emp", "naiv_poisson", "naiv_normal", "em", "nach_c30", "nach_c10", "nach_c5", "nach_c2", "nach_c1", *spd_raster.WAHL_VARIANTEN, "wahl"]
    aufgaben = AUFGABEN[:4] + [spd_raster.Aufgabe(20, 2.5, (4.0, 8.0, 8.0), 0.5)]
    alle = []
    for i, a in enumerate(aufgaben):
        _, y = spd_raster.messe(a, 100 + i, [(n, s, 10) for n in namen for s in spd_raster.STARTS], abfahrten=80, laeufe=20)
        alle.append(y)
    gleich = [(n, m) for n, m in itertools.combinations(namen, 2) if all(np.array_equal(y[(n, s, 10)], y[(m, s, 10)]) for y in alle for s in spd_raster.STARTS)]
    assert gleich == [(spd_raster.WAHL_GEWAEHLT, "wahl")], gleich


def test_die_gewaehlten_einstellungen_sind_die_abgestimmten():
    import spd_tables

    d = spd_tables.lade()["abstimmen"]
    assert d["gewaehlt"] == ev.NACH_ABGESTIMMT
    assert d["gewaehlt_wahl"] == spd_raster.WAHL_GEWAEHLT


@pytest.mark.parametrize("laeufe", [1, 3])
def test_formel_und_regeln_mit_wenigen_laeufen(laeufe):
    a = spd_raster.Aufgabe(12, 2.0, (9.0, 3.0, 3.0), 0.5)
    _, y = spd_raster.messe(a, 1, [("wahl", "best", 1), ("em", "best", 1)], abfahrten=12, laeufe=laeufe)
    assert y[("wahl", "best", 1)].shape == (12, laeufe)
