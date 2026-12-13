# Rucksack-Interdiktion – wenn die untere Ebene ganzzahlig ist – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-rucksack-interdiktion-demo.streamlit.app/)**

Stück der Linie **bilevel-interdiktion** in der „Konzepte“-Reihe der Website „Sebastian Hanisch – Operations Research und Machine Learning“. Das Repo gehört zu `github.com/sebastianhanisch-net/rucksack-interdiktion-demo`.
Aufgabe: Ein Lkw (der **Folger**) packt aus n Frachtaufträgen die Ladung mit dem größten Erlös (0/1-Rucksack, exakt per dynamischer Programmierung). Ein Wettbewerber oder eine Störung (der **Führer**) sperrt vorab **höchstens k Aufträge**
und will den Erlös des Lkw klein machen: der Worst Case für den Lkw. Alle Daten sind erfunden, das Anwendungsbeispiel aus der Logistik ist keine Beratung.
Die Kante der Linie ist ein **Kontrast** zur Demo mit stetigem Folger: Dort macht die LP-Dualität aus zwei Ebenen eine, hier ist der Folger ganzzahlig, und mit dem kompakten LP-Dual (polynomielle Größe) lässt sich nur seine **Relaxation** dualisieren.
Verwandte Demos, nur genannt: `fptas-rucksack-demo` (einstufiger Rucksack, Kapazitäts-DP), `branch-bound-demo` (Verzweigung über Pakete, kein Folger), `dynamic-programming-demo`, `qbf-spiel-demo` (∃∀-Formeln als Spiel, keine Optimierung)
und `pareto-rucksack-demo` (mehrere Ziele auf einem Rucksack, kein Gegenspieler). Diese Demo setzt Angreifer und Folger **auf denselben Rucksack**.

## Warum dieses Problem

Wer eine Ladung plant und weiß, dass ein Wettbewerber oder eine Störung vorab Aufträge sperren kann, fragt: Welche k Aufträge treffen mich am härtesten, wenn ich danach neu packe? Das ist ein **Bilevel-Problem** mit einer Optimierung in der Optimierung.
Die Kernfragen: (1) Lässt sich der Folger wie bei Flüssen und Wegen dualisieren? (2) Wie teuer sind die exakten Verfahren, und hängt das an der Instanz? (3) Was kostet es, die Reaktion des Lkw zu ignorieren?
**Kernbotschaft:** Dualität macht beim ganzzahligen Folger aus zwei Ebenen keine, jedenfalls nicht mit dem kompakten LP-Dual. Dualisieren lässt sich damit nur seine Relaxation, und die liefert hier einen **zu hohen Folgerwert** (L ≥ OPT): Der Angreifer rechnet mit einem schwächeren Angriff, als er wählen könnte.
Eine exakte Dualisierung über das geschichtete DP-Netz (der Folger als längster Weg, dessen LP ganzzahlig ist) ist möglich, hat aber pseudopolynomielle Größe (Variablen ungefähr n · Ladevolumen); sie ist hier nicht gebaut und nicht gemessen.
Exakt bleiben Aufzählung, Verzweigung und Zeilenerzeugung. Wie teuer die Verzweigung ist, hängt auf diesen Instanzen stark an der **Erlösfamilie**, und die Σ₂ᵖ-Härte der Literatur lässt sich aus diesen Zahlen weder ablesen noch widerlegen.

## Modell

* **Instanz:** n Aufträge mit Ladevolumen w ∈ {1, …, 30} und Erlös p; der Lkw fasst ⌊0,4 · Σw⌋ (ganze Rechnung; nur diese Einstellung ist gemessen).
* **Erlösfamilien** (der Regler, an dem hier der Aufwand hängt; ein Rucksack hat kein Netz, also keine Netzfamilien):

  | Familie | Erlös p | Ladevolumen w | Lkw fasst |
  |---|---|---|---|
  | `unkorreliert` | U{1, …, 30} | U{1, …, 30} | ⌊0,4 · Σw⌋ |
  | `schwach korreliert` | w + U{−5, …, 5}, mindestens 1 | U{1, …, 30} | ⌊0,4 · Σw⌋ |
  | `stark korreliert` | w + 10 | U{1, …, 30} | ⌊0,4 · Σw⌋ |
  | `Teilsumme` | w | U{1, …, 30} | ⌊0,4 · Σw⌋ |

  Die Zufallsinstanz hängt nur von (Zufalls-Seed, n, Familie) ab (SplitMix64, `rki_rng.py`; bitgleich auf jeder Plattform).
* **Wert und Sperrmenge:** v(X) ist der beste Erlös ohne die Aufträge in X; der Führer minimiert v(X) über |X| ≤ k. **Wegnehmen lässt den Wert des Lkw nie steigen**, deshalb ist „höchstens k“ dasselbe wie „genau k“.
  Das Spiel ist Nullsumme: Der **Wert** ist für optimistische und pessimistische Annahme gleich; mehrdeutig kann nur die **Sperrmenge** sein (vier gleiche Aufträge, k = 3: Wert 3, vier optimale Mengen).
* **Zähleinheiten, nie vermischt:** **Knoten** der Verzweigung (je ein gelöstes Folger-DP), **DP** der Aufzählung (genau C(n, k)), **Runden** der Zeilenerzeugung (je ein Master-MILP, ein DP, eine Zeile); Sekunden nur als Verteilung auf dem Rechner der Messung.
  Abbruch nach Knoten (Budget), nicht nach Zeit; nicht gelöste Instanzen zählen mit dem Budget als untere Schranke.
* Die Formeln stehen im 📐-Expander der App.

## Methodik

Die drei exakten Verfahren (1 bis 3) liefern auf allen Instanzen, die die Aufzählung noch schafft, denselben Wert (Abweichung = Fehler, siehe Tests). Die Dualisierung (4) rechnet nur die Relaxation und liefert L ≥ OPT.

1. **Aufzählung** aller C(n, k) Sperrmengen mit je einem DP: die Wahrheit für kleine Instanzen.
2. **Verzweigung** (Branch-and-Bound) auf den Aufträgen der aktuellen besten Ladung; Schranke: aktueller Wert minus die r größten Erlöse der noch sperrbaren Ladungsaufträge. Knoten = gelöste DP.
3. **Zeilenerzeugung** (Row Generation): Master-MILP min z, Σx ≤ k mit je einer Ungleichung z + Σ_{i∈P} p_i x_i ≥ Σ_{i∈P} p_i je gefundener Ladung P; Abbruch, wenn der DP den Master-Wert bestätigt. `scipy.optimize.milp` (HiGHS, `mip_rel_gap = 0`),
   Status und Meldung werden ausgewertet („Status 0 ist kein Beweis“: jeder MILP-Wert wird gegen Verzweigung und Aufzählung geprüft; ein Löser ohne Status 0 steht als eigener Ausgang da, nie als „unzulässig“). Gemessen sind nur diese einfachen Zeilen;
   stärkere Zeilen (Interdiction Cuts) brauchen einen Callback, den `milp` nicht hat.
4. **Dualisierung der Relaxation:** Der Folger mit Bruchteilen hat ein LP-Dual; mit s_i ≥ μ_i − M_i x_i entsteht ein kompaktes MILP. Das Big-M **M_i = p_i ist beweisbar gültig** (im Optimum ist μ_i = max(0, p_i − λ w_i) ≤ p_i; Eigenableitung, durch Aufzählung der
   Dantzig-Werte in Brüchen geprüft). Es berechnet **L**, den besten Angriff gegen die Relaxation des Folgers; weil die Relaxation dem Folger mehr erlaubt, ist **L ≥ OPT**.
5. **Angriffsregeln** (Experiment 1): g1 größter Erlös; g2 größter Erlös je Volumen (beide ignorieren die Reaktion); g3 schrittweise den Auftrag der aktuellen Ladung sperren, nach dem die neue beste Ladung am kleinsten ist (rechnet die Reaktion einen Schritt voraus);
   g4 zufällig (Mittel über 20 Ziehungen). Schadensanteil = (v₀ − v_Regel) ÷ (v₀ − OPT), nur über Instanzen, in denen der beste Angriff überhaupt etwas senkt (v₀ > OPT). **Gleichstände** (gleicher Erlös, gleicher Wert) bricht ein Regler: nach Index oder nach einer Zufallsordnung aus dem Zufalls-Seed.

Messraster (je Tabelle eine eigene Zufalls-Seed-Basis, `rki_constants.SEED_BASE`: Knotenzahlen 100 000, Regeln 200 000, Verfahren 300 000, Dualisierung 400 000; Zufalls-Seed = Basis + Instanznummer): k = n ÷ 4 gerundet (Regeln: die fünf Größen der Tabelle), je Zelle 6 bis 100 Instanzen.
Die Tabellen stehen in `rki_frozen.json`, erzeugt von `tools/rki_make_tables.py`; `python tools/rki_make_tables.py check` rechnet die ersten vier Instanzen aller Zellen bis n = 20 neu und vergleicht alle ganzzahligen Listen.
Die Live-Läufe der App sind kleiner: höchstens 20 000 Knoten je Verzweigung (lokal in den geprüften Fällen unter 2 Sekunden, auf der Cloud nicht gemessen), Experiment 1 nur bis n = 16 mit 20 neuen Instanzen, die Zeilenerzeugung nur bis n = 12, die Dualisierung nur bis n = 16.
„Nicht gelöst (Budget erreicht)“ steht immer sichtbar da und ist nie ein Wert.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen gelten für **diese** erfundenen Instanzen (Ladevolumen 1 bis 30, Lkw fasst 40 % des Gesamtvolumens) und diese Verfahren. Jede Zahl steht in `tests/test_claims.py`; die Tabellenzeilen werden dort wörtlich gegen `rki_frozen.json` geprüft.

### 1. Der Aufwand der Verzweigung hängt an der Erlösfamilie, nicht nur an n

Median der Knoten bei **n = 24, k = 6**: unkorreliert 191, schwach korreliert 2 134, Teilsumme 7 030, stark korreliert 15 914 (Instanzen: 100, 100, 50, 50): zwischen unkorreliert und stark korreliert der Faktor 83.
**Der Faktor 83 gilt für diese Verzweigung** (Suchreihenfolge und Startschranke); ob er bei anderer Suchreihenfolge oder Schranke bleibt, ist nicht gemessen, und die Knotenzahl selbst hängt an beiden.
„n = 40 ist schnell“ gilt nur mit Familie: unkorreliert n = 40, k = 10 hat den Median 4 825 und das 99-%-Quantil 25 910 Knoten (100 Instanzen, alle gelöst; bei 100 Instanzen ist das der zweitgrößte Einzelwert), schwach korreliert n = 40 dagegen den Median mindestens 285 053 (der 15. von 30 Werten, der letzte gelöste, an der Grenze von 300 000), und **15 von 30 Instanzen (50 %, Unsicherheit 33 bis 67 %) sind nach 300 000 Knoten nicht gelöst**.
Schwach korreliert wächst der Median je vier zusätzliche Aufträge (bei gleichzeitig wachsendem k = n ÷ 4) um den Faktor 2,8 bis 4,2 (n = 24 bis 40; die letzten Mediane beruhen auf 40 beziehungsweise 30 Instanzen statt 100). Das ist das Wachstum **dieser Verzweigung** auf diesen Instanzen. Ob es Σ₂ᵖ-Härte zeigt, kann die Messung nicht entscheiden:
Σ₂ᵖ ist eine Worst-Case-Aussage der Literatur, aus diesen Zahlen weder abzulesen noch zu widerlegen. Anteil der Instanzen über dem Live-Budget von 20 000 Knoten: schwach korreliert n = 28 6 %, n = 32 67 %; stark korreliert n = 24 18 %; Teilsumme n = 24 0 %.

| Familie | n | k | Instanzen | Median | 90 % | 99 % | Maximum | nicht gelöst bei 300 000 | über 20 000 Knoten |
|---|---|---|---|---|---|---|---|---|---|
| unkorreliert | 24 | 6 | 100 | 191 | 435 | 627 | 1 245 | 0 | 0 % |
| unkorreliert | 28 | 7 | 100 | 340 | 1 113 | 1 953 | 2 056 | 0 | 0 % |
| unkorreliert | 32 | 8 | 100 | 920 | 2 242 | 5 400 | 5 917 | 0 | 0 % |
| unkorreliert | 36 | 9 | 100 | 1 627 | 4 501 | 14 842 | 15 798 | 0 | 0 % |
| unkorreliert | 40 | 10 | 100 | 4 825 | 12 171 | 25 910 | 34 499 | 0 | 4 % |
| schwach korreliert | 24 | 6 | 100 | 2 134 | 4 216 | 6 650 | 7 256 | 0 | 0 % |
| schwach korreliert | 28 | 7 | 100 | 5 893 | 13 281 | 27 716 | 32 740 | 0 | 6 % |
| schwach korreliert | 32 | 8 | 100 | 24 625 | 50 268 | 89 954 | 115 957 | 0 | 67 % |
| schwach korreliert | 36 | 9 | 40 | 85 134 | 171 445 | 280 326 | 280 326 | 0 | 98 % |
| schwach korreliert | 40 | 10 | 30 | 285 053 | ≥ 300 000 | ≥ 300 000 | ≥ 300 000 | 15 | 100 % |
| stark korreliert | 16 | 4 | 50 | 651 | 754 | 953 | 953 | 0 | 0 % |
| stark korreliert | 20 | 5 | 50 | 3 249 | 4 039 | 5 012 | 5 012 | 0 | 0 % |
| stark korreliert | 24 | 6 | 50 | 15 914 | 21 580 | 33 657 | 33 657 | 0 | 18 % |
| Teilsumme | 16 | 4 | 50 | 322 | 396 | 468 | 468 | 0 | 0 % |
| Teilsumme | 20 | 5 | 50 | 1 428 | 1 910 | 2 492 | 2 492 | 0 | 0 % |
| Teilsumme | 24 | 6 | 50 | 7 030 | 9 471 | 11 855 | 11 855 | 0 | 0 % |

(„≥“ heißt: Das Quantil liegt in den nicht gelösten Instanzen, die mit dem Budget als untere Schranke zählen.)

### 2. Was kostet es, die Reaktion zu ignorieren? (Angriffsregeln)

Schadensanteil im Mittel über die Instanzen mit Schaden, Gleichstand nach Index (Spalte „g3 (Zufallsordnung)“: derselbe Anteil mit Zufallsordnung); die vierte Spalte nennt, in wie vielen der 100 Instanzen der beste Angriff überhaupt etwas senkt.

* **Stark korreliert: g1 trifft ins Leere** (Schadensanteil höchstens 0,01 in allen fünf Größen), g2 ist fast optimal (mindestens 0,96), und **g3 liegt unter g2** (0,83 bis 0,91, in allen Zellen und bei beiden Gleichstandsbrüchen). „g3 ist fast optimal“ gilt also nicht für alle Familien.
* Unkorreliert: g3 mindestens 0,98, g1 0,82 bis 0,88; schwach korreliert: g3 0,94 bis 0,98. g4 (zufällig) bleibt in den drei Familien bei höchstens 0,43. Keine Regel liegt je unter dem Wert des besten Angriffs.
* g3 trifft den Wert des besten Angriffs bei n = 20, k = 5 in 74 % (unkorreliert) und 34 % (stark korreliert) der Instanzen genau; g2 bei stark korreliert in 91 %.
* **Teilsumme: der Angriff wirkt nur manchmal.** Zahl der Instanzen (von 100), in denen der beste Angriff den Wert überhaupt senkt: n = 12: 28, n = 16: 2, n = 20 (k = 3 und k = 5): je 0, n = 24: 1. „Angriff wirkungslos“ gilt also in dieser Messung nur für n = 20, nicht für n = 12 und nicht ohne Ausnahme für n = 24.
* **Der Gleichstandsbruch ist ein Regler:** Er verschiebt einzelne Schadensanteile um bis zu 0,05 (zum Beispiel g3 bei stark korreliert n = 12: 0,91 gegen 0,86; g2 bei Teilsumme n = 12: 0,00 gegen 0,04).

| Familie | n | k | Instanzen mit Schaden | g1 | g2 | g3 | g3 (Zufallsordnung) | g4 | g3 trifft OPT genau |
|---|---|---|---|---|---|---|---|---|---|
| unkorreliert | 12 | 3 | 100 von 100 | 0,86 | 0,90 | 1,00 | 0,99 | 0,37 | 94 % |
| unkorreliert | 16 | 4 | 100 von 100 | 0,86 | 0,93 | 0,99 | 0,99 | 0,37 | 83 % |
| unkorreliert | 20 | 3 | 100 von 100 | 0,82 | 0,87 | 0,99 | 0,99 | 0,30 | 88 % |
| unkorreliert | 20 | 5 | 100 von 100 | 0,88 | 0,90 | 0,99 | 0,99 | 0,36 | 74 % |
| unkorreliert | 24 | 6 | 100 von 100 | 0,86 | 0,92 | 0,99 | 0,99 | 0,36 | 77 % |
| schwach korreliert | 12 | 3 | 100 von 100 | 0,61 | 0,82 | 0,94 | 0,94 | 0,32 | 69 % |
| schwach korreliert | 16 | 4 | 100 von 100 | 0,65 | 0,80 | 0,96 | 0,96 | 0,29 | 59 % |
| schwach korreliert | 20 | 3 | 100 von 100 | 0,58 | 0,77 | 0,98 | 0,98 | 0,27 | 79 % |
| schwach korreliert | 20 | 5 | 100 von 100 | 0,64 | 0,83 | 0,97 | 0,97 | 0,30 | 68 % |
| schwach korreliert | 24 | 6 | 100 von 100 | 0,65 | 0,84 | 0,98 | 0,98 | 0,29 | 64 % |
| stark korreliert | 12 | 3 | 100 von 100 | 0,01 | 0,96 | 0,91 | 0,86 | 0,43 | 57 % |
| stark korreliert | 16 | 4 | 100 von 100 | 0,01 | 0,99 | 0,85 | 0,85 | 0,39 | 48 % |
| stark korreliert | 20 | 3 | 100 von 100 | 0,00 | 1,00 | 0,87 | 0,87 | 0,38 | 64 % |
| stark korreliert | 20 | 5 | 100 von 100 | 0,00 | 1,00 | 0,83 | 0,86 | 0,42 | 34 % |
| stark korreliert | 24 | 6 | 100 von 100 | 0,00 | 1,00 | 0,83 | 0,83 | 0,41 | 28 % |
| Teilsumme | 12 | 3 | 28 von 100 | 0,01 | 0,00 | 0,18 | 0,14 | 0,02 | 76 % |
| Teilsumme | 16 | 4 | 2 von 100 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 98 % |
| Teilsumme | 20 | 3 | 0 von 100 | – | – | – | – | – | 100 % |
| Teilsumme | 20 | 5 | 0 von 100 | – | – | – | – | – | 100 % |
| Teilsumme | 24 | 6 | 1 von 100 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 99 % |

### 3. Drei exakte Verfahren, drei Einheiten

In allen 92 Instanzen liefern Zeilenerzeugung und Verzweigung den Wert der Aufzählung (0 Abweichungen, die Zeilenerzeugung bleibt nie an der Rundengrenze hängen). Die **Zeilenerzeugung ist ein Lehr- und Prüfverfahren**: Mit `milp` braucht sie in Sekunden das
253- bis 4 880-Fache der Verzweigung (Verhältnis der Mediane je Zelle, Rechner der Messung; nur eine Verteilung, nie eine Laufzeitaussage für die Cloud). Runden und Knoten sind verschiedene Einheiten (eine Runde ist ein MILP, ein Knoten nur ein DP);
der Median der Runden liegt in 5 von 6 Zellen nicht über dem Median der Knoten, nur bei unkorreliert n = 20 (6 Instanzen) darüber.

| Familie | n | k | Instanzen | DP der Aufzählung | Runden Median (Max) | Knoten Median (Max) | Abweichungen von der Aufzählung | Sekunden Zeilenerzeugung ÷ Verzweigung (Mediane) |
|---|---|---|---|---|---|---|---|---|
| unkorreliert | 12 | 3 | 20 | 220 | 12 (28) | 15 (36) | 0 | 253 |
| schwach korreliert | 12 | 3 | 20 | 220 | 21 (29) | 44,5 (65) | 0 | 426 |
| unkorreliert | 16 | 4 | 20 | 1 820 | 27,5 (65) | 39,5 (145) | 0 | 627 |
| schwach korreliert | 16 | 4 | 20 | 1 820 | 64,5 (107) | 135,5 (277) | 0 | 968 |
| unkorreliert | 20 | 5 | 6 | 15 504 | 60,5 (94) | 54 (125) | 0 | 1 650 |
| schwach korreliert | 20 | 5 | 6 | 15 504 | 263 (363) | 505,5 (1051) | 0 | 4 880 |

### 4. Das kompakte Dual rechnet nur die Relaxation

In keiner der 900 Instanzen liegt L unter dem wahren Wert (das wäre ein Modellfehler), und der Löser beweist jeden Lauf (Status 0). In den drei Familien außer Teilsumme liegt L in **mindestens 98 %** der Instanzen je Zelle über OPT,
im Mittel um 1,7 bis 5,5 Erlöseinheiten (1,00 bis 5,17 % von OPT, in Prozent sinkend mit n); **bei Teilsumme nicht** (n = 12: 42 %, n = 16 und n = 20: 2 %, n = 24: 0 %). Die Sperrmenge des Lösers ist in **4 bis 42 %** der Instanzen je Zelle schlechter als die exakte
(drei Familien außer Teilsumme, 14 Zellen; Teilsumme 0 bis 42 %): eine Spanne über Zellen, keine Einzelzelle steht für die Familie.
Das MILP trifft den kleinsten Dantzig-Wert der Aufzählung in 400 von 400 Instanzen (n ≤ 16). Ein Big-M von 100 · p_i ändert L in keiner dieser Instanzen, ein zu kleines von 0,4 · p_i schneidet in 244 von 400 ab (L steigt).
Mehrere Mengen mit demselben Relaxationswert L gibt es bei Teilsumme in allen 50 Instanzen je Zelle (n = 12 und n = 16); ihre wahren Werte weichen dort in 21 beziehungsweise 1 von 50 Instanzen auseinander: welche der Löser liefert, ist Zufall des Lösers.

| Familie | n | k | Instanzen | L > OPT | Lücke L − OPT, Mittel (in % von OPT) | Sperrmenge des Lösers schlechter |
|---|---|---|---|---|---|---|
| unkorreliert | 12 | 3 | 50 | 100 % | 3,77 (5,17 %) | 22 % |
| unkorreliert | 16 | 4 | 50 | 100 % | 4,45 (4,15 %) | 24 % |
| unkorreliert | 20 | 5 | 50 | 100 % | 4,01 (2,91 %) | 32 % |
| unkorreliert | 24 | 6 | 50 | 100 % | 3,46 (2,12 %) | 38 % |
| unkorreliert | 28 | 7 | 50 | 100 % | 3,04 (1,59 %) | 32 % |
| schwach korreliert | 12 | 3 | 50 | 100 % | 3,04 (4,29 %) | 40 % |
| schwach korreliert | 16 | 4 | 50 | 98 % | 2,31 (2,32 %) | 42 % |
| schwach korreliert | 20 | 5 | 50 | 100 % | 2,17 (1,70 %) | 36 % |
| schwach korreliert | 24 | 6 | 50 | 100 % | 1,71 (1,15 %) | 32 % |
| schwach korreliert | 28 | 7 | 50 | 98 % | 1,73 (1,00 %) | 28 % |
| stark korreliert | 12 | 3 | 50 | 98 % | 5,37 (4,54 %) | 42 % |
| stark korreliert | 16 | 4 | 50 | 100 % | 4,77 (2,93 %) | 12 % |
| stark korreliert | 20 | 5 | 50 | 100 % | 5,45 (2,63 %) | 16 % |
| stark korreliert | 24 | 6 | 50 | 100 % | 4,75 (1,95 %) | 4 % |
| Teilsumme | 12 | 3 | 50 | 42 % | 0,54 (0,74 %) | 42 % |
| Teilsumme | 16 | 4 | 50 | 2 % | 0,02 (0,02 %) | 2 % |
| Teilsumme | 20 | 5 | 50 | 2 % | 0,02 (0,01 %) | 2 % |
| Teilsumme | 24 | 6 | 50 | 0 % | 0,00 (0,00 %) | 0 % |

### 5. Handbeispiel (von Hand nachrechenbar)

Sechs Aufträge A bis F mit Ladevolumen 2, 5, 3, 6, 1, 4 und Erlös 5, 8, 6, 4, 4, 3; der Lkw fasst 9, k = 2. Beste Ladung ohne Angriff: B, C, E (Volumen 9, Erlös **18**, die einzige). **Bester Angriff {A, C} mit Wert 12, eindeutig**; A steckt gar nicht in der ersten
Ladung: Der beste Angriff trifft auch einen Auftrag, den der Lkw zuerst nicht lädt. Verzweigung 7 Knoten (Aufzählung 15 DP), Zeilenerzeugung 5 Runden (der Test prüft ein Band von 3 bis 8, weil HiGHS bei Gleichständen im Master versionsabhängig wählen kann).
g1 {B, C} gibt 13, g2 {A, E} gibt 14, g3 {C, E} gibt 13: alle über 12. Dualisierung: kleinster Dantzig-Wert 40/3 bei {B, C} (einzige Menge), wahrer Wert dieser Menge 13 > 12, also L > OPT und die Sperrmenge der Relaxation schlechter als der beste Angriff.
„Wert höchstens 12“ ist eine ∃∀-Aussage (es gibt X, sodass für alle Ladungen der übrigen Aufträge ein Erlös von höchstens 12 gilt), kein Zertifikat im Sinn von NP: Wer X = {A, C} nennt, muss prüfen, dass jede der 9 zulässigen Ladungen von B, D, E, F höchstens 12 bringt (oder den Folger lösen).

## Befunde und Korrekturen gegenüber dem Plan

Der Plan (`PLAN-06`) stützte sich auf Vormessungen mit eigenem Generator; im Bau ist alles neu gemessen (anderer Zufalls-Seed-Raum, anderer Rechner). Jede Abweichung steht hier, die README folgt den Zahlen des Baus. Die Ordnung der Befunde ist erhalten geblieben.

| Plan (Vormessung) | Messung im Bau |
|---|---|
| Median bei n = 24: 178 / 2 107 / 14 355 / 7 353 (unkorreliert / schwach / stark / Teilsumme), Verhältnis rund 80 | 191 / 2 134 / 15 914 / 7 030, Verhältnis 83: gleiche Ordnung |
| n = 40 unkorreliert: Median 3 703; schwach korreliert n = 40: 18 von 30 nicht gelöst, n = 36: 2 von 40 | Median 4 825; **15 von 30**, n = 36: **0 von 40** nicht gelöst (Median 85 134 gegen 83 552) |
| Faktor 3 bis 4 je 4 Aufträge (schwach korreliert) | 2,8 bis 4,2 |
| g3: schwach korreliert 0,92 bis 0,97; g4 (stark korreliert) 0,36 bis 0,42; g3 exakt bei n = 20, k = 5: unkorreliert 0,78, stark 0,39 (g2 0,94) | schwach korreliert 0,94 bis 0,98; g4 (stark korreliert) 0,38 bis 0,43; 74 %, 34 %, g2 91 % |
| Teilsumme: n = 12: 33 von 100 mit Schaden, n = 16: 4, **n = 20 und 24: 0** | 28, 2, n = 20: 0, **n = 24: 1 von 100**: „wirkungslos“ nur für n = 20 |
| Zeilenerzeugung 400- bis 3 000-mal langsamer in Sekunden | 253- bis 4 880-mal (Zellen mit 6 bis 20 Instanzen; auch die Zahl der Instanzen unterscheidet sich) |
| L > OPT in 94 bis 100 % je Zelle (Teilsumme 2 %); Löser-Sperrmenge schlechter in 2 bis 62 % | L > OPT in mindestens 98 % außer Teilsumme (**Teilsumme n = 12: 42 %**, nicht klein); Löser-Sperrmenge schlechter in 4 bis 42 % je Zelle (schwach korreliert n = 12: 40 %, nicht 62 %) |
| Handbeispiel (alle Werte) | gleich: 18, 12 mit {A, C}, 7 Knoten, 40/3 bei {B, C}, g1 13, g2 14, g3 13; Zeilenerzeugung 5 Runden |

**Wortlaut gegen das Gegenlesen des Plans:** „Wegnehmen lässt den Wert nie steigen“ (nicht „senkt nie“); die Dualisierung liefert einen **zu hohen** Folgerwert (nicht „zu gut“); die Aussage zur Teilsumme nennt n = 20 und die Gegenlage n = 12; Live gilt nur n ≤ 16 (Experiment 1) und n ≤ 12 (Zeilenerzeugung),
die Grenze der Zeilenerzeugung ist eine Rundengrenze mit sichtbarem „nicht beendet“, keine feste Größe; die Klasse Σ₃ᵖ steht nur als „Σ₂ᵖ- oder Σ₃ᵖ-vollständig behandelt (Abstract), welche Aufgabe in welcher Klasse liegt, nennt der Abstract nicht“; zur unären Kodierung steht nichts auf der Seite.
Die Zufalls-Seeds der Presets stammen aus Messungen (`Teilsumme, n = 12`: ein Fall, in dem der Angriff wirkt und keine der Regeln g1 bis g3 ihn findet; stark korreliert: g1 trifft nichts, g2 alles, g3 0,94).

## Ehrliche Grenzen

* **Nur diese Einstellung ist gemessen:** Ladevolumen 1 bis 30, Lkw fasst 40 % des Gesamtvolumens, k = n ÷ 4 in den Tabellen. Andere Anteile, Bereiche oder k können die Tabellen verschieben; der Anteil ist kein Regler.
* **Knotenzahlen gehören zu dieser Verzweigung** (größter Erlös zuerst, Gleichstand nach Index, diese Schranke). Auch der Faktor zwischen den Familien ist für diese Verzweigung gemessen, nicht für andere Suchreihenfolgen oder Schranken; absolute Knotenzahlen anderer Verfahren können anders liegen. Der Wert hängt nicht von der Reihenfolge ab (Test).
* **Σ₂ᵖ ist Literatur, keine Messung.** Die Messung zeigt das Wachstum dieses Verfahrens (Faktor 2,8 bis 4,2 je vier Aufträge bei schwach korreliert, mit wachsendem k = n ÷ 4), sagt aber weder, dass die Aufgabe im schlimmsten Fall Σ₂ᵖ-hart ist, noch widerlegt sie es.
* **Zeilenerzeugung:** nur die einfachen Zeilen „eine Ladung je Runde“, gemessen bis n = 20 und nur für unkorreliert und schwach korreliert; für stark korreliert und Teilsumme nicht gemessen. Sekunden hängen an `milp` und an der Messmaschine.
* **Die Cloud-Zeit ist nicht gemessen.** Die Aussage „lokal unter 2 Sekunden“ ist auf dem Entwicklungsrechner an Stichproben aller vier Familien gemessen (nicht erschöpfend); die App rechnet höchstens 20 000 Knoten live, Experiment 1 nur bis n = 16.
* **Das kompakte Dual gilt nur für die Relaxation.** L ist ein Wert für das Problem mit Bruchteilen, nie ein Wert des ganzzahligen Problems (eine exakte Dualisierung über das DP-Netz hat pseudopolynomielle Größe und ist hier nicht gebaut); Gleichstände der Relaxation machen die vom Löser gelieferte Sperrmenge zufällig.
* **Erfundene Daten.** Echte Frachtaufträge haben andere Verteilungen; nichts hier ist eine Beratung.
* **Die App ist mit AppTest geprüft**, nicht mit echtem Mausklick im Browser; Linux-CI und Docker sind bei der Abgabe nicht gelaufen.

## Verifikation

Die Suite hat 195 Tests.

- **Kern gegen Handrechnung:** alle 15 Paare des Handbeispiels, g1 bis g3 von Hand, Dantzig-Wert 40/3, Zählidentitäten (C(n, k) DP, Knoten kleiner als die Aufzählung), Randfälle (n = 1, n = 2, k = 0, k ≥ n, Lkw zu klein, gleiche Aufträge, Teilsumme, Lkw fasst alles).
- **Orakel gegen die Definition** (`tests/test_oracle_rucksack_interdiktion.py`): Teilmengenaufzählung ohne DP, ohne Schranke, ohne Löser gegen DP, Aufzählung, Verzweigung, Zeilenerzeugung; MILP der Relaxation gegen Dantzig-Brüche (`fractions`); g1 und g2 neu programmiert.
- **Löser-Fallen:** Status ungleich 0 wird gemeldet und ist nie ein Ergebnis (nachgestellt), Endwert gegen Verzweigung und Aufzählung, ein zu kleines Big-M wird als Abschneiden gefunden, Big-M 100 ändert nichts.
- **Fehlerfinder:** eine absichtlich falsche Verzweigung (nur Aufträge der ersten Ladung) und g3 werden von der Aufzählung entlarvt; jede Regel weicht irgendwo von jeder anderen ab; der Gleichstandsbruch ändert g3; der Wert hängt nicht von der Auftragsreihenfolge ab.
- **Verdikte** als reine Funktionen an handgesetzten Werten (`tests/test_verdicts.py`): jede Schwelle und jede genannte Zahl.
- **Aussagen** (`tests/test_claims.py`): jede Zahl dieser README aus den eingefrorenen Listen nachgerechnet, mit Gegenprobe je Absolutaussage; Tabellenzeilen wörtlich.
- **Eingefrorene Tabellen** (`tests/test_frozen.py`, `tools/rki_make_tables.py check`): vollständig, in sich stimmig, kleine Zellen werden bitgleich neu gerechnet; `tests/test_rng.py`: Kopie der Vorlage (Hash) und feste Folgen.
- **Presets** (`tests/test_presets.py`): vollständig, in den Grenzen; jedes Preset zeigt, was sein Name sagt, an den Zahlen der Auswertung.
- **Oberfläche:** AppTest-Rauchtest (jeder Button, jeder Regler an beiden Grenzen, jede Auswahl jeder Option, feste Instanzen, eigene Sperrmenge, k > n), Footer, Layout (Schnellstart oben, fester Kopf, jede Änderung eines Reglers hebt die Markierung auf), Laufzeit-Importe (`scipy` steht in `requirements.txt`), Frische-Modul.
- **Kein Test an einer Laufzeit:** nur an Knoten, Runden, DP und Werten; Sekunden stehen nur als Verteilung in den Tabellen.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: Hauptansicht „So wirkt ein Angriff auf die Ladung“, vier 🔬-Experimente, 🚧 Wo die Annahmen enden, 📐 Formeln |
| `modul_frisch.py` | lädt nach einem Update der Hilfsmodule neu, bevor Namen importiert werden |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt): Streamlit, NumPy, Plotly, SciPy |
| `rki_algorithm.py` | Kern: Folger-DP, Aufzählung, Verzweigung, Zeilenerzeugung, Dantzig-Wert, MILP der Relaxation, Regeln g1 bis g4, Schadensanteil, zensierte Quantile |
| `rki_constants.py` | Regler-Grenzen, feste Annahmen, Messraster, Farben, Presets |
| `rki_evaluation.py` | Analyse einer Instanz, Live-Läufe, alle Verdikte als reine Funktionen |
| `rki_frozen.json` | eingefrorene Messlisten (Knoten, Regeln, Verfahren, Dualisierung) |
| `rki_layout.py` | Fester Kopf (Stylesheet) |
| `rki_measure.py` | Messzellen und Kennzahlen aus den Listen |
| `rki_presets.py` | Permalink (Begrenzen), Presets (Schnellstart in der Seitenleiste, aktives Preset hervorgehoben), Zufalls-Seed-Button |
| `rki_rng.py` | SplitMix64, unveränderte Kopie der Vorlage |
| `rki_scenario.py` | Instanzen: vier Erlösfamilien, Handbeispiel, vier gleiche Aufträge |
| `rki_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `tools/rki_make_tables.py` | Erzeuger der eingefrorenen Tabellen (`run`, `check`, `summary`, `readme`) |
| `tests/` | Kern, Orakel, Randfälle, Verdikte, Aussagen, eingefrorene Tabellen, Presets, Layout, AppTest-Rauchtest, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* **Interdiction Cuts und ein Callback-Branch-and-Cut** (Fischetti u. a.): `scipy.optimize.milp` hat keinen Callback; die Zeilenerzeugung hier nutzt nur einfache Zeilen.
* **Härtung** (drei Ebenen): in der Literatur als Σ₂ᵖ- oder Σ₃ᵖ-vollständig behandelt, darunter ein dreistufiges Interdiktions-Rucksack-Problem mit Einheitsgewichten für Härtung und Angriff (Boggio Tomasaz u. a., nur der Abstract gelesen, welche Aufgabe in welcher Klasse liegt, nennt er nicht); keine Messung hier.
* **Anteil des Lkw-Volumens als Regler** und andere Ladevolumen-Bereiche: nur 40 % und 1 bis 30 sind gemessen.
* **Laufzeitaussagen für die Cloud**, Zeilenerzeugung für stark korreliert und Teilsumme, andere Verzweigungsreihenfolgen oder Schranken: nicht gemessen.
* **Mehrere Führer, mehrere Folger, stochastische Erlöse:** außerhalb dieser Demo.

## Literatur

Lesestufen: „Zusammenfassung“ heißt, nur Abstract, Katalogeintrag oder Zweitquelle gelesen; die Originale sind nicht gelesen. Vor einer Veröffentlichung am Original prüfen.

* S. DeNegre, Dissertation (Lehigh 2011), und S. DeNegre, T. Ralphs, „A branch-and-cut algorithm for integer bilevel linear programs“ (2009): führen die Rucksack-Interdiktion ein, nach Zweitquellen (Zusammenfassung).
* A. Caprara, M. Carvalho, A. Lodi, G. J. Woeginger, „A study on the computational complexity of the bilevel knapsack problem“, SIAM J. Optim. 24(2), 2014, 823–838: drei Varianten des Bilevel-Rucksacks sind Σ₂ᵖ-vollständig (Zusammenfassung); welche Variante der Interdiktion entspricht, ist nicht geprüft.
* Dieselben, „Bilevel knapsack with interdiction constraints“, INFORMS J. Comput. 28(2), 2016: exakter Algorithmus für die Interdiktionsvariante, nach Zweitquellen Σ₂ᵖ-vollständig (Zusammenfassung).
* R. G. Jeroslow, 1985: Das Bilevel-Programm mit binären Variablen ist Σ₂ᵖ-vollständig (Lesestufe: über eine Zweitquelle).
* M. Fischetti, I. Ljubić, M. Monaci, M. Sinnl, „Interdiction games and monotonicity, with application to knapsack problems“, INFORMS J. Comput. 31(2), 2019: Branch-and-Cut mit Interdiction Cuts (Zusammenfassung); nicht nachgebaut.
* A. Boggio Tomasaz, M. Carvalho, R. Cordone, P. Hosteins, „On the completeness of several fortification-interdiction games in the polynomial hierarchy“, Math. Oper. Res. 2026 (Abstract): Härtungsspiele, darunter das dreistufige Interdiktions-Rucksack-Problem mit Einheitsgewichten für Härtung und Angriff, Σ₂ᵖ- oder Σ₃ᵖ-vollständig; Zuordnung je Aufgabe nennt der Abstract nicht.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Die App läuft mit Python 3.14 (Streamlit Cloud) und wird in der CI mit Python 3.12 unter Linux geprüft.

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
