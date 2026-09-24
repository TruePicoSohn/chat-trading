# Backtest-Werkzeug (MGC, MNQ, MES, MCL)

Python-Skripte aus den Strategie-Tests. Daten liegen NICHT im Repo (Databento, zu gross).

- `lade.py` – MGC-Tickdaten (Databento-Batchauftrag) tageweise laden, API-Schluessel aus Umgebungsvariable `DBK`
- `baue.py` – Sekunden-/Minutenkerzen und Volumenprofil aus den Ticks
- `build1m.py` – 5 Jahre Minutenkerzen je Markt, Hauptkontrakt pro Handelstag
- `lib.py` – Key Levels, FVG, Ausfuehrung (Stop zuerst, Schlupf, Gebuehr, Tagesschluss 16:10 New York)
- `strat.py`, `strat2.py` – Level+FVG, IFVG, Fibonacci, Kopf-Schulter, Ausbruch, Kerzenmuster
- `buch.py` – Strategien aus "151 Trading Strategies" (Kakushadze & Serur)
- `guide.py` – Strategien aus "The Complete Guide to Trading" (CFI)
- `markt.py`, `pruef.py` – Pruefung auf 5 Jahren / 4 Maerkten, Zufalls- und Kostentest

Die Pfade zeigen auf das Arbeitsverzeichnis der damaligen Sitzung und muessen angepasst werden.

## 1-Minuten-Scalping (scalp_explore.py, scalp.py, trendscalp.py, kontrolle.py)
- scalp_explore.py: Folgebewegung nach starken 1m/5m/15m-Bewegungen je Tageszeit. Alle Effekte < 0,1 Punkt, Kosten 0,32 Punkt.
- scalp.py: 146 Varianten (ORB London/COMEX/NYSE, Stop-Run-Fade, EMA20-Pullback, Impulskerze), MGC 2021-2026: 1 von 146 mit PF > 1.
- trendscalp.py: dieselben Einstiege nur in Richtung des Gold-Trendkorbs (netto >= 1/5/7).
  Bester Kandidat: ORB COMEX 30m (08:20-08:50 NY), Ausbruch per 1m-Schluss in Korb-Richtung (netto >= 5),
  Stop andere Spannenseite, Ziel 2R: n=339, PF 1,33 (bis 2023 1,48 / ab 2024 1,26), t = 2,3, aus 237 Varianten.
  Haltedauer im Median 2,5 Std. -> eher Intraday-Trade als Scalp.
- kontrolle.py: gleicher Tag und Stop, aber Einstieg ohne Ausbruch -> PF 1,04. Der Ausbruch bringt also etwas.
