# Spiral-down – wenn das Schutzniveau seine eigene Nachfrage erzeugt

**[→ Demo live ausprobieren](https://sebastianhanisch-spiral-down-demo.streamlit.app/)**

Interaktive Konzept-Demo der Linie „Revenue Management und Preise“ im Portfolio von Sebastian Hanisch (Operations Research und Machine Learning). Eine Abfahrt hat
**C Slots** und **zwei Preise**; ein **Schutzniveau** y hält Slots für den teuren Preis frei. Ein Teil der Kunden ist **flexibel**: Er würde teuer zahlen, kauft aber billig,
solange billig offen ist. Wer y nach jeder Abfahrt mit Littlewood aus den eigenen **teuren Verkäufen** neu bestimmt, rechnet mit einer Größe, die vom eigenen y abhängt.
Alle Daten sind erfunden; ein Anwendungsbeispiel, keine Beratung.

Der Effekt ist in der Literatur bekannt (Spiral-down, siehe unten). Dieselbe Schleife mit unabhängiger Nachfrage, bei der nur das Abschneiden der Verkäufe stört, behandelt
`buchungsdaten-entzensieren-demo`; Littlewood bei bekannter Verteilung `schutzniveau-demo`.

## Kernfrage

Wie weit rutscht ein neu bestimmtes Schutzniveau unter das beste, wenn Kunden ausweichen, wovon hängt das ab, und was hilft unter welchen Annahmen?

## Befunde in Kürze (gemessen, mit Bedingungen)

* **Ohne Stichprobenfehler, empirisches Quantil** (Basisfall, bestes festes y = 21): Vom besten y aus endet die Schleife bei 17 (99,0 %). Fixpunkte sind alle y von 8 bis 17; vom Start 0 aus endet sie bei 8 (89,3 %).
  Wo sie landet, hängt am Start. Über 120 Zufallsaufgaben (empirisches Quantil, vom besten y) endet sie in 84 darunter, in 29 beim besten, in 7 darüber.
* **Gelernt, 120 Aufgaben** (Anlauf 10, Abfahrten 151 bis 200): naive Rechnung (empirisch) Verlust im Median 5,28 % vom Start 0, 0,74 % vom besten y, 0,26 % vom Start C (billig ganz zu);
  größter Verlust 46,6 / 35,4 / 35,4 %. Ohne Anlauf (Neubestimmung ab der ersten Abfahrt), Start beim besten y: Median 1,67 %.
* **Entzensieren (EM)** senkt den Median deutlich (0,36 / 0,31 / 0,14 % von den Starts 0 / bestes y / C), den **größten** Verlust nur wenig (vom besten y und von C aus 35,4 → 33,5 %; vom Start 0 46,6 → 39,5 %); vom Start 0 senkt es auch das 95-%-Quantil stark (32,9 → 10,1 %).
* **Nachführen** (Schritt C/5, auf getrennten Aufgaben gewählt): Median 0,21 % von jedem der drei Starts, größter Verlust 32 bis 38 %. Dieser größte Wert hängt an der Schrittweite: Mit der in der
  Abstimmung praktisch gleich guten C/10 ist er vom besten y und von C aus 17,1 %, vom Start 0 38,2 %. Das Nachführen steuert nicht gezielt das beste y an: In allen 120 Zufallsaufgaben ist der Bereich, in dem es steigt, lückenlos, und dann strebt es zum oberen Ende der Fixpunkte (120 Aufgaben: dieses Ende liegt in 21 beim besten, in 84 darunter, in 15 darüber).
* **Wahlmodell** aus Zeitstempeln, Annahme gleichmäßiger Ankünfte erfüllt, mit Probierregel: Median 0,02 bis 0,03 %, größter Verlust 0,25 bis 1,00 % (drei Starts, Anlauf 10); 0,38 % ohne Anlauf.
  **Ohne Probierregel** verlor es vom Start 0 bis zu 40,6 %.
* **Zeitannahme verletzt:** Kommen die nur teuer kaufenden Kunden spät (d = 1), erreicht das Wahlmodell im Basisfall vom Start beim besten y 91,0 % gegen 98,3 % der naiven Rechnung
  und von C aus 89,8 gegen 99,4 %; vom Start 0 bleibt es vorn (93,0 gegen 87,7 %). Auf 40 Aufgaben (Start beim besten y) war es um mehr als 0,2 Punkte in 24 schlechter und in 14 besser (Median 2,03 gegen 0,82 %, größter Verlust 18,4 gegen 35,4 %).

## Modell

* Eine Abfahrt, C Slots, Preise 1 (billig) und f (teuer). Anfragen je Abfahrt, unabhängig Poisson: **L** zahlt nur billig, **F** (flexibel) würde teuer zahlen, kauft
  aber billig, solange offen, **H** kauft nur teuer. Billig ist offen, solange weniger als C − y billige Slots verkauft sind und ein Slot frei ist.
* Ankünfte mit Zeitstempeln über die Buchungszeit [0, 1], in der Voreinstellung gleichmäßig. Zeitprofile: H mit Dichte 1 + d(2t − 1) in zehn Abschnitten (d von 0,25 bis 1),
  oder „erst nach allen anderen“ (L und F in der ersten, H in der zweiten Hälfte).
* **Naive Neubestimmung:** das größte y mit P(teure Verkäufe ≥ y) **>** 1/f, aus allen bisherigen Abfahrten; empirisches Quantil (Voreinstellung), Poisson-Mittel oder Normalfit.
  Der Normalfit ist die naive Fassung gleicher Form wie das Entzensieren.
* **Anlauf** w: die ersten w Abfahrten laufen mit dem Start-y, die erste Neubestimmung folgt nach Abfahrt w; die Daten des Anlaufs zählen mit. Voreinstellung w = 10, Start beim
  besten y. In `buchungsdaten-entzensieren-demo` läuft die Schleife ohne Anlauf von einem frei gewählten y; die Zahlen beider Demos sind nicht direkt vergleichbar.
* **Zähleinheit:** erwarteter Erlös je Abfahrt des benutzten y, **exakt** über eine Markovkette, in Prozent des **besten festen y**. „Verlust“ = 100 minus diese Zahl.
  Zufällig ist nur der Lernweg. Daneben als Einordnung eine obere Vergleichsgröße (freie Angebotswahl je kleiner Zeitspanne): im Basisfall 72,60 gegen 70,51 für das beste feste y.
* Basisfall: C = 50, f = 2,5, L/F/H = 40/15/10.

## Methodik

| Regel | Kurz |
|---|---|
| naiv (empirisch / Poisson-Mittel / Normalfit) | teure Verkäufe als Nachfrage, dann Littlewood |
| Entzensieren (EM) | zensierte Normalverteilung wie in `buchungsdaten-entzensieren-demo` (Kopie), Normalformel; mit weniger als zwei nicht ausgebuchten Abfahrten ein Slot mehr |
| Nachführen | θ ← θ + γ_k (1[teure Verkäufe ≥ y] − 1/f), ganze Slots per Los, γ_k = A · k^(−0,6), k = Nummer der Abfahrt, keine Schritte im Anlauf |
| Wahlmodell | aus Zeitstempeln Raten von L, F, H (konstante Raten angenommen), dann das im Modell beste y (geschlossene Summenformel, gegen die Kette geprüft) |
| bestes festes y | kennt die Wahrheit; nur Vergleich |

**Wahlmodell im Einzelnen:** Solange billig offen ist (Zeit T_o), sind die billigen Verkäufe L + F und die teuren H; danach, solange Platz ist (Zeit T_c), die teuren F + H.
Ohne beide Phasen ist F nicht bestimmbar. **Probierregel:** solange über alle Abfahrten weniger als 5 Buchungszeiten offen waren, ein Slot weniger Schutz; sonst, solange weniger
als 5 geschlossen waren, ein Slot mehr. Danach wird y in den ersten 20 Neubestimmungen jedes Mal, dann jede zehnte neu berechnet.

**Abstimmung auf 40 getrennten Aufgaben** (eigener Zufalls-Seed, Anlauf 10, Abfahrten 151 bis 200, vorab festgelegt: kleinster mittlerer Verlust über die Starts 0, bestes y
und C): Schrittweite aus C/30, C/10, C/5, C/2, C → **C/5** (C/10 praktisch gleichauf); Probierregel aus fünf Kandidaten → **bis 5 Buchungszeiten**. Verlust in %:

| Einstellung | Start 0 | bestes y | C | Mittel | größter |
|---|---|---|---|---|---|
| Nachführen, Schritt C/30 · k^(−0,6) | 11,10 | 0,40 | 7,25 | 6,25 | 33,2 |
| Nachführen, Schritt C/10 · k^(−0,6) | 2,65 | 1,13 | 1,31 | 1,70 | 14,9 |
| Nachführen, Schritt C/5 · k^(−0,6) (gewählt) | 1,79 | 1,66 | 1,62 | 1,69 | 12,2 |
| Nachführen, Schritt C/2 · k^(−0,6) | 1,81 | 1,81 | 1,81 | 1,81 | 12,0 |
| Nachführen, Schritt C · k^(−0,6) | 1,93 | 1,93 | 1,93 | 1,93 | 12,0 |
| Wahlmodell, Probieren bis 0,5 Buchungszeiten | 0,05 | 0,08 | 0,44 | 0,19 | 2,8 |
| Wahlmodell, bis 2 | 0,05 | 0,07 | 0,10 | 0,07 | 0,6 |
| Wahlmodell, bis 5 (gewählt) | 0,05 | 0,06 | 0,05 | 0,05 | 0,5 |
| Wahlmodell, bis 2, billig nie ganz zu | 0,10 | 0,10 | 0,10 | 0,10 | 0,7 |
| Wahlmodell ohne Probieren (F = 0) | 0,83 | 0,08 | 0,30 | 0,40 | 15,0 |

Die gewählte Probierregel liegt am Rand der Kandidatenreihe. Nachmessung mit längerem Probieren auf denselben 40 Abstimm-Aufgaben (Verlust in % über die drei Starts):

| Probieren bis (Buchungszeiten je Phase) | mittlerer Verlust | größter |
|---|---|---|
| 5 (gewählt) | 0,054 | 0,51 |
| 8 | 0,046 | 0,33 |
| 12 | 0,043 | 0,37 |
| 20 | 0,037 | 0,19 |
| 40 | 0,042 | 0,19 |

Längeres Probieren verlor noch etwas weniger; der Randwert schönt den Vorsprung des Wahlmodells also nicht. Gewählt bleibt die Einstellung aus der vorab festgelegten Reihe.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen sind eingefroren (`spd_tabellen.json`, Erzeuger `tools/spd_make_tables.py`, Prüfung mit `--check`) und in `tests/test_claims.py` gegen die Datei und gegen
Neurechnung einzelner Zellen geprüft.

### Ohne Stichprobenfehler (Basisfall, bestes festes y = 21)

| naive Rechnung | Fixpunkte | Weg vom besten y | Erlös am Ende | von 0 aus (Erlös) | von 50 aus |
|---|---|---|---|---|---|
| empirisches Quantil | 8 bis 17 | 21 → 18 → 17 | 99,03 % | 8 (89,32 %) | 17 |
| Poisson-Mittel | 11 bis 14 | 21 → 17 → 16 → 15 → 14 | 96,71 % | 11 (93,05 %) | 14 |
| Normalfit | 10 bis 13 | 21 → 18 → 16 → 15 → 14 → 13 | 95,61 % | 10 (91,71 %) | 13 |

Ohne Schutz: 87,15 %. Mehr Schutz verkauft bei denselben Anfragen nie weniger teure Slots; die Abbildung ist beim empirischen Quantil und beim Poisson-Mittel monoton und die
Folge läuft in einen Fixpunkt (eigene Herleitung). Das Nachführen steigt genau dort, wo die Abbildung nicht unter y liegt (eigene Herleitung): Es bleibt deshalb nicht auf dem ersten
Fixpunkt stehen. Ist der Bereich, in dem es steigt, lückenlos (so im Basisfall und in allen 120 Zufallsaufgaben unten, nicht allgemein bewiesen), strebt es zum oberen Ende
der Fixpunkte (im Basisfall zwischen 17 und 18 statt 21); dieses muss nicht das beste y sein.

120 Zufallsaufgaben (C 30 oder 50; f = 1/U(0,25; 0,7); F + H = U(0,3; 0,8) · C, davon flexibel U(0; 1); L = U(0,4; 1,2) · C), vom besten y aus:

| naive Rechnung | endet darunter | beim besten | darüber | Verlust: Median | Mittel | größter |
|---|---|---|---|---|---|---|
| empirisches Quantil | 84 | 29 | 7 | 0,19 | 1,56 | 39,0 |
| Poisson-Mittel | 109 | 4 | 7 | 2,74 | 4,56 | 40,0 |
| Normalfit | 107 | 5 | 8 | 2,16 | 3,90 | 39,0 |

Gar kein Schutz verlöre auf denselben Aufgaben im Median 7,16 %.

### Anlauf (Basisfall, Start beim besten y, Stand nach 400 Abfahrten, 200 Läufe; Erlös der letzten 10 Abfahrten)

| Regel | Anlauf 1 | Anlauf 10 | Anlauf 30 |
|---|---|---|---|
| naive Regel (empirisches Quantil) | 96,4 % (y 14,0) | 98,3 % (y 16,0) | 98,9 % (y 16,7) |
| naive Regel (Poisson-Mittel) | 96,0 % (y 13,4) | 97,2 % (y 14,5) | 97,6 % (y 14,9) |
| naive Regel (Normalfit) | 95,2 % (y 12,8) | 96,7 % (y 14,0) | 97,5 % (y 14,8) |
| Entzensieren (EM) | 98,9 % (y 16,8) | 98,9 % (y 16,9) | 99,0 % (y 17,0) |
| Wahlmodell aus Zeitstempeln | 100,0 % (y 21,1) | 100,0 % (y 21,1) | 100,0 % (y 21,1) |

### Startwert (Basisfall, Anlauf 10, nach 400 Abfahrten)

| Regel | Start 0 | Start bestes y (21) | Start 50 |
|---|---|---|---|
| naive Regel (empirisches Quantil) | 90,4 % (y 8,9) | 98,3 % (y 16,0) | 99,2 % (y 17,4) |
| naive Regel (Poisson-Mittel) | 92,5 % (y 10,6) | 97,2 % (y 14,5) | 98,4 % (y 16,0) |
| naive Regel (Normalfit) | 91,7 % (y 10,0) | 96,7 % (y 14,0) | 98,5 % (y 16,2) |
| Entzensieren (EM) | 98,9 % (y 16,7) | 98,9 % (y 16,9) | 99,5 % (y 18,0) |
| Wahlmodell aus Zeitstempeln | 100,0 % (y 21,0) | 100,0 % (y 21,1) | 100,0 % (y 21,0) |
| Nachführen, Schritt C/5 · k^(−0,6) (gewählt) | 99,3 % (y 17,7) | 99,3 % (y 17,7) | 99,3 % (y 17,7) |
| Nachführen, Schritt C/2 · k^(−0,6) | 99,2 % (y 17,7) | 99,2 % (y 17,6) | 99,2 % (y 17,7) |
| Nachführen, Schritt C/30 · k^(−0,6) | 97,9 % (y 15,3) | 99,5 % (y 18,0) | 95,0 % (y 35,8) |

### 120 Zufallsaufgaben (Abfahrten 151 bis 200, 60 Läufe; Verlust in %: Median / Mittel / 95 % / größter)

| Regel | Anlauf 10, Start 0 | Anlauf 10, Start bestes y | Anlauf 10, Start C | Anlauf 1, Start bestes y |
|---|---|---|---|---|
| naive Regel (empirisches Quantil) | 5,28 / 9,63 / 32,94 / 46,61 | 0,74 / 1,75 / 7,49 / 35,36 | 0,26 / 1,44 / 7,49 / 35,36 | 1,67 / 2,83 / 9,94 / 38,36 |
| naive Regel (Poisson-Mittel) | 4,28 / 8,46 / 28,08 / 41,06 | 2,27 / 2,88 / 8,56 / 36,13 | 0,93 / 2,03 / 8,56 / 36,13 | 2,87 / 3,76 / 11,33 / 38,86 |
| naive Regel (Normalfit) | 4,59 / 8,99 / 30,87 / 44,80 | 1,81 / 2,54 / 8,22 / 33,79 | 0,94 / 1,87 / 8,22 / 33,79 | 2,52 / 3,59 / 11,85 / 37,92 |
| Entzensieren (EM) | 0,36 / 1,81 / 10,09 / 39,52 | 0,31 / 1,40 / 6,99 / 33,46 | 0,14 / 1,20 / 6,99 / 33,46 | 0,33 / 1,58 / 8,35 / 36,60 |
| Wahlmodell aus Zeitstempeln | 0,03 / 0,04 / 0,09 / 0,25 | 0,03 / 0,04 / 0,13 / 0,44 | 0,02 / 0,05 / 0,15 / 1,00 | 0,03 / 0,04 / 0,13 / 0,38 |
| Wahlmodell ohne Probieren (F = 0) | 0,04 / 1,75 / 12,03 / 40,65 | 0,03 / 0,06 / 0,25 / 0,63 | 0,04 / 0,32 / 1,28 / 2,96 | 0,04 / 0,29 / 1,48 / 3,98 |
| Nachführen, Schritt C/30 · k^(−0,6) | 4,79 / 7,98 / 23,80 / 38,60 | 0,10 / 0,31 / 1,06 / 5,74 | 6,42 / 9,76 / 27,51 / 33,16 | 0,12 / 0,41 / 1,55 / 7,51 |
| Nachführen, Schritt C/10 · k^(−0,6) | 0,61 / 2,09 / 9,20 / 38,19 | 0,19 / 0,87 / 4,16 / 17,13 | 0,34 / 1,42 / 6,62 / 17,13 | 0,19 / 1,05 / 5,09 / 22,37 |
| Nachführen, Schritt C/5 · k^(−0,6) (gewählt) | 0,21 / 1,52 / 8,16 / 38,09 | 0,21 / 1,35 / 7,14 / 32,25 | 0,21 / 1,33 / 7,14 / 32,25 | 0,21 / 1,47 / 7,89 / 36,86 |
| Nachführen, Schritt C/2 · k^(−0,6) | 0,29 / 1,56 / 8,15 / 37,85 | 0,30 / 1,55 / 8,07 / 37,81 | 0,29 / 1,55 / 8,07 / 37,81 | 0,29 / 1,56 / 8,07 / 37,87 |

* **Anlauf** (Start beim besten y): naive Rechnung (empirisch) Median 1,67 % ohne und 0,74 % mit 10 Abfahrten Anlauf. Gepaart war sie ohne Anlauf im Mittel 1,08 Punkte schlechter, in 77 der 120
  Aufgaben um mehr als 0,5 Punkte, in keiner um mehr als 0,5 besser.
* **Gegen die naive Rechnung gepaart** (Start beim besten y, Anlauf 10; „besser“ = um mehr als 0,2 Punkte): Wahlmodell (mit Probierregel) besser auf 94, schlechter auf 0 Aufgaben; EM 90 und 3; Nachführen C/5 80 und 8;
  Nachführen C/2 69 und 15.
* **Nachführen hängt an Schritt und Start:** C/30 ist vom besten y aus gut (Median 0,10 %, größter 5,7 %) und von 0 (4,79 %) und von C (6,42 %) schlecht; der kleine Schritt kommt nur langsam vom Start weg. C/5 ist in der
  Abstimmung über alle drei Starts gewählt. Vom Start C liegt C/5 mit 0,21 % nahe bei der naiven Rechnung (0,26 %), vom Start 0 weit davor (5,28 %). Der größte Verlust hängt am knappen Stichentscheid C/5 gegen C/10
  (1,690 gegen 1,699 in der Abstimmung): Auf den 120 Aufgaben hat C/10 vom besten y aus größten Verlust 17,1 statt 32,2 % und im Mittel 0,87 statt 1,35 %.
* **Die Probierregel entscheidet beim Wahlmodell:** Ohne Probieren (F = 0 annehmen, solange eine Phase fehlt) größter Verlust 40,6 % vom Start 0, 3,0 % vom Start C, 4,0 % ohne Anlauf.

### Wovon es abhängt (f = 2,5, Anlauf 10, Start beim besten y, 200 Läufe; Erlös der Abfahrten 251 bis 300)

Obere neun Zeilen: L läuft (F = 15, H = 10); untere sechs: F läuft (L = 40, F + H = 25).

| L bzw. F | bestes y | ohne Zufall: Ende | Erlös | naiv gelernt | EM | Wahlmodell | ohne Schutz |
|---|---|---|---|---|---|---|---|
| 10 | 50 | 11 | 80,0 % | 80,0 % (y 11,0) | 80,0 % (y 11,8) | 100,0 % (y 50,0) | 80,0 % |
| 15 | 50 | 11 | 87,7 % | 87,7 % (y 11,0) | 87,7 % (y 12,0) | 100,0 % (y 50,0) | 87,6 % |
| 20 | 50 | 11 | 94,4 % | 94,6 % (y 11,6) | 94,8 % (y 12,8) | 100,0 % (y 49,6) | 94,0 % |
| 25 | 22 | 12 | 97,6 % | 97,6 % (y 12,0) | 97,8 % (y 12,6) | 99,6 % (y 26,6) | 95,8 % |
| 30 | 21 | 14 | 98,1 % | 97,8 % (y 13,5) | 98,2 % (y 14,1) | 99,9 % (y 20,8) | 93,3 % |
| 35 | 21 | 16 | 98,9 % | 98,1 % (y 14,9) | 98,6 % (y 15,6) | 100,0 % (y 20,7) | 90,2 % |
| 40 | 21 | 17 | 99,0 % | 98,3 % (y 16,0) | 99,0 % (y 16,9) | 100,0 % (y 21,0) | 87,1 % |
| 50 | 22 | 19 | 99,5 % | 98,7 % (y 17,6) | 99,3 % (y 18,7) | 100,0 % (y 21,8) | 82,4 % |
| 60 | 22 | 20 | 99,6 % | 98,8 % (y 18,6) | 99,5 % (y 19,9) | 100,0 % (y 22,2) | 79,0 % |
| 0 | 26 | 26 | 100,0 % | 99,7 % (y 24,5) | 100,0 % (y 26,1) | 100,0 % (y 26,0) | 95,2 % |
| 5 | 24 | 23 | 99,9 % | 99,3 % (y 21,5) | 99,9 % (y 23,0) | 100,0 % (y 24,0) | 92,9 % |
| 10 | 22 | 20 | 99,6 % | 98,9 % (y 18,7) | 99,5 % (y 19,9) | 100,0 % (y 22,3) | 90,3 % |
| 15 | 21 | 17 | 99,0 % | 98,3 % (y 16,0) | 99,0 % (y 16,9) | 100,0 % (y 21,0) | 87,1 % |
| 20 | 21 | 14 | 98,1 % | 97,7 % (y 13,5) | 98,1 % (y 14,1) | 100,0 % (y 20,7) | 83,4 % |
| 25 | 24 | 11 | 96,4 % | 96,6 % (y 11,2) | 96,9 % (y 11,6) | 99,7 % (y 28,4) | 78,8 % |

Bei wenig nur billig kaufenden Kunden (L = 10 bis 20) wäre billig ganz zu am besten (y = 50); gerade dort verliert die naive Schleife viel (L = 10: 20 Punkte).
Ohne flexible Kunden kostet die Abbildung **vom besten y aus** wenig oder nichts (Zeile F = 0: sie bleibt beim besten y, die gelernte Schleife verlor dort noch 0,3 Punkte; im Raster unten endet sie oft daneben, verliert aber in keiner Zelle 0,5 Punkte). Von einem zu niedrigen Start kann sie auch dann
darunter hängen bleiben, weil ausgebuchte Abfahrten die teure Nachfrage abschneiden (`buchungsdaten-entzensieren-demo`): Im Raster L = 0, 10, 20, 30, 40, 50, 60, 80 mal H = 10, 15, 25, 40
(F = 0, f = 2,5, empirisches Quantil, ohne Stichprobenfehler) verliert sie vom Start 0 in 15 der 32 Zellen mindestens 0,5 Punkte, vom besten y in keiner. Bei L = 40, H = 25 endet sie vom Start 0
bei 20 statt 26 (97,4 %).

**Dünne billige Nachfrage und Nachführen** (L = 10, F = 15, H = 10, bestes y = 50, Start beim besten, nach 400 Abfahrten):

| Regel | Anlauf 1 | Anlauf 10 |
|---|---|---|
| naive Regel (empirisches Quantil) | 80,0 % (y 10,8) | 80,0 % (y 10,9) |
| Nachführen, Schritt C/30 · k^(−0,6) | 86,5 % (y 33,0) | 88,7 % (y 35,8) |
| Nachführen, Schritt C/10 · k^(−0,6) | 80,0 % (y 11,3) | 80,0 % (y 11,8) |
| Nachführen, Schritt C/5 · k^(−0,6) (gewählt) | 80,0 % (y 11,2) | 80,0 % (y 11,2) |
| Nachführen, Schritt C/2 · k^(−0,6) | 80,0 % (y 11,2) | 80,0 % (y 11,2) |
| Nachführen, Schritt C · k^(−0,6) | 80,0 % (y 11,2) | 80,0 % (y 11,3) |

Nur der sehr kleine Schritt C/30 steht nach 400 Abfahrten deutlich höher; er startet beim besten y und sinkt viel langsamer (nach 400 Abfahrten von 50 auf 35,8).

### Wenn die Zeitannahme fällt (Basisfall, Anlauf 10, Abfahrten 151 bis 200; Erlös in % des besten festen y des jeweiligen Profils)

| nur teuer kaufende Kunden | bestes y | naiv, Start 0 | naiv, bestes y | naiv, Start C | Wahlmodell, Start 0 | Wahlmodell, bestes y | Wahlmodell, Start C |
|---|---|---|---|---|---|---|---|
| gleichmäßig | 21 | 90,4 | 98,4 | 99,4 | 100,0 | 100,0 | 100,0 |
| d = 0,25 | 21 | 89,6 | 98,3 | 99,4 | 99,8 | 99,9 | 99,9 |
| d = 0,5 | 21 | 89,0 | 98,3 | 99,4 | 99,3 | 99,2 | 99,5 |
| d = 0,75 | 21 | 88,3 | 98,3 | 99,4 | 97,1 | 96,2 | 95,9 |
| d = 1 | 21 | 87,7 | 98,3 | 99,4 | 93,0 | 91,0 | 89,8 |
| erst nach allen anderen | 21 | 73,4 | 98,3 | 99,4 | 99,9 | 99,9 | 99,9 |

40 der Zufallsaufgaben (Start beim besten y; Verlust Median / Mittel / 95 % / größter):

| Ankunft | naiv | Wahlmodell | Wahlmodell um > 0,2 Punkte besser | um > 0,2 Punkte schlechter |
|---|---|---|---|---|
| d = 0,5 | 0,81 / 2,34 / 8,10 / 35,36 | 0,26 / 0,90 / 3,70 / 7,17 | 23 | 8 |
| d = 1 | 0,82 / 2,35 / 8,10 / 35,36 | 2,03 / 3,90 / 13,36 / 18,42 | 14 | 24 |
| erst nach allen anderen | 0,82 / 2,41 / 8,10 / 35,36 | 0,35 / 2,97 / 14,80 / 32,07 | 27 | 7 |

### Benannte Falle: das Wahlmodell nehmen, ohne die Zeitannahme zu prüfen

Auf Aufgaben mit erfüllter Annahme liegt das Wahlmodell (mit Probierregel) weit vorn. Kommen die nur teuer kaufenden Kunden **spät** (Dichte 2t, d = 1), erreicht es im Basisfall vom besten y aus nur 91,0 % (y = 45 nach 300
Abfahrten statt 21), die naive Rechnung 98,3 %; von 50 aus sind es 89,8 gegen 99,4 %. Es sieht früh wenige und spät viele teure Käufe und hält den Zuwachs nach dem Schließen für Kunden, die ausweichen. Vom Start 0
aus bleibt es dagegen vorn (93,0 gegen 87,7 %). Auf 40 Zufallsaufgaben mit d = 1 (Start beim besten y) war es in 24 schlechter und in 14 besser (je um mehr als 0,2 Punkte); sein größter Verlust blieb dort unter dem der naiven Rechnung (18,4 gegen 35,4 %).

Nicht jede Verletzung schadet gleich: Bei d = 0,5 lag das Wahlmodell auf den 40 Aufgaben (Start beim besten y) weiter vorn (23 besser, 8 schlechter). Kommen die nur teuer kaufenden Kunden **erst nach allen anderen**, liegt es im
Basisfall bei 99,9 % (naiv 98,3 %, Start beim besten y). Die geschätzten Raten sind dabei grob falsch (H nahe 0 statt 10, L rund 87 statt 40, F rund 23 statt 15); dass y trotzdem nahe am
besten liegt, ist eine Eigenschaft dieser Aufgabe. Auf den 40 Aufgaben verlor es bei diesem Profil im größten Fall 32,1 % (Median 0,35 %).

## Ehrliche Grenzen

* Alle Zahlen sind simuliert und gelten für die genannten Aufgaben; die Zufallsaufgaben sind selbst gezogen, keine Stichprobe echter Strecken.
* Zwei Preise, vollständiges Ausweichen der Flexiblen, stabile Nachfrage, kein Warten, keine Konkurrenz. Nicht gemessen: mehr Klassen, teilweises Ausweichen, Trend, gleitendes Fenster.
* Das Wahlmodell kennt die richtige Modellstruktur; Fehler der Struktur sind nur über das Zeitprofil gemessen.
* Das Nachführen ist im Kern die Regel von van Ryzin und McGill, deren Verhalten bei abhängiger Nachfrage Cooper u. a. (2006) in Abschnitt 5.3 untersuchen, mit drei Abweichungen von der
  dort angegebenen Form: teure Verkäufe ≥ y statt >, ganze Slots per Los, Begrenzung auf 0 bis C. Deren Modell ist ein anderes: Dort ist der billige Tarif offen, bis insgesamt C − y Plätze
  verkauft sind; hier zählen nur die billigen Verkäufe. Die Sätze von Cooper u. a. sind hier nicht nachgeprüft.
* Die Probierregel und die Schrittweite wurden aus wenigen Kandidaten gewählt.

## Befunde und Korrekturen

Sechs naheliegende Erwartungen, die die Messung nicht oder nur eingeschränkt stützt:

* **„Die Schleife endet immer unter dem besten y.“** Ohne Stichprobenfehler, empirisches Quantil, Start beim besten y: Auf 120 Aufgaben endet sie in 84 darunter, in 29 beim besten und in 7
  darüber.
* **„Entzensieren heilt die Schleife.“** Es senkt den Median (Start beim besten y: 0,31 statt 0,74 %), den größten Verlust kaum (33,5 statt 35,4 %). Vom Start 0 senkt es auch das
  95-%-Quantil stark (32,9 → 10,1 %).
* **„Direktes Nachführen findet das beste y.“** Es strebt bei lückenlosem Steigbereich zum oberen Ende der Fixpunkte (Basisfall zwischen 17 und 18 statt 21). Der größte Verlust hängt an der Schrittweite (120 Aufgaben,
  Start beim besten y): C/5 32,2 %, die in der Abstimmung praktisch gleich gute C/10 17,1 %.
* **„Ein Wahlmodell aus Zeitstempeln behebt den Spiral-down.“** Bei gleichmäßiger Ankunft und mit Probierregel blieb der Verlust von drei Starts auf den 120 Aufgaben (Anlauf 10, Abfahrten 151 bis 200, Mittel über 60 Läufe) höchstens 1,00 %. Ohne Probierregel lag er
  vom Start 0 bei bis zu 40,6 %. Es weiß außerdem mehr als die naive Rechnung: Es nutzt Zeitstempel und setzt die richtigen Kundenarten voraus.
* **„Bei verletzter Zeitannahme ist das Wahlmodell schlechter als die naive Rechnung.“** Nur eingeschränkt. Basisfall, d = 1: vom besten y 91,0 gegen 98,3 %, von 50 aus 89,8 gegen 99,4 %,
  vom Start 0 aber 93,0 gegen 87,7 %. Auf 40 Aufgaben (Start beim besten y) war es in 24 schlechter und in 14 besser.
* **„Liegt y am Ende nahe am besten, stimmen auch die Raten.“** Nein: Kommen die nur teuer kaufenden Kunden erst nach allen anderen, schätzt das Modell im Basisfall H nahe 0 statt 10 und
  erreicht trotzdem 99,9 %; auf 40 Aufgaben verlor es bei diesem Profil im größten Fall 32,1 %.

## Verifikation

Zahl der Tests: 252. Ebenen: kleine Einheiten mit Mini-Instanzen (die Handbeispiele), Orakel gegen die Definition (Aufzählung aller Typfolgen, Simulation einzelner
Anfragen in reinem Python, zweiter Rechenweg für den Erlös, Raten-Schätzer gegen die wahren Raten), Eigenschaften (pfadweise Monotonie, Drift des Nachführens), Randfälle, Verdikte,
Presets, AppTest, Kopien der Originale und die Zahlen dieser README. Alle eingefrorenen Teile prüft zusätzlich `python tools/spd_make_tables.py --check` (je nach Rechner
einige zehn Minuten, nicht Teil der Testsuite).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App: Ergebnis, fünf Experimente, Grenzen, Formeln |
| `spd_constants.py`, `spd_presets.py` | Regler, Presets, Permalink |
| `spd_world.py`, `spd_chain.py`, `spd_formel.py` | Abfahrt mit Zeitstempeln, exakte Verteilung (Markovkette), Summenformel für gleichmäßige Ankünfte |
| `spd_rules.py`, `spd_choice.py`, `spd_loop.py` | naive Rechnung und Abbildung, Wahlmodell, die Schleife mit allen Regeln |
| `spd_regeln.py`, `spd_nachfuehren.py`, `spd_em.py` | unveränderte Kopien der Originale aus `schutzniveau-demo` und `buchungsdaten-entzensieren-demo` |
| `spd_rng.py` | SplitMix64 mit Blockfassung |
| `spd_raster.py`, `spd_tables.py`, `spd_tabellen.json` | Messreihen und eingefrorene Zahlen |
| `tools/spd_make_tables.py` | Erzeuger der Tabellen (`--check`, `--nur TEIL`) |
| `spd_evaluation.py` | Auswertung und Verdikte (reine Funktionen) |
| `spd_visualization.py`, `spd_layout.py` | Plotly-Abbildungen, fester Kopf |
| `modul_frisch.py` | Hilfsmodule nach einem Update neu laden |
| `tests/` | Einheiten, Orakel, Eigenschaften, Randfälle, Verdikte, Presets, Layout, AppTest, Kopien, Zahlen dieser README |

## Bewusst nicht umgesetzt

* Steuerung bei bekanntem Kaufverhalten (das ist `grenzerloes-demo`); hier wird nur ein Wahlmodell als Gegenmittel gezeigt.
* Netze, Überbuchung, Preisoptimierung; Schätzervergleich auf festen Daten.

## Literatur

* Cooper, Homem-de-Mello und Kleywegt 2006, „Models of the spiral-down effect in revenue management“, Operations Research 54(5), 968–987 (gelesen: Einleitung und Teile der
  Abschnitte 2 und 5 der [freien Autorenfassung](https://sites.gatech.edu/anton-kleywegt/files/2020/09/spiral.pdf)). Spiral-down ist dort keine zwangsläufige Folge von Littlewood,
  sondern einer Fehlspezifikation, die sich über die Schätzschleife verstärkt.
* Talluri und van Ryzin 2004, „Revenue management under a general discrete choice model of consumer behavior“, Management Science 50(1), 15–33 (Arbeitsfassung gelesen).
* Littlewood 1972 (AGIFORS) sowie van Ryzin und McGill 2000 (Management Science 46) sind nach Cooper u. a. zitiert.

## Lokal ausführen

Entwickelt mit Python 3.14.

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Repository: [github.com/sebastianhanisch-net/spiral-down-demo](https://github.com/sebastianhanisch-net/spiral-down-demo)

Gebaut mit Streamlit, Plotly und NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
