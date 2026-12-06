"""Orakel gegen die Definition: Aufzählung aller Typfolgen, Simulation einzelner Anfragen in reinem Python, zwei unabhängige Rechenwege für den Erlös."""

import itertools
import math

import numpy as np
import pytest

import spd_chain
import spd_formel
import spd_loop
import spd_raster
import spd_rng
import spd_world
from spd_choice import raten_aus_zeiten


def einzeln(anfragen, y, C):
    """Eine Abfahrt Anfrage für Anfrage nach der Definition: `anfragen` = Liste (Zeit, Typ). Rückgabe (billig, teuer offen, teuer zu, tau_o, tau_c)."""
    billig = teuer_offen = teuer_zu = 0
    schliesszeit = 0.0 if C - y <= 0 else None
    vollzeit = 0.0 if C <= 0 else None
    for t, typ in sorted(anfragen):
        if billig + teuer_offen + teuer_zu >= C:
            break
        offen = billig < C - y
        if typ == 0:
            if offen:
                billig += 1
        elif typ == 1:
            if offen:
                billig += 1
            else:
                teuer_zu += 1
        else:
            if offen:
                teuer_offen += 1
            else:
                teuer_zu += 1
        voll = billig + teuer_offen + teuer_zu >= C
        if schliesszeit is None and (billig >= C - y or voll):
            schliesszeit = t
        if voll and vollzeit is None:
            vollzeit = t
    tau_o = 1.0 if schliesszeit is None else schliesszeit
    if schliesszeit is None:
        tau_c = 0.0
    else:
        tau_c = max((1.0 if vollzeit is None else vollzeit) - tau_o, 0.0)
    return billig, teuer_offen, teuer_zu, tau_o, tau_c


@pytest.mark.parametrize("zeit", ["0", "1", "danach"])
def test_blockfassung_der_abfahrt_gleich_einzelschritten(zeit):
    C = 12
    strom = spd_world.baue_strom((9.0, 5.0, 4.0), zeit)
    typ, t, _ = spd_world.ziehe_abfahrt(strom, 5, 1, 300)
    for y in (0, 1, 5, 11, 12):
        beob = spd_world.abfahrt(typ, t, y, C)
        for r in range(typ.shape[0]):
            anfragen = [(float(t[r, i]), int(typ[r, i])) for i in range(typ.shape[1]) if typ[r, i] < 3]
            billig, to, tz, tau_o, tau_c = einzeln(anfragen, y, C)
            assert (beob.billig[r], beob.teuer_offen[r], beob.teuer_zu[r]) == (billig, to, tz), (y, r)
            assert beob.tau_o[r] == pytest.approx(tau_o), (y, r)
            assert beob.tau_c[r] == pytest.approx(tau_c), (y, r)


def test_kette_gegen_aufzaehlung_aller_typfolgen():
    p = (0.5, 0.3, 0.2)
    C, n = 3, 6
    for y in range(C + 1):
        brute = np.zeros((C + 1, C + 1))
        for folge in itertools.product(range(3), repeat=n):
            billig, to, tz, _, _ = einzeln([(i, typ) for i, typ in enumerate(folge)], y, C)
            brute[billig, to + tz] += math.prod(p[i] for i in folge)
        np.testing.assert_allclose(spd_chain.verteilung_n(n, [y], C, p)[0], brute, atol=1e-12)


@pytest.mark.parametrize("zeit", ["0", "0.5", "danach"])
def test_kette_gegen_simulation_mit_zeitstempeln(zeit):
    C, lam, preis, laeufe = 14, (9.0, 6.0, 4.0), 2.5, 4000
    tafel = spd_chain.tafel(C, lam, preis, zeit)
    strom = spd_world.baue_strom(lam, zeit)
    summen = {y: [] for y in (0, 4, 9, 14)}
    for k in range(1, 9):
        typ, t, _ = spd_world.ziehe_abfahrt(strom, 11, k, laeufe)
        for y in summen:
            beob = spd_world.abfahrt(typ, t, y, C)
            summen[y].append(beob.billig + preis * beob.teuer)
    for y, werte in summen.items():
        w = np.concatenate(werte)
        assert abs(w.mean() - tafel.erloes[y]) < 4.5 * w.std() / math.sqrt(len(w)) + 1e-9, y


def test_formel_gleich_kette_auf_zufallsraten():
    g = spd_rng.SplitMix64(99)
    for _ in range(25):
        C = (8, 17, 30)[g.below(3)]
        preis = 1.2 + 3 * g.random()
        lam = [(0.0 if g.random() < 0.15 else 1.4 * C * g.random()) for _ in range(3)]
        kette = spd_chain.tafel(C, lam, preis).erloes
        formel = spd_formel.erloes_formel(C, preis, [lam[0]], [lam[1]], [lam[2]])[0]
        np.testing.assert_allclose(formel, kette, atol=1e-7, err_msg=f"C={C} preis={preis} lam={lam}")


def test_formel_im_block_gleich_einzeln():
    L = np.array([0.0, 40.0, 3.5, 80.0])
    F = np.array([0.0, 15.0, 0.0, 40.0])
    H = np.array([0.0, 10.0, 12.0, 40.0])
    block = spd_formel.erloes_formel(50, 2.5, L, F, H)
    for i in range(len(L)):
        np.testing.assert_allclose(block[i], spd_formel.erloes_formel(50, 2.5, [L[i]], [F[i]], [H[i]])[0], atol=1e-9)


def test_bestes_y_ohne_flexible_kunden_und_billig_zuerst_ist_littlewood():
    """Im Fall F = 0 mit „billig zuerst“ ist das beste feste y das Littlewood-y der teuren Poisson-Nachfrage (Definition: größtes y mit P(D >= y) > r)."""
    C, L, H, preis = 30, 28.0, 9.0, 2.5

    def pmf(m, n=120):
        p = [math.exp(-m)]
        for k in range(1, n):
            p.append(p[-1] * m / k)
        return np.array(p)

    pl, ph = pmf(L), pmf(H)
    erloes = []
    for y in range(C + 1):
        wert = 0.0
        for d, p in enumerate(pl):
            billig = min(d, C - y)
            wert += p * (billig + preis * float(ph @ np.minimum(np.arange(len(ph)), C - billig)))
        erloes.append(wert)
    kleinstes_ueber = max(v for v in range(C + 1) if ph[v:].sum() > 1 / preis)
    assert int(np.argmax(erloes)) == kleinstes_ueber


def test_raten_schaetzer_trifft_die_wahren_raten_bei_vielen_abfahrten():
    C, lam = 50, (40.0, 15.0, 10.0)
    strom = spd_world.baue_strom(lam, "0")
    summen = np.zeros((5, 200))
    for k in range(1, 201):
        typ, t, _ = spd_world.ziehe_abfahrt(strom, 3, k, 200)
        beob = spd_world.abfahrt(typ, t, 21, C)
        summen += np.stack([beob.billig, beob.teuer_offen, beob.teuer_zu, beob.tau_o, beob.tau_c])
    raten = raten_aus_zeiten(*summen.sum(axis=1))
    assert raten.bestimmbar[0]
    assert raten.L[0] == pytest.approx(40.0, rel=0.03)
    assert raten.F[0] == pytest.approx(15.0, rel=0.06)
    assert raten.H[0] == pytest.approx(10.0, rel=0.04)


def test_schleife_gepaart_und_verlaengerbar():
    """Alle Regeln sehen dieselben Anfragen; eine längere Reihe ändert die früheren Abfahrten nicht."""
    a = spd_raster.Aufgabe(30, 2.5, (20.0, 8.0, 6.0), 0.57)
    _, y1 = spd_raster.messe(a, 7, [("naiv_emp", "best", 10), ("em", "best", 10)], abfahrten=30, laeufe=20)
    _, y2 = spd_raster.messe(a, 7, [("naiv_emp", "best", 10)], abfahrten=45, laeufe=20)
    np.testing.assert_array_equal(y1[("naiv_emp", "best", 10)], y2[("naiv_emp", "best", 10)][:30])
    assert y1[("em", "best", 10)].shape == (30, 20)


def test_naive_regel_gegen_schleife_in_reinem_python():
    """Die ganze naive Schleife (empirisches Quantil, Anlauf) Lauf für Lauf nachgerechnet."""
    C, preis, anlauf, y0 = 10, 2.5, 3, 4
    lam = (7.0, 3.0, 2.0)
    strom = spd_world.baue_strom(lam, "0")
    tafel = spd_chain.tafel(C, lam, preis)
    regel = spd_loop.Naiv(3, y0, tafel, "empirisch")
    v = spd_loop.lauf({"n": (regel, anlauf)}, C, lam, "0", 4, 25, 3)["n"]
    for r in range(3):
        y, gesehen = y0, []
        for k in range(1, 26):
            typ, t, _ = spd_world.ziehe_abfahrt(strom, 4, k, 3)
            anfragen = [(float(t[r, i]), int(typ[r, i])) for i in range(typ.shape[1]) if typ[r, i] < 3]
            assert v.y[k - 1, r] == y
            _, to, tz, _, _ = einzeln(anfragen, y, C)
            gesehen.append(to + tz)
            if k >= anlauf:
                passt = [w for w in range(C + 1) if sum(g >= w for g in gesehen) / len(gesehen) > 1 / preis + 1e-12]
                y = max(passt) if passt else 0
