"""Jede Einheit an einer Mini-Instanz von Hand gerechnet (Handbeispiele, DEMO-PLAYBOOK §1b)."""

import itertools
from fractions import Fraction as Fr

import numpy as np
import pytest

import spd_chain
import spd_choice
import spd_regeln
import spd_rules
import spd_world

PREIS = Fr(5, 2)                                    # teurer Preis, billig = 1


def test_eine_anfrage():
    C = 3
    assert spd_chain.anfrage((0, 0), 0, 1, C) == (1, 0)          # nur billig, offen
    assert spd_chain.anfrage((2, 0), 0, 1, C) == (2, 0)          # nur billig, billig zu (2 = C - y): geht leer aus
    assert spd_chain.anfrage((2, 0), 1, 1, C) == (2, 1)          # flexibel weicht auf teuer aus
    assert spd_chain.anfrage((0, 0), 1, 1, C) == (1, 0)          # flexibel kauft billig, solange offen
    assert spd_chain.anfrage((0, 0), 2, 1, C) == (0, 1)          # nur teuer
    assert spd_chain.anfrage((2, 1), 2, 1, C) == (2, 1)          # voll


def test_zwei_anfragen_neun_folgen_ergeben_85_durch_32():
    """C = 2, y = 1, Typen 1/2, 1/4, 1/4: billig 15/16, teuer 11/16, Erlös 85/32 (Handbeispiel)."""
    p = (Fr(1, 2), Fr(1, 4), Fr(1, 4))
    billig = teuer = Fr(0)
    for a, b in itertools.product(range(3), repeat=2):
        z = spd_chain.anfrage(spd_chain.anfrage((0, 0), a, 1, 2), b, 1, 2)
        billig += p[a] * p[b] * z[0]
        teuer += p[a] * p[b] * z[1]
    assert (billig, teuer, billig + PREIS * teuer) == (Fr(15, 16), Fr(11, 16), Fr(85, 32))
    dist = spd_chain.verteilung_n(2, [1], 2, (0.5, 0.25, 0.25))[0]
    n = np.arange(3)
    assert dist.sum() == pytest.approx(1.0)
    assert dist.sum(axis=1) @ n + 2.5 * (dist.sum(axis=0) @ n) == pytest.approx(85 / 32)


def test_abfahrt_mit_zeitstempeln_von_hand():
    """C = 3, y = 1 (billig höchstens 2). Anfragen: nur billig 0,1; flexibel 0,2; nur teuer 0,3; nur billig 0,5; flexibel 0,7."""
    typ = np.array([[0, 1, 2, 0, 1]], dtype=np.int8)
    zeit = np.array([[0.1, 0.2, 0.3, 0.5, 0.7]])
    b = spd_world.abfahrt(typ, zeit, 1, 3)
    # billig voll nach der zweiten Anfrage (t = 0,2); der nur teure Kunde bekommt dann den letzten Slot (t = 0,3)
    assert (int(b.billig[0]), int(b.teuer_offen[0]), int(b.teuer_zu[0]), bool(b.ausgebucht[0])) == (2, 0, 1, True)
    assert float(b.tau_o[0]) == pytest.approx(0.2) and float(b.tau_c[0]) == pytest.approx(0.1)
    # y = 3: billig von Anfang an zu, keine offene Zeit; flexibel (0,2), nur teuer (0,3), flexibel (0,7) kaufen teuer
    b = spd_world.abfahrt(typ, zeit, 3, 3)
    assert (int(b.billig[0]), int(b.teuer[0]), float(b.tau_o[0])) == (0, 3, 0.0)
    assert float(b.tau_c[0]) == pytest.approx(0.7)
    # y = 0: billig nie zu, bis alles voll ist (dritte Anfrage)
    b = spd_world.abfahrt(typ, zeit, 0, 3)
    assert (int(b.billig[0]), int(b.teuer_offen[0]), int(b.teuer_zu[0])) == (2, 1, 0)
    assert float(b.tau_o[0]) == pytest.approx(0.3) and float(b.tau_c[0]) == 0.0


def test_littlewood_nimmt_groesser_nicht_groesser_gleich():
    """P(D >= 1) = 0,4 genau gleich dem Preisverhältnis 0,4: kein Schutz."""
    pmf = [0.6, 0.4]
    assert spd_regeln.littlewood(pmf, 2.5, 1.0) == 0
    assert spd_regeln.littlewood([0.59, 0.41], 2.5, 1.0) == 1
    assert int(spd_rules.schutz_empirisch(np.array([[6.0, 4.0]]), 0.4, 1)[0]) == 0


def test_blockfassungen_gegen_die_einzelfassung_von_littlewood():
    rng = np.random.default_rng(4)
    for _ in range(40):
        C = int(rng.integers(3, 30))
        zaehler = rng.integers(0, 5, C + 1).astype(float)
        zaehler[rng.integers(0, C + 1)] += 1
        r = float(rng.uniform(0.2, 0.8))
        pmf = zaehler / zaehler.sum()
        assert int(spd_rules.schutz_empirisch(zaehler[None, :], r, C)[0]) == spd_regeln.littlewood(pmf, 1.0, r, C)
        mu = float(pmf @ np.arange(C + 1))
        p = [np.exp(-mu)]
        for k in range(1, 200):
            p.append(p[-1] * mu / k)
        assert int(spd_rules.schutz_poisson(mu, r, C)[0]) == spd_regeln.littlewood(np.array(p), 1.0, r, C)


def test_naive_abbildung_im_basisfall_21_zu_18_fixpunkte_8_bis_17():
    tafel = spd_chain.tafel(50, (40.0, 15.0, 10.0), 2.5)
    f = spd_rules.abbildung(tafel, "empirisch")
    assert tafel.y_best == 21 and int(f[21]) == 18
    assert spd_rules.fixpunkte(f) == list(range(8, 18))
    assert spd_rules.pfad(f, 21) == [21, 18, 17]
    assert spd_rules.pfad(f, 0)[-1] == 8 and spd_rules.pfad(f, 50)[-1] == 17
    fp = spd_rules.abbildung(tafel, "poisson")
    assert spd_rules.fixpunkte(fp) == [11, 12, 13, 14]
    assert spd_rules.pfad(fp, 21)[:3] == [21, 17, 16] and spd_rules.pfad(fp, 21)[-1] == 14


def test_pfad_und_fixpunkte_auf_einer_hand_abbildung():
    f = np.array([1, 1, 2, 2, 3])
    assert spd_rules.fixpunkte(f) == [1, 2]
    assert spd_rules.pfad(f, 4) == [4, 3, 2]
    assert spd_rules.pfad(np.array([1, 0]), 0) == [0, 1, 0]             # Zyklus: der wiederholte Wert steht am Ende


def fluss(y, L, F, H, C=10):
    """Fluss-Fassung (Ankünfte gleichmäßig, ohne Zufallsschwankung): (billig, teuer, Anteil der Zeit mit offener billiger Klasse)."""
    offen = min(Fr(1), Fr(C - y) / (L + F))
    billig = (L + F) * offen
    teuer = min(Fr(C) - billig, H + F * (1 - offen))
    return billig, teuer, offen


def test_fluss_beispiel_der_app():
    folge = [Fr(10)]
    for _ in range(4):
        folge.append(fluss(folge[-1], 4, 4, 2)[1])
    assert folge == [10, 6, 4, 3, Fr(5, 2)]
    erloes = [fluss(y, 4, 4, 2)[0] + PREIS * fluss(y, 4, 4, 2)[1] for y in (10, 6, 4, 2)]
    assert erloes == [15, 14, Fr(27, 2), 13]
    assert max(range(11), key=lambda y: fluss(y, 4, 4, 2)[0] + PREIS * fluss(y, 4, 4, 2)[1]) == 10
    assert fluss(2, 4, 4, 2)[1] == 2 and all(fluss(y, 8, 0, 2)[1] == 2 for y in range(11))


def test_raten_aus_zeiten_von_hand():
    """Bei y = 6 im Fluss-Beispiel: Hälfte der Zeit offen, 4 billige, 1 teurer Verkauf offen, 3 teure danach -> L = 4, F = 4, H = 2."""
    billig, teuer, offen = fluss(6, 4, 4, 2)
    t_offen = 2 * offen
    r = spd_choice.raten_aus_zeiten(float(billig), float(t_offen), float(teuer - t_offen), float(offen), float(1 - offen), tau_min=0.5)
    assert (r.L[0], r.F[0], r.H[0]) == (4.0, 4.0, 2.0) and bool(r.bestimmbar[0])


def test_nie_geschlossen_ist_nicht_bestimmbar():
    r = spd_choice.raten_aus_zeiten(8.0, 2.0, 0.0, 1.0, 0.0)
    assert not r.bestimmbar[0] and bool(r.offen_ok[0]) and not r.zu_ok[0]
    assert (r.L[0], r.F[0], r.H[0]) == (8.0, 0.0, 2.0)          # F = 0 als Rückfall; (4, 4) und (8, 0) sehen gleich aus
    assert fluss(2, 4, 4, 2) == fluss(2, 8, 0, 2)
    r = spd_choice.raten_aus_zeiten(0.0, 0.0, 6.0, 0.0, 1.0)
    assert not r.offen_ok[0] and not r.bestimmbar[0]


def test_flexibler_anteil_wird_auf_den_gueltigen_bereich_begrenzt():
    r = spd_choice.raten_aus_zeiten(4.0, 3.0, 1.0, 1.0, 1.0)           # F + H < H
    assert r.F[0] == 0.0 and r.L[0] == 4.0
    r = spd_choice.raten_aus_zeiten(4.0, 1.0, 20.0, 1.0, 1.0)          # F + H - H > L + F
    assert r.F[0] == 4.0 and r.L[0] == 0.0


def test_bestes_y_im_modell_ist_21_bei_den_wahren_raten():
    assert spd_choice.bestes_y_im_modell(50, 2.5, 40.0, 15.0, 10.0).tolist() == [21]
    assert spd_choice.bestes_y_im_modell(50, 2.5, [40.0, 10.0], [15.0, 15.0], [10.0, 10.0]).tolist() == [21, 50]


def test_zeitprofile():
    assert spd_world.phasen((4, 2, 6), "0") == [(0.0, 1.0, (4.0, 2.0, 6.0))]
    assert spd_world.phasen((4, 2, 6), "danach") == [(0.0, 0.5, (4.0, 2.0, 0.0)), (0.5, 1.0, (0.0, 0.0, 6.0))]
    spaet = spd_world.phasen((10, 20, 30), "1")
    assert len(spaet) == 10
    assert sum(p[2][2] for p in spaet) == pytest.approx(30.0) and sum(p[2][0] for p in spaet) == pytest.approx(10.0)
    assert spaet[0][2][2] == pytest.approx(30 * 0.1 / 10) and spaet[-1][2][2] == pytest.approx(30 * 1.9 / 10)


def test_gezogene_zeiten_folgen_dem_profil():
    strom = spd_world.baue_strom((10.0, 5.0, 20.0), "danach")
    typ, zeit, los = spd_world.ziehe_abfahrt(strom, 3, 1, 2000)
    assert zeit[typ <= 1].max() < 0.5 and zeit[typ == 2].min() >= 0.5
    assert np.all(np.diff(zeit, axis=1) >= 0) and los.min() >= 0 and los.max() < 1
    assert (typ == 0).sum(axis=1).mean() == pytest.approx(10.0, rel=0.03)
    assert (typ == 2).sum(axis=1).mean() == pytest.approx(20.0, rel=0.03)


def test_obere_schranke_im_basisfall():
    """Freie Angebotswahl je Periode: 72,60 gegen 70,51 für das beste feste y."""
    assert spd_chain.wahl_dp(50, (40.0, 15.0, 10.0), 2.5) == pytest.approx(72.60, abs=0.005)
    assert spd_chain.tafel(50, (40.0, 15.0, 10.0), 2.5).erloes.max() == pytest.approx(70.51, abs=0.005)


def test_obere_schranke_von_hand_bei_zwei_perioden():
    """C = 1, nur teure Kunden mit 1 erwarteten Anfrage, 2 Perioden zu je 1/2: P(Verkauf) = 1 - 1/4, Wert 2,5 · 0,75."""
    assert spd_chain.wahl_dp(1, (0.0, 0.0, 1.0), 2.5, periode=0.5) == pytest.approx(2.5 * 0.75)
