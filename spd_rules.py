"""Die naiven Rechenregeln (blockweise über viele Läufe) und die Abbildung y -> nächstes y ohne Stichprobenfehler.

Littlewood in dieser Linie: größtes y mit P(D1 >= y) > Preisverhältnis r (r = billiger Preis / teurer Preis), auch bei empirischer Verteilung.
Die naive Regel setzt für D1 die teuren Verkäufe ein, also eine Größe, die selbst vom benutzten y abhängt. Die Einzelfassung von Littlewood steht in
`spd_regeln.py` (Kopie des Originals der Linie); die Blockfassung hier wird gegen sie geprüft."""

from statistics import NormalDist

import numpy as np

from spd_regeln import TOLERANZ

VAR_MIN = 0.25          # kleinste Varianz beim Normalfit (Streuung mindestens 0,5)


def letzte_wahre_spalte(maske: np.ndarray) -> np.ndarray:
    """Je Zeile der größte Index mit True, 0 wenn keiner."""
    n = maske.shape[-1]
    return np.where(maske.any(axis=-1), n - 1 - np.argmax(maske[..., ::-1], axis=-1), 0)


def schutz_empirisch(zaehler: np.ndarray, r: float, C: int) -> np.ndarray:
    """Littlewood auf der empirischen Verteilung: `zaehler[..., v]` = Zahl der Beobachtungen mit Wert v (v = 0..C)."""
    n = zaehler.sum(axis=-1, keepdims=True)
    mindestens = np.cumsum(zaehler[..., ::-1], axis=-1)[..., ::-1] / np.maximum(n, 1e-300)
    return np.minimum(letzte_wahre_spalte(mindestens > r + TOLERANZ), C)


def schutz_poisson(mittel, r: float, C: int) -> np.ndarray:
    """Größtes y <= C mit P(Poisson(mittel) >= y) > r."""
    mittel = np.atleast_1d(np.asarray(mittel, dtype=float))
    p = np.empty(mittel.shape + (C + 1,))
    p[..., 0] = np.exp(-mittel)
    p[..., 1:] = mittel[..., None] / np.arange(1, C + 1)
    p = np.cumprod(p, axis=-1)
    mindestens = np.ones_like(p)
    mindestens[..., 1:] = 1.0 - np.cumsum(p[..., :-1], axis=-1)
    return letzte_wahre_spalte(mindestens > r + TOLERANZ)


def schutz_normal(mu, sd, r: float, C: int) -> np.ndarray:
    """Normalformel mu + sd * Phi^-1(1 - r), auf ganze Slots gerundet (halbe aufwärts) und auf 0..C begrenzt."""
    z = NormalDist().inv_cdf(1.0 - r)
    return np.clip(np.floor(np.asarray(mu) + np.asarray(sd) * z + 0.5), 0, C).astype(np.int64)


def momente(zaehler: np.ndarray):
    """(Mittel, Streuung) aus Histogrammen auf 0..V-1; Streuung mindestens 0,5."""
    v = np.arange(zaehler.shape[-1], dtype=float)
    n = np.maximum(zaehler.sum(axis=-1), 1e-300)
    mu = (zaehler @ v) / n
    return mu, np.sqrt(np.maximum((zaehler @ (v * v)) / n - mu * mu, VAR_MIN))


def schutz_naiv(zaehler: np.ndarray, fassung: str, r: float, C: int) -> np.ndarray:
    """Nächstes y aus den Häufigkeiten (oder Wahrscheinlichkeiten) der teuren Verkäufe, je Zeile."""
    if fassung == "empirisch":
        return schutz_empirisch(zaehler, r, C)
    mu, sd = momente(zaehler)
    if fassung == "poisson":
        return schutz_poisson(mu, r, C)
    if fassung == "normal":
        return schutz_normal(mu, sd, r, C)
    raise ValueError(f"unbekannte Fassung {fassung!r}")


def abbildung(tafel, fassung: str) -> np.ndarray:
    """f[y] = nächstes y, wenn die Verteilung der teuren Verkäufe unter y genau bekannt wäre (kein Stichprobenfehler)."""
    return np.asarray(schutz_naiv(tafel.pmf_teuer, fassung, tafel.verhaeltnis, tafel.C), dtype=np.int64).reshape(tafel.C + 1)


def fixpunkte(f: np.ndarray) -> list:
    return [y for y in range(len(f)) if int(f[y]) == y]


def pfad(f: np.ndarray, y0: int) -> list:
    """Folge y0, f(y0), ... bis zum Fixpunkt (oder bis sich ein Wert wiederholt: dann Zyklus, letzter Eintrag = wiederholter Wert)."""
    folge = [int(y0)]
    while True:
        neu = int(f[folge[-1]])
        if neu == folge[-1]:
            return folge
        folge.append(neu)
        if neu in folge[:-1]:
            return folge
