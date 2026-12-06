"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets."""

# --- Modell (fest) ---------------------------------------------------------------------------------------------------------------------------
CAPACITY = 50                      # Slots je Abfahrt (die eingefrorenen Zufallsaufgaben nutzen 30 oder 50)
P_BILLIG = 1.0                     # billiger Preis; der teure Preis ist der Regler f
LAEUFE = 200                       # Wiederholungen je Live-Rechnung
FENSTER = (151, 200)               # Auswertungsfenster (Abfahrten) für Raster und Gegenmittel
ABFAHRTEN_FENSTER = 200
WINDOW_ANLAUF = 10                 # Experiment Anlauf: Mittel über so viele Abfahrten, die 100 Abfahrten nach dem Anlauf enden
NACH_ANLAUF = 100

# --- Regler ----------------------------------------------------------------------------------------------------------------------------------
L_MIN, L_MAX, DEFAULT_L = 0, 80, 40
F_MIN, F_MAX, DEFAULT_F = 0, 40, 15
H_MIN, H_MAX, DEFAULT_H = 0, 40, 10
PREISE = (1.5, 1.8, 2.0, 2.2, 2.5, 3.0, 3.5, 4.0)
DEFAULT_PREIS = 2.5
BESTES = "bestes"                                       # Startwert: das beste feste y der eingestellten Aufgabe
STARTS = (BESTES,) + tuple(range(0, CAPACITY + 1))
ANLAUF_MIN, ANLAUF_MAX, DEFAULT_ANLAUF = 1, 100, 10
FASSUNGEN = ("empirisch", "poisson", "normal")
FASSUNG_TEXT = {"empirisch": "empirisches Quantil", "poisson": "Poisson-Mittel", "normal": "Normalfit"}
ZEITEN = ("0", "0.25", "0.5", "0.75", "1", "danach")
ZEIT_TEXT = {
    "0": "gleichmäßig wie alle", "0.25": "etwas später (d = 0,25)", "0.5": "später (d = 0,5)", "0.75": "deutlich später (d = 0,75)",
    "1": "spät (d = 1)", "danach": "erst nach allen anderen",
}
ABFAHRTEN_MIN, ABFAHRTEN_MAX, ABFAHRTEN_SCHRITT, DEFAULT_ABFAHRTEN = 50, 400, 50, 200
SEED_MAX, DEFAULT_SEED = 999999, 1

# --- Farben ----------------------------------------------------------------------------------------------------------------------------------
COLOR_NAIV = "#c0504d"
COLOR_BEST = "#2F6B65"
COLOR_TEUER = "#4c78a8"
COLOR_BILLIG = "#e8a33d"
COLOR_GRAU = "rgba(130,130,130,0.65)"
COLOR_WAHL = "#6a3d9a"
COLOR_EM = "#2c8c3c"
COLOR_NACH = "#8c564b"

# --- Presets ---------------------------------------------------------------------------------------------------------------------------------
_BASIS = {"l": DEFAULT_L, "f": DEFAULT_F, "h": DEFAULT_H, "preis": DEFAULT_PREIS, "start": BESTES, "anlauf": DEFAULT_ANLAUF,
          "fassung": "empirisch", "zeit": "0", "abfahrten": DEFAULT_ABFAHRTEN, "seed": DEFAULT_SEED}

PRESETS = {
    "Basisfall (Voreinstellung)": dict(_BASIS),
    "Billige Nachfrage dünn": dict(_BASIS, l=10),
    "Keine flexiblen Kunden": dict(_BASIS, f=0, h=25),
    "Ohne Anlauf": dict(_BASIS, anlauf=1),
    "Teure Kunden kommen spät": dict(_BASIS, zeit="1"),
}
PRESET_HELP = {
    "Basisfall (Voreinstellung)": "40 nur billige, 15 flexible und 10 nur teure Kunden im Mittel, Preise 1 und 2,5, Start beim besten Niveau, 10 Abfahrten Anlauf.",
    "Billige Nachfrage dünn": "Nur 10 Kunden, die ausschließlich billig kaufen: am besten bleibt billig ganz zu, und gerade dann ist der Schaden der Schleife groß.",
    "Keine flexiblen Kunden": "Niemand weicht aus (F = 0, 25 nur teure Kunden): vom Start beim besten y kostet die Schleife hier wenig, von einem niedrigen Start nicht unbedingt.",
    "Ohne Anlauf": "Die erste Neuschätzung kommt schon nach der ersten Abfahrt.",
    "Teure Kunden kommen spät": "Die nur teuer kaufenden Kunden kommen mit wachsender Dichte (d = 1): die Zeitannahme des Wahlmodells ist verletzt.",
}
