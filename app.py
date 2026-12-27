"""Spiral-down - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Eine Abfahrt mit Slots, zwei Preise. Ein Teil der Kunden würde teuer zahlen, kauft aber billig, solange billig offen ist. Wer das Schutzniveau
nach jeder Abfahrt mit Littlewood aus den eigenen teuren Verkäufen neu bestimmt, rechnet mit einer Größe, die von der eigenen Steuerung abhängt.
Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

from dataclasses import replace

import streamlit as st

import spd_chain
import spd_constants as C
import spd_evaluation as ev
import spd_tables as T
from spd_evaluation import NAMEN, START_NAMEN, Settings
from spd_evaluation import de as _de_stellen
from spd_layout import dunkles_design, kopf_css
from spd_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from spd_visualization import build_abbildung, build_flaeche, build_verlauf, build_zeit

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Spiral-down – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _daten():
    return T.lade()


@st.cache_data(show_spinner=False, max_entries=40)
def _tafel(billig, flexibel, teuer, preis, zeit):
    return ev.tafel_von(Settings(l=billig, f=flexibel, h=teuer, preis=preis, zeit=zeit))


@st.cache_data(show_spinner=False, max_entries=40)
def _schranke(billig, flexibel, teuer, preis, zeit):
    return spd_chain.wahl_dp(C.CAPACITY, (billig, flexibel, teuer), preis, zeit)


@st.cache_data(show_spinner=False, max_entries=40)
def _hauptlauf(s):
    return ev.hauptlauf(s, _tafel(s.l, s.f, s.h, s.preis, s.zeit))


@st.cache_data(show_spinner=False, max_entries=40)
def _anlauf(s):
    return ev.anlauf_vergleich(s, _tafel(s.l, s.f, s.h, s.preis, s.zeit))


@st.cache_data(show_spinner=False, max_entries=60)
def _gegenmittel(s, regel):
    return ev.gegenmittel_lauf(s, _tafel(s.l, s.f, s.h, s.preis, s.zeit), regel)


@st.cache_data(show_spinner=False, max_entries=40)
def _zeit(s):
    return ev.zeit_lauf(s, _tafel(s.l, s.f, s.h, s.preis, s.zeit))


def _tabelle(zeilen):
    st.dataframe(zeilen, width="stretch", hide_index=True)


def _kurz(name):
    """Name einer Regel in Tabellen; die gewählten Einstellungen sind als solche markiert."""
    return NAMEN[name] + (" (gewählt)" if name == ev.NACH_ABGESTIMMT else "")


def de(wert, stellen=1):
    """Deutsche Zahl. Liegt der Wert genau auf der Rundungsgrenze, steht eine Stelle mehr da: Die eingefrorenen Zahlen sind selbst schon gerundet und würden sonst
    ein zweites Mal gerundet (aus 0,26456, gespeichert 0,265, würde 0,27)."""
    rest = abs(float(wert)) * 10 ** stellen % 1.0
    return _de_stellen(wert, stellen + 1 if abs(rest - 0.5) < 1e-6 else stellen)


def _paar(werte):
    """{'y': .., 'anteil': ..} -> '98,3 % (y 16,0)'."""
    return f"{de(werte['anteil'])} % (y {de(werte['y'])})"


D = _daten()
BASIS = D["basis"]
STARTS = D["starts"]
RASTER = {"null": D["raster_null10"], "best": D["raster_best10"], "C": D["raster_C10"]}
RASTER_OHNE = D["raster_best1"]
ABB = D["abbildung"]
ABSTIMMEN = D["abstimmen"]["mittel"]
ZEITEN_FEST = D["zeit"]
N_AUFGABEN = RASTER["best"]["naiv_emp"]["n"]

# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in spd_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🌀 Spiral-down")

_m = {k: v["naiv_emp"] for k, v in RASTER.items()}
_a = ABB["empirisch"]
st.markdown(
    f"""
Eine Reederei verkauft die Slots einer Abfahrt zu **zwei Preisen** und hält für den teuren ein **Schutzniveau** y frei. Nach jeder Abfahrt bestimmt sie y mit **Littlewood** neu, aus ihren **teuren Verkäufen**.
Ein Teil der Kunden ist aber **flexibel**: Er würde teuer zahlen, kauft billig, solange billig offen ist. Die teuren Verkäufe hängen damit vom eigenen y ab, und die Rechnung behandelt sie wie eine unabhängige Nachfrage.
Dann kann y von Abfahrt zu Abfahrt sinken (**Spiral-down**).

Auf {N_AUFGABEN} Zufallsaufgaben (naive Rechnung mit empirischem Quantil, 10 Abfahrten Anlauf, Abfahrten 151 bis 200) ging gegen das beste feste y im **Median** verloren: Start billig ganz zu {de(_m['C']['median'], 2)} %,
Start beim besten y {de(_m['best']['median'], 2)} %, Start ohne Schutz {de(_m['null']['median'], 2)} %; beim Start im besten y höchstens {de(_m['best']['max'])} %. Ohne Stichprobenfehler endet die Schleife vom besten y aus in
{_a['darunter']} Aufgaben darunter, in {_a['gleich']} beim besten und in {_a['darueber']} darüber.

Hier kommt zum Abschneiden ein falsches **Verhaltensmodell**; Littlewood selbst ist nicht der Fehler. Ein aus Zeitstempeln geschätztes **Wahlmodell** (mit Probierregel, siehe Experiment 4) verlor auf denselben Aufgaben von jedem der drei Starts höchstens {de(max(v['wahl']['max'] for v in RASTER.values()), 2)} %,
solange seine Annahme gleichmäßiger Ankünfte gilt. Kommen die nur teuer kaufenden Kunden dagegen spät (Ankunftsdichte 2t), ist es im Basisfall vom Start beim besten y und von {C.CAPACITY} aus schlechter als die naive Rechnung
(vom besten y {de(ZEITEN_FEST['1']['wahl']['best']['anteil'])} gegen {de(ZEITEN_FEST['1']['naiv_emp']['best']['anteil'])} % des besten festen y); vom Start 0 aus bleibt es vorn ({de(ZEITEN_FEST['1']['wahl']['null']['anteil'])} gegen {de(ZEITEN_FEST['1']['naiv_emp']['null']['anteil'])} %). Alle Daten sind erfunden; Anwendungsbeispiel, keine Beratung.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/spiral-down-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Eine Reederei verkauft die Plätze einer Abfahrt zu einem billigen und einem teuren Preis und hält für den teuren einige Plätze frei: das **Schutzniveau**. Wie viele, rechnet sie nach jeder Abfahrt aus ihren eigenen teuren Verkäufen neu aus. Ein Teil der Kunden würde teuer zahlen, kauft aber billig, solange es geht. Hält die Reederei weniger frei, kann sie deshalb weniger teure Verkäufe sehen und danach noch weniger freihalten. Diese Abwärtsbewegung heißt **Spiral-down**. Sie muss nicht bis null führen, und in manchen Aufgaben tritt sie nicht auf. Die Demo vergleicht Gegenmittel; jedes hat Voraussetzungen. Alle Daten sind erfunden.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/spiral-down-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Spirale", expanded=True):
    st.markdown(
        f"""
1. **Kunden:** Je Abfahrt kommen Poisson-verteilt viele Anfragen dreier Arten, gemischt über die Buchungszeit: **L** zahlt nur billig, **F** (flexibel) würde teuer zahlen, kauft aber billig, solange billig offen ist, **H** kauft nur teuer.
2. **Steuern:** Billig ist offen, solange weniger als {C.CAPACITY} − y billige Slots verkauft sind. Danach kauft F den teuren Preis.
3. **Beobachten:** Die Reederei sieht ihre Verkäufe je Preis und ob die Abfahrt ausgebucht war, nicht die Art der Kunden.
4. **Neu bestimmen:** Nach dem **Anlauf** (die ersten Abfahrten laufen mit dem Start-y) folgt y aus allen bisherigen teuren Verkäufen: das größte y mit P(teure Verkäufe ≥ y) **>** 1/f (f = teurer Preis, billig = 1).
   Das ist Littlewood, nur mit den Verkäufen an der Stelle der Nachfrage. Wählbar sind empirisches Quantil, Poisson-Mittel und Normalfit.
5. **Messen:** Der erwartete Erlös jedes festen y ist hier **exakt** berechnet. Angezeigt wird er in Prozent des **besten festen y**; zufällig ist nur der Lernweg.
"""
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Kunden je Abfahrt (Mittel)**")
    billig = st.slider("Nur billig (L)", *bounds("l_slider"), key="l_slider", help="Mittlere Zahl der Anfragen, die nur den billigen Preis zahlen.")
    flexibel = st.slider("Flexibel (F)", *bounds("f_slider"), key="f_slider", help="Würden teuer zahlen, kaufen billig, solange billig offen ist.")
    teuer = st.slider("Nur teuer (H)", *bounds("h_slider"), key="h_slider", help="Kaufen nur den teuren Preis.")
    st.markdown("**Preis und Schleife**")
    preis = st.select_slider("Teurer Preis f (billig = 1)", options=C.PREISE, format_func=de, key="preis_slider")
    start = st.select_slider("Start-Schutzniveau y", options=C.STARTS, format_func=lambda v: "bestes festes y" if v == C.BESTES else str(v), key="start_slider",
                             help="Mit diesem y laufen die Abfahrten des Anlaufs. Das beste y zu kennen, ist Wissen, das kein Verkäufer hat.")
    anlauf = st.slider("Anlauf (Abfahrten)", *bounds("anlauf_slider"), key="anlauf_slider", help="So viele Abfahrten laufen mit dem Start-y, bevor y neu bestimmt wird.")
    fassung = st.radio("Naive Rechnung", C.FASSUNGEN, format_func=C.FASSUNG_TEXT.get, key="fassung_radio", help="Wie die naive Regel aus den teuren Verkäufen schätzt.")
    st.markdown("**Ankunft und Lauf**")
    zeit = st.selectbox("Ankunft der nur teuer kaufenden Kunden", C.ZEITEN, format_func=C.ZEIT_TEXT.get, key="zeit_select",
                        help="d: Ankunftsdichte 1 + d·(2t − 1) über die Buchungszeit t von 0 bis 1. „Erst nach allen anderen“: L und F in der ersten Hälfte, H in der zweiten.")
    abfahrten = st.slider("Abfahrten", C.ABFAHRTEN_MIN, C.ABFAHRTEN_MAX, step=C.ABFAHRTEN_SCHRITT, key="abfahrten_slider")
    seed = st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neue Anfragefolgen", width="stretch", on_click=randomize_seed)

sync_query_params({
    "l_slider": int(billig), "f_slider": int(flexibel), "h_slider": int(teuer), "preis_slider": preis, "start_slider": start, "anlauf_slider": int(anlauf),
    "fassung_radio": fassung, "zeit_select": zeit, "abfahrten_slider": int(abfahrten), "seed_input": int(seed),
})

s = Settings(int(billig), int(flexibel), int(teuer), float(preis), start, int(anlauf), fassung, zeit, int(abfahrten), int(seed))
tafel = _tafel(s.l, s.f, s.h, s.preis, s.zeit)
anteil = tafel.anteil()
y0 = ev.start_y(s, tafel)
sp = ev.spirale(tafel, s.fassung, y0)

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
lauf = _hauptlauf(s)
st.caption(f"Es rechnet die naive Regel (**{C.FASSUNG_TEXT[s.fassung]}**): {C.CAPACITY} Slots, L/F/H = {s.l}/{s.f}/{s.h}, Preise 1 und {de(s.preis)}, Start y = {y0}, "
           f"Anlauf {s.anlauf}, {s.abfahrten} Abfahrten, {C.LAEUFE} Läufe.")
m1, m2, m3, m4 = st.columns(4)
m1.metric("y der letzten Abfahrt (Mittel)", de(lauf.y_ende), delta=f"bestes festes y: {tafel.y_best}", delta_color="off")
m2.metric("Erlös am Ende", f"{de(lauf.anteil_ende)} %", delta=f"% des besten, letzte {ev.LETZTE} Abfahrten", delta_color="off")
m3.metric("Erlös aller Abfahrten", f"{de(lauf.anteil_alle)} %", delta="% des besten festen y", delta_color="off")
m4.metric("ohne Schutz (y = 0)", f"{de(anteil[0])} %", delta="% des besten, ohne Lernen", delta_color="off")
st.plotly_chart(build_verlauf(lauf, tafel.y_best, s.anlauf), width="stretch", key="verlauf_chart")
st.caption("Oben das Schutzniveau über alle Läufe, unten die Verkäufe des ersten Laufs. Rote Kreuze: ausgebucht.")
if s.anlauf >= s.abfahrten:
    st.info(f"Der Anlauf ({s.anlauf}) ist nicht kürzer als der Lauf ({s.abfahrten} Abfahrten): in diesem Lauf wird kein neu bestimmtes y benutzt.")
kind, text = ev.verdict_ergebnis(s.abfahrten, lauf.y_ende, tafel.y_best, lauf.anteil_ende)
getattr(st, kind)(text)
_ub = _schranke(s.l, s.f, s.h, s.preis, s.zeit)
_best = float(tafel.erloes[tafel.y_best])
if _ub > 0:
    st.caption(f"Einordnung: Wer in jeder kleinen Zeitspanne neu entscheiden dürfte, was offen ist, und Raten, Restplatz und Zeit kennt, käme im Erwartungswert auf {de(_ub, 2)}; "
               f"das beste feste y auf {de(_best, 2)} ({de(100 * _best / _ub)} % davon). Alle anderen Prozentzahlen der Seite beziehen sich auf das beste feste y.")

st.markdown("---")

# --- Experiment 1 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Die Spirale ohne Zufall")
st.markdown("Wäre die Verteilung der teuren Verkäufe unter dem benutzten y **genau** bekannt, stünde das nächste y fest. Diese **Abbildung** y → nächstes y ist exakt berechnet; "
            "ein **Fixpunkt** ist ein y, das sich selbst wieder ergibt.")
st.plotly_chart(build_abbildung(sp, tafel.y_best, y0), width="stretch", key="abbildung_chart")
kind, text = ev.verdict_spirale(y0, sp.ende, tafel.y_best, sp.anteil_ende, sp.endpunkte, sp.fest)
getattr(st, kind)(text)
_zeilen = []
for _f in C.FASSUNGEN:
    _s = ev.spirale(tafel, _f, y0)
    _weg = _s.pfad if len(_s.pfad) <= 8 else _s.pfad[:7] + ["…", _s.pfad[-1]]
    _zeilen.append({"naive Rechnung": C.FASSUNG_TEXT[_f], "Fixpunkte": ev.bereiche(_s.fixpunkte), f"Weg vom Start {y0}": " → ".join(str(v) for v in _weg),
                    "Ende": _s.ende, "Erlös am Ende": f"{de(_s.anteil_ende)} %"})
_tabelle(_zeilen)
st.markdown(
    """
**Warum die Folge nicht pendelt (eigene Herleitung):** Mit mehr Schutz schließt billig früher; bei denselben Anfragen werden dann nie weniger teure Slots verkauft. Also wächst P(teure Verkäufe ≥ v) mit y,
die Abbildung ist beim empirischen Quantil und beim Poisson-Mittel **monoton**, und die Folge läuft von jedem Start monoton in einen Fixpunkt. Für den Normalfit ist das nicht bewiesen.
"""
)
st.markdown(f"**{N_AUFGABEN} Zufallsaufgaben** (ohne Stichprobenfehler, Start beim besten y, eingefroren):")
_tabelle([
    {"naive Rechnung": C.FASSUNG_TEXT[k], "endet darunter": ABB[k]["darunter"], "beim besten": ABB[k]["gleich"], "darüber": ABB[k]["darueber"],
     "Verlust: Median": f"{de(ABB[k]['verlust']['median'], 2)} %", "Mittel": f"{de(ABB[k]['verlust']['mittel'], 2)} %", "größter": f"{de(ABB[k]['verlust']['max'])} %"}
    for k in C.FASSUNGEN
])

st.markdown("---")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Anlauf und Rechenregel")
st.markdown(
    "Wie lange läuft die Reederei mit dem Start-y, bevor sie zum ersten Mal neu bestimmt, und wie schätzt sie aus den Verkäufen? Gemessen werden die zehn Abfahrten, "
    "die **100 Abfahrten nach Ende des Anlaufs** enden, bei jedem Anlauf also gleich lange nach der ersten Neubestimmung."
)
with st.spinner("Anlauf-Vergleich rechnen (einige Sekunden) ..."):
    av = _anlauf(replace(s, abfahrten=C.DEFAULT_ABFAHRTEN))
_naiv = s.naiv
_w, _andere = av["anlaeufe"]
kind, text = ev.verdict_anlauf(av["anlaeufe"], (av["werte"][(_naiv, _w)]["anteil"], av["werte"][(_naiv, _andere)]["anteil"]), s.fassung)
getattr(st, kind)(text)
_tabelle([
    {"naive Rechnung": NAMEN[n], **{f"Anlauf {a}": _paar(av["werte"][(n, a)]) for a in av["anlaeufe"]}}
    for n in av["namen"]
])
st.markdown(f"**Basisfall** (L/F/H = 40/15/10, f = 2,5, Start beim besten y = {BASIS['y_best']}; Stand nach 400 Abfahrten, 200 Läufe, eingefroren):")
_tabelle([
    {"Regel": NAMEN[n], **{f"Anlauf {a}": _paar(D["anlauf"][n][str(a)]) for a in T.ANLAEUFE_BASIS}}
    for n in T.LANG_REGELN
])
st.markdown(f"**{N_AUFGABEN} Zufallsaufgaben, Start beim besten y** (Verlust in % gegen das beste feste y, Abfahrten 151 bis 200, eingefroren):")
_tabelle([
    {"Regel": NAMEN[n], "Anlauf 1: Median": de(RASTER_OHNE[n]["median"], 2), "Anlauf 1: Mittel": de(RASTER_OHNE[n]["mittel"], 2), "Anlauf 1: größter": de(RASTER_OHNE[n]["max"]),
     "Anlauf 10: Median": de(RASTER["best"][n]["median"], 2), "Anlauf 10: Mittel": de(RASTER["best"][n]["mittel"], 2), "Anlauf 10: größter": de(RASTER["best"][n]["max"])}
    for n in T.R.NAIVE
])

st.markdown("---")

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Wovon es abhängt")
st.markdown(
    "Die Fläche zeigt den Verlust am Ende der Abbildung ohne Stichprobenfehler (empirisches Quantil, vom besten y aus) über die nur billig kaufenden Kunden **L** und den Anteil der "
    "flexiblen an F + H = 25. Eingefroren für f = 2,5."
)
_fl = D["flaeche"]
_punkt = (s.l, s.f / 25) if s.preis == 2.5 and s.f + s.h == 25 and s.zeit == "0" else None
st.plotly_chart(build_flaeche(_fl, _punkt), width="stretch", key="flaeche_chart")
st.caption("Ein Quadrat markiert Ihre Einstellung, wenn sie im Raster liegt (f = 2,5, F + H = 25, gleichmäßige Ankunft). Der Satz darunter rechnet immer mit Ihren Einstellungen.")
kind, text = ev.verdict_wovon(s.f, y0, sp.ende, tafel.y_best, sp.anteil_ende, sp.endpunkte, sp.fest)
getattr(st, kind)(text)
st.markdown("**Gelernt** (f = 2,5, 10 Abfahrten Anlauf, Start beim besten y, 200 Läufe, Erlös der Abfahrten 251 bis 300; eingefroren):")
for _kopf, _schluessel, _spalte, _titel in (("Weniger oder mehr nur billig kaufende Kunden (F = 15, H = 10)", "L", "L", "L"),
                                            ("Mehr flexible Kunden (L = 40, F + H = 25)", "F", "F", "F")):
    st.markdown(f"*{_kopf}:*")
    _tabelle([
        {_titel: int(z[_spalte]), "bestes y": z["y_best"], "ohne Zufall: Ende": z["ende"], "ohne Zufall: Erlös": f"{de(z['anteil_ende'])} %",
         "naiv gelernt": _paar(z["naiv"]), "EM": _paar(z["em"]), "Wahlmodell": _paar(z["wahl"]), "ohne Schutz": f"{de(z['ohne_schutz'])} %"}
        for z in D["treiber"][_schluessel]
    ])

st.markdown("---")

# --- Experiment 4 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Die Gegenmittel")
st.markdown(
    "Drei Wege: **Entzensieren** (ausgebuchte Abfahrten richtig lesen), **direktes Nachführen** (ohne Verteilung), und ein **Wahlmodell**, das aus Zeitstempeln schätzt, wie viele Kunden "
    "welcher Art kommen. Gerechnet wird in den Abfahrten 151 bis 200 mit Ihren Einstellungen, von **drei Starts**."
)
regel = st.selectbox("Rechenregel", ev.GEGENMITTEL, index=ev.GEGENMITTEL.index("wahl"), format_func=_kurz, key="regel_wahl")
with st.spinner("Regel und naive Rechnung von drei Starts rechnen (je nach Regel etwa 2 bis 10 Sekunden) ..."):
    gm = _gegenmittel(replace(s, abfahrten=C.ABFAHRTEN_FENSTER, start=C.BESTES), regel)
_gegner = gm["gegner"]
_tabelle([
    {"Start": START_NAMEN[st_], _kurz(regel): _paar(gm["werte"][(regel, st_)]), NAMEN[_gegner]: _paar(gm["werte"][(_gegner, st_)])}
    for st_ in T.R.STARTS
])
for st_ in T.R.STARTS:
    kind, text = ev.verdict_gegenmittel(ev.WAHL_KURZ if regel == "wahl" else NAMEN[regel], gm["werte"][(regel, st_)]["anteil"], "naive Regel", gm["werte"][(_gegner, st_)]["anteil"], st_)
    getattr(st, kind)(text)
if regel == "wahl":
    st.markdown(ev.WAHL_WEISS_MEHR)
st.caption(
    f"Erlös in % des besten festen y, in Klammern das mittlere y der Abfahrt 200. Der Gegner ist die {NAMEN[_gegner]}"
    + (", weil das Entzensieren mit einer Normalverteilung rechnet." if regel == "em" else ", die Fassung aus der Seitenleiste.")
    + " Der Startregler links wirkt hier nicht: gezeigt werden immer alle drei Starts."
)

with st.expander("Was die Regeln tun (mit Vor- und Nachteil)"):
    st.markdown(
        r"""
| Regel | Was sie tut | Voraussetzung | Nachteil |
|---|---|---|---|
| naiv (empirisches Quantil, Poisson-Mittel, Normalfit) | teure Verkäufe gelten als Nachfrage, dann Littlewood | Nachfrage je Preis hängt nicht von der Steuerung ab | mit flexiblen Kunden falsch |
| Entzensieren (EM) | ausgebuchte Abfahrten zählen als „mindestens so viel“ (zensierte Normalverteilung), dann Normalformel | wie naiv, dazu Normalform | behebt nur das Abschneiden, nicht das Verhaltensmodell |
| Nachführen | y nach jeder Abfahrt hoch (teure Verkäufe erreichten y) oder herunter, Schritt A · k^(−0,6) | stationäre Nachfrage | steuert nicht gezielt das beste y an (siehe unten); Schrittweite wählen |
| Wahlmodell | aus Zeitstempeln die Raten von L, F, H, dann das im Modell beste y | **konstante Ankunftsraten**, Zeitstempel, vollständiges Ausweichen der Flexiblen | braucht Zeit mit offener und mit geschlossener billiger Klasse; bei falscher Zeitannahme falsche Raten, die Entscheidung kann deutlich schlechter werden |
| bestes festes y | das y mit dem höchsten erwarteten Erlös | Kenntnis der Wahrheit | nur als Vergleich |

**Wohin das Nachführen strebt (eigene Herleitung):** Es steigt, wo P(teure Verkäufe unter y ≥ y) > 1/f ist, und fällt sonst. Genau dort, wo es steigt, liegt die Abbildung aus Experiment 1 bei oder über y,
also auch auf ihren **Fixpunkten**. Anders als die naive Regel bleibt es deshalb nicht auf dem ersten Fixpunkt stehen. Ist der Bereich, in dem es steigt, lückenlos (so im Basisfall und in 120 Zufallsaufgaben, nicht allgemein bewiesen),
strebt es zum Übergang am oberen Ende (im Basisfall zwischen 17 und 18, bei den Startwerten 0, 21 und 50). Das beste y (dort 21) erreicht es so nicht: Auch seine Beobachtung hängt vom eigenen y ab. Mit sehr kleinem Schritt nähert es sich nur langsam, besonders von oben.

**Probierregel des Wahlmodells:** Aus nur offener Zeit sind L und F nicht zu trennen, aus nur geschlossener Zeit L nicht zu sehen. Solange über alle Abfahrten zusammen weniger als fünf Buchungszeiten mit offener billiger Klasse vorliegen,
schützt die Regel je Neubestimmung einen Slot weniger; sonst, solange weniger als fünf mit geschlossener vorliegen, einen mehr. „Ohne Probieren“ nimmt statt dessen F = 0 an, bis beide Phasen vorliegen.
"""
    )

st.markdown(f"**{N_AUFGABEN} Zufallsaufgaben** (Verlust in % gegen das beste feste y, 10 Abfahrten Anlauf, Abfahrten 151 bis 200, 60 Läufe; Median und größter Wert je Start, eingefroren):")
_regeln = T.RASTER_REGELN
_SPALTE = {"null": "Start 0", "best": "bestes y", "C": "Start C"}
_tabelle([
    {"Regel": _kurz(n), **{f"{_SPALTE[k]}: {kurz}": de(RASTER[k][n][stat], 2) for k in T.R.STARTS for kurz, stat in (("Median", "median"), ("größter", "max"))}}
    for n in _regeln
])
st.caption("Start 0 = ohne Schutz, bestes y = Start beim besten festen y, Start C = billige Klasse zu Beginn ganz geschlossen.")
st.markdown(
    f"Der größte Verlust des Nachführens hängt an der Schrittweite: Mit der in der Abstimmung praktisch gleich guten Schrittweite C/10 ist er vom besten y und von Start C aus "
    f"{de(RASTER['best']['nach_c10']['max'])} und {de(RASTER['C']['nach_c10']['max'])} % statt {de(RASTER['best'][ev.NACH_ABGESTIMMT]['max'])} und {de(RASTER['C'][ev.NACH_ABGESTIMMT]['max'])} % "
    f"(vom Start 0 {de(RASTER['null']['nach_c10']['max'])} % statt {de(RASTER['null'][ev.NACH_ABGESTIMMT]['max'])} %)."
)
st.markdown("Dieselben Aufgaben, **Mittel und 95-%-Quantil:**")
_tabelle([
    {"Regel": _kurz(n), **{f"{_SPALTE[k]}: {kurz}": de(RASTER[k][n][stat], 2) for k in T.R.STARTS for kurz, stat in (("Mittel", "mittel"), ("95 %", "q95"))}}
    for n in _regeln
])
st.markdown(f"**Basisfall** (Start 0, beim besten y oder bei {C.CAPACITY}; Stand nach 400 Abfahrten, 200 Läufe, eingefroren):")
_tabelle([
    {"Regel": _kurz(n), **{START_NAMEN[k]: _paar(STARTS[n][k]) for k in T.R.STARTS}}
    for n in STARTS
])
st.markdown(
    f"**Abstimmung auf {T.R.N_ABSTIMMEN} getrennten Aufgaben** (vorab festgelegt: kleinster mittlerer Verlust über die drei Starts; Verlust in %). "
    "Schrittweite des Nachführens und Probierregel des Wahlmodells:"
)
_ABSTIMM_NAMEN = {"wahl_probe05": "Wahlmodell, Probieren bis 0,5 Buchungszeiten je Phase", "wahl_probe2": "Wahlmodell, bis 2", "wahl_probe5": "Wahlmodell, bis 5",
                  "wahl_offen": "Wahlmodell, bis 2, billig nie ganz zu", "wahl_f0": "Wahlmodell ohne Probieren (F = 0)"}
_tabelle([
    {"Einstellung": _ABSTIMM_NAMEN.get(n, NAMEN.get(n, n)) + (" (gewählt)" if n in (ev.NACH_ABGESTIMMT, T.R.WAHL_GEWAEHLT) else ""),
     "Start ohne Schutz": de(v["null"], 2), "Start bestes y": de(v["best"], 2), "Start C": de(v["C"], 2), "Mittel": de(v["alle"], 2), "größter": de(v["max"], 1)}
    for n, v in ABSTIMMEN.items()
])

_z1, _zd = ZEITEN_FEST["1"], ZEITEN_FEST["danach"]
st.markdown(
    f"""
**Benannte Falle: „Das Wahlmodell nehmen, ohne die Zeitannahme zu prüfen.“** Auf den {N_AUFGABEN} Aufgaben mit erfüllter Annahme liegt es (mit Probierregel) weit vorn (Tabellen oben). Kommen im Basisfall die nur teuer kaufenden
Kunden **spät** (Dichte 2t, d = 1), erreicht es vom besten Start aus nur {de(_z1['wahl']['best']['anteil'])} % (y am Ende {de(_z1['wahl']['best']['y'])} statt {_z1['y_best']}), die naive Regel {de(_z1['naiv_emp']['best']['anteil'])} %;
von {C.CAPACITY} aus {de(_z1['wahl']['C']['anteil'])} gegen {de(_z1['naiv_emp']['C']['anteil'])} %. Es sieht früh wenige und spät viele teure Käufe und hält den Zuwachs nach dem Schließen für Kunden, die ausweichen.
Vom Start 0 aus bleibt es dagegen vorn ({de(_z1['wahl']['null']['anteil'])} gegen {de(_z1['naiv_emp']['null']['anteil'])} %; Experiment 5). Auf {T.R.N_ZEIT} Zufallsaufgaben mit d = 1 (Start beim besten y) war es um mehr als 0,2 Punkte
in {D['zeit_raster_1']['wahl_schlechter']} schlechter und in {D['zeit_raster_1']['wahl_besser']} besser als die naive Regel (Verlust im Median {de(D['zeit_raster_1']['wahl']['median'], 2)} gegen {de(D['zeit_raster_1']['naiv_emp']['median'], 2)}, größter {de(D['zeit_raster_1']['wahl']['max'])} gegen {de(D['zeit_raster_1']['naiv_emp']['max'])} Punkte).
Wie stark eine Verletzung schadet, hängt an der Aufgabe: Kommen sie
**erst nach allen anderen**, liegt es im Basisfall bei {de(_zd['wahl']['best']['anteil'])} % (naiv {de(_zd['naiv_emp']['best']['anteil'])} %, Start beim besten y). Die geschätzten Raten sind dabei grob falsch (H wird nahe 0 geschätzt, L mehr als doppelt so hoch wie wahr); dass y trotzdem nahe am
besten liegt, ist eine Eigenschaft dieser Aufgabe. Auf {T.R.N_ZEIT} Zufallsaufgaben (Start beim besten y) verlor es bei diesem Profil im größten Fall {de(D['zeit_raster_danach']['wahl']['max'])} % (Median {de(D['zeit_raster_danach']['wahl']['median'], 2)}).
"""
)

st.markdown("---")

# --- Experiment 5 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Wenn die Zeitannahme fällt")
st.markdown(
    f"Das Wahlmodell setzt voraus, dass alle Kundenarten über die Buchungszeit **gleichmäßig** ankommen. Eingestellt ist: nur teuer kaufende Kunden **{C.ZEIT_TEXT[s.zeit]}** (Seitenleiste"
    + ("; bei H = 0 gibt es keine solchen Kunden" if s.h == 0 else "") + "). "
    "Gerechnet mit Ihrem Start und Anlauf, Abfahrten 151 bis 200."
)
with st.spinner("Wahlmodell und naive Rechnung rechnen (einige Sekunden) ..."):
    zl = _zeit(replace(s, abfahrten=C.ABFAHRTEN_FENSTER))
z1, z2 = st.columns(2)
z1.metric("Wahlmodell", f"{de(zl['wahl']['anteil'])} %", delta=f"y am Ende {de(zl['wahl']['y'])}", delta_color="off")
z2.metric(NAMEN[s.naiv], f"{de(zl[s.naiv]['anteil'])} %", delta=f"y am Ende {de(zl[s.naiv]['y'])}", delta_color="off")
st.plotly_chart(build_zeit(zl, {"wahl": "Wahlmodell", s.naiv: NAMEN[s.naiv]}, {"wahl": C.COLOR_WAHL, s.naiv: C.COLOR_NAIV}, tafel.y_best), width="stretch", key="zeit_chart")
kind, text = ev.verdict_zeit(s.zeit, s.h, zl["wahl"]["anteil"], zl[s.naiv]["anteil"])
getattr(st, kind)(text)
st.markdown(ev.WAHL_WEISS_MEHR)
st.markdown("**Basisfall** (10 Abfahrten Anlauf, Abfahrten 151 bis 200, 200 Läufe, naive Regel mit empirischem Quantil, eingefroren; Erlös in % des besten festen y des jeweiligen Zeitprofils):")
_tabelle([
    {"nur teuer kaufende Kunden": C.ZEIT_TEXT[k], "bestes y": ZEITEN_FEST[k]["y_best"],
     **{f"{name}, Start {kurz}": de(ZEITEN_FEST[k][regel_][start_]["anteil"]) for regel_, name in (("naiv_emp", "naiv"), ("wahl", "Wahlmodell"))
        for start_, kurz in (("null", "0"), ("best", "bestes y"), ("C", "C"))}}
    for k in T.ZEITEN
])
st.markdown(f"**{T.R.N_ZEIT} Zufallsaufgaben** (Start beim besten y, 10 Abfahrten Anlauf; Verlust in % gegen das beste feste y, eingefroren):")
_tabelle([
    {"Ankunft": name, "naiv: Median": de(D[k]["naiv_emp"]["median"], 2), "naiv: größter": de(D[k]["naiv_emp"]["max"]), "Wahlmodell: Median": de(D[k]["wahl"]["median"], 2),
     "Wahlmodell: größter": de(D[k]["wahl"]["max"]), "Wahlmodell um > 0,2 Punkte besser": D[k]["wahl_besser"], "um > 0,2 Punkte schlechter": D[k]["wahl_schlechter"]}
    for k, name in (("zeit_raster_05", "später (d = 0,5)"), ("zeit_raster_1", "spät (d = 1)"), ("zeit_raster_danach", "erst nach allen anderen"))
])

st.markdown("---")

# --- Grenzen ------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| genau zwei Preise | mehr Klassen sind hier nicht gemessen | `schutzniveau-demo` (Klassen) |
| wer flexibel ist, weicht immer aus (vollständiges Buy-down) | teilweises Ausweichen je Kunde ist nicht gemessen | hier nicht behandelt |
| Nachfrage über die Abfahrten stabil, kein Trend, keine Saison, kein gleitendes Fenster | nicht gemessen | hier nicht behandelt |
| Kunden warten nicht und buchen nicht um | nicht gemessen | hier nicht behandelt |
| keine Konkurrenz, Preise fest | nicht modelliert | hier nicht behandelt |
| das Kaufverhalten ist unbekannt und wird nicht mitgeschätzt (naive Regel) | der Befund dieser Seite | Steuerung bei **bekanntem** Kaufverhalten: `grenzerloes-demo` (dort kein Lernen) |
"""
)
st.markdown(
    "Dieselbe Schleife mit **unabhängigen** Klassen steht in `buchungsdaten-entzensieren-demo`: Dort ist der Fehler allein das Abschneiden der Verkäufe, hier kommt das Verhaltensmodell dazu. Dort startet die Schleife von einem frei "
    "gewählten y ohne Anlauf, hier beim besten y mit zehn Abfahrten Anlauf (einstellbar); Zahlen beider Demos sind deshalb nicht direkt vergleichbar. Ohne flexible Kunden und mit „billig bucht zuerst“ "
    "(Zeitprofil „erst nach allen anderen“, F = 0) hat das Modell dieselbe Bauart wie dort."
)

_pl = D["probieren_laenger"]
_LAENGER = "mittlerer Verlust " + ", ".join(f"bis {k}: {de(v['mittel'], 3)} %" for k, v in _pl.items())
with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        f"""
**Annahmen:** eine Abfahrt, {C.CAPACITY} Slots (die eingefrorenen Zufallsaufgaben nutzen 30 oder 50), zwei Preise, drei Kundenarten mit Poisson-Zahlen, flexible Kunden weichen vollständig aus, keine Stornos.

**Grenzen:** Alle Zahlen sind simuliert (der erwartete Erlös je y exakt, der Lernweg zufällig) und gelten für die genannten Zellen. Die Zufallsaufgaben sind selbst gezogen, keine Stichprobe echter Strecken.
Das Nachführen ist im Kern die Regel von van Ryzin und McGill, deren Verhalten bei abhängiger Nachfrage Cooper u. a. in Abschnitt 5.3 untersuchen, hier mit drei Abweichungen: Gleichstand zählt als erreicht, gerundet wird per Los, begrenzt auf 0 bis C. Deren Modell ist ein anderes: Dort schließt der billige Tarif, sobald insgesamt C − y Plätze verkauft sind, hier zählen nur die billigen Verkäufe. Das EM rechnet mit einer Normalverteilung und wenigen Schritten je Abfahrt. Das Wahlmodell kennt die richtige Modellstruktur
(drei Kundenarten, vollständiges Ausweichen); seine Fehlschätzung bei falscher Struktur ist nur für das Zeitprofil gemessen.

**Bekannte Probleme und Unsicherheiten:** Die Probierregel des Wahlmodells wurde auf getrennten Aufgaben aus wenigen Kandidaten gewählt; die gewählte liegt am Rand der Reihe. Eine Nachmessung mit längerem Probieren auf denselben Abstimm-Aufgaben
ergab noch etwas kleinere Verluste ({_LAENGER}); der Randwert schönt den Vorsprung also nicht. Nur an erfundenen Beispielen
geprüft; keine echten Buchungsdaten.
"""
    )

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/spiral-down-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Kapazität einer Abfahrt, ein billiger und ein teurer Preis und die zufälligen Anfragen dreier Kundenarten. Gesucht ist das Schutzniveau mit dem höchsten erwarteten Erlös; untersucht wird, wohin eine Neubestimmung aus den eigenen Verkäufen stattdessen läuft.

| Symbol | Bedeutung |
|---|---|
| $C$ | Zahl der Slots einer Abfahrt |
| $f$ | teurer Preis; der billige Preis ist eins |
| $y$, $y^{*}$ | Schutzniveau (für den teuren Preis freigehaltene Slots) und das beste feste Schutzniveau |
| $N_L$, $N_F$, $N_H$ | Anfragen je Abfahrt der nur billig kaufenden, der flexiblen und der nur teuer kaufenden Kunden |
| $B_y$, $S_y$ | billige und teure Verkäufe bei Schutzniveau $y$ |
| $E(y)$ | erwarteter Erlös je Abfahrt bei Schutzniveau $y$; $\mathbb{E}$ mit Doppelstrich ist der Erwartungswert |
| $F(y)$ | nächstes Schutzniveau der naiven Rechnung; nicht zu verwechseln mit $F$ ohne Argument, der Rate der flexiblen Kunden |
| $\theta_k$, $\gamma_k$, $A$ | stetiger Wert des Nachführens, Schrittweite bei Abfahrt $k$ und Schrittkonstante |
| $L$, $F$, $H$ | Raten der drei Kundenarten: erwartete Anfragen je Abfahrt; mit Dach geschätzt |
| $T_o$, $T_c$ | Zeit mit offener billiger Klasse und Zeit danach, solange Platz war |
| $b$, $s_o$, $s_c$ | billige Verkäufe sowie teure Verkäufe bei offener und bei geschlossener billiger Klasse |
| $\mu$, $\sigma$, $c$ | Mittel und Streuung der angenommenen Normalverteilung; teure Verkäufe einer ausgebuchten Abfahrt (kleines $c$, nicht die Kapazität $C$) |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/spiral-down-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(r"**Gegeben:** Kapazität $C$, Preise $1$ und $f>1$, Anfragen $N_L, N_F, N_H$ je Abfahrt (unabhängig Poisson), Reihenfolge nach Ankunftszeit in $[0,1]$. **Gewählt:** Schutzniveau $y\in\{0,\dots,C\}$.")
    st.markdown(r"**Verkauf:** Billig ist offen, solange weniger als $C-y$ billige Slots verkauft sind und ein Slot frei ist. Solange offen, kaufen L und F billig; sonst kauft F teuer; H kauft immer teuer, solange Platz ist. $B_y$ und $S_y$ sind die billigen und teuren Verkäufe.")
    st.latex(r"E(y)=\mathbb{E}\big[B_y+f\,S_y\big],\qquad y^{*}=\arg\max_y E(y)")
    st.markdown(r"**Naive Neubestimmung** (Littlewood mit Verkäufen statt Nachfrage), Abbildung ohne Stichprobenfehler:")
    st.latex(r"F(y)=\max\{v\le C:\;P(S_y\ge v)>1/f\}\qquad(\max\varnothing=0)")
    st.markdown(r"**Monotonie:** Pfadweise ist $S_y$ nicht fallend in $y$, also $F$ nicht fallend; die Folge $y_{k+1}=F(y_k)$ ist monoton und endet in einem Fixpunkt $y=F(y)$.")
    st.markdown(r"**Nachführen:** mit $y_k$ aus $\theta_k$ per Los gerundet")
    st.latex(r"\theta_{k+1}=\min\big(C,\max(0,\;\theta_k+\gamma_k(\mathbf{1}[S_{y_k}\ge y_k]-1/f))\big),\qquad\gamma_k=A\,k^{-0{,}6}")
    st.markdown(r"Die Drift ist positiv, wo $P(S_y\ge y)>1/f$, also genau dort, wo $F(y)\ge y$.")
    st.markdown(r"**Wahlmodell** (konstante Raten $L, F, H$ über die Buchungszeit): $T_o$ = Zeit mit offener billiger Klasse, $T_c$ = Zeit danach, solange Platz ist, jeweils über alle Abfahrten summiert; $b$ billige, $s_o$ und $s_c$ teure Verkäufe in diesen Phasen.")
    st.latex(r"\hat H=\frac{s_o}{T_o},\quad\widehat{L+F}=\frac{b}{T_o},\quad\widehat{F+H}=\frac{s_c}{T_c},\quad\hat F=\widehat{F+H}-\hat H\ \text{(auf }[0,\widehat{L+F}]\text{ begrenzt)}")
    st.markdown(r"Danach $y=\arg\max_y E_{\hat L,\hat F,\hat H}(y)$ (geschlossene Summenformel für gleichmäßige Ankünfte, gegen die Markovkette geprüft).")
    st.markdown(r"**EM:** $X\sim N(\mu,\sigma^2)$, zensiert bei $c$ heißt $X>c-0{,}5$. E-Schritt: $a=(c-0{,}5-\mu)/\sigma$, $\lambda=\varphi(a)/(1-\Phi(a))$, $\mathbb{E}[X\mid X>c-0{,}5]=\mu+\sigma\lambda$, $\operatorname{Var}=\sigma^2(1+a\lambda-\lambda^2)$; M-Schritt: Mittel und Streuung aus allen Werten.")
    st.markdown(
        """
**Literatur:** Cooper, Homem-de-Mello und Kleywegt, „Models of the spiral-down effect in revenue management“, Operations Research 54(5), 968–987, 2006 (gelesen: Einleitung und Teile der Abschnitte 2 und 5 der freien Autorenfassung) beschreiben den Effekt:
Wird die Nachfrage der teuren Klasse aus früheren Beobachtungen neu geschätzt, obwohl das Verhalten der Kunden von der Steuerung abhängt, können Schutzniveau, teure Verkäufe und Erlös fortlaufend sinken. Talluri und van Ryzin,
Management Science 50(1), 2004 (Arbeitsfassung gelesen): Steuerung unter allgemeinen Wahlmodellen. Littlewood 1972 und van Ryzin und McGill 2000 sind nach Cooper u. a. zitiert. Der Effekt ist bekannt; diese Seite stellt ihn mit eigenen Zahlen nach.
"""
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
