"""Zufallsaufgaben und die Rechnungen hinter den eingefrorenen Tabellen (Messung; die Tabellen schreibt `tools/spd_make_tables.py`).

Zufallsaufgaben: C 30 oder 50; teurer Preis 1/U(0,25; 0,7) (billig = 1); Nachfrage nach teurer Leistung (F + H) U(0,3; 0,8)·C, davon der Anteil
U(0; 1) flexibel; nur billige Kunden L U(0,4; 1,2)·C. Mess- und Abstimmaufgaben haben getrennte Zufalls-Seeds."""

from dataclasses import dataclass

import numpy as np

import spd_chain
import spd_loop as L_
import spd_rng
import spd_rules

N_MESS, SEED_MESS, SEED_LERNEN = 120, 4001, 7000
N_ABSTIMMEN, SEED_ABSTIMMEN, SEED_LERNEN_AB = 40, 4101, 8100
N_ZEIT = 40                                     # Aufgaben mit verschobener Ankunft der teuren Kunden (die ersten N_ZEIT Messaufgaben)
LAEUFE, ABFAHRTEN, ANLAUF = 60, 200, 10
STARTS = ("null", "best", "C")
TEILER = {"nach_c30": 1 / 30, "nach_c10": 1 / 10, "nach_c5": 1 / 5, "nach_c2": 1 / 2, "nach_c1": 1.0}
NAIVE = ("naiv_emp", "naiv_poisson", "naiv_normal")
# Probierregeln des Wahlmodells (Kandidaten für die Abstimmung auf getrennten Aufgaben, vor dem Lauf festgelegt)
WAHL_VARIANTEN = {
    "wahl_probe05": {"tau_min": 0.5},
    "wahl_probe2": {"tau_min": 2.0},
    "wahl_probe5": {"tau_min": 5.0},
    "wahl_offen": {"tau_min": 2.0, "offen_halten": True},
    "wahl_f0": {"probieren": False, "tau_min": 0.5},
}
WAHL_GEWAEHLT = "wahl_probe5"            # auf getrennten Aufgaben gewählt (Mittel über die drei Starts); größter Kandidat der Reihe
FASSUNG_VON = {"naiv_emp": "empirisch", "naiv_poisson": "poisson", "naiv_normal": "normal"}


@dataclass(frozen=True)
class Aufgabe:
    C: int
    preis: float
    lam: tuple          # (L, F, H)
    phi: float          # flexibler Anteil an der Nachfrage nach teurer Leistung


def aufgaben(n: int, seed: int) -> list:
    g = spd_rng.SplitMix64(seed)

    def u(a, b):
        return a + (b - a) * g.random()

    liste = []
    for _ in range(n):
        C = (30, 50)[g.below(2)]
        preis = 1.0 / u(0.25, 0.7)
        hoch = u(0.3, 0.8) * C
        phi = g.random()
        L = round(u(0.4, 1.2) * C, 1)
        liste.append(Aufgabe(C, preis, (L, round(phi * hoch, 1), round((1 - phi) * hoch, 1)), phi))
    return liste


def regel(name: str, y0: int, tafel, laeufe: int):
    """Eine Regel der Demo nach ihrem Kurznamen."""
    if name in NAIVE:
        return L_.Naiv(laeufe, y0, tafel, FASSUNG_VON[name])
    if name == "em":
        return L_.EM(laeufe, y0, tafel)
    if name == "wahl":
        return L_.Wahlmodell(laeufe, y0, tafel, **WAHL_VARIANTEN[WAHL_GEWAEHLT])
    if name in WAHL_VARIANTEN:
        return L_.Wahlmodell(laeufe, y0, tafel, **WAHL_VARIANTEN[name])
    if name in TEILER:
        return L_.Nachfuehren(laeufe, y0, tafel, TEILER[name])
    if name == "bestes":
        return L_.Fest(laeufe, tafel.y_best, tafel)
    raise ValueError(name)


def startwert(name: str, tafel) -> int:
    return {"null": 0, "best": tafel.y_best, "C": tafel.C}[name]


def verlust(tafel, y: np.ndarray, fenster=(151, 200)) -> float:
    """Mittlerer Verlust in % des besten festen y über die Abfahrten des Fensters und alle Läufe."""
    a, b = fenster
    return float(100.0 - tafel.anteil()[y[a - 1:b]].mean())


def statistik(werte) -> dict:
    w = np.asarray(werte, dtype=float)
    return {"median": round(float(np.median(w)), 3), "mittel": round(float(w.mean()), 3), "q95": round(float(np.quantile(w, 0.95)), 3),
            "max": round(float(w.max()), 3), "ueber1": round(float(100 * np.mean(w > 1)), 1), "ueber5": round(float(100 * np.mean(w > 5)), 1), "n": int(w.size)}


def messe(aufgabe: Aufgabe, seed: int, kombis: list, zeit: str = "0", abfahrten: int = ABFAHRTEN, laeufe: int = LAEUFE):
    """`kombis`: Liste (Regel, Start, Anlauf). Rückgabe (Tafel, {Kombi: y (Abfahrten, Läufe)}); alle Kombis sehen dieselben Anfragen."""
    tafel = spd_chain.tafel(aufgabe.C, aufgabe.lam, aufgabe.preis, zeit)
    auftraege = {kombi: (regel(kombi[0], startwert(kombi[1], tafel), tafel, laeufe), kombi[2]) for kombi in kombis}
    verlaeufe = L_.lauf(auftraege, aufgabe.C, aufgabe.lam, zeit, seed, abfahrten, laeufe)
    return tafel, {kombi: v.y for kombi, v in verlaeufe.items()}


def abbildung_zaehlung(tafel, fassung: str) -> dict:
    """Wo endet die Abbildung ohne Stichprobenfehler vom besten y aus, relativ zum besten y?"""
    f = spd_rules.abbildung(tafel, fassung)
    folge = spd_rules.pfad(f, tafel.y_best)
    ende = folge[-1]
    return {"ende": ende, "diff": ende - tafel.y_best, "fest": bool(f[ende] == ende), "verlust": float(100.0 - tafel.anteil()[ende])}
