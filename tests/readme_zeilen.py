"""Die Tabellenzeilen der README, aus `spd_tabellen.json` gebaut (Zahlen mit deutschem Komma). `tests/test_claims.py` liest jede Zahl dieser Zeilen aus der README und prüft ihre Rundung."""

import spd_raster as R
import spd_tables as T
from spd_evaluation import NACH_ABGESTIMMT, NAMEN, bereiche, de

FASSUNG = {"empirisch": "empirisches Quantil", "poisson": "Poisson-Mittel", "normal": "Normalfit"}
ZEIT = {"0": "gleichmäßig", "0.25": "d = 0,25", "0.5": "d = 0,5", "0.75": "d = 0,75", "1": "d = 1", "danach": "erst nach allen anderen"}
ABSTIMM = {"wahl_probe05": "Wahlmodell, Probieren bis 0,5 Buchungszeiten", "wahl_probe2": "Wahlmodell, bis 2", "wahl_probe5": "Wahlmodell, bis 5",
           "wahl_offen": "Wahlmodell, bis 2, billig nie ganz zu", "wahl_f0": "Wahlmodell ohne Probieren (F = 0)"}


def name(regel):
    return NAMEN[regel].replace("|", "/") + (" (gewählt)" if regel == NACH_ABGESTIMMT else "")


def zeile(*zellen):
    return "| " + " | ".join(str(z) for z in zellen) + " |"


def _paar(w):
    return f"{de(w['anteil'])} % (y {de(w['y'])})"


def exakt(d):
    b = d["basis"]["fassungen"]
    return [zeile(FASSUNG[k], bereiche(v["fixpunkte"]), " → ".join(str(x) for x in v["pfad_best"]), f"{de(v['anteil_best'], 2)} %", f"{v['ende_null']} ({de(v['anteil_null'], 2)} %)", v["ende_C"])
            for k, v in b.items()]


def abbildung(d):
    a = d["abbildung"]
    return [zeile(FASSUNG[k], a[k]["darunter"], a[k]["gleich"], a[k]["darueber"], de(a[k]["verlust"]["median"], 2), de(a[k]["verlust"]["mittel"], 2), de(a[k]["verlust"]["max"], 1))
            for k in FASSUNG]


def anlauf(d):
    return [zeile(name(n), *[_paar(d["anlauf"][n][str(w)]) for w in T.ANLAEUFE_BASIS]) for n in T.LANG_REGELN]


def starts(d):
    return [zeile(name(n), *[_paar(w[s]) for s in R.STARTS]) for n, w in d["starts"].items()]


def raster(d):
    teile = ("raster_null10", "raster_best10", "raster_C10", "raster_best1")
    aus = []
    for n in T.RASTER_REGELN:
        zellen = [" / ".join(de(d[t][n][k], 2) for k in ("median", "mittel", "q95", "max")) for t in teile]
        aus.append(zeile(name(n), *zellen))
    return aus


def abstimmen(d):
    aus = []
    for n, v in d["abstimmen"]["mittel"].items():
        gewaehlt = " (gewählt)" if n == R.WAHL_GEWAEHLT else ""
        titel = ABSTIMM[n] + gewaehlt if n in ABSTIMM else name(n)
        aus.append(zeile(titel, de(v["null"], 2), de(v["best"], 2), de(v["C"], 2), de(v["alle"], 2), de(v["max"], 1)))
    return aus


def treiber(d):
    aus = []
    for k in ("L", "F"):
        for z in d["treiber"][k]:
            aus.append(zeile(int(z[k]), z["y_best"], z["ende"], f"{de(z['anteil_ende'])} %", _paar(z["naiv"]), _paar(z["em"]), _paar(z["wahl"]), f"{de(z['ohne_schutz'])} %"))
    return aus


def duenn(d):
    w = d["nachfuehren_duenn"]
    return [zeile(name(n), _paar(w[n]["1"]), _paar(w[n]["10"])) for n in w if n != "y_best"]


def zeit(d):
    return [zeile(ZEIT[k], d["zeit"][k]["y_best"], *[de(d["zeit"][k][regel][s]["anteil"]) for regel in ("naiv_emp", "wahl") for s in R.STARTS]) for k in T.ZEITEN]


def zeit_raster(d):
    aus = []
    for k, titel in (("zeit_raster_05", ZEIT["0.5"]), ("zeit_raster_1", ZEIT["1"]), ("zeit_raster_danach", ZEIT["danach"])):
        w = d[k]
        aus.append(zeile(titel, *[" / ".join(de(w[n][s], 2) for s in ("median", "mittel", "q95", "max")) for n in ("naiv_emp", "wahl")], w["wahl_besser"], w["wahl_schlechter"]))
    return aus


def probieren(d):
    return [zeile(f"{k} (gewählt)" if f"wahl_probe{k}" == R.WAHL_GEWAEHLT else k, de(v["mittel"], 3), de(v["max"], 2)) for k, v in d["probieren_laenger"].items()]


TABELLEN = {"exakt": exakt, "abbildung": abbildung, "anlauf": anlauf, "starts": starts, "raster": raster, "abstimmen": abstimmen, "probieren": probieren, "treiber": treiber, "duenn": duenn,
            "zeit": zeit, "zeit_raster": zeit_raster}
