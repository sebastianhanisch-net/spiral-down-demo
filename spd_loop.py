"""Die Schleife: Abfahrt für Abfahrt steuern, beobachten, Schutzniveau neu bestimmen.

Jede Regel ist eine kleine Klasse mit `benutze(los)` (welches y steuert diese Abfahrt) und `lerne(...)`. Anlauf w: die ersten w Abfahrten laufen mit
dem Start-y, die erste Neubestimmung folgt nach Abfahrt w (`aktiv` ab k >= w); die Daten des Anlaufs zählen mit. Alle Regeln sehen dieselben
Anfragen (gepaart)."""

from dataclasses import dataclass

import numpy as np

import spd_em
from spd_choice import TAU_MIN, bestes_y_im_modell, raten_aus_zeiten
from spd_nachfuehren import ereignisse, lernschritt, runde_los, schritt_potenz
from spd_rules import schutz_naiv, schutz_normal
from spd_world import abfahrt, baue_strom, ziehe_abfahrt

EM_SCHRITTE_ANFANG, EM_SCHRITTE, EM_ANFANG = 40, 10, 20     # EM-Schritte je Neubestimmung (warm gestartet), anfangs mehr
WAHL_JEDESMAL, WAHL_DANACH = 20, 10                         # Wahlmodell: die ersten 20 Neubestimmungen jedes Mal rechnen, danach jede zehnte
EXPONENT = 0.6                                              # Nachführen: Schritt A * k^(-0,6)


class Regel:
    def __init__(self, laeufe: int, y0: int, tafel):
        self.C = tafel.C
        self.preis = tafel.preis
        self.r = tafel.verhaeltnis
        self.zeilen = np.arange(laeufe)
        self.y = np.full(laeufe, int(y0), dtype=np.int64)
        self.n_neu = 0                                      # Zahl der Neubestimmungen

    def benutze(self, los):
        return self.y

    def lerne(self, benutzt, beob, k: int, aktiv: bool):
        raise NotImplementedError


class Fest(Regel):
    """Ein festes y (hier das beste), ohne Lernen."""

    def lerne(self, benutzt, beob, k, aktiv):
        pass


class Naiv(Regel):
    """Teure Verkäufe als Nachfrage: empirisches Quantil, Poisson-Mittel oder Normalfit über die ganze Historie, dann Littlewood."""

    def __init__(self, laeufe, y0, tafel, fassung: str):
        super().__init__(laeufe, y0, tafel)
        self.fassung = fassung
        self.zaehler = np.zeros((laeufe, tafel.C + 1))

    def lerne(self, benutzt, beob, k, aktiv):
        self.zaehler[self.zeilen, beob.teuer] += 1
        if aktiv:
            self.y = np.asarray(schutz_naiv(self.zaehler, self.fassung, self.r, self.C), dtype=np.int64)


class EM(Regel):
    """Entzensieren: ausgebuchte Abfahrten als „mindestens so viel“ (zensierte Normalverteilung, EM), dann Normalformel.

    Mit weniger als zwei nicht ausgebuchten Abfahrten wird ein Slot mehr geschützt (eingebaute Probierregel)."""

    def __init__(self, laeufe, y0, tafel):
        super().__init__(laeufe, y0, tafel)
        self.hu = np.zeros((laeufe, tafel.C + 1))
        self.hz = np.zeros((laeufe, tafel.C + 1))
        self.mu = np.full(laeufe, float(max(y0, 1)))
        self.sd = np.full(laeufe, float(max(np.sqrt(max(y0, 1)), 1.0)))

    def lerne(self, benutzt, beob, k, aktiv):
        voll = beob.ausgebucht
        self.hu[self.zeilen[~voll], beob.teuer[~voll]] += 1
        self.hz[self.zeilen[voll], beob.teuer[voll]] += 1
        if not aktiv:
            return
        self.n_neu += 1
        schritte = EM_SCHRITTE_ANFANG if self.n_neu <= EM_ANFANG + 1 else EM_SCHRITTE
        self.mu, self.sd = spd_em.em_normal(self.hu, self.hz, self.mu, self.sd, schritte)
        n = self.hu.sum(axis=1)
        self.y = np.where(n >= 2, schutz_normal(self.mu, self.sd, self.r, self.C), np.minimum(self.y + 1, self.C))


class Nachfuehren(Regel):
    """Schutzniveau direkt nachführen (Original der Linie): theta + gamma_k * (1[teure Verkäufe >= y] − r), ganze Slots per Los,
    gamma_k = A * k^(-0,6) mit A = teiler * C und k = Nummer der Abfahrt."""

    def __init__(self, laeufe, y0, tafel, teiler: float):
        super().__init__(laeufe, y0, tafel)
        self.theta = np.full((laeufe, 1), float(y0))
        self.folge = schritt_potenz(tafel.C * teiler, EXPONENT)

    def benutze(self, los):
        if self.n_neu:
            self.y = runde_los(self.theta, np.asarray(los)[:, None])[:, 0]
        return self.y

    def lerne(self, benutzt, beob, k, aktiv):
        if not aktiv:
            return
        self.n_neu += 1
        erreicht = ereignisse(benutzt[:, None], beob.teuer[:, None])
        self.theta = lernschritt(self.theta, self.r, erreicht, self.folge(k), self.C)


class Wahlmodell(Regel):
    """Raten der drei Typen aus Zeitstempeln (Annahme: konstante Raten), dann das im Modell beste y.

    Ohne genug Zeit in beiden Phasen sind die Raten nicht bestimmbar. Mit `probieren` wird dann ein Slot mehr oder weniger geschützt (`spd_choice`);
    ohne `probieren` wird F = 0 angenommen. `tau_min`: so viele Buchungszeiten je Phase gelten als genug. `offen_halten`: das Modell schließt
    billig nie ganz (y höchstens C − 1), damit weiter offene Zeit anfällt."""

    def __init__(self, laeufe, y0, tafel, probieren: bool = True, tau_min: float = TAU_MIN, offen_halten: bool = False):
        super().__init__(laeufe, y0, tafel)
        self.probieren, self.tau_min, self.offen_halten = probieren, tau_min, offen_halten
        self.summen = np.zeros((5, laeufe))                 # billig, teuer offen, teuer zu, tau_o, tau_c
        self.war_bestimmt = np.zeros(laeufe, dtype=bool)

    def raten(self):
        return raten_aus_zeiten(*self.summen, tau_min=self.tau_min)

    def lerne(self, benutzt, beob, k, aktiv):
        self.summen += np.stack([beob.billig, beob.teuer_offen, beob.teuer_zu, beob.tau_o, beob.tau_c])
        if not aktiv:
            return
        self.n_neu += 1
        raten = self.raten()
        dran = self.n_neu <= WAHL_JEDESMAL or (self.n_neu - WAHL_JEDESMAL) % WAHL_DANACH == 0
        if self.probieren:
            neu = np.where(~raten.offen_ok, benutzt - 1, np.where(~raten.zu_ok, benutzt + 1, self.y))
            rechnen = raten.bestimmbar & (dran | ~self.war_bestimmt)
        else:
            neu = self.y.copy()
            rechnen = np.full(len(neu), dran)               # raten_aus_zeiten setzt F = 0, solange eine Phase fehlt
        if rechnen.any():
            neu[rechnen] = bestes_y_im_modell(self.C, self.preis, raten.L[rechnen], raten.F[rechnen], raten.H[rechnen])
        self.war_bestimmt |= raten.bestimmbar
        self.y = np.clip(neu, 0, self.C - 1 if self.offen_halten else self.C).astype(np.int64)


@dataclass(frozen=True)
class Verlauf:
    """Ein Lauf einer Regel, alle Felder (Abfahrten, Läufe)."""
    y: np.ndarray
    billig: np.ndarray
    teuer: np.ndarray
    ausgebucht: np.ndarray


def lauf(auftraege: dict, C: int, lam, zeit: str, seed: int, abfahrten: int, laeufe: int) -> dict:
    """`auftraege`: Name -> (Regel-Objekt, Anlauf). Alle sehen dieselben Anfragen. Rückgabe Name -> Verlauf."""
    strom = baue_strom(lam, zeit)
    y = {name: np.empty((abfahrten, laeufe), dtype=np.int64) for name in auftraege}
    billig = {name: np.empty((abfahrten, laeufe), dtype=np.int16) for name in auftraege}
    teuer = {name: np.empty((abfahrten, laeufe), dtype=np.int16) for name in auftraege}
    voll = {name: np.empty((abfahrten, laeufe), dtype=bool) for name in auftraege}
    for i in range(abfahrten):
        k = i + 1
        typ, t, los = ziehe_abfahrt(strom, seed, k, laeufe)
        for name, (regel, anlauf) in auftraege.items():
            benutzt = regel.benutze(los).copy()
            beob = abfahrt(typ, t, benutzt, C)
            y[name][i], billig[name][i], teuer[name][i], voll[name][i] = benutzt, beob.billig, beob.teuer, beob.ausgebucht
            regel.lerne(benutzt, beob, k, k >= anlauf)
    return {name: Verlauf(y[name], billig[name], teuer[name], voll[name]) for name in auftraege}
