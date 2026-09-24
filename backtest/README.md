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

## Symmetrischer Trend, Tages-Volumenblöcke, News (levels1m.py, levelscalp.py, multilevel.py, news.py)
- Trend = Summe der 5 Korb-Signale (-5..+5), Long und Short gleich gewichtet.
- levels1m.py: Volumenprofil je Handelstag (18:00-17:00 NY) aus 1m-Kerzen; VAH/VAL weichen im Median 0,3 Pkt vom Tickprofil ab, POC 1,45 Pkt.
- levelscalp.py / multilevel.py: Abpraller und Ausbruch an POC/VAH/VAL/Tageshoch/-tief der letzten 1/5/20 Tage (auch "nackte" Levels),
  459 Varianten, nur 6 % mit PF > 1, Abpraller im Median PF 0,77, POC am schlechtesten.
  Bester: Ausbruch Vortageshoch/-tief bei Trend 5/5, Ziel 3R: n=246, PF 1,24 (Short 1,36), aber 2021 und 2024 PF 0,53.
- ORB COMEX 30m mit Trend 5/5, Ziel 3R: n=129, PF 1,60, jedes Jahr > 1, Short-Seite nur PF ~1,0.
- news.py: 08:30/10:00-Veroeffentlichungen per Volumensprung erkannt, FOMC aus dem Fed-Kalender
  (fomccalendars.htm vorher nach ../fomc.htm laden). 08:30-Reaktion sagt den restlichen Tag nicht voraus (50 %).
  10:00-Reaktion (5 min) mit Trend >= 3, gehalten bis Tagesschluss: n=68, PF 1,62 (beide Haelften > 1,5).

## Beide in einem Code, immer nur 1 Trade (seriell.py -> pine/gold-kombi-1m.pine)
- "Wer zuerst kommt": der Korb ist fast immer im Trade, der Ausbruch kommt nur 2x zum Zug.
- Ausbruch mit Vorrang (schliesst Korb-Trade), Korb nur Long (Netto >= 5, Stop 3 ATR60):
  1.189 Trades, PF 1,25, +87,5 R, max. DD 14,1 R, jedes Jahr positiv (2021 +1 ... 2025 +36).
  Zum Vergleich nur Korb 5/5: PF 1,18, DD 18,2 R; nur Ausbruch: PF 1,62, DD 8,2 R.

## Alle Gold-Strategien in einem Code, immer 1 Trade (alle.py, alle2.py)
Einzeln: COMEX-Ausbruch PF 1,60 | News 10:00 1,62 | FOMC 1,65 (25 Trades) | Fibonacci 30m 1,25 | Vortag-Ausbruch 1,24 |
Donchian NY 60m 1,22 | EMA20-Kerze 30m 1,16. Prioritaet nach IS-PF (bis 2023), hoehere Prioritaet schliesst niedrigere.
- ALLE + Korb: +187 R, DD 31 R, PF 1,19, 2024 ~0.
- Kern (COMEX + News 10:00 + FOMC): 205 Trades, PF 1,56 (IS 1,60 / OOS 1,54), DD 11,8 R, jedes Jahr +.
- Kern + Fibonacci: 732 Trades, PF 1,34, +114 R, DD 16,5 R, jedes Jahr +.
- Kern + Fibonacci + Korb: 1.897 Trades, PF 1,24, +154 R, DD 20,3 R, Rendite/DD 7,6, jedes Jahr +.

## Videos getestet (zonen.py, optionen.py)
- zonen.py: Patrick-Zonen (P/b) auf 15m mechanisch: Fehlausbruch zurueckgeholt und Ausbruch mit Bestaetigung,
  115 Varianten, nur 17 % PF > 1, Median-PF 0,74 (zurueckgeholt) / 0,87 (Ausbruch). Beste Varianten fallen ab 2024 unter 1.
- optionen.py: Optionsverkauf auf Gold synthetisch (Black-76 mit GVZ, kein Skew, 0,30 $/oz je Bein):
  GVZ im Mittel 18,8 % vs. echte Vola 16,9 % (Praemie vorhanden). PF 0,93-1,32, 2025 bei fast allen Varianten im Minus,
  Drawdowns sehr gross im Verhaeltnis zum Gewinn (z. B. Strangle bis Verfall: +195 $/Monat je Kontrakt, max. DD 16.500 $).
- portfolio.py: Fib+Korb 30m (100 $ je R) + 1 woechentlicher Iron Fly (synthetisch): Monats-Korrelation -0,35,
  +308 $/Monat, max. DD 1.484 $ (Trend allein: +224 $/Monat, DD 1.673 $), 72 % Monate im Plus, jedes Jahr positiv.
  Iron Condor 30T und Strangle vergroessern den Drawdown. ironfly.py: Kosten 0,50 statt 0,30 $/oz -> PF 1,26 -> 1,12.

## Prop-Konto-Simulation (prop.py, prop2.py, prop3.py)
201 Konten (Start jede Woche 2021-2026), Eval max. 120 Tage, danach 180 Tage Funded. Regeln: +3.000 $ Ziel, 2.000 $ EOD-Verlustgrenze,
Konsistenz 30 % (MFFU) / 50 % (Lucid), Auszahlung MFFU ab 2.100 $ Puffer, Lucid ohne Puffer (Annahme), 90 % Anteil.
- Beste: Fib+Korb 30m, 250 $ je R: Lucid 57 % bestanden, 48 % mit Auszahlung, Ø 2.234 $ ausgezahlt je gestartetem Konto;
  MFFU 50 % / 31 % / 1.397 $. Hoehere Trefferquote (Fibonacci-Ziel 1R) schneidet schlechter ab. Tages-Gewinn-/Verluststopps ohne Wirkung.
- Nur Fibonacci (ohne Korb): deutlich schlechter (Lucid 400 $: 40 % bestanden, Ø 808 $).
