"""Eingefrorene Messungen: Rechnung je Teil und Laden der Datei `spd_tabellen.json`. Neu erzeugen: `python tools/spd_make_tables.py`."""

import json
from pathlib import Path

import numpy as np

import spd_chain
import spd_loop
import spd_raster as R
import spd_rules

DATEI = Path(__file__).resolve().parent / "spd_tabellen.json"
BASIS = R.Aufgabe(50, 2.5, (40.0, 15.0, 10.0), 0.6)
SEED_BASIS = 1
LAEUFE_BASIS = 200
ANLAEUFE_BASIS = (1, 10, 30)
ABFAHRTEN_LANG = 400
L_WERTE = (10, 15, 20, 25, 30, 35, 40, 50, 60)
F_WERTE = (0, 5, 10, 15, 20, 25)
HOCH = 25                                       # F + H in den Treiber-Tabellen
FLAECHE_L = (10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60)
FLAECHE_PHI = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
ABFAHRTEN_TREIBER = 300
ZEITEN = ("0", "0.25", "0.5", "0.75", "1", "danach")
LANG_REGELN = ("naiv_emp", "naiv_poisson", "naiv_normal", "em", "wahl")
NACH_REGELN = ("nach_c30", "nach_c10", "nach_c5", "nach_c2", "nach_c1")
PROBIER_ZEITEN = (5, 8, 12, 20, 40)             # Buchungszeiten je Phase; 5 ist die gewählte Einstellung, die übrigen liegen jenseits der Kandidatenreihe


def _r(x, n=3):
    return round(float(x), n)


def _ende(tafel, y, letzte: int = 10) -> dict:
    """Mittel des y der letzten Abfahrt und der Erlösanteil über die letzten `letzte` Abfahrten."""
    return {"y": _r(y[-1].mean(), 2), "anteil": _r(tafel.anteil()[y[-letzte:]].mean(), 2)}


def teil_basis() -> dict:
    tafel = spd_chain.tafel(BASIS.C, BASIS.lam, BASIS.preis)
    anteil = tafel.anteil()
    fassungen = {}
    for fassung in ("empirisch", "poisson", "normal"):
        f = spd_rules.abbildung(tafel, fassung)
        fassungen[fassung] = {
            "fixpunkte": spd_rules.fixpunkte(f),
            "pfad_best": spd_rules.pfad(f, tafel.y_best),
            "ende_null": spd_rules.pfad(f, 0)[-1],
            "ende_C": spd_rules.pfad(f, tafel.C)[-1],
            "anteil_best": _r(anteil[spd_rules.pfad(f, tafel.y_best)[-1]], 2),
            "anteil_null": _r(anteil[spd_rules.pfad(f, 0)[-1]], 2),
        }
    return {
        "y_best": tafel.y_best, "erloes_best": _r(tafel.erloes[tafel.y_best], 2), "ohne_schutz": _r(anteil[0], 2), "ganz_zu": _r(anteil[tafel.C], 2),
        "schranke": _r(spd_chain.wahl_dp(BASIS.C, BASIS.lam, BASIS.preis), 2), "fassungen": fassungen,
    }


def teil_anlauf() -> dict:
    """Basisfall, Start beim besten y: Anlauf 1, 10, 30; y nach 400 Abfahrten und Erlös der letzten 10; Wahlmodell ohne Anlauf auch nach 20."""
    kombis = [(name, "best", w) for name in LANG_REGELN for w in ANLAEUFE_BASIS]
    tafel, y = R.messe(BASIS, SEED_BASIS, kombis, abfahrten=ABFAHRTEN_LANG, laeufe=LAEUFE_BASIS)
    aus = {name: {str(w): _ende(tafel, y[(name, "best", w)]) for w in ANLAEUFE_BASIS} for name in LANG_REGELN}
    aus["wahl_ohne_anlauf_20"] = _r(tafel.anteil()[y[("wahl", "best", 1)][10:20]].mean(), 2)
    return aus


def teil_starts() -> dict:
    """Basisfall: alle Regeln von den drei Starts (Anlauf 10), y nach 400 Abfahrten und Erlös."""
    namen = LANG_REGELN + ("nach_c5", "nach_c2", "nach_c30")
    kombis = [(name, s, 10) for name in namen for s in R.STARTS]
    tafel, y = R.messe(BASIS, SEED_BASIS, kombis, abfahrten=ABFAHRTEN_LANG, laeufe=LAEUFE_BASIS)
    aus = {name: {s: _ende(tafel, y[(name, s, 10)]) for s in R.STARTS} for name in namen}
    return aus


def teil_nachfuehren_duenn() -> dict:
    """L = 10 (bestes y = 50): Nachführen und naive Regel vom besten y, 400 Abfahrten, Anlauf 10 (und 1)."""
    aufgabe = R.Aufgabe(50, 2.5, (10.0, 15.0, 10.0), 0.6)
    namen = ("naiv_emp",) + NACH_REGELN
    kombis = [(name, "best", w) for name in namen for w in (1, 10)]
    tafel, y = R.messe(aufgabe, SEED_BASIS, kombis, abfahrten=ABFAHRTEN_LANG, laeufe=LAEUFE_BASIS)
    aus = {name: {str(w): _ende(tafel, y[(name, "best", w)]) for w in (1, 10)} for name in namen}
    aus["y_best"] = tafel.y_best
    return aus


def teil_abstimmen() -> dict:
    """Schritt des Nachführens und Probierregel des Wahlmodells auf getrennten Aufgaben wählen: mittlerer Verlust je Einstellung und Start
    (Anlauf 10, Abfahrten 151..200).

    Vor dem Lauf festgelegt: gewählt ist je Verfahren die Einstellung mit dem kleinsten Verlust im Mittel über die drei Starts."""
    namen = NACH_REGELN + tuple(R.WAHL_VARIANTEN)
    verluste = {name: {s: [] for s in R.STARTS} for name in namen}
    for i, aufgabe in enumerate(R.aufgaben(R.N_ABSTIMMEN, R.SEED_ABSTIMMEN)):
        kombis = [(name, s, R.ANLAUF) for name in namen for s in R.STARTS]
        tafel, y = R.messe(aufgabe, R.SEED_LERNEN_AB + i, kombis)
        for name in namen:
            for s in R.STARTS:
                verluste[name][s].append(R.verlust(tafel, y[(name, s, R.ANLAUF)]))
    aus = {name: {s: _r(np.mean(verluste[name][s])) for s in R.STARTS} for name in namen}
    for name in namen:
        aus[name]["alle"] = _r(np.mean([verluste[name][s] for s in R.STARTS]))
        aus[name]["max"] = _r(np.max([verluste[name][s] for s in R.STARTS]))
    return {"mittel": aus, "gewaehlt": min(NACH_REGELN, key=lambda n: aus[n]["alle"]), "gewaehlt_best": min(NACH_REGELN, key=lambda n: aus[n]["best"]),
            "gewaehlt_wahl": min(R.WAHL_VARIANTEN, key=lambda n: aus[n]["alle"])}


def teil_probieren_laenger() -> dict:
    """Nachmessung zum Rand der Kandidatenreihe: längeres Probieren auf den Abstimm-Aufgaben (drei Starts, Anlauf 10, Abfahrten 151..200).

    Die gewählte Einstellung bleibt die aus der festgelegten Reihe; die Nachmessung zeigt nur, ob deren Rand den Vorsprung schönt."""
    verluste = {t: [] for t in PROBIER_ZEITEN}
    for i, aufgabe in enumerate(R.aufgaben(R.N_ABSTIMMEN, R.SEED_ABSTIMMEN)):
        tafel = spd_chain.tafel(aufgabe.C, aufgabe.lam, aufgabe.preis)
        auftraege = {(t, s): (spd_loop.Wahlmodell(R.LAEUFE, R.startwert(s, tafel), tafel, tau_min=float(t)), R.ANLAUF) for t in PROBIER_ZEITEN for s in R.STARTS}
        verlaeufe = spd_loop.lauf(auftraege, aufgabe.C, aufgabe.lam, "0", R.SEED_LERNEN_AB + i, R.ABFAHRTEN, R.LAEUFE)
        for (t, _start), verlauf in verlaeufe.items():
            verluste[t].append(R.verlust(tafel, verlauf.y))
    return {str(t): {"mittel": _r(np.mean(w), 4), "max": _r(np.max(w))} for t, w in verluste.items()}


RASTER_REGELN = R.NAIVE + ("em", "wahl", "wahl_f0", "nach_c30", "nach_c10", "nach_c5", "nach_c2")
RASTER_BEDINGUNGEN = (("null", 10), ("best", 10), ("C", 10), ("best", 1))


def teil_raster(start: str, anlauf: int) -> dict:
    """Verluste aller Regeln auf den 120 Messaufgaben für eine Bedingung (Start, Anlauf)."""
    werte = {name: [] for name in RASTER_REGELN}
    for i, aufgabe in enumerate(R.aufgaben(R.N_MESS, R.SEED_MESS)):
        kombis = [(name, start, anlauf) for name in RASTER_REGELN]
        tafel, y = R.messe(aufgabe, R.SEED_LERNEN + i, kombis)
        for name in RASTER_REGELN:
            werte[name].append(R.verlust(tafel, y[(name, start, anlauf)]))
    aus = {name: R.statistik(w) for name, w in werte.items()}
    aus["je_aufgabe"] = {name: [_r(x) for x in w] for name, w in werte.items()}
    return aus


def teil_abbildung() -> dict:
    """Ohne Stichprobenfehler über die 120 Messaufgaben: endet die Abbildung vom besten y aus darunter, gleich oder darüber?"""
    aus = {}
    liste = R.aufgaben(R.N_MESS, R.SEED_MESS)
    tafeln = [spd_chain.tafel(a.C, a.lam, a.preis) for a in liste]
    for fassung in ("empirisch", "poisson", "normal"):
        zeilen = [R.abbildung_zaehlung(t, fassung) for t in tafeln]
        diff = np.array([z["diff"] for z in zeilen])
        aus[fassung] = {"darunter": int((diff < 0).sum()), "gleich": int((diff == 0).sum()), "darueber": int((diff > 0).sum()),
                        "zyklus": int(sum(not z["fest"] for z in zeilen)), "verlust": R.statistik([z["verlust"] for z in zeilen]),
                        "diff_min": int(diff.min()), "diff_max": int(diff.max())}
    ohne = [float(100.0 - t.anteil()[0]) for t in tafeln]
    aus["ohne_schutz"] = R.statistik(ohne)
    aus["monoton"] = int(sum(bool((np.diff(spd_rules.abbildung(t, "empirisch")) >= 0).all()) for t in tafeln))
    return aus


def _treiber_zeile(L: float, F: float, H: float, live: bool) -> dict:
    tafel = spd_chain.tafel(50, (L, F, H), 2.5)
    anteil = tafel.anteil()
    f = spd_rules.abbildung(tafel, "empirisch")
    ende = spd_rules.pfad(f, tafel.y_best)[-1]
    zeile = {"L": L, "F": F, "H": H, "y_best": tafel.y_best, "ende": ende, "anteil_ende": _r(anteil[ende], 2), "ohne_schutz": _r(anteil[0], 2)}
    if live:
        aufgabe = R.Aufgabe(50, 2.5, (L, F, H), F / max(F + H, 1e-9))
        kombis = [("naiv_emp", "best", 10), ("em", "best", 10), ("wahl", "best", 10)]
        _, y = R.messe(aufgabe, SEED_BASIS, kombis, abfahrten=ABFAHRTEN_TREIBER, laeufe=LAEUFE_BASIS)
        for name, kombi in (("naiv", kombis[0]), ("em", kombis[1]), ("wahl", kombis[2])):
            zeile[name] = _ende(tafel, y[kombi], 50)
    return zeile


def teil_treiber() -> dict:
    return {"L": [_treiber_zeile(float(L), 15.0, 10.0, True) for L in L_WERTE],
            "F": [_treiber_zeile(40.0, float(F), float(HOCH - F), True) for F in F_WERTE]}


def teil_flaeche() -> dict:
    """Verlust am Ende der Abbildung ohne Stichprobenfehler (empirisch, vom besten y) über L und den flexiblen Anteil; F + H = 25."""
    verlust, diff = [], []
    for phi in FLAECHE_PHI:
        zeile_v, zeile_d = [], []
        for L in FLAECHE_L:
            z = _treiber_zeile(float(L), HOCH * phi, HOCH * (1 - phi), False)
            zeile_v.append(_r(100 - z["anteil_ende"], 2))
            zeile_d.append(z["ende"] - z["y_best"])
        verlust.append(zeile_v)
        diff.append(zeile_d)
    return {"L": list(FLAECHE_L), "phi": list(FLAECHE_PHI), "verlust": verlust, "diff": diff}


def teil_zeit() -> dict:
    """Basisfall, Zeitprofil der nur teuer kaufenden Kunden: naive Regel und Wahlmodell, drei Starts, Anlauf 10; Abfahrten 151..200 und 300."""
    aus = {}
    for zeit in ZEITEN:
        kombis = [(name, s, 10) for name in ("naiv_emp", "wahl") for s in R.STARTS]
        tafel, y = R.messe(BASIS, SEED_BASIS, kombis, zeit=zeit, abfahrten=300, laeufe=LAEUFE_BASIS)
        zeile = {"y_best": tafel.y_best}
        for name in ("naiv_emp", "wahl"):
            zeile[name] = {s: {"y": _r(y[(name, s, 10)][-1].mean(), 2), "anteil": _r(tafel.anteil()[y[(name, s, 10)][150:200]].mean(), 2),
                               "anteil_300": _r(tafel.anteil()[y[(name, s, 10)][-50:]].mean(), 2)} for s in R.STARTS}
        aus[zeit] = zeile
    return aus


def teil_zeit_raster(zeit: str) -> dict:
    """40 Aufgaben mit verschobener Ankunft: Verlust von naiver Regel und Wahlmodell (Start beim besten y, Anlauf 10)."""
    werte = {"naiv_emp": [], "wahl": []}
    for i, aufgabe in enumerate(R.aufgaben(R.N_MESS, R.SEED_MESS)[: R.N_ZEIT]):
        kombis = [(name, "best", 10) for name in werte]
        tafel, y = R.messe(aufgabe, R.SEED_LERNEN + i, kombis, zeit=zeit)
        for name in werte:
            werte[name].append(R.verlust(tafel, y[(name, "best", 10)]))
    aus = {name: R.statistik(w) for name, w in werte.items()}
    aus["wahl_schlechter"] = int(sum(w > n + 0.2 for w, n in zip(werte["wahl"], werte["naiv_emp"])))
    aus["wahl_besser"] = int(sum(w < n - 0.2 for w, n in zip(werte["wahl"], werte["naiv_emp"])))
    return aus


TEILE = {
    "basis": teil_basis,
    "anlauf": teil_anlauf,
    "starts": teil_starts,
    "nachfuehren_duenn": teil_nachfuehren_duenn,
    "abstimmen": teil_abstimmen,
    "probieren_laenger": teil_probieren_laenger,
    "raster_null10": lambda: teil_raster("null", 10),
    "raster_best10": lambda: teil_raster("best", 10),
    "raster_C10": lambda: teil_raster("C", 10),
    "raster_best1": lambda: teil_raster("best", 1),
    "abbildung": teil_abbildung,
    "treiber": teil_treiber,
    "flaeche": teil_flaeche,
    "zeit": teil_zeit,
    "zeit_raster_05": lambda: teil_zeit_raster("0.5"),
    "zeit_raster_1": lambda: teil_zeit_raster("1"),
    "zeit_raster_danach": lambda: teil_zeit_raster("danach"),
}


def rechne(teil: str):
    return json.loads(json.dumps(TEILE[teil]()))       # gleiche Typen wie aus der Datei


def lade() -> dict:
    return json.loads(DATEI.read_text(encoding="utf-8")) if DATEI.exists() else {}

