"""Die Welt der Demo: eine Abfahrt mit C Slots, zwei Preise, drei Kundentypen, Ankünfte mit Zeitstempeln.

Typ 0 „nur billig“ (L) kauft nur den billigen Preis; Typ 1 „flexibel“ (F) würde teuer zahlen, kauft aber billig, solange billig offen ist;
Typ 2 „nur teuer“ (H) kauft nur den teuren Preis. Je Typ ist die Zahl der Anfragen Poisson-verteilt. Billig ist offen, solange weniger als
C − y billige Slots verkauft sind und ein Slot frei ist (y = Schutzniveau). Die Buchungszeit ist [0, 1].

Zeitprofil der Ankünfte (`zeit`): "0" = alle Typen gleichmäßig; "0.25" bis "1" = die nur teuer kaufenden Kunden mit Dichte 1 + d·(2t − 1) in
zehn gleich langen Abschnitten (d > 0: eher spät); "danach" = L und F in der ersten Hälfte, H in der zweiten."""

from dataclasses import dataclass

import numpy as np

import spd_rng

ABSCHNITTE = 10
TYP_LEER = 3
ZEIT_LEER = 2.0


def phasen(lam, zeit: str) -> list:
    """Zeitabschnitte als (Anfang, Ende, (erwartete Zahl L, F, H)); die Buchungszeit ist [0, 1]."""
    L, F, H = (float(x) for x in lam)
    if zeit == "danach":
        return [(0.0, 0.5, (L, F, 0.0)), (0.5, 1.0, (0.0, 0.0, H))]
    d = float(zeit)
    if d == 0.0:
        return [(0.0, 1.0, (L, F, H))]
    mitte = (np.arange(ABSCHNITTE) + 0.5) / ABSCHNITTE
    gewicht = 1.0 + d * (2.0 * mitte - 1.0)
    gewicht = gewicht / gewicht.sum()
    return [(i / ABSCHNITTE, (i + 1) / ABSCHNITTE, (L / ABSCHNITTE, F / ABSCHNITTE, float(H * w))) for i, w in enumerate(gewicht)]


def _poisson_cdf(mittel: float) -> np.ndarray:
    n = int(mittel + 12.0 * np.sqrt(mittel) + 15)
    p = np.empty(n)
    p[0] = np.exp(-mittel)
    p[1:] = mittel / np.arange(1, n)
    return np.cumsum(np.cumprod(p))


@dataclass(frozen=True)
class Strom:
    """Verteilungen für das Ziehen: je Typ die Poisson-Verteilung der Zahl und die Verteilungsfunktion der Ankunftszeit."""
    cdf: tuple          # je Typ: P(N <= n)
    zeit_x: tuple       # je Typ: kumulierte Anteile an den Abschnittsgrenzen
    zeit_t: np.ndarray  # Abschnittsgrenzen


def baue_strom(lam, zeit: str) -> Strom:
    teile = phasen(lam, zeit)
    grenzen = np.array([teile[0][0]] + [ende for _, ende, _ in teile])
    cdf, anteile = [], []
    for typ in range(3):
        zahlen = np.array([teil[2][typ] for teil in teile])
        gesamt = float(zahlen.sum())
        cdf.append(_poisson_cdf(gesamt))
        anteile.append(np.concatenate(([0.0], np.cumsum(zahlen) / gesamt if gesamt > 0 else np.linspace(1.0 / len(zahlen), 1.0, len(zahlen)))))
    return Strom(tuple(cdf), tuple(anteile), grenzen)


def _zeiten(u: np.ndarray, x: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Umkehrung der stückweise linearen Verteilungsfunktion (x an den Grenzen t); Abschnitte ohne Masse werden übersprungen."""
    i = np.clip(np.searchsorted(x, u, side="right") - 1, 0, len(x) - 2)
    breite = np.maximum(x[i + 1] - x[i], 1e-300)
    return t[i] + (u - x[i]) / breite * (t[i + 1] - t[i])


def ziehe_abfahrt(strom: Strom, seed: int, k: int, laeufe: int):
    """Anfragen der k-ten Abfahrt für alle Läufe: (typ, zeit, los); typ und zeit (Läufe, M), nach der Zeit sortiert, Rest aufgefüllt.

    `los` (Läufe,) ist eine Gleichverteilung für die Rundung per Los. Der Strom hängt nur an (seed, k): alle Regeln und alle y sehen dieselben
    Anfragen, und das Verlängern der Reihe ändert die früheren Abfahrten nicht."""
    gen = (seed * 1_000_003 + k) * 8
    kopf = spd_rng.uniform_block(gen, 4 * laeufe).reshape(4, laeufe)
    zahlen = [np.searchsorted(strom.cdf[typ], kopf[typ], side="right") for typ in range(3)]
    breiten = [int(z.max()) if z.size else 0 for z in zahlen]
    M = max(sum(breiten), 1)
    typ = np.full((laeufe, M), TYP_LEER, dtype=np.int8)
    zeit = np.full((laeufe, M), ZEIT_LEER)
    anfang = 0
    for t in range(3):
        b = breiten[t]
        if b == 0:
            continue
        u = spd_rng.uniform_block(gen + 1 + t, b * laeufe).reshape(b, laeufe).T
        da = np.arange(b)[None, :] < zahlen[t][:, None]
        typ[:, anfang:anfang + b] = np.where(da, t, TYP_LEER)
        zeit[:, anfang:anfang + b] = np.where(da, _zeiten(u, strom.zeit_x[t], strom.zeit_t), ZEIT_LEER)
        anfang += b
    reihenfolge = np.argsort(zeit, axis=1, kind="stable")
    return np.take_along_axis(typ, reihenfolge, axis=1), np.take_along_axis(zeit, reihenfolge, axis=1), kopf[3]


@dataclass(frozen=True)
class Beobachtung:
    """Was der Verkäufer nach einer Abfahrt sieht, je Lauf. `tau_o`: Zeit mit offener billiger Klasse, `tau_c`: Zeit danach, solange Platz war."""
    billig: np.ndarray
    teuer_offen: np.ndarray     # teure Verkäufe, während billig offen war
    teuer_zu: np.ndarray        # teure Verkäufe, nachdem billig geschlossen war
    tau_o: np.ndarray
    tau_c: np.ndarray
    ausgebucht: np.ndarray

    @property
    def teuer(self) -> np.ndarray:
        return self.teuer_offen + self.teuer_zu


def _erste_zeit(bedingung: np.ndarray, zeit: np.ndarray, sonst: float) -> np.ndarray:
    gibt = bedingung.any(axis=1)
    i = np.argmax(bedingung, axis=1)
    return np.where(gibt, zeit[np.arange(len(i)), i], sonst)


def abfahrt(typ: np.ndarray, zeit: np.ndarray, y, C: int) -> Beobachtung:
    """Eine Abfahrt je Lauf mit Schutzniveau y (Skalar oder je Lauf)."""
    laeufe = typ.shape[0]
    y = np.broadcast_to(np.asarray(y, dtype=np.int64), (laeufe,))
    grenze = (C - y)[:, None]
    echt = typ < TYP_LEER
    billig_will = typ <= 1
    h = typ == 2
    kum_b = np.cumsum(billig_will, axis=1, dtype=np.int32)
    kum_h = np.cumsum(h, axis=1, dtype=np.int32)
    vorher_b = kum_b - billig_will
    offen = echt & (vorher_b < grenze) & (vorher_b + kum_h - h < C)      # in dieser Phase wird jede Anfrage bedient
    billig = (offen & billig_will).sum(axis=1)
    teuer_offen = (offen & h).sum(axis=1)
    will_teuer = echt & ~offen & (typ >= 1)
    platz = C - billig - teuer_offen
    teuer_zu = np.minimum(will_teuer.sum(axis=1), platz)

    schluss = echt & ((kum_b >= grenze) | (kum_b + kum_h >= C))          # mit dieser Anfrage ist billig zu
    tau_o = np.where(y >= C, 0.0, _erste_zeit(schluss, zeit, 1.0))
    kum_w = np.cumsum(will_teuer, axis=1, dtype=np.int32)
    voll_nach = will_teuer & (kum_w >= platz[:, None])
    ende = _erste_zeit(voll_nach, zeit, 1.0)
    tau_c = np.where(platz <= 0, 0.0, np.maximum(ende - tau_o, 0.0))
    return Beobachtung(billig, teuer_offen, teuer_zu, tau_o, tau_c, billig + teuer_offen + teuer_zu >= C)
