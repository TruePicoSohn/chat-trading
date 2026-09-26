# Nacht-Forschung 24./25.09.2026

Alle Tests: 1m-Daten Sep 2021 - Sep 2026, Einstieg naechste Minute + 1 Tick, Stop vor Ziel, 1,24 $ Gebuehr, Tagesschluss 16:10 NY.
IS = bis 2023, OOS = ab 2024. Skripte in `backtest/nacht/`.

## Runde 1 - Zeit- und Kalender-Effekte (r1.py, r3.py)
Quelle der Ideen: Intraday-Momentum (erste vs. letzte halbe Stunde), Nacht-Effekt, Monatswechsel, Wochentag, Pre-FOMC-Drift.
- Gold: nichts Belastbares (Intraday-Momentum eher negativ, Wochentage t < 1,3).
- MNQ/ES: Montag Long (So 18:00 -> Mo 16:00) t = 3,4 / 3,2, aber 2021/22 negativ -> vermutlich Bullenmarkt-Effekt.
- MNQ/ES: Pre-FOMC Long (18:00 -> 13:55) t ~ 2, nur 40 Faelle, 2021 und 2026 negativ.
- Rohoel: nichts.

## Runde 2/4 - Klassische Ausbrueche (r2.py, r4.py)
Crabel (Ausbruch aus der Vortagesspanne nach engem Tag NR7/NR4/Innenstab), Williams-Vola-Ausbruch, Asien-Spanne.
- **Crabel + Trendfilter (5 Trendsignale 60m, symmetrisch) auf Gold ist sehr robust:**
  144 Varianten mit Trend >= 3: 99 % PF > 1, **100 % auch ab 2024 PF > 1**, Median-PF 1,69 (IS 1,61 / OOS 1,81).
  Median-PF steigt mit der Trendschwelle: ohne 1,16 | >=1 1,39 | >=3 1,61 | >=5 1,92.
- Rohoel (MCL): schwaecher, nur Fenster 08-12 Uhr stark (Median 1,68), sonst ~1,0.
- MNQ/ES: Crabel versagt (Aktienindizes kehren intraday um).
- Gewaehlt: Gold NR7-oder-Innenstab, 00-14 Uhr, Stop andere Vortagesseite, Trend >= 3, Ziel 2R: 105 Trades, **Trefferquote 66 %, PF 2,50**, DD 3,5 R, jedes Jahr +.
  Rohoel NR7-oder-Innenstab, 08-12 Uhr, Stop Spannenmitte, Trend >= 3, Ziel 2R: 108 Trades, PF 1,98.

## Runde 5/6 - Kombination und Prop-Simulation (r5.py, r6.py)
201 Konten (Start jede Woche), Eval max. 180 Tage, 6 Monate Funded, ganze Kontrakte (max. 5 je Markt), Lucid 50 % / MFFU 30 % Konsistenz.

| Strategie | Modus | Risiko | Firma | Trefferq. | bestanden | geplatzt | mit Auszahlung | Ø ausgezahlt/Konto |
|---|---|---|---|---|---|---|---|---|
| Crabel Gold + Crabel Oel | min. 1 Kt | 750 $ | Lucid | **61 %** | **82 %** | **8 %** | 76 % | 2.667 $ |
| Fib+Korb + Crabel Oel | auslassen | 250 $ | Lucid | 45 % | 79 % | 17 % | 73 % | 2.850 $ |
| Crabel+Fib+Korb + Crabel Oel | min. 1 Kt | 350 $ | Lucid | 46 % | 72 % | 28 % | 69 % | 3.440 $ |
| Fib+Korb (bisher) | min. 1 Kt | 250 $ | Lucid | 45 % | 62 % | 32 % | 57 % | 2.076 $ |

- Nur Crabel (Gold + Oel): wenige Trades (~3,5/Monat), Eval dauert im Median ~97 Handelstage, aber sehr selten geplatzt.
- Vorsicht: Rohoel-Teil ist teilweise aus den besten Varianten gewaehlt; Gold-Crabel ist der robuste Kern.

## Runde 7-9 - Crabel fuer Prop-Konten, Robustheit (r7.py, r8.py, r9.py)
- **Robustheit:** Crabel funktioniert mit jedem getesteten Trendfilter (5-Signal-Trend, Tages-SMA20/50, 20-Tage-Momentum, 4h-EMA50):
  alle 24 Varianten PF > 1 (Gold 1,34-2,50, Oel 1,09-1,76), sogar ohne Filter 1,17-1,34. Kein Zufallsfund.
- COMEX-Eroeffnungsausbruch nur an engen Tagen (NR7/Innenstab) + Trend >= 3: 64 Trades, WR 52 %, PF 1,89 (IS 2,15 / OOS 1,69).
- Prop-Simulation, ganze Kontrakte, max. 10 je Markt, mind. 1:

| Portfolio | Risiko | Firma | Trades/Monat | Trefferq. | bestanden | geplatzt | mit Auszahlung | Ø ausgezahlt/Konto |
|---|---|---|---|---|---|---|---|---|
| Crabel Gold + Oel | 750 $ | Lucid | 3,6 | 61 % | 90 % | 10 % | 85 % | 3.499 $ |
| **Crabel Gold + Oel** | **1.000 $** | **Lucid** | 3,6 | 61 % | **90 %** | **10 %** | **89 %** | **4.746 $** |
| Crabel Gold + Oel + ORB enge Tage | 750 $ | Lucid | 4,6 | 58 % | 91 % | 9 % | 87 % | 4.244 $ |
| Crabel Gold + Oel | 1.000 $ | MFFU | 3,6 | 61 % | 89 % | 10 % | 73 % | 2.612 $ |

"Risiko" ist die Obergrenze je Trade; durch max. 10 Kontrakte ist das echte Risiko oft kleiner.
Eval dauert bei Lucid im Median 60-80 Handelstage (wenige Trades), bei MFFU wegen 30 %-Konsistenz ~130.

## Zwischenfazit
Beste Kandidaten fuer Prop-Konten: **Crabel (Ausbruch nach engem Tag) mit Trendfilter auf Gold und Rohoel**,
optional plus COMEX-Ausbruch nur an engen Tagen. Hohe Trefferquote (~60 %), kleiner Drawdown, jedes Jahr positiv.
Noch kein Pine - erst nach Freigabe.

## Runde 10/11 - Crabel-Erweiterungen (r10.py, r11.py)
- Je enger der Vortag, desto besser: Gold Spanne < 0,6 x ATR20: 67 Trades, WR 75 %, PF 3,48 (IS 3,80 / OOS 3,30).
  NR7 oder Innenstab oder < 0,6 ATR: 120 Trades, WR 68 %, PF 2,70 (IS 2,69 / OOS 2,70).
- Einstieg auch am 2. Tag: mehr Trades, aber PF nur 1,6-1,8 und in der Prop-Simulation schlechter.
- Prop-Simulation: die Erweiterungen schlagen das Original (Crabel Gold + Oel, NR7/Innenstab) nicht -> Original bleibt Empfehlung.

## Runde 12/13 - "Enger Vortag" als gemeinsamer Filter (r12.py, r13.py)
Enger Vortag = NR7 oder Innenstab (Vola-Kontraktion). Wirkung auf die bisherigen Gold-Strategien:

| Strategie | alle Tage | nach engem Vortag | sonst |
|---|---|---|---|
| Fibonacci 30m | PF 1,25 (548) | **PF 1,66** (139) | 1,16 / weiter Vortag 1,01 |
| COMEX-Ausbruch Trend 5/5 | PF 1,60 (129) | **PF 2,22** (45), WR 58 % | 0,85 |
| Korb-Trades | PF 1,25 | 1,33 | weiter Vortag 1,64 (Korb mag Trendtage) |

**Paket "enger Vortag"** (Crabel Gold + Crabel Oel + COMEX-Ausbruch eng + Fibonacci eng), ~7 Trades/Monat, WR 57 %:

| Risiko je Trade | Firma | bestanden | geplatzt | mit Auszahlung | Ø ausgezahlt/Konto |
|---|---|---|---|---|---|
| **500 $** | **Lucid** | **97 %** | **3 %** | **96 %** | **5.233 $** |
| 500 $ | MFFU | 87 % | 3 % | 85 % | 3.054 $ |
| 750 $ | Lucid | 85 % | 15 % | 80 % | 4.659 $ |

Vorsicht: Die drei Gold-Teile laufen in der Simulation unabhaengig nebeneinander (in der Praxis ggf. gleichzeitige Positionen);
der Filter "enger Vortag" wurde nach Sichtung der Ergebnisse gewaehlt; Lucid-Auszahlungsregeln angenommen.

## Empfehlung fuer den Morgen
1. **Kandidat Nr. 1 fuer Prop:** Paket "enger Vortag" mit 500 $ Risiko je Trade bei Lucid (Backtest: 97 % bestanden, 3 % geplatzt).
2. Einfachere Alternative: nur Crabel Gold + Oel (3,5 Trades/Monat, WR 61 %, 90 % bestanden).
3. Vor Pine/EA: auf dein GO warten; dann als ein Skript mit "immer nur 1 Trade je Markt" bauen und das Paket mit dieser Regel nachtesten.

## Runde 14 - Paket realistisch mit nur 1 Gold-Position gleichzeitig (r14.py)
Gold-Teile nacheinander (Vorrang Crabel > COMEX eng > Fibonacci eng), Oel parallel: 221 Gold-Trades, PF 1,89, ~5,5 Trades/Monat, WR 57 %.

| Risiko je Trade | Firma | bestanden | geplatzt | mit Auszahlung | Ø ausgezahlt/Konto |
|---|---|---|---|---|---|
| 500 $ | Lucid | **95 %** | **5 %** | 91 % | 4.039 $ |
| 750 $ | Lucid | 91 % | 9 % | 89 % | **5.336 $** |
| 500 $ | MFFU | 87 % | 5 % | 80 % | 1.991 $ |
| 750 $ | MFFU | 81 % | 9 % | 81 % | 3.353 $ |

Die Empfehlung bleibt: Paket "enger Vortag" bei Lucid, 500-750 $ Risiko-Obergrenze je Trade, max. 10 Kontrakte.

## Runde 15 - Stabilitaet des Pakets (500 $ Risiko, 1 Gold-Position, Oel parallel)
- 329 Trades in 5 Jahren, **77 % der Monate im Plus**, jedes Jahr positiv:
  2021 (Q4) +2.066 | 2022 +13.344 | 2023 +6.323 | 2024 +4.017 | 2025 +10.521 | 2026 +7.052 $
- Laengste Verlustserie 8, laengste Gewinnserie 8. Schlechtester Monat -1.231 $, nur 3 Monate unter -1.000 $.
- Groesster Rueckgang ueber alles: 2.127 $ (knapp ueber der 2.000-$-Grenze -> Risiko 400-500 $ ist die Obergrenze fuer ein 50K-Konto).

## Runde 16 - Stresstest Ausfuehrung (r16.py)
Zusaetzlicher Schlupf je Seite (zu 1 Tick im Backtest), Paket 500 $:

| Extra-Schlupf | PF Gold / Oel | Lucid bestanden / geplatzt / Auszahlung | MFFU bestanden / Auszahlung |
|---|---|---|---|
| 0 | 1,89 / 1,98 | 95 % / 5 % / 91 % | 87 % / 80 % |
| +1 Tick | 1,81 / 1,89 | 89 % / 8 % / 85 % | 78 % / 68 % |
| +3 Ticks | 1,65 / 1,74 | 81 % / 9 % / 76 % | 61 % / 46 % |

Das Paket bleibt auch bei deutlich schlechterer Ausfuehrung profitabel.

## Nachtrag 25.09. - TradingView-Gegenprobe und Oel
- TradingView Gold 30m (Jan 2025 - Sep 2026): 69 Trades, WR 69,6 %, PF 3,03, +14.157 $, max. DD 896 $ -> bestaetigt den Backtest.
- TradingView Oel MCL 30m (gleicher Zeitraum): 26 Trades, WR 46 %, PF 1,15. Backtest ab 2025 (30m): PF 0,99 -> Oel ist seit 2025 schwach
  (je Jahr 1m: 2022 2,05 | 2023 1,72 | 2024 2,43 | 2025 2,24 | 2026 0,73).
- Prop (Lucid): nur Gold-Paket 500 $ -> 66 % bestanden, 14 % geplatzt, 20 % Zeitablauf (zu wenige Trades);
  Gold 750 $ + Oel mit halbem Risiko -> 91 % bestanden, 9 % geplatzt, 83 % Auszahlung. Oel bringt vor allem Handelsfrequenz.

## Runde 19 - Scalping nach ruhigem Vortag (r19.py)
1m-Scalps (EMA20-Ruecksetzer, Impulskerzen, kurze Eroeffnungsausbrueche 5/15 min, Ziel 1-2R), nur in Trendrichtung:
- Median-PF nach ruhigem Vortag: Gold 1,17 / Oel 1,30 - an anderen Tagen: 0,79 / 0,75.
- Nur kurze Eroeffnungsausbrueche funktionieren; Ruecksetzer und Impulskerzen bleiben unter 1.
- Beste Gold-Scalps (nach ruhigem Vortag, Trend >= 3): COMEX 15m-Spanne Ziel 1R: 53 Trades, WR 66 %, PF 1,62 (IS 1,70 / OOS 1,57), Haltedauer ~38 min;
  London (03:00) 15m-Spanne Ziel 1R: 43 Trades, WR 65 %, PF 1,67 (1,51 / 1,78), ~51 min.
- Oel: London 5m-Spanne Ziel 1R: WR 67 %, PF 1,75 (2,11 / 1,42), ~29 min.

## Runde 20 - Gold-Paket mit Scalps (r20.py), Oel mit halbem Risiko
| Gold-Teil | Gold-WR | PF | Lucid 750 $: bestanden / geplatzt | MFFU 750 $ |
|---|---|---|---|---|
| bisher: Crabel, COMEX 30m 3R, Fibonacci | 58 % | 1,89 | 91 % / 9 % | 67 % / 10 % |
| mit Scalps + Fibonacci | 61 % | 1,86 | 80 % / 20 % | 71 % / 20 % |
| **Crabel, COMEX-Scalp 15m 1R, London-Scalp 15m 1R** | **67 %** | **2,32** | **100 % / 0 %** | 80 % / 0 % |
Letzte Variante ist jetzt Standard im Skript `pine/gold-ruhetag-1m.pine` (Fibonacci optional, aus). Nachteil: ~2,3 Gold-Trades/Monat, Eval ~128 Tage.

## Runde 21-24 (25.09., tagsueber)
- **Swing-Fibonacci 1m (Einstieg 0,79, Stop 0,88, Ziel 0):** 4 Maerkte, 144 Varianten (Pivot 3/5/10, Mindestgroesse 4/8/15 ATR, Zeitfenster, Trend):
  nur 3 % PF > 1, Trefferquote ~11-12 % (Stop sehr eng, Ziel 8,8R entfernt), Median-PF 0,72-0,86. **Verworfen.**
- **Gold gegen Oel:** nicht gegenlaeufig. Korrelation 5/60 min ~0,01-0,02; Tagesrenditen je Jahr +0,04 / +0,40 / +0,05 / +0,23 / +0,11 / -0,26 (nur 2026 gegenlaeufig).
  Gold laeuft leicht mit Aktien (+0,18), Nasdaq/S&P fast identisch (0,95). **Hypothese verworfen.**
- **Vorlauf/Nachlauf:** kein Markt sagt einen anderen handelbar voraus (grosse 60-min-Bewegung in A -> B naechste Stunde: alle Varianten nach Kosten ~0 oder negativ).
- **Scalp-Management (dynamisches TP/SL), Gold nach ruhigem Vortag:** groesseres Ziel ist besser, Nachziehen/Break-even nicht.
  COMEX 15m: Ziel 1R avgR 0,20 (WR 66 %) -> Ziel 3R avgR 0,45 (WR 57 %, PF 2,00, IS 2,25 / OOS 1,87).
  Oel-Scalps London/COMEX ab 2024 unter 1 -> nur NYSE 15m bei Oel stabil.
- **Prop-Simulation Gold-Paket mit groesseren Scalp-Zielen** (Crabel + COMEX 15m + London 15m, Oel halbes Risiko, 750 $):
  | Ziele COMEX/London | Gold-WR | PF | Lucid bestanden / geplatzt / Ø ausgezahlt | MFFU bestanden |
  |---|---|---|---|---|
  | 1R / 1R (aktuelles Skript) | 67 % | 2,32 | 100 % / 0 % / 3.890 $ | 80 % |
  | **3R / 3R** | 64 % | **2,46** | 99 % / 0 % / **4.820 $** (Eval ~104 statt 128 Tage) | **89 %** |

## Runde 25/26 - breite Scalp-Suche Gold und erweitertes Paket
- Eroeffnungsspannen (Asien 20:00, London 03:00, COMEX 08:20, NYSE 09:30, 10:00) x 5/10/15/30 min x Ziel 1-3R x Trend 3/5:
  **in jeder Session ist "ruhiger Vortag" besser** (Median-PF ruhig 1,09-1,36 vs. alle Tage 0,86-1,00).
- Neu: **Asien 20:00 NY, 30-min-Spanne, Ziel 3R, Trend >= 3, ruhiger Vortag:** 39 Trades, PF 2,58 (IS 2,20 / OOS 2,98).
- Paket (1 Gold-Position, Oel 375 $, Gold 750 $):

| Gold-Teile | Trades/Monat | WR | PF | Lucid bestanden / geplatzt / Ø ausgezahlt | MFFU bestanden / Auszahlung |
|---|---|---|---|---|---|
| Crabel + COMEX 15m 3R + London 15m 3R | 2,3 | 64 % | 2,46 | 99 % / 0 % / 4.820 $ | 89 % / 76 % |
| + Asien 20:00 30m 3R | 2,8 | 58 % | 2,36 | **100 % / 0 % / 6.980 $** (~91 Tage) | 90 % / 78 % |
| + Asien + NYSE 15m 3R | 3,2 | 57 % | 2,21 | 99 % / 0 % / 6.459 $ (~81 Tage) | **95 % / 92 %** |
Jedes Jahr positiv (ausser 2021 Q4 ~0).

## Runde 27/28 - Video-Strategie Tim Flossbach (Teil 1 + 2)
Regeln: Spanne der ersten 4h-Kerze (18-22 bzw. 00-04 NY), NY-Session 09:30-12/16 auf 5m: Ausbruch aus der Spanne, danach 5m-Schluss
zurueck in der Spanne -> Gegenrichtung. RSI(14, 5m)-Filter aus Teil 2: Long RSI >= 37 (streng 50-60,5), Short RSI <= 60,5 (streng 37-50).
Liquidations-Heatmap nicht testbar (Krypto-Daten). Stop/Ziel fehlen im Video (Teil 3) -> getestet: Docht(+Puffer), Ziel Gegenseite/Mitte/2R.
- Ohne RSI: 384 Varianten, 16 % PF > 1 (Median Gold 0,78, Oel 0,87, S&P 0,90, Nasdaq 0,96).
- Mit RSI: 20 % PF > 1, RSI hebt den Median kaum (0,87 -> 0,89).
- Einziger Lichtblick **Nasdaq (MNQ)**: RSI streng, Ziel Gegenseite: 277 Trades, WR 60 %, PF 1,28 (IS 1,38 / OOS 1,21);
  mit ruhigem Vortag, Ziel Mitte: 82 Trades, **WR 82 %**, PF 1,37 (1,25 / 1,44). Passt dazu, dass Aktienindizes intraday eher umkehren.
- Auf Gold funktioniert die Strategie nicht.

## Runde 29-31 - mehr Trades und schnellere Auszahlung (r29-r31.py)
Breite Suche: Tagesfilter (ruhig = NR7|Innenstab, NR4|Innenstab, Spanne unter 10-Tage-Schnitt, alle Tage) x Trend >= 2/3 x Sessions x Ziel 1-3R,
Maerkte Gold, Oel, MNQ, ES (als MES). Stabil (IS und OOS PF > 1,15, mind. 60 Trades) u. a.:
- Gold Crabel, Trend >= 3: ruhig 105 Tr. PF 2,50 | unter Schnitt 252 Tr. PF 1,79 | alle Tage 419 Tr. PF 1,46 (IS 1,42 / OOS 1,48)
- Gold COMEX 15m 3R und Asien 30m 3R mit Trend >= 2 (ruhig): PF 1,87 / 1,60
- MES NYSE 09:30 5-min-Spanne 3R, Trend >= 3, alle Tage: 150 Tr. PF 1,55 (1,47 / 1,64); Oel NYSE 5m 3R NR4: PF 1,79
Prop (Gold-Risiko X, Oel/MES halbes Risiko, 1 Position je Markt, 250 Tage Eval):
| Paket | Trades/Mon | PF | Lucid bestanden / geplatzt / Tage / Ø ausgezahlt |
|---|---|---|---|
| jetzt (Gold ruhig + Oel), 750 $ | 4,2 | 2,00 | 90 % / 0 % / 95 / 5.503 $ |
| Gold locker + Oel2 + MES 5m, 500 $ | 11,5 | 1,61 | 73 % / 27 % / 37 / 4.936 $ |
| Gold locker + Oel2 + MES 5m, 450 $ | 11,5 | 1,61 | 79 % / 21 % / 45 / 4.714 $ |
| Gold alle Tage + Oel2 + MES, 250 $ | 14,2 | 1,54 | 86 % / 9 % / 85 / 3.900 $ |
Mehr Trades = schneller bestanden, aber deutlich mehr geplatzte Konten (niedrigerer PF). Kleineres Risiko hilft wenig, weil oft schon 1 Kontrakt ueber dem Risiko liegt.

## Runde 32 - Eval schnell, danach Funded ruhig (r32.py)
Handelstage (Mo-Fr), 250 Tage Eval, 180 Tage Funded, 201 Starts. "Funded geplatzt" = Anteil der bestandenen Konten, die im Funded-Halbjahr platzen.
| Variante (Lucid) | bestanden / geplatzt | Tage Eval | 1. Auszahlung ab Start | Funded geplatzt | Ø ausgezahlt |
|---|---|---|---|---|---|
| nur ruhig 750 $ | 90 % / 0 % | 95 | 139 | 31 % | 5.503 $ |
| nur schnell 450 $ | 79 % / 21 % | 45 | **60** | 85 % | 4.714 $ |
| Eval schnell 450 -> Funded ruhig 750 | 79 % / 21 % | 45 | 85 | **18 %** | 3.850 $ |
| Eval schnell 450 -> Funded ruhig 500 | 79 % / 21 % | 45 | 82 | 0 % | 2.981 $ |
MFFU jeweils schwaecher (30-%-Konsistenz, 2.100 $ Puffer): ruhig 1.781 $, schnell 3.030 $, gemischt 2.640 $.

## Runde 33 - woechentliche Auszahlung (r33.py)
Regeln (Stand 09/2026, laut Anbieter-Hilfeseiten/Vergleichsseiten): MFFU Rapid Auszahlung taeglich moeglich, sobald Kontostand > 2.100 $ Puffer, min. 500 $;
Lucid Flex: je Zyklus 5 Gewinntage >= 150 $ (50K), max. 50 % / 2.000 $ je Auszahlung, min. 500 $.
Funded-Simulation 26 Wochen, MFFU: jeden Freitag alles ueber 2.100 $ abheben (wenn >= 500 $).
| Paket, Risiko | Wochen im Plus | Wochen >= 500 $ | Wochen MIT Auszahlung (MFFU) | Auszahlungen in 6 Mon. | Funded geplatzt | Ø ausgezahlt 6 Mon. |
|---|---|---|---|---|---|---|
| ruhig 750 | 37 % | 18 % | 9 % | 2,3 | 15 % | 2.599 $ |
| schnell 450 | 53 % | 31 % | 15 % | 3,9 | 43 % | 3.593 $ |
| schnell 750 | 52 % | 37 % | 14 % | 3,6 | 81 % | 4.429 $ |
| alle Tage 750 | 54 % | 38 % | 14 % | 3,8 | 78 % | 4.365 $ |
Woechentliche Auszahlung ist mit keinem Paket realistisch: selbst das schnellste zahlt nur in ~15 % der Wochen aus (etwa alle 6-7 Wochen).

## Nachtrag - Zweitmarkt neben Gold: Oel, MES oder MNQ? (Gold ruhig 750 $, Zweitmarkt halbes Risiko)
| Paket | Lucid bestanden / geplatzt / Tage / Ø ausgezahlt | MFFU bestanden / Ø ausgezahlt |
|---|---|---|
| Gold + Oel (Crabel) | 90 % / 0 % / 95 / 5.503 $ | 75 % / 1.781 $ |
| Gold + MES NYSE 5m 3R | 86 % / 14 % / 60 / 6.762 $ | 84 % / 4.555 $ |
| Gold + MNQ NYSE 5m 3R | 63 % / 37 % / 50 / 4.175 $ | 59 % / 2.472 $ |
| nur Gold | 81 % / 15 % / 84 / 4.749 $ | 74 % / 2.142 $ |
PF je Jahr 2022-2026: MES 5m 2,46/0,92/1,50/2,01/1,41 | MNQ 5m 1,37/0,88/1,79/1,44/2,16 | Oel Crabel (Seiten-Stop) 1,17/0,97/1,53/0,97/1,26.
MNQ schwankt staerker als MES (gleiche Richtung, Korrelation 0,95) -> wenn Aktienindex, dann MES statt MNQ.

## Runde 34 - neue 1m-Scalps und mitgezogener Stop (r34.py)
Signale: Eroeffnungsspannen (6 Sessions), Donchian-30-Ausbruch (Stop 15-Kerzen-Extrem), VWAP-Ruecksetzer, 5m-Innenkerzen-Ausbruch;
Maerkte Gold, Oel, MES, MNQ; Filter Trend >= 3 / ohne, ruhiger Vortag / alle Tage.
15 Ausstiege: festes Ziel 1/2/3R, Break-even ab 0,5/1R, R-Trailing (ab 0,5/1R, Abstand 0,5-1R), Kerzen-Trailing (3/5/10 Kerzen), Zeitlimit.
- **Mitziehen hilft im Median nicht:** Median-PF festes 3R 0,94 / 2R 0,92, alle Trailing-/Break-even-Varianten 0,78-0,87.
  Trailing erhoeht die Trefferquote (Gold COMEX ruhig: 3R 57 % -> Kerzen-3-Trailing 72 %), halbiert aber den Ertrag je Trade (0,46R -> 0,19R).
- **Neue Signale scheitern:** Donchian, VWAP-Ruecksetzer, Innenkerze: Median-PF 0,69-0,94, keine stabile Variante (bestes Gold Donchian ruhig 3R PF 1,21, IS 1,06).
- Einzige Ausnahme, wo Mitziehen hilft: Aktienindex nach NYSE-Eroeffnung (5-min-Spanne, Trend >= 3):
  MNQ Ziel 5R + BE ab 1R + Trailing ab 2R (Abstand 1R): PF 1,68 (IS 1,28 / OOS 2,13), alle 5 Jahre plus (festes 3R: 1,50);
  MES 3R + BE ab 1R: PF 1,63, alle 5 Jahre plus (festes 3R: 1,55).

## Runde 35 - neue Filter fuer Eroeffnungs-Scalps (r35.py, r35b.py, r35c.py)
14 Merkmale je Ausbruch: Trendwert, ruhiger Vortag, Spannenhoehe/ATR, Stop/ATR, relatives Volumen der Spanne, Bewegung seit 18:00,
Gap zum Vortagesschluss, Vortagesrichtung, Lage zur Vortagesspanne, Abstand zum VWAP, EMA200 und deren Steigung, Ausbruchskerze
(Schlusslage, Volumen), Minute nach Spannenende, Wochentag. 6 Sessions x 4 Maerkte x 4 Ausstiege.
- Automatische Filtersuche (Auswahl nur 2021-23, Pruefung 2024-26): Median-OOS-PF der gewaehlten Regeln 0,93 < ohne Filter 1,04 -> Ueberanpassung.
- Gepoolt ueber alle Maerkte/Sessions wirkt nur **ruhiger Vortag** in beiden Perioden (hebt den PF in 88 % der Gruppen). Alle anderen Merkmale: kein stabiler Effekt.
- MNQ NYSE 5m (5R + BE 1R + Trailing): Trend >= 3 154 Tr. PF 1,68 | Trend >= 2 und Gap in Ausbruchsrichtung 320 Tr. (5,3/Mon) PF 1,34 (IS 1,26 / OOS 1,41), jedes Jahr > 1 |
  Trend >= 1 und EMA200 steigt in Richtung 326 Tr. PF 1,29 (1,31 / 1,27) | Trend >= 2: 479 Tr. PF 1,25.
- MES NYSE 5m: nur Trend >= 3 funktioniert (PF 1,63); jede Lockerung faellt auf PF ~1,0.
Ergebnis: mehr Trades UND hoeherer PF gleichzeitig nicht gefunden; mehr Trades kosten immer PF.

## Runde 36 - Filtersuche nur auf neueren Daten (r36.py)
Schema A: Auswahl 01/2024-06/2025, Pruefung 07/2025-09/2026. Schema B (umgekehrt): Auswahl 2024-2026, Pruefung 2021-2023.
- A: Median-Pruef-PF der gewaehlten Regeln 0,90 (ohne Filter 1,08); nur 41 % halten. B: 0,92 (ohne 0,97); 52 % halten.
- Auch auf neueren Daten gewaehlte Filter sind meist Zufall. Kandidaten mit Pruef-PF >= 1,3 ueber alle Jahre (r37.py):
  Gold 10:00 15m, Gap in Richtung + Ausbruch ab 3. Minute, 3R: 416 Tr. PF 1,17 (2022 0,62 / 2025 1,93) -> nur neuere Jahre gut, verworfen;
  MNQ Asien 20:00 30m, Nacht in Richtung: 573 Tr. PF 1,15 (2021-23 unter 1) -> verworfen.

## Runde 37 - Prop: Gold ruhig + MNQ (r37.py)
| Paket | Trades/Mon | Lucid 500 $: bestanden / geplatzt / Tage / 1. Ausz. ab Start / Ø | Lucid 750 $: bestanden / geplatzt / Ø | MFFU 750 $ Ø |
|---|---|---|---|---|
| Gold ruhig + Oel | 4,2 | 83 % / 0 % / 102 / 121 / 3.760 $ | 90 % / 0 % / 5.503 $ | 1.781 $ |
| Gold ruhig + MNQ T>=3 (Trailing) | 5,3 | 82 % / 15 % / 76 / 93 / 4.655 $ | 75 % / 22 % / 6.263 $ | 3.976 $ |
| Gold ruhig + MNQ T>=2+Gap (Trailing) | 8,1 | 76 % / 24 % / 66 / 84 / 4.784 $ | 75 % / 25 % / 6.555 $ | 3.914 $ |
| Gold ruhig + MES T>=3 (3R+BE1) | 5,3 | **93 % / 6 % / 80 / 98 / 5.490 $** | 87 % / 13 % / 6.344 $ | **4.054 $** |

## Runde 38 - Strategien aus Studien und Internet (r38.py)
Getestet auf Gold, Oel, MES, MNQ (1m, 5 Jahre), je ohne Filter / Trend mit / Trend gegen / ruhiger Vortag:
S1 Intraday-Momentum (Gao et al.: erste halbe Stunde -> letzte halbe Stunde), S2 Initial-Balance-Ausbruch 9:30-10:30 (tradethatswing, Gold),
S3 ORB 15m mit 5m-Schluss und Ziel 50 % der Spanne (tradethatswing, NQ), S4 Crabel Stretch, S5 Gap-Fill, S6 Sweep der Nachtspanne (ICT),
S7 Turtle Soup am Vortageshoch/-tief, S8 VWAP-2-Sigma-Umkehr.
- Verworfen (PF < 1 fast ueberall): Intraday-Momentum, Sweeps/Turtle Soup, VWAP-Umkehr; ORB 15m mit Ziel 50 % (74 % Treffer laut Quelle, hier Gold 0,92 / MNQ 1,07).
- **Gold-IB (Limit 25 % zurueck, Stop 60 % IB, Ziel IB-Rand + 50 %, IB 0,3-1,5 % vom Preis):** ohne jeden Filter 648 Trades (10,8/Mon), WR 52 %, PF 1,20,
  alle 5 Jahre plus (IS 1,26 / OOS 1,16). Robust, aber fuer Prop zu schwankend (allein 45 % bestanden / 49 % geplatzt; mit Gold ruhig: 60 % / 39 %).
- **MNQ-IB gleiche Regeln + Trend >= 3:** 132 Trades, WR 55 %, PF 1,61 (1,40 / 1,83), alle 5 Jahre plus.
- MNQ Gap-Fill nach ruhigem Vortag: 173 Tr. PF 1,49-1,53; Oel Stretch ruhig + Trend: 62 Tr. PF 1,89 (zu wenige Trades).

## Runde 39 - Prop mit neuen Bausteinen (r39.py) - NEUES BESTES PAKET
Gold ruhig (Crabel 2R + COMEX/London/Asien 3R) + MES NYSE-5m (Trend >= 3, 3R, BE ab 1R) + MNQ-IB (Trend >= 3); Index-Teile mit halbem Risiko:
| Paket, Gold-Risiko | Tr/Mon | Lucid bestanden / geplatzt / Funded geplatzt / Ø ausgezahlt | MFFU bestanden / Ø |
|---|---|---|---|
| Gold ruhig + Oel, 750 (bisher) | 4,2 | 90 % / 0 % / 31 % / 5.503 $ | 75 % / 1.781 $ |
| Gold ruhig + MES, 500 | 5,3 | 93 % / 6 % / 13 % / 5.490 $ | 89 % / 2.943 $ |
| **Gold ruhig + MES + MNQ-IB, 500** | **7,5** | **97 % / 3 % / 0 % / 5.989 $** | **94 % / 3.644 $** |
| Gold ruhig + MES + MNQ-IB, 400 | 7,5 | 98 % / 1 % / 0 % / 4.970 $ | 97 % / 2.899 $ |
| + Oel dazu, 500 | 8,9 | 94 % / 6 % / 0 % / 5.630 $ | 91 % / 3.527 $ |
Jahre (500 $): 2022 +14,2k | 2023 +6,6k | 2024 +4,2k | 2025 +14,7k | 2026 (bis Sep) +11,0k.
Mit Gold-IB dazu: mehr Trades (15-18/Mon), aber 26-50 % geplatzt -> nicht empfohlen.

## Runde 40 - Volumenprofile in Bloecken als Einstieg (r40.py)
Profile (POC, VAH, VAL 70 %, Hoch, Tief) je Tag / Woche / Monat / Jahr, jeweils des VORIGEN Blocks. Erste Beruehrung je Tag 03:00-15:00:
Abpraller (Beruehrung, Schluss wieder auf alter Seite) und Durchbruch (Schluss durch die Marke), Stop Marke + 0,1 Tages-ATR, Ziel 1/2/3R, 4 Maerkte.
- Median-PF: Abpraller 0,82-0,97, Durchbruch 0,77-0,92; nur 26 % der Varianten PF > 1, nur 10 % in beiden Zeitraeumen.
- Nach 2024-2026 ausgewaehlte Bestwerte (PF 2-2,5) waren 2021-2023 fast alle klar negativ (0,3-0,9) bei 20-30 Trades -> Zufall. Verworfen.

## Runde 41 - Indikatoren auf allen Zeitrahmen als Filter (r41.py)
15m/1h/4h/Tag/Woche: EMA20>50, EMA200, RSI, ADX, Bollinger, letzte Kerze; Profil-Lage Tag/Woche/Monat/Jahr; Platz bis naechste Marke.
- Nur 24 % der Filter helfen 2024-26 UND 2021-23; 32 % nur 2024-26.
- Robust: **MNQ-IB ohne Trendfilter + "ausserhalb der Wochen-Value-Area in Richtung"**: 290 Trades, PF 1,53 (21-23 1,34 / 24-26 1,71), jedes Jahr 1,29-2,22.
  MNQ-IB + "1h ueber EMA200 in Richtung": 427 Tr., PF 1,43 (1,45 / 1,42).
- Gold ruhig: "Woche Bollinger in Richtung" hebt PF in beiden Perioden (2,33 / 3,41), halbiert aber die Trades.

## Runde 42 - Volumenprofil als Ausstieg (r42.py)
Ziel = naechste Profil-Marke (alle / nur Tag / nur Woche / nur POC / nur VAH-VAL / nur Hoch-Tief), Mindestabstand 0,5-2R, mit/ohne Obergrenze.
Gold ruhig: fest 2,36 -> Marken 1,80-2,28 | MES: fest 1,55 -> 1,30-1,60 | MNQ-IB: fest 1,61 -> 1,03-1,62. Festes Ziel bleibt.

## Runde 43 - Prop mit MNQ-IB-Filter "Wochen-Value-Area" (r43.py)
| Paket Gold ruhig + MES + MNQ-IB, 500 $ | Tr/Mon | Lucid bestanden / geplatzt / Ø | MFFU bestanden / Ø |
|---|---|---|---|
| MNQ-IB Trend >= 3 (aktuell) | 7,5 | 97 % / 3 % / 5.989 $ | 94 % / 3.644 $ |
| MNQ-IB ausserhalb Wochen-VA | 10,1 | 92 % / 8 % / 6.539 $ | 92 % / 4.399 $ |
| MNQ-IB 1h ueber EMA200 | 12,4 | 89 % / 11 % / 4.878 $ | 89 % / 3.183 $ |

## Runde 44 - nur 2024-2026 (r44.py)
1.307 Kandidaten (Eroeffnungsspannen/Crabel aller Maerkte/Filter/Ziele + Strategien aus Studien/Internet mit Filtern).
Auswahl auf 01/2024-06/2025 (A), Kontrolle auf 07/2025-09/2026 (B):
- 224 Kandidaten mit PF >= 1,3 in A; davon nur 47 % in B PF > 1, Median-PF in B 0,98. Rangkorrelation A -> B: 0,12 (fast Zufall).
- **Top-20 nach A: PF A 2,50 -> B 0,78 (verliert Geld).**
- **Aktuelles Paket (5 Jahre robust ausgewaehlt): PF A 1,88 -> B 1,98 (haelt).** Gold Crabel ruhig: A 2,14 / B 2,57; MES: A 2,05 / B 1,27.
Fazit: Was nur in den letzten 1-2 Jahren gut war, sagt die naechsten Monate nicht voraus. Das Paket ist auch 2024-2026 das beste.

## Runde 45 - Value-Area-Filter auf alle Strategien/Maerkte (r45.py)
Filter "Kurs ausserhalb der Value Area (Vortag / Vorwoche / Vormonat) in Trade-Richtung" auf alle Eroeffnungsspannen, Crabel und Internet-Strategien, 4 Maerkte.
- Hilft in BEIDEN Zeitraeumen nur bei 4-52 % der Strategien (Woche: ~30 % in jedem Markt) - etwa Zufallsniveau (~25 %). Kein allgemeiner Vorteil.
- Treffer mit beiden PF > 1,2: u. a. Gold Asien 20:00 T>=3 unter Schnitt + Tages-VA (81 Tr., 2,04 / 1,69), Gold Crabel T>=2 NR4 + Monats-VA (96 Tr., 1,44 / 2,33),
  MNQ-IB + Wochen-VA (290 Tr., 1,34 / 1,71), Gold-IB + Monats-VA (220 Tr., 1,55 / 1,43).
- Vorsicht: bei so vielen Kombinationen sind einzelne Treffer auch durch Zufall zu erwarten.

## Runde 46 - Strategien hintereinander (1 Trade im ganzen Konto) vs. parallel (r46.py)
Hintereinander: alle Strategien aller Maerkte in einer Kette, nur 1 offene Position; nach Ausstieg naechstes Signal. Jeder Trade volles Risiko.
Parallel: 1 Position je Markt, Index/Oel halbes Risiko.
| Paket (Lucid) | Modus, Risiko | Tr/Mon | bestanden / geplatzt | Funded geplatzt | Ø ausgezahlt |
|---|---|---|---|---|---|
| Gold ruhig + MES + MNQ-IB(T3) | parallel 500 | 7,5 | 97 % / 3 % | 0 % | 5.989 $ |
| Gold ruhig + MES + MNQ-IB(T3) | hintereinander 300 | 6,5 | 89 % / 8 % | 0 % | 3.762 $ |
| Gold ruhig + MES + MNQ-IB(T3) | hintereinander 500 | 6,5 | 79 % / 21 % | 49 % | 5.513 $ |
| Gold ruhig + MES + MNQ-IB(VA) | parallel 500 | 10,1 | 92 % / 8 % | 0 % | **6.539 $** |
| Gold ruhig + MES + MNQ-IB(VA) | hintereinander 300 | 9,1 | 92 % / 8 % | 0 % | 4.811 $ |
| + Oel + Gold-IB + MNQ-IB(VA) | hintereinander 300 | 18,0 | 87 % / 13 % | 27 % | 4.463 $ |
Hintereinander verliert 10-15 % der Trades (Signal waehrend offener Position) und bringt kein besseres Ergebnis; mehr Strategien in der Kette
(Gold-IB, Oel) erhoehen die Trades auf 16-18/Mon, aber auch die geplatzten Konten. Parallel mit halbem Index-Risiko bleibt am besten.

## Runde 47 - Bots parallel (je Strategie ein Bot, ein Bot je Symbol, ein Prop-Konto) (r47.py)
Bots (5 Jahre): Gold ruhig 2,8/Mon PF 2,36 | Gold-IB Monats-VA 3,7 PF 1,48 | MES NYSE 5m 2,5 PF 1,63 | MES NYSE 15m (T3, Spanne unter Schnitt) 1,8 PF 1,69 |
MNQ-IB Wochen-VA 4,8 PF 1,53 | MNQ-IB Trend 2,2 PF 1,61 | MNQ Gap-Fill ruhig 2,9 PF 1,53 | MNQ London 30m 1,7 PF 1,64 | Oel Crabel 1,5 PF 1,23.
Alle Kombinationen (max. 1 Bot je MGC/ES/MNQ/MCL), gleiches Risiko je Bot 250/350/500 $. Beste (Lucid, geplatzt <= 10 %):
| Bots | Risiko je Bot | Tr/Mon | bestanden / geplatzt | Tage Eval | 1. Auszahlung ab Start | Ø ausgezahlt |
|---|---|---|---|---|---|---|
| Gold ruhig + MES 15m + MNQ Gap-Fill | 350 | 7,4 | 97 % / 2 % | 76 | 91 | 5.962 $ |
| Gold ruhig + MES 5m + MNQ London 30m + Oel | 250 | 8,5 | 100 % / 0 % | 79 | 103 | 5.204 $ |
| Gold ruhig + MES 15m + MNQ-IB Trend + Oel | 350 | 8,2 | 100 % / 0 % | 82 | 103 | 4.925 $ |
| Gold ruhig + MES 5m + MNQ-IB Wochen-VA | 250 | 10,1 | 92 % / 8 % | 87 | 114 | 4.759 $ |
| zum Vergleich: Gold 500 + MES 5m 250 + MNQ-IB Wochen-VA 250 (Runde 43) | gemischt | 10,1 | 92 % / 8 % | 71 | 96 | 6.539 $ |
MFFU: bestes Gold + MES 15m + MNQ Gap-Fill (350 $) 4.175 $.
Mehr Bots = mehr Trades und ruhigere Kurve (0 % geplatzt moeglich); die 1. Auszahlung kommt trotzdem erst nach ~90-115 Handelstagen (Eval + Auszahlungsregeln).

## Runde 48 - Zeit-Bots (Asien 18-02 / London 02-08 / New York 08-16:10 NY) je Symbol (r48.py)
13 Bots: Gold Asien 20:00, Gold Asien 18:00 60m, Gold London, Gold Crabel, Gold COMEX, Gold-IB Monats-VA, MES NYSE 5m, MES NYSE 15m,
MNQ London 30m, MNQ-IB Wochen-VA, MNQ Gap-Fill, Oel Asien 18:00 60m, Oel Crabel. Bots desselben Symbols laufen hintereinander
(Broker-Netting; 192 Signale blockiert). Keine robusten Kandidaten fuer Gold London (ausser Paket), MES/MNQ Asien, MES London.
| Variante (Lucid) | Risiko je Bot | Tr/Mon | bestanden / geplatzt | Funded geplatzt | Tage Eval | 1. Ausz. ab Start | Ø ausgezahlt |
|---|---|---|---|---|---|---|---|
| **alle 13 Zeit-Bots** | **150** | **21,5** | **100 % / 0 %** | **0 %** | 92 | 118 | **6.324 $** (MFFU 4.444 $) |
| alle 13 Zeit-Bots | 200 | 21,5 | 89 % / 11 % | 39 % | 64 | 80 | 6.305 $ |
| Gold 500 + MES 5m 250 + MNQ-IB VA 250 (bisher) | gemischt | 10,1 | 92 % / 8 % | 0 % | 74 | 93 | 6.806 $ |
| nur Gold, 6 Zeit-Bots | 250 | 6,9 | 84 % / 0 % | 10 % | 97 | 119 | 3.007 $ |
Viele Bots mit kleinem Risiko: doppelt so viele Trades, 0 % geplatzt, gleich viel Geld; hoeheres Risiko macht es schneller, aber unsicherer.
Hinweis: bei 150 $ ist oft schon 1 Kontrakt ueber dem Risiko (mind. 1 Kontrakt) - echtes Risiko je Trade teils hoeher.

## Runde 49 - schneller zur Auszahlung: Risiko-Regeln mit den 13 Zeit-Bots (r49.py)
Realistischere Auszahlung: Lucid Flex 5 Gewinntage >= 150 $ je Zyklus, max. 50 % bzw. 2.000 $ je Auszahlung; MFFU Rapid taeglich ueber 2.100 $ Puffer.
Funded 6 Monate. "Dynamisch x %" = Risiko je Bot = x % des Abstands zur Verlustgrenze (Kontostand minus EOD-Grenze), in Grenzen.
| Regel (Lucid) | bestanden / geplatzt | Tage Eval | 1. Auszahlung (Handelstag ab Start) | Ø ausgezahlt |
|---|---|---|---|---|
| fest 150 $ | 100 % / 0 % | 88 | 134 | 3.439 $ |
| **dynamisch 15 % Eval / 8 % Funded (100-400 $)** | **100 % / 0 %** | **55** | **97** | **3.536 $** |
| dynamisch 20 % / 12 % | 85 % / 15 % | 40 | 71 | 3.458 $ |
| Eval 300 fest -> Funded 150 | 77 % / 23 % | 32 | 71 | 2.367 $ |
| fest 200 $ | 89 % / 11 % | 61 | 86 | 3.746 $ |
Tagesstopp 600 $ / Tagesdeckel 1.400 $: praktisch ohne Wirkung. MFFU: dynamisch 15/8 % 100 % / 0 %, 1. Auszahlung Tag 129 (fest 150: 158).
Erkenntnis: Risiko an den Abstand zur Verlustgrenze koppeln bringt die 1. Auszahlung ~37 Handelstage (~1,7 Monate) frueher, ohne mehr geplatzte Konten.

## Runde 50 - monatliche Auszahlung: Konten-Pipeline (r50.py)
13 Zeit-Bots, dynamisches Risiko 15 % / 8 %, realistische Auszahlungsregeln, Funded bis 12 Monate.
- EIN Lucid-Funded-Konto zahlt nach der 1. Auszahlung im Median alle 24 Handelstage aus (~monatlich; 75 %: 36 Tage). MFFU: Median 6 Tage (taeglich moeglich), aber erst nach 2.100 $ Puffer.
- Pipeline: jeden Monat ein neues Konto starten (Obergrenze gleichzeitiger Konten), nach Anlaufzeit:
| Firma | max. gleichzeitige Konten | Monate mit Auszahlung | Ø je Monat | Median je Monat |
|---|---|---|---|---|
| Lucid | 3 | 62 % | 1.455 $ | 899 $ |
| Lucid | 5 | 71 % | 2.510 $ | 1.747 $ |
| Lucid | 10 | 83 % | 4.862 $ | 2.582 $ |
| MFFU | 5 | 33 % | 2.125 $ | 0 $ |
| MFFU | 10 | 50 % | 3.911 $ | 458 $ |
Ohne Obergrenze (1 neues Konto/Monat, ~14 gleichzeitig): Lucid 84 % der Monate, Ø 7.055 $ (Eval-Gebuehr 140 $ angenommen).
Die allererste Auszahlung bleibt bei ~Monat 4-5 (Eval + 5 Gewinntage); danach ist monatliche Auszahlung realistisch.

## Runde 51 - seltene Strategien mit sehr hohem PF zusaetzlich (bis 20 Bots) (r51.py)
Streng (PF >= 2, beide Zeitraeume >= 1,5): nur Gold Asien NR4 (48 Tr., PF 2,28) und Gold Crabel NR4 (136 Tr., PF 2,10) - Varianten schon vorhandener
Gold-Bots, zusaetzlich eingebaut schlechter (9 % geplatzt statt 0 %, gleiche Zeiten -> doppelte/blockierte Signale).
Lockerer (PF >= 1,8, beide >= 1,3): neue Oel-Bots Oel NYSE 5m ruhig 3R (55 Tr., PF 2,26), Oel Stretch ruhig+T>=3 (62 Tr., PF 1,89), Oel NYSE 15m ruhig 2R (61 Tr., PF 1,93).
| Variante (dyn. 15 %/8 %) | Bots | Tr/Mon | Lucid bestanden / geplatzt | 1. Auszahlung (Tag) | Ø ausgezahlt 12 Mon. | MFFU 1. Ausz. / Ø |
|---|---|---|---|---|---|---|
| 13 Zeit-Bots | 13 | 21,5 | 100 % / 0 % | 111 | 6.851 $ | 214 / 6.252 $ |
| + Oel NYSE 5m ruhig + Oel Stretch | 15 | 22,5 | 100 % / 0 % | **99** | **7.282 $** | 177 / 6.761 $ |
| Oel neu (NYSE 5m, Stretch, NYSE 15m, Asien; ohne Oel Crabel) | 15 | 21,9 | 100 % / 0 % | **92** | 7.148 $ | 160 / 6.792 $ |
| ohne Oel | 11 | 19,3 | 100 % / 0 % | 111 | 6.201 $ | 206 / 5.762 $ |

## Runde 52 - 20 Skripte? (r52.py)
| Variante (dyn. 15 %/8 %) | Bots | Tr/Mon | Lucid bestanden / geplatzt | 1. Auszahlung | Ø ausgezahlt 12 Mon. |
|---|---|---|---|---|---|
| 15 Bots in 4 Skripten (je Symbol hintereinander) | 15 | 21,9 | 100 % / 0 % | Tag 92 | 7.148 $ |
| 15 Bots als 15 eigene Skripte (theoretisch, jeder Bot eigene Position) | 15 | 26,2 | 96 % / 4 % | Tag 80 | 10.278 $ |
| 20 Bots in 4 Skripten | 20 | 22,6 | 100 % / 0 % | Tag 103 | 6.963 $ |
| 20 Bots als 20 eigene Skripte (theoretisch) | 20 | 31,3 | 62 % / 37 % | Tag 60 | 6.702 $ |
- Die 5 zusaetzlichen robusten Kandidaten sind Varianten vorhandener Bots (gleiche Session, anderer Tagesfilter) -> doppelte Trades,
  als eigene Skripte doppelt so grosse Positionen -> 37 % geplatzt. Echte neue Quellen gibt es in den 4 Maerkten nicht.
- "Eigene Skripte je Bot" ist auf einem Tradovate-Konto nicht moeglich (Verrechnung je Symbol). Die theoretische Obergrenze zeigt aber:
  die blockierten Signale (~4 Tr/Mon) kosten ~3.000 $ je Konto. Mehr Skripte lohnen nur mit weiteren Maerkten (neue Daten noetig).

## Runde 53 - Value-Area-Filter je nach Kerzengroesse des Profils (r53.py)
TradingView-Abgleich (Gold Zeit-Bots, 14.-25.09.2026): alle 4 Gold-IB-Trades bis 23.09. stimmen auf die Minute (Ein-/Ausstieg) mit dem Backtest ueberein;
2 Trades zusaetzlich, weil die Vormonats-Value-Area im Skript aus 60-min-Kerzen kam (VAL 4422 / VAH 4743 statt 4363 / 4681 aus 1-min).
| Profil aus | Gold-IB Vormonat PF (21-23 / 24-26) | MNQ-IB Vorwoche PF (21-23 / 24-26) |
|---|---|---|
| 1 min | 1,48 (1,55 / 1,43) | 1,53 (1,34 / 1,71) |
| 5 min | 1,47 (1,54 / 1,42) | 1,44 (1,37 / 1,50) |
| 15 min | 1,45 (1,55 / 1,38) | 1,46 (1,21 / 1,71) |
| 60 min | 1,38 (1,54 / 1,29) | 1,39 (1,21 / 1,56) |
Pine jetzt: Gold Vormonat aus 15-min-Daten, MNQ Vorwoche aus 1-min-Chartdaten. Der Filter reagiert empfindlich auf Details -> mit Vorsicht behandeln.

## Runde 54 - IFVG aus 3 Kerzen + CISD, Ziel 1:1 (Anfrage "Twotee", r54.py)
Regeln (Auslegung): Long = baerische FVG aus genau 3 Kerzen (hoch[3] < tief[1], Kerze 2 baerisch; keine gestapelte 4-Kerzen-Luecke),
erste Kerze, die ueber die Luecke schliesst (innerhalb 3 bzw. 10 Kerzen), muss bullisch sein und ueber der Eroeffnung (bzw. dem Hoch) der ersten
baerischen Kerze des Schubs schliessen (CISD). Einstieg Schluss, Stop unter dem Tief des Musters, Ziel 1:1. Short gespiegelt.
Gold, MNQ, MES, Oel auf 1m / 5m / 15m, alle Zeiten und nur NY 08-12: **PF 0,65-0,95 fast ueberall** (Trefferquote 44-51 % bei 1:1, nach Kosten
negativ); einzige Ausnahme Oel 15m NY mit Hoch/Tief-CISD 1,05 (334 Trades). Verworfen.
Nachtest (r54b.log): Inversion spaetestens nach 1 / 2 / 3 Kerzen, Ziel 1:1 und 2:1, alle Zeiten / NY 08-12: Median-PF 0,80 / 0,79 / 0,79,
nur 4 % der Varianten ueber 1 (bestes Oel 15m NY 2:1 PF 1,07, 2024-26 aber 0,85). Pine-Skript pine/ifvg-3kerzen.pine: Inversion max. 3 Kerzen.
Nachtest 2 (r54c.log): Inversionskerze mind. 1 / 1,5 / 2 x ATR(14) (Spanne oder Koerper): Median-PF 0,79 -> 0,79-0,83, praktisch ohne Wirkung.
Beste: Oel 15m NY 2:1 mit Spanne >= 2 ATR PF 1,26 (158 Tr.), aber 2021-23 1,90 / 2024-26 0,80 -> nicht stabil.

## Runde 55 - "Golden Vector Trend Orchestrator" (Supertrend 14/3,5 + EMA200 + ADX>=25 + DI) (r55.py)
Einstieg beim ersten Balken mit allen Bedingungen, Ausstieg bei Supertrend-Wechsel (ohne festen Stop/Ziel), 1 Kontrakt:
Gold 60m PF 1,24 (373 Tr., WR 38 %, 21-23 1,09 / 24-26 1,30) | Gold 15m mit Tagesschluss 1,14 | Gold 5m 0,96-0,98 | Gold 4h 1,08
MNQ 5m-60m 1,02-1,09, 4h 0,73 | MES 0,90-0,99, 4h 0,75. Schwacher Trendfolger, nur Gold 15m/60m leicht positiv.
Pine v6: pine/gvto-v6.pine (Original-Logik + Tagesschluss, Stop an der Supertrend-Linie, Risiko-Kontrakte, Webhook).

## Runde 56-57: IFVG optimieren und eigene Filter
- r56: ~39.000 Einstellungen (Zeitrahmen 1/3/5/15m, Inversion nach 1-3 Kerzen, CISD, ATR-Filter, Ziel 0,3-2R, 7 Zeitfenster, Richtung) auf Gold und MNQ.
  Auswahl 2021-24, Pruefung 2025/26. Gold: nur 15 von 18.881 Kombis in beiden Zeitraeumen PF > 1,05 (Zufallsniveau). MNQ: Cluster "3m, nur Long, NY-Morgen, Ziel 0,5R" PF 1,3-1,4, WR 74 %, aber nur 3-5 Trades/Monat.
- r56b: Prop-Simulation dieser Kandidaten: zu wenig Trades - bei 150-250 $ Risiko kein Eval in 250 Tagen bestanden; bei 400 $ max. 29 % bestanden, ~300 $ je Konto.
- r57: 15 eigene Filter (EMA50/200, 60m-Trend, VWAP, Tagesoeffnung, Sweep Asia/London/Vortag, Discount/Premium, Volumen, Stop-Groesse, Kerzengroesse) einzeln und als Paare, Ziel 0,5-2R.
  Mit >= 5 Trades/Monat: keine Kombi in beiden Zeitraeumen PF >= 1,15. Bester Gold-Wert 2021-24 PF 1,00. Delta-Daten fehlen (buy/sell = 0).
- Fazit: IFVG bleibt verworfen.

## Runde 58: IFVG nur ab 2025 (Auswahl 2025, Pruefung 2026)
- r56x/r57x mit START=2025-01-01, GRENZE=2026-01-01. Viele Kombis halten 2025 UND 2026 (MGC 37, MNQ 63 mit PF >= 1,15 und >= 5 Trades/Monat).
- Beste: MNQ 15m, Inversion <= 3 Kerzen, CISD Eroeffnung, alle Zeiten, Koerper >= 1 ATR, nur Short, 0,57R: 2025 PF 1,58 / 2026 PF 1,88, WR 76 %, 6 Trades/Monat.
  Gold 15m, CISD Hoch/Tief, nur Long, 0,75R: 2025 PF 1,69 / 2026 PF 1,48, WR 67 %, 5 Trades/Monat.
- ABER: dieselben Einstellungen 2021-24 PF 0,67-0,86 (Verlust). Entweder neues Marktregime oder Zufall.
- r58 Prop-Kette 2025-26: Paket MNQ-Short + Gold-Long, 300 $ Risiko: 1 Eval, 16 Payouts, 7.853 $ (Lucid) / 12 Payouts, 6.382 $ (MFFU).

## Runde 59: 1m-IFVG mit Filtern aus hoeheren Zeitrahmen (Auswahl 2025, Pruefung 2026)
- HTF-Filter: EMA20/50 auf 5m/15m/60m/240m, Vortagesschluss, Tagesoeffnung, IFVG-Richtung 15m/60m, offene 15m/60m-FVG, RSI 60m, Sweep, Discount/Premium, Stop 1-3 ATR (~62.000 Kombis).
- Gold 1m: nur 1 Kombi haelt 2025 UND 2026 (PF >= 1,2, >= 8 Trades/Monat) - HTF-Filter helfen auf Gold nicht.
- MNQ 1m: 37 Kombis halten, fast alle ein Cluster: London 03-08 NY, nur Long, CISD Hoch/Tief, Ziel 2R, Trendfilter 15m/60m EMA20.
  Mit 60m-EMA20: 2025 PF 1,26 / 2026 PF 1,57, ca. 10 Trades/Monat, WR 43 %. Ohne Filter 2025 1,03 / 2026 1,26 -> Filter hebt PF um ~0,25.
  Aber 2021-24 auch mit Filter PF 0,73-1,03.
- Haeufigste Filter in robusten Kombis: EMA20 60m, EMA20 15m, EMA50 5m, RSI60 nicht ueberdehnt, in 60m-FVG.

## Runde 60: neue Daten 2025-09/2026 - Paket, neue Bots, IFVG (r60.py, r60b.py)
- 15-Zeit-Bot-Paket haelt auf neuen Daten: 12 von 15 Bots 2025 UND 2026 PF > 1 (schwach 2026: Gold Asien 18:00 60m 0,45, Gold London 0,73, Oel NYSE 15m 0,70, Oel NYSE 5m 0,91).
- Pool (1.183 Varianten), 2025 PF >= 1,5 und 2026 PF >= 1,3, Session noch nicht im Paket, dazu 2021-24 PF >= 1,1 (nicht nur neues Regime):
  MES Stretch 2R ruhig, MNQ NYSE 9:30 15m 3R T>=3, Oel London 03:00 15m 2R T>=3, MNQ US 10:00 15m 3R T>=3 unter Schnitt, Oel US 10:00 15m 3R T>=2 ruhig.
- Prop 2025-09/2026 (dyn. Risiko 15 %/8 %), Lucid: 15 Bots: 1 Eval, 21 Payouts, 23.217 $, 1. Payout Monat 3, Pipeline (1 Konto/Monat, max 5) 17/22 Monate mit Payout.
  15 + 5 neue: 1 Eval, 26 Payouts, 33.678 $, 1. Payout Monat 2, Pipeline 20/22 Monate. Mit 3 IFVG zusaetzlich: mehr geplatzte Konten (MFFU 3 Evals) -> IFVG nicht ins Paket.

## Runde 61: blockieren lange Trades spaetere Signale? (r61.py)
- Ueber alle 20 Bots enden ~30 % der Trades am Tagesschluss (meist im Gewinn, Ø +0,2 bis +1,5R), 40 % Stop, 27 % Ziel.
- Varianten (20 Bots, 5 Jahre / 2025-26, Lucid dyn. 15/8 %): wie bisher PF 1,48 / 1,64 | max. 60 min PF 1,24 | 120 min 1,31 | 240 min 1,34 |
  neues Signal ersetzt alten Trade 1,39 | ersetzen nur im Gewinn 1,41. Mehr Trades, aber weniger Geld und mehr geplatzte Konten -> wie bisher bleibt am besten.
- WICHTIG: ueber 5 Jahre verschlechtern MES Stretch (Lucid 70 % bestanden / 20 % geplatzt) und Oel London 03:00 (83 % / 17 %) das Paket;
  MNQ NYSE 15 leicht (96 % / 4 %). Nur MNQ US 10:00 und Oel US 10:00 verbessern es: 15 + 2x US 10:00 = 100 % / 0 %, Ø 7.699 $ (15 Bots: 7.148 $), ab 2025 25.367 $.
  Empfehlung: 17 Bots (MES Stretch, Oel London, MNQ NYSE 15 aus).

## Runde 62: bis Tagesschluss laufen lassen - alle Einstiege x Filter x Ausstiege (r62, r62b-d)
- 22.589 Kombis: 16 Einstiege je Markt (8 Eroeffnungsspannen, Crabel, Stretch, NEU Open-Drive 10:00/10:30/11:00, IFVG 15m) x Trend x Vortag x
  NEU-Filter (60m-EMA20, VWAP, Vortagesschluss) x 9 Ausstiege.
- Median-PF je Ausstieg: bis Schluss 1,06 | Trail 2R 1,05 | BE+Trail 1,5R 1,02 | 3R (bisher) 1,02 | BE bis Schluss 1,02 | 2R 1,01 | Kerzen-Trail 0,99.
  -> "bis Schluss" ist im Schnitt der beste Ausstieg; robuste Kombis (beide Zeitraeume PF >= 1,2) je Ausstieg 7-11 %.
- 862 robuste Kombis (PF 2021-24 und 2025/26 >= 1,3, >= 60 Trades, >= 4/5 Jahre plus). Neue Filter 60m-EMA20 / VWAP / Vortagesschluss oft dabei.
- Pakete (Lucid, 5 Jahre / ab 2025): A bisher 17 Bots 100 %/0 %, 7.699 $, ab 2025 25.367 $.
  C = A + 14 neue Zeiten (31 Bots, ~39 Tr/Mon): bei 15/8 % 28 % geplatzt; bei dyn. 6 %/4 % (50-200 $/50-150 $) 100 %/0 %, 9.333 $ (MFFU 100 %/0 %, 8.984 $), ab 2025 31.396 $.
  D = gleiche Zeiten ersetzt + neue: 6/4 % 100 %/0 %, 10.484 $ (MFFU 94 %/0 %). Schlank (A + 6 staerkste) nicht besser als A.

## Runde 63: individuelle SL/TP je Trade aus der Marktlage (r63, r63b-d)
- 13 Ausstiege je Kombi (7.968 Kombis): Ziel 0,5/0,75/1 Tages-ATR, Restplatz (erwartetes Tageshoch/-tief), Struktur (Vortag H/L/Schluss, Vorwoche H/L, sonst bis Schluss),
  Regime (Trend 5 -> bis Schluss, sonst 2R), Stop max. 0,3 Tages-ATR, Break-even.
- Median-PF: Ziel 1 Tages-ATR 1,07 | bis Schluss 1,06 | Stop 0,3 ATR + bis Schluss 1,06 | 0,75 ATR 1,06 | Restplatz 1,04 | Struktur 1,01 | 3R 1,01 | 2R 0,99 | Struktur+BE 0,97.
- 14 Ausbruch-Bots des Pakets einzeln (150 $ fest): 3R 53.679 $ (PF 1,68) -> Ziel 1 Tages-ATR 62.817 $ (PF 1,86), bis Schluss 60.939 $.
- ABER im Prop-Konto (17 Bots, dyn. 15/8 %): bisher 100 %/0 %, 7.699 $ | Ziel 1 Tages-ATR 83 %/17 % geplatzt, 7.492 $ | bis Schluss 84 %/16 %, 6.850 $ |
  je Bot bester (Auswahl 2021-24) 83 %/14 %. Mit weniger Risiko (10/6 %) 93 %/2 %, 7.074 $ - bisher bei 10/6 % 100 %/0 %, 7.039 $.
  -> Weitere Ziele = seltener Gewinn, laengere Verlustserien -> fuer Prop-Konten bleiben feste Ziele (2R/3R) besser. Kein Wechsel.

## Runde 64-65: eine Strategie allein / kleinere Ziele (r64, r65)
- r64: 10 beste Einzelstrategien (r63) allein im Lucid-Konto, feste vs. individuelle Ziele, Risiko fest 200-500 $ / dyn. 20-30 %:
  bestes Ergebnis Gold Crabel 2R, 500 $: 59 % bestanden / 24 % geplatzt, Ø 1.249 $, 1. Auszahlung Tag 254. Einzelstrategien haben zu wenig Trades (2-6/Monat);
  individuelle Ziele aendern daran nichts (mal besser, mal schlechter). Paket (7.699 $, 100 %/0 %) ist weit besser.
- r65: Paket mit kleineren Zielen fuer alle 14 Ausbruch-Bots (Lucid 5 Jahre): bisher 2R/3R 100 %/0 %, 7.696 $ | min(3R, 1/2 Tages-ATR) 100 %/0 %, 6.571 $ |
  naechstes Niveau ab 0,5R 91 %, 5.762 $ | 1/3 Tages-ATR 97 %, 5.599 $ | 1,5R 80 %, 4.551 $ | 1R 72 %, 2.800 $ | 0,5R 76 %, 2.375 $ (WR 62 %).
  Kleinere Ziele = hoehere Trefferquote, aber PF faellt (1,59 -> 1,35) und Eval dauert laenger. 2R/3R bleibt.

## Runde 66: Ausstieg per Indikator statt Tagesschluss + Stop-Treppe (r66a, r66)
- 48 Varianten fuer die 13 Ausbruch-Bots: Ziel wie bisher / ohne Ziel x Indikator-Ausstieg (keiner, 5m-EMA20, 15m-EMA20, VWAP, 5m-Supertrend, 60m-EMA20;
  raus zur naechsten Eroeffnung, wenn der Indikator am Kerzenschluss gegen die Position zeigt) x Treppe (keine, BE ab 1R, BE ab 1R + 1R ab 2R, BE ab 1,5R + 1R ab 2,5R).
- PF Paket: bester 1,61 (ohne Ziel, BE ab 1,5R, +1R ab 2,5R), bisher 1,59; kurze Indikatoren schlechter (5m-EMA20 1,35-1,38, VWAP 1,39-1,52, 5m-Supertrend 1,40-1,49).
- Prop Lucid 5 Jahre: bisher 100 %/0 %, 7.699 $, ab 2025 25.367 $ | ohne Ziel + Treppe 1,5/2,5 95 %/4 %, 7.266 $ | 60m-EMA20-Ausstieg 84 %/16 % | Ziel + 60m-EMA20 96 %/0 %, 7.800 $ (ab 2025 nur 19.287 $).
  -> Kein Ausstieg besser als bisher. Break-even/Treppe nimmt Trades raus, die spaeter noch ins Ziel laufen.

## Runde 67-68: Ausstiege gegen Blockieren + automatische Kombination, ICT-Tagesablauf (r67*, r68)
- r68 ICT (Asien/London/NY): "Asien-Expansion + London-Konsolidierung -> NY-Fortsetzung" funktioniert (Median-PF MGC 1,68, MNQ 1,51, ES 1,20);
  "London-Manipulation -> NY-Umkehr" meist nicht (Median-PF 0,85-1,00). Haeufigkeit London-Manipulation 46-59 % der Tage.
- r67: 3.700 Strategien x 5 Ausstiegs-Varianten (original, Fensterende Asien->03:00 / London->08:00, max 90 / 180 min, NY bis 12:00) + ICT-Filter
  (keine NY-Einstiege an Tagen London-Expansion / Search & Destroy). Gierige Auswahl (t-Statistik des Tagesergebnisses), 1 Trade je Symbol.
  Auswahl nur auf 2021-24 von null: 2025/26 nur halb so gut wie das bisherige Paket (Ueberanpassung).
- r67d (Wunsch: ganzer Zeitraum auf einmal, Absicherung: jeder Kandidat PF gesamt >= 1,3 und JEDES Jahr 2022-2025 PF >= 1,0), Start vom 17er-Paket:
  9 neue Bots -> 26 Bots, ~44 Trades/Monat. Lucid (dyn. 15/8 %) 100 %/0 %, Ø 15.512 $ (bisher 7.699 $), 1. Auszahlung Tag 50 (bisher 92);
  1 Konto 2021-2026: 82 Payouts, 96.996 $, 53 von 57 Monaten mit Payout, Ø 1.663 $/Monat (bisher 46/57, 890 $). MFFU 100 %/0 %, Ø 14.644 $.
  Neue Bots: MNQ Open-Drive 11:00 (BE 1R, bis Schluss, ICT-Filter), MGC IFVG 15m 2R (ICT-Filter), MES Stretch 2R max 180 min, MGC Asien 18:00 60m + 60m-EMA20,
  MES US 10:00 3R (ICT-Filter), MGC ICT-Umkehr 1R max 90 min, MNQ US 10:00 T>=2 NR4 max 90 min, MGC London 03:00 15m + 60m-EMA20, MNQ Asien 20:00 30m BE+Trail.
  Fensterende-Ausstieg fuer die alten Bots ist schlechter (Asien/London-Trades brauchen die Zeit).
  ACHTUNG: Auswahl auf allen Daten -> Ergebnis ist geschoent; im Split-Test (r67c) war der Zugewinn 2025/26 kleiner.
- r67f Risiko fuer 26 Bots (Lucid): dyn 15/8 % 100 %/0 %, Ø 15.512 $, 1. Ausz. Tag 50 | dyn 20/10 % 93 %/7 %, 17.386 $, Tag 44 |
  dyn 25/12 % 85 %/15 %, 18.163 $, Tag 38, 57/57 Monate mit Payout | dyn 30/15 % 70 %/30 % | fest 300 81 %/19 %. Empfehlung: dyn 15/8 % (oder 20/10 %).

## Runde 69: Ideen aus dem Internet (r69)
- Getestet (350 Kombis, alle 4 Maerkte, 2021-2026): ICT Silver Bullet (03-04 / 10-11 / 14-15), SMT-Divergenz ES/MNQ, Intraday-Momentum (Gao et al., JFE 2018),
  Power of 3 mit Midnight Open 00:00 / True Open 06:00, EIA-Bericht Oel mittwochs 10:30, News-Ausbruch 08:30 (alle Tage / 1. Freitag),
  Gold London-PM-Fix 10:00 ausblenden, First Presented FVG 09:30.
- Ergebnis: KEINE Kombi robust (PF >= 1,3 und jedes Jahr 2022-25 >= 1,0). Median-PF meist 0,6-1,0. Am besten: MNQ Intraday-Momentum 15:00 (PF 1,20-1,27),
  MNQ PO3 Midnight Open (bis 1,27), Oel Silver Bullet 14-15 (bis 1,24) - aber nicht in jedem Jahr. Nichts davon ins Paket.

## Runde 70: Scalping mit neuen Filtern (r70, r70b)
- 26.202 Kombis: 13 Einstiege (Eroeffnungsspannen, Donchian, VWAP-/EMA20-Ruecksetzer, Innenkerze 5m, IFVG 1m, Stop-Run-Fade) x Trend x Vortag x
  Filter (60m-EMA20, Vortagesschluss, VWAP-Seite, ICT) x Zeit (alle, London 02-05, NY 08:30-11) x 8 kleine Ziele/Zeitlimits.
- Median-PF 0,76; Filter aendern den Median nicht (0,75-0,76); kleine Ziele / BE / Zeitlimit schlechter (0,5R 0,68, 1R+BE 0,67) als 2R (0,83).
- 109 robuste (PF >= 1,25, jedes Jahr >= 1,0) - fast alle Eroeffnungsspannen-Varianten wie im Paket. Bester neuer: MNQ US 10:00 ruhig 1,5R max 30 min PF 1,65.
- Zum 26er-Paket dazu (gierig): nur 1 Scalp verbessert (MNQ Innenkerze 5m London, Vortagesschluss, 1,5R max 30 min): +4.764 $ ueber 5 Jahre, dafuer 1 % geplatzt. Nicht aufnehmen.

## Runde 70c: eigenes Scalping-Paket (separat, z. B. fuer ein 2. Konto)
- Gierig aus 109 robusten Scalps: 9 Scalps (MNQ Asien 20:00 0,5R, MNQ US 10:00 1R+BE / 0,5R, MES NYSE 5m/15m 2R, MGC Donchian 1R, MNQ Innenkerze London,
  MGC London 03:00 2R, MNQ Asien 0,5R ruhig). 27 Trades/Monat, WR 59 %, PF 1,43, Haltedauer Median 39 min.
- Lucid: dyn 15/8 % 100 %/0 %, Ø 3.787 $, 1. Ausz. Tag 130 | fest 200 $ 100 %/0 %, 5.290 $ | fest 300 $ 94 %/6 %, 7.679 $, Tag 79. (26er-Paket: 15.512 $, Tag 50.)

## Runde 71: Podcast Massi Safi - "Little Rizzy" + Bollinger + Tageszeit (r71, r71b)
- Little Rizzy mechanisch (2 fallende Pivot-Hochs = Trendlinie, D = Trendlinie - tiefstes Tief, Ziel = Tief - D, Einstieg Schluss unter BB-Mitte, Stop ueber Hoch):
  5m/15m ~PF 1,0; bestes MNQ 60m, Muster am Band, Trend >= 2: PF 1,34, 5 Trades/Monat, schlechtestes Jahr 0,97. ES/Oel <= 1,0.
- Ihre Saisonalitaet "NY-Sitzung negativ, Nacht positiv" in 2021-26 NICHT bestaetigt (NY Ø +0,006 bis +0,008 ATR bei MES/MNQ/Gold); Nacht leicht besser (Gold 56 % positive Naechte).
  Nacht-Long 18:05-09:25: Gold mit Trend PF 1,26 (schlechtestes Jahr 0,87), MNQ 1,12, MES 1,05.
- Zum 26er-Paket: keine Verbesserung (gierig 0 Aufnahmen).

## Runde 72: DAYTRADING - Indikatoren aus Optimus-Futures-Artikel (r72, r72b)
- Neu getestet (855 Kombis, 5m/15m/60m, Filter keiner/Trend/60m-EMA20, Ziele 1-3R): Stochastik 20/80, RSI-Failure-Swing, RSI-/MACD-Divergenz, MFI 20/80,
  Ichimoku-Wolkenausbruch, Fibonacci 61,8 % (Limit), Bollinger-Squeeze, Bollinger im Trend (unteres Band -> Mitte).
- Median-PF 0,81-0,93 (alle Verlust). Robust nur MNQ Bollinger-Squeeze 60m (PF 1,26-1,35, 4-8 Trades/Monat). Zum 26er-Paket: keine Verbesserung.

## Runde 73: ECHTES SCALPING (max. 3/5/10 min, Ziel 4-32 Ticks) - getrennt vom Daytrading (r73)
- 6.048 Kombis, 12 Einstiege, Kosten 1,24 $ + 1 Tick Schlupf, nur 1-min-Kerzen (Stop zuerst, wenn beides in derselben Minute).
- Median-PF 0,42, KEINE einzige Kombi mit PF > 1. Kleinere Ziele schlechter (MES 4 Ticks PF 0,20, MNQ 8 Ticks 0,16). Gebuehren + Spread fressen alles.

## Runde 74: Fehlerpruefung
- Keine Zukunftsdaten im Simulator/Trend/HTF (nur fertige Kerzen, Einstieg naechste Minute, Stop vor Ziel in derselben Kerze, Kosten 1,24 $ + 1 Tick).
- FEHLER 1 (Daten): Kontraktwechsel um 18:00 NY erzeugten kuenstliche Spruenge (Gold ~24 Pkt, MNQ ~208 Pkt, MES ~48 Pkt, Oel ~0,49 je Wechsel).
  Behoben: markt.lade passt jetzt rueckwaerts an (ROH=1 = alte Daten). Trendwert gleich in 95-97 % der Minuten; Ausbruch-Bots im Schnitt ~5 % schwaecher
  (Gold London 1,68 -> 1,39, Oel NYSE 5m 2,26 -> 1,83; andere besser: MNQ London 1,64 -> 1,73). Median-PF aller Varianten unveraendert (1,00 -> 1,01).
- FEHLER 2 (neue Filter in bib.py, vor dem ersten Ergebnis erkannt): Asien-Richtung / Tagestyp / Midnight Open galten auch vor 02:00 / 05:00 / 00:00 -> jetzt nur ab dann.
- Richtungs-Schaetzung fuer Zeitausstiege (r67) 98 % richtig. Kleinere Ungenauigkeit: Tageszuordnung einzelner Asien-Trades (Kalendertag statt Handelstag).

## Runde 75/76: ALLES MIT ALLEM (bib.py, r75.py) - Daytrading und Scalping getrennt, rollover-korrigierte Daten
- 34 Einstiege x 23 Filter (einzeln + alle Paare) + Konfluenz mit jedem anderen Einstieg (auch mit Trend/60m/ICT/ruhig) x Ausstiege.
- Daytrading: 199.827 Kombis, Median-PF 0,89, 25 % > 1; robust (PF >= 1,3, jedes Jahr 2022-25 >= 1,0) 1.936. Filter heben den Median NICHT (0,90 / 0,88 / 0,89).
  Beste Einstiege nach Anzahl robuster Kombis: Open-Drive 11:00, ORB Asien 18/20, PO3 Midnight Open, ORB NYSE 15m, BB-Squeeze 60m, ICT Fortsetzung.
- Scalping (max 5/10 min, Ziel in Ticks): 135.153 Kombis, Median-PF 0,53, nur 0,2 % > 1, robust 8 (alle ~2 Trades/Monat).
- r75b (Rollover-korrigierte Daten): Basis 26 Bots jetzt Lucid 93 % bestanden / 7 % geplatzt, Ø 12.967 $ (vorher roh 100 %/0 %, 15.512 $) -
  Ursache: Wochen-/Monats-Value-Area der IB-Bots war an Kontraktwechseln verfaelscht. + 15 Kombis aus r75 (gierig, ganzer Zeitraum): 79 Trades/Monat,
  Lucid 98 %/2 %, Ø 27.456 $, 1. Auszahlung Tag 31, 57/57 Monate mit Payout - Auswahl aus 200.000 Kombis auf allen Daten -> stark geschoent.

## Runde 77: Kerzenformationen (PDF Trading.de, 20 Muster, r77 + kerzen.py)
- Daytrading 5m/15m/60m: 260.192 Kombis, Median-PF 0,83; jedes Muster ohne Filter < 1 (0,74-0,95), Hammer/Shooting Star/Doji am schlechtesten (0,76-0,78).
- Scalping 1m/5m: 190.915 Kombis, Median-PF 0,51, 0,08 % > 1.

## Runde 78: Zufalls-Kontrolltest (Muenzwurf-Richtungen, gleiche Suche) und sauberer Paketaufbau
- r75 mit ZUFALL=1: 1.304 "robuste" Kombis aus reinem Zufall (echt 1.936) -> lockere Regel (PF >= 1,3, jedes Jahr >= 1,0) ~2/3 Zufall. Oel: Zufall 187 > echt 69.
- Strenge Regel PF >= 1,3, JEDES Jahr >= 1,2, >= 300 Trades: echt 77 vs. Zufall 10 (~13 %).
- Alle 9 neuen Bots des 26er-Pakets erfuellen die strenge Regel NICHT (meist < 300 Trades, teils schwaches Jahr 1,06-1,14).
- Grundpaket 17 Bots (rollover-korrigiert): Lucid 96 % / 2 %, Ø 7.069 $, 1. Ausz. Tag 85, 44/57 Monate.
- 17 + 5 strenge (gierig, t-Wert 6,62 -> 8,57): MNQ Open-Drive 11:00 (60m-EMA20, nur London-Manipulation, 1R), MNQ Inside Bar 15m (unter Schnitt, NY-Killzone, 2R max 90 min),
  MGC ORB London 30m (Midnight-Open-Seite, volatil, 2R max 90 min), MNQ Little Rizzy 60m (60m-EMA20, NY-Killzone, 1R), MNQ Crabel (15m-EMA20, Asien-Richtung, 2R max 90 min)
  -> 47 Tr/Monat, Lucid 97 % / 3 %, Ø 11.460 $, 1. Ausz. Tag 58, 54/57 Monate mit Payout (MFFU 97 %/3 %, 12.481 $).
- KONTROLLE Muenzwurf-Kandidaten: t-Wert nur 6,62 -> 6,90, Lucid 91 % / 9 % geplatzt, 41/57 Monate -> die echten Ergaenzungen sind deutlich besser als Zufall.
- Empfehlung: 22er-Paket (17 + 5 strenge) statt 26er; die 4 neuen Gold-Bots im Pine (IFVG, Asien V2, ICT-Umkehr, London V2) nur beobachten.

## Runde 79: Feiertags- und News-Filter (Video "Set Files") auf das 22er-Paket (r79)
- Trades an Feiertagen (+/- 1 Tag, 24.12.-02.01.): 15 %, PF 1,42 (profitabel!) | an NFP-Freitagen (NY): 3 %, PF 1,01 | nach News-Spitze 08:30/14:00 (> 3x Vormittags-Spanne): 28 %, PF 1,31 | Rest PF 1,65.
- Lucid: ohne Filter 97 %/3 %, Ø 11.460 $ | + Feiertag 94 %/6 %, 9.746 $ (schlechter) | + NFP 98 %/2 %, 11.865 $ (leicht besser) |
  + News-Spitze 99 %/1 %, 9.350 $, 1. Ausz. Tag 78 | alle drei 100 %/0 %, 8.109 $, Tag 84.
- Fazit: NFP-Filter ja (kleiner Gewinn); Feiertags-Filter nein; News-Spitzen-Filter = mehr Sicherheit, weniger Geld (optional, z. B. im Eval).

## Runde 80: WALK-FORWARD (Fehlersuche 3) - die wichtigste Pruefung bisher
- Gesamter Auswahlprozess nur auf 2021-2023 (r75 WF=1: strenge Regel auf 2022/23, gierige Aufnahme nach t-Wert bis 2023), Bewertung NUR auf 2024-09/2026.
- Basis 17 Bots: 2021-23 t 4,36 | 2024-26 UNGESEHEN t 4,99 (35.481 $ bei 150 $/Trade) -> die Basis haelt ausserhalb der Stichprobe.
- Basis + 15 WF-Auswahl: 2021-23 t 9,83 (97.323 $) | 2024-26 UNGESEHEN t 0,15 (1.839 $) -> Totalausfall. Schon die 1. Aufnahme senkt den OOS-t-Wert (4,99 -> 4,08).
  Prop ab 2024: 17 Bots Lucid 99 %/0 %, 1 Konto 26.271 $ | 17 + WF-Auswahl 23 %/77 % geplatzt, 24 Evals verbrannt.
- FOLGERUNG: Ergaenzungen aus den grossen Kombinations-Suchen (26er-Paket, 22er-Paket, r75/r77) sind Ueberanpassung und NICHT live-tauglich.
  Das bleibt: das 17er-Grundpaket (15 Zeit-Bots + MNQ/Oel US 10:00). Die 4 neuen Gold-Bots im Pine ausschalten.
- BTC-Datei des Nutzers (btc-usd-max.csv): nur Tages-Schlusskurse 2013-2026 (kein Hoch/Tief/Minuten) -> fuer Intraday-Bots nicht nutzbar.

## Runde 81: Chartformationen (Bild: Dreiecke, Keile, Flaggen, Doppel/Dreifach, Kopf-Schulter) mit Walk-Forward + Muenzwurf-Kontrolle (chart.py, r81)
- 14 Formationen x 5m/15m/60m x 4 Maerkte x 5 Filter x 3 Ausstiege (Measured Move, 2R, bis Schluss): 1.640 Kombis, Median-PF 0,91 (Muenzwurf 0,87).
- Ohne Filter mit Measured Move: bestes Dreifachboden 1,02, Steigender Keil 1,00; alle anderen 0,77-0,93.
- Walk-Forward (Auswahl 2021-23): echt 33 ausgewaehlt, Muenzwurf 32. 2024-26 ungesehen: echt Median-PF 0,96 (39 % > 1), Muenzwurf 0,98 (41 % > 1)
  -> nicht besser als Zufall. Chartformationen bringen keinen Vorteil.

## Runde 81b/c – Chartformationen: Fehlerpruefung und Neutest
Gefundene Fehler in chart.py / r81.py (alle behoben):
1. Measured-Move-Ziel nur angenaehert (3 Gruppen mit Median-Verhaeltnis) -> jetzt exakt je Trade (sim2).
2. Kopf-Schulter mit waagrechter Nackenlinie -> jetzt schraege Linie durch die zwei Taeler.
3. Dreiecke/Keile ohne Pruefung, ob der Kurs im Muster blieb -> Kurs muss zwischen den Linien bleiben.
4. Symmetrisches Dreieck: Richtung aus Vortrend -> jetzt tatsaechliche Ausbruchsseite.
5. Flaggen wurden als Keile einsortiert, Ziel = Musterhoehe -> Flagge zuerst geprueft, Ziel = Fahnenstange.
6. Ausbruch nach der Dreiecksspitze erlaubt, Tiefs weit vor dem Muster -> Ausbruch vor der Spitze, Tiefs im Muster.
7. Umkehrmuster (Doppelboden/-top, SKS) ohne Vortrend -> >= 2 ATR Trend in den 20 Kerzen davor noetig.
Sichtpruefung: nacht/chart_check.png. Ergebnis (r81c): 920 Kombis, Median-PF 0,89 = Muenzwurf 0,89.
Walk-Forward: 9 echte Auswahlen, 2024-26 Median-PF 0,63 (0 % > 1) vs. Muenzwurf 0,83. Schluss bleibt: kein Vorteil.

## Runde 82 – Misch-Masch ALLES (bib + Chartformationen korrigiert + Kerzen + NFP-Filter), nur Walk-Forward
~378.000 echte Kombis (4 Maerkte), dazu ~381.000 Muenzwurf-Kombis. Auswahl nur auf 2021-23 (>= 150 Trades, PF >= 1,3, 2022/2023 je >= 1,2).
- Ausgewaehlt: echt 1.666 | Muenzwurf 961. 2024-26 ungesehen: echt Median-PF 0,96 (44 % > 1) | Muenzwurf 0,91 (29 % > 1).
- Familien 2024-26 ueber 1: Stretch 1,31, BB-Squeeze 1,16, Open-Drive 1,13, ORB 1,09 (= Zeit-Bots des Grundpakets). Chart 0,64, IFVG 0,74, Kerzen 0,84.
- Pakettest (r82b, gierig nur mit 2021-23): 17 Bots OOS t 4,99 / 35.481 $ -> +20 Auswahl OOS t 0,22 / 3.015 $; Lucid geplatzt 72 %.
  Schon die erste Aufnahme senkt 2024-26 (t 3,99). Muenzwurf-Kontrolle: +20 -> t -1,16. Schluss: nichts aufnehmen, 17er-Grundpaket bleibt.

## Runde 83 – nur neue Daten: Auswahl 01/2024-06/2025, Test 07/2025-09/2026, rueckwaerts 2021-23
~460.000 echte + ~470.000 Muenzwurf-Kombis. Ausgewaehlt: echt 2.171 | Muenzwurf 1.887.
- TEST 07/25-09/26: echt Median-PF 0,96 (43 % > 1) | Muenzwurf 0,95 (43 % > 1). Rueckwaerts 2021-23: echt 0,98 | Muenzwurf 0,93.
- In allen 3 Zeitraeumen >= 1,2: echt 68 (3,1 %) | Muenzwurf 41 (2,2 %). Stabilster: MNQ Kerze Pin Bar 60m + Trend >= 2, bis Schluss.
- Pakettest (gierig nur 01/24-06/25): Basis 17 TEST t 2,98 / 15.987 $ -> +20 neue t -0,88 / -8.084 $, Lucid geplatzt 64 %.
- Nur MNQ Pin Bar 60m dazu: TEST +6.045 $, aber t 2,98 -> 2,75, Lucid bestanden 88 % -> 56 % (mehr Schwankung). Nicht aufnehmen.
Schluss: auch mit Auswahl nur auf neuen Daten nichts besser als das 17er-Grundpaket.

## Runde 84 – PDF "Ultimate Day Trading Checklist" (Market Traders 2025): neue Einstiege/Filter (nacht/neu84.py)
Neu: Bruch+Ruecktest (Vortag, Asien, NY 15m; 5m/15m), Gegen-Trendlinien-Bruch im Trend (5m/15m), EMA9/50-Kreuz + StochRSI, Gap-Fade mit
Entscheidungskerze (5m); Filter Volumen-Spitze, nahe Vortag-Level (0,1 ATR), Tagestrend (20-Tage-Schnitt). Gemischt mit allem (wie r83).
- Ohne Filter alle neuen Einstiege PF 0,7-1,04 (Bruch+Ruecktest am schlechtesten, 0,7-0,9).
- Ausgewaehlte neue Einstiege: TEST 07/25-09/26 Median-PF 1,19 (73 % > 1) vs Muenzwurf 1,03 (53 %). Fast nur MNQ Gap-Fade (124 Varianten, Test 1,26, Muenzwurf 0,84).
- Pakettest gierig (20 neue): TEST t 2,98 -> -0,43, Lucid geplatzt 56 %. Nicht aufnehmen.
- Einzeln: MNQ Gap-Fade | kein NFP + Volumen-Spitze | 2R max 90 min: TEST t 2,98 -> 3,09 (+2.588 $), 2021-23 t 4,36 -> 4,24 (+896 $),
  Lucid TEST 88 % -> 84 % bestanden (Ø 2.710 -> 3.300 $), 2021-23 73 %/3 % -> 76 %/0 %. Knapper Beobachtungskandidat, 1 von 129 Varianten.

## Runde 85 – BTC (Micro-Bitcoin-Future nachgebildet)
Daten: Binance BTCUSDT 1m (data.binance.vision, oeffentlich) 09/2021-09/2026, auf CME-Zeiten (So 18:00 - Fr 17:00, Pause 17-18) gekuerzt,
auf 5-$-Tick gerundet; 0,1 BTC je Kontrakt, Gebuehr 6 $ je Runde. Kraken-Dateien des Nutzers (Releases in TruePicoSohn/BTC2, part00-03):
part04 mit ZIP-Verzeichnis fehlt, XBTUSD wird per Range-Download direkt im ZIP gesucht.
- Alles-mit-allem wie r84: 95.809 Kombis, Median-PF (Test) 0,76 (Gebuehren).
- Auswahl 01/24-06/25: 153 | TEST 07/25-09/26 Median-PF 1,12 (69 % > 1) vs Muenzwurf 0,76 (15 %); rueckwaerts 2021-23 nur 0,85 (25 % > 1).
- In allen 3 Zeitraeumen >= 1,2: 0. Stabil >= 1,1 in allen 3: nur ORB Asien 18:00 60m + 60m-EMA20 bis Schluss (PF 1,18/1,13/1,19, ~130 Trades/Zeitraum)
  und PO3 Midnight Open + 60m-EMA20 / Trend (PF ~1,15-1,37, nur 40-65 Trades). Zu schwach fuer einen Bot.

## Runde 86 – BTC-Strategien aus dem Internet (nacht/r86.py), MBT-Bedingungen (6 $ je Runde + 2 Ticks), flat 16:10
Quellen: Quantpedia/Padysak-Vojtko (21-23 UTC, MAX10/MIN10), Concretum (Monday Asia Open), Shen/Urquhart/Wang 2022 (Intraday-Momentum),
CME-Gap-Studien, Turn-of-the-Candle (nicht getestet: 0,6 bp/min << Gebuehr ~20 bp). CME handelt BTC seit 29.05.2026 rund um die Uhr (keine Gaps mehr).
PF 2021-23 | 01/24-06/25 | 07/25-09/26:
- Abend-Long ab 18:00 NY 1-4 h: 0,32-0,53 | 0,70-0,80 | 0,43-0,66 (Kontrollstunden gleich schlecht) -> Gebuehren fressen alles.
- Monday-Asia-Open Long So 18:00 -> Mo 16:10: 0,72-0,79 | 1,43-1,45 | 1,22-1,50 (Di-Fr: 0,82 | 0,96 | 0,72). Nur 2024-26, 2021-23 Verlust.
- Intraday-Momentum -> 15:30-16:00: 0,33-0,37 | 0,53-0,55 | 0,41 (= Muenzwurf).
- MAX10-Ausbruch Long: 0,59 | 1,14-1,41 | 1,15-1,73 (nur 44 Trades im Test); MIN10 Short/Long: verlieren oder instabil.
- CME-Gap-Fill (>= 0,5 %): 0,29-0,32 | 0,46-0,52 | 0,55-0,62 (schlechter als Muenzwurf).
Schluss: keine BTC-Strategie besteht alle 3 Zeitraeume; MBT-Kosten (~20 bp je Runde) zu hoch fuer kurze Haltedauer.

## Runde 87/88 – BTC Misch-Masch ALLES (nacht/r88.py, neu87.py)
Einstiege 321: bib, Kerzen- und Chartmuster, Checkliste (neu84), Internet-Strategien, Indikatoren (Supertrend, Ichimoku, MFI, CCI, Keltner,
Fibonacci 61,8 %) je 1m/5m/15m/30m/60m/4h, Volumenprofil (Vortags-POC/VAH/VAL aus 1m: 80-%-Regel, VA-Ausbruch, POC-Abpraller),
Footprint-Naeherung aus Binance-Taker-Kaufvolumen (Delta-Divergenz, Absorption, 3x Ungleichgewicht, Ausbruch + Delta). Filter 46 inkl. ADX/OBV/
Ichimoku-Wolke/Supertrend je 15m/60m/4h, CVD-Trend, Delta 5 min, VP-Eroeffnungslage, Montag, Bullenphase. Ausstiege + Zeit 60/120 min. MBT 6 $/Runde.
Kraken XBTUSD_1 aus den Nutzer-Releases (BTC2, part03, per Range-Download entpackt; bis 30.06.2026) passt zu Binance (Median-Abweichung 0,04 %).
- 679.052 Kombis. Auswahl 01/24-06/25: 537 | TEST Median-PF 0,94 (41 % > 1) vs Muenzwurf 0,77 | rueckwaerts 2021-23: 0,76 (15 % > 1) vs 0,69.
- Alle 3 Zeitraeume >= 1,2: 1 Kombi (Keltner 1m + Kerzen-Konfluenz + ruhiger Vortag, nur 29 Trades 2021-23) -> Zufall.
- Ohne Filter: Footprint 0,58/0,67/0,70, Volumenprofil 0,66/0,80/0,96; nur Monday-Asia-Open, MAX10, PO3, Crabel im Test > 1, aber 2021-23 < 0,8.
Schluss: BTC bleibt ohne robusten Bot (Kosten + Regimewechsel).

## Runde 89 – Kontenvergleich (17er-Paket)
Futures 50k dyn: 99 % bestanden, Ø 3.465 $ je Eval | Futures 150k dyn: 97 %, Ø 5.948 $ | Forex 2-Phasen 50k statisch, fest 10 % DD: 94 %, Ø 5.120 $
(dyn 15 %: 77 %/23 % geplatzt, Ø 11.167 $). Zinseszins (% vom Konto) schlechter: 0,5-1 % -> 23-44 % geplatzt.

## Runde 90 – BTC Nachholen (was bei MGC gemacht wurde)
- WF-A (Auswahl 2021-23 auf r88): 40 Kombis, danach 01/24-06/25 Median-PF 0,99, 07/25-09/26 0,74 (2 % > 1). Muenzwurf 0,69/0,63.
- Datenpruefung BTC: keine Doppel-Minuten, 1.380 min/Tag, 2 Boersen-Ausfaelle, Spruenge > 3 % nur an Wochenend-Luecken.
- Kraken-Gegenpruefung (9 Kern-Einstiege): gleiche PF-Muster wie Binance (z. B. Crabel 0,79/1,14/1,11 vs 0,78/1,18/1,23).
- Zeit-Raster (178 Eroeffnungsspannen, Start alle 30 min, 5-60 min) x Filter x Ausstiege, Gebuehr 6 $ und 2,50 $:
  6 $: keine Kombi in allen 3 Zeitraeumen >= 1,2 (Muenzwurf 0). 2,50 $: 2 (ORB 10:00 30m + Trend >= 2 bis Schluss 1,28/1,24/1,42;
  ORB 18:00 30m + Trend >= 2 bis Schluss 1,30/1,28/1,25), Muenzwurf 0. Reale MBT-Kosten: CME 2,50 $ je Seite + Broker -> ~6 $ je Runde.
- Scalping (Ziel 20/40 Ticks): Median-PF 0,22 (6 $) / 0,49 (2,50 $) = Muenzwurf. Kein Vorteil.
Schluss: Mit echten Kosten kein robuster BTC-Bot. Beobachtung: ORB 10:00 30m / 18:00 30m + Trend haben Signal, das die Gebuehren auffressen.

## Runde 92 – TP kurz vor Treffer weiter schieben + Stop nachziehen (17er-Paket, je Bot rekonstruiert, Kontrolle 97 % exakt)
Original PF 1,51, Lucid 94 %/4 %, Ø 7.106 $ | 90 %->TP+1R, Stop TP-1R: 1,46, 86 %/11 %, 5.440 $ | 95 %->TP+2R, Stop TP-1R: 1,50, 81 %/17 %, 5.704 $
| 80 % bzw. Stop TP-0,5R: 1,36-1,38, 63-78 % bestanden. -> Fester TP ist besser (sicherer 3R-Gewinn wird sonst oft zu 2R).

## Runde 93/93b – Nutzer-Strategie Volumenprofil-Umkehr (SFP an Vortags-VAH/POC/VAL, opt. PDH/PDL, nur im Profil, Ziel naechstes Key-Level)
5 Maerkte, 1/5/15m, Stop-Puffer 0,1/0,5/1,0 ATR, Ziel T1/T2, Zeitfenster 03-15 / NY 08:30-15.
- Umkehr Median-PF 0,69 (Puffer 0,1) / 0,79 / 0,82 = Muenzwurf 0,70/0,81/0,84 = Gegenrichtung 0,73/0,82/0,86.
- Keine Variante in allen 3 Zeitraeumen >= 1,2 (0 von 420). Beste: MNQ 15m NY, Puffer 1 ATR, Ziel uebernaechstes Level: PF 1,05/1,01/0,98.
Schluss: SFP-Umkehr an Vortags-Profil-Levels hat keinen Vorteil (Trefferquote passt nicht zum Chance/Risiko).

## Denkfehler-Pruefung (nach Runde 93)
1. MESSLATTE: Das 17er-Grundpaket wurde auf 2021-2026 ausgewaehlt (r67d) -> seine 2024-26-Werte sind NICHT ungesehen.
   Mit Auswahl-Regel nur auf 2021-23 haetten 9 von 17 Bots bestanden (7 streng, 2 locker). "Ehrliches 9er-Paket":
   2024-26 t 3,38 / 16.723 $ (17er: t 4,99 / 35.481 $). Lucid ab 2024: 76 % bestanden, 0 % geplatzt, 1. Auszahlung Tag 136, Ø 1.463 $/Konto
   (17er: 99 %, Tag 76, Ø 6.037 $). -> Vorteil ist echt, Prop-Erwartung aber vorsichtiger ansetzen (zwischen beiden).
   Kandidaten-Urteile (r80-r93) bleiben gueltig: die Kandidaten fielen im Test selbst durch (Median-PF < 1).
2. r92 TP-Verschieben guenstigster Fall (neuer Stop erst ab naechster Kerze): 95 %->+2R PF 1,56 statt 1,51, aber Lucid 84 %/14 % statt 94 %/4 %. Urteil bleibt.
3. r89b Forex mit offenem Verlust bis Stop (Tagesgrenze/statischer Boden): fest 10 % DD 94 -> 92 % bestanden, Ø 5.120 -> 5.016 $;
   dynamisch 15 % 77 -> 64 %. Urteil bleibt (Forex nur mit festem Risiko).
4. BTC: CME seit 29.05.2026 rund um die Uhr, Daten ohne Wochenende -> betrifft nur letzte 4 Testmonate; kein BTC-Kandidat betroffen.

## Runde 92c – TP verschieben + Stop eng nachziehen / nur Stop nachziehen (TP fest), ungünstig | günstig (Same-Bar)
Original: PF 1,51, Lucid 94 %/4 %, Ø 7.106 $.
- 95 %->TP+1R, Stop TP-0,25R: 1,38 | 1,50; Lucid 66 %/32 % | 96 %/0 %; Ø 3.552 | 6.943 $.
- nur Stop, bei 1R auf Einstand: 1,40 | 1,43; 92-93 % bestanden, 6-7 % geplatzt, Ø 4.370 | 4.659 $.
- nur Stop, bei 2R auf +1R: 1,44 | 1,46; 93-94 %, 0 % geplatzt, Ø 5.803 | 6.087 $.
Keine Variante schlaegt den festen TP/SL beim Ertrag je Konto; enge Stops haengen stark vom Ablauf innerhalb der Minute ab (unsicher).

## Runde 92d – Trailing Stop mit offenem TP ("SL 1R, TP immer weiter") und Volumenprofil-Level als Ziel (nacht/exits92.py)
17er-Paket: Original PF 1,51, Lucid 94 %/4 %, Ø 7.106 $.
- Trailing 1R ab 95 % des TP: PF 1,53, 94 %/0 %, Ø 7.641 $ | 1,5R ab 95 %: 1,58, 91 %/7 %, 7.159 $ | 0,5R ab 95 %: 1,50, 98 %/0 %, 7.041 $.
- Trailing ab 1R Gewinn oder von Anfang an: schlechter (PF 1,28-1,51, bis 20 % geplatzt).
- Ziel = naechstes Profil-Level (VAH/POC/VAL/PDH/PDL): PF 1,44, 75 %/25 %; Profil-Leiter: PF 1,47, 78-81 %/19-22 %. Schlechter.
Ehrliches 9er-Paket: Original PF 1,62, 100 %/0 %, Ø 3.016 $ | Trailing 1R ab 95 %: 1,62, 99 %/0 %, 2.953 $ | 1,5R: 1,66, 99 %/0 %, 3.377 $.
Schluss: Trailing ab 95 % des TP ist etwa gleich gut wie fester TP (kein klarer Vorteil); Profil-Level als Ziel schlechter.

## Runde 94/95 – Beste Daytrading- und Scalping-Strategie je Markt (Mass: schwaechster PF der 3 Zeitraeume 2021-23 | 01/24-06/25 | 07/25-09/26)
DAYTRADING (aus r84 Futures / r88+r90 BTC, 6 $ BTC-Gebuehr), bester echter vs. bester Muenzwurf:
- BTC: VP VA-Ausbruch + ruhiger Vortag, bis Schluss: 1,71/1,49/1,54 (schwaechster 1,49) | Muenzwurf-Bester 1,47 -> Zufall
- MGC: Donchian 30 (1m) + Konfluenz BB im Trend 15m + ruhiger Vortag: 1,78/1,88/1,79 | Muenzwurf 1,74 -> Zufall
- MNQ: Gap-Fade Entscheidungskerze 5m + ruhiger Vortag, 1R: 2,07/2,20/2,22 | Muenzwurf 1,87 -> einziger klar darueber (auch r84)
- MES: ORB US 10:00 15m + Konfluenz Little Rizzy 15m + ICT, 3R: 1,65/1,96/1,74 | Muenzwurf 1,94 -> Zufall
- MCL: Inside-Bar-Ausbruch 5m + Konfluenz Spinning Top 60m + ICT: 1,74/1,71/1,86 | Muenzwurf 1,64 -> knapp
SCALPING (r94: alle Einstiege 1m/5m + ORB-Raster, Ziel 8-40 Ticks, Stop 1/1,5x, max 5/10/30 min, 5 Filter):
- Median-PF: BTC 0,17 | MES 0,46 | MCL 0,50 | MGC 0,52 | MNQ 0,57 (= Muenzwurf). Anteil PF > 1: ~0 %.
- Beste: MNQ ORB 06:00 60m + Trend, 32 Ticks, 30 min: 1,21/1,11/1,11 (+1,25 $/Trade/Kontrakt), Muenzwurf-Bester 1,03;
  MGC Crabel + ruhiger Vortag, 20 Ticks: 1,10/1,07/1,06 (+0,68 $/Trade); MES/MCL/BTC: bester < 1.
Schluss: Scalping lohnt auf keinem Markt. Best-of-Suchen im Daytrading sind vom Zufall kaum zu unterscheiden, ausser MNQ Gap-Fade.

## Runde 96 – Studien-Strategien auf Futures (Kosten 1,24 $ + 1 Tick je Seite)
- Noise-Area-Momentum (Zarattini/Aziz/Barbon 2024): MNQ PF 1,37/1,46/1,02, aber Zufallsrichtung 1,33/1,25/1,19 (Trailing erzeugt Gewinn, nicht die Richtung);
  MES 1,24/1,10/0,77, MGC 0,85, MCL 0,88 -> kein Richtungsvorteil.
- Intraday-Momentum (Gao/Han/Li/Zhou, JFE 2018, Vortagesschluss->10:00 => letzte halbe Stunde): PF 0,70-0,89 auf allen 4 (Kosten > Bewegung).
- MCL EIA-Mittwoch (10:30-11:00 -> 14:00-14:30; Spike folgen/faden): PF 0,75-0,83. MGC London-Fix folgen 10:00-10:30: 0,96/0,96/1,29.
## Runde 97 – MNQ Gap-Fade gruendlich
- Parameter-Raster (276 Varianten): 98 % PF > 1, Median 1,20 (Muenzwurf 1,05, 62 %). MES: Median 1,07 (Muenzwurf 0,97). Echter, kleiner Vorteil.
- Paket (Lucid, dyn. 15 %): Gap-Fade erhoeht Gewinn und bringt fruehere Auszahlung (Tag ~56 statt 76), aber 12-37 % geplatzt statt 0-2 %.
  Grund: Stop = Tagesextrem seit 09:30, oft > geplantes Risiko bei Mindestgroesse 1 Kontrakt; mehr Trades je Tag.
  Mit Stop-Grenze <= 100 $: ehrliche 9 -> 96 %/2 % (ab 2024), 89 %/1 % (2021-26), Ø 1.601 statt 1.453 $ – aber nachtraeglich gewaehlt.
  Urteil: nicht ins Live-Paket; hoechstens Demo-Beobachtung.

## Runde 98-100 – Kalender- und Uebernacht-Effekte (Literatur)
- MONATSWENDE (letzter + erste 3 Handelstage, Long Hauptsitzung; Lakonishok/Smidt 1988, McConnell/Xu 2008): ROBUST.
  MNQ PF 1,13/1,52/1,50 (+48 $/Trade), MES 1,12/1,27/2,07; uebrige Tage 0,79-1,03. Alle Tagesdefinitionen mit Monatsanfang positiv
  (erste 3 Tage am staerksten: MNQ 1,42/2,07/1,94 bei Stop 0,5x Spanne). Nicht bei MGC/MCL (erwartet: Aktien-Zufluesse).
  Paket (Stop 0,5x Tagesspanne, Median 301 $/MNQ): ehrliche 9 + TOM MNQ: Ø 2.937 statt 1.453 $ je Konto (2021-26), 86 % bestanden, 7 % geplatzt (vorher 0 %);
  alle 17 + TOM MNQ: ab 2024 99 %/0 %, Ø 7.905 statt 6.037 $. TOM MNQ+MES zusammen: mehr geplatzt (korreliert). -> bester neuer Kandidat.
  Regel "Trade auslassen wenn 1 Kontrakt > Risiko" schadet stark (Paket verdient funded auch durch Mindestgroesse 1 Kontrakt).
- Uebernacht-Drift ES/MNQ (Long 18:01->08:00): 2021-23 PF 0,90-0,96 -> nicht robust. Gold-Nacht Long: 0,89/1,27/1,15 -> nicht robust.
- Pre-FOMC (38 Faelle): Test 0,14-0,29. Vor-Feiertag (50): nur 2021-23 stark (1,9-2,2), danach 0,64-0,97.
- Uebernacht-Bewegung faden (Tug of War): ES/MNQ 1,07-1,12 ~ Kontrolle. OPEX-Woche Long: schlechter als Kontrolle; Woche danach ~ Kontrolle.

## Runde 101 – Paket VON GRUND AUF nur mit 2021-23 gebaut (kompletter Walk-Forward des Auswahlverfahrens)  *** WICHTIG ***
Kandidaten: 51.434 (r91 Auswahl A, alle Einstiege 1m-4h) + Grundpaket-Bots, die 2021-23 bestehen. Gierig nach t-Wert 2021-23:
- 25 Bots: 2021-23 t 16,7 (+135.546 $) | 2024-26 UNGESEHEN t -1,7 (-19.649 $), Lucid ab 2024: 8 % bestanden, 92 % geplatzt.
- Nur einfache Regeln (max. 1 Filter, keine Konfluenz; 3.712 Kandidaten): 2021-23 t 13,9 | 2024-26 t -3,2 (-38.855 $), 82 % geplatzt.
  Schon der erste gewaehlte Bot verliert im Test. -> Grosse Suchen + gierige Auswahl = Ueberanpassung. Nicht so Bots auswaehlen!
## Runde 102 – Sitzungs-ORB ohne jeden Filter (keine Auswahl): verliert (Paket 2021-23 t -3,4/-2,6), einzeln PF 0,76-1,13.
## Runde 103 – Grundpaket-Regel als FAMILIE (5 Sitzungen x Trend x Vortag x 2R/3R x 4 Maerkte, keine Auswahl)
Median-PF / Anteil PF>1: kein Filter 0,92/12 % | Trend>=3 1,02/50 % | Trend>=3 + ruhiger Vortag 1,27/76 % | Trend>=3 + unter Schnitt 1,15/68 %.
Je Markt mit Trend>=3: MCL 1,28 (79 %), MNQ 1,16 (70 %), MGC 1,14 (67 %), MES 0,95 (43 %).
-> Die Regel "Sitzungs-Ausbruch nur in Trendrichtung nach ruhigem Tag" ist breit positiv (strukturell), nicht nur Rosinenpicken.
   Echte Probe folgt auf Dukascopy-Daten 2019-2021 (vor dem Datenzeitraum, von keiner Auswahl gesehen).

## Runde 104/105 – ECHTER Out-of-Sample-Test 2016-01 .. 2021-09 (HistData-CFD-1m, vor dem Futures-Zeitraum)  *** SEHR WICHTIG ***
Daten: HistData.com (Gold XAUUSD, S&P SPXUSD, Nasdaq NSXUSD, WTI) 2016-2021, 1m, kein Volumen. Zeitzone: entgegen Doku NY-Ortszeit MIT
Sommerzeit (geprueft: Korrelation zu Futures Okt-Dez 2021 0,79-0,996 nur mit DST-Umrechnung). Umgewandelt auf CME-Zeiten/Futures-Ticks (MGCD usw.).
Trendwert ist rein kursbasiert (kein Volumen noetig). Ueberlappungs-Check Okt-Dez 2021: gleiche Einstiegsminute -> 100 % gleiches Vorzeichen;
Gold-CFD erzeugt mehr Signale (Futures haben duenne Minuten -> ORB-Tag wird uebersprungen) -> Gold-Ergebnis leicht verzerrt.
- Familie (r103, Trend>=3 + ruhig, alle Sitzungen): 2021-26 Median-PF 1,19 (78 % > 1) | 2016-21 0,87 (33 %). Nur MNQ haelt (Trend>=3: 1,19, 83 %).
- Konkrete Bots 2021-26 -> 2016-21: Gold Asien 20:00 2,58 -> 0,51 | Gold COMEX 2,11 -> 0,67 | Gold Asien 18:00 1,85 -> 0,79 | Gold London 1,39 -> 1,06
  | MNQ London 30m 1,73 -> 1,08 | MNQ NYSE 15m 1,47 -> 1,24 | MES NYSE 15m 1,73 -> 1,13 | MES NYSE 5m 1,53 -> 0,92 | Oel NYSE 5m/15m 1,78-1,83 -> 0,77-0,92.
- Paket der 13 nachbildbaren Bots: 2021-26 PF 1,72, +36.593 $, Lucid 82 %/0 % | 2016-21 PF 0,93, -4.234 $, Lucid 21 % bestanden / 47 % geplatzt.
SCHLUSS: Der Vorteil des Grundpakets ist REGIME-ABHAENGIG (Gold-Trendphase seit 2022). Vor 2021 haette das Paket verloren. Live-Erwartung
deutlich vorsichtiger; Demo/kleines Risiko; Gold-Bots bei Seitwaertsphasen gefaehrdet. Am stabilsten: MNQ/MES-NYSE-Eroeffnung (PF 1,1-1,2).

## Runde 106-111 (Nacht, Fortsetzung)
- r106: Monatswende auf 2016-21: MNQ 0,70/1,07/1,65, MES 0,66/0,81/1,52 -> erst seit 2020 wirksam, nicht robust.
  Gap-Fade 2016-21: MNQ Median 1,02 (62 % > 1, Muenzwurf 0,97), MES 0,84 -> schwach.
- r107: Regime-Filter (SMA200-Seite, Vola steigt, ADX>25, |60 Tage|>5 %) retten Gold 2016-21 nicht (PF 0,77-0,86).
- r108: 10 Jahre, 456 Zellen der Grundregel: nur 4 in allen 6 Teilzeitraeumen > 1 (0,9 %, Zufall ~1,6 %).
  Robusteste Zelle: MNQ NYSE 15m + Trend>=3 + Vortag unter Schnitt, 3R: 1,19/1,99/1,47 | 1,12/2,33/1,20.
- r109: diese Zelle allein: 2016-21 PF 1,51 (jedes Jahr > 1), 2021-26 PF 1,54 (nur 2023 0,73). Zu wenige Trades fuer ein Eval allein.
- r110: Grundpaket-Kern + MNQ NYSE 15 wieder an: MNQ 2016-21 1,08 -> 1,22; Paket 2016-21 weiter negativ (Gold).
- r91 Auswertung (1m-4h, 1,5 Mio. Kombis je Markt): echt = Muenzwurf auf allen Maerkten (A: 0,80-0,98 vs 0,82-0,96).
- r111: "10-Jahres-Paket" (MNQ London 30m, MNQ NYSE 15m/5m, MES NYSE 15m, Gold London 15m): PF 1,34, 8/11 Jahre > 1;
  Lucid 2016-26: 46 % bestanden, 22 % geplatzt, 32 % Zeit (zu wenige Trades). Auswahl kennt alle 10 Jahre (nur Hinweis).

# ===== MORGEN-ZUSAMMENFASSUNG (Nacht 25./26.09.2026) =====
1. Grosse Suchen (Hunderttausende Kombis, alle Zeiteinheiten, Indikatoren, Muster, Volumenprofil) finden nichts, was den Muenzwurf
   schlaegt. Ein Paket, das nur mit 2021-23 gebaut wird, verliert 2024-26 (92 % geplatzt) -> Suchen + Auswahl = Ueberanpassung.
2. ECHTER Test auf 2016-2021 (neue Daten, HistData): Der Kern des Grundpakets (Gold-Bots!) haette damals VERLOREN (PF 0,93,
   Lucid 47 % geplatzt). Der Vorteil 2021-26 ist regimeabhaengig (Gold-Trendphase). Kein Regime-Filter rettet das.
3. Am stabilsten ueber 10 Jahre: MNQ-Eroeffnungs-Ausbruch mit Trendfilter (NYSE 15m/5m, London 30m), PF ~1,2-1,5 in beiden Epochen.
4. Neue Ideen der Nacht (Studien, Kalender, Gap-Fade, Monatswende, Trailing, TP-Verschieben): nichts robust ueber 10 Jahre.
EMPFEHLUNG: Erwartung stark senken; auf Demo/1 Konto testen; MNQ NYSE 15 wieder einschalten; Gold-Bots nur mit kleinem Risiko,
da sie vor 2021 nicht funktionierten; weitere Suchen nur noch mit 2016-2026-Daten (zwei Epochen) und Muenzwurf-Kontrolle.
- r112: MNQ Gap-Fill (Nachbildung, 115 statt 173 Trades) 2021-26 PF 1,23 -> 2016-21 0,69 | Oel Stretch 1,00 -> 0,86. Auch diese halten vor 2021 nicht.

## Runde 113 – Zeit-Raster ueber BEIDE Epochen (2016-21 HistData, 2021-26 Futures), mit Muenzwurf  *** Kernbefund ***
~3.000 Zellen je Markt (178 Spannen x Trend x Vortag x 2R/3R). Beide Epochen PF > 1,15 (je >= 40 Trades): echt vs Muenzwurf
MNQ 185 vs 82 (6,2 % vs 2,8 %) | MES 31 vs 5 | MGC 60 vs 43 | MCL 16 vs 10.
Kreuzprobe (Auswahl PF >= 1,3 in einer Epoche -> Median-PF in der anderen): MNQ 1,13 / 1,10 (Muenzwurf 1,03 / 0,97) -> ECHT in beide Richtungen;
MES 1,02 / 0,91 (Muenzwurf 0,85 / 0,73) -> besser als Zufall, aber knapp; MGC 0,99 / 0,88 (= Muenzwurf 0,98 / 0,84); MCL 0,89 / 0,81 (= Muenzwurf).
SCHLUSS: Ein ueber 10 Jahre belegbarer Vorteil existiert nur fuer Ausbrueche in Trendrichtung (Trend >= 3) auf MNQ (schwaecher MES).
Gold- und Oel-Zeitbots: im 10-Jahres-Test nicht vom Zufall zu unterscheiden (ihr Erfolg 2021-26 = Regime/Glueck).

## Runde 114 – Index-Paket (5 MNQ + 3 MES) mit echter Kreuzprobe ueber Epochen
- Auswahl 2016-21 -> Test 2021-26: PF 1,14 (Jahre 0,76-1,30), Lucid 14 % bestanden, 0 % geplatzt, 86 % Zeit.
- Auswahl 2021-26 -> Test 2016-21: PF 0,96, Lucid 2 % bestanden.
-> Der MNQ-Vorteil ist real, aber klein (PF ~1,1) -> fuer schnelle Prop-Auszahlungen zu schwach.

# ===== ENDSTAND DER NACHT =====
Belegbar ueber 10 Jahre (2016-2026, zwei Epochen, Muenzwurf-Kontrolle, Kreuzprobe): nur ein kleiner Vorteil bei Ausbruechen in
Trendrichtung auf MNQ (schwaecher MES). Alles andere (Gold-/Oel-Zeitbots, Gap-Fade, Monatswende, Studien-Strategien, alle Suchen)
haelt entweder nicht vor 2021 oder ist vom Zufall nicht zu unterscheiden. Die starken Zahlen des Grundpakets 2021-26 sind
ueberwiegend Regime (Gold-Trend 2022-2026) + Auswahl mit Kenntnis dieser Jahre.
