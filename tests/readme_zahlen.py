"""Zahlen aus der README lesen und gegen die richtig gerundete Rechnung halten.

Gedruckt ist eine Zahl dann richtig, wenn sie höchstens eine halbe Einheit ihrer letzten Stelle vom Wert entfernt liegt; ein weiteres Toleranzband gibt es nicht.
Die eingefrorene Datei hat selbst nur endlich viele Stellen: Liegt ein gespeicherter Wert so nah an der Rundungsgrenze, dass die Datei allein nicht entscheidet,
muss der Fall mit dem ungerundet nachgerechneten Ergebnis in `grenzfaelle` stehen (sonst würde doppelt gerundet)."""

import re
from pathlib import Path

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
FLIESS = " ".join(README.split())
NUM = r"(\d{1,3}(?: \d{3})+(?:,\d+)?|\d+(?:,\d+)?)"


def zahl(text):
    return float(text.replace(" ", "").replace("−", "-").replace(",", "."))


def halb(text):
    """Halbe Einheit der letzten gedruckten Stelle."""
    return 0.5 * 10.0 ** -(len(text.split(",")[1]) if "," in text else 0)


def passt(wert, gedruckt, ort=""):
    """Ungerundete Rechnung gegen die gedruckte Zahl; 1e-9 Spielraum für das letzte Bit unter Linux."""
    assert abs(wert - zahl(gedruckt)) <= halb(gedruckt) + 1e-9, (ort, wert, gedruckt)


def passt_fest(wert, gedruckt, ort=(), aufloesung=5e-5, grenzfaelle=None):
    """Wert aus der eingefrorenen Datei (oder daraus gebildet; `aufloesung` = möglicher Rundungsfehler der Datei) gegen die gedruckte Zahl."""
    abstand = abs(wert - zahl(gedruckt))
    if abstand >= halb(gedruckt) - aufloesung - 1e-9:
        assert abstand <= halb(gedruckt) + aufloesung + 1e-9 and (grenzfaelle or {}).get(ort) == gedruckt, (ort, wert, gedruckt)


def lies(muster, text=FLIESS):
    """Die Zahlen an den Stellen `{}` des Satzstücks `muster` aus der README."""
    treffer = re.search(NUM.join(re.escape(t) for t in muster.split("{}")), text)
    assert treffer, f"nicht in der README: {muster}"
    return treffer.groups()


def tabelle(anfang):
    """Zellen der ersten Tabelle nach `anfang` (ohne Kopf und Trennzeile)."""
    zeilen = []
    for line in README.split(anfang, 1)[1].splitlines():
        if line.startswith("|"):
            zeilen.append([c.strip() for c in line.strip().strip("|").split("|")])
        elif zeilen:
            break
    return zeilen[2:]
