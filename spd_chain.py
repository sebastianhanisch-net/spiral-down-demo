"""Exakte Verteilung der Verkäufe einer Abfahrt je Schutzniveau (Markovkette über Anfragen), Erlöstafel und obere Schranke.

Zustand (a, b) = (billig verkauft, teuer verkauft). Die Zahl der Anfragen ist je Zeitabschnitt Poisson-verteilt, die Typen sind unabhängig mit den
Anteilen des Abschnitts. Alle y werden in einem Durchgang gerechnet (erste Achse). Der erwartete Erlös jedes y ist damit exakt (bis auf die
abgeschnittenen Poisson-Tails, Summe der Wahrscheinlichkeiten über 1 − 1e-12)."""

from dataclasses import dataclass

import numpy as np

import spd_world


def anfrage(zustand: tuple, typ: int, y: int, C: int) -> tuple:
    """Neuer Zustand (billig, teuer) nach einer Anfrage vom Typ 0 (nur billig), 1 (flexibel) oder 2 (nur teuer)."""
    a, b = zustand
    if a + b >= C:
        return a, b
    offen = a < C - y
    if typ == 0:
        return (a + 1, b) if offen else (a, b)
    if typ == 1:
        return (a + 1, b) if offen else (a, b + 1)
    return a, b + 1


def _masken(ys: np.ndarray, C: int):
    a = np.arange(C + 1)[:, None]
    b = np.arange(C + 1)[None, :]
    platz = a + b < C
    offen = platz[None, :, :] & (a[None, :, :] < (C - ys)[:, None, None])
    return offen, platz[None, :, :] & ~offen


def schritt(dist: np.ndarray, offen: np.ndarray, zu: np.ndarray, p) -> np.ndarray:
    """Eine Anfrage mit Typwahrscheinlichkeiten p = (L, F, H) auf die ganze Verteilung `dist` (Y, C+1, C+1)."""
    pL, pF, pH = p
    m = dist * offen                    # Masse in Zuständen mit offener billiger Klasse
    z = dist * zu                       # Masse in Zuständen mit geschlossener billiger Klasse und Platz
    neu = dist - m - (pF + pH) * z      # bleibt stehen: voll, oder „nur billig“ bei geschlossener Klasse
    neu[:, 1:, :] += (pL + pF) * m[:, :-1, :]
    neu[:, :, 1:] += pH * m[:, :, :-1] + (pF + pH) * z[:, :, :-1]
    return neu


def start_verteilung(n_y: int, C: int) -> np.ndarray:
    dist = np.zeros((n_y, C + 1, C + 1))
    dist[:, 0, 0] = 1.0
    return dist


def verteilung_n(n: int, ys, C: int, p) -> np.ndarray:
    """Verteilung nach genau n Anfragen (für Handbeispiele und Aufzählungs-Orakel)."""
    ys = np.atleast_1d(np.asarray(ys, dtype=np.int64))
    offen, zu = _masken(ys, C)
    dist = start_verteilung(len(ys), C)
    for _ in range(n):
        dist = schritt(dist, offen, zu, p)
    return dist


def verteilung(C: int, ys, zahlen_je_phase) -> np.ndarray:
    """Verteilung (Y, billig, teuer) am Ende der Buchungszeit. `zahlen_je_phase`: Folge von (erwartete Zahl L, F, H), nacheinander."""
    ys = np.atleast_1d(np.asarray(ys, dtype=np.int64))
    offen, zu = _masken(ys, C)
    dist = start_verteilung(len(ys), C)
    for zahlen in zahlen_je_phase:
        mittel = float(sum(zahlen))
        if mittel <= 0:
            continue
        p = tuple(float(x) / mittel for x in zahlen)
        gewicht = np.exp(-mittel)
        summe = gewicht * dist
        gesamt = gewicht
        lauf = dist
        n = 0
        while n < mittel or gesamt < 1.0 - 1e-12:
            n += 1
            lauf = schritt(lauf, offen, zu, p)
            gewicht *= mittel / n
            summe += gewicht * lauf
            gesamt += gewicht
            if n > mittel + 20.0 * np.sqrt(mittel) + 30:
                break
        dist = summe / gesamt
    return dist


@dataclass(frozen=True)
class Tafel:
    """Exakte Kennzahlen je Schutzniveau y = 0..C einer Aufgabe."""
    C: int
    preis: float                # teurer Preis (billig = 1)
    erloes: np.ndarray          # (C+1,) erwarteter Erlös je Abfahrt
    pmf_billig: np.ndarray      # (C+1, C+1): y, billige Verkäufe
    pmf_teuer: np.ndarray       # (C+1, C+1): y, teure Verkäufe

    @property
    def y_best(self) -> int:
        return int(np.argmax(self.erloes))

    @property
    def verhaeltnis(self) -> float:
        return 1.0 / self.preis

    def anteil(self) -> np.ndarray:
        """Erwarteter Erlös je y in Prozent des besten festen y."""
        bestes = self.erloes.max()
        return 100.0 * self.erloes / bestes if bestes > 0 else np.full(self.C + 1, 100.0)


def tafel(C: int, lam, preis: float, zeit: str = "0") -> Tafel:
    zahlen = [teil[2] for teil in spd_world.phasen(lam, zeit)]
    dist = verteilung(C, np.arange(C + 1), zahlen)
    billig = dist.sum(axis=2)
    teuer = dist.sum(axis=1)
    n = np.arange(C + 1)
    return Tafel(C, float(preis), billig @ n + preis * (teuer @ n), billig, teuer)


def wahl_dp(C: int, lam, preis: float, zeit: str = "0", periode: float = 0.05) -> float:
    """Obere Schranke zum Vergleich: wer in jeder kleinen Periode frei entscheidet, was offen ist (nur teuer, beides oder nichts), und Restplatz und
    Zeit kennt. Höchstens eine Anfrage je Periode; `periode` ist die erwartete Zahl der Anfragen je Periode."""
    V = np.zeros(C + 1)
    for _, _, (L, F, H) in reversed(spd_world.phasen(lam, zeit)):
        T = max(int(np.ceil((L + F + H) / periode)), 1)
        pl, pf, ph = L / T, F / T, H / T
        for _ in range(T):
            d = V[1:] - V[:-1]
            beides = (pl + pf) * (1.0 - d) + ph * (preis - d)
            nur_teuer = (pf + ph) * (preis - d)
            neu = V.copy()
            neu[1:] += np.maximum(np.maximum(beides, nur_teuer), 0.0)
            V = neu
    return float(V[C])
