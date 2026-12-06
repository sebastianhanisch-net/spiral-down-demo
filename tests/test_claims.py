"""Die Zahlen der README und der App: Tabellenzellen und Zahlen der Texte aus der README gelesen und gegen `spd_tabellen.json` gehalten, einzelne Zellen neu gerechnet.

Gedruckt muss jede Zahl die richtig gerundete sein (`readme_zahlen.py`); liegt ein gespeicherter Wert auf einer Rundungsgrenze, steht er in `GRENZFAELLE`.

Alle Teile der Datei prüft vollständig `python tools/spd_make_tables.py --check` (je nach Rechner einige zehn Minuten, nicht Teil der Testsuite)."""

import re
from pathlib import Path

import pytest

import spd_chain
import spd_loop
import spd_raster as R
import spd_rules
import spd_tables as T
from spd_evaluation import NACH_ABGESTIMMT, de as de_text

import readme_zeilen as Z
from readme_zahlen import halb, passt, passt_fest

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
D = T.lade()
BAND = 0.05

# Gespeichert genau auf der Rundungsgrenze: Die Datei allein entscheidet nicht. Alle Teile wurden einmal ungerundet nachgerechnet; hier steht die danach richtig
# gerundete Zahl (Schlüssel: Tabelle, Zeile, Zahl in der Zeile bzw. Satzanfang, Zahl im Satz).
GRENZFAELLE = {
    "anlauf 0 4": "98,9",
    "anlauf 2 1": "12,8",
    "anlauf 4 1": "21,1",
    "anlauf 4 3": "21,1",
    "anlauf 4 5": "21,1",
    "starts 3 4": "99,5",
    "starts 4 3": "21,1",
    "starts 6 3": "17,6",
    "raster 0 8": "0,26",
    "raster 2 2": "30,87",
    "raster 2 5": "2,54",
    "raster 2 12": "2,52",
    "raster 3 2": "10,09",
    "raster 5 13": "0,29",
    "raster 6 2": "23,80",
    "raster 6 6": "1,06",
    "raster 6 7": "5,74",
    "raster 7 7": "17,13",
    "raster 7 11": "17,13",
    "raster 7 12": "0,19",
    "raster 8 2": "8,16",
    "raster 8 12": "0,21",
    "raster 8 13": "1,47",
    "raster 9 1": "1,56",
    "raster 9 6": "8,07",
    "raster 9 9": "1,55",
    "raster 9 10": "8,07",
    "raster 9 12": "0,29",
    "abstimmen 2 4": "12,2",
    "probieren 4 0": "0,042",
    "treiber 3 5": "99,6",
    "treiber 3 7": "95,8",
    "treiber 5 0": "98,9",
    "treiber 6 3": "99,0",
    "treiber 6 7": "87,1",
    "treiber 7 1": "98,7",
    "treiber 7 6": "21,8",
    "treiber 8 6": "22,2",
    "treiber 12 3": "99,0",
    "treiber 12 7": "87,1",
    "treiber 13 3": "98,1",
    "treiber 14 0": "96,4",
    "treiber 14 2": "11,2",
    "zeit 0 0": "90,4",
    "zeit 0 1": "98,4",
    "zeit 1 1": "98,3",
    "zeit 2 1": "98,3",
    "zeit 2 4": "99,2",
    "zeit 3 1": "98,3",
    "zeit 4 1": "98,3",
    "zeit 5 0": "73,4",
    "zeit_raster 0 7": "7,17",
    "zeit_raster 1 4": "2,03",
    "zeit_raster 1 5": "3,90",
    "zeit_raster 2 0": "0,82",
    "zeit_raster 2 7": "32,07",
    "Text Median # % vom Start 0, # % vo 2": "0,26",
    "Text mit # % nahe bei der naiven Re 1": "0,26",
    "Text erreicht das Wahlmodell im Bas 1": "98,3",
    "Text Median # gegen # %, größter Ve 0": "2,03",
    "Text nur # % (y = # nach 300 Abfahr 2": "98,3",
    "Text vom besten y # gegen # %, von  1": "98,3",
}

_MARKEN: list = []


def de(wert, stellen: int = 1) -> str:
    """Platzhalter für eine Zahl, die an dieser Stelle aus der README gelesen und geprüft wird."""
    _MARKEN.append((float(wert), stellen))
    return f"\x00{len(_MARKEN) - 1}\x00"


def _aufloesung(wert: float) -> float:
    """Möglicher Rundungsfehler einer gespeicherten Zahl, aus ihren Nachkommastellen (höchstens vier)."""
    text = repr(round(wert, 6))
    return 0.5 * 10.0 ** -min(len(text.split(".")[1]), 4)


def _pruefe(wert: float, gedruckt: str, ort: str) -> None:
    aufloesung = _aufloesung(wert)
    if halb(gedruckt) <= aufloesung + 1e-12:           # so genau gedruckt wie gespeichert: nur einmal gerundet
        passt(wert, gedruckt, ort)
    else:
        passt_fest(wert, gedruckt, ort, aufloesung, GRENZFAELLE)


def _zahlmuster(stellen: int) -> str:
    """Eine gedruckte Zahl mit genau `stellen` Nachkommastellen."""
    return rf"(\d+,\d{{{stellen}}})(?!\d)" if stellen else r"(\d+)(?!,?\d)"


def _lies(stueck: str, text: str, ort: str) -> bool:
    """Sucht `stueck` (mit Platzhaltern) in `text` und prüft jede gelesene Zahl; False, wenn das Satzstück fehlt."""
    teile = re.split("\x00(\\d+)\x00", stueck)
    muster = "".join(re.escape(x) if i % 2 == 0 else _zahlmuster(_MARKEN[int(x)][1]) for i, x in enumerate(teile))
    treffer = re.search(muster, text)
    if not treffer:
        return False
    for k, (index, gedruckt) in enumerate(zip(teile[1::2], treffer.groups())):
        stelle = f"Text {stueck_klar(stueck)[:30]}" if ort == "Text" else ort
        _pruefe(_MARKEN[int(index)][0], gedruckt, f"{stelle} {k}")
    return True


def stueck_klar(stueck: str) -> str:
    return re.sub("\x00\\d+\x00", "#", stueck)


def test_alle_teile_sind_eingefroren():
    assert set(D) == set(T.TEILE)


ANKER = {"exakt": "### Ohne Stichprobenfehler", "abbildung": "120 Zufallsaufgaben (C 30 oder 50", "anlauf": "### Anlauf", "starts": "### Startwert",
         "raster": "### 120 Zufallsaufgaben (Abfahrten", "abstimmen": "**Abstimmung auf 40", "probieren": "Nachmessung mit längerem Probieren",
         "treiber": "### Wovon es abhängt", "duenn": "**Dünne billige Nachfrage", "zeit": "### Wenn die Zeitannahme fällt", "zeit_raster": "40 der Zufallsaufgaben ("}


def _tabellenzeilen(anker: str) -> list:
    """Die Zeilen der ersten Tabelle nach `anker` (ohne Kopf und Trennzeile)."""
    zeilen = []
    for line in README.split(anker, 1)[1].splitlines():
        if line.startswith("|"):
            zeilen.append(line)
        elif zeilen:
            break
    return zeilen[2:]


@pytest.mark.parametrize("tabelle", list(Z.TABELLEN))
def test_readme_tabelle(tabelle, monkeypatch):
    monkeypatch.setattr(Z, "de", de)
    zeilen = Z.TABELLEN[tabelle](D)
    readme = _tabellenzeilen(ANKER[tabelle])
    assert zeilen and len(zeilen) == len(readme), (len(zeilen), len(readme))
    for nr, (zeile, gedruckt) in enumerate(zip(zeilen, readme)):
        assert _lies(zeile, gedruckt, f"{tabelle} {nr}"), (stueck_klar(zeile), gedruckt)


# --- einzelne Zellen neu gerechnet --------------------------------------------------------------------------------------------------------------

def _gleich(neu, alt, pfad=""):
    if isinstance(alt, dict):
        for k in alt:
            _gleich(neu[k], alt[k], f"{pfad}/{k}")
    elif isinstance(alt, list):
        assert len(neu) == len(alt), pfad
        for i, (x, y) in enumerate(zip(neu, alt)):
            _gleich(x, y, f"{pfad}/{i}")
    elif isinstance(alt, float) or isinstance(neu, float):
        assert neu == pytest.approx(alt, abs=BAND), pfad
    else:
        assert neu == alt, pfad


@pytest.mark.parametrize("teil", ["basis", "anlauf", "nachfuehren_duenn"])
def test_basisteile_neu_gerechnet(teil):
    _gleich(T.rechne(teil), D[teil], teil)


@pytest.mark.parametrize("bedingung,start,anlauf", [("raster_null10", "null", 10), ("raster_best10", "best", 10), ("raster_C10", "C", 10), ("raster_best1", "best", 1)])
def test_eine_zufallsaufgabe_je_bedingung_neu_gerechnet(bedingung, start, anlauf):
    i = 3
    aufgabe = R.aufgaben(R.N_MESS, R.SEED_MESS)[i]
    tafel, y = R.messe(aufgabe, R.SEED_LERNEN + i, [(n, start, anlauf) for n in T.RASTER_REGELN])
    for n in T.RASTER_REGELN:
        assert R.verlust(tafel, y[(n, start, anlauf)]) == pytest.approx(D[bedingung]["je_aufgabe"][n][i], abs=BAND), n


@pytest.mark.parametrize("bedingung", ["raster_null10", "raster_best10", "raster_C10", "raster_best1"])
def test_statistik_passt_zu_den_einzelwerten(bedingung):
    for n in T.RASTER_REGELN:
        neu = R.statistik(D[bedingung]["je_aufgabe"][n])
        for k in ("median", "mittel", "q95", "max"):
            assert neu[k] == pytest.approx(D[bedingung][n][k], abs=0.002), (n, k)


def test_treiber_und_flaeche_neu_gerechnet():
    z = D["treiber"]["L"][0]
    neu = T._treiber_zeile(z["L"], z["F"], z["H"], False)
    for k in ("y_best", "ende", "anteil_ende", "ohne_schutz"):
        assert neu[k] == pytest.approx(z[k], abs=BAND), k
    fl = D["flaeche"]
    for i, j in ((0, 0), (6, 3), (10, 8)):
        phi, L = fl["phi"][i], fl["L"][j]
        neu = T._treiber_zeile(float(L), T.HOCH * phi, T.HOCH * (1 - phi), False)
        assert 100 - neu["anteil_ende"] == pytest.approx(fl["verlust"][i][j], abs=BAND)
        assert neu["ende"] - neu["y_best"] == fl["diff"][i][j]


def test_zeitannahme_beispiel_neu_gerechnet():
    tafel, y = R.messe(T.BASIS, T.SEED_BASIS, [("naiv_emp", "best", 10), ("wahl", "best", 10)], zeit="danach", abfahrten=200, laeufe=T.LAEUFE_BASIS)
    for n in ("naiv_emp", "wahl"):
        assert tafel.anteil()[y[(n, "best", 10)][150:200]].mean() == pytest.approx(D["zeit"]["danach"][n]["best"]["anteil"], abs=BAND), n


# --- Aussagen der Texte --------------------------------------------------------------------------------------------------------------------------

def test_gewaehlte_einstellungen():
    assert D["abstimmen"]["gewaehlt"] == NACH_ABGESTIMMT and D["abstimmen"]["gewaehlt_wahl"] == R.WAHL_GEWAEHLT


FLIESSTEXT = " ".join(README.split())
RASTER = {k: D[f"raster_{k}"] for k in ("null10", "best10", "C10", "best1")}


def _steht(*stuecke, text=FLIESSTEXT):
    fehlt = [stueck_klar(s) for s in stuecke if not _lies(s, text, "Text")]
    assert not fehlt, fehlt


def _je(regel, bedingung, stat, stellen):
    return de(RASTER[bedingung][regel][stat], stellen)


def _gepaart(a, b):
    """Verlust von a minus Verlust von b je Aufgabe."""
    return [x - y for x, y in zip(a, b)]


def test_aussagen_ohne_stichprobenfehler():
    basis, emp = D["basis"], D["basis"]["fassungen"]["empirisch"]
    assert emp["fixpunkte"] == list(range(8, 18)) and emp["pfad_best"][-1] == 17 and emp["ende_null"] == 8 and basis["y_best"] == 21
    _steht(f"endet die Schleife bei 17 ({de(emp['anteil_best'])} %)", "Fixpunkte sind alle y von 8 bis 17", f"endet sie bei 8 ({de(emp['anteil_null'])} %)")
    a = D["abbildung"]["empirisch"]
    _steht(f"in {a['darunter']} darunter, in {a['gleich']} beim besten, in {a['darueber']} darüber",
           f"verlöre auf denselben Aufgaben im Median {de(D['abbildung']['ohne_schutz']['median'], 2)} %", f"Ohne Schutz: {de(basis['ohne_schutz'], 2)} %",
           f"{de(basis['schranke'], 2)} gegen {de(basis['erloes_best'], 2)} für das beste feste y")


def test_aussagen_ueber_die_zufallsaufgaben():
    drei = ("null10", "best10", "C10")
    _steht("Median " + _je("naiv_emp", "null10", "median", 2) + " % vom Start 0, " + _je("naiv_emp", "best10", "median", 2) + " % vom besten y, "
           + _je("naiv_emp", "C10", "median", 2) + " % vom Start C",
           "größter Verlust " + " / ".join(_je("naiv_emp", k, "max", 1) for k in drei) + " %",
           f"Start beim besten y: Median {_je('naiv_emp', 'best1', 'median', 2)} %",
           "(" + " / ".join(_je("em", k, "median", 2) for k in drei) + " % von den Starts 0 / bestes y / C)",
           f"95-%-Quantil stark ({_je('naiv_emp', 'null10', 'q95', 1)} → {_je('em', 'null10', 'q95', 1)} %)")
    c5_median = {de_text(RASTER[k]["nach_c5"]["median"], 2) for k in drei}
    assert len(c5_median) == 1
    c5 = [RASTER[k]["nach_c5"]["max"] for k in drei]
    _steht(f"Median {_je('nach_c5', 'null10', 'median', 2)} % von jedem der drei Starts", f"größter Verlust {de(min(c5), 0)} bis {de(max(c5), 0)} %")
    median = [RASTER[k]["wahl"]["median"] for k in drei]
    _steht(f"Median {de(min(median), 2)} bis {de(max(median), 2)} %", f"größter Verlust {_je('wahl', 'null10', 'max', 2)} bis {_je('wahl', 'C10', 'max', 2)} %",
           f"{_je('wahl', 'best1', 'max', 2)} % ohne Anlauf", f"vom Start 0 bis zu {_je('wahl_f0', 'null10', 'max', 1)} %",
           f"größter Verlust {_je('wahl_f0', 'null10', 'max', 1)} % vom Start 0, {_je('wahl_f0', 'C10', 'max', 1)} % vom Start C, {_je('wahl_f0', 'best1', 'max', 1)} % ohne Anlauf")


def test_aussagen_zum_anlauf_und_gepaart():
    best = RASTER["best10"]["je_aufgabe"]
    d = _gepaart(RASTER["best1"]["je_aufgabe"]["naiv_emp"], best["naiv_emp"])
    _steht(f"Median {_je('naiv_emp', 'best1', 'median', 2)} % ohne und {_je('naiv_emp', 'best10', 'median', 2)} % mit 10 Abfahrten Anlauf",
           f"im Mittel {de(sum(d) / len(d), 2)} Punkte schlechter, in {sum(v > 0.5 for v in d)} der {len(d)} Aufgaben")
    assert not any(v < -0.5 for v in d)

    def zaehle(regel):
        g = _gepaart(best["naiv_emp"], best[regel])
        # Liegt eine gespeicherte Differenz (drei Stellen) genau auf der Schwelle 0,2, entscheidet die Datei nicht: die Aufgabe ungerundet nachrechnen
        # (kleinster gemessener Abstand zur Schwelle rund 0,0002 Punkte)
        for i, v in enumerate(g):
            if abs(abs(v) - 0.2) < 5e-4:
                kombis = [(name, "best", 10) for name in ("naiv_emp", regel)]
                tafel, y = R.messe(R.aufgaben(R.N_MESS, R.SEED_MESS)[i], R.SEED_LERNEN + i, kombis)
                g[i] = R.verlust(tafel, y[kombis[0]]) - R.verlust(tafel, y[kombis[1]])
        return sum(v > 0.2 for v in g), sum(v < -0.2 for v in g)

    w, em, c5, c2 = (zaehle(n) for n in ("wahl", "em", "nach_c5", "nach_c2"))
    _steht(f"Wahlmodell (mit Probierregel) besser auf {w[0]}, schlechter auf {w[1]} Aufgaben; EM {em[0]} und {em[1]}; Nachführen C/5 {c5[0]} und {c5[1]}; Nachführen C/2 {c2[0]} und {c2[1]}")


def test_aussagen_zum_nachfuehren():
    _steht(f"C/30 ist vom besten y aus gut (Median {_je('nach_c30', 'best10', 'median', 2)} %, größter {_je('nach_c30', 'best10', 'max', 1)} %)",
           f"von 0 ({_je('nach_c30', 'null10', 'median', 2)} %) und von C ({_je('nach_c30', 'C10', 'median', 2)} %) schlecht",
           f"mit {_je('nach_c5', 'C10', 'median', 2)} % nahe bei der naiven Rechnung ({_je('naiv_emp', 'C10', 'median', 2)} %), vom Start 0 weit davor ({_je('naiv_emp', 'null10', 'median', 2)} %)")
    m = D["abstimmen"]["mittel"]
    assert m["nach_c10"]["alle"] - m["nach_c5"]["alle"] < 0.05, "C/10 praktisch gleichauf"
    # „im Basisfall zwischen 17 und 18“, von allen drei Starts
    for start in ("null", "best", "C"):
        for name in ("nach_c5", "nach_c2"):
            assert 17 <= D["starts"][name][start]["y"] <= 18, (name, start)


def test_aussagen_zu_den_treibern():
    zehn = D["treiber"]["L"][0]
    assert zehn["L"] == 10 and zehn["y_best"] == 50 and all(z["y_best"] == 50 for z in D["treiber"]["L"][:3])
    _steht(f"(L = 10: {de(100 - zehn['naiv']['anteil'], 0)} Punkte)")
    ohne = D["treiber"]["F"][0]
    assert ohne["F"] == 0 and ohne["ende"] == ohne["y_best"]
    _steht(f"die gelernte Schleife verlor dort noch {de(100 - ohne['naiv']['anteil'])} Punkte")


def _oberes_ende_bei_lueckenlosem_steigbereich(f) -> int:
    """Der Bereich f[y] >= y (dort steigt das Nachführen) ist 0..k ohne Lücke, und k ist der größte Fixpunkt."""
    steigt = [y for y in range(len(f)) if f[y] >= y]
    assert steigt == list(range(len(steigt)))
    assert steigt[-1] == max(spd_rules.fixpunkte(f))
    return steigt[-1]


def test_steigbereich_im_basisfall_lueckenlos():
    tafel = spd_chain.tafel(T.BASIS.C, T.BASIS.lam, T.BASIS.preis)
    assert _oberes_ende_bei_lueckenlosem_steigbereich(spd_rules.abbildung(tafel, "empirisch")) == 17
    _steht("so im Basisfall und in allen 120 Zufallsaufgaben unten, nicht allgemein bewiesen", "zwischen 17 und 18 statt 21")


def test_aussagen_zum_oberen_ende_und_zum_kleinen_schritt():
    ende = []
    for a in R.aufgaben(R.N_MESS, R.SEED_MESS):
        tafel = spd_chain.tafel(a.C, a.lam, a.preis)
        ende.append(_oberes_ende_bei_lueckenlosem_steigbereich(spd_rules.abbildung(tafel, "empirisch")) - tafel.y_best)
    _steht(f"(120 Aufgaben: dieses Ende liegt in {sum(d == 0 for d in ende)} beim besten, in {sum(d < 0 for d in ende)} darunter, in {sum(d > 0 for d in ende)} darüber)")
    assert len(ende) == 120
    c30 = D["nachfuehren_duenn"]["nach_c30"]["10"]
    _steht(f"sinkt viel langsamer (nach 400 Abfahrten von 50 auf {de(c30['y'])})")
    best, ec = (RASTER[k]["naiv_emp"]["max"] for k in ("best10", "C10"))
    em_best, em_c = (RASTER[k]["em"]["max"] for k in ("best10", "C10"))
    assert de_text(best) == de_text(ec) and de_text(em_best) == de_text(em_c)
    _steht(f"(vom besten y und von C aus {de(best)} → {de(em_best)} %; vom Start 0 {_je('naiv_emp', 'null10', 'max', 1)} → {_je('em', 'null10', 'max', 1)} %)")


def test_aussagen_zur_zeitannahme():
    z, spaet, danach = D["zeit"]["1"], D["zeit_raster_1"], D["zeit_raster_danach"]
    wahl, naiv = de(z["wahl"]["best"]["anteil"]), de(z["naiv_emp"]["best"]["anteil"])
    _steht(f"erreicht das Wahlmodell im Basisfall vom Start beim besten y {wahl} % gegen {naiv} % der naiven Rechnung",
           f"in {spaet['wahl_schlechter']} schlechter und in {spaet['wahl_besser']} besser",
           f"Median {de(spaet['wahl']['median'], 2)} gegen {de(spaet['naiv_emp']['median'], 2)} %, größter Verlust {de(spaet['wahl']['max'])} gegen {de(spaet['naiv_emp']['max'])} %",
           f"nur {wahl} % (y = {de(z['wahl']['best']['y'], 0)} nach 300 Abfahrten statt {z['y_best']}), die naive Rechnung {naiv} %",
           f"({D['zeit_raster_05']['wahl_besser']} besser, {D['zeit_raster_05']['wahl_schlechter']} schlechter)",
           f"bei {de(D['zeit']['danach']['wahl']['best']['anteil'])} % (naiv {de(D['zeit']['danach']['naiv_emp']['best']['anteil'])} %, Start beim besten y)",
           f"im größten Fall {de(danach['wahl']['max'])} % (Median {de(danach['wahl']['median'], 2)} %)")
    assert spaet["wahl"]["max"] < spaet["naiv_emp"]["max"]


def test_aussagen_zeitannahme_haengt_am_start():
    """Bei d = 1 ist das Wahlmodell vom besten y und von C aus schlechter, vom Start 0 aus besser als die naive Rechnung."""
    z = D["zeit"]["1"]

    def paar(start):
        return de(z["wahl"][start]["anteil"]), de(z["naiv_emp"][start]["anteil"])

    for start in ("best", "C"):
        assert z["wahl"][start]["anteil"] < z["naiv_emp"][start]["anteil"] - 0.2, start
    assert z["wahl"]["null"]["anteil"] > z["naiv_emp"]["null"]["anteil"] + 0.2
    _steht("und von C aus {} gegen {} %; vom Start 0 bleibt es vorn ({} gegen {} %)".format(*paar("C"), *paar("null")),
           "von 50 aus sind es {} gegen {} %".format(*paar("C")),
           "Vom Start 0 aus bleibt es dagegen vorn ({} gegen {} %)".format(*paar("null")),
           "vom besten y {} gegen {} %, von 50 aus {} gegen {} %, vom Start 0 aber {} gegen {} %".format(*paar("best"), *paar("C"), *paar("null")))


def test_aussagen_ohne_flexible_kunden_von_niedrigem_start():
    zellen, vom_start, vom_besten = 0, 0, 0
    for L in (0, 10, 20, 30, 40, 50, 60, 80):
        for H in (10, 15, 25, 40):
            tafel = spd_chain.tafel(50, (float(L), 0.0, float(H)), 2.5)
            f = spd_rules.abbildung(tafel, "empirisch")
            zellen += 1
            vom_start += bool(100 - tafel.anteil()[spd_rules.pfad(f, 0)[-1]] >= 0.5)
            vom_besten += bool(100 - tafel.anteil()[spd_rules.pfad(f, tafel.y_best)[-1]] >= 0.5)
            if (L, H) == (40, 25):
                ende = spd_rules.pfad(f, 0)[-1]
                _steht(f"endet sie vom Start 0 bei {ende} statt {tafel.y_best} ({de(tafel.anteil()[ende])} %)")
    assert vom_besten == 0
    _steht(f"verliert sie vom Start 0 in {vom_start} der {zellen} Zellen mindestens 0,5 Punkte, vom besten y in keiner")


def test_aussagen_raten_bei_ankunft_erst_danach():
    tafel = spd_chain.tafel(T.BASIS.C, T.BASIS.lam, T.BASIS.preis, "danach")
    regel = spd_loop.Wahlmodell(T.LAEUFE_BASIS, tafel.y_best, tafel, **R.WAHL_VARIANTEN[R.WAHL_GEWAEHLT])
    spd_loop.lauf({"w": (regel, 10)}, T.BASIS.C, T.BASIS.lam, "danach", T.SEED_BASIS, 300, T.LAEUFE_BASIS)
    raten = regel.raten()
    L, F, H = T.BASIS.lam
    assert raten.H.mean() < 0.5 and raten.L.mean() > 2 * L, "H nahe 0, L mehr als doppelt so hoch wie wahr"
    _steht(f"H nahe 0 statt {de(H, 0)}, L rund {de(raten.L.mean(), 0)} statt {de(L, 0)}, F rund {de(raten.F.mean(), 0)} statt {de(F, 0)}")


def test_aussagen_nachfuehren_haengt_an_der_schrittweite():
    m = D["abstimmen"]["mittel"]
    _steht(f"({de(m['nach_c5']['alle'], 3)} gegen {de(m['nach_c10']['alle'], 3)} in der Abstimmung)",
           f"größten Verlust {_je('nach_c10', 'best10', 'max', 1)} statt {_je('nach_c5', 'best10', 'max', 1)} % und im Mittel {_je('nach_c10', 'best10', 'mittel', 2)} statt {_je('nach_c5', 'best10', 'mittel', 2)} %",
           f"vom besten y und von C aus {_je('nach_c10', 'C10', 'max', 1)} %, vom Start 0 {_je('nach_c10', 'null10', 'max', 1)} %")
    assert de_text(RASTER["best10"]["nach_c10"]["max"]) == de_text(RASTER["C10"]["nach_c10"]["max"])


def test_aussagen_unter_befunde_und_korrekturen():
    abschnitt = README.split("## Befunde und Korrekturen", 1)[1].split("## Verifikation", 1)[0]
    flach = " ".join(abschnitt.split())
    a = D["abbildung"]["empirisch"]
    stuecke = (
        f"in {a['darunter']} darunter, in {a['gleich']} beim besten und in {a['darueber']} darüber",
        f"Es senkt den Median (Start beim besten y: {_je('em', 'best10', 'median', 2)} statt {_je('naiv_emp', 'best10', 'median', 2)} %)",
        f"den größten Verlust kaum ({_je('em', 'best10', 'max', 1)} statt {_je('naiv_emp', 'best10', 'max', 1)} %)",
        f"{_je('naiv_emp', 'null10', 'q95', 1)} → {_je('em', 'null10', 'q95', 1)} %",
        f"C/5 {_je('nach_c5', 'best10', 'max', 1)} %", f"C/10 {_je('nach_c10', 'best10', 'max', 1)} %",
        f"höchstens {de(max(RASTER[k]['wahl']['max'] for k in ('null10', 'best10', 'C10')), 2)} %",
        f"bis zu {_je('wahl_f0', 'null10', 'max', 1)} %",
        f"in {D['zeit_raster_1']['wahl_schlechter']} schlechter und in {D['zeit_raster_1']['wahl_besser']} besser",
        f"erreicht trotzdem {de(D['zeit']['danach']['wahl']['best']['anteil'])} %",
        f"im größten Fall {de(D['zeit_raster_danach']['wahl']['max'])} %",
    )
    _steht(*stuecke, text=flach)


def test_laengeres_probieren_verliert_nicht_mehr():
    p = D["probieren_laenger"]
    gewaehlt = p["5"]
    assert all(v["mittel"] < gewaehlt["mittel"] and v["max"] < gewaehlt["max"] for k, v in p.items() if k != "5")
    assert gewaehlt["mittel"] == pytest.approx(D["abstimmen"]["mittel"][R.WAHL_GEWAEHLT]["alle"], abs=0.002)


def test_testzahl_der_readme_ist_genannt():
    assert re.search(r"Zahl der Tests: \d+", README)
