# Nachtforschung 19./20.11.2026 (bis ca. 06:00 Berlin = 05:00 UTC)

Auftrag des Nutzers: viele Kombinationen testen (ICT-Bausteine aus LuxAlgo "ICT Concepts" als Key-Level, bekannte Indikatoren, eigene Ideen
aus Marktanalyse), Ziel **jede Woche eine Auszahlung**. Zwei Richtungen: **MFFU Builder 50K** (CME-Futures) und **live Vantage mit 300 EUR**.
Nicht stoppen; jede Stunde weckt eine Routine die Sitzung. Ab 05:00 UTC: Morgenbericht schreiben, Routine abschalten.

## Regeln (Standard des Nutzers)
- Echte Ticks (Binance, ~12/2025-11/2026): Gold XAU, Silber XAG, Platin XPT, EUR/USDT, BTC; 1-s-Raster `daten/hf/<A>_1s.parquet` (r469, neu bauen falls weg).
- Mehrjahres-Gegenprobe: HistData 1-Min 2018-2026 `daten/histdata/{XAUUSD,NSXUSD,EURUSD}.parquet` (nacht/histdata_laden2.py).
- Lernen 2/3 / Test 1/3, Zufallskontrolle (Richtung), danach Walk-Forward + Permutation; PF > 1; Kosten konservativ.
- Keine selbst-findenden pgrep/pkill (PID-basiert), Speicher: grosse Laeufe nacheinander.
- Commit-Footer: Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com> / Claude-Session: https://claude.ai/code/session_013DmwdFTrkYuff9tK3M4yhY; push nur auf claude/pensive-gauss-geekvj.

## MFFU Builder 50K (Stand Webseite 19.11.2026)
Eval: Ziel +3.000 $, MLL 2.000 $ EOD-nachlaufend (stoppt bei +100 $), Tagesverlust 1.000 $ (weiche Pause), keine Konsistenz, max 40 Micros, nichts ueber Nacht.
Sim-Funded: Start 0, MLL 2.000 $; Puffer 2.100 $ vor erster Auszahlung; dann je >= 500 $ (max 2.000 $) alle 48 h, >= 2 Handelstage je Zyklus,
Konsistenz 50 % (bester Tag <= 50 % des Zyklusgewinns), 80/20; nach 5 Auszahlungen Live (taeglich, min 250 $).

## Vantage 300 EUR (Annahmen, Webseite blockiert)
Standard-STP: XAUUSD Spread ~0,30 $ (= 30 $/Lot), keine Kommission, Mindestlot 0,01 (= 1 oz, 1 $ je 1 $ Bewegung), Hebel bis 1:500 (international).
EURUSD ~1,2 Pip, XAGUSD ~0,03, BTCUSD ~20-30 $. Auszahlung woechentlich angenommen (Gewinn ueber Startkapital).

## Erledigt
- r481 ICT-Raster (6 Einstiege x 5 Killzones x Trend x 1/2/3R x 5m/15m) auf Ticks: Gold 8/282, Silber 14/267, EUR 3/239, Platin 0, BTC 0
  (PF L>1,1, T>1,1, p<=0,05). Familien: Gold Asien+Trend (MSS/FVG/Sweep), Silber VI-Ruecklauf 15m, FVG-Ruecklauf 15m+Trend, EUR FVG LondonClose 5m.
  Nur ~1 Trade/Woche je Variante, Wochen im Plus 30-56 % -> fuer woechentliche Auszahlung Portfolio noetig.

## Offen (der Reihe nach)
1. [ ] r482: Kandidaten aus r481 robust? Nachbarschaft (Stop-Puffer, Pivot-Laenge 3/5/7, Gueltigkeit), Walk-Forward je Monat, Zufall 200x.
2. [ ] r483: Bekannte Indikatoren als Filter/Einstieg (RSI, MACD, Bollinger, Supertrend, ADX, VWAP, Donchian, EMA-Kreuz, Sitzungs-ORB, Asien-Range,
       Vortageshoch/-tief) auf Ticks, gleiche Pruefung.
3. [ ] r484: Echte "Malaysian SnR" (A-/V-Level aus Schlusskursen an Wendepunkten, Gap-Level, frische/unberuehrte Level) als Key-Level: Abpraller/Bruch.
4. [ ] r485: Portfolio aus den robusten Bausteinen ueber alle Maerkte -> Trades/Woche, Anteil Wochen im Plus.
5. [ ] r486: MFFU-Builder-Simulation (Eval + Funded-Zyklen 48 h) fuer das Portfolio und fuer bekannte MNQ-Strategien (Sitzungsplan-Trades r252_trades.pkl,
       Hochzonen-Dip ueber NSXUSD-Ersatz) -> Wochen mit Auszahlung, Kosten der Evals, Netto/Monat.
6. [ ] r487: Vantage-300-EUR-Simulation (Mindestlot, Risiko je Trade, woechentliche Entnahme, Ruin-Wahrscheinlichkeit).
7. [ ] r488: Mehrjahres-Gegenprobe der besten Kandidaten auf HistData 2018-2026.
8. [ ] Morgenbericht (Deutsch) + Lernprotokoll + Commit/Push.

## Fortschritts-Log
- 21:57 Berlin: Plan angelegt, r481 fertig.
