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
