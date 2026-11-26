# Nachtforschung 19./20.11.2026 (bis ca. 06:00 Berlin = 05:00 UTC)

Auftrag des Nutzers: viele Kombinationen testen (ICT-Bausteine aus LuxAlgo "ICT Concepts" als Key-Level, bekannte Indikatoren, eigene Ideen
aus Marktanalyse), Ziel **jede Woche eine Auszahlung**. Zwei Richtungen: **MFFU Builder 50K** (CME-Futures) und **live Vantage mit 300 EUR**.
Nicht stoppen; jede Stunde weckt eine Routine die Sitzung. Ab 05:00 UTC: Morgenbericht schreiben, Routine abschalten.

## Regeln (Standard des Nutzers)
- **NUR TICKDATEN** (Nutzer 19.11. 22:20): keine HistData-/Minuten-Tests. Mehrjahres-Pruefung entfaellt -> bei jedem Ergebnis Hinweis "nur ~1 Jahr".
- Echte Ticks (Binance, ~12/2025-11/2026): Gold XAU, Silber XAG, Platin XPT, EUR/USDT, BTC; 1-s-Raster `daten/hf/<A>_1s.parquet` (r469, neu bauen falls weg).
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
1. [x] r482: Kandidaten aus r481 robust? Nachbarschaft (Stop-Puffer, Pivot-Laenge 3/5/7, Gueltigkeit), Walk-Forward je Monat, Zufall 200x.
2. [x] r483: Bekannte Indikatoren als Filter/Einstieg (RSI, MACD, Bollinger, Supertrend, ADX, VWAP, Donchian, EMA-Kreuz, Sitzungs-ORB, Asien-Range,
       Vortageshoch/-tief) auf Ticks, gleiche Pruefung.
3. [ ] r484: Echte "Malaysian SnR" (A-/V-Level aus Schlusskursen an Wendepunkten, Gap-Level, frische/unberuehrte Level) als Key-Level: Abpraller/Bruch.
4. [x] r485: Portfolio aus den robusten Bausteinen ueber alle Maerkte -> Trades/Woche, Anteil Wochen im Plus.
5. [x] r486: MFFU-Builder-Simulation (Eval + Funded-Zyklen 48 h) fuer das Portfolio und fuer bekannte MNQ-Strategien (Sitzungsplan-Trades r252_trades.pkl,
       Hochzonen-Dip ueber NSXUSD-Ersatz) -> Wochen mit Auszahlung, Kosten der Evals, Netto/Monat.
6. [x] r487: Vantage-300-EUR-Simulation (Mindestlot, Risiko je Trade, woechentliche Entnahme, Ruin-Wahrscheinlichkeit).
7. [-] r488 entfaellt (Nutzer: nur Tickdaten). Stattdessen: Stabilitaet je Monat/Quartal und Halbjahr innerhalb der Tickdaten.
8. [x] Morgenbericht (Deutsch) + Lernprotokoll + Commit/Push -> backtest/MORGENBERICHT_2026-11-20.md (Lektion 156).

## Fortschritts-Log
- 21:57 Berlin: Plan angelegt, r481 fertig.
- 22:15 Berlin: r482 Robustheit: Gold FVG-Ruecklauf Asien+Trend 100 % der 216 Nachbarn PF>1 (Median 1,89), 10/12 Monate plus, p 0,005;
  Gold MSS Asien+Trend 96 % (Median 1,42); Silber FVG+Trend 92 % (1,24, n~140); Silber VI 100 % (n 30); Sweep+MSS 54 %, EUR FVG LC 25 % -> raus.
- ACHTUNG: r252_trades.pkl (Sitzungsplan) ging beim Container-Neustart verloren (*.pkl gitignored) -> Trade-Listen ab jetzt als CSV committen.
  r486 MFFU-Simulator fertig (nacht/r486_mffu_builder.py), braucht Trade-Listen (Sitzungsplan ggf. mit NSXUSD-Ersatz neu erzeugen).
- 22:20 Berlin: Nutzer: nur Tickdaten -> r488 (HistData) gestrichen. Weiter mit r483 (Indikatoren) auf Ticks.
- 22:05 Berlin (korrigiert): r483 Indikatoren auf Ticks: Gold 49/1.086 bestanden (AsienRange in NY, Vortag LondonOpen, EMA9/21 Asien, BB-Umkehr NY, Supertrend).
- r485 Portfolio 8 Kandidaten (Gold+Silber): im Auswahljahr PF 1,94, 11 Trades/Woche, 73 % Wochen plus (OPTIMISTISCH, gleiche Daten).
- r486/487 Konten im Auswahljahr: MFFU 250 $ ~2.000 $/Monat, Wochen mit Auszahlung 29 %; Vantage 300 EUR: Mindestlot 0,01 => 4-6 % echtes Risiko.
- r489 EHRLICH (Auswahl nur Lernteil, Test ab 28.07.2026 unberuehrt): Lernteil-Selektion -> Test: alle Maerkte Median PF 0,99 (Gold 1,18, 65 % > 1).
  Portfolio 10 Kandidaten im Test: PF 1,38, +38,8 R, 59 % Wochen plus, ABER max. Rueckgang 25,6 R (Lernteil 6,6 R).
  MFFU im Test: Auszahlungen Median 0, netto leicht negativ (Evals); Vantage 300 EUR im Test: RUIN (Mindestlot, Rueckgang).
- Naechstes: (a) r484 Malaysian SnR, (b) r490 Rueckgang-Begrenzung (Tagesstopp, max. gleichzeitige Positionen, nur Gold-Kern) im Testteil,
  (c) Vantage-Variante mit Cent-Konto/kleineren Lots pruefen (0,01 Lot = 1 oz zu gross fuer 300 EUR).
- 22:25 Berlin: r484 Malaysian SnR Gold: 19/570 bestanden, aber Familie ohne Vorteil (27 % PF>1, Median 0,90) -> Einzeltreffer = Zufall.
- r490 Rueckgang-Regeln im Testteil: Tagesstopp -2R PF 1,55 (DD 21R), Gold-Kern PF 1,53 (DD 14,7R), Kombi max2+Tag-2R+Woche-4R PF 1,55 (DD 18R).
- r491 Konten im Testteil: MFFU 75-150 $ keine Auszahlung in 17 Wochen (zu wenig Gewinn fuer 3.000 + 2.600); Vantage 300 EUR (nur Trades <= 4 % Risiko):
  kein Ruin, Entnahme in 12/17 Wochen, aber nur ~10 $/Woche.
- r492 MFFU Monte-Carlo (Testwochen-Bootstrap, 26 Wo.): 250 $ Risiko -> 92 % mind. 1 Auszahlung, Median 3 Auszahlungen, 12 % Wochen, erste nach ~67 Tagen,
  netto Median +4.200 $ / 26 Wo. Woechentliche Auszahlung NICHT realistisch (eher alle 4-6 Wochen nach ~2 Monaten).
- Naechstes: r493 rollierender Walk-Forward (monatliche Neuwahl aus Vormonaten) ueber alle Gold/Silber-Varianten -> ~8 echte Vorwaertsmonate.
- 22:20 Berlin: r493 Walk-Forward (monatliche Neuwahl der besten K aus 4.017 Varianten, Lernfenster 3 Monate, Gold+Silber, Maerz-Nov 2026):
  K=5 PF 1,08 (+10 R), K=10 PF 1,06 (+16 R), K=20 PF 1,06 (+41 R, 29 Trades/Woche); Zufallsauswahl deutlich schlechter (p 0,003-0,013), Wochen im Plus 53-55 %.
  => Ehrlichster Wert: Auswahl-Prozess bringt nur PF ~1,06-1,08 vorwaerts.
- 22:45 Berlin: r494 Familien-Walk-Forward (Parameter gemittelt, Fenster 3/6 Monate): PF 0,80-1,05 -> auch kein Vorwaerts-Vorteil.
  r495: Asien-Stunden-Drift erklaert Gold-Asien-Fund nicht (Regel PF 0,90). Gold-Familien parametergemittelt ueber das Jahr PF 1,18-1,29 (ICT Asien FVG/MSS/BOS,
  AsienRange NY, Vortag LondonOpen), 7-9/12 Monate plus, Oktober fuer fast alle negativ (nur In-Sample-Aussage).
- Naechstes: r496 David-V2 (nicht von mir auf diesen Daten gewaehlt, r468: PF 1,87) in MFFU- und Vantage-Simulation.
- 23:05 Berlin: r496 David-V2 auf Vantage 300 EUR: Gold-H4-Stops ~62 $/0,01 Lot (19 % des Kontos) -> ohne Filter Ruin; nur EUR: winzige Entnahmen
  (23-83 $ in 6-13/28 Wochen). MFFU fuer David nicht zulaessig (haelt ueber Nacht).
- r497 Einzahlung fuer Wochen-Entnahmen (Gold-Kern-Testwochen, 1 % Risiko, 50 % Entnahme): 300 EUR ~5 EUR/Woche, 3.000 ~49, 10.000 ~160 EUR/Woche
  (vorsichtig, Vorteil halbiert: 10.000 -> ~69 EUR/Woche); Entnahme in 63 % (vorsichtig 35 %) der Wochen.
- Naechstes: Gold-Kern (marktbasierte Familien: MSS Asien+Trend, AsienRange NY+Trend+ADX, Vortag LondonOpen+ADX) als strategy.py fuer das MT5-Geruest
  des Nutzers (Demo-Vorwaertstest), Signale gegen r493-Tick-Backtest abgleichen.
- 23:15 Berlin: Gold-Kern als MT5-Modul (backtest/mt5_bots/4_gold_kern, David-V2-Geruest): Signale 1:1 mit Tick-Backtest (r498: 58/58, 94/94, 43/43).
  r499 exakte Bot-Einstellung (3 Familien je 2R, Tagesstopp -2R): Jahr PF 1,81 (+68 R, 3,5/Woche, DD 5,9 R), Lernteil 2,06, Testteil 1,44 (+15 R, 59 % Wochen plus).
  (Familien wurden mit Kenntnis des ganzen Jahres gewaehlt -> Testteil nicht rein vorwaerts.)
- r500 Gegenprobe auf nie benutzten Maerkten: Silber PF 1,25/1,47/1,52 (1R/2R/3R, alle 3 Familien plus) -> stuetzt; Platin 0,73, EUR 0,68, BTC 0,66 -> verliert.
  => Vorteil nur bei Edelmetallen Gold/Silber 2026 (vermutlich Regime), keine allgemeine Struktur.
- Naechstes: Pine-Version Gold-Kern fuer MFFU (MGC) via TradingView/TradersPost; danach Morgenbericht vorbereiten.
- 23:05 Berlin: Pine-Version fertig: pine/gold-kern-mffu.pine (MGC 15 min, 3 Familien, 2R, Tagesstopp -2R, flat 16:50 NY, TradersPost-JSON).
  NICHT in TradingView kompiliert (kein Zugang) -> vor Nutzung im Pine-Editor pruefen.
- r501 Belastungstest Gold-Kern (echte Ticks): Kosten 0,35/0,50/0,70 $ je oz und Verzoegerung 0/5/30/60 s -> Jahr PF 1,67-1,77, Testteil 1,37-1,50
  (robust gegen Kosten/Latenz). Silber mit Gold-Kern-Regeln: Jahr PF 1,46-1,59, aber Testteil nur 0,99-1,09.
  Gold+Silber-Kern zusammen: 347 Trades (7,1/Woche), PF 1,67, +117 R, 65 % Wochen plus, Testteil PF 1,23.
- Naechstes: r502 Nachbarschaft der 3 Gold-Kern-Familien (Fenster +-30/60 min, ADX 15/20/25, Stop 1,0/1,5/2,0 ATR, EMA 100/200/300) Lern-/Testteil getrennt.
- 23:10 Berlin: r502 Nachbarschaft (Kerze 10/15/20 min, Zickzack 4/5/6, Fenster +-60 min, ADX 15/20/25, Stop 1,0/1,5/2,0 ATR, EMA 100/200/300; 2R, echte Ticks):
  Gold MSS Asien: 729 Nachbarn, Jahr 87 % PF>1 (Median 1,28), TESTTEIL 84 % PF>1 (Median 1,35) -> robusteste Familie.
  Gold AsienRange NY: Jahr 90 % (Median 1,22), Testteil nur 54 % (Median 1,03) -> Basis (PF 2,09) ist ein Glueckspunkt, echte Groesse eher PF ~1,1-1,2.
  Gold Vortag London: Jahr 58 % (Median 1,04), Testteil 21 % (Median 0,63) -> FAELLT DURCH, sollte raus.
  Silber: Lernteil stark (81-99 %), Testteil MSS 40 %, Vortag 27 %, AsienRange 66 % -> Silber nur bedingt.
  (Hinweis: Familien-Streichung nach Testteil ist selbst eine Auswahl -> der Testteil ist danach nicht mehr unberuehrt.)
- Naechstes: r503 Ausstiegsvarianten (Ziel 1-3R, Break-even, Zeitstopp, Trailing) fuer Gold MSS Asien + AsienRange NY, Wahl NUR im Lernteil, Testteil bestaetigen.
- 23:11 Berlin: r503 Ausstiege (Ziel 1-4R/keins, Break-even 1/1,5R, Trailing 1/2R, Zeitstopp 1/2/4 h; Wahl nur im Lernteil):
  Gold MSS Asien: alle 168 Varianten im Testteil PF>1 (Median 1,92); Lern-Bester 3R -> Testteil PF 1,80 (2R: 1,61); Zeitstopp schadet (lange halten bis 16:50 NY besser).
  Gold AsienRange NY: 98 % der Varianten Testteil PF>1 (Median 1,34); 2R ist schon nahe Lern-Optimum (Test 1,50).
  Break-even/Trailing ohne klaren Nutzen. Silber: Lern-Wahl uebertraegt sich schlecht (MSS Basis Test 1,04).
  => Gold-Kern v2 = MSS Asien (3R) + AsienRange NY (2R), Vortag London raus (r502). Nur ~140 Trades/Jahr (~2,7/Woche).
- Naechstes: r504 Konten fuer v2 vs v1 (eine Position gleichzeitig, Tagesstopp -2R): MFFU-Bootstrap (Jahr / nur Testwochen, Risiko 150-500 $), Vantage 300/1.000/3.000 EUR.
- 23:14 Berlin: r504 Konten (eine Position gleichzeitig, Tagesstopp -2R, MGC 1-40 Kontrakte, 26-Wochen-Bootstrap):
  v1 (3 Familien 2R): 165 Trades/Jahr (3,4/Woche), PF 1,82, Testteil 1,44. v2 (MSS 3R + AR 2R): 129 Trades (2,6/Woche), PF 2,13, Testteil 1,70.
  MFFU v2, 250 $ Risiko: alle Wochen 81 % mind. 1 Auszahlung, Median 2 Auszahlungen/26 Wo., erste nach ~107 Tagen, netto Median +1.900 $;
    nur Testwochen 75 %, +1.660 $; VORSICHTIG (Vorteil halbiert) nur 42 %, Median -107 $ (nur Eval-Gebuehr verloren).
  MFFU v2, 400 $ Risiko: 89 % / Median 3 Auszahlungen / +3.460 $ (Testwochen +2.020 $, vorsichtig +210 $, Median 3 Evals).
  Vantage 1 % Risiko: 325 $ -> KEIN Trade moeglich (0,01 Lot = 1 oz, Stop ~10-20 $ > 1 % von 325 $); 1.100 $ ~3 $/Woche; 3.300 $ ~32 $/Woche; 11.000 $ ~150 $/Woche.
  => Engpass ist die Haeufigkeit (2-3 Trades/Woche): woechentliche Auszahlungen sind mit diesem Kern nicht erreichbar.
- Naechstes: r505 ECHTER Aussertest: HistData-TICKS (Bid/Ask, keine Minuten!) Gold 2023-01..2025-11 laden (vor den Binance-Daten, nie benutzt)
  und Gold-Kern v1/v2 + Nachbarschaft unveraendert darauf testen.
- 23:24 Berlin: r505 ECHTER AUSSERTEST auf HistData-TICKS Gold (Bid/Ask, ms; 2023-01..2025-11, vor allen bisher benutzten Daten;
  Zeitstempel NY-Ortszeit geprueft: Tagespause 17-18 Uhr auch im Sommer; Median-Spread 2023 0,33 $, 2024 0,35-0,44 $, 2025 0,51-0,70 $):
  Gold-Kern v1: PF 0,88 (2023 0,69 / 2024 1,03 / 2025 0,96), Kosten 0,60: 0,81.
  Gold-Kern v2: PF 0,99 (2023 0,84 / 2024 1,07 / 2025 1,05), Kosten 0,60: 0,91.
  Nachbarschaft: MSS Asien 2023 0 % PF>1, 2024 87 %, 2025 40 %; AsienRange 16/58/71 %; Vortag 1/37/81 %.
  => DER GOLD-KERN-VORTEIL HAELT AUSSERHALB VON 2026 NICHT. Er war Marktphase (Edelmetall-Rallye 2026) bzw. Auswahl-Glueck.
     Passt zum ehrlichen Walk-Forward (PF ~1,06). Empfehlung: NICHT echt handeln; hoechstens Demo.
- Naechstes: r506 mit 4 Jahren Gold-Ticks neu suchen: alle 4.017 Varianten (wie r493) auf 2023/2024/2025 erzeugen;
  Lernen 2023-2024, Pruefen 2025, Test 2026 (Binance). Nur Familien, die in JEDEM Jahr PF>1 haben, zaehlen.
- 23:28 Berlin: r506 Gold auf 4 JAHREN echter Ticks (HistData 2023-25 + Binance 2026), alle 2.028 Varianten (ICT/Indikatoren/MSNR):
  (1) PF>1 in allen 4 Jahren: nur 15 von 2.013 (0,7 %). Median-PF je Jahr: 2023 0,72 | 2024 0,83 | 2025 0,91 | 2026 0,96.
  (2) Auswahl NUR nach 2023-24 -> 2025 PF 0,96-0,99 (Verlust), 2026 PF 1,04-1,28 (guenstige Phase).
  (3) Rollierender Walk-Forward 4 Jahre: PF 0,77-0,98 (Auswahl schlaegt Zufall, p 0,005, verliert aber trotzdem).
  (4) BRUTTO (ohne Kosten) Median-PF in jedem Jahr 1,00-1,05. Kosten je Trade: 2023 0,22 R, 2024 0,16 R, 2025 0,09 R, 2026 0,05 R
      (Stop-Abstand 1,57 -> 2,25 -> 4,02 -> 7,15 $). => Der "Vorteil 2026" ist hauptsaechlich die hohe Gold-Volatilitaet (Kosten relativ klein)
      plus Auswahl-Glueck, keine stabile Marktstruktur. Nach Kosten-Eimern: kein Eimer mit stabil Netto-PF > 1.
- Naechstes: r507 Nutzer-Bots (Haupt, David-V2, Divergenz) auf Gold/Silber-Ticks 2023-2025 (fuer mich unberuehrte Daten), r508 groessere Zeiteinheiten (1h/4h, Kosten relativ klein) ueber 4 Jahre.
- 23:44 Berlin: r508 Silber 2023-2025 (HistData-Ticks, Gold-Kern-Regeln): v1 PF 0,57/0,63/0,82, v2 0,65/0,63/1,00 -> klar negativ
  (Silber-Kosten 0,03 $ bei kleinen 15-min-Stops = sehr teuer in R).
- r507 Nutzer-Bots auf HistData-Ticks 2023-01..2025-11 (unveraendert, Mechanik wie r468; laeuft noch):
  David-V2 Original-Kombi XAU H4 + EUR H1: PF 0,82 (-21,8 R; 2023 0,62 / 2024 1,74 / 2025 0,47) -> haelt nicht.
  David-V2 NUR Gold H1: 125 Trades, PF 1,39, +26,4 R, JEDES Jahr plus (2023 1,12 / 2024 1,70 / 2025 1,36); 2026 (r468) PF 1,48
    -> einziger Kandidat, der in 4 Jahren positiv ist. Kostenrobust (Stop Median 9,4 $ = 0,03 R Kosten; Kosten 0,70 $: PF 1,29),
    Swap-Annahme 0,02 %/Nacht: PF 1,31. ABER: Vorteil fast nur Long (Long PF 1,76, Short 0,90) in einem Gold-Bullenmarkt 2023-26
    -> teils "Gold steigt"-Effekt; 47 % der Trades ueber 17 Uhr NY gehalten -> so NICHT MFFU-tauglich (kein Uebernacht).
- Lade GBPUSD/USDJPY-Ticks, um Davids volle Original-Konfiguration (EUR/GBP/JPY H1 + Gold H4) zu pruefen.
- 23:47 Berlin: r509 David-Logik auf Gold 4 Jahre (Vektor-Nachbau, 1.782 Nachbarn: TF 30/60/120/240, RSI, ATR-Stop, RR, Puffer, Absicherung, EMA):
  Basis H1 im Nachbau: 2023 PF 0,87 / 2024 1,35 / 2025 1,32 / 2026 1,42 (Bot-Original 2023 1,12 -> Ergebnis haengt an Details der Umsetzung).
  Long PF 1,88/1,58/1,36/2,31, Short 0,34/1,00/1,20/0,95. KONTROLLE zufaellige Long-Einstiege im Aufwaertstrend: PF 1,13/1,32/1,51/0,89.
  Nachbarn PF>1 in allen 4 Jahren nur 12 %; Median-PF je Jahr ~0,96-1,30. => David-H1-Gold ist ueberwiegend "Gold steigt" (Beta), keine stabile Kante.
- r507 weitere Bots 2023-25: David XAU H4 PF 0,43 | XAG H1 0,54 | XAG H4 0,70 | EUR H1 0,91 (2024 2,04, 2025 0,41) | EUR H4 0,66 -> David haelt nur auf Gold H1 (Beta).
- Gold-Kern MT5-Modul und Pine-Skript mit deutlicher WARNUNG "im Aussertest durchgefallen" versehen.
- Naechstes: r510 Tageszeit-Drift Gold ueber 4 Jahre (gibt es Stunden mit stabil positiver/negativer Rendite > Kosten?),
  r511 MFFU-Regeln als "Option": Erwartungswert je Eval OHNE Vorteil (Zufallshandel) bei verschiedenen Risiko-Groessen.
- 23:49 Berlin: r510 Tageszeit-Drift Gold 4 Jahre (878 Handelstage, 253 Halte-Fenster x Long/Short, netto 0,35 $):
  Stunden-Renditen wechseln von Jahr zu Jahr das Vorzeichen. Nur 4 von 506 Fenstern in allen 4 Jahren netto plus, bestes "Long 18-24 Uhr NY"
  mit t = 0,74 (nicht signifikant), Short-Fenster keines. => Keine nutzbare Tageszeit-Struktur.
- 00:01 Berlin: r507 komplett (Nutzer-Bots unveraendert, HistData-Ticks 2023-01..2025-11):
  DURCHGEFALLEN: David Original EUR/GBP/JPY H1 + Gold H4 PF 0,86 (-41 R; 2025 0,55), David XAU H4 0,43, XAG H1 0,54, EUR H1 0,91; Haupt XAG H1 0,98, EUR H1 0,89.
  IN 4 JAHREN POSITIV (2023/2024/2025 | 2026 aus r468):
    Haupt Gold H1:            PF 2,10 / 1,32 / 1,79 | 1,98  (62 + 10 Trades, nur ~1,7/Monat)
    Divergenz Gold/Silber H1: PF 1,08 / 1,17 / 1,74 | 1,25  (149 + 35 Trades)
    David Gold H1:            PF 1,12 / 1,70 / 1,36 | 1,48  (Long 1,76, Short 0,90)
    Divergenz H4: 1,82 / 2,49 / 5,03 | 0,66 (2026 nur 8 Trades)
  ABER: Haupt und Divergenz handeln NUR LONG; Gold stieg 2023-2026 von ~1.820 auf >4.000 $. Kontrolle (r509) zufaellige Longs im Aufwaertstrend:
  PF 1,13 / 1,32 / 1,51 / 0,89 -> die Bots liegen nur teils darueber. => Ueberwiegend Gold-Bullenmarkt-Beta; Haltedauer 15-72 h, 50-90 % ueber Nacht (nicht MFFU).
  (Unbekannt, ob die Bots vom Ersteller auf 2023-2025 entwickelt wurden -> dann waere es fuer sie kein Aussertest.)
- r511 MFFU als "Option" (Zufallshandel, 252 Tage): OHNE Vorteil (-0,07 R/Trade) bei 900 $ Risiko, RR 2, 1 Trade/Tag rechnerisch +3.200 $/Jahr Mittel,
  aber ~35 Evals (3.700 $ Gebuehren), 27 % der Jahre Verlust, nur ~9 % der Wochen mit Auszahlung. r511b Empfindlichkeit: bei -0,15 R/Trade ~0 $,
  bei -0,25 R/Trade -2.200 $; mit Listenpreis 153 $ deutlich schlechter. => Haengt voll an Regeldetails (Auszahlungs-Ablehnung, Regelaenderungen,
  "Gluecksspiel"-Klauseln nicht modelliert). KEINE Empfehlung, nur Einordnung: Prop-Firmen-Regeln wirken wie eine Option, woechentlich zahlt es nie.
- Naechstes: Stress-Test der Long-Bots in FALLENDEN/seitlichen Gold-Jahren: HistData-Ticks 2013-2015 (Gold -40 %) und 2021-2022 laden.
- 00:21 Berlin: STRESS-TEST Long-Bots in fallenden/seitlichen Gold-Jahren (HistData-Ticks, unveraendert):
  Haupt Gold H1: 2013 (Gold -29 %) PF 3,30 | 2014 0,74 | 2015 (-18 %) 1,11 | 2021 1,13 | 2022 1,06  -> zusammen mit 2023-26: 8 von 9 Jahren plus,
    153 Trades, +38,5 R (~4-5 R/Jahr, ~17 Trades/Jahr). David Gold H1: 2013-15 PF 1,00, 2021 0,66, 2022 1,14.
  r512 Kontrolle zufaellige Longs im Aufwaertstrend (gleiche Ausstiege 2 ATR / 2R): Rang des Haupt-Signals je Jahr 100/28/88/70/42/98/66/47/90 %
    (Mittel 70 %, Zufall 50 %, grob p ~ 0,02). In fallenden Jahren verlieren Zufalls-Longs (PF 0,55), Haupt bleibt plus -> echtes Timing + Trendfilter.
  => Robustester Fund der Nacht: Haupt-Logik (EMA150-Aufwaertstrend + RSI14 kreuzt 35 nach oben, Stop 2 ATR, Ziel 2R, nur Long) auf Gold H1.
     Aber kleine Ertraege (~4-5 R/Jahr) und Haltedauer ~1 Tag (63 % ueber Nacht).
- Naechstes: r513 Nachbarschaft der Haupt-Logik ueber 9 Jahre (TF/EMA/RSI/Stop/RR) inkl. Variante "flat 16:50 NY" fuer MFFU.
- 00:22 Berlin: r513 Nachbarschaft Haupt-Logik ueber 9 Jahre (225 Nachbarn je Variante):
  Basis H1 frei halten (Vektor-Nachbau): 3,04/0,93/1,15/1,14/1,20/2,93/1,61/1,61/2,48 -> 8/9 Jahre plus, +45 R.
  Nachbarn frei halten: nur 10 % mit >= 7/9 Jahren plus, 60 % Gewinn ueber 9 Jahre (Median +3,3 R). Nach Kerzenlaenge: H1 94 % plus (Median +21 R),
  30 min 32 % (-10 R), 2 h 57 % (+1,5 R). => Haupt-Einstellung liegt an einer guenstigen Stelle; H1 robust, Nachbar-Zeiteinheiten nicht.
  Variante flat 16:50 NY (MFFU): Basis +5,9 R in 9 Jahren, Nachbarn nur 32 % plus -> fuer MFFU (kein Uebernacht) UNBRAUCHBAR.
- 00:32 Berlin: (Worker-Neustart, Daten erhalten.) Divergenz/Haupt mit Silber in fallenden/seitlichen Jahren:
  Divergenz H1: 2013-15 PF 0,83 (0,68/0,75/1,16), 2021-22 0,92 (0,67/1,18) -> nur im Bullenmarkt gut, DURCHGEFALLEN.
  Divergenz H4: 2013-15 0,77, 2021-22 1,49, 2023-25 3,09, 2026 0,66 -> unstet (wenige Trades).
  Haupt Gold+Silber H1: 2013-15 1,11, 2021-22 0,77 -> Silber schadet. => Es bleibt NUR Haupt-Logik auf Gold H1.
- 00:57 Berlin: r515 SITZUNGSPLAN (MNQ-Plan L2 P2 C1 B1 W1 N3 I1, Signal-Logik 1:1 aus r252/Pine) erstmals auf TICKS:
  HistData NAS100-CFD-Ticks 2021-01..2025-11, 1-min-Kerzen aus Ticks, Ausfuehrung SEKUNDENGENAU, MNQ-Kosten (2,48 $ + 1 Tick Einstieg/Stop/flat).
  (Fehler gefunden und behoben: Sitzungs-Nummer mit asi8 -> Einheit Sekunden statt ns -> nur 1 Sitzung; jetzt einheitenunabhaengig.)
  Plan: 2.885 Trades, PF 1,24, +56.900 $ (5 J.), Schnitt +964 $/Monat, 59 % Monate plus, max. Rueckgang 8.000 $.
  JEDES Jahr plus: 2021 1,07 | 2022 1,56 | 2023 1,07 | 2024 1,38 | 2025 1,08. Bausteine: C 1,53, N 1,45, B 1,35, L 1,22, P 1,22, W 1,04, I 0,83.
  r515b: gleiche Signale mit alter Minuten-OHLC-Ausfuehrung PF 1,28 -> Ausfuehrung erklaert wenig; Abstand zu frueher (MNQ-Future 1m: PF 1,81)
  kommt von den Daten (CFD statt Future) und davon, dass der Plan damals auf den Future-Daten ausgewaehlt wurde.
  MFFU Builder (Plan-Groessen, 252 Tage): Auszahlungen Median 2/Jahr, erste nach ~145 Tagen, 4 Evals, netto Median +2.620 $/Jahr (25 % -430 / 75 % +4.490).
  => Bester MFFU-Kandidat (intraday, flat 16:00), aber auf fremdem Datenstrom deutlich schwaecher als frueher gemessen.
- Naechstes: NAS100-Ticks 2017-2020 laden (nie fuer den Plan benutzt) und Plan dort pruefen.
- 01:12 Berlin: r515c Sitzungsplan auf NIE BENUTZTEN NAS100-Ticks 2017-2020 (ohne News-Filter; Filter aendert 2021-25 praktisch nichts: PF 1,24 vs 1,24):
  feste Punkte: PF 0,98 (2017 0,91 / 2018 1,23 / 2019 0,98 / 2020 0,83), -2.800 $; MFFU: 0 Auszahlungen (Median).
  Punkte nach Kursniveau skaliert (SK = Kurs/16.000): 2017-20 PF 0,94 (0,82/1,31/0,99/0,75); 2021-25 PF 1,18 (2025: 0,92).
  => SITZUNGSPLAN HAELT AUSSERHALB SEINES AUSWAHL-ZEITRAUMS (2021-26) NICHT. Kein bestaetigter MFFU-Kandidat.
- Naechstes: r516 einfache Intraday-Momentum-Familien (ORB 09:30, Intraday-Momentum letzte halbe Stunde, erste 30 min) auf 9 Jahren NAS100-Ticks, ATR-skaliert.
- 01:14 Berlin: r516 NAS100 9 Jahre Ticks (2017-25), ATR-skalierte Intraday-Familien, flat 16:00, Kosten 1,74 Pkt:
  F1 ORB 09:30 (72 Varianten): PF>1 je Jahr 6/33/4/28/57/96/24/97/74 % -> nur Trendjahre 2022/2024; Median 4/9 Jahre plus, 39 % mit Gewinn (Zufallsrichtung 26 %).
    Beste (30-min-Box, 1R): 7/9 Jahre plus, +42 R, PF je Jahr 0,95-1,35 (ist aber die beste von 72 -> Auswahl).
  F2 Intraday-Momentum letzte Stunde/halbe Stunde: 0 % mit Gewinn. F3 erste 30 min: schwach (3-4/9 Jahre).
  => Auch auf 9 Jahren Nasdaq keine robuste MFFU-taugliche Intraday-Kante nach Kosten.
- 01:15 Berlin: r517 Haupt-Logik auf NAS100 H1, 9 Jahre Ticks (Kosten 2 Pkt): frei halten PF 1,15/0,61/1,29/1,28/1,20/0,34/1,57/1,45/1,23
  (7/9 Jahre plus, ~+14 R), ABER Rang gegen Zufalls-Longs im Mittel nur 57 % (2018/2022 = Index-Baisse -> Verlust) -> auf Nasdaq reines Markt-Beta.
  flat 16:00 (MFFU): ~0 R ueber 9 Jahre. => Haupt-Logik ist vor allem "im Aufwaertstrend long sein"; der Gold-Timing-Rang (70 %) kann auch Glueck sein.
- 01:39 Berlin: r518 Gold 2016-2020 nachgeladen (HistData-Ticks) -> Haupt Gold H1: PF 0,89 (2016 0,57 / 2017 1,68 / 2018 0,80 / 2019 0,82 / 2020 0,63),
  sogar in den Gold-Bullenjahren 2019-20 negativ. David Gold H1 2016-20: 0,84 (2020: 0,31).
  Haupt Gold H1 ueber 14 JAHRE (2013-2026): 240 Trades, PF 1,20, +31,6 R (~2,3 R/Jahr), max. Rueckgang 18,1 R, 9/14 Jahre plus, 2018-2020 drei Verlustjahre in Folge.
  Zufalls-Rang 2016-20: 7/62/47/39/15 % -> ueber 14 Jahre Mittel 57 % (p ~ 0,2) => KEIN signifikantes Timing; Rest ist Gold-Beta.
  => Auch der "robusteste" Kandidat ist ueber 14 Jahre nicht robust. Ehrliches Gesamtergebnis der Nacht: KEINE belastbare Kante gefunden.
- 01:45 Berlin: r519 Tages-Trendfolge (SMA 20-200, Momentum 20-250, Long/Short und nur Long; Spread + 4 %/1 % Finanzierung):
  Gold 2013-26: Kaufen+Halten +122 %; beste nur-Long-Regeln +61..+91 % (Sharpe ~0,3-0,4), Long/Short meist schlechter. NAS100 2017-25: Kaufen+Halten +413 %;
  SMA200 nur Long +188 % (Sharpe 0,81, 2022 -12 % statt -33 %). => Trendfolge auf Einzelmarkt = weniger Rueckgang, weniger Ertrag; keine Auszahlungs-Maschine.
- Naechstes: Datenquellen-Pruefung: HistData-Ticks fuer 2026 (Gold, Nasdaq) laden und mit Binance-2026 bzw. frueheren MNQ-Future-Ergebnissen vergleichen.
- 01:57 Berlin: r520 DATENQUELLEN-PRUEFUNG 2026 (Jan-Okt, gleicher Zeitraum):
  Gold-Kern auf HistData-Ticks 2026: v1 PF 1,71 / v2 1,64 (Binance: 1,90 / 2,21) -> HistData zeigt den 2026-Vorteil ebenfalls (etwas kleiner);
  das Durchfallen 2023-25 ist also Marktphase, KEIN Daten-Artefakt.
  Sitzungsplan auf NAS100-CFD-Ticks 2026: PF 1,69, +32.000 $ (10 Monate; L 1,90, P 1,66, N 3,80, W 1,51) -> passt zu frueheren MNQ-Future-Werten 2026.
  Sitzungsplan CFD-Ticks 2021-01..2026-10 gesamt: PF 1,31, +88.900 $, jedes Jahr plus (1,07/1,56/1,07/1,38/1,08/1,69); MFFU Builder: 70 % mind. 1 Auszahlung/Jahr,
  Median 2 Auszahlungen, erste nach ~150 Tagen, 4 Evals, netto Median +2.620 $/Jahr. ABER 2017-20 PF 0,98 -> entweder Ueberanpassung an 2021-26
  oder Marktwechsel seit 2021 (nicht unterscheidbar).
- 02:01 Berlin: r521 Sitzungsplan-Baustein P einzeln (Vorboersen-Box 09:15-09:30, erster 5-min-Schluss ausserhalb, bis 16:00), 10 Jahre NAS100-CFD-Ticks
  (NACHPRUEFUNG: P nach Sicht der r515-Bausteine herausgegriffen). Basis: 2017 1,04 | 2018 1,29 | 2019 1,02 | 2020 0,84 | 2021 0,99 | 2022 1,49 | 2023 1,11 |
  2024 1,43 | 2025 1,20 | 2026 1,72 -> ~+2.400 $/Jahr je MNQ. Nachbarn OHNE Ziel (48): 100 % Gewinn ueber 10 Jahre (Zufallsrichtung 38 %), Median 8/10 Jahre plus,
  Median-PF je Jahr 0,84-1,49; mit 2R-Ziel nur 42 %. 2017-20 (vor Auswahl): 67 % der Nachbarn plus. => Echter, kleiner Effekt "Trendtag: Box-Ausbruch bis Schluss halten".
  MFFU nur mit P (x4-x10 MNQ): 63-83 % mind. 1 Auszahlung/Jahr, Median 1, netto Median +400..+750 $/Jahr, 37-48 % Verlustjahre -> allein zu duenn.
- 02:04 Berlin: r522 Gegenprobe P-Idee auf GOLD 14 Jahre (Boxen 02:45-03:00, 08:05-08:20, 09:15-09:30; bis 16:50): alle Varianten Verlust
  (Median-PF je Jahr meist < 1) -> der Box-Ausbruch-bis-Schluss-Effekt ist aktienindex-spezifisch (bekanntes Intraday-Momentum bei Indizes), nicht Gold.
- Naechstes: S&P 500 (SPXUSD-Ticks) als zweiter Aktienindex fuer Baustein P (MES waere MFFU-tauglich).
- 02:06 Berlin: Sitzungsplan MFFU ueber ALLE 10 Jahre (CFD-Ticks 2017-2026, Start in jedem Monat 2017-2025): 47 % mind. 1 Auszahlung/Jahr,
  netto Median -107 $ (= 1 Eval-Gebuehr), 53 % Verlustjahre; nach Startjahr Median: 2017 -107 | 2018 +927 | 2019 -642 | 2020 -910 | 2021 +9.054 | 2022 -428 | 2023 -535 | 2024 +3.093 | 2025 +2.950.
- 02:25 Berlin: r523 Baustein-P-Idee auf S&P 500 (SPXUSD-Ticks 2017-2026, MES 5 $/Pkt, Stop 8/10/12 Pkt bzw. ATR): Basis 0,65/1,22/0,90/0,60/1,04/1,10/1,13/0,75/1,20/1,03;
  nur 5 % der 96 Nachbarn mit Gewinn ueber 10 Jahre (Zufallsrichtung 1 %) -> auf dem S&P traegt die Idee NICHT (Kosten relativ zur Tagesspanne ~3x hoeher als bei NQ;
  SPX-Ticks 2017-19 duenn). => P ist Nasdaq-spezifisch und nach Ergebnis-Sicht ausgewaehlt -> zerbrechlich.
- 03:00 Berlin: r524 ROHOEL (WTI-CFD-Ticks HistData 2017-01..2023-11; HistData bietet WTI-Ticks nur bis 11/2023), MCL-Kosten 0,045 $/bbl:
  (a) Box 08:30/08:45-09:00 bis Schluss: Median-PF je Jahr 0,77-1,13, nur 8 % der Varianten mit Gewinn -> nein.
  (b) H1 Trend-Ruecksetzer Long+Short (Haupt-Logik gespiegelt): -12,1 R, Rang gegen Zufall 48 % -> kein Timing.
     Auffaellig: Short-Seite jedes Jahr PF >= 1,02 (3,96/1,02/1,77/2,15/2,33/1,28/1,31), Long-Seite jedes Jahr < 1 -> nachtraeglich gefunden, wird gegengeprueft.
- 03:02 Berlin: r525 Rohoel NUR SHORT (Gegenpruefung): Basis (H1, EMA150, RSI65, 2 ATR, 2R) Rang gegen zufaellige Shorts im Abwaertstrend
  97/81/88/51/99/76/73 % (Mittel 81 %, grob p ~ 0,003) -> Timing in der Basis. ABER Nachbarschaft (239): nur 59 % mit Gewinn ueber 7 Jahre, Median 3/7 Jahre plus;
  H1 83 % plus, 30 min 32 %, 2 h 63 % -> wieder nur H1 (wie Gold-Haupt). Verdacht: Stundengrenzen-Zufall -> r526 Phasen-Test.
- 03:05 Berlin: r526 PHASEN-TEST (Stundenkerzen um 0/15/30/45 min verschoben):
  A Gold-Haupt long (14 J.): +28,0 / +16,8 / +6,0 / +15,2 R, 8-9/14 Jahre plus -> kein Grenzen-Artefakt, aber schwach (Beta + Rauschen).
  B Rohoel short (7 J.): +33,0 / +44,2 / +21,4 / +34,5 R, 7/7, 7/7, 5/7, 6/7 Jahre plus -> phasen-robust. Interessantester Nebenfund der Nacht,
    aber NACHTRAEGLICH gefunden, nur 7 Jahre, ein Markt, ~14 Trades/Jahr, haelt ueber Nacht (nicht MFFU). Bestaetigung braucht 2024-26-Daten (z. B. MCL-Futures).
- 03:12 Berlin: r527 AUSSERTEST Rohoel-Short auf Binance-WTI-Perpetual (CLUSDT-Trades, 04-11/2026, nie benutzt; Bewertung ab 17.04.):
  Short je Phase 0/15/30/45 min: PF 0,82 (10 Tr.) / 1,36 (12) / 1,67 (15) / 0,72 (17); Zufalls-Shorts ~1,0 -> NICHT bestaetigt (zu wenige Trades, gemischt).
- 03:22 Berlin: r528 Rendite-Zerlegung (aus Ticks, ohne Kosten): NAS100 2017-26 Tag +100 % / Nacht +190 % (Kaufen+Halten +479 %);
  S&P 2018-26 Tag +43 % / Nacht +97 %; GOLD 2013-26 COMEX-Tag (08:20-13:30) -42 % / Rest +297 % (Nacht > Tag in 12/14 Jahren) = bekannter Gold-Nacht-Effekt
  -> erklaert, warum US-Intraday-Long auf Gold kaum geht. Monatswechsel (Tag 1-3): Gold +0,14 %/Tag vs. +0,01 % sonst (10/14 Jahre), NAS100/S&P ~2x Durchschnitt.
- r529 Gold Tagessitzung SHORT als MFFU-Regel (48 Varianten, Kosten 0,35 $/oz): nur 40 % mit Gewinn ueber 14 J., Median 5/14 Jahre plus, Gewinne fast nur 2013-16 und 2026
  -> Effekt (~70 $/oz/Jahr) ~ Kosten einer taeglichen Runde (~88 $/oz/Jahr) -> nach Kosten nicht nutzbar.
- 03:32 Berlin: r530 MONATSWECHSEL als Regel (Kauf Schluss letzter Handelstag, Verkauf Schluss Tag k; Spread + 4 % Finanzierung; Kontrolle 2.000 Zufallsfenster):
  GOLD 2013-26 (165 Trades): k=1 +0,18 %/Trade (10/14 Jahre plus), k=2 +0,28 % (9/14), k=3 +0,38 % (9/14), k=4 +0,45 % (10/14); Rang gegen Zufall 99-100 % bei allen k.
  NAS100: +0,12..+0,30 %/Trade, Rang 51-72 %; S&P: +0,05..+0,24 %, Rang 60-72 % -> bei Indizes schwach.
  => Zweiter Nebenfund (Gold): echter Kalender-Effekt, aber nur ~12 Trades/Jahr, haelt ueber Nacht (nicht MFFU), +~5 %/Jahr auf den Nominalwert.
     Aus der r528-Zerlegung heraus gefunden (3 Maerkte x 4 Haltedauern getestet) -> Mehrfachtest-Vorbehalt, aber konsistent ueber alle k.
- 03:36 Berlin: r531 Monatswechsel als EINZEL-SITZUNG (CME 18:00-16:50, MFFU-tauglich), Gold 2013-26, Kosten 0,35 $/oz:
  alle Sitzungen -0,08 $/oz (PF 0,99). Sitzung 1 +2,44 (PF 1,37, 10/14 J.), 2 +0,91 (1,11), 3 +2,74 (1,51); Monatsende -1: -3,56 (PF 0,68), -2: -1,72 (0,78).
  Rang Sitzung 1 gegen Zufalls-Sitzungen nur 89 %; Binance-Gold 2026 Sitzung 1 im Schnitt -14 $/oz -> als Einzel-Sitzung deutlich schwaecher als ueber 1-4 Tage gehalten.
  => Muster (Monatsende schwach, Monatsanfang stark) sichtbar, aber nachtraeglich gesucht und 2026 nicht bestaetigt -> keine MFFU-Empfehlung.
- 03:44 Berlin: r530b Gegenprobe Monatswechsel auf SILBER (2013-15, 2021-25): erst Rang 94-100 %, ABER ein Ausreisser +96 % ist MEIN Artefakt
  (Silber-Jahre 2016-20 fehlen -> "Trade" 31.12.2015 -> 04.01.2021). Ohne ihn: Mittel +0,32 %, Median -0,01 % -> Silber schwach/kein Effekt.
  GOLD sauber: Tag 1 Mittel +0,20 %, Median +0,19 %, 10 %-getrimmt +0,20 %, keine Ausreisser (groesster +3,8 %). Gold-Effekt bleibt, Silber bestaetigt ihn nicht.
- 03:55 Berlin: r532 GOLD 2009-2012 nachgeladen (HistData-Ticks ab 03/2009, NIE benutzt) = echter Aussertest:
  MONATSWECHSEL Gold: k=1 +0,35 %/Trade, 60 % Treffer, 4/4 Jahre plus, Rang 98 %; k=2 +0,47 % (97 %), k=3 +0,58 % (95 %), k=4 +0,54 % (89 %) -> BESTAETIGT.
  Binance-Gold 2026 (11 Trades): k=1/2 -0,28/-0,23 %, k=3/4 +1,0 % -> gemischt (kleine Stichprobe).
  Haupt-Logik Gold H1 2009-12: PF 1,06/1,22/0,95/0,35 (-8,2 R), Rang 52/55/17/12 % -> erneut kein Timing.
  => Gold-Monatswechsel ist der einzige Fund der Nacht, der auf unberuehrten Jahren (2009-12) haelt: 18 Jahre, ~210 Trades. Aber nur ~12 Trades/Jahr, ueber Nacht.
- 03:59 Berlin: r533 Struktur Gold-Monatswechsel 2009-26 (211 Wechsel): Einstieg Schluss Tag -3/-2/-1 praktisch gleich (+0,22 % bis Tag +1,
  +0,46 % bis Tag +4) -> die letzten Monatstage sind neutral (-0,03 %), der Effekt sitzt in den ersten 1-4 Handelstagen. Nach Monat: 9/12 Monate positiv
  (Jan +0,85, Dez +0,61, Jun +0,54; Mai -0,39, Jul -0,19, Sep -0,10) -> nicht von einem Monat getragen.
- 04:05 Berlin: r534 Gegenprobe "Gold oder Dollar?": EURUSD-Monatswechsel 2023-25 Tag 1 +0,02 % (Rang 66 %), Tag 3 +0,19 % (95 %);
  Gold gleiche Jahre Tag 1 +0,47 % (Rang 99 %) -> Tag-1-Effekt ist ueberwiegend Gold, nicht Dollar-Schwaeche. XAUEUR 2013-26 laedt (Gold in Euro).
  Pine-Skript pine/gold-monatswechsel.pine zum Selbsttest (Jahre vor 2009) erstellt.
- 05:01 Berlin: r534b XAUEUR (HistData bietet Gold-in-Euro-Ticks nur 2013-2018): Monatswechsel Tag 1-4 +0,02..+0,06 %/Trade, Rang 76-82 %.
  Gold in Dollar GLEICHE Jahre 2013-18: Tag 1 +0,01 % (Rang 73 %), Tag 2 +0,01 %, Tag 3 +0,12 % (90 %), Tag 4 +0,15 % (92 %).
  => EINSCHRAENKUNG: Der Gold-Monatswechsel war 2013-18 (Gold fallend/seitwaerts) schwach; stark in 2009-12 und 2019-26 (Gold-Aufwaertsphasen).
     Also teils ebenfalls Marktphase. Euro-Gegenprobe in diesen Jahren nicht aussagekraeftig (Effekt dort in beiden Waehrungen klein).
- 05:05 Berlin: r535 Gold-Monatswechsel in GELD je 0,01 Lot (1 oz), 2009-2026 (211 Monate), Kosten + Finanzierung:
  k=1: Schnitt +3,6 $/Monat (Median +2,3), bester +91, schlechtester -237 $, max. Rueckgang 262 $, 14/18 Jahre plus.
  k=3: Schnitt +8,7 $/Monat (Median +5,4), bester +231, schlechtester -141 $, max. Rueckgang 340 $, 12/18 Jahre plus (2025 allein +905 $).
  => Mit 300 EUR und 0,01 Lot: ~3-9 $/Monat bei bis zu ~260-340 $ Rueckgang (= fast das ganze Konto) -> nicht sinnvoll. Sinnvoll erst ab ~10.000 $+.
- 04:59 UTC (05:59 Berlin): NACHT BEENDET. Morgenbericht final: backtest/MORGENBERICHT_2026-11-20.md. Lernprotokoll Lektion 156 ergaenzt.
  Stuendliche Routine wird abgeschaltet.
- 07:41 Berlin (Nachfrage "dann monatlich"): r536 Monate mit Auszahlung je 12-Monats-Fenster:
  MFFU Sitzungsplan 2017-26 x1: Median 0 (Mittel 1,1; 53 % der Jahre gar keine), x2: Median 1; nur 2021-26: Median 2 (30 % keine); >= 6 Monate in 0-2 %.
  MFFU Baustein P x4/x8: Median 1. Vantage (Entnahme = Gewinn ueber Startkapital): Gold-Monatswechsel Median 2/12 (5-9 $/Monat je 0,01 Lot; 325 $ Konto
  faellt bis 63 $ bzw. ins Minus), Haupt Gold H1 1 % Risiko Median 0/12. => Auch MONATLICHE Auszahlung ist mit keinem Kandidaten realistisch (eher 1-2 Monate pro Jahr).

## Fortsetzung 20.11. (Nutzer: "such weiter und teste weiter"; Ziel monatliche Auszahlung)
- 07:55 Berlin: r539 Tages-Mean-Reversion (Connors-Stil, nur Long ueber SMA200), aus Ticks, Kosten + 4 % Finanzierung:
  NAS100 2017-26: RSI2<15 Einstieg naechste Eroeffnung 107 Tr (11/J), +0,37 %/Tr, 69 % Treffer, PF 1,85, 8/10 J., Rang gegen Zufall 92 %; MOC PF 2,12 (94 %).
  S&P 2018-26: RSI2<15 Eroeffnung PF 2,09, 79 % Treffer, 7/9 J., Rang 99 %; RSI2<5 MOC PF 3,20 (Rang 100 %). 3-Down nur mit MOC gut.
  Gold: schwaecher (PF 1,2-1,7; 3-Down Eroeffnung Rang 99 %, 9/15 J.).
  => Erster Kandidat mit mehr Trades und Gegenprobe ueber 2 Indizes; Regel 2008 veroeffentlicht -> 2017-26 komplett nach Veroeffentlichung. Haelt ueber Nacht (Vantage).
- 08:01 Berlin: r540 Nachbarschaft Index-Mean-Reversion (Einstieg naechste Eroeffnung, 270 Nachbarn je Index):
  NAS100: 92 % PF>1, 76 % PF>1,3, Median-PF 1,67, Median 7/10 Jahre plus. S&P: 93 % PF>1, 81 % > 1,3, Median-PF 1,65, 6/9 Jahre. Ausstieg SMA5/RSI50/hoeherer Schluss 100 % > 1.
  MFFU-VARIANTE (Kauf 09:30 nach Signal, Verkauf 16:00 gleicher Tag, ohne Stop): NQ RSI2<15 ohne Trendfilter 318 Tage, +0,19 %/Tag (alle Tage +0,01 %), PF 1,43, 8/10 J.;
  RSI2<5..<25 ohne Filter alle PF 1,22-1,99. S&P RSI2<15/20 ohne Filter PF 1,31-1,32, 7-8/9 J. Trendfilter SMA200 schadet der Tagesvariante.
  => ERSTER MFFU-TAUGLICHER KANDIDAT mit Gegenprobe (2 Indizes) und robuster Nachbarschaft.
- 08:12 Berlin: r541 MFFU mit Index-Mean-Reversion als TAGESHANDEL (Kauf 09:30, Verkauf 16:00, sekundengenau, MNQ/MES-Kosten):
  NQ RSI2<15 ohne Stop: 318 Tr, +50 $/Kontrakt, PF 1,40, 8/10 J., schlechtester Tag -1.898 $; mit Stop 1/1,5/2 %: PF 1,22-1,29. SPX RSI2<20: +22 $/MES, PF 1,30 (Stop 1,5 %: 1,23).
  MFFU (Stop 1,5 %): 2-8 Kontrakte -> Monate mit Auszahlung Median 0 (bei 4 MNQ + 4 MES Median 1), 45-96 % der Jahre ohne Auszahlung, netto Median -430..-5 $.
  => Tagesvariante ist echt, aber zu duenn fuer MFFU-Regeln (Eval 3.000 + Puffer 2.600 bei ~30 Trades/Jahr). Die Kante steckt v. a. im Halten ueber Nacht.
- 08:19 Berlin: r542 VANTAGE-Konto (CFD, ueber Nacht) 11/2018-10/2026: NAS100 + US500 Mean-Reversion (RSI2<15 ueber SMA200, Kauf naechste Eroeffnung,
  raus Schluss>SMA5) + Gold-Monatswechsel (k=3); Entnahme = Gewinn ueber Hoechststand am Monatsende, Start 10.000 $:
  Hebel 1x: Monate mit Entnahme Median 7/12 (min 0), 50 % aller Monate, Schnitt 134 $/Monat, max. Rueckgang 12 %; 2x: 266 $/Monat, 22 %; 3x: 396 $/Monat, 33 %.
  Nur NQ+SPX: Median 5/12. => Erster Ansatz nahe "monatlich" - aber nur fuer groessere Konten (300 EUR -> ~4 $/Monat bei 1x).
- 08:27 Berlin: r538 Eroeffnungs-Luecken (Fade bis Vortagesschluss / Fortsetzung, sekundengenau, 96 Varianten): S&P nichts (Median-PF 0,88-0,98);
  NQ nur "Fortsetzung bei Luecke nach oben" 12/12 PF>1, aber Median-PF 1,08 (+7 $/Trade) -> zu duenn (und long-lastig). Kein Kandidat.
- 08:34 Berlin: r537 Vorab-Filter "nur hohe 20-Tage-Schwankung" hilft nicht (P: beide Haelften PF ~1,22-1,26; MR-Tag: ruhig 1,53 / unruhig 1,31).
  P + MR-Tageshandel NQ (je 1 MNQ) 2018-26: JEDES Jahr plus (9/9), PF 1,31, +38.500 $. MFFU x5: Median 2 Auszahlungsmonate/Jahr, netto +2.300 $.
  r543 2-Jahres-MFFU: auch im Jahr 2 nur Median 1-2 Monate mit Auszahlung (6-15 Evals in 2 Jahren) -> Puffer 2.000 $ zu klein fuer die Schwankung.
  => MFFU monatlich braucht Ertrag/Rueckgang-Verhaeltnis weit ueber dem Gefundenen. Naechstes: mehr Indizes (DAX, FTSE) fuer das Vantage-Portfolio.
- 08:45 Berlin: r545 (Probelauf) Gold "3 Down" (Kauf naechste Eroeffnung, raus erster hoeherer Schluss) 2009-26: 114 Tr, +0,21 %, 72 % Treffer, PF 1,71, Rang 100 %;
  Portfolio NQ+SPX+Gold-Monatswechsel+Gold-3-Down Hebel 1x: Median 6/12 Monate Entnahme, 149 $/Monat je 10.000 $, Rueckgang 10 %.
  r546 Mean-Reversion SHORT unter SMA200 (Fueller fuer Baissejahre): wenige Trades (12-34 in 9 J.), Gewinn fast nur 2022 (+6..+13 %); ohne Trendfilter Verlust -> nur schwacher Zusatz.
  DAX/FTSE/Nikkei-Tageswerte aus Ticks werden gebaut (r544).
- 09:32 Berlin: r545 Mean-Reversion auf weiteren Indizes (Kassasitzung aus HistData-Ticks 2017-26): DAX PF 1,40 (70 % Treffer, 7/10 J., Rang 83 %),
  FTSE PF 0,73 (Rang 16 % -> durchgefallen), Nikkei PF 1,13 (Rang 66 %). Alle 5 Indizes zusammen verschlechtern das Konto (gleichzeitige Verluste, Rueckgang 27 %).
  Bestes Vantage-Portfolio bleibt NQ + SPX + Gold-Monatswechsel (+ Gold-3-Down): Entnahme in 6-7/12 Monaten, ~134-149 $/Monat je 10.000 $ bei Hebel 1x, Rueckgang 10-12 %.
  Pine zum Selbsttest: pine/index-mean-reversion.pine (Jahre vor 2017, z. B. SPX ab 1990).
- 09:44 Berlin: r547 Gold-Mean-Reversion als Einzel-Sitzung (MGC, 18:00-16:50): RSI2-Varianten ~0; "3 Down" ueber SMA200 +32 $/MGC, PF 1,56, 9/15 J.
  r548 MFFU mit 4 Intraday-Stroemen (P, MR-Tag NQ, MR-Tag SPX, Gold-3-Down-Sitzung; Korrelation P/MR ~0, MR-NQ/MR-SPX 0,82):
  je 1 Kontrakt 2018-26: +50.800 $, 8/9 Jahre plus, max. Rueckgang 4.200 $, 64 % Monate plus.
  MFFU x2-x4: Monate mit Auszahlung Jahr 1 Median 1-2, Jahr 2 Median 2; netto Median +2.600..+2.900 $/Jahr, 25 %-Quantil +800..+1.100 $ (positiv), 5-9 Evals in 2 J.
  => Bestes MFFU-Ergebnis bisher: positiver Erwartungswert, aber ~2 Auszahlungen/Jahr, nicht monatlich (Rueckgang 4.200 $ > Puffer 2.000 $).
- 11:31 Berlin: r549 RENKO mehrjaehrig (Prozent-Steine 0,25-2 %, Minutenschluesse aus Ticks; NQ 10 J., SPX 9 J., Gold 18 J.; 576 Varianten):
  Trend L/S (Kontrolle Zufallsrichtung): nur GOLD 1 % PF 1,20 vs 0,87 (6/6 > 1), aber nur ~9,5/18 Jahre plus; NQ/SPX PF 0,69-0,97 (Indizes laufen zurueck).
  MR long: schlaegt Zufalls-Long gleicher Haltedauer nur in 50-63 % (Indizes) bzw. 27-42 % (Gold) der Varianten -> kaum Timing ueber den Markt-Drift hinaus.
  => Renko bringt auf grossen Skalen nichts Neues; die RSI2-Tagesregel (Rang 92-99 %) ist klar besser. (Frueher r353-r370: kleine Renko-Steine nach Kosten negativ.)
- 11:37 Berlin: r550 Heikin-Ashi + 3-Linien-Break (Tag): Gold HA-Trend L/S scheinbar PF 1,35 (14/18 J.), SPX HA-MR PF 1,72 usw.
  r551 STRENG (Ein- UND Ausstieg naechste Eroeffnung): Gold HA L/S PF 0,92, NQ 0,81, SPX 0,86; nur-Long ~1,14 (= Markt-Drift, Rang gegen Zufall 15-60 %).
  => EIGENER FEHLER ERKANNT: r550 stieg zum Schluss des Farbwechsel-Tages aus - dieser Schluss erzeugt den Wechsel erst (Vorgriff). Heikin-Ashi-Funde sind wertlos.
  r552 GLEICHE PRUEFUNG fuer die Index-Mean-Reversion: Ausstieg naechste Eroeffnung NQ PF 2,17 / SPX 2,51; Pruefung+Ausstieg 15:55 NQ 1,80 / SPX 2,26;
  Signal 15:55 + Kauf 16:00 NQ 2,19 / SPX 1,90 -> Mean-Reversion BESTEHT die Vorgriff-Pruefung (kein Artefakt).

## BTC-Fokus 20.11. (Nutzer: "Konzentriere dich auf Bitcoin ... 2.000-3.000 EUR/Monat, Start 500 EUR, Vantage/Binance")
- r553 Daten: Binance-Spot-1s-Kerzen 2019-01..2026-10 (dl_btc_1s.py; v1-Fehler: alles NaN -> behoben), Minutenkerzen daten/btc_1m.parquet, Funding daten/btc_funding.csv (Long zahlte 11,6 %/J).
- r554 neue Ideen (Netzrecherche): 21-23 UTC long besteht echten Aussertest 2023-26 (V3 CAGR 18 %, MaxDD -29 %; Taker tot). NYSE-geschlossen/Wochenende: beschreibend ja, Strategie mau.
  Intraday-TSMOM: erste halbe Stunde nichts; Tagesverlauf -> letzte halbe Stunde +4 Bp, aber geschrumpft. Trend (SMA/Donchian/Vola-Ziel) long stark, Short schwach.
  Eigener Fehler v1: Uhrzeit-Masken um 1 h verschoben -> halte() in btc_lib.
- r555 Ueberlebende: CME-Wochenende mitgehen PF 1,34-1,39 (V3), Rang 96 %; Ichimoku 1D long CAGR 40 %; Wochenend-Sprung tot.
- r556 Bot T (Trend-Ensemble long, Vola-Ziel) + W (Wochenende 2R) + U (21-23 UTC): V3 CAGR 93 %, MaxDD -39 %, Sharpe 1,49; 2025 -12 %, 2026 -4 %.
- r557 Robustheit: Haelften 118/70 %/J, doppelte Kosten 69 %, 36 Gewichte alle positiv; Funding-Carry in flachen Phasen -2,2 %/J (verworfen).
- r558 Trend long/short: schlechterer Sharpe -> bleibt nur Long.
- r559 Kapital fuer 2.000 EUR/Monat im Mittel: ~29k (Backtest) / ~58k EUR (realistisch); aus 500 EUR unmoeglich (Hebel 1: ~34 EUR/Monat).
- Bot: mt5_bots/5_btc_bot (strategy.py = Backtest, Rauchtest mit Fake-MT5). Bericht: BTC_BERICHT_2026-11-20.md.

## MNQ 1-Minute + ICT/LuxAlgo + Malaysian SnR (25.11.; Nutzer: "1 min chart ok, MNQ 5 Jahre", "ICT mit FVG, IFVG, ORB", "LuxAlgo ICT Concepts", "Malaysian SnR hoehere Zeiten")
- r560 Daten: echte MNQ-Minuten 5 J. nicht kostenlos (Databento-Schluessel fehlt) -> Nutzer waehlt Ersatz: Nasdaq-100 1-Min-OHLC 2020-01..2026-10 aus HistData-Ticks
  (daten/nq_1m_hd.parquet; Datenrepo TruePicoSohn/BTC histdata/NAS100_1m/). Abgleich mit echtem MNQ 09/25-09/26: Korrelation 1-Min-Renditen 0,92, Richtung 93 %, kein Zeitversatz.
- r561 Intraday-Momentum (Gao u. a.: Tag -> letzte halbe Stunde): verliert (PF 0,82-0,93). Nur Vormittag -> Nachmittag PF 1,10 (t 1,7, 3/7 Jahre) -> nichts.
- r562 Aussertest ICT-Baustein I (Tages-IFVG -> 1m-IFVG, r219/r220, gefunden 08/21-09/26): 01/2020-07/2021 PF 0,30 (N 40) -> faellt durch.
  ABER: Ersatzdaten erzeugen nur 80/118 gleiche Trades, auf gemeinsamen Trades PF 1,16 statt 2,45 (19 % andere Ausgaenge) -> CFD-Ersatz fuer enge 1-Min-Stops zu ungenau.
- r563 LuxAlgo "ICT Concepts" nachgebaut (Quelle pine/fremd/ict_concepts_luxalgo.pine, Standardwerte = Nutzer-Einstellungen), 300 Varianten (MSS+FVG, IFVG, ORB+FVG, ORB, OB, Breaker; 1m/5m; Killzones):
  Median-PF 0,85 (mit) vs 0,80 (gegen); nur Breaker-Retest traegt: 5m, 09:30-12, Stop am Swing: PF 1,07/1,11/1,16 (1R/2R/3R), 6-7/7 Jahre, Gegenrichtung 0,83-0,85.
- r564 Malaysian SnR (A/V-Level 1h/4h/Tag, fresh/Flip): allein Median-PF 0,90 (gegen 0,79), nichts besteht; als Naehe-Filter zu wenige Trades und richtige Rolle nicht besser
  als falsche; Storyline-Filter widerspruechlich (4h hilft Breaker 1,25 vs 1,09, 1h umgekehrt 1,09 vs 1,22) -> kein Nutzen.

## Fehler-Audit ICT/MSNR + echte Databento-Daten (25.11.; Nutzer: "schau dass du keine Logikfehler drin hast, auch im Testprogramm")
- Gefundene Logikfehler in r563/r564 (v1) -> nacht/ict_lib.py (v2):
  1. Limit gefuellt schon bei exakter Beruehrung (bevorzugt "perfekte" Beruehrungen) -> jetzt erst 1 Tick durch.
  2. Fuellminute: Gegen-Stop zaehlte auch bei Extrem VOR der Fuellung (Kontrolle benachteiligt), Ziel in Fuellminute nie geprueft -> fester Kerzenpfad fuer mit/gegen.
  3. Modell A nahm auch gebrochene FVG. 4. Mehrere OB/Breaker je Kerze ueberschrieben sich. 5. Fehlende Nachmittagsminuten -> Uebernacht-Ausstieg.
  6. Luecke ueber den Stop bei Fuellung verworfen (statt Sofort-Ausstieg). 7. r564: np.maximum(a, b, c) = 3. Argument ist Ausgabepuffer -> ATR zu klein.
  8. In v2 selbst fand das Testprogramm: Pfad der Fuellkerze fuer "gegen" ueberschrieben -> behoben.
- Testprogramm nacht/test_ict_lib.py: T1 21 Handrechnungen, T2 unabhaengiger Referenz-Simulator auf 4.000 Zufalls-Setups identisch, T3 Abschneide-Test
  (kein Vorgriff in lux 1m/5m und msnr), T4 FVG = pandas, T5 Zufalls-Einstiege brutto ~0 -> 0 Fehler (Ersatz- UND echte Daten).
- Databento (Schluessel nur in geschuetzter Scratch-Datei, nie im Repo): MNQ 1m 2019-05..2026-11 alle Kontrakte (14,87 $), NQ 1m 2010+ (20,38 $, Batch),
  MNQ-Trades 2 Jahre ganze Sitzung (660,55 $, Batch GLBX-20261125-XA8CYG8EJE) -> Datenrepo TruePicoSohn/BTC databento/. Lokale Alt-Marktdaten geloescht (gesichert/neu ladbar).
- r563b echter MNQ (v2): Median-PF mit 0,86 / gegen 0,85; 8 von 300 Varianten beide Haelften >= 1,1 (gegen 0). Breaker 5m NY Swing PF 1,15/1,21/1,24, 5-7/7 Jahre,
  gegen 0,78-0,80. ORB30 Stop Gegenseite PF 1,14-1,17, 6/7 Jahre.
- r564b echter MNQ: MSNR-Abpraller verliert (0,76-0,92); als Gegenprobe faellt auf: DURCHBRUCH durch fresh Tages-Level (RTH) PF 1,13-1,49, 6-8/8 Jahre -> neue Hypothese.
  Filter (Naehe/Storyline) uneinheitlich -> kein Nutzen.
- r565 VORAB festgelegt (Commit 4fdd448): Aussertest NQ 2010-2018 fuer Breaker, ORB30, MSNR-Tag-Durchbruch.
- r565 Aussertest NQ 2010-2018 (VORAB festgelegt, feste 1,74 Pkt Kosten): Breaker PF 0,89-0,92 (1/9 J.), ORB30 0,71-0,76 (0/9), MSNR-Tag-Durchbruch 0,81-1,02 -> alle NICHT bestanden.
  NQ 2019-26 bestaetigt MNQ (1,13-1,38) -> Daten/Maschine ok.
- r565b ERGAENZUNG (nicht vorab festgelegt; Grund: feste Punktkosten bei NQ 2.000-7.000 = 3-10x hoehere relative Kosten): Kosten + R-Grenzen kursproportional:
  MSNR-Tag-Durchbruch PF 1,13-1,27 (8/9 J.; brutto 1,18-1,35) | Breaker 1,04-1,07 (6-7/9; brutto 1,09-1,12) | ORB30 0,94 (brutto 0,98) -> nur MSNR-Durchbruch traegt ueber 16 Jahre.
- Tick-Kette: Fehler im Abholskript (Datum aus falschem Namensteil -> alle Tage gleicher Zielname, nach Tag 1 Abbruch) -> behoben (Regex), 2 Instanzen (vorwaerts mit Git, rueckwaerts ohne).
- 25.11. ~13:10: Databento sperrt das Konto ("403 auth_account_locked - locked for security reasons") waehrend 4 paralleler Downloads. Alle Prozesse gestoppt,
  Schluesseldatei geloescht. Gesichert: 137 von 625 Tick-Tagen (2024-11..2025-01, 2025-11..2026-01, 2026-10..11), MNQ 1m 2019-26, NQ 1m 2010-26 - alles im Datenrepo.
  Fortsetzen nach Entsperrung mit NEUEM Schluessel: DBK=... python3 nacht/db_ticks.py GLBX-20261125-XA8CYG8EJE (ueberspringt vorhandene Tage; nur EINE Instanz).
- r566 Tick-Pruefung (137 Tage): Minutenmodell = Ticks (gleiches Vorzeichen 100 %, Korrelation 1,0). Breaker Tick PF 1,59/1,36 (2R/3R, N 59), MSNR-Durchbruch
  Tick PF 1,30-1,96 (N 15, Stop-Order-Schlupf kostet etwas). Auf echtem MNQ ist das Minutenmodell genau (anders als beim CFD-Ersatz).
- 25.11. 13:19: neuer Schluessel = ANDERES Databento-Konto (bezahlter Auftrag dort unsichtbar). Nutzer bestaetigt Neukauf der Luecken: 2025-02-01..2025-11-23 (225,35 $,
  Job GLBX-20261125-R3DCXA88L5) + 2026-01-14..2026-10-15 (291,15 $, Job GLBX-20261125-WLTF5HXBEV) = 516,50 $. 4 parallele Instanzen (Nutzerwunsch, Risiko erneute Sperre benannt).
- r567 Volumen (Nutzer: "POC, VAL, VAH ... volumen"), gepruefte Maschine, echter MNQ 2019-26 + vorab festgelegter NQ-Aussertest 2010-18 (kursproportionale Kosten):
  80-%-Regel (1 x 30-Min-Schluss in VA) MNQ PF 1,23/1,37 (gegen 0,78) -> NQ 2010-18 1,03-1,07 (4-6/9 J.) NICHT bestanden; ORB30 MNQ 1,13-1,17 -> NQ 0,90-0,94 nein.
  VA-Abpraller 0,77-0,92, VA-Ausbruch 0,90-0,95, nackter POC 0,93, Volumen-Klimax 0,86-0,91, RVOL-Filter verschlechtert ORB. -> bestaetigt Lektion 19 ueber 16 Jahre.
  Eigene Fehler in r567 vor/waehrend des Laufs behoben: gleichzeitige Limits (Reihenfolge), gestriger POC fehlte, Nacht-Volumen in Klimax-Statistik,
  Kandidaten-Zuordnung None/NaN, und WICHTIG: Klassenbreite + Kostenfaktor aus rueckwaerts angepasstem Kurs (NQ 2010 ~3x zu hoch) -> jetzt Rohkurs.
- r568 Level-Prinzip (vorab: bestaetigt, wenn >= 3/5 Level-Arten im Durchbruch in NQ 2010-18, MNQ 2019-22, MNQ 2023-26 Median-PF >= 1,10): nur L4 (MSNR Tag) -> NICHT bestaetigt.
  Robust: ABPRALLER verlieren bei allen Level-Arten in allen Zeitraeumen (0,60-0,98). Durchbruch: MSNR Tag 1,18/1,50/1,41; Vorwoche 1,28/1,10/1,05; Vortag 1,08/1,00/1,25; Nacht ~1,0.
- r569 Placebo (Zufalls-Level gleicher Entfernung, jeder Tag): MSNR-Tag-Durchbruch 2010-18 PF 1,13-1,22 vs. Zufall 1,06-1,11 (Rang 70-100 %);
  2019-26 1,24-1,62 vs. 0,97-1,10 (Rang 100 %). Eigener Fehler v1: Placebo nur an Tagen mit spaeterer echter Beruehrung (Zukunftswissen) -> behoben.
- 25.11. ~13:40: auch das NEUE Databento-Konto gesperrt ("auth_account_locked"), wieder bei 4 parallelen Downloads -> Prozesse gestoppt, Schluesseldatei geloescht.
  Gesichert 245 von 625 Tick-Tagen. Bezahlt, aber noch nicht geladen: Auftrag R3DCXA88L5 (2025) und WLTF5HXBEV (2026) im neuen Konto, XA8CYG8EJE im alten.
  Fehlend: ca. 2025-03-17..2025-10-21 und 2026-02-12..2026-09-18. Lehre: nie mehr als 1 Download gleichzeitig; Schluessel nicht ueber den Chat.
- r570 Tick-Suche (Nutzer: "PF > 2,5 mit > 2 Trades/Tag"): 197 RTH-Tage echte MNQ-Trades, 6 Orderflow-Familien (Delta-Impuls, Sweep, Absorption, Delta-Divergenz,
  grosse Prints, VWAP-Abstand) x 45 Einstellungen x 2 Richtungen, Ausfuehrung auf Ticks (Schlupf + 1,24 Pkt). Zufalls-Einstiege brutto -0,08 (Maschine fair).
  Ergebnis: 0 Kandidaten mit PF >= 2,5; bestes "mit" Such-PF 0,90, bestes "gegen" 1,05 (genau 2 Trades/Tag) -> Test 0,78. Median-PF 0,67.
  -> bestaetigt Lektion 41/155: im Sekunden-/Minutenbereich ist der Brutto-Vorteil kleiner als die Kosten; viele Trades/Tag = sicherer Verlust.
- r571 Indikator-Bibliothek einzeln (20 Indikatoren x 5m/15m x 3 Ziele, 16-Jahre-Protokoll): 0 von 120 bestehen (mit UND gegen); Median-PF 0,76-1,04 -> Lektion 45 ueber 16 J. bestaetigt.
- r572 Buendel: A) 6 Filter fuer MSNR-Tagesdurchbruch - keiner hilft vorab-gemaess; NACHTRAEGLICH auffaellig: Durchbruch GEGEN den Tagestrend (Vortag < SMA20 -> long usw.)
  PF 1,45/1,73/1,97 vs. ohne 1,17/1,63/1,40 vs. mit Trend 0,95/1,55/1,11 (N 160/76/69) -> Hypothese, braucht neue Daten (anderer Markt / spaetere Zeit).
  B) 20 Indikatoren x 5 Trendfilter: 0 von 100 bestehen. C) Buendel = MSNR-Durchbruch allein: PF 1,17/1,68/1,42, ~+4.200..5.400 $ je MNQ und Zeitraum.
- r573 (Nutzer: "100 weitere Indikatoren"): TA-Lib 0.8.3 installiert, 127 Signale (14 Oszillatoren Zonen-Rueckkehr, 18 Nulllinien-Kreuze, 26 gleitende
  Durchschnitte x 20/50, Baender, SAR, OBV/AD, Hilbert-Zyklus, NATR, 61 Kerzenmuster) x 5m/15m x Ziel 2R/15:55 = 508 Varianten, 16-Jahre-Protokoll.
  "mit" 0 von 508 bestanden; "gegen" 4 von 508 (Groessenordnung Zufall), alle "Oszillator verlaesst Extremzone -> FOLGEN" auf 15m:
  CMO14 +-50 15:55 1,12/1,44/1,12; ULTOSC 30/70 2R 1,16/1,35/1,13 + 15:55 1,14/1,66/1,12; BOP-SMA14 +-0,3 15:55 1,27/1,23/1,16. Median-PF 0,93-0,97.
- r573b vorab festgelegte Nachbarschafts-Pruefung dieser Familie (8 Oszillatoren x 3 Schwellen x 10/15/30m x 2 Ziele = 144): nur 24 % >= 1,05 in allen drei
  Zeitraeumen, 15 % >= 1,10, Median schwaechster Zeitraum 0,98 -> VORAB-URTEIL: NICHT robust (Einzeltreffer = Auswahl aus 508). Umkehr-Regel: 0 %.
- r574 (Nutzer: "100 weitere Strategien"): 101 regelbasierte Strategien (Eroeffnungsimpuls, Gap-Fade/-Fortsetzung, Uhrzeit-Momentum, Mittagsumkehr, Nachtspanne,
  Inside Day/NR4/NR7, Vortagesschluss-Magnet, Initial Balance, Wochentag, Monatswechsel, Volatilitaetsphase, ORB-Fehlausbruch, Nachmittags-Trendtag, Pivot/Camarilla,
  runde Zahlen, Gap-Schluss; Kerzen-Regeln 5m/15m: Serien, Expansionskerze, Schluss am Extrem + Volumen, VWAP-Rueckkehr, Ruecksetzer im 60m-Trend, Donchian mit
  60m-Trend, Turtle Soup, enge Kerze nach Expansion) x 2 Ziele = 202 Varianten, 16-Jahre-Protokoll. "mit" 12 bestanden, "gegen" 3 (Zufall). Die 12 sind fast alle
  EINE Familie: Intraday-Momentum (Eroeffnungsimpuls 30m, Gap + 15m-Bestaetigung, Momentum 10:00/10:30/13:00) + 1x "Montag long". Median-PF 0,97-1,00.
- r574b vorab festgelegte Familien-Pruefung (560 Nachbarn: 14 Uhrzeiten x 5 Schwellen x 2 Stops x 2 Ziele x 2 Referenzen): 27 % >= 1,05 in allen drei Zeitraeumen,
  Median schwaechster Zeitraum 0,99 -> NICHT robust. Mehr als Drift: Short-Seite allein Median 1,03/1,20/1,00. Am besten Vormittag 10:00-11:30 mit Stop 0,25 ATR
  (nachtraeglich: 60 % >= 1,05). Hauptbeitrag aus MNQ 2019-22 (Median 1,27), sonst 1,03-1,05. Jahre (10:30, k 0,2): 12/17 positiv.
- r574c S&P-500-Aussertest der Vormittags-Teilfamilie (HistData-CFD 2010-26, voruebergehend geladen und wieder geloescht, MES-Kosten 1 Pkt kursproportional):
  43 % >= 1,05 in beiden Zeitraeumen, Median 1,08/1,06 (gegen 0,89/0,88) -> VORAB-URTEIL knapp NICHT bestaetigt. Ein echter, aber kleiner Effekt
  (brutto klar, netto PF ~1,05) - zu schwach zum Handeln.

## MFFU Builder 50K: jeden Monat 2.000 $? (25.11.; Nutzer: "mffu 50k builder account (eval/funded) jeden Monat Auszahlung von 2k")
- Websuche 25.11. bestaetigt die Regeln vom 19.11. (Puffer 2.100 $, Auszahlung alle 2 Tage, min 500 $ / max 2.000 $, 50 % Konsistenz, 80/20, Tagesverlust
  1.000 $ weich, 40 Micros) und NEU: nur EIN Sim-Funded-Konto (50K) gleichzeitig -> kein Hochskalieren ueber mehrere Konten.
- r575 Konto-Simulation (Eval 107 $ als Monats-Abo angenommen, Start jeden Monat 2010-08..2025-11, je 12 Monate, Risiko 250-1.000 $/Trade):
  S1 MSNR-Tagesdurchbruch (3,5 Trades/Monat, +0,149 R, PF 1,31): Monate >= 2.000 $: 0-0,1 %; Netto/Jahr Median -1.391..-588 $ (2019-25 bis +851 $).
  S3 Vormittags-Momentum 10:30 (unbestaetigt, 11,8/Monat, PF 1,17) und S4 = S1+S3 (15,3/Monat): Monate >= 2.000 $: max 1 %; bestes Netto/Jahr Median
  ~+1.500 $ (S4, 600-1.000 $ Risiko), 25 %-Quantil negativ, 8-12 Evals/Jahr. In KEINEM Startjahr 12 von 12 Monaten >= 2.000 $.
- r575b Anforderung: 2.000 $ Trader-Anteil = 2.500 $ brutto/Monat bei 2.000 $ nachlaufendem Verlustlimit. Normalmodell: Bruch in 12 Monaten bei Sharpe 1: ~85 %,
  2: 68 %, 4: 22 %, 6: 2 %. Echte Stroeme: Sharpe/Jahr 0,78 (MSNR), 0,75 (Momentum), 0,98 (beide). -> Ziel braucht etwa die 6-fache Qualitaet jeder gefundenen Kante.

## Sitzungs-Eroeffnungen + Volumen (25.11.; Nutzer: "ny open, asia open, london open etc ... und co", "wo am meisten volumen ist")
- r576 Teil A Volumenprofil (echtes Databento-Volumen, Anteil am Tagesvolumen): NY-Kassa 09:30-10:00 = 12-14 % in 30 Min (09:30-09:35 allein 2,8-3,7 %),
  NY 10:00 ~10 %, London-Schluss (11:00 NY) ~6 %, NY 14:00 ~4 %, US-Daten 08:30 ~2 %, London 08:00 ~1 %, Asien/Frankfurt/CME-Start 0,3-0,9 %.
- r576 Teil B (vorab, 10 Eroeffnungen x 42 Varianten: ORB folgen/Fehlausbruch, Eroeffnungsimpuls, Vorlauf faden, Vorspanne-Ausbruch; Tagesgrenze 18:00 NY):
  "mit" 2 von 420, "gegen" 1 von 420 = Zufallsniveau. Median-PF: Asien/Europa 0,71-0,91 (Kosten zu gross gegen die kleinen Bewegungen), NY 09:30/10:00 ~1,0.
- r576b Nachbarschaft der Treffer: K1 "Vorlauf 240 Min vor 09:30 faden" 29 % (Median je Zeitraum 1,12/1,11/1,09, schwaechster 0,97) -> NICHT robust;
  K2 "Impuls nach London-Schluss" 10 % -> Zufall.
- r576c Buendel fuer MFFU (nur beschreibend): MSNR + K1 + Momentum 10:30: 20 Trades/Monat, Sharpe/Jahr 1,10 -> Monate >= 2.000 $: max 1,3 %; Netto/Jahr Median
  bis ~+2.400 $ (mit zwei unbestaetigten Bausteinen). 12 x 2.000 $ in keinem Jahr.

## Pruefprogramm 2 (Nutzer: "schau dass dein Backtesting-Programm perfekt ist und keine Fehler hat") - nacht/test_neu.py, Ergebnis 0 Fehler
- T6 sim() auf CME-Tag (Tagesgrenze 18:00) = unabhaengiger Referenz-Simulator (4.500 Zufalls-Setups, alle Uhrzeiten) + Invarianten; T7 Zufallseinstiege Nacht/Tag brutto ~0;
  T8 MFFU-Kontosimulator gegen 13 Handrechnungen; T9 Abschneide-Tests aller Setup-Generatoren; T9b NEU Abschnitt INNERHALB des Tages (15:00 NY, 8 Tage)
  mit Gegenprobe (absichtlich falsche Regel wird an 5/8 Tagen erkannt); T10 Sommerzeit der Eroeffnungen; T11 MSNR-R; T12 test_ict_lib.py (T1-T5) 0 Fehler.
- Gefundene und behobene EIGENE Fehler: (1) r574 Z "runde Zahl": Schrittweite aus dem Schluss des LAUFENDEN Tages (Zukunft) -> Vortag;
  (2) r574 S "letzter Handelstag im Monat" aus der naechsten Datenzeile (Zukunft aus den Daten) -> NYSE-Kalender (Paket holidays);
  (3) r575/r576c MSNR: R aus geplantem statt echtem Fuellkurs (bei Eroeffnung durch das Level im Mittel 0,88 R daneben, 2 von 315 Trades).
  Der alte Abschneide-Test (Mittag) konnte (1)/(2) nicht finden, weil angeschnittene Tage (< 300 Min) wegfallen -> T9b.
  Neu gerechnet: r574 Bestanden-Listen unveraendert (Z gegen 15:55 1,10/1,09/1,23 statt 1,09/1,09/1,21), r575/r576c nur kleine Verschiebungen, r576 Teil B identisch.
- Benoetigte Pakete (Container ist fluechtig): pip install TA-Lib holidays

## Nur Nasdaq + Tick-Betrieb (25.11.; Nutzer: "warum wieder Download? nur MNQ", "ICT FVG mit Malaysian SnR als Ziel oder Eintritt", "auch Tages-/Wochen-/Monats-POC/VAL/VAH",
## "verschiedene Timeframes 1/2/3/5/15/30 min", "benutze erst mal die Tickdaten bis ich OHLCV sage")
- r577 (MSNR auf S&P/Gold/Oel) NICHT ausgefuehrt: HistData-Downloads auf Nutzerwunsch sofort geloescht; ab jetzt nur Nasdaq (NQ 2010-18 als Vorlauf desselben Index).
- r578 FVG (3 Kerzen) + Level als Ziel/Einstieg/Durchbruch, Level = MSNR Tag/4h und Volumenprofil Vortag/Vorwoche/Vormonat (POC/VAH/VAL, VA 70 % wie r567),
  8 Zeitebenen 1-60 Min, 464 Varianten, 16-Jahre-Protokoll: 15 "mit" / 0 "gegen" bestanden, 11 mit Nachbar-Zeitebene -> fast alle Familie A1 "Limit an der nahen
  FVG-Kante, Ziel = naechstes Level" (5-30 Min, MSNR-Tag/4h, VP-Monat/-Woche), PF 1,11-1,40, ~1-2,5 Trades/Tag. 1-3 Min verlieren (Median 0,73-0,78), B/C schwach.
  Pruefprogramm test_r578.py: 0 Fehler (VA = r567 exakt, Level-Zuordnung, FVG = pandas, Abschnitt innerhalb des Tages + Gegenprobe).
- r578b vorab Nachbarschaft (180: 4 TF x 5 Level x Puffer x Gueltigkeit): 49 % (Soll 50 %), Median schwaechster 1,05 -> VORAB-URTEIL knapp NICHT robust.
  Long und Short positiv; Vertreter 10m MSNR-Tag 15/17 Jahre > 1. Staerkste Teile: MSNR-Tag 75 %, 30m 78 %, Puffer 0,25 68 %, Gueltigkeit 24 72 % (nachtraeglich).
- r578c Tick-Abgleich (245 Tage): Minute = Tick (Vorzeichen 99-100 %, Korrelation 1,0); 10m MSNR-Tag Tick-PF 1,51 (417 Trades).
- tick_basis.py: 1-Min-Kerzen + Orderflow (Kaeufer/Verkaeufer, Grossauftraege >= 10) aus den Ticks; = Databento-Minuten zu 99,8-99,99 %.
- r579 Familie REIN auf Ticks (Kerzen/Level je Block aus Ticks, Anlauf 10 Tage, Tick-Ausfuehrung, 169 Handelstage): A0 FVG-Kante 2R 10m 1,29 / 15m 1,29 / 30m 1,56;
  A1 10m MSNR-4h 1,32 (alle Bloecke > 1,29), 10m MSNR-Tag 1,22, 15m MSNR-Tag 0,95; VP-Level meist < 1. Gegenrichtung 0,41-0,91.
- r580/r580b Orderflow-Filter (Delta der Verdraengungskerze, Delta vor dem Fill, Grossauftraege): feste Schwellen -> Gruppen zu ungleich; Drittel mit Grenzen aus
  Block 0, geprueft in Block 1/2: KEIN Filter hilft (oben > unten nur 1-2/5 Basen). Der Ruecksetzer in die FVG kommt fast immer mit aggressiver Gegenseite.
- r581 MFFU Builder 50K mit FVG-Familie (Nutzer gab OHLCV frei; 16 J., Start jeden Monat, 12 Monate, konto() aus r575):
  in R gemessen (feste $-Risiko-Groesse!): F1 10m FVG-Kante Ziel MSNR-Tag 42 Trades/Monat, +0,084 R, PF 1,10, Sharpe/Jahr 0,70; F2 MSNR-4h PF 1,02; F3 FVG 2R PF 0,98 (!);
  F4 30m MSNR-Tag PF 1,12; K1 F1 + MSNR-Durchbruch Sharpe 0,79; K2 F1 + F4 Sharpe 0,90.
  Bestes Konto: K1 bei 250-400 $ Risiko: Netto/Jahr Median +2.500..2.600 $ (25 % -142..+391 / 75 % +4.350..4.690), Monate mit Auszahlung 17-20 %, Monate >= 2.000 $ 3-4 %,
  14-20 Evals/Jahr; F1 allein 400 $: +2.351 $/Jahr Median. 12 x 2.000 $ in keinem Jahr. -> Ziel 2.000 $/Monat weiter unerreichbar (verlangt Sharpe ~6).
- Mess-Falle: PF in PUNKTEN (r578: 1,14-1,30) ueberschaetzt die Kante fuer ein Konto mit festem $-Risiko je Trade: kleine Stops bekommen mehr Kontrakte, die festen
  Kosten (1,74 Pkt) wiegen dort mehr -> in R nur PF 1,10 (F1) bzw. 0,98 (F3, in Punkten 1,07).

## Eigene MNQ-Tick-Analyse (25.11.; Nutzer: "Tickdaten MNQ-Markt analysieren und selber Sachen, Indikatoren und Strategien entwickeln")
- r582 Mikro-Minuten aus 245 Tick-Tagen (daten/tick_micro_1m.parquet): 1-Kontrakt-Auftraege, Grossauftraege >= 10, Sweeps, Up/Downticks, VWAP. Entwicklung nur Block 0+1.
  Marktbild (RTH): ~629.000 Trades und ~1,18 Mio. Kontrakte je Tag, mittlere Auftragsgroesse 1,88; Volumen: 34 % 1-Kontrakt-Auftraege, 7,4 % >= 10, 27 % Sweeps.
  09:30-10:00 3,5x so viele Trades je Minute wie mittags. Preiswirkung 1,8 Pkt je 100 Netto-Kontrakte/Min; Orderflow erklaert 65 % der Minuten-Kursaenderung (gleichzeitig).
  Renditen kaum autokorreliert (-0,03..+0,03), Orderflow Lag 1 +0,08..0,10.
  Vorhersage (IC, 25 eigene Indikatoren x 5 Horizonte): 19/145 "stabil" (= etwa Zufallsniveau bei ueberlappenden Horizonten). Inhaltlich: Grossauftrags-Netto 60 Min
  -> naechste 15-60 Min gleiche Richtung (IC bis 0,08), OFI 60 und Momentum 60 aehnlich; "Fluss ohne Preis" (Kaufdruck ohne Kursanstieg) -> Gegenrichtung.
- r583 vier Strategien VORAB (Grenzen nur aus Block 0+1), Block 2 einmal getestet (Tick-Ausfuehrung, 30 Min halten, Kosten):
  T1 Grossauftrags-Fluss PF 0,95 / 1,62 / TEST 1,61 (N 67); T2 Momentum 60 0,91 / 1,74 / 1,16; T3 Absorption 0,93 / 1,45 / 1,14; T4 Mischung 0,80 / 1,82 / 1,12.
  -> VORAB-URTEIL: alle NICHT bestaetigt (Block 0 = Nov 2024-Maerz 2025 verliert ueberall); 2 von 3 Bloecken positiv -> moeglicher Regime-Effekt.
  Block 2 ist jetzt verbraucht. Echte Bestaetigung nur mit NEUEN Tick-Tagen: die bezahlten, noch nicht geladenen ~380 Tage (2025-03..10, 2026-02..09) nach Databento-Entsperrung.

## Neue Tick-Tage + Bestaetigungstest r584 (25.11.)
- Nutzer gab neuen Databento-Schluessel (im Chat -> rotieren!) und "lade mit 4", "hol dir ohne mich zu fragen was dir fehlt": Konto 3, 380 Tage neu bestellt (395,45 $:
  J1 GLBX-20261125-QDC8UP37RP 2025-03-14..10-22, J2 GLBX-20261125-P4B7HQT9GS 2026-02-11..09-20, J3 GLBX-20261125-LXUPWV5HPU 2026-11-24), 4 Instanzen + Waechter + Committer.
  Eigene Fehler: (1) Waechter-Muster "403" traf "28,403 Trades" -> Fehlalarm, alle gestoppt, neu gestartet; dabei (2) 2026-09-17 halb geschrieben und beim Neustart
  uebersprungen -> beschaedigt. Behoben: Waechter ignoriert Fortschrittszeilen (getestet), db_ticks schreibt atomar (tmp + rename), bricht bei 401/403 sofort ab.
  Danach Konto 3 GESPERRT ("locked for security reasons", ~17:10, kurz nach Ende der 4 parallelen Downloads) -> 3. gesperrtes Konto, jedes Mal nach Parallel-Downloads.
  Stand: 625 von 626 Tick-Tagen (2024-11-24..2026-11-24, ohne 2026-09-17) im Datenrepo; Nutzer: "die Tage reichen".
- r584 (vorab festgelegt, Commit vor Datenankunft): T1 Grossauftrags-Fluss (echter Aussertest) PF N1 1,00 / N2 0,77; T3 Absorption (echter Aussertest) 1,20 / 0,92;
  T2 Momentum 0,96 / 0,78; T4 Mischung 1,02 / 0,91 -> ALLE NICHT bestaetigt. Die eigenen Tick-Indikatoren tragen auf frischen Daten nicht.
  FVG-Familie auf Ticks (nur Praezisionspruefung, Zeitraeume steckten in der Minuten-Auswahl): A0 10m 2R 1,14 / 1,22; A1 10m Ziel MSNR-4h 1,37 / 1,12 (vorab-gemaess
  "bestaetigt"); A1 10m MSNR-Tag 1,04 / 1,00; A1 30m MSNR-Tag 0,95 / 1,46. Achtung: in R gemessen (Konto mit festem Risiko) waren A0/A1-4h ueber 16 J. nur PF 0,98 / 1,02 (r581).

## Nutzer-Pine-Skripte getestet (25.11.; "versuch mal die zu testen") - pine/nutzer/
- r585 Nachbau 3in1 + VB 85 (Ticks 625 Tage + 16 J. Minuten, TV-Kosten 0,62 $/Seite + 1 Tick bzw. streng 1,74 Pkt); test_pine.py 0 Fehler (unabhaengige V3-Umsetzung
  193/193 Trades gleich, Abschnitt innerhalb des Tages, Gegenprobe). Eigener Fehler behoben: Tage mit < 300 RTH-Minuten / ohne 16:00-Kerze wurden vor dem Einstieg
  verworfen (Zukunftswissen) -> jetzt Ausstieg zur letzten vorhandenen Minute; Ergebnisse kaum veraendert.
  V3 Noise-Area (Zarattini/Aziz/Barbon): Ticks PF 1,26 (412 Trades); 16 J. TV 1,36 / 1,28 / 1,30, streng 1,33 / 1,25 / 1,28 -> besteht das 16-Jahre-Protokoll.
  VB 85: Ticks 1,83 (96 Trades, ~TV 1,9); aber NQ 2010-18 1,23 (streng 1,10), MNQ 2019-22 1,22 (1,06), 2023-26 2,01 -> Kante v. a. Hausse 2023-26, nur long.
  V1 5-Min-ORB (Zarattini/Aziz): 1,17 / 1,14 / 1,06, Ticks 1,04 -> laesst nach. V2 Gao (letzte 30 Min): 0,84-1,00 -> verliert.
- r587 V3 vorab-Nachbarschaft (54: Lookback 10/14/20 x Mult 0,8/1,0/1,2 x VWAP-Trail an/aus x Takt 15/30/60): 100 % >= 1,05 in allen 3 Zeitraeumen (streng),
  91 % >= 1,10, Median schwaechster 1,15 -> VORAB-URTEIL ROBUST. Long und Short positiv in allen Zeitraeumen; 13/17 Jahre > 1 (2010 0,08, 2011 0,71, 2019 0,83).
- r588 MFFU Builder 50K mit V3 (feste MNQ-Zahl, streng): Sharpe/Jahr 0,86, ~1.975 $/Jahr je MNQ, schlechtester Tag -1.110 $ je MNQ -> Monate >= 2.000 $: 0 %;
  Netto/Jahr Median -1.391 (1 MNQ) .. +102 $ (8 MNQ); V3 + VB 85: bis +637 $. -> robust, aber fuer 2.000 $/Monat bei 2.000 $ MLL viel zu schwankend.
- r586 Malaysian SnR "Rand & Mitte" auf TICKS (5m und 1m Chart, 2 J.): Nutzer-Einstellung SL 3 Ticks / TP 200 Ticks: PF 0,30 (5m) / 0,29 (1m), 1 % Treffer
  (TV zeigte 2,8 = Kerzen-Simulationsfehler bei Mini-Stops); Standard (SL 100 Ticks) 0,94; erweiterte Fassung 0,75-0,76; nur Cont Fresh A 1:2: 1,14 (5m, N 123) / 1,06 (1m).
  Reversal verliert immer (0,65-0,91), Continuation leicht positiv (1,03-1,14). Hinweis an Nutzer: Basis-Fassung loescht in TV beim 4h-Check ggf. SL/TP einer gerade
  gefuellten Position (in der erweiterten Fassung behoben); MGC-Fassung nur auf MNQ getestet (keine Gold-Daten mehr).

## Bots kombinieren (25.11.; Nutzer: "was denkst du, wenn man die besten Bots kombiniert?") - r589
- Tages-Korrelationen niedrig (0,03-0,32). Sharpe/Jahr einzeln: V3 0,86 | FVG 10m MSNR-4h 0,96 | MSNR-Durchbruch 0,74 | VB 85 0,48 | V1 ORB 0,48.
  Mischung V3 + VB 85 + MSNR + FVG: Sharpe 1,33 (2010-18 0,94-1,08, 2019-22 1,50, 2023-26 1,67-1,92); nur robuste V3 + MSNR: 1,04. (Beste aus 26 nachtraeglich gewaehlt.)
- MFFU Builder 50K mit der Mischung (3-6 MNQ je Strom): Netto/Jahr Median +2.016..2.558 $, Monate mit Auszahlung 15-18 %, Monate >= 2.000 $ < 1 %.
- Eigenes Konto, 4 MNQ je Strom (16 Micros): Monat Mittel 1.767 $ (2019-26: 2.376 $), Median 1.011 $, 62 % Monate positiv, 39 % >= 2.000 $, schlechtester Monat
  -8.198 $, max. Rueckgang -13.178 $, 4/17 Jahre leicht negativ (2010-18 auf heutiges Kursniveau skaliert, strenge Kosten).

## Mehrere Prop-Konten / Schneeball (25.11.; Nutzer: "mit 10 Accounts das 10-fache", "ein Account kostet 70 $ ... mehrere Konten holen") - r590
- Alle Konten handeln dieselben Trades (Mischung V3 + VB 85 + MSNR + FVG, je 3 MNQ, strenge Kosten), MFFU-Builder-Regeln je Konto, 70 $ EINMALIG je Versuch
  (statt 107 $/Monat), Start jeden Monat 2010-08..2024-11, je 24 Monate. Selbsttests: konto2 = konto (r575) bei Auszahlungen; 10 Konten = genau 10 x 1 Konto.
- 1 Konto: Netto 24 Mon. Median 6.225 $ (25 %: 2.821, schlechteste 5 %: +1.359), Monate mit Auszahlung 18 %, Monate >= 2.000 $: 1 %.
- Sofort 10 Konten (700 $): Median 62.250 $ (25 %: 28.212, 5 %: +13.594), Gebuehren 4.900 $, Jahr 2 Median 47.978 $ - aber nur 18 % der Monate mit Auszahlung
  (alle Konten zahlen an denselben Tagen aus -> mehr Konten glaetten NICHTS).
- Schneeball bis 10 (Start 1 Konto, 50 % jeder Auszahlung in neue Konten): Median 28.625 $ (5 %: -390, 8 % Verlustfaelle); bis 20: Median 45.903 $ (25 %: 10.930).
  -> Schneeball verliert gegen "sofort 10", weil die ersten Monate nur 1 Konto arbeitet; lohnt nur, wenn die 700 $ fehlen.
- Grenzen: MFFU Builder 50K vermutlich nur 1 Funded-Konto (Quellen uneinig, 25K: 2); im Live-Stadium werden Sim-Konten zu EINEM Live-Konto zusammengelegt.
  10 Konten = mehrere Firmen mit eigenen Regeln (nicht simuliert). Mischung nachtraeglich als beste von 26 gewaehlt; VB 85/FVG nicht robust -> live weniger erwarten.
- Eigener Fehler: Code-Ausschnitt aus r575 per index('if __name__ ...') - der Text steht schon in Zeile 15 (split-Aufruf) -> leerer Ausschnitt, NameError.
  Behoben: Suche ab der Definition, jede Ersetzung per assert genau 1x; Selbsttest war zuerst zu streng (Monate nur mit Abo-Gebuehr) -> ueber alle Monate verglichen.

## Tick-Marktbild "wer kauft/verkauft wann und wie" (25.11.; Nutzer: "2 Jahre Tickdaten - warum, wann, wie gekauft/verkauft wird, neue bessere Strategien") - r591/r592
- r591a: 10-s-Kerzen + Marktauftraege aus 625 Tagen (Fills mit gleichem Zeitstempel + Seite = 1 Auftrag; gegen reine Python-Referenz geprueft, 2 Tage, alle Summen gleich).
  Eigener Fehler im PRUEFcode: pandas shift() macht ns-Zeitstempel zu float -> benachbarte Zeitpunkte verschmelzen; Referenz daher in reinem Python.
- r591b Marktbild NUR Entwicklungsjahr (2024-11-24..2025-11-23; Jahr 2 gesperrt):
  WIE: 63 % der Auftraege sind 1 Lot (29 % des Volumens), 2-9 Lots 52 %, >= 20 Lots nur 0,6 % der Auftraege / 9 % des Volumens; Groesse je Auftrag ~2,0-2,2 rund um die Uhr.
  WANN: 09:30-10:00 = 12 % des Tagesvolumens, 10:00 9 %, nachts je 30 Min 0,4-1 %. Preiswirkung je 100 Netto-Kontrakte nachts 3-5 Pkt, RTH 1,8-2,4 Pkt (Buch tiefer).
  Kein verlaessliches Uhrzeit-Muster der Kursrichtung (|t| <= 2 bei 46 Fenstern = Zufallsniveau).
  WER: gleichzeitig bewegen 2-19-Lot-Auftraege den Kurs am staerksten (2,5 Pkt/100), Grossauftraege 0,95; 1-Lot-Netto NEGATIV (-1,4, t -14: Kleinauftraege
  kaufen in fallende Kurse). Vorhersage naechste 15 Min: R2 0,1 % (nur 1-Lot +0,38, t 2,3).
  Grossauftraege kommen NACH der Bewegung (-5 Min: +6,6 Pkt in ihre Richtung, >= 6 in 30 s: +19 Pkt) und danach nur +0,1..0,4 Pkt (>= 100 Lots: ~1-2 Pkt) -> Stops/
  Hinterherlaufen, kein Informationsvorsprung jenseits der Kosten. Absorption/Erschoepfung: Effekte < Kosten bzw. Zufall.
  Einzige auffaellige Spur: erster Bruch von OR15/Overnight/Vortages-Level mit viel Volumen +12 Pkt (15 Min) / +20 Pkt (60 Min), t ~2 je Richtung.
- r592 Volumen-Bruch VORAB festgelegt (r592_vorab.json, Commit vor dem Test; Minuten-Fassung = Tick-Fassung 706/707 Brueche): Entwicklung PF 1,48 (Gegenprobe wenig
  Volumen 1,04). TEST Tick-Jahr 2: PF 0,72 (N 130), alle 27 Nachbarn 0,45-1,15 -> NICHT bestaetigt. 16 Jahre Minuten: 0,92 / 0,93 / 0,98, Nachbarn 0 % -> NICHT robust.
  Nur 2025 (= Entwicklungsjahr) PF 1,15. -> Die Volumen-Spur war ein Zufallsfund eines Jahres.

## Breiter Suchlauf (25.11.; Nutzer: "such weiter, nicht nur 1-2 und dann aufhoeren") - r593/r593b/r594/r595
- r593: 52 Orderflow-Regeln (25 Familien x folgen/gegen) im Tick-Entwicklungsjahr (10-s-Ausfuehrung, strenge Kosten): 0 ueber der Vorab-Huerde (N>=60, PF>=1,20, t>=2,
  beide Halbjahre). 7 Regeln fehlkalibriert (0-31 Trades).
- r593b: 21 reparierte/neue Regeln (Quantil-Schwellen; Sweep-/Gross-Anteil, 5-Min-Druck, ruhige Akkumulation, Kleinanleger 30 Min, Auftragsgroesse, Nacht-Spitzen):
  0 streng. Gelockerte Zulassung (vorab: PF>=1,25, t>=1, beide Halbjahre>=1): 6 Tagesregeln.
- r594 (vorab r594_vorab.json) Tick-Jahr 2: 09 Grossauftrags-Anteil 09:30-10:00 folgen bis 15:55 PF 1,54 (N 67, long 1,54 / short 1,55; Entwicklung 1,30);
  01 Eroeffnungs-Druck 09:30-09:45 folgen bis 10:45 PF 1,25 (N 59); 06 Overnight-Druck gegen 1,13; 04/05/07 durchgefallen.
  16-J.-Preis-Fassungen: 01p 1,06/1,19/1,12 (Nachbarn 44 % -> knapp NICHT robust), 05p/06p/07p NICHT robust. -> nichts voll bestaetigt;
  09 nur mit aelteren Tickdaten pruefbar (MNQ-Trades ab 2019 kaufen).
- r595: 30 neue Preis-/Volumen-Regeln, Sieb NUR NQ 2010-18: 0 streng, 2 gelockert (F12 Engulfing folgen, F9 3 Tage + Gap faden) -> Test MNQ 2019-22/2023-26:
  F12 0,90/1,34, F9 0,95/1,06 -> NICHT bestaetigt. Eigener Fehler vor dem Lauf gefunden: Mindestlaenge des Tages (>= 300 RTH-Min) = Zukunftswissen -> entfernt.
- Bilanz: > 100 neue Regeln, sauber getrennt geprueft -> keine neue robuste Kante. Robust bleiben V3 Noise-Area und MSNR-Durchbruch.

## Robuste Kerne verbessern (25.11.) - r596 (vorab: Verbesserung nur, wenn Sharpe in ALLEN 3 Zeitraeumen hoeher)
- Sharpe/Jahr NQ 2010-18 / MNQ 2019-22 / MNQ 2023-26: V3 0,80/0,92/1,01 | V3-Ensemble (54 Nachbarn) 0,89/0,97/0,73 | V3 + Vol-Steuerung 0,88/0,79/0,92 |
  Ensemble + Vol 0,94/0,77/0,76 | MSNR 0,42/1,27/0,91 | MSNR + Vol 0,51/1,11/0,99 | Mischung alt V3+MSNR 0,81/1,38/1,25 (gesamt 1,05) | neu 0,93/1,18/1,05.
  -> KEINE Verbesserung in allen 3 Zeitraeumen. Vol-Steuerung senkt schlechtesten Tag (-880 -> -558 $) und max. Rueckgang (-3.434 -> -2.508 $), kostet aber Ertrag.
- MFFU (70 $ einmalig, 24 Mon.): Mischung alt V3+MSNR k=6: Median 4.485 $, 25 % 2.762 $, schlechteste 5 % +620 $, 1 % Verlustfaelle, Auszahlung in 13 % der Monate.

## NUR-TICK-Pruefbank (25.11.; Nutzer: "teste neue und alte Strategien/Indikatoren nur auf 2 Jahren Tickdaten, nicht mehr auf andere, bis ich wieder ja sage") - r597/r597b/r597c/r598
- Daten: ausschliesslich 625 MNQ-Tick-Tage (2024-11-24..2026-11-24); Minuten aus Ticks (daten/tick_1m_db.parquet, r597a; einzige Fremdangabe = Roll-Abstand je Kontrakt).
  Fix: Tagesauswahl "b - a >= 300 RTH-Minuten" in r568/r574 entfernt (Zukunftswissen). Huerde vorab: N >= 100, PF >= 1,15, t >= 2, alle 4 Halbjahre PF >= 1,0.
- r597: 1.113 alte Varianten (r573 448 Indikator, r574 196 Regel, r568 5 MSNR-Level, r578 464 FVG) x mit/gegen; 315 in Tick-Ausfuehrung -> 15 Tick-Kandidaten
  (11 FVG, 2 Eroeffnungsimpuls, 1 MSNR-L1-Durchbruch, 1 RSI7-gegen). Zufalls-Eichung r573/r574: 2 "mit" vs 1 "gegen" bestanden = Zufallsniveau.
- r597c IN R (festes $-Risiko): Eroeffnungsimpuls 15m > 0,15 ATR folgen, 2R: PF-R 1,53 (Halbjahre 1,65/1,97/1,44/1,19, N 248); dito bis 15:55 1,47;
  MSNR-Level L1 Durchbruch 1,43 (1,69/1,21/1,53/1,40); RSI7 20/80 15m gegen 1,32 (Nachbarn negativ -> Zufall); FVG 1m Kante Ziel MSNR-Tag 1,21; uebrige FVG 1,03-1,27
  mit Halbjahren < 1 in R. Nachbarn Eroeffnungsimpuls: 15m alle 1,34-1,48, 5m 1,23-1,39, 30m ~1,05. MSNR-Level-Durchbruch: L1/L4/L5 + , L2/L3 -.
- r597b: V3 auf Tick-Kerzen PF 1,29 (N 427, H2 0,80); VB 85 2,36 (N 71, zu wenig); V1 1,04; V2 0,92. Fluss-Regeln beide Jahre: 09 Grossauftrags-Anteil 1,39-1,41
  (N ~170, t 1,8, H2 1,05-1,08); 01 Eroeffnungs-Druck 1,35 (H4 0,69); 0 Kandidaten.
- r598 Footprint (neu): 0 Kandidaten; FP2 gestapelte Imbalancen folgen 5m bis 15:55 PF 1,25 (alle Halbjahre 1,14-1,39, t 1,83); FP1 Retest = Mini-Stops (< 4 Pkt)
  ausgeschlossen; FP4/FP5 Schwellen zu streng (0 Signale).
- ROTER FADEN nur aus Ticks: die Richtung der ersten 15-30 Min setzt sich fort - gemessen ueber Preis (Eroeffnungsimpuls), Aggressor-Fluss (01), Grossauftrags-
  Anteil (09) und gestapelte Imbalancen (FP2). Kein unabhaengiger Test moeglich (beide Tick-Jahre benutzt) -> naechster echter Test = Papierhandel (Forward-Test).

## Beste Tick-Bots zusammengefuehrt (25.11.; Nutzer: "die besten Bots zusammenfuehren, wie viel im Monat") - r599 (NUR 2 Jahre Ticks, Auswahl auf denselben Daten!)
- Einzeln (1 MNQ, streng): A Eroeffnungsimpuls PF 1,46, 422 $/Monat | B MSNR-L1-Durchbruch 1,44, 442 $ | C V3 1,29, 402 $ | D Grossauftrags-Anteil 1,39, 248 $ |
  E gestapelte Imbalancen 1,25, 575 $. Korrelationen 0,09-0,24 (C-E 0,42).
- Eigenes Konto KERN A+B: 1 MNQ je Bot Monat Mittel 829 $ (Median 595, schlechtester -1.135, max. Rueckgang -2.486, 84 % Monate positiv, Sharpe 2,34);
  3 MNQ: 2.486 $ (Median 1.784, schlechtester Monat -3.406, Rueckgang -7.457, 48 % Monate >= 2.000 $). ERWEITERT A-E 1 MNQ: 2.004 $ (Median 1.037, Rueckgang -4.662).
- MFFU Builder 50K (70 $ einmalig, 12 Starts x 12 Monate): KERN 3 MNQ Netto Median 9.085 $/Jahr (757 $/Monat), schlechtester Start +7.110 $, Auszahlung in 42 % der
  Monate; 4-6 MNQ ~860-880 $/Monat. ERWEITERT nur 214-382 $/Monat (groessere Tagesschwankung -> mehr Brueche der 2.000-$-Grenze).
- Vorsicht: In-Sample-Auswahl auf denselben 2 Jahren; live eher die Haelfte oder weniger erwarten. Echter Test = Papierhandel.

## Pine-Code Kern-Bot (25.11.; Nutzer: "bau dafuer ein Pine-Code") - pine/kern-bot-mnq-eroeffnung-vortag.pine, Pruefung r600
- A Eroeffnungsimpuls (09:30-09:45 > 0,15 ATR -> Markt 09:45, Stop 0,25 ATR vom 09:44-Schluss, 2R, 15:55) + B Vortages-Ausbruch (erste Beruehrung Vortages-RTH-Hoch/-Tief
  09:30-15:00, Stop-Order 1 Tick dahinter, Stop 0,3 ATR, 2R, 15:55); ATR = Mittel der RTH-Spannen 14 Tage; Tagesverlust-Limit; TradersPost/PickMyTrade-Webhook mit Bracket.
- r600 Nachbau der Pine-Logik (1-Min aus Ticks) vs. Tick-Backtest r599: A 249 vs 248 Trades, PF 1,44 vs 1,46; B 261 vs 254, PF 1,41 vs 1,44 (Stop-Einstieg 1 Tick schlechter).
- 3 MNQ je Bot, Monat Mittel: unabhaengig 2.483 $ | nur eine Position (Pine-Standard) 1.932 $ (Median 1.998, 88 % Monate positiv, Rueckgang -7.082 $) |
  gleiche Richtung erlaubt 2.534 $ (Gegenrichtung kommt fast nie vor; braucht getrennte Brackets beim Broker).
- Eigener Fehler im Pruefcode vor dem Lauf behoben: nach Stop-Einstieg mitten in der Kerze wurde das Stueck Fuellkurs -> Extrem uebersprungen.
- Korrektur (Nutzer: "kein Backtesting zu sehen"): 1-Min-Chart in TradingView hat nur ~5.000-20.000 Kerzen (= 3-14 Handelstage), die ATR brauchte 14 volle Tage im Chart
  -> kaum/keine Trades. Jetzt ATR + Vortages-Hoch/-Tief aus 30-Min-Daten (request.security, Werte zum RTH-Ende festgeschrieben) -> ab der ersten Kerze bereit;
  Zeitlogik ueber Kerzen-Schluss -> auch 3/5-Min-Chart moeglich (laengerer TV-Backtest, B grober). Hinweis Rueckrechnung bei MNQ1! (Rolltag).
- 2. Korrektur (Nutzer-Screenshot: 0 Trades 05.10.-25.11.2026, ATR/Level aber korrekt): TradingView-Standard margin_long/short = 100 % -> 1 MNQ = ~52.000 $ Gegenwert >
  50.000 $ Startkapital -> jede Order abgelehnt. Jetzt margin_long = margin_short = 5 %. Erwartet (Nachbau, 1 Min): 28 Trades 05.10.-19.11. (nur eine Position),
  PF 1,51, +5.233 $ bei 3 MNQ.
- TradingView-Export des Nutzers (2-Min-Chart, 02.-19.11.2026, nacht/tv_export/): 7 Trades, alle B; B stimmt mit dem Nachbau r600 ueberein (gleiche Tage, Minuten, Punkte;
  Tageslimit griff am 02.11. korrekt). A fehlte: Bedingung "Kerze schliesst genau 09:45" trifft im 2-Min-Chart nie -> jetzt "Kerze, in der 09:45 liegt" (ebenso 09:30-Pruefung
  und 15:55-Ausstieg); im 1-Min-Chart unveraendert.
- r601 (Nutzer: "Fassung 3 hatte PF 3,7 auf 2 Min") - Fassung 3 im 2-Min-Chart = nur B. 2 Jahre Ticks, Pine-Regeln, 3 MNQ: NUR B 2-Min PF 1,39 (Halbjahre 1,63/1,14/1,46/1,34),
  1.203 $/Monat, 71 % Monate positiv, Rueckgang -6.679 $; NUR B 1-Min 1,41 / 1.273 $; NUR A 1,44 / 1.210 $ (Rueckgang -11.214 $); A+B 1-Min 1,39 / 1.950 $ / 88 % positiv /
  -7.082 $; A+B 2-Min 1,37 / 1.882 $. Fenster 02.-19.11.: nur B 7 Trades PF 2,78 (TV 3,7: Tageslimit mit offenem Verlust) - 3 Wochen sind Zufall.

## Kern-Bot verbessern (25.11.; Nutzer: "versuch es noch besser zu machen") - r602 (nur Ticks), Pine Fassung 5
- 16 vorab festgelegte Aenderungen einzeln; Urteil: Sharpe in JAHR 1 UND JAHR 2 hoeher. Bestanden: M2 gleiche Richtung erlaubt, M8 B nur bis 12:00, M10 Tagessperre 600 $.
  Nicht bestanden u. a.: Risiko-Positionsgroesse 600 $ (J2 schlechter), Ziele 3R/ohne, Break-even, A-Schwelle 0,10/0,20, B-Stop 0,2/0,4, Trendfilter, max. 1 Trade/Tag.
- Nachbarn: B-Ende 11:00-14:00 alle besser als 15:00 in beiden Jahren (robust); Tagessperre: 600 Spitze, 500/700 wenig, 300/800 nichts (unsicher).
- Eigener Fehler im Testcode gefunden und behoben: Tagessperre zaehlte einen offenen Trade mit seinem SPAETEREN Ergebnis (Zukunftswissen; gleicher Fehler in r600
  mit_regeln, dort kaum Wirkung). Nach Fix: Kombination Sharpe 2,61 (Basis 2,10), 2.711 $/Monat (1.931), PF 1,54 (1,39), Rueckgang -6.543 $ (-7.082),
  Halbjahre PF 1,68/1,56/1,61/1,39 (Basis 1,54/1,41/1,56/1,15), schlechtester Monat -3.032 $ (-4.090).
- Pine Fassung 5: Standard "gleiche Richtung erlaubt" (Broker-Brackets je Einstieg, kein "exit" bei Stop/Ziel), B bis 12:00 (Eingabe), Tagessperre 600 $ nach
  GESCHLOSSENEN Verlusten (keine Zwangsschliessung) + optionaler Not-Aus inkl. offen (ungetestet, fuer MFFU 950 $).
- TradingView-Export Fassung 5 (2-Min, 02.-17.11.2026, nacht/tv_export/kern_mnq_fassung5_2min_2026-11-25.csv): 14 Trades, +11.217 $ - Nachbau (2-Min-Kerzen aus Ticks)
  14/14 identisch (Tag, Bot, Richtung, Einstiegsminute), Summe 11.165 $ (Abweichung nur Kommission/Rundung). Pine setzt die getestete Logik exakt um.
  Zeitraum ausserordentlich gut (PF ~3,9) - 2-Jahres-Mittel bleibt ~2.700 $/Monat bei 3 MNQ.
- r603 (Nutzer: "die 600 max loss greift nicht?"): Tagessperre = keine NEUEN Einstiege nach 600 $ geschlossenem Verlust (laufende Trades bis zum eigenen Stop, je Trade bis
  ~900 $ bei 3 MNQ). Echter Not-Aus inkl. offen (Minute fuer Minute): 950 $ -> 2.085 $/Monat, Sharpe J2 1,59, Rueckgang -11.503 $; 600 $ -> 1.729 $, Sharpe J2 0,95,
  Rueckgang -12.321 $ (schneidet Trades ab, die sich erholt haetten) -> NICHT empfehlenswert. Besser Groesse: 2 MNQ je Bot + Sperre 400: 1.825 $/Monat, gleiche Qualitaet
  (Sharpe 2,85/2,48), schlechtester Tag -1.135 $; 2 MNQ + nur eine Position + Sperre 400: 1.489 $/Monat, schlechtester Tag -853 $, 0 Tage < -1.000 $, Rueckgang -3.829 $.

## Kern-Bot Fassung 5 auf 16 Jahren (25.11.; Nutzer-Freigabe "teste sie mit den 16 Jahre Daten") - r604c
- Fassung 5 (3 MNQ je Bot, streng, NQ 2010-18 kursproportional): PF NQ 2010-18 1,07 (300 $/Monat, Rueckgang -25.430 $) | MNQ 2019-22 1,08 (290 $, -13.376 $) |
  MNQ 2023-26 1,36 (1.693 $, -7.660 $) -> 16-JAHRE-PROTOKOLL NICHT bestanden (verlangt >= 1,10 ueberall). Je Jahr: 2015 0,73 (-18.868 $), 2017 0,94, 2020 0,78 (-9.892 $);
  2025 1,62 / 2026 1,42 = genau die Tick-Jahre der Auswahl. Fassung 4: 1,00 / 1,06 / 1,29 -> die Fassung-5-Aenderungen helfen auch langfristig etwas.
  Nur A: 1,03 / 1,12 / 1,36; nur B: 1,06 / 1,03 / 1,32; nur eine Position: 1,05 / 1,09 / 1,36.
- Zum Vergleich robust: V3 + MSNR-Mischung Sharpe 0,81 / 1,38 / 1,25 (r596) vs Kern-Bot 0,38 / 0,43 / 1,87 -> Kern-Bot ist vor allem ein Effekt der lebhaften Jahre 2023-26.
- Warum durchgefallen (Nutzer-Frage): NICHT die Datenquelle - gleicher Zeitraum 12/2024-11/2026: Minutendaten 472 Trades PF 1,52, 2.743 $/Monat vs Tick-Kerzen 461 Trades
  PF 1,52, 2.696 $/Monat; 473/473 Tick-Signale identisch, Abweichung 0,35 Pkt/Trade (r604d). Ursache = Marktphase + Auswahl: Eroeffnungsimpuls lief 2025/26 in 60/58 %
  der Faelle weiter (Weiterlauf +0,12 ATR), frueher oft ~44-55 % und ~0 ATR (2016/17, 2010, 2013); Verlustjahre 2015/2017/2020 ohne Weiterlauf. Korrelation PF je Jahr
  mit Weiterlauf 0,38, mit Tagesspanne 0,28 (r604e).
- r605 Regime-Filter fuer A (Nutzer-Vorschlag; Weiterlauf-Quote/-Mittel der Impuls-Tage in den N Tagen davor; entwickeln NQ 2010-18): 20 Varianten (N 20-120 x
  Quote >= 0,50/0,55/0,60 / Mittel > 0) -> nur 1 von 20 besser als ohne Filter (Mittel > 0, N 60: Sharpe 0,381 vs 0,378, PF 1,073 vs 1,066 = Rauschen), Nachbarn nicht
  besser -> vorab-gemaess KEIN Kandidat, KEIN Test auf 2019-26. Der Filter streicht vor allem Trades; die Weiterlauf-Quote der Vergangenheit sagt die naechsten Tage
  nicht verlaesslich voraus.
- Ab 2020 (Nutzer: "Markt hat sich nach 2020 geaendert"): Fassung 5, 3 MNQ: 2020-26 PF 1,25, 1.108 $/Monat, 54/83 Monate +, Rueckgang -13.206 $, 6/7 Jahre +;
  2021-26 PF 1,31, 1.434 $/Monat, schlechtester Monat -3.377 $, Rueckgang -7.660 $, 6/6 Jahre +. MFFU-Einstellung (2 MNQ, eine Position, Sperre 400) 2021-26: 816 $/Monat.
  Nicht-Auswahl-Jahre 2021-24 (PF 1,33/1,14/1,16/1,19) im Schnitt ~820 $/Monat bei 3 MNQ = ehrlichste Erwartung, falls das Umfeld seit 2021 anhaelt.
- r606 Fassung 5 verbessern NUR 2021-heute (Nutzer: "ab 2021 testen, bis heute"): 26 Aenderungen vorab, Entwicklung 2021-23 -> Trendfilter 20 Tage + Ziel 3R
  (Sharpe 1,57 vs 1,13); Test 2024-26 einmal: Sharpe 1,51 vs 2,14, PF 1,46 vs 1,43, 1.138 vs 2.039 $/Monat, 1/3 Testjahre besser -> NICHT verbessert, Fassung 5 bleibt.
  r606b Diagnose: Ziel 3R allein 1,77, Trendfilter allein 1,77 (je schlechter als 2,14). Alle anderen Familien (A-Schwelle/-Fenster/-Stop, B-Stop/-Fenster,
  Zeitausstieg, Break-even, Nachziehen, Sperre, Overnight-Level, Risiko-Groesse) schon in der Entwicklung durchgefallen.
- Nutzer: "versuch mal was komplett anders zu machen" (nur 2021-heute, je Entwicklung 2021-23 / einmaliger Test 2024-26, alles vorab committet):
  r607 Lernmodell (HistGradientBoosting, 24 Merkmale, H 15/30/60, Auswahl alle/20 %/10 %): kein Kandidat (bestes F1/F2 PF 0,92/1,12), kein Test.
  r608 8:30-Datentage (Volumen-Erkennung S 5/10, Reaktion m 1/5/15, Ausstieg 9:30/10:00/15:55, mit/gegen, Kosten 2,74): Kandidat S5 m1 gegen 15:55 (Entw. PF 1,57,
  N 190) -> Test 2024-26 PF 1,13, N 164, $ -1.468 / +1.162 / +9.083 -> NICHT bestanden (Huerde 1,15).
  r609 Uhrzeit-Muster (Halbstunden, Tage 5-40 / Wochentag 4-12, t 0/1,5): 14/14 PF < 1 in der Entwicklung -> kein Test.
- r610 Fassung 4 vs 5 (nur 2021-heute; 2021-23 fuer 4->5 unberuehrt): 2021-23 PF 1,19/1,20/1,22 (F4/F5/F5 eine Position), Sharpe 1,11/1,13/1,25; 2021-26 F5 > F4.
  Empfehlung Prop-Konto: F5 "nur eine Position" (kleinster schlechtester Monat -2.827 $, Rueckgang -6.836 $).
- r611 "5 Konten" (MFFU Builder 50K nur 1 Sim-Funded erlaubt, 25K: 2 - offizielles Hilfezentrum; Tradeify laut Dritten bis 5 Funded, Kopieren eigener Konten erlaubt):
  Konto-Modell r575 (70 $ je Versuch), F5 eine Position, Starts 2021-01..2025-11 je 12 Mon.; 5 Konten = genau 5 x 1 Konto (Selbsttest).
  3 MNQ: Netto/Konto Median 2.809 $ (nach Trade-Ende) / 1.734 $ (voller Stop); getrennt: Starts 2021-23 nur 935 / 437 $ (5 Konten 390 / 182 $/Monat),
  Starts 2024-25 11.130 / 7.885 $ (5 Konten 4.638 / 3.286 $/Monat). Groesse nach Risiko 300/400 $ in 2021-23 schlechter (Median <= 0). -> Ergebnis haengt am Marktumfeld.
- r612 Pyramiding (Nutzer): 12 Varianten vorab; Entwicklung 2021-23 Kandidat k 1R / Stop unveraendert / +1 MNQ (Sharpe 1,18 vs 1,13); Test 2024-26: Sharpe 2,04 vs 2,14,
  PF 1,415 vs 1,427, $/Monat 2.242 vs 2.039, Rueckgang -9.011 vs -7.660 -> NICHT bestanden (1/3 Jahre). Break-even nach Nachkauf schadet schon in der Entwicklung.
- MT5-EA Kern-Bot Fassung 5 (Nutzer: "bau mir mal MT5"): mt5/Kern_Bot_MNQ_F5_EA.mq5 - Pine-Logik 1:1 auf M1 (NY-Zeit, A 09:44-Kerze, B erste Beruehrung 1 Tick, Tagessperre geschlossen, 15:55, nur eine Position Standard, Netting -> erzwungen), $ je Punkt fuer CFDs; hier NICHT kompilierbar (kein MetaEditor).
- ATAS-Bot Kern-Bot F5 (Nutzer: "und ATAS-Bot bitte"): atas/KernBotF5 (ChartStrategy, B als ruhende Stop-Order, Stop+Ziel nach Fuellung mit gegenseitigem Streichen, Tagessperre aus eigenen Fuellungen, nur eine Position Standard, Feiertagsliste). r613: gegen Stubs kompiliert (Sim net8 + echtes Projekt net10.0-windows, 0 Warnungen), deterministische Simulation MNQ-Minuten 02/2021-11/2026: 1.132/1.132 Bot-Trades = Python (Tag/Bot/Richtung), 12 nur Python (Einstieg in derselben Minute wie voriger Ausstieg -> Backtest zu grosszuegig, +1.709 $), 99,5 % <= 0,25 Pkt, Rest 5 Feiertage mit Fruehschluss + 1 Tick-Fall; Bot 1.255 vs Python 1.290 $/Monat (3 MNQ).
- r615 Kern-Bot F5 auf BTC (Nutzer "ja"): Binance 1m 2021-01..2026-10, vorab festgelegt; Selbsttest MNQ = r606 exakt. HAUPTTEST PF 1,01 / 1,12, Jahre -685/+3.087/-2.065/+11.293/+4.404/-3.204 $ je BTC -> NICHT bestanden. MT5-Einstellung des Nutzers (Stop max 150 $) 2021-26 PF 1,00. Nutzer-MT5-Bericht 11/2026 war in Pips (real ~+3.066 $).
- r616 Nutzer-MT5-Bericht Kern-EA auf XAUUSD (0,5 Lots, 2022-01..2026-11, PF 0,95, -10.630 $; 1 Pip = 1 $ an 643/643 Trades geprueft) durch MFFU-Builder-50K-Modell (70 $/Versuch, neues Konto nach Bruch): 39 Konten, 38 geplatzt (25 Eval, 13 Funded), 14 Evals bestanden, 2 Auszahlungen = 3.200 $, Gebuehren 2.730 $, netto +470 $ in 61 Monaten. Kleinere Lots (skaliert): 0,3 -892 $, 0,2 -910 $, 0,1 -350 $.
- Nutzer-MT5-Bericht BTCUSD M5 2024-01..2026-11 (0,3 Lots, Stop max 150 $ -> nur B): +1.609 $ (Pips/100), PF 1,20, 277 Trades; je Jahr 2024 +1.702 (PF 1,72), 2025 -315 (0,90), 2026 +222 (1,09); Kosten im Tester ~12 $/Trade je BTC (Annahme r615 0,04 % war strenger). Halten ueber Nacht: im EA nicht einstellbar; bei dieser BTC-Einstellung laengster Trade 1:12 h -> 15:55-Ausstieg greift nie.
- r617 Nutzer-MT5-Bericht EA v1.10 auf NAS100ft (Vantage Nasdaq-Future-CFD) M1 2026-01..11-25, 0,2 Lots, eine Position: 168 Trades, PF 1,32, 2.995 Index-Pkt je Kontrakt (inkl. Spread). Vergleich mit r606 (eine Position) 2026: 164/168 MT5-Trades = Python (Tag/Bot/Richtung), 98,8 % gleiches Vorzeichen, -0,46 Pkt/Trade (Spread); 18 nur Python (+~1.000 Pkt: gleiche-Minute-Faelle + Kursunterschiede CFD vs MNQ), 4 nur MT5. 3 MNQ entspraeche ~17.970 $ (~1.630 $/Monat) vs Python ~22.875 $.
- r618 Kerzenschluss-Modus (EA v1.20) auf M1-M30, MNQ 2021-heute: alle 8 Zeitrahmen schlechter als Standard 1 Min Stop-Order (PF 1,225/1,429); Kerzenschluss PF 2021-23 0,98-1,12. Empfehlung: Signal-Kerzen M1, Kerzenschluss aus.
- r619 Nutzer-MT5-Nasdaq-Trades 2026 (2.995 Pkt/Kontrakt) als MNQ durch MFFU-Modell: 1 MNQ 0 Auszahlungen (-140 $), 2 MNQ 3 Auszahlungen 2.120 $ (netto +1.770), 3 MNQ 4 Auszahlungen 5.529 $, 6 Konten, netto +5.109 $ (~465 $/Monat). Achtung: Tester 'Gewinn in Pips' macht die Tagessperre 600 zu 600 Pips.
- r619b gleiche Trades mit 10 MNQ (20 $/Pkt = Liste in Dollar, 59.901 $): 19 Konten, 18 geplatzt, 5 Auszahlungen x 1.600 = 8.000 $, Gebuehren 1.330 $, netto +6.670 $; mittlerer Verlusttrade -1.994 $ ~ MLL 2.000 -> fast jeder Verlust platzt das Konto.
- r620/r620b Monte-Carlo LucidFlex 50K: MT5-Trades (M3 Kerzenschluss 2024-26) 3 MNQ Median +3.776 $/12 Mon., 4,1 Ausz., 7 Evals, P(>0) 86 % (voller Stop: +1.489, 70 %); Gegenprobe 2021-23: Kerzenschluss M3 Median -450 $, Standard M1 Stop-Order +744 $ (3 MNQ). Empfehlung: Standard, 3 MNQ.
- r620c NQ statt MNQ (LucidFlex 50K, Monte-Carlo): MT5-Trades 1 NQ Median +5.400 $ aber 18,5 Evals, P(>0) 74 %, 5 % -3.900; voller Stop -8.250 $ (P(>0) 8 %); 2 NQ voller Stop -20.250 $. Backtest Standard 2021-23: 1 NQ +600 (P 54 %) vs 3 MNQ +744 (P 67 %). Mittlerer Stop 1 NQ 1.514 $ vs MLL 2.000 -> 1 NQ zu gross.
- r621 LucidFlex 50K chronologisch, Funded bleibt Funded (kein Live-Wechsel), Zyklus nach jeder Auszahlung neu: MT5-Trades 2024-01..2026-11 3 MNQ: 19 Evals (11 Eval-/7 Funded-Brueche), 8 bestanden, 17 Auszahlungen = 21.737 $, Gebuehren 2.850, netto +18.887 $ (+525 $/Monat); voller Stop +13.508. 2 MNQ +8.185, 4 MNQ +28.463 (voller Stop +10.983), 1 NQ +44.167 aber voller Stop -27.900. Backtest Standard 2021-26 3 MNQ +32.824 (+448/Monat), Kerzenschluss M3 +19.050. MC 12 Mon 3 MNQ Median +3.842, P(>0) 85 %.
- r622 BTC alle Zeitrahmen (Binance 2021-01..2026-10, Kosten 12 $/BTC, eine Position): Standard MT5-Einstellung PF 1,01/1,24 (9 $/Monat je 0,1 BTC), kursproportional 1,02/1,20 (28 $/Monat je 0,1 BTC). Kerzenschluss: nur M10 in beiden Einstellungen 'gleichwertig' (MT5 1,04/1,75; kursprop. 1,21/1,27), Nachbarn M6/M15 uneinheitlich -> bei 16 Vergleichen vermutlich Zufall; Bestaetigung nur auf unberuehrten Daten (2019-20, Freigabe noetig).
- r624 nur 2026 (MT5 M3 Kerzenschluss, LucidFlex 50K, Start 02.01.2026, Funded bleibt Funded): 1.730 Pkt/Kontrakt (2024 1.665, 2025 3.277). 3 MNQ: 10 Evals (7 Eval-/2 Funded-Brueche), 3 bestanden, 4 Auszahlungen = 5.877 $, Gebuehren 1.500, netto +4.377 $ (voller Stop -664). Challenge-Starts 2026: 3 MNQ Quote 38 %, Median 14 Boersentage, inkl. Fehlversuche ~40. Mai -1.163 Pkt, Juni -394.
- r625 Monte-Carlo LucidFlex je Zeitrahmen (3 MNQ, Backtest-Trades): aus 2026-Tagen Standard M1 Median +3.826 (P 82 %), KS M2 +7.460 (P 91 %, nur 2026 stark), KS M3 +3.298, M10/M15/M30 ~0 oder negativ. Aus 2021-26: Standard +2.832 (P 84 %, Challenge 57 %), alle KS schlechter (M3 +1.834, M2 +938). -> Standard robust am besten.
- r626 BTC-Tickanalyse 2026-03..11: alle Signale 10 s-60 min < 3 Bp Spanne (Kosten ~2 Bp) -> nichts Handelbares aus Mikrostruktur.
- r627 BTC-Hypothesen (vorab): MNQ-Kern -> BTC, 60-Min-Extrem faden: nicht bestanden. Kapitulations-Kauf z<=-4/60 Min: PF 1,45/1,28 (2 Bp), "wie MNQ" laut Kriterium.
- r628/r628b: Plateau ja, Ticks 2026 PF 1,73, aber ohne beste 5 % Tage PF 0,99, kein enger Stop moeglich; Korrelation zu MNQ -0,05, als Zusatz Sharpe 1,69 -> 2,00 (0,3 BTC).
- r629 Kapitulations-Kauf 2017-08..2020-12 (2017-18 nie gesehen, Daten im BTC-Datenrepo): PF 1,73 (2017-18) / 1,27 (2019-20), 4/4 Jahre plus -> BESTANDEN; 2018 ~0, 2017 traegt; Stop 3 % PF 1,24.
- r630 Gold-Grid-Bot des Nutzers (XAUUSD-Ticks 2021-26): 2.162 Gewinn-Stapel (+7.294 $), aber 3x Equity-Boden, netto -5.249 $; jeder Start 2021-26 endet am Boden; Lot 0,10 -135.661 $.
- r631 ORB-Preset (Nutzer) auf MNQ-Ticks 11/2024-11/2026: 182 Trades, 91 % Treffer, PF 1,15 (1,74 Pkt), Jahr 2 PF 0,81, Filter schaden. REGEL: nur noch Tick-Tests bis Okay.
- r632 ORB verbessern (Ticks, 896 Varianten, Entw. 12/24-11/25, Test 12/25-11/26): Auswahl = Preset bis 15:55, Test PF 0,87 (-1.151 $) -> nicht brauchbar; nur 17 % der Varianten im Test PF > 1.
- r633/r634/r634b Gold XAUUSD (Ticks 2021-26): Marktbild ~Zufallspfad, Spread 1,6-1,9 Bp; 5 Hypothesen + Kontrollen alle durchgefallen, auch ohne Spread keine Brutto-Kante 2021-23.
- r635 Grid-Bot-Code (Nutzer) auf MNQ-Ticks: Code-Fehler Endlosschleife nach Equity-Boden; mit Neustart Standard -125.709 $ (61x Boden), keine Einstellung stabil, prop-tauglich auch negativ.
- r638 Malaysian SnR optimiert (Ticks, 30 Varianten): Auswahl Cont/SL-Extrem PF 1,38 -> Test 1,01; Reversal verliert durchgehend, Continuation ~1,0-1,26.
- r639 F5 Kontogroessen (Ticks, LucidFlex 25-150K): gleiche 3 MNQ -> 50K am besten; mitskaliert -> 150K/7 MNQ am besten (MC-Median 16.830 / 5.297 $).
- r640/r641 Gold: F5-Logik nicht bestanden; 992 Indikator-Varianten -> voll bestanden 2 = Muenze-Niveau (2,5), Top-10-Paket Test PF 1,07 -> kein Gold-Baustein.
- r643-r645 Gold: Trendfolge 2021-26 besser als Zufall, im Aussertest 2013-20 nicht; Familie 'ruhig' 2009-12 verworfen; enger Kern (EMA 20/50/MACD + langer Trendfilter, ruhig, Stop 2-3 ATR) PF > 1,1 in allen 4 Zeitraeumen -> Papier-Kandidat.
