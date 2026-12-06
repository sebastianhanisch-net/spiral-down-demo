"""Kennzahlen der App und die Verdikte als reine Funktionen (Art, Text)."""

from dataclasses import dataclass

import numpy as np

import spd_chain
import spd_constants as C
import spd_loop
import spd_raster
import spd_rules

SCHWELLE_VERLUST = 0.5      # Punkte: darunter heißt es „das kostet hier nur“
SCHWELLE_GLEICH = 0.2       # Punkte: darunter heißt es „kein Unterschied“
LETZTE = 10                 # so viele Abfahrten mittelt die Kennzahl „am Ende“

NAMEN = {
    "naiv_emp": "naive Regel (empirisches Quantil)",
    "naiv_poisson": "naive Regel (Poisson-Mittel)",
    "naiv_normal": "naive Regel (Normalfit)",
    "em": "Entzensieren (EM)",
    "wahl": "Wahlmodell aus Zeitstempeln",
    "nach_c30": "Nachführen, Schritt C/30 · k^(−0,6)",
    "nach_c10": "Nachführen, Schritt C/10 · k^(−0,6)",
    "nach_c5": "Nachführen, Schritt C/5 · k^(−0,6)",
    "nach_c2": "Nachführen, Schritt C/2 · k^(−0,6)",
    "nach_c1": "Nachführen, Schritt C · k^(−0,6)",
    "wahl_f0": "Wahlmodell ohne Probieren (F = 0)",
    "bestes": "bestes festes y (Kenntnis der Wahrheit)",
}
START_NAMEN = {"null": "ohne Schutz (y = 0)", "best": "beim besten y", "C": "billig ganz zu (y = 50)"}
NAIV_VON_FASSUNG = {"empirisch": "naiv_emp", "poisson": "naiv_poisson", "normal": "naiv_normal"}
WAHL_KURZ = "Wahlmodell (mit Probierregel)"
WAHL_WEISS_MEHR = ("Das Wahlmodell weiß dabei mehr als die naive Regel: Es nutzt Zeitstempel und setzt die drei Kundenarten samt vollständigem Ausweichen "
                   "richtig voraus.")
NACH_ABGESTIMMT = "nach_c5"            # auf getrennten Aufgaben gewählt (Mittel über die drei Starts), siehe spd_tabellen.json "abstimmen"
GEGENMITTEL = ("em", NACH_ABGESTIMMT, "nach_c2", "wahl", "bestes")


def de(wert, stellen: int = 1) -> str:
    """Deutsche Zahl mit Komma; -0,0 wird 0,0."""
    text = f"{wert:.{stellen}f}"
    if float(text) == 0:
        text = text.lstrip("-")
    return text.replace(".", ",")


def bereiche(werte) -> str:
    """[0, 1, 2, 5] -> '0 bis 2, 5'."""
    gruppen = []
    for w in werte:
        if gruppen and w == gruppen[-1][1] + 1:
            gruppen[-1][1] = w
        else:
            gruppen.append([w, w])
    return ", ".join(str(a) if a == b else f"{a} bis {b}" for a, b in gruppen) if gruppen else "keines"


@dataclass(frozen=True)
class Settings:
    l: int = C.DEFAULT_L            # noqa: E741  (L wie in README und Permalink)
    f: int = C.DEFAULT_F
    h: int = C.DEFAULT_H
    preis: float = C.DEFAULT_PREIS
    start: object = C.BESTES
    anlauf: int = C.DEFAULT_ANLAUF
    fassung: str = "empirisch"
    zeit: str = "0"
    abfahrten: int = C.DEFAULT_ABFAHRTEN
    seed: int = C.DEFAULT_SEED

    @property
    def lam(self) -> tuple:
        return (float(self.l), float(self.f), float(self.h))

    @property
    def aufgabe(self):
        phi = self.f / (self.f + self.h) if self.f + self.h > 0 else 0.0
        return spd_raster.Aufgabe(C.CAPACITY, float(self.preis), self.lam, phi)

    @property
    def naiv(self) -> str:
        return NAIV_VON_FASSUNG[self.fassung]


def tafel_von(s: Settings):
    return spd_chain.tafel(C.CAPACITY, s.lam, s.preis, s.zeit)


def start_y(s: Settings, tafel) -> int:
    return tafel.y_best if s.start == C.BESTES else int(s.start)


@dataclass(frozen=True)
class Spirale:
    """Ohne Stichprobenfehler: die Abbildung y -> nächstes y, ihre Fixpunkte und der Weg vom Start."""
    abbildung: np.ndarray
    fixpunkte: list
    pfad: list
    ende: int
    fest: bool              # False: die Folge pendelt statt stehen zu bleiben
    anteil_ende: float
    endpunkte: list         # Enden von allen Starts 0..C aus


def spirale(tafel, fassung: str, y0: int) -> Spirale:
    f = spd_rules.abbildung(tafel, fassung)
    pfad = spd_rules.pfad(f, y0)
    ende = pfad[-1]
    endpunkte = sorted({spd_rules.pfad(f, y)[-1] for y in range(tafel.C + 1)})
    return Spirale(f, spd_rules.fixpunkte(f), pfad, ende, bool(f[ende] == ende), float(tafel.anteil()[ende]), endpunkte)


def _lauf(s: Settings, tafel, regeln: dict, abfahrten: int) -> dict:
    """`regeln`: Schlüssel -> (Regelname, Start-y, Anlauf). Alle sehen dieselben Anfragen."""
    auftraege = {k: (spd_raster.regel(name, y0, tafel, C.LAEUFE), anlauf) for k, (name, y0, anlauf) in regeln.items()}
    return spd_loop.lauf(auftraege, C.CAPACITY, s.lam, s.zeit, s.seed, abfahrten, C.LAEUFE)


@dataclass(frozen=True)
class Lauf:
    """Die Primäransicht: naive Regel über alle Läufe, dazu der erste Lauf im Einzelnen."""
    y0: int
    y_mittel: np.ndarray            # je Abfahrt
    y_q10: np.ndarray
    y_q90: np.ndarray
    y_lauf: np.ndarray              # erster Lauf
    billig_lauf: np.ndarray
    teuer_lauf: np.ndarray
    voll_lauf: np.ndarray
    y_ende: float                   # Mittel über die Läufe, letzte Abfahrt
    anteil_ende: float              # Erlös des benutzten y in % des besten, Mittel der letzten LETZTE Abfahrten
    anteil_alle: float


def hauptlauf(s: Settings, tafel) -> Lauf:
    y0 = start_y(s, tafel)
    v = _lauf(s, tafel, {"n": (s.naiv, y0, s.anlauf)}, s.abfahrten)["n"]
    anteil = tafel.anteil()[v.y]
    q10, q90 = np.quantile(v.y, (0.1, 0.9), axis=1)
    return Lauf(y0, v.y.mean(axis=1), q10, q90, v.y[:, 0], v.billig[:, 0], v.teuer[:, 0], v.ausgebucht[:, 0], float(v.y[-1].mean()),
                float(anteil[-LETZTE:].mean()), float(anteil.mean()))


def anlauf_vergleich(s: Settings, tafel) -> dict:
    """Anlauf w der Seitenleiste gegen ohne Anlauf (w = 1; ist w = 1 eingestellt, gegen 10). Gemessen werden die zehn Abfahrten, die 100 Abfahrten
    nach dem Ende des Anlaufs enden (w + 91 bis w + 100), für die naiven Fassungen empirisch und Poisson-Mittel (und die eingestellte)."""
    w = int(s.anlauf)
    anlaeufe = (w, 1) if w > 1 else (1, C.DEFAULT_ANLAUF)
    namen = ["naiv_emp", "naiv_poisson"] + (["naiv_normal"] if s.fassung == "normal" else [])
    y0 = start_y(s, tafel)
    laeufe = _lauf(s, tafel, {(n, a): (n, y0, a) for n in namen for a in anlaeufe}, max(anlaeufe) + C.NACH_ANLAUF)
    anteil = tafel.anteil()
    zeilen = {}
    for (n, a), v in laeufe.items():
        ende = a + C.NACH_ANLAUF
        fenster = v.y[ende - C.WINDOW_ANLAUF:ende]
        zeilen[(n, a)] = {"y": float(v.y[ende - 1].mean()), "anteil": float(anteil[fenster].mean())}
    return {"anlaeufe": anlaeufe, "namen": namen, "werte": zeilen}


def gegenmittel_lauf(s: Settings, tafel, regel: str) -> dict:
    """Die gewählte Regel und die naive Regel derselben Verteilungsfassung von allen drei Starts, Abfahrten 151..200 (Anlauf der Seitenleiste).

    Gegner ist die naive Regel der eingestellten Fassung; für das Entzensieren (Normalverteilung) die naive Regel im Normalfit."""
    gegner = "naiv_normal" if regel == "em" else s.naiv
    starts = {"null": 0, "best": tafel.y_best, "C": tafel.C}
    laeufe = _lauf(s, tafel, {(n, st): (n, y0, s.anlauf) for n in (regel, gegner) for st, y0 in starts.items()}, C.ABFAHRTEN_FENSTER)
    anteil = tafel.anteil()
    a, b = C.FENSTER
    werte = {k: {"anteil": float(anteil[v.y[a - 1:b]].mean()), "y": float(v.y[b - 1].mean())} for k, v in laeufe.items()}
    return {"regel": regel, "gegner": gegner, "werte": werte}


def zeit_lauf(s: Settings, tafel) -> dict:
    """Wahlmodell gegen naive Regel mit dem Start der Seitenleiste, Abfahrten 151..200."""
    y0 = start_y(s, tafel)
    laeufe = _lauf(s, tafel, {n: (n, y0, s.anlauf) for n in ("wahl", s.naiv)}, C.ABFAHRTEN_FENSTER)
    anteil = tafel.anteil()
    a, b = C.FENSTER
    return {n: {"anteil": float(anteil[v.y[a - 1:b]].mean()), "y": float(v.y[b - 1].mean()), "y_verlauf": v.y.mean(axis=1)} for n, v in laeufe.items()}


# --- Verdikte -----------------------------------------------------------------------------------------------------------------------------------

def verdict_ergebnis(abfahrten: int, y_ende: float, y_best: int, anteil_ende: float) -> tuple:
    kind = "warning" if 100 - anteil_ende >= SCHWELLE_VERLUST else "info"
    return kind, (f"Nach {abfahrten} Abfahrten steht y im Mittel über {C.LAEUFE} Läufe bei {de(y_ende)} (bestes festes y: {y_best}); mit den y der letzten {LETZTE} "
                  f"Abfahrten werden {de(anteil_ende)} % des besten festen y erreicht.")


def verdict_spirale(a: int, b: int, y_best: int, anteil_b: float, endpunkte: list, fest: bool = True) -> tuple:
    """Vergleicht den vom Start a erreichten Fixpunkt b (ohne Stichprobenfehler) mit dem besten y."""
    verlust = 100.0 - anteil_b
    andere = ""
    if len(endpunkte) > 1:
        andere = f" Je nach Start endet sie zwischen {min(endpunkte)} und {max(endpunkte)}."
    if not fest:
        return "warning", f"Ohne Stichprobenfehler bleibt die Folge vom Start {a} aus an keinem Wert stehen (sie pendelt, zuletzt {b}: {de(anteil_b)} %)." + andere
    if b == y_best:
        if a == y_best:
            return "info", f"Von diesem Start aus ändert die Schleife nichts: ohne Stichprobenfehler bleibt sie beim besten Niveau {y_best}." + andere
        return "info", f"Ohne Stichprobenfehler endet die Schleife vom Start {a} aus beim besten Niveau {y_best}." + andere
    if b > y_best:
        kind = "warning" if verlust >= SCHWELLE_VERLUST else "info"
        return kind, f"Ohne Stichprobenfehler landet y vom Start {a} aus über dem besten: bei {b} statt {y_best}; es bleiben {de(anteil_b)} %." + andere
    if verlust >= SCHWELLE_VERLUST:
        return "warning", f"Ohne Stichprobenfehler endet die Schleife vom Start {a} aus bei {b} (bestes festes y: {y_best}); es bleiben {de(anteil_b)} %." + andere
    return "info", f"Ohne Stichprobenfehler endet die Schleife vom Start {a} aus bei {b} (bestes festes y: {y_best}), das kostet hier nur {de(verlust, 2)} %." + andere


def verdict_anlauf(anlaeufe: tuple, anteile: tuple, fassung: str) -> tuple:
    w, andere = anlaeufe
    x, y = anteile
    kopf = f"{C.FASSUNG_TEXT[fassung]}: "
    if w == 1:
        return "info", (f"{kopf}eingestellt ist ohne Anlauf. 100 Abfahrten nach der ersten Neubestimmung liegt der Erlös bei {de(x)} %, mit {andere} Abfahrten Anlauf bei {de(y)} % "
                        f"(Mittel über {C.LAEUFE} Läufe).")
    return "info", (f"{kopf}mit Anlauf {w} liegt der Erlös 100 Abfahrten nach Ende des Anlaufs bei {de(x)} %, ohne Anlauf bei {de(y)} % (Mittel über {C.LAEUFE} Läufe).")


def verdict_wovon(f: int, a: int, b: int, y_best: int, anteil_b: float, endpunkte: list, fest: bool = True) -> tuple:
    """Experiment „Wovon es abhängt“: ohne flexible Kunden eigener Satz, sonst der Satz der Spirale."""
    if f > 0:
        return verdict_spirale(a, b, y_best, anteil_b, endpunkte, fest)
    wo = f"beim besten Niveau {y_best}" if b == y_best else f"bei {b} (bestes festes y: {y_best}, es bleiben {de(anteil_b)} %)"
    kind = "success" if 100 - anteil_b < SCHWELLE_VERLUST else "warning"
    andere = f" Je nach Start endet sie zwischen {min(endpunkte)} und {max(endpunkte)}." if len(endpunkte) > 1 else ""
    return kind, (f"Ohne flexible Kunden hängen die teuren Verkäufe nur noch über ausgebuchte Abfahrten vom Schutzniveau ab. Ohne Stichprobenfehler endet die Abbildung vom Start {a} "
                  f"aus {wo}.") + andere


def verdict_gegenmittel(name: str, x: float, naiv_name: str, y: float, start: str) -> tuple:
    wo = f"Start {START_NAMEN[start]}"
    if abs(x - y) < SCHWELLE_GLEICH:
        return "info", f"{wo}: kein Unterschied über 0,2 Punkte ({name} {de(x)} %, {naiv_name} {de(y)} %)."
    if x < y:
        return "warning", f"{wo}: hier ist „{name}“ schlechter als die {naiv_name} ({de(x)} gegen {de(y)} %)."
    return "success", f"{wo}: {name} {de(x)} % ({naiv_name} {de(y)} %)."


def verdict_zeit(zeit: str, h: int, x: float, y: float) -> tuple:
    """x = Wahlmodell, y = naive Regel (beide % des besten festen y), beide vom eingestellten Start aus."""
    paar = f"{WAHL_KURZ} {de(x)} %, naive Regel {de(y)} %"
    if h == 0 and zeit != "danach":     # „danach“ verschiebt auch L und F
        return "info", f"Ohne nur teuer kaufende Kunden ändert dieses Zeitprofil nichts: {paar}."
    if zeit == "0":
        return "info", f"Die Zeitannahme gilt hier: {paar}."
    grad = "L und F kommen nur in der ersten Hälfte" if h == 0 else f"nur teuer kaufende Kunden: {C.ZEIT_TEXT[zeit]}"
    if abs(x - y) < SCHWELLE_GLEICH:
        return "info", f"Die Zeitannahme ist hier verletzt ({grad}); von diesem Start aus gibt es keinen Unterschied über 0,2 Punkte ({paar})."
    if x > y:
        return "success", f"Die Zeitannahme ist hier verletzt ({grad}), das {WAHL_KURZ} liegt von diesem Start aus trotzdem vorn ({de(x)} gegen {de(y)} %)."
    return "warning", f"Mit verletzter Zeitannahme ({grad}) ist das {WAHL_KURZ} von diesem Start aus schlechter als die naive Regel ({de(x)} gegen {de(y)} %)."
