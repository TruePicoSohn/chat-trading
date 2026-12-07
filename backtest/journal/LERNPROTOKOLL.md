# Lernprotokoll ORB Pro (aus dem eigenen Backtest-Journal)

Quelle: `journal/orb_pro_journal.csv` (erzeugt von `nacht/r203.py`): 1.224 Trades der ChatGPT ORB Pro, 10/2021 bis 09/2026, 1 MNQ-Kontrakt.
Jeder Trade enthält nur Merkmale, die beim Einstieg bekannt waren, plus Ergebnis, Ausstiegsgrund, MFE, MAE und Dauer.

**Regel gegen Selbstbetrug:** Gelernt wird auf 2021–2023, geprüft auf 2024–2025, der Abschlusstest auf 2026 läuft einmalig.
Eine Lektion gilt nur, wenn sie in beiden späteren Abschnitten hält.

| Abschnitt | Trades | PF | Summe |
|---|---|---|---|
| Lernen 2021–23 | 546 | 1,48 | +12.654 $ |
| Prüfen 2024–25 | 496 | 1,33 | +8.231 $ |
| Test 2026 | 182 | 1,60 | +5.627 $ |

## Lektion 1: keine Filter nötig (bestätigt)
Geprüft wurden 47 Kandidaten: Wochentag, Richtung, Boxgröße, ATR, Lücke, Vortag, Trend, Nacht-Range, Ausbruchsstärke, Volumen und Monatswechsel.
Kein Bereich war auf den Lern-Daten schlecht genug (PF < 0,85 und im Minus). Der schwächste war der Montag mit PF 0,93, und der war 2024–25 wieder gut (PF 1,19).
→ Die Strategie hat keinen erkennbaren „schlechten Markt-Zustand“. Nichts herausfiltern.

## Lektion 2: kein Break-even (bestätigt)
53 % der Stops waren vorher mindestens +20 Pkt im Plus. Trotzdem kostet ein Break-even-Stop in jedem Abschnitt Geld:

| Break-even ab | Lernen | Prüfen | 2026 |
|---|---|---|---|
| +20 Pkt | −9.062 $ | −5.483 $ | −518 $ |
| +45 Pkt | −5.027 $ | −3.152 $ | −1.135 $ |

Nur ab +90 Pkt ist es ungefähr ±0. Die Gewinner laufen oft erst zurück und dann los: 30 % aller Gewinner waren zwischendurch mindestens −20 Pkt im Minus.
→ Stop fest lassen, nicht nachziehen, nicht früh schließen.

## Lektion 3: Verlustserien sind normal, nicht aufhören (bestätigt)
Die längste Verlustserie waren 27 Trades (≈ −1.700 $ je Kontrakt). Bei 18–23 % Treffern ist das statistisch zu erwarten.
Nach langen Serien war das Ergebnis nicht schlechter, eher besser: nach 6 oder mehr Verlusten PF 1,83.
→ Die Positionsgröße so wählen, dass 30 Verluste in Folge das Konto nicht sprengen (Prop: Drawdown ≥ 30 × 63 $ × Kontrakte).

## Beobachtung 4: der Trade nach einem Gewinn-Trade (noch KEINE Regel)
- Lernen 2021–23: nach Gewinn PF 1,35 → nicht auffällig, nach Protokoll also nicht gelernt.
- Prüfen 2024–25: nach Gewinn PF 0,45 (−2.888 $); 2026: PF 0,85 (−290 $, nur 34 Trades).
- Mögliche Erklärung: Nach einem großen Trendtag folgt oft ein Konsolidierungstag.
→ Beobachten. Frühestens umsetzen, wenn es sich 2027 weiter bestätigt, zum Beispiel mit halber Größe am Tag nach einem Gewinn.

---
# Nachtrag Runden 205–216: großer MNQ-Test mit den Lektionen oben

## Lektion 5: Die meisten Strategie-Familien haben keinen Vorteil (bestätigt)
Getestet wurde die komplette Bibliothek (r207): 341 Einstiegsarten × 18 Filter × 7 Ausstiege, 5 Jahre, drei Zeiträume, Münzwurf-Kontrolle.
- **37 von 83 Familien** sind nicht besser als Münzwurf, darunter die meisten Indikatoren, Kerzen- und Chartmuster.
- Echten Vorsprung haben nur: PO3 Midnight Open, ORB 10:00, BB-Squeeze, Stretch und ORB 09:30.
- **Einzelne Top-Treffer sind wertlos:** Auch Münzwurf-Varianten erreichen PF ~2 in zwei Zeiträumen. Es zählen nur Familien mit Plateau.

## Lektion 6: Ein Jahr Ticks reicht zum Lernen nicht (bestätigt)
r212: Auswahl auf Ticks 2026, Test auf 2021–25.
- Von den auf Ticks guten Kombinationen halten nur 20 % später in beiden Zeiträumen (Münzwurf 10 %).
- Auf Ticks erst lernen ist nur als Vorfilter sinnvoll, dann auf Jahren prüfen.

## Lektion 7: 1m-Kerzen = Ticks, wenn die Regel exakt gleich ist
- Bei London-ORB (r209c), PO3 (r202b) und Macro (r200c) sind Ticks und Kerzen fast identisch.
- **Achtung bei Sitzungsgrenzen (16:00–18:00):** Die Bibliotheks-Regel „ORB-Raster 16:00“ war eine andere Regel als gedacht. Exakt nachgebaut ist der Wiedereröffnungs-Fade über 5 Jahre im Minus (PF 0,85, r210c).
- **Immer Trade für Trade gegen Ticks prüfen**, bevor man einer Kerzen-Zahl traut. r209b hatte selbst einen Fehler (Box 01:00 statt 03:00).

## Lektion 8: London-ORB ist ein neuer, unabhängiger Baustein (bestätigt)
- **Regel L:** Box 03:00–03:15 NY, erster 5m-Schluss außerhalb bis 04:15, nur bei |Trend| ≥ 3, Stop 30 Pkt, raus 16:00.
- PF 1,70, jedes Jahr im Plus, Korrelation zu P/C ≈ 0, Ticks 2026 = Kerzen (PF 2,29).
- **Ohne Trendfilter taugt es nichts** (Trend ≥ 2: PF 1,10). Box 02:30 ist schwach, 03:00–03:45 ist gut.

## Lektion 9: Nachkaufen im Gewinn ja, Break-even nein (bestätigt)
r215: 1 Kontrakt, +2 nachkaufen bei +45 bis +60 Pkt, gemeinsamer Stop bleibt.
- Fast derselbe Gewinn wie 3 Kontrakte von Anfang an, aber 20–30 % weniger Rückgang. Das gilt für P und L in allen drei Zeiträumen.
- **Mit Stop auf Break-even beim Nachkauf** ist es in jeder Variante schlechter (P: Gewinn/Rückgang 5,7 statt 15,1).

## Stand der besten MNQ-Aufstellung (r211, r216, r216b)
| Konto | Aufstellung | Lucid: Auszahlung je Eval-Versuch |
|---|---|---|
| 50K | P2 C1 L2, ohne Nachkauf | 3.751 $ (ORB Pro allein 2.176 $) |
| 150K | P 1+2@45, C2, L 2+2@45 | 8.488 $ (P2 C1 L2: 5.408 $; ORB Pro 4 Kt.: 3.045 $) |

Walk-Forward (jedes Jahr nur aus Vorjahren ausgewählt), 2023–26: +52.656 $ gegenüber ORB Pro +35.305 $. Die feste Aufstellung (+67.197 $) ist teilweise im Rückblick gewählt.

---
# Nachtrag Runden 218–221: Strategien aus dem Internet + FVG/IFVG über mehrere Zeitrahmen

| Strategie (Quelle) | Ergebnis 2021-23 / 2024-25 / 2026 | Urteil |
|---|---|---|
| **Tages-IFVG → 1m-IFVG-Einstieg, RTH, raus 16:00** (r219/r220) | PF 2,11 / 2,66 / 2,96, jedes Jahr > 1, Ticks = Kerzen | **Neuer Baustein I** (nur ~25 Trades/Jahr, Korrelation zur Kombi 0,27) |
| Larry-Williams-Volatility-Breakout k0,75 | PF 1,51 / 1,36 / 1,40 | besteht, aber Korrelation 0,38 zur Kombi, großer Drawdown |
| Noise-Area-Momentum (Zarattini u. a.) N14/30min | PF 1,44 / 1,30 / 1,19 | besteht, aber Korrelation 0,36, großer Drawdown |
| Raschke Holy Grail | r218 hatte einen **Blick in die Zukunft** (Einstieg zur Kerzen-Eröffnung); korrigiert (r218b) nur 15m ADX>25 mäßig (1,21 / 1,46 / 1,36) | schwach |
| VWAP-Trend (Concretum), Initial Balance, Sweep & Reclaim, tradethatswing-ORB, NR7-Filter | fallen durch | nein |
| FVG auf 15m/1h/4h mit LTF-Einstieg | Median-PF ≈ 1, 2026 meist < 1 | nein; nur **Tages-IFVG** trägt |

Lektion 10: **Bei Stop-Order-Einstiegen nie zur Eröffnung der Auslöse-Kerze einsteigen**, sonst entsteht ein Blick in die Zukunft. Immer erst ab dem Moment der Berührung rechnen.

---
# Runde 222: Alles verbunden, LucidFlex-Geschäft mit echten Regeln (Hilfecenter 09/2026)
Ablauf: Eval (Ziel, EOD-Trailing, min. 2 Tage, Konsistenz 50 %) → Funded (5 einzelne Tage ≥ 150 bzw. 250 $, 50 % bis 2.000 bzw. 3.000 $, min. 500 $, 90 % Anteil, max. 5 Auszahlungen) → neue Eval. Eval-Gebühr angenommen 150 / 300 $.
Kennzahl: netto in 12 Monaten je Konto-Platz. Auswahl mit Starts 10/2021–09/2024, Test mit Starts Q4/2025 (bis 09/2026).

| Konto | Aufstellung | Lernen netto/12 M | Test netto | Evals/Jahr |
|---|---|---|---|---|
| 50K | ORB Pro 2 | 2.549 $ | −14 $ | 3,0 |
| 50K | Kombi P2 C1 L2 | 5.698 $ | 7.769 $ | 2,7 (Test) |
| 50K | Bestes „alles“: P3 C1 L2+2@45 B1 I2 HG1 M1 | 8.786 $ | 7.839 $ | ~9 |
| 150K | ORB Pro 2 | 802 $ | 208 $ | 1 |
| 150K | Kombi P2 C1 L2 | 3.896 $ | 9.324 $ | 2 |
| 150K | **Bestes „alles“: P3 C2 L2+2@45 B1 I2 HG1** | **10.006 $** | **12.363 $** | ~3 |

Lektion 11: Bei **50K** bringt „alles“ im Test nicht mehr als die Kombi, braucht aber dreimal so viele Evals (anfällig für Gebühren und Stress). → **50K: Kombi P2 C1 L2.**
Bei **150K** gewinnt „alles“ in Lernen UND Test klar. → **150K: P3 C2 L2+2@45 B1 I2 HG1.** (HG wurde ohne Netting addiert, das ist eine Näherung.)

---
# Runde 229: Schnellste erste Auszahlung (LucidFlex, alles kreuz und quer, 13 Bausteine inkl. Volume Profile + POC)
Kennzahl: Handelstage bis zur ersten Auszahlung (inkl. Neustarts), Start jeden 3. Handelstag. Auswahl: Starts 10/2021–09/2024; Test: Starts 10/2024–03/2026.

| Konto | Aufstellung (Eval / Funded) | TEST: Median Tage bis 1. Auszahlung | ≤ 60 Tage | Netto 12 M |
|---|---|---|---|---|
| 50K | ORB Pro 2 | nie (Median > 250) | 2 % | −152 $ |
| 50K | Kombi P2 C1 L2 | 79 | 28 % | 4.245 $ |
| 50K | **Eval C2 L1+2@45 I3 M1 LW1 NA1 VP1 POC2 / Funded P1 C3 L1+2@45 B1 I3 LW1 POC2** | **77** | **41 %** | **6.431 $** |
| 150K | Kombi P2 C1 L2 | 131 | 2 % | 4.332 $ |
| 150K | Alles r222 | 75 | 37 % | 8.599 $ |
| 150K | **Eval P4 L2+2@45 B2 I3 M1 HG1 LW2 K1 VP2 POC2 / Funded P4 C3 L1+2@45 B2 I3 HG1 LW2** | **63** | **47 %** | **10.535 $** |

Lektion 12: Mehr unabhängige Bausteine = mehr Tage mit ≥ 150 $ = schnellere Auszahlung. Aber: HG, LW, NA, K, VP und POC wurden als Tagessummen addiert (ohne Netting auf einem Konto), deshalb sind die Zahlen etwas zu optimistisch. Eine Auszahlung in ≤ 30 Tagen bleibt selten (12–18 %).

---
# Runden 230–232: Scalping, Order Blocks, Sitzungsplan
- **Scalping auf Sekunden (r230, echte Ticks 2026):** kein Brutto-Vorteil. Median −0,1 bis −0,2 Pkt je Trade *vor* Kosten; keine „mit“-Variante in beiden Halbjahren im Plus. Kosten ≈ 1 Pkt je Scalp. → Nein.
- **Order Blocks 15m/1h/4h/Tag (r231):** Median-PF 0,99 / 0,82 / 1,04, mit und gegen gleich oft bestanden. → Nein.
- **Asien:** keine bestätigte Strategie (die Bibliotheks-Treffer sind das Wiedereröffnungs-Artefakt).
- **Sitzungsplan (r232), 50K:** London L2 + ROC10-Trend R1, Vorbörse W1 (3WS-Fade), NY P2 C1 B1, NY-Nachmittag N3 (3WS 3m, ruhiger Vortag, Trail) 1
  → TEST: Median **59 Handelstage** bis zur 1. Auszahlung, **51 %** innerhalb 60 Tagen, netto 6.487 $/Jahr (Kombi P2 C1 L2: 79 T, 28 %, 4.245 $).
  150K-Variante: TEST 69 T, 36 %, netto 11.482 $/Jahr. R, W und N3 als Tagessummen ohne Netting (Näherung); R war 2026 schwach (PF 0,94).

---
# Runden 233–236: Neue Indikatoren aus dem Netz, BTC, News-Journal
- **Neue Indikatoren (r233, MNQ):** UT-Bot, QQE, WaveTrend, SSL, Schaff, Fisher, Elder, TRIX, SMT ES/NQ, Camarilla-Fade: 0 % bestanden. Überlebende sind nur Trend/Ausbruch auf 60m: RSI(2)-Connors London (1,24/1,54/1,34), Camarilla H4/L4-Ausbruch RTH (1,47/1,22/1,22), Chandelier London, VWAP-z mitgehen.
- **BTC (r234, Binance 2019–26, 6 Bp Kosten):** Median-PF 0,76–0,82; praktisch nichts besteht. News-Tage eher schlechter.
- **Lektion 13 (r235, bestätigt): ORB 09:30 (B) und ORB 10:00 (C) an News-Tagen (FOMC/CPI/NFP) aussetzen.** PF an News-Tagen 0,2–0,8 in allen drei Zeiträumen, sonst 1,3–2,6. London-ORB und Noise-Area laufen an News-Tagen besonders gut.
- **Sitzungsplan v2 (r236):** News-Regel und neue Kandidaten verbessern den PF leicht (1,70 → 1,73), aber nicht die Zeit bis zur Auszahlung (Median bleibt bei ~60 Handelstagen). Das Tempo ist ausgereizt, weil die Auszahlungsregel (5 Tage ≥ 150 $, 50 %, min. 500 $) begrenzt.

---
# Runden 240–243: Fehler-Audit, exakter MNQ-Neutest, BTC-Neutest, Lucid-Drawdown, Elder
- **Fehlerregister (alle gefunden und behoben):** r174 Vorgriff; r209b London-Box um 01:00 statt 03:00; r218 Holy-Grail-Einstieg zum Eröffnungskurs der Signalkerze (Vorgriff);
  r230 Speicherüberlauf; r232 überschattete Variable; r239 LSR-Zeitstempel falsch (Filter griff nie); NFP-„erster Freitag“ an 6 von 48 Terminen falsch → echter Kalender `kalender.py`;
  r243 SafeZone-Stop vom Schluss statt vom Einstieg gemessen und Wochen-Zuordnung mit falscher Zeiteinheit. Additive Tagessummen (R/W/N3) wurden in r240 durch exaktes Netting ersetzt → Ergebnis nicht aufgebläht.
- **MNQ exakt (r240/r240b):** Bester Plan „Sitzungsplan ohne R + I1“ (L2 P2 C1 B1 W1 N3 I1, News-Regel an): PF 1,81, 5 Jahre +132 k$, MaxDD −4,5 k$, jedes Jahr PF ≥ 1,49;
  TEST 63 Handelstage Median bis zur 1. Auszahlung, 48 % ≤ 60 Tage, netto ~6,1 k$/Jahr. W und N3 auf Ticks 2026 = Bars (PF 1,82/1,82 bzw. 1,99/2,02).
- **BTC einheitlich (r241/r241b), mit Zufalls-Kontrolle:** Kapitulations-Kauf (60-Min-Absturz ≥ 4 Sigma, 60 Min halten) PF 1,28/1,03/1,10 bei 6 Bp Börsenkosten, aber bei 12 Bp (CFD) 1,17/0,90/0,92.
  Verbesserte Hoss 1,16/1,01/1,06 (+1,9 Bp je Trade → zu dünn). Beide an News-Tagen schwächer (Hoss PF 0,57). → **Lektion 14: BTC-Kanten existieren nur mit Börsengebühren; über CFD/MT5 weg.**
- **Lucid-Flex-Drawdown (r242, Hilfe-Center 09/2026):** MLL 2.000 $ unter dem höchsten TAGESSCHLUSS, steigt nur mit Schlüssen, sperrt bei 50.100 $, sobald ein Schluss > 52.100 $;
  Auszahlungsantrag setzt MLL auf 50.100 $; Reset (nur Eval, 90 $) setzt Saldo, MLL und Tage zurück. Quellen uneins, ob Berührung INTRADAY bricht → Simulation nutzt die strenge Variante.
  Locker (nur Schluss) wäre ~+300 $/Jahr und 3 Tage schneller → **Lektion 15: Die Ergebnisse sind konservativ gerechnet; nicht auf die lockere Auslegung verlassen.**
- **Elder Triple Screen (r243):** MNQ intraday (5m, Gezeiten 30m/60m, Force Index 2, Buy-Stop, SafeZone): Median-PF 0,76, 0 % bestehen – schlechter als Münzwurf.
  MNQ Swing Tag/Woche: 4 % bestehen (zu wenige Trades). **BTC Swing Tag/Woche: Median-PF 1,13, 33 % bestehen alle drei Zeiträume, Kontrollen 0 %**;
  bester Kandidat „grün, SafeZone, 3R, Order 3 Tage gültig“ PF 1,21/1,28/2,12 (143 Trades in 7,7 Jahren). Das ist im Kern Wochen-Trendfolge; für Lucid (Tageshandel) nicht nutzbar.
  → **Lektion 16: Elders Methode funktioniert dort, wofür sie gebaut ist (Tag/Woche, trendstarker Markt), nicht intraday im Index-Future.**
- **Trade-X-Lernplan (PDF):** Grundregeln (Trend von groß nach klein, EMA 50/200, RSI-Divergenz, CRV ≥ 3:1, 1–3 % Risiko, keine News) – alles schon getestet;
  RSI/EMA-Signale allein ohne Kante (r233), 3R-Ziele nur in Verbindung mit einer echten Einstiegskante sinnvoll, News-Pause bestätigt (Lektion 13).

---
# Runden 244–246: Gesamt-Maschine (alle Familien × TF × Sitzung × Einstieg × Stop × Ziel × Filter, mit Kontrollen)
- **r244 (≈90.000 Varianten je Modus, 49 Familien):** insgesamt kein Vorsprung (bestanden: Regel 2,2 % / Münze 1,3 % / gegen 2,0 %). Aber klares Muster:
  **Ausbruch/Momentum im RTH-Handel gewinnt** (Donchian, Range-Ausbruch mit Volumen, 3 Soldaten mitgehen, Volumen-Ausbruch, ORB NY, Supertrend: 9 % robust vs. 1,7 % Münze / 0,4 % gegen),
  **alle Fade-/Umkehr-Familien verlieren** (RSI-, Bollinger-, VWAP-Band-Fade, Pinbar, Klimax, Sweeps, Divergenzen) – ihre Gegenrichtung gewinnt. Asien/London mit kurzem Fenster: nichts.
  Eigener Fehler gefunden: Supertrend blieb wegen NaN-Startwert stumm → behoben.
- **r245 (Lektionen angewendet: nur Momentum + umgedrehte Fades, Halten bis 16:00, 30-Pkt-Stop, Trend-Score):** robust Regel 3.172 / Münze 768 / gegen 366.
  Beste Bausteine: Limit-Einstieg im Rücksetzer, 5m-ATR-Stop, RTH/NY-Nachmittag. Asien/London auch mit Halten bis 16:00 schwach (London-ORB L lebt von seinen genauen Regeln).
- **r246 (Gewinner in den Lucid-Plan, Auswahl nur nach Lernen/Prüfen):** bester Zusatz (+ Range-Ausbruch+Vol 30m, Vol-Ausbruch 5m, 2 umgedrehte Fades) → PF 1,81 → 1,94, TEST 63 → 58 Tage, 6,1 → 7,5 k$/Jahr,
  ABER MaxDD −4,5 → −5,5 k$ und das Jahr 2026 (am wenigsten in der Auswahl) wird NICHT besser (2,47 → 2,33).
  → **Lektion 17: Der Sitzungsplan ist gesättigt. Neue Momentum-Kanten überlappen mit P/C/B; der Gewinn liegt nur in den Jahren, nach denen ausgewählt wurde. Plan nicht ändern.**

---
# Runden 247–249: Gesamt-Maschine für BTC (Binance 2019–26, Kosten 6 Bp Börse / 12 Bp CFD, Lernen 2019–22 | Prüfen 2023–24 | Test 2025–26)
- **r247 intraday (wie MNQ, + Taker-Delta/CVD, 24h-Fenster):** keine Kante. Robust: Regel 371 / gegen 484 / Münze 208; Median-PF brutto 0,98 (= Zufall). Mit 12 Bp besteht praktisch nichts.
  Hinweise: längere TF, ohne Ziel halten, größere Stops besser; Fades verlieren wie bei MNQ.
- **r248 (Lektion angewendet: 1h/4h/Tag, 1–10 Tage halten, Stop 1–3 ATR, Tages-Trend):** Kante auf Familienebene. Bestanden 16,9 % vs. Münze 8,6 % / gegen 2,9 % (6 Bp),
  10,8 % vs. 5,7 % / 1,9 % (12 Bp). Beste Stellschrauben: Tages-Trendfilter, 10 Tage halten, 1h/4h. Gewinner = Trendfolge (Volumen-/Range-Ausbruch, CVD, umgedrehte Fades = mitgehen).
- **r249 (8 beste Bausteine, nur nach Lernen/Prüfen ausgewählt, 1 % Risiko je Trade):** 2019–24 +1.600 R (PF 2,5), aber **TEST 2025–26 nur +31 R (PF 1,11) bzw. +10 R (PF 1,03) mit CFD-Kosten**.
  Nur Vol-Ausbruch, Range-Ausbruch+Vol und Bollinger-umgedreht halten im Test. Long bringt 3× mehr als Short (Bullenmarkt-Rückenwind).
  → **Lektion 18: „Beste Variante je Familie“ auswählen ist Überanpassung – die glänzenden Lernjahre sagen den Test nicht voraus. BTC-Trendfolge ist echt, aber dünn, und sie bricht in Seitwärtsjahren (2025) ein.**

---
# Runde 250: Volumenprofil + Vortages-Hoch/-Tief KOMPLETT (genaues Profil, Levels als Einstieg UND als Ziel/Stop)
- Profile: Vortag RTH, Vortag Globex, Vorwoche; dazu Vortages-Hoch/-Tief (RTH und Globex). Setups: VA-Abpraller, POC-Abpraller, VA-Ausbruch, Sweep zurück, Ausbruch+Rücktest,
  80-%-Regel (1/2 Schlüsse), nackter POC als Magnet. Ziele: POC / Gegenkante / Vortag-Hoch-Tief / nächster nackter POC / 1,5R / 3R / 16:00. Stops: Struktur / Level ±10 / 30.
  Filter Eröffnung innen/außen, TF 1/5/15/30m, Einstieg sofort/Limit am Level, Fenster RTH/NY-Vormittag/London. ≈ 20.000 Varianten je Modus.
- **Ergebnis: keine Kante.** Bestanden Regel 1,9 % = Münze 1,9 % = gegen 2,1 %; robust Regel 151 < Münze 182 < gegen 199; Median-PF brutto 0,986.
  **Profil-Ziele (POC, Gegenkante) sind nicht besser als R-Ziele, eher schlechter.** Die 80-%-Regel: 3,3 % vs. 3,0 % Münze – kein Vorteil.
  Die Kontrollen erzeugen genauso glänzende „Top-Varianten“ (z. B. Münze: VA-Abpraller PF 1,98/2,49/2,37) → Bestenlisten ohne Familienvorsprung sind Zufall.
  → **Lektion 19: Volumenprofil- und Vortages-Levels liefern bei MNQ weder als Einstieg noch als Ziel eine Kante. Diese Richtung ist abgeschlossen.**

---
# Runde 251: „Jeden Monat auszahlen?“ (Lucid 50K Flex, 196 Zwölf-Monats-Fenster 10/2021–09/2025)
- Sitzungsplan x1: Median **4 Monate mit Auszahlung** von 12, ≥ 9 Monate nur in 1 % der Fenster, ~3,6 geplatzte Konten/Jahr, netto ~5.000 $/Jahr, kein Verlustjahr.
- Mehr Kontrakte (x1,5 … x4): Monate mit Auszahlung steigen NICHT (3–4), geplatzt 7–44/Jahr, Netto sinkt, Verlustjahre 15–51 %.
- Mehrere Konten mit derselben Strategie: Geld skaliert (3 Konten ~15.000 $, 5 Konten ~23.000 $), aber die Auszahlungen fallen in dieselben Monate (4–5 Monate).
  Bausteine auf Konten aufteilen: 5 Monate, ≥ 9 Monate in 8 % – kaum besser, weniger Geld.
  → **Lektion 20: Ein Konto platzen lassen kostet eine neue Eval (~2–3 Monate bis zum Bestehen). „3× platzen, 9 Monate auszahlen“ geht deshalb rechnerisch nicht.
  Realistisch sind 4–5 Auszahlungsmonate im Jahr; mehr Geld kommt über mehr Konten, nicht über mehr Risiko.**

---
# Runden 252–253: Wie sicher sind die Tests? (Prüfprogramm nach Literatur: unabhängige Zweit-Umsetzung, Abschneide-Test, Walk-Forward, PBO, Deflated Sharpe)
- **Zweit-Umsetzung (r252)** des Sitzungsplans exakt nach Pine-Logik, Minute für Minute, ohne alten Code: an gemeinsamen Tagen stimmen Richtung und Einstiegsminute
  zu **99–100 %** (L 342/342, P 1224/1224, C 256/256, B 209/209, W 565/566, N 148/150, I 115/115). Trend-Score Pine vs. Backtest: 97,8 % gleich (4h-Kerzen UTC vs. ab 18:00).
  Gefunden: (1) Pine handelte **US-Feiertage/Halbtage**, die im Backtest fehlen (dort eher Verluste) → Feiertagssperre ins Pine-Skript. (2) Der alte Backtest übersah einen N-Trade (09.04.2025, +1.236 $).
- **Abschneide-Test (r252b):** Signale mit Daten bis Stichtag = Signale mit allen Daten, **0 Abweichungen** bei 908 / 1.671 / 2.430 Signalen → kein Vorgriff.
- **Walk-Forward (r253):** Nur mit Vorjahren ausgewählt, wäre ab 2024 jedes Jahr genau der volle Plan (alle 7) gewählt worden – und war dann jeweils Rang 1 von 127.
- **PBO (CSCV, 127 Teilpläne):** 30 % – die *Feinauswahl* von Teilmengen ist teils Zufall; deshalb immer den vollen Plan nehmen, nicht „den besten Teilplan“.
- **Deflated Sharpe:** Sharpe 2,6/Jahr; bei 100.000 unterstellten Versuchen DSR 0,96, bei 1.000.000 Versuchen 0,86. Vorzeichen-Permutation: p < 0,0001.
  → **Lektion 21: Fehlerfreiheit lässt sich nie beweisen, nur prüfen. Der Plan besteht alle Prüfungen; das Restrisiko ist die Auswahl aus sehr vielen Varianten (DSR 0,86–0,96) und die Zukunft.
  Die Maschinen-Kontrollen haben einen kleinen konservativen Knick (Münzwurf brutto PF ~0,97 statt 1,00: Stop vor Ziel, Limit nur bei Durchhandeln).**

---
# Runde 254: Sitzungsplan auf anderen Märkten (ohne Neu-Optimierung, feste Punkte nach Tagesspanne skaliert)
- MNQ (Kontrolle, gleiche Engine): +130.700 $, PF je Jahr 1,47–2,30 – reproduziert.
- **MES: −7.200 $** (P und W verlieren; nur C/B/L/N leicht positiv, Test 2026 < 1). **MGC: −22.300 $** (auch mit Gold-Eröffnungszeiten −32.300 $).
  **MCL: −11.900 $** (Öl-Zeiten −9.800 $). **MBT (CME-BTC): +2.500 $, PF ~1,0.** Korrelation der Tagesergebnisse mit MNQ: ES 0,54, Rest 0,04–0,18.
  → **Lektion 22: Die Kante ist MNQ-spezifisch (Nasdaq-Intraday-Momentum). Die Regeln lassen sich nicht auf andere Märkte übertragen – dort handeln = Geld verlieren.
  Mehr Geld kommt über mehr MNQ-Konten; andere Märkte bräuchten eigene Forschung mit eigenen Kontrollen. Ehrlicher Nebenbefund: dass der Plan auf ES nicht trägt,
  dämpft das Vertrauen etwas – die Kante hängt an einer Markteigenschaft von MNQ, die sich ändern kann. Deshalb Journal/Vorwärtstest weiterführen.**

---
# Runden 255–257: Eigene Strategie je Markt (MES, MGC, MCL, MBT) – gleiche 3-Runden-Forschung wie MNQ
- **Runde 1 (r255, ~90.000 Varianten je Markt):** kaum Kante. Bestanden 0,1–0,4 % (MNQ 2,2 %); Regel ≈ Münze ≈ gegen.
- **Runde 2 (r256, Lektionen je Markt: Familien mit Vorsprung behalten, mit Gegen-Vorsprung umdrehen):** robust Regel vs. Münze: MES 304/141, MGC 213/75, MBT 202/36, MCL 86/55.
- **Runde 3 (r257, Bot je Markt, Auswahl nur Lernen/Prüfen, Test 2026 + 100× Zufallsrichtung auf denselben Einstiegen):**
  MES: 2026 −2.205 $ (PF 0,55) = Zufall → **durchgefallen**. MBT: 2026 −540 $ (PF 0,87) → **durchgefallen**.
  MCL: 2026 +2.715 $ (PF 1,43), aber Zufall genauso gut (28 %) → **nicht belegt**.
  **MGC: 2026 +5.684 $ (PF 1,81), besser als 94 % der Zufallsrichtungen** → einziger Kandidat (ORB-Fehlausbruch zur Gold-Eröffnung, Range-Ausbruch 60m, Asien-Range-Ausbruch, MACD 60m, Pinbar 15m, VWAP-Kreuz); schwach 2023/24 (PF 1,04/1,16).
  → **Lektion 23: Jeder Markt braucht eigene Forschung – und die meisten liefern nichts Belastbares. Gold ist ein Kandidat für den Papier-/Vorwärtstest, kein fertiger Bot.
  In trendstarken Jahren gewinnt auch Zufallsrichtung mit Stop und Halten (Zufall-Median positiv) – deshalb IMMER gegen Zufall auf denselben Einstiegen vergleichen.**

---
# Runden 258–266: Rest-Programm je Markt (Bibliothek, Volumenprofil, Swing, FVG-Ketten) + Prüfprogramm
- Gold-Pine gegen Backtest (r258): Signale 94–100 % gleich (Rest = 4h-Raster des Trend-Scores).
- Bibliothek (r147-Protokoll, ~48.000 Kombis je Markt): MNQ 7,3 % vs. Münze 4,3 %; MES 2,0/1,2; BTC 1,3/0,6; **MGC 0,8/0,8; MCL 0,5/0,5 (nichts)**.
- Volumenprofil/Vortag (r260): **Öl 80-%-Regel** 10,5 % vs. 1,1 % Münze; MES leicht; Gold/BTC nichts. FVG/IFVG-Ketten (r262): nirgends.
- Swing 1h/4h/Tag, 1–10 Tage halten (r261): Gold 933 vs. 423 robust (Trendjahre!), **MES: Gegenrichtung gewinnt (Rücksetzer kaufen)**, Öl leicht.
- **Auswahl-Test über alle Quellen (r264, Top-20 nach Lernen+Prüfen → PF 2026, gegen dieselbe Auswahl aus Kontrollen):**
  MNQ Maschine 1,38 vs. 1,15 | **Gold Maschine 1,71 vs. 0,71** | Gold Swing 1,05 vs. 1,38 (= Trend-Glück) | **MES Swing gegen 1,50 vs. 0,70** | **Öl Swing 1,38 vs. 1,00** | BTC nirgends.
- **Bots mit Zufallsrichtungs-Kontrolle auf 2026:** Gold intraday +5.684 $ (6 % Zufall ≥), **MES-Swing Rücksetzer +6.218 $ (2 %)**, **Öl-Swing +9.418 $ (2 %)**.
- **Deflated Sharpe (Mehrfachtest-Korrektur):** MNQ-Plan 0,86–0,96 | **MES-Swing 0,45–0,69** | Gold intraday 0,03–0,09 | Öl-Swing 0,03–0,10.
- Lucid: kein Halten über Nacht (flat 16:45 ET) → Swing-Bots nur für eigenes/Live-Konto. MNQ + Gold x3 auf einem Lucid-Konto: 8.463 $/Jahr statt 5.018 $ (Gold in-sample!), 2026: MNQ +34.844 $, Gold +5.836 $, Korrelation −0,03.
  → **Lektion 24: Nach allen Prüfungen ist nur MNQ wirklich belastbar. MES-Swing (Rücksetzer kaufen) ist der beste Zweitkandidat (eigenes Konto). Gold und Öl bestehen den Zufallstest 2026,
  aber nicht die Mehrfachtest-Korrektur → nur Papier-/Vorwärtstest. Einzelne gute Testjahre reichen nicht; die DSR entscheidet mit.**

---
# Runden 267–272: Zonen wie im Retail-Trading (viele OB/FVG je Tag, HTF-Konfluenz, Liquidity Sweep, Heatmap-Zonen) – ab jetzt nur MNQ (Tickdaten)
- **Viele Order Blocks je Tag (r267, ~11.000 Varianten):** MNQ 1,7 % vs. Münze 2,0 %; MES/Gold ebenso nichts. Vor Kosten PF 1,01 – die engen Stops/vielen Trades fressen alles.
  Kleine Tasche 5m-OB + Trend-Score, aber Auswahl-Test 2026: 0,90 vs. Münze 1,03 → nichts.
- **Viele FVG je Tag (r268):** MNQ/MES nichts; Gold 2,6 % vs. 0,7 % (Auswahl-Test 1,03 vs. 0,75 – schwach).
- **HTF-Zone → LTF-Einstieg (r269, MNQ):** Zonen selbst (OB, FVG, Support) versagen; ihre **Brüche** tragen: IFVG 35,6 %, **Breaker (gebrochener OB) 24–30 %** vs. Gegenrichtung 0–1,4 %;
  Auswahl-Test 1,46 vs. 0,89. Neu: 4h-Breaker → 5m-MSS (PF 1,80). Im Plan (r270): PF 1,81 → 1,84, Auszahlungstempo unverändert → optional.
- **Liquidity Sweep ICT-Modell (r271):** Umkehr 2,1 % vs. Münze 2,5 %; Auswahl-Test Umkehr 0,83, Fortsetzung 1,18 → nichts.
- **Heatmap-Zonen (r272, Reel tradeaxis):** „heiße“ Zonen (viel Volumen) liefern NICHTS (Reaktion 0 %, Durchbruch 0 %); die Bruch-Kante steckt nur in **„kalten“ Zonen
  (schnelle, volumenarme Bewegung)**: Durchbruch 41,7 % vs. 0 %.
  → **Lektion 25: Bei MNQ wird nicht die Zone gehandelt, sondern ihr Scheitern. Volumenarme Impulszonen, die gebrochen werden (IFVG/Breaker), tragen; volumenreiche „Hot Zones“,
  Order Blocks, FVGs, Support und Sweeps als Umkehr-Signal tragen nicht.**

---
# Runden 273–274: Impuls-Scalping und „ohne Stopp mit viel Hebel“ (MNQ)
- **Eigener Fehler gefunden (r273):** Bei Limit-Einstieg in der Kerzenmitte zählte das Ziel schon in der Füll-Minute – deren Hoch kann VOR der Füllung liegen. Dadurch sah
  „Rücklauf in dünne Impulskerze“ gut aus (PF 1,3–1,6). Korrigiert: PF 0,84–0,94 **schon ohne Gebühren**, mit Kosten 0 von 3.564 Varianten. Alle anderen Engines geprüft:
  dort zählt das Ziel bei Limit korrekt erst ab der nächsten Minute (r244/r250/r257/r265/r267/r271/r219).
- Impuls-Scalping gesamt: vor Gebühren eine winzige Momentum-Tendenz (Auswahl-Test 1,50 vs. 0,93), nach 2,48 $ + 1 Tick Schlupf keine Kante.
- **Sofort in den Impuls, ohne Stopp (r274):** Erwartungswert je Kontrakt schon BRUTTO negativ (−0,9 bis −2,8 $), netto −3,3 bis −5,2 $, Trefferquote 41–46 %.
  Mit 5/10/20/40 Kontrakten (2-ATR-Impuls, 3 Min): 5 Jahre −71k / −142k / −283k / −566k $; Tage mit Zwischenverlust über der Lucid-Grenze 2 / 36 / 213 / 631.
  → **Lektion 26: Hebel vergrößert nur, was da ist. Ist die Erwartung negativ, macht mehr Hebel den Verlust schneller – ohne Stopp platzt ein 50K-Konto bei 10+ Kontrakten regelmäßig.
  Und: jede Limit-Füllung braucht die Regel „Ziel erst ab der nächsten Kerze“.**

---
# Runde 275: „Mehr Hebel in Impulsphasen“ (mit SL/TP, Plan-Trades exakt)
- 2.902 Plan-Trades nach Kontext vor dem Einstieg eingeteilt (starke 1m-Kerze >= 2 ATR in den 5/15/30 Min davor, in bzw. gegen Trade-Richtung, oder ruhig).
- **Trades nach einem Impuls in Richtung sind SCHLECHTER als nach ruhiger Phase:** PF (15 Min) Impuls mit 1,40 / 1,31 / 1,66 vs. ruhig 1,72 / 1,55 / 1,66 (Lernen/Prüfen/Test).
- Lucid 50K: Impuls x2 → geplatzt 3,6 → 6,5/Jahr, PF 1,81 → 1,73, 5 % schlechteste Jahre −392 $; **Impuls x3 → Netto −1.783 $/Jahr, 14,6 Konten geplatzt/Jahr.**
  Gegenprobe „ruhig x2“: PF 1,86, Netto 7.500 $ (5 % schlechteste +1.798 $) – besser als normal, aber nur eine Beobachtung (Lucid-Werte 2021–25) → erst vorwärts prüfen.
  → **Lektion 27: Nach einem Impuls ist der Einstieg spät, die Bewegung ist schon gelaufen. Größe gehört eher dahin, wo es ruhig war (Ausbruch aus Ruhe), nicht in die Hektik.**

---
# Runden 276–277: Reels „not every inversion is valid“ und „Breakout + Retest + Flip“ (MNQ)
- **IFVG/Breaker-Qualität (r276):** Der Reel-Filter (schnelle Umkehr + Displacement-Kerze + kein Docht) VERSCHLECHTERT die Kante:
  IFVG alle 35,6 % bestanden (Auswahl-Test 2026 PF 1,62) → Reel-gültig 7,7 % (0,89); Breaker alle 29,8 % → Reel-gültig 0 % (0,73).
  „Dauert zu lange → meiden“ ist falsch: langsame IFVG-Umkehrungen am besten (Auswahl-Test 2,70). Einzig passend: Breaker mit Ablehnungs-Docht 0 % bestanden.
- **Breakout + Retest + Flip (r277, Box NY 09:30–10:00/10:30, London 03:00–04:00):** Retest+Flip ist schlechter als der direkte Ausbruch; NY: 0 % bestanden,
  direkter NY-Ausbruch ohne Filter PF ~1,16/1,10/0,92 – schwächer als die Plan-Bausteine P/C/B mit ihren genauen Boxen und dem Trend-Score.
  → **Lektion 28: Auf den Rücktest zu warten kostet bei MNQ die besten Trades (die starken Ausbrüche kommen nicht zurück). „Qualitätsfilter“ aus Reels klingen logisch,
  verkleinern aber oft nur die Stichprobe und nehmen gute Trades mit raus – immer gegen „alle“ testen.**

---
# Runde 278: Gold Runde 4 (neue Erkenntnisse auf Gold angewendet)
- Aus den späteren Tests für Gold: 60m-FVG + Trend (1,98/2,65) → Test 2026 PF 1,00 → raus. **4h-S/R-Flip GEGEN** (gebrochene 4h-Support/Resistance hält doch → Fehlausbruch ausfaden,
  Limit an der Zone, RTH, raus 13:30): 213 Trades, PF 1,44, Kontrolle Gegenrichtung PF 0,60; nur 2022 negativ (0,35).
- **Gold-Bot + S/R-Flip:** 856 Trades, PF 1,62, +16.900 $ (1 Mikro je Baustein), max. Rückgang −1.369 $, **jedes Jahr im Plus** (2023 1,04 → 1,45; 2024 1,16 → 1,20), 2026 +6.329 $.
  DSR 0,11 → 0,26 (100.000 Versuche) bzw. 0,03 → 0,11 (1 Mio.) – besser, aber weiter nicht gesichert.
  → **Lektion 29: Gold ist das Spiegelbild von MNQ – bei Gold scheitern Ausbrüche (Fehlausbruch ausfaden), bei MNQ laufen sie. Der Gold-Bot wird robuster, bleibt aber ein Papier-Kandidat.**

---
# Runde 280: Neue Erkenntnisse (viele OB/FVG je Tag, HTF-Zonen, Brüche/Breaker, S/R-Fehlausbruch) auf Öl (MCL) und BTC
- MCL: Order Blocks 0 %, FVG 0,2 % (Münze 0,6 %), HTF-Zonen 0,1 % (gegen 0,6 %); Auswahl-Test 0,79 / 0,62 → **nichts**.
- BTC: Order Blocks 0,1 %, FVG 0,2 %, HTF-Zonen 2,1 % (Breaker 7–10 % mit vs. 0 % gegen), aber Auswahl-Test 0,83 / 0,77 → **nichts Belastbares**.
- Gold-Pine Baustein S gegen Backtest geprüft (r279): 197 von 197 Signalen identisch.
  → **Lektion 30: Die Zonen-Erkenntnisse übertragen sich nicht. MNQ (Brüche laufen) und Gold (Fehlausbrüche kehren um) haben je eine eigene Struktur; Öl und BTC zeigen keine.**

---
# Runden 281-284: Fremde TradingView-Scripts geprueft
- r281 MA-Kreuz 5/10: nach Kosten nichts (brutto Spiegelbild von "gegen").
- r282 Harmonische Muster: nichts. Einstieg zum D-Preis (Chart-Illusion) PF 5-17 -> zeigt, wie Muster im Nachhinein taeuschen (D steht erst n Kerzen spaeter fest).
- r283 ICT 10AM First FVG: nach Kosten leicht negativ, "gegen" ohne Muster.
- r284 Pivot Reversal (Stop-and-Reverse ueber letztes Swing-Hoch/-Tief): MNQ 15m/60m RUND UM DIE UHR in allen 3 Zeitraeumen im Plus (Cluster, "gegen" immer Minus),
  ~+35.000 $/1 Mikro in 5 Jahren vs. Kaufen-Halten +23.400 $, Short auch im Plus (2022 positiv). ABER max. Rueckgang 9-11 T$ je Mikro, haelt ueber Nacht -> fuer Lucid verboten;
  Lucid-Version (flat 16:00) besteht nicht. Gold nichts.
  → **Lektion 31: MNQ-Trendfolge auf 15m/60m-Swings ist echt, aber nur mit Uebernacht-Halten – nur fuers eigene Konto (ca. 20 T$ Puffer je Mikro), nicht Prop.**

---
# Runde 289: Support/Resistance als Ziel (P-Baustein) + TradingView-Abgleich Kombi Pro 31.08.-28.09.2026
- TV-Liste des Nutzers (alte "MNQ Kombi Pro"): P 16/16 identisch mit Backtest (+-2 $). Abweichungen: 07.09. Labor Day -> Trade am Feiertag, ueber 16:00 gehalten (kein 16:00-Bar)
  -> Feiertagssperre noetig (hat nur der Sitzungsplan). B/C weichen an 4 Tagen ab (Trendfilter an der Schwelle / "Nur eine Position").
- S/R-Ziele (Vortag H/T/S, Uebernacht H/T, 60m-Swings, runde 100er): jedes Ziel schlechter als "kein Ziel". Ganz raus am 1. Level ab 10 Pkt: -8.063 $ statt +55.483 $.
  Halb raus: +24-36 T$. P lebt von wenigen Riesentagen (21 % Treffer).
  → **Lektion 32: Beim MNQ-Momentum KEINE S/R-Ziele. Levels werden durchlaufen; die grossen Trendtage bezahlen alle kleinen Verluste.**
- r290 Gold (Baustein F, Fehlausbruch ausfaden): S/R-Ziele ebenfalls schlechter oder gleich (kein Ziel +11.885 $, PF 1,89/1,78/3,96; 1. Level ab 0,5R nur +3.608 $).
  → Lektion 32 gilt auch fuer Gold: Gewinner laufen lassen, keine Level-Ziele.

---
# Runde 291: ORDERFLOW (ATAS-Ideen) auf MNQ-Ticks 09/2025-09/2026 (277 Tage, Kaeufer/Verkaeufer-Seite)
- P mit Delta-/CVD-Filter: Delta MIT Richtung PF 1,21/1,61, GEGEN 2,17/1,13 -> kein Filter-Wert (alle: 1,71/1,38).
- P ohne "Absorption" (Ausbruchskerze >= 2x Volumen, Delta gegen Richtung): 1,64/2,06 vs. Absorptions-Trades 1,81/0,60 -> uneinheitlich, nur 1 Jahr -> BEOBACHTEN, nicht einbauen.
- Delta-Extrem-Kerze 1m (Imbalance + Volumen): Fade verliert klar; "mit" bei >= 3x Volumen PF 1,26-1,30/1,10-1,11, nur ~115 Trades/Jahr, +~550 $ -> zu duenn.
- CVD-Divergenz ausfaden: H1 1,19, H2 0,77 -> nichts. Ausbruch mit Divergenz verliert noch mehr.
  → **Lektion 33: Orderflow (Delta/CVD/Divergenz) bringt auf MNQ-Intraday keinen belastbaren Zusatz. Einzig Hinweis: grosse Ausbruchskerzen mit Gegen-Delta (Absorption) koennten P schwaechen – nachpruefen, wenn mehr Tickjahre da sind.**
- KORREKTUR r291: Der Absorptions-Test nutzte den Volumen-Median des GANZEN Tages (Blick in die Zukunft). Kausal (Median der 20 vorherigen 5m-Kerzen):
  Absorption PF 1,91/1,16, ohne 1,55/1,57 -> kein Unterschied. Der Hinweis entfaellt. Orderflow bringt fuer P nichts.

---
# Runde 292: Nutzer-ORB "30-Min-Kerze 09:30 deutscher Zeit, Einstieg am Box-Hoch/-Tief, Stop knapp dahinter, Ziel 1:4"
- MNQ, Limit am Level, 1:4: Stop 5/10 Pkt verliert in allen Zeitraeumen (PF 0,54-0,99). Stop 20 Pkt knapp positiv (PF 1,01-1,23), +2.200 bis +4.400 $ in 5 J. je Mikro.
  Kontrollen: mit Median-PF 0,92/0,93/1,02 vs. Muenze 0,82/0,88/0,86; Auswahl-Test 1,13 vs. gegen 1,06 vs. Muenze 1,01 -> schwach, kaum vom Zufall zu trennen.
- Gold (MGC): alles negativ (PF 0,25-0,86).
- Gleiche Regel mit Box 15:30 DE (= NY 09:30), Einstieg sofort, 1:4, Stop 10-20: PF 1,18-1,22 / 1,19 / 1,10 -> echt, aber das ist im Kern Baustein B/C (schon im Plan).
  → **Lektion 34: Die London-nahe 09:30-DE-Box ist auf MNQ kaum besser als Zufall; enge Stops am Level werden ausgestoppt. Wirkung hat die Box zur NY-Eroeffnung – die steckt schon im Sitzungsplan.**

---
# Runde 293: KOMPLETTER Sitzungsplan auf echten Ticks vs. 1m-Kerzen (189 Tage 01-09/2026, 426 Trades, alle 7 Bausteine)
- Erster Lauf zeigte riesige Abweichungen -> eigener Fehler: Kerzen sind back-adjusted (+300 bis +940 Pkt), Ticks haben echte Preise. Nach Verschiebung je Tag:
- Trade fuer Trade 89-100 % gleich (+-5 $), Vorzeichen 100 % gleich. Plan: Kerzen +28.461 $ PF 1,76 | Ticks +28.756 $ PF 1,77 (Ziel streng 1 Tick durch: gleich).
  → **Lektion 35: Der Sitzungsplan ist auf Ticks bestaetigt – die 1m-Kerzen-Rechnung ist nicht zu optimistisch. Bei jedem Tick-Vergleich die Back-Adjust-Verschiebung beachten!**

---
# Runde 294: Chris Creamer (Robbins World Cup Micro 07/2025, +100 %) - Umfeld (Value up/down) -> Location (Fib 0,705-0,886 unter VAL) -> Bestaetigung (Absorption + 2. Kerze scheitert hoeher), MNQ 5m, 09:30-11:00
- 312 Varianten je Modus (5 J. Kerzen): bestanden mit 12 % | Muenze 11 % | gegen 4 %. Median-PF mit 0,86/0,91/1,24 vs. Muenze 0,96/0,96/0,96 -> als Familie kein Vorteil.
- Exakte Chris-Regel: nur 26 Trades in 5 Jahren (~5/Jahr), Summe wenige 100 $ -> mechanisch zu selten, um etwas zu beweisen. "Fib unter VA" hat die hoechsten Median-PF (0,90/1,42/1,66), aber nur ~35 Trades.
- Auswahl-Test mit 1,43 vs. Muenze 1,16 vs. gegen 0,65 -> leichter Hinweis, getragen von Varianten mit 17-23 Trades (Zufall moeglich).
- Orderflow-Bestaetigung (Delta A < 0, B > 0, Tick-Jahr): PF 2026 1,04 vs. ohne 1,06 -> bringt nichts. GEX nicht testbar (keine Optionsdaten).
  → **Lektion 36: Die diskretionaere Wettbewerbs-Strategie laesst sich mechanisch nicht als Vorteil bestaetigen; sie feuert regelgetreu kaum. Ein Monat +100 % im Wettbewerb ist Auslese (viele Teilnehmer, hohes Risiko), kein Beweis.**

---
# Runde 295: TradingView-Liste des Nutzers (Sitzungsplan 50K, 02.10.2025-02.10.2026, 522 Trades, +35.022 $) vs. Backtest
- Gleiche Trades: L/P/B/W/N 99-100 % gleiches Ergebnis (+-10 $), C 97 %, I 75 % (mehrere I am selben Tag). TV +35.672 $ PF 1,83 vs. Backtest ohne Netting +33.422 $ PF 1,68.
- Nur im Backtest: 39 durch Netting (Gegenposition offen - gewollt); Rest: Trend-Score knapp an der Schwelle, Anlaufzeit am Listenbeginn - und
  **FEHLER im Pine: Tag NACH einem US-Feiertag fehlte (28.11., 20.01., 17.02., 26.05., 22.06., 06.07., 08.09.).** timeframe.change("1D") legt die
  Feiertags-Sitzung mit dem Folgetag zusammen -> keine Box-/Zaehler-Ruecksetzung. Behoben: Sitzung = NY-Datum von (Zeit + 6 h). Gleiches im Gold-Bot behoben.
  → **Lektion 37: Tageswechsel in Pine nie mit timeframe.change("1D") bei Futures mit Feiertagen; immer ueber das 18:00-NY-Datum.**

---
# Runde 297: SSRN-/Forschungs-Effekte (7 Arbeiten) auf MNQ, ES(MES), MGC, MCL - regelgetreu, mit Kosten
- A Gao/Han/Li/Zhou Intraday-Momentum (erste -> letzte 30 Min): ueberall Verlust (PF 0,5-0,9). Veroeffentlichter Effekt nach Kosten auf Futures 2021-26 nicht vorhanden.
- B Zarattini/Aziz/Barbon Noise Area: MNQ besteht (PF 1,39/1,30/1,17, +16,9 T$ je Mikro), ES nicht (2026 PF 0,69). r297b: 2021-25 robust (alle Nachbarn PF_L 1,3-1,7, Muenze 0,94/0,91),
  aber 2026 Median PF 1,01, Auswahl-Test 0,98. Korrelation zum Sitzungsplan 0,44; Plan + Noise Area: Sharpe 2,74 -> 2,62, Rueckgang -4,5 -> -5,9 T$ -> bringt dem Plan NICHTS.
- C Pre-FOMC-Drift: 2026 PF 0,02-0,19 -> verschwunden (passt zur Literatur "disappearing drift").
- D Overnight-Drift 02-04 NY nach rotem Vortag: MNQ 1,26/1,11/1,24 (+3,9 T$), Short-Kontrolle verliert; ES nicht -> schwach, nur Beobachtung.
- E Gap-Fade: MNQ/MGC/MCL nein, ES >= 0,5 ATR knapp (1,07/1,16/1,08, +2,8 T$) -> zu schwach.
- F Turn-of-Month: uneinheitlich, Kontrolle aehnlich -> nein. G Vor-Feiertag: 14-50 Trades -> nicht belastbar.
  → **Lektion 38: Beruehmte Paper-Effekte sind nach Kosten auf Mikro-Futures 2021-26 meist weg. Der einzige robuste (Noise Area auf MNQ) ist wieder MNQ-Momentum – und steckt im Sitzungsplan schon drin.**

---
# Runde 298: BTC OCO-Straddle (Buy-Stop + Sell-Stop, eine fuellt -> andere geloescht), Binance 1m 09/2021-09/2026
- 448 Varianten (Anker 00:00 UTC / 08:00 UTC / 09:30 NY / alle 4 Std; Abstand 60-Min-Spanne / 0,5-2 ATR / 0,3-1 %; Stop andere Order / halber Abstand; Ziel 1-3R / Zeit):
  bestanden mit 3 % | Muenze 1 % | gegen 0 %; Median-PF 0,89/0,89/0,88 (6 Bp), 0,79/0,79/0,77 (12 Bp CFD). Auswahl-Test mit 0,92 vs. Muenze 0,88.
- Scheinbarer Treffer "Tages-OCO 00:00 UTC +-1 %, 24 Std gueltig, Stop andere Order, raus nach 48 Std" (PF 1,19/1,19/1,18) war ein EIGENER FEHLER:
  Haltedauer in Kerzen statt Zeit gezaehlt; Binance hat Minuten-Luecken -> Trades liefen laenger und uebersprangen Folgetage. Zeitgenau (r298b): PF 1,02-1,10 (Binance),
  1,05-1,24 (CME), 2025 in allen Varianten deutlich im Minus, Binance unter Kaufen-und-Halten.
  → **Lektion 39: OCO-Straddle auf BTC hat keinen belastbaren Vorteil. Und: Zeitfenster immer ueber die Uhrzeit, nie ueber Kerzen-Anzahl (Datenluecken!).**

---
# Runde 299: BTC - alles Restliche (Stunde, Wochentag, Funding, Open Interest, Long/Short-Ratio, CME-Luecke, ETH/BTC, Absturz-Kauf, Zeitreihen-Momentum)
- Nichts bei Stunde/Wochentag/ETH-BTC/Absturz-Kauf/RSI2; Funding/OI/LSR nur knapp mit 6 Bp, mit 12 Bp weg.
- **CME-Wochenendluecke MITGEHEN** (nicht schliessen!): Richtung Fr 17:00 NY -> So 18:00 NY, Einstieg So 18:00, Stop = Freitagsschluss, Ziel 1R/2R, max 5 Tage.
  1R: PF 1,58/1,55/1,44 (6 Bp), 1,32/1,31/1,23 (20 Bp), 0,88 bei 50 Bp. 2R: 1,81/1,39/1,51 (6 Bp), 1,58/1,21/1,35 (20 Bp). "Luecke schliessen" verliert (PF 0,55).
  ABER: nur Long schwach 2021-23 (Baerenmarkt), nur Short schwach 2024-26 -> wirkt nur mit beiden Richtungen; ~44 Trades/Jahr; eine von ~50 Varianten dieser Runde.
- Zeitreihen-Momentum 30-70 Tage: duenn, Nachbarn uneinheitlich, Rueckgang 50-80 %. 50 T long/flach PF 1,14/1,18/1,08 (6 Bp), Kosten fast egal.
  → **Lektion 40: Bei BTC fuer kleines Eigengeld entscheiden die Gebuehren (> 0,3 % je Runde = alles weg) und ob man shorten kann. Wochenend-Momentum ist der einzige brauchbare Kandidat - erst klein/papier.**
- r299c: Binance Spot (DE, nur Long, 0,1 %/Seite): ohne Filter 2021-23 Verlust; MIT Trendfilter (50-Tage-Rendite > 0) 1R: PF 1,53/1,63/4,74 (20 Bp), Rueckgang -8 %, aber nur ~13 Trades/Jahr
  (Filter nach Sichtung gewaehlt -> leichtes Datenschnueffeln). Vantage-CFD beide Richtungen (8 Bp + Swap): 1R 1,53/1,51/1,41, 2R 1,76/1,35/1,48; Problem: Mindestgroesse 0,01 BTC (~840 $) = Hebel bei 100 EUR.

---
# Runde 300: BTC "10 Trades am Tag" - neue Familien (MNQ->BTC, ETH->BTC Lead-Lag, Funding-Termine, runde 1.000-$-Marken, Kurzzeit-Extreme, Wochenende)
- Brutto-Vorteil je Trade ueberall nur -4 bis +4 Bp (Mittel ~0); Kosten Vantage ~8 Bp -> PF mit Kosten 0,16-0,89, NICHTS > 1 bei >= 1 Trade/Tag.
- Einzige Ausnahme: Wochenende 60-Min-Bewegung > 2 Sigma MITgehen, 60 Min (+11,6 Bp, PF 1,15) - nur 0,1 Trades/Tag, 206 Trades.
  → **Lektion 41: Fuer viele Trades am Tag braucht man > Kosten an Vorteil je Trade (hier > 8 Bp). BTC liefert intraday ~0 Bp. Viele Trades = sicherer Verlust.**

---
# Runde 301: BTC Indikator-Bibliothek (20 neue Indikatoren x 5 Filter x 1h/4h/1D, L/S Vantage + Long Binance)
- Familie: L/S bestanden 13 % vs. Muenze 6 % vs. gegen 3 %; Long 20 % vs. Muenze 11 %. Auswahl-Test L/S 1,17 vs. Muenze 0,99; Long 1,31 vs. 1,03. 1h: fast nichts (5-8 %), Tag: 24-36 %.
- Staerkster Cluster: TAGES-Trendfolge. **Ichimoku (Kurs ueber/unter Wolke + Tenkan/Kijun)** besteht mit fast allen Filtern:
  L/S Vantage ohne Filter: JEDES Jahr im Plus (+13/+15/+32/+26/+11/+42 %), +138 % vs. Kaufen-Halten +67 %, aber Rueckgang -53 %, 13 Trades/Jahr.
  Long Binance + Choppiness<50: +118 %, Rueckgang -23 %, 8 Trades/Jahr. Keltner-Ausbruch 1D + Chop<50 aehnlich (+113 %, -21 %).
- Bollinger-Squeeze sah in der Breite gut aus, im Detail nicht (Summe -21 bis +46 %).
  → **Lektion 42: BTC belohnt nur langsame Trendfolge auf Tagesbasis (wenige Trades). Ichimoku 1D ist der robusteste Kandidat (1 von 315 Varianten - Mehrfachtest beachten, aber Cluster stimmt mit r248/r299 ueberein).**

---
# Runde 302: je ~100 neue Strategien (TA-Lib inkl. 61 Kerzenmuster) und ~150 Filter fuer MNQ und BTC
- r302a Strategien: MNQ 5m/15m bestanden 4,5 % vs. Muenze 4,7 %, Auswahl-Test 1,14 vs. 1,00; BTC 4h/1D 11,3 % vs. 9 %, Auswahl 0,95 vs. Muenze 1,11 -> nichts Neues.
- r302b Filter auf Sitzungsplan: 21 % "verbessern" vs. Zufallsfilter 10 %. Spitzenreiter "Uebernachtspanne ueber Median" (PF 2,06/1,94/2,04).
- **r302c EIGENER FEHLER:** Uebernachtspanne nach KALENDERtag gruppiert -> enthielt den Abend NACH der Sitzung (Blick in die Zukunft). Richtig (Sitzungstag 18:00-09:29,
  Schwelle nur aus Vergangenheit): kein Vorteil mehr (Summe 124k -> 80-119k, PF in Lernen/Pruefen nicht besser). Gap in Trade-Richtung: nur 2026 besser, Summe 124k -> 88k.
  BTC-Ichimoku-Filter: 11 % = Zufall 11 %.
  → **Lektion 43: Tagesmerkmale IMMER ueber das Sitzungsdatum (18:00-Wechsel) bilden, nie ueber das Kalenderdatum. Ein Filter, der "zu gut" ist, ist fast immer ein Leck. Am Plan wird nichts geaendert.**

---
# Runde 303: Multi-Timeframe kreuz und quer (25 HTF-Zustaende x 25 LTF-Ausloeser x Haltedauern, zustimmend/widersprechend/allein, Muenze)
- MNQ (LTF 1m/5m, HTF 15m/60m/4h/1D, nur 09:30-15:30, flat 16:00): zustimmend 4,1 % vs. Muenze 3,6 %, Auswahl-Test 1,09 vs. Muenze 1,25 -> NICHTS.
  Spitzen sind 3-Soldaten-Muster mit ~45 Trades in 5 Jahren (PF 2026 "699" = 1-2 Trades) - Zufall.
- BTC (LTF 15m/1h, HTF 4h/1D/1W, 1-3 Tage halten, 8 Bp): zustimmend 8 % vs. Muenze 5 % vs. widersprechend 4 %, Auswahl 1,36 vs. 0,94; 1D-Filter am besten (11 %).
- r303b Kontrolle ZUFALLSZEIT in HTF-Richtung: 1D 7 % bestanden, Median-PF 0,95/0,97/1,07 = praktisch gleich wie mit Ausloeser (11 %, 0,98/0,97/1,07).
  Der kleine Vorteil kommt vom Tagestrend, nicht vom Einstiegsmuster; Tagestrend allein mit 1 Tag Halten ist nach 8 Bp ~ Null.
  → **Lektion 44: "Indikator auf hoeherer Zeitebene, Einstieg auf kleinerer" erzeugt keinen neuen Vorteil - es verteilt nur den vorhandenen (oder fehlenden) Trendvorteil auf mehr Trades
  und mehr Kosten. Bei BTC bleibt Ichimoku 1D (langes Halten) besser; bei MNQ bleibt der Sitzungsplan unveraendert.**

---
# NACHT-ZYKLEN (Nutzer schlaeft; je 100 neue Ideen recherchieren -> kreuz und quer testen). Rahmen: nacht/rahmen304.py
# Sitzungs-Matrizen, 4 Ausstiege (Sitzungsende / 60 Min / Stop 0,3 ATR + Ziel 0,6 / Stop 0,5 ATR), Muenze, Auswahl-Test. BTC ab jetzt Binance 24/7 mit Taker-Volumen
# (m1_BTC ist auf CME-Handelszeiten beschnitten!). POSITIV-KONTROLLE: P-Baustein im Rahmen nachgebaut -> PF 1,43/1,34/1,43 (wie bekannt) -> Rahmen misst richtig.

# Runde 304 (Zyklus 1): 100 benannte Setups (Crabel, Raschke/Connors, Williams, Connors-RSI2, Dalton/Market Profile, Sitzungen, VWAP, Regime, Kim-Hansen 2026, Mesfin-GMM 2026, Kalender)
- MNQ allein 8,5 % bestanden vs. Muenze 9,0 %; mit Tagesfilter zustimmend 11 % vs. 8 %, aber Auswahl-Test 0,76 vs. Muenze 0,86; Paare 9,7 % vs. 8,5 %, Auswahl 0,88 vs. 1,13 -> NICHTS.
- BTC (8 Bp, Einstieg 13:30 UTC): ueberall UNTER Muenze (1-3 %), Auswahl-Test 0,35-0,72 -> Tages-Setups intraday zahlen die Kosten nicht.
- Beste Paare (z. B. Varianz-Verhaeltnis + Mesfin-GMM, 53 Trades) sind Einzelfaelle aus ~16.000 Varianten.
  → **Lektion 45: Die klassischen Buch-Setups (Crabel, Raschke, Williams, Connors, Dalton) haben auf MNQ 2021-26 und BTC keinen Vorteil mehr - weder allein, noch gefiltert, noch gepaart.**

# Runde 305 (Zyklus 2): ~130 Setups aus neuen Quellen - Intermarket (ES/Gold/Oel/BTC -> MNQ; ETH/SOL/MNQ/ES/Gold -> BTC), gelernte Saisonalitaet (walk-forward),
# Maschinelles Lernen walk-forward (Logit, Random Forest, Gradient Boosting, kNN; je Jahr nur mit frueheren Jahren trainiert), Andrea-Unger-Methode (3 Ausbrueche x 10 Tagesmuster)
- MNQ allein 9,7 % vs. Muenze 10,9 %. Je Familie: Intermarket 6 % (Muenze 11 %), Saison 12 % (13 %), ML 6 % (7 %), Unger 15 % (11 %).
  ML schlaegt den Zufall NICHT (Median-PF 2026 0,80). Unger 2-/3-Std-Spanne-Ausbruch: Lernen/Pruefen ~1,15-1,25, 2026 aber 0,73-0,97.
- Tagesfilter zustimmend: 10,4 % vs. 7,8 %, Auswahl 1,19 vs. 0,87 (leicht); Paare 10,2 % vs. 7,4 %, Auswahl-Median 2,12 aber nur 30 % > 1 (Ausreisser, ~60 Trades).
- BTC: alles unter/gleich Muenze (1-2 %). Einziger Ausreisser "gelernter Donnerstag" (Einstieg 13:30 UTC bis 24:00: 1,68/1,39/1,49, 191 Trades) - 1 von 137, r299 fand bei Wochentagen nichts -> nur beobachten.
  → **Lektion 46: Weder andere Maerkte (Intermarket) noch Machine Learning noch gelernte Uhrzeiten liefern MNQ/BTC-intraday einen Vorteil ueber Zufall. ML lernt auf 1.000 Tagen nur Rauschen.**

# Runde 306 (Zyklus 3): Volumen, Orderfluss, Uebernacht-Drift (~160 Setups; BTC mit ECHTEN Taker-Daten 5 Jahre + Halten 1-3 Tage)
- MNQ allein 9,5 % vs. Muenze 8,8 %; zustimmend 12,5 % vs. 8,3 %, aber Auswahl-Test 0,53 (!) vs. Muenze 0,90; Paare UNTER Muenze. -> nichts.
- NY-Fed-Uebernacht-Drift auf MNQ: long ab 18:00/01:00/02:00/03:00 = nur der allgemeine Long-Drift (PF ~1,0-1,2), "nach Verkaufsdruck am Schluss" SCHLECHTER (0,75-0,95).
- BTC: allein 3,6 % vs. Muenze 4,6 %, auch mit 1-3 Tagen Halten. Echte Taker-Daten (CVD, Divergenz, Absorption, Taker-Quote) = kein Vorteil.
  → **Lektion 47: Volumen und Orderfluss (auch ECHTER Kaeufer/Verkaeufer-Fluss bei BTC ueber 5 Jahre) sagen die naechsten Stunden/Tage nicht voraus. Bestaetigt r291 (MNQ-Ticks).**

# Runde 307 (Zyklus 4): 15 klassische Chartformationen (Bulkowski/Edwards-Magee/Sperandeo; ZigZag-Wendepunkte erst nach Bestaetigung) x 1/5/15/60 Min x mit/gegen
- MNQ allein 6,9 % vs. Muenze 5,3 %; zustimmend 11,3 % vs. 7,5 %, aber Auswahl-Test 0,61 vs. Muenze 1,07; Paare = Muenze -> nichts.
- BTC allein 4,3 % vs. 3,1 %; Auswahl zustimmend 1,36 vs. 0,88 (wieder nur der Tagestrend). Auffaellig: "CHoCH 60m mitgehen, 1 Tag halten" PF 1,40/1,37/1,50 (259 Trades, p = 0,014 gegen 500 Muenzen).
- r307b Robustheit: 30m 0,89/0,96/0,90, 45m 1,13/0,73/0,96 -> KEIN Plateau, nur die eine Einstellung -> verworfen (bei ~800 Varianten erwartet man solche p-Werte).
  → **Lektion 48: Chartformationen (Dreiecke, Flaggen, Kopf-Schulter, Doppel-Tops, BOS/CHoCH ...) sind auf MNQ und BTC intraday Muenzwurf. Einzelne Treffer ohne Nachbar-Plateau = Zufall.**

# Runde 308 (Zyklus 5): ICT/Smart-Money-Konzepte (Silver Bullet 3 Fenster, Judas Swing, Power of Three, Midnight-/08:30-Open, NDOG/NWOG, CBDR/Asien-SD, SMT, OTE,
# Premium/Discount, MSS+Displacement, Breaker, Kill Zones, IPDA, FPFVG, Opening Range Gap, Makrozeiten) - 106 Setups, MNQ und BTC im NY-Raster
- MNQ: erstmals ueber Muenze in fast allen Ebenen (allein 10,8 % vs. 7,5 %; zustimmend 14 % vs. 8,2 %, Auswahl-Test 1,53 / 87 % > 1 vs. 0,96). BTC: nichts (0-2 %).
- ICT-SMT wie gelehrt (Umkehr) VERLIERT auf MNQ an allen 3 Levels (PF 0,62-0,82). Die GEGENRICHTUNG gewinnt ueberall:
- **r308b/c KANDIDAT "MNQ-Fuehrungs-Ausbruch":** MNQ beruehrt Vortages-Hoch/-Tief (RTH), ES hat sein Vortages-Extrem seit 09:30 noch NICHT erreicht -> MIT MNQ, flat 16:00, kein Stop:
  ohne Filter 1,27/1,52/1,18 (448 Trades, p 0,017 gegen 300 Muenzen, doppelte Kosten 1,24/1,48/1,15); mit SMA20-Tagestrend zustimmend 1,76/1,95/1,67 (249 Trades, p < 0,003).
  18 Nachbarn (Beruehrung/Schluss, ES-Abstand 0/0,05/0,15 ATR, SMA20/50/ohne) ALLE > 1. Gegenprobe "ES hat schon gebrochen": ~1,0. Andere Level (Uebernacht, erste Stunde/30 Min) ebenfalls 1,1-1,5.
  Rollentausch (ES fuehrt) wirkt NICHT (MNQ aufholen 1,23/0,63/0,89; ES mit ES 1,08/0,56/0,94) -> Nasdaq-Fuehrung ist asymmetrisch. BTC/ETH: nichts.
  Schwaechen: long 2026 0,82, short 2021-23 1,07; Grossteil 09:30-10:00; Sharpe allein 0,99 (SMA20: 1,48). Mit Plan: Korrelation 0,16-0,19; Plan 2,52 -> Plan + SMA20-Variante 2,71 (+18k $ / 5 J.).
  Gefunden in einer Nacht mit ~600 Setups x Filtern -> Mehrfachtest-Risiko; Plateau + asymmetrische Gegenprobe sprechen dafuer. Status: BEOBACHTEN / Papier-Vorwaertstest, nicht live.
  → **Lektion 49: ICT-SMT als Umkehrsignal ist auf MNQ falsch herum. Wenn der Nasdaq ein Vortages-Extrem VOR dem S&P bricht, laeuft er eher weiter (Fuehrung, nicht Divergenz).**

# Runde 309 (Zyklus 6): VORAB FESTGELEGTER FAMILIENTEST "Fuehrung MNQ vs. ES" (10 Level x 4 Regeln x Beruehrung/Schluss = 80) + 14 Spread-/Rel.-Staerke-Setups
- "MNQ fuehrt -> MIT MNQ": 31 % bestanden (alle Ausstiege) vs. Muenze 7,5 %; Median-PF 1,13/1,18/1,04; ALLE 20 Level-Varianten mit positiver Summe (+2k bis +22k $, 1 MNQ).
  Staerkste: Vortag (Schluss 1,54/1,62/1,28, Beruehrung 1,28/1,52/1,18), London 02-08:30, IB 60, Asien. Schwaecher: OR 15/30, P-Box (2026 < 1).
- "MNQ fuehrt -> gegen MNQ" (= ICT-SMT als Umkehr): 0 % bestanden, Median 0,87/0,77/0,89. "ES fuehrt -> MNQ mit ES": 6 % (< Muenze). Spread-/Rel.-Staerke-Tagesideen: = Muenze.
  → **Lektion 50: Der r308-Kandidat ist KEIN Einzeltreffer: Die ganze vorab definierte Familie "Nasdaq bricht ein Level vor dem S&P -> mitgehen" schlaegt den Zufall deutlich,
  die ICT-Lehrmeinung (Divergenz = Umkehr) ist auf MNQ systematisch falsch. Beste Umsetzung: Vortages-Hoch/-Tief + Tagestrend (SMA20) -> Plan-Sharpe 2,52 -> 2,71.**
- r309b LUCID-Pruefung (konservativ: Zwischentief des neuen Bausteins zeitgleich mit Plan-Tal): Plan netto je Pfad Median 1.923 $ -> Plan + 1 MNQ neu 1.314 $, + 2 MNQ 1.392 $;
  mehr Eval-Versuche (1,70 -> 1,89/2,08), erste Auszahlung kaum schneller (11,7 -> 11,0/10,0 Wochen). -> Fuer das Lucid-Konto KEIN Gewinn. Bleibt Beobachtung.

# Runde 310 (Zyklus 7): Termine & Kalender 2.0 (NFP/CPI 08:30, FOMC, Feiertage, Monats-/Quartalsende, Verfall, VIX-Mittwoch, Wochentag x Uhrzeit, Saison; BTC: Deribit-/CME-Verfall)
- MNQ allein 14,9 % vs. Muenze 7,5 % (aber Long-only-Setups profitieren vom Aufwaertstrend; Muenze ist hier zu streng). BTC: unter Muenze.
- Bestaetigt die Plan-News-Regel: ORB 30 an News-Tagen 0,80/0,65/0,73, an Nicht-News-Tagen 1,15/1,24/1,02.
- **r310b KANDIDAT "NFP-Spitze faden":** Bewegung 08:30-08:45 am NFP-Tag -> Gegenrichtung ab 08:45, bis 16:00: PF 2,80/4,10/2,87, JEDES Jahr im Plus (+0,8k bis +4,0k $/Jahr, 1 MNQ),
  alle 24 Nachbarn (Fenster 2-30 Min x Halten 60 Min/09:30/16:00 x Stop) mit positiver Summe; Spiegel "mitgehen" 0,32/0,24/0,31. ABER nur 59 Trades (12/Jahr). CPI: uneinheitlich (Lernen < 1).
- Verfall-Freitag "Eroeffnung mitgehen": Gegenprobe (andere Freitage) aehnlich -> kein Verfallseffekt. Montag long 1,35/1,56/1,73 (2021-22 negativ; 1 von 5 Wochentagen) -> nur Beobachtung.
  → **Lektion 51: Termine schlagen Muster: Der erste NFP-Ausschlag wird auf MNQ ueberwiegend wieder abverkauft/-gekauft. Kleine Stichprobe (59) -> Papier/Vorwaertstest.**

# Runde 311 (Zyklus 8): Wirtschaftsdaten 2.0 (Erstantraege, ISM, Conference Board, UMich, EIA, NFP/CPI/FOMC) + Schock-Kerzen + Gap-Klassen auf MNQ, Gold, Oel (richtige Kosten je Markt)
- MNQ allein 10,9 % vs. Muenze 11,7 %; Gold 7,3 % vs. 4,7 %; Oel 3,3 % vs. 3,8 % -> nichts.
- NFP-Fade gilt NUR fuer MNQ: Gold eher mitgehen (1,66/0,97/1,68), Oel uneinheitlich -> keine allgemeine "Ueberreaktion", MNQ-spezifisch (Beobachtung).
  → **Lektion 52: Regelbasierte Wirtschaftsdaten-Termine und Schock-Kerzen haben weder auf MNQ noch auf Gold/Oel einen Vorteil. Effekte uebertragen sich nicht zwischen Maerkten.**

# Runde 312 (Zyklus 9): 34 TradingView-Community-Indikatoren (Supertrend, UT Bot, HalfTrend, SSL, QQE, Hull, WaveTrend, Chandelier, Range Filter, Squeeze, McGinley, STC,
# Fisher, KST, TSI, Laguerre, SMI, Vortex, Elder Impulse, Alligator/Fraktale, ALMA, ZLEMA, VWMA, Coppock, DPO, Klinger, Force, RVI, Connors-RSI, Nadaraya-Watson, Camarilla)
# als Ausloeser (MNQ 5/15m, BTC 1h/4h) x Zustaende hoeherer Zeitebenen (MNQ 60m/4h/1D, BTC 4h/1D/1W) - ~70.000 Kombinationen
- MNQ: allein 5,6 % vs. Muenze 3,4 %; zustimmend 3,2 % vs. 4,3 %; widersprechend 2,4 % vs. 3,9 %; Auswahl zustimmend 1,19 vs. 1,09 -> nichts.
- BTC: allein 1,9 % = Muenze; zustimmend 5,6 % vs. 5,9 % -> nichts. Camarilla H4/L4-Ausbruch MNQ bis 16:00 ~1,3/1,15/1,13 = bekannter Tagestrend-Effekt.
  → **Lektion 53: Die beliebten TradingView-Indikatoren (UT Bot, Supertrend, Squeeze, WaveTrend, QQE ...) sind - allein und mit Trendfilter hoeherer Zeitebene - Muenzwurf.**

# Runde 313 (Zyklus 10): META-STRATEGIEN ueber alle 687 MNQ-Setups der Nacht (Rotation zu den zuletzt besten / schlechtesten, Ensemble "alle mit positiver Bilanz")
- Rotation: 13 % bestanden vs. Zufallsportfolios 5-9 %; beste Sharpe 0,75 (Plan: 2,52), max. Rueckgang bis -21k $. Anti-Rotation 6 %. Ensemble: 0 %, -265k bis -716k $.
  → **Lektion 54: "Immer die Strategie handeln, die zuletzt lief" holt aus vielen Null-Strategien keinen brauchbaren Vorteil heraus; Ensembles aus Null-Strategien verlieren die Kosten.**

# Runde 314 (Zyklus 11): AL-BROOKS-PRICE-ACTION (H1/H2, Keil-Flagge, EMA-Ruecklauf, Ausbruch-Ruecklauf, Trend from the Open, Spike, MTR, zweiter Versuch, ii, EMA-Luecke, Final Flag)
- MNQ allein 10,7 % vs. Muenze 9,5 %; zustimmend 14,6 % vs. 7,7 %, Auswahl 2,20 (73 % > 1) vs. 1,12. BTC: zustimmend 8,8 % vs. 5,1 %, Auswahl 1,38 vs. 0,88 (wieder Tagestrend).
- **r314b KANDIDAT "Brooks Ausbruch-Ruecklauf" (MNQ):** Eroeffnungsspanne 09:30-11:00 (6 x 15 Min), Schluss ausserhalb, erste Ruecklaufkerze (tieferes Hoch UND tieferes Tief) bleibt
  ausserhalb -> Stop-Einstieg ueber/unter ihr, 60 Min halten: 1,86/1,88/2,33 (229 Trades), doppelte Kosten 1,68/1,74/2,16, p < 0,002 gegen 500 Muenzen, long 1,82 / short 2,03.
  Plateau bei 15- und 30-Min-Kerzen (alle Spannen 30-120 Min meist > 1), NICHT bei 5/10 Min. Klein: +6k $ in 5 J. (1 MNQ), Rueckgang nur -0,7k; Korrelation Plan 0,11;
  Plan-Sharpe 2,52 -> 2,61 (1 MNQ) / 2,69 (2 MNQ). Status: Beobachtung.
  → **Lektion 55: Bei Brooks traegt nur der "Ausbruch-Ruecklauf" auf 15/30-Min-Kerzen; H1/H2-Zaehlen, Keile, MTR, Spikes sind allein Muenzwurf.**

# Runde 315 (Zyklus 12): "Esoterik & Zahlen" - Mondphasen, Merkur rueckläufig, Sonnenwende, Freitag 13., Gann Square of 9, Gann-Zeitzyklen, Fibonacci-Extension/-Retracement, drei Schuebe
- Mond/Merkur/Sonnenwende/Fr 13.: Muenzwurf (Vorzeichen wechseln zwischen Zeitraeumen; BTC sogar umgekehrt zu Dichev/Janes). Fibonacci-Retracement-Abpraller: alle < 1 oder ~1.
- Einzig "Gann Square of 9 90 Grad Ausbruch" 1,10/1,30/1,39 (1.209 Trades) und "Gann-Zeit: mit Tagesbewegung" ~1,1 - das ist nur der bekannte MNQ-Effekt
  "Ausbruch vom Eroeffnungskurs / Morgenrichtung laeuft weiter" (sqrt(Kurs) ist bloss eine Volatilitaets-Skala). Alle "Wende"-Varianten verlieren (Gann-Zeit-Wende 0,73-0,85).
  → **Lektion 56: Esoterik hat keinen eigenen Vorteil. Wo Gann "funktioniert", steckt der schon bekannte Intraday-Momentum-Effekt dahinter; die magischen Zahlen sind egal.**

# Runde 316 (Zyklus 13): ANALOG-TAGE (k-naechste-Nachbarn ueber den bisherigen Tagespfad; euklidisch / Korrelation / DTW; k 10/30/100; nur fruehere Sitzungen)
- MNQ allein 3,8 % vs. Muenze 5,2 %; BTC allein 0 % vs. 3,9 % (Auswahl 0,76). Nur mit Tagestrend-Filter (zustimmend) Auswahl 1,42 - das ist der Tagestrend, nicht die Analogie.
  → **Lektion 57: "Heute sieht aus wie damals" sagt den Rest des Tages nicht voraus - weder bei MNQ noch bei BTC.**

# Runde 317 (Zyklus 14): QUERSCHNITT - Buch-Setups, ICT, Kalender, Brooks auf Gold (MGC) und S&P (MES), richtige Kosten
- Familien: MGC allein 4,8 % vs. Muenze 3,1 %; ES 5,0 % vs. 3,9 % -> nichts Neues.
- Kandidaten-Gegenprobe: NFP-Fade auf ES 1,47/2,92/2,90 (traegt bei Aktienindizes, bei Gold nicht); Montag long auf ES 1,21/1,51/1,56 (Aktien-Montagseffekt, Gold nicht);
  Brooks Ausbruch-Ruecklauf auf ES 2026 0,44-0,85, auf Gold 0,59-0,93 in Pruefen -> NUR MNQ -> herabgestuft.
  → **Lektion 58: Echte Effekte sollten auf verwandten Maerkten (MNQ <-> ES) wenigstens in die gleiche Richtung zeigen. NFP-Fade und Montag tun das, Brooks-Ruecklauf nicht.**

# Runde 318 (Zyklus 15): SPREAD-HANDEL MIT ZWEI BEINEN (MNQ/MES und BTC/ETH, beta-neutral, z-Score 30/60/120 Min / seit Eroeffnung, |z| 1,5-3, faden/mitgehen, 3 Ausstiege)
- 0 von 192 Varianten bestanden; Median-PF MNQ/MES 0,41-0,61, BTC/ETH 0,26-0,43. Spread-Bewegung je Trade (1-2 Bp) < Kosten beider Beine (3,2 Bp MNQ/MES, 13 Bp BTC/ETH).
  → **Lektion 59: Intraday-Paarhandel zwischen eng verwandten Maerkten ist nach Kosten chancenlos - die Abweichungen sind zu klein.**

# Runde 319 (Zyklus 16): RASTER "Sitzung A -> Sitzung B" (MNQ: Asien/London/Vor-NY/NY-Vormittag -> London-Start/08:30/09:30/12:00; BTC: Asien/Europa/USA -> 08:00/13:30/20:00)
- MNQ allein 10,7 % vs. Muenze 7,4 %, Auswahl 0,89 vs. 0,99; zustimmend Auswahl 0,42 (!). BTC allein 2,6 % vs. 3,7 %; nur mit Tagestrend Auswahl 1,43 (wieder der Tagestrend).
  → **Lektion 60: Was eine Sitzung tut, sagt die naechste nicht voraus (weder mitgehen noch faden) - ausser ueber den ohnehin bekannten Tagestrend.**

# Runde 320 (Zyklus 17): BTC-DERIVATE 2.0 (Funding, OI, Top-Trader-L/S Konten/Positionen, globales L/S, Taker-L/S; z-Score/Extrem/Aenderung/Quadranten/Divergenz; Halten bis 3 Tage)
- allein 6,7 % vs. Muenze 4,7 % (Einzel-Setups mit irgendeinem Ausstieg 15 vs. Muenze 20); zustimmend Auswahl-Test 0,44 vs. 0,80; Paare Auswahl 1,21 vs. 0,67 (aber nur 47 % > 1).
  → **Lektion 61: Auch Positionierungsdaten der Futures-Haendler (Funding, OI, Long/Short) sagen BTC ueber 1-3 Tage nicht verlaesslich voraus (bestaetigt r299 mit mehr Varianten).**

# Runde 321 (Zyklus 18): KALIBRIERUNG mit 300 ZUFALLSREGELN je Markt (zufaelliges Merkmal/Schwelle/Uhrzeit/Richtung, gleicher Test)
- MNQ Zufallsregeln: allein 6,5 % bestanden, mit Tagestrend zustimmend 9,9 %, Auswahl-Test zustimmend 0,82. BTC: 2,0 % / 4,5 %, Auswahl 0,96.
- Messlatte fuer die Nacht (MNQ allein / zustimmend): Buch-Setups 8,5/11 %, Intermarket+ML+Unger 9,7/10,4 %, Volumen 9,5/12,5 %, Formationen 6,9/11,3 %, ICT 10,8/14 %,
  Kalender 14,9/11,7 % (Long-Drift), Wirtschaftsdaten 10,9/11,6 %, TradingView-Indikatoren 5,6/3,2 %, Brooks 10,7/14,6 %, Esoterik 12,9/13,4 %, Analog 3,8/9,6 %, Sitzungsraster 10,7/10,1 %.
  -> Fast alles liegt beim Zufallsregel-Niveau (+0-5 Punkte). Deutlich darueber nur die vorab definierte Familie "MNQ fuehrt -> mit MNQ" (31 %).
  → **Lektion 62: Die richtige Messlatte ist nicht 0 %, sondern das, was ZUFALLSREGELN schaffen (~6-10 % bei MNQ). Erst deutlich darueber lohnt ein zweiter Blick.**

# Runde 322 (Zyklus 19): MARKET PROFILE 2.0 (TPO-Tagestypen nach Dalton um +90/+150 Min, Single Prints, Poor High/Low, Excess, TPO-Wertbereich, Profilform P/b)
- MNQ allein 6,2 % = Muenze 6,2 %; zustimmend 6,1 % vs. 8,9 %. BTC allein 2,6 % vs. 8,7 %. -> nichts (unter der Zufallsregel-Messlatte).
  → **Lektion 63: Dalton-Tagestypen und TPO-Feinheiten (Single Prints, Poor Highs, Excess) haben auf MNQ/BTC keinen messbaren Vorteil.**

# Runde 323: KANDIDATEN DER NACHT AUF DEM LUCID-KONTO (Regeln wie r285; Tal vorsichtig = alle Zwischentiefs gleichzeitig / optimistisch)
| Kombination | erste Auszahlung | Wochen bis Geld | Eval-Versuche | Auszahlungen | Netto/Pfad Median | Mittel |
|---|---|---|---|---|---|---|
| Plan | 78 % | 11,7 | 1,70 | 2,52 | 1.923 $ | 3.177 $ |
| Plan + F (Fuehrung) | 78-80 % | 10,6-11,0 | 1,66-1,89 | 2,39 | 1.314-1.476 $ | 3.266-3.375 $ |
| Plan + N (NFP-Fade) | 83-84 % | 11,6 | 1,58-1,60 | 2,30-2,34 | 1.240-1.354 $ | 2.947-3.013 $ |
| Plan + B (Brooks) | 77 % | 11,1 | 1,60 | 2,84 | 2.637 $ | 3.851 $ |
| **Plan + N + B** | **85-86 %** | 11,1-11,3 | 1,54-1,59 | **3,04** | **2.972 $** | **4.121-4.133 $** |
| Plan + F + N + B | 85-86 % | 10,1-10,4 | 1,69-1,85 | 2,97-3,06 | 2.629-2.779 $ | 4.181-4.203 $ |
- F verschlechtert den Median (mehr Eval-Versuche); N + B verbessert ihn deutlich. ABER: beide aus dieser Nacht (Mehrfachtest), B nur auf MNQ, N nur 59 Trades.
  -> Pine-Beobachtungs-Strategie um B erweitert (pine/mnq-beobachtung-fuehrung-nfp.pine). Empfehlung: 3-6 Monate Papier, dann neu entscheiden.
- r323b Zweit-Umsetzung (Minuten-Zustandsmaschine wie Pine): B 229/229 Trades identisch (PF 1,86/1,91/2,33); N 59 Trades, PF 2,84/5,00/3,34 (Rahmen 2,80/4,10/2,87).

# Runde 324 (Zyklus 20): GOLD-SPEZIAL (MGC 08:20-13:30: London-Fixing AM/PM, COMEX-ORB, London/Shanghai/Uebernacht -> 08:20, Risk-off mit MNQ, NFP/CPI, Monatsende, Wochentag,
# Luecke, runde Marken 10/50 $, Vortagslage, 10:00-Wende)
- allein 2,6 % vs. Muenze 1,7 % (unter der Zufallsregel-Messlatte), Auswahl 0,89 vs. 0,98; nur Wochentags-Zufaelle (Mo short, Fr long) oben.
  → **Lektion 64: Gold-typische Zeitpunkte (Fixing, COMEX-Eroeffnung, Shanghai) geben dem Gold-Bot keinen neuen Baustein.**

# Runde 325 (Zyklus 21): KONTO-REGELN fuer Lucid 50K Flex (Tagesverlust-Stopp, Polster-Groesse, Eval-/Funded-Groesse, Pause, Wochenlimit, nach Auszahlung kleiner)
- Tagesverlust-Stopp >= 750 $ und Pausen ab 1.000 $ greifen nie (Plan-Tage sind kleiner); 300/500 $ schaden (mehr Evals bzw. weniger Netto im Mittel).
- **Groesse im FUNDED-Konto ist der groesste Hebel:** Eval 1x / Funded 0,5x: erste Auszahlung 97 % (statt 78 %), 4,3 Auszahlungen (2,5), Netto Median 4.709 $ (1.923), 25 %-Quantil 2.491 $ (617).
  Groesser handeln (Eval 2-3x, Funded 1,5x) ist durchweg SCHLECHTER (mehr Evals, mehr Platzer).
- **r325b umsetzbar (ganze Kontrakte), Eval = voller Plan:**
| Funded-Aufstellung | erste Auszahlung | Wochen bis Geld | Auszahlungen | geplatzt | Netto Median | Mittel | schlechteste 25 % |
|---|---|---|---|---|---|---|---|
| voll L2 P2 C1 B1 W1 N1 I1 (heute) | 78 % | 11,7 | 2,52 | 70 % | 1.923 $ | 3.177 $ | 617 $ |
| **L1 P1 C1 B1 W1 N1 I1** | **92 %** | 13,0 | **3,47** | 58 % | **3.021 $** | **3.750 $** | **1.490 $** |
| P1 W1 C1 B1 | 96 % | 15,9 | 3,68 | 47 % | 3.484 $ | 3.819 $ | 1.405 $ |
| L1 P1 | 95 % | 15,9 | 3,81 | 40 % | 3.449 $ | 3.128 $ | 2.417 $ |
  Mechanismus: jede Auszahlung ist gedeckelt (max. 2.000 $, 50 % des Gewinns) und die Verlustgrenze zieht nach -> Ueberleben zaehlt mehr als Groesse. Preis: erstes Geld ~1-4 Wochen spaeter.
  → **Lektion 65: Bei Lucid Flex im Funded-Konto KLEINER handeln als in der Eval. Empfehlung: Eval voll (L2 P2 ...), Funded L1 P1 (Rest gleich). Einfach, ohne neue Strategie, logisch begruendet.**
- r325b je Startjahr (Netto Median / Anteil mit Auszahlung): voll 8.700/75 %, 1.923/89 %, 2.829/94 %, 1.873/82 %, -150/47 % (2021-2025) vs. Funded L1 P1: 8.700/100 %, 2.697/100 %, 3.050/95 %, 6.024/91 %, 788/80 % -> in JEDEM Startjahr gleich oder besser.

# Runde 326 (Zyklus 22): BTC MIT 100 EURO - Positionsgroesse/Risiko + KORREKTUR
- **EIGENER FEHLER (r301):** markt.lade("BTC") = Binance-Daten auf CME-Handelszeiten beschnitten (KEIN Samstag, Sonntag nur ab 22 Uhr) -> die Tageskerzen waren falsch.
  Auf echten 24/7-Tagen (daten/btc_binance_1m_247.parquet): Ichimoku L/S (Vantage) PF 1,08/0,99/1,22, nur +2 %/Jahr (r301 zeigte +138 % in 5 J.) -> NICHT mehr empfehlen.
  Ichimoku NUR LONG + Choppiness<50 (Binance) haelt: PF 1,21/1,22/1,58, 1x: +12 %/Jahr, max. Rueckgang -23 % (Kaufen+Halten +13 %/Jahr, aber -77 %).
- Groessen (100 EUR): Long+Chop 1x Endwert 175 EUR, 2x 257 EUR (-43 %), 3x 319 EUR (-59 %, Ruin 8 % im Bootstrap); Vol-Ziel/DD-Bremse ohne Vorteil gegenueber fest 1-2x.
- **Vantage-Mindestlot 0,01 BTC = ~8-facher Hebel bei 100 EUR: in der echten Geschichte Konto auf 0, Bootstrap-Ruin 82 %.** Kaufen+Halten 2x: Ruin 62 %.
  → **Lektion 66: Fuer 100 EUR nur Binance Spot (Bruchteile moeglich), Ichimoku-Long + Chop<50, Hebel 1x (max. 2x). KEIN Vantage-CFD mit 0,01 Lot. Daten immer pruefen: 24/7-Markt nie mit Boersenzeit-Daten testen.**
- r326b Wochenend-Momentum auf echten 24/7-Minuten (Stop/Ziel auch samstags, Ausstieg nach 5 Kalendertagen): beide Richtungen 1R 8 Bp 1,53/1,51/1,41 (wie r299, haelt);
  NUR LONG + 50-T-Filter (Binance, 20 Bp) jetzt 0,92/1,53/1,75 (r299c: 1,53/1,63/4,74) -> fuer Binance-Spot deutlich schwaecher als gedacht. Beide Richtungen braucht CFD/Futures
  (bei 100 EUR Mindestlot-Problem). -> BTC-Empfehlung fuer 100 EUR: Ichimoku-Long + Chop<50 auf Binance Spot, 1x.

# Runde 327: Robustheit BTC "Ichimoku NUR LONG + Choppiness" auf echten 24/7-Daten (Binance Spot, 20 Bp)
- Bestanden (alle 3 Zeitraeume > 1): 12h 46 %, 1D 67 %, 2D 100 % der Nachbarn; laengere Ichimoku (10/30/60, 12/36/72) und Chop < 45 am stabilsten (92 %).
- Standard 9/26/52, Chop 14 < 50: PF 1,25/1,25/1,63, 100 EUR -> 188 EUR (5 J.), max. Rueckgang -21 %, 17 % der Zeit investiert, ~15 Kaeufe/Jahr.
  -> pine/btc-ichimoku-long-chop.pine (Tageschart BINANCE:BTCUSDT, Alarme Kaufen/Verkaufen fuer manuelle Ausfuehrung).

# Runde 328 (Zyklus 23): "FUEHRUNG" ALS FILTER FUER DIE PLAN-BAUSTEINE (Trade nur, wenn MNQ in Trade-Richtung staerker als ES ist; seit 18:00 / Vortagsschluss / 09:30 / 60 Min)
- **EIGENER FEHLER, sofort korrigiert:** 'ein' in der Plan-Trade-Liste ist die SCHLUSSZEIT der Einstiegskerze; der erste Lauf nahm die Minute danach (1 Minute Blick voraus) und
  zeigte z. B. P "hinkt" = -966 $. Korrigiert: P "hinkt" +3.111 $ (1,26/1,07/0,63), P "fuehrt" 1,58/1,46/2,15 (ohne Filter 1,48/1,33/1,60) bei 94 % des Gewinns.
  C: "fuehrt seit 18:00" 2,41/1,82/2,33 (ohne 1,83/1,30/1,50), "hinkt" -1.188 $. Gesamtplan: fuehrt 1,74/1,53/2,24 vs. hinkt 1,26/1,25/1,34. Zufallsfilter besser in ~10-13 %.
- r328b Lucid: Filter nur C 1.899 $ Median (wie Plan), P+C 6.036 $ (!), P+C+B 2.190 $, alle 1.283 $ - Sharpe kaum veraendert (2,74 -> 2,75-2,77).
  -> Die Lucid-Pfad-Kennzahl springt zwischen aehnlichen Varianten stark = Rauschen. Fuehrungs-Filter: Beobachtung, nicht uebernehmen.
  → **Lektion 67: Einzelne Lucid-Mediane sind pfadabhaengig und verrauscht. Nur Ergebnisse uebernehmen, die ueber viele Varianten UND Startjahre gleich ausfallen (wie "Funded kleiner").**

# Runde 329: Verallgemeinert sich der NFP-Fade? (erste Reaktion 08:30-08:45 faden)
- MNQ: NFP 2,80/4,10/2,87; CPI 0,97/1,67/11,18 (Lernen < 1); PPI 0,94/0,61/1,36; Erstantraege 0,96/1,02/0,75. ES aehnlich (NFP ja, PPI nein, Erstantraege ~1).
  -> NUR NFP. Kein allgemeiner "Daten-Ueberreaktions"-Effekt -> N bleibt ein schwacher Einzelkandidat (59 Faelle). (PPI-Termine aus BLS-Archiv, Januar weggelassen; BLS sperrt Bots.)

# Runde 330 (Zyklus 24): UEBERNACHT-DRIFT (reine Nachtfenster 18:00/20:00/00:00/02:00/04:00 -> 03:00/06:00/08:29/09:29, long/short, Filter) auf MNQ und MES
- MNQ long alle Naechte: 2021-23 durchweg < 1 (0,80-1,01), 2024-26 1,0-1,3; bestanden 10 % (Zufallsregel-Niveau). MES: 1 %. Bester Filter "nach rotem RTH-Tag" 1,07/1,25/1,25.
  → **Lektion 68: Der beruehmte Overnight-Drift reicht nach Kosten auf Mikro-Futures nicht fuer einen eigenen Baustein (und war 2021-23 negativ).**

# Runde 331: Gegenprobe BTC-Regel (Ichimoku-Long + Chop<50, unveraendert) auf ETH und SOL (24/7, 20 Bp)
- 100 EUR -> BTC 188 / ETH 155 / SOL 133 EUR (Kaufen+Halten 183 / 84 / 74); max. Rueckgang -21 / -32 / -55 % (Halten -77 / -79 / -96 %).
  PF ETH 0,97/1,30/1,05, SOL 1,10/0,98/1,28 -> auf ETH/SOL nicht in jedem Zeitraum > 1, aber ueberall positiv und viel geringere Rueckgaenge.
  → Die Regel ist vor allem ein RISIKO-Filter (weniger Absturz) mit leicht positivem Ertrag - passend fuer kleines Eigengeld, kein Renditewunder.

# Runde 332 (Zyklus 25): ANCHORED VWAP (Anker: Woche, Monat, Jahr, FOMC, NFP, Luecken-Tag, 20-T-Hoch/-Tief, 52-W-Hoch/-Tief, Vortag; Eroeffnung-Seite, erster Test Abprallen/Durchbruch, weit weg -> zurueck)
- MNQ allein 9,7 % vs. Muenze 11,4 %; BTC 4,2 % vs. 3,2 % -> nichts. → **Lektion 69: Anchored VWAPs sind auf MNQ/BTC keine besseren Level als Zufall.**

# Runde 333 (Zyklus 26): ZERFALLSANALYSE der Plan-Bausteine (Halbjahres-PF, Trend je Trade, letzte 12 Monate vs. davor)
- Gesamtplan: ALLE 11 Halbjahre im Plus; PF letzte 12 Monate 1,76 vs. davor 1,49; Trend +2,3 $/Trade/Jahr (t +0,5) -> kein Zerfall.
- Je Baustein kein signifikanter Zerfall (t zwischen -1,4 und +1,3). Leicht abnehmend: C (-12 $/Trade/Jahr, t -1,3; PF 1,44 vs. 1,58) und N3 (t -1,4). Steigend: L, I.
  Schwaechste Konstanz: B und C (64 % der Halbjahre im Plus), W 73 %; P, L, I 91 %.
  → **Lektion 70: Der Plan zerfaellt nicht. C und N3 beobachten (leicht fallend), aber kein Grund zum Abschalten.**

# Runde 334 (Zyklus 27): EQUITY-CURVE-TRADING und REGIME-GROESSE fuer den Plan
- Kapitalkurven-Filter (10/20/50 Tage) senkt die Sharpe von 2,74 auf 1,80-2,63; Pausen nach 2-4 Verlusttagen 1,49-2,03 -> schaedlich (der Plan erholt sich schnell, Pausen verpassen die Erholung).
- ATR-Regime-Groesse, Wochentag weglassen, nach Gewinn/Verlust kleiner: Sharpe 2,08-2,85, kein klares Muster; Lucid-Mediane springen zufaellig (ohne Mo 6.025 $, ohne Mi 462 $) -> Rauschen.
  → **Lektion 71: Den Plan NICHT nach seiner eigenen Kapitalkurve oder nach Verlustserien an-/abschalten. Einziger robuster Groessen-Hebel bleibt: Funded kleiner (r325b).**

# Runde 335: r301 (BTC-Indikator-Bibliothek, 21 Regeln x 5 Filter x 1h/4h/1D) NEU auf echten 24/7-Daten
- L/S Vantage: 18 % bestanden vs. Muenze 3 % / gegen 2 %, Auswahl 1,19 (90 % > 1); nur Tageskerzen (34 %) und 4h (20 %), 1h 0 %. Beste: Vortex/Keltner/Ichimoku 1D + Chop<50.
- Long Binance: 14 % vs. Muenze 7 %; Filter SMA200-Richtung 41 %. Viele Regeln + SMA200 ~1,3-1,5 / 1,1-1,3 / (2026 wenige Trades).
  → Das Grundergebnis "BTC belohnt nur langsame Tages-Trendfolge" HAELT auf korrekten Daten; die Hoehe der r301-Gewinne nicht. Empfehlung bleibt: Long-only Tagestrend
    mit Filter (Ichimoku + Chop<50 oder ueber SMA200), Binance Spot, 1x.

# Runde 336: Mehrere Lucid-Konten (wie r288) mit Funded VOLL vs. Funded KLEIN (L1 P1, Rest gleich), 12-Monats-Fenster
| Konten | Funded | Auszahlungen/Jahr | Monate mit Auszahlung | laengste Luecke | Netto/Jahr Median | schlechteste 10 % |
|---|---|---|---|---|---|---|
| 1 | voll | 5 | 4 | 24,6 Wo | 4.868 $ | 1.642 $ |
| 1 | klein | 5 | 5 | 22,2 Wo | 5.393 $ | 2.569 $ |
| 3 | voll | 13 | 4 | 22,3 Wo | 14.599 $ | 3.892 $ |
| 3 | klein | 15 | 5 | 19,4 Wo | 14.380 $ | 6.752 $ |
| 5 | voll | 20 | 5 | 21,6 Wo | 23.041 $ | 5.451 $ |
| 5 | klein | 23 | 6 | 19,0 Wo | 21.043 $ | 9.178 $ |
  → Im Median ~gleich viel Geld, aber schlechte Jahre deutlich besser (+56-74 %), mehr Monate mit Auszahlung, kuerzere Luecken. Bestaetigt Lektion 65.

# Runde 337 (Zyklus 28): ZEITPUNKT DES TAGESEXTREMS ("Tief/Hoch steht schon" nach 15/30/60 Min, Pruefung +60/+90/+150, mit VWAP/Abstand)
- MNQ allein 9,4 % vs. Muenze 10,9 %; mit Tagestrend 17,7 % vs. 8,3 %, aber Auswahl 0,96 vs. 1,00. BTC 3,6 % vs. 4,5 %. -> nichts Neues (nur Tagestrend).

# Runde 338 (Zyklus 29): beste EVAL-Aufstellung bei Funded = L1 P1 C1 B1 W1 N1 I1
- Eval voll (L2 P2 ...): Eval 8,1 Wochen, 1,70 Versuche, erstes Geld nach 13,0 Wochen, Netto Median 3.021 $.
- Kleinere Evals (L1 P1 ...): Netto Median 2.779-3.944 $, aber erstes Geld erst nach 16-23 Wochen; Jahres-Mediane springen (Rauschen). Groessere Evals (P3/L3, C2 B2): 2,05-2,28 Versuche, kein Vorteil.
  → **Empfehlung bleibt: Eval mit vollem Plan (schnellstes Geld), Funded L1 P1.**

# Runde 339 (Zyklus 30): PIVOT-PUNKTE (klassisch, Woodie, Fibonacci, DeMark; Tag/Woche/Monat; Eroeffnungsseite, R1/S1, R2/S2, P-Test)
- MNQ allein 3,3 % vs. Muenze 6,5 % (UNTER Zufall); BTC 2,8 % vs. 3,1 %. → **Lektion 72: Pivot-Punkte sind auf MNQ und BTC keine Unterstuetzungen/Widerstaende.**

# Runde 340 (Zyklus 31): DIVERGENZEN (RSI14, MACD-Histogramm, Stochastik; regulaer/versteckt; MNQ 5/15m, BTC 15/60m)
- MNQ allein 8,3 % (Zufallsregel-Messlatte 6,5 %); BTC 0,6 %. Bestes: regulaere Divergenz GEGEN handeln (= Trend laeuft weiter), Stoch 5m 1,48/1,01/1,13, Pruefen ~1,0 -> schwach.
  → **Lektion 73: Wie bei SMT (r308) und Gann-Wende (r315): klassische Umkehrsignale verlieren auf MNQ eher, die Gegenrichtung (Fortsetzung) gewinnt leicht - aber zu schwach fuer einen Baustein.**

# Runde 341: ALTE + NEUE BAUSTEINE, ALLE 1.024 KOMBINATIONEN (L2 P2 C B W N3 I + F, NFP, BR; Konto exakt wie Plan; Auswahl nur 2021-25)
- Jeder alte Baustein verbessert die Sharpe 2021-25 in 86-100 % der Kombinationen (W neutral 51 %, aber 2026 +0,39) -> der Plan ist gut gebaut, nichts streichen.
- Neue Bausteine verbessern Sharpe 2021-25 in 100 % der Kombinationen (F +0,24, NFP +0,25, BR +0,16), 2026: F +0,21, BR +0,13, NFP -0,06.
- **Auswahl-Test: Top-20 Kombinationen nach Sharpe 2021-25 -> Sharpe 2026 Median 3,33 vs. Plan heute 3,45 -> AUSSERHALB DER STICHPROBE KEIN GEWINN durch Erweitern.**
- F erhoeht max. Rueckgang (-783 $ im Mittel) und den schlechtesten Tag (-816 -> -2.050 $) -> im Lucid-Modell schlechter (25 %-Quantil 518 $ statt 1.490 $).
- Lucid (Eval = Aufstellung, Funded L1 P1): Plan 92 % / 3,47 Ausz. / Median 3.021 / Mittel 3.750 / 25 % 1.490 $; Plan + NFP 95 % / 4,14 / 4.698 / 4.776 / 3.068 $;
  Plan + NFP + BR 90 % / 3,57 / 4.158 / 4.193 / 1.181 $; Plan + F + NFP + BR 87 % / 3,35 / 4.646 / 4.050 / 518 $.
  → **Lektion 74: Den Plan NICHT erweitern, solange 2026 keinen Vorteil zeigt. F fuer Lucid ungeeignet (grosse Verlusttage). NFP waere die einzige sinnvolle Ergaenzung
    (wenige, kleine Trades) - erst Papier-Bestaetigung.**

### Runde 342 (Nutzerwunsch): kleine Gewinne mitnehmen, dafuer mehr Trades
- Jeder Plan-Trade minutengenau nachgespielt (Kontrolle: ohne Ziel exakt 0,00 $ Abweichung), Ziel 4-50 Pkt bzw. 5-30 % der Tagesspanne, mit/ohne Wiedereinstieg in Signalrichtung.
- Kleine Ziele heben die Trefferquote (26 % -> 70-90 %), zerstoeren aber den Gewinn: Ziel 4/8/12/20 Pkt allein = Verlust (PF 0,16-0,84), Eval nie bestanden.
  Grund: Verlierer bleiben voll (Stop), Gewinner werden gekappt, und je Runde ~1,7 Pkt Kosten.
- Bester Fall Ziel 30 % Tagesspanne + Wiedereinstieg: Sharpe 2,42 / 3,30, Summe 122 k $ - knapp UNTER dem Plan (2,61 / 3,45, 132 k $), Auszahlungen je Monat gleich (0,88 vs 0,87).
- Achtung: Tages-Tal = Summe der MAE ist bei vielen Wiedereinstiegen zu pessimistisch -> Lucid-Zahlen dieser Varianten zu schlecht; Sharpe/Summe zeigen aber ebenfalls keinen Vorteil.
  → **Lektion 75: Die grossen Gewinner tragen den Plan (26 % Treffer, PF 1,6-2,5). Gewinne kappen + oefter handeln bringt nichts; Ausstiege so lassen.**

### Runde 343/344 (Nutzerwunsch): Scalping-Forschung
- r343: 22 Scalping-Signale (1m) x 3 HTF-Filter x 2 Zeitfenster x 16 Ziel/Stop = 1.999 Regeln: KEINE besteht (bester PF 0,93), Muenze gleich schlecht.
- r344a: 1m-Kerzen sind fuer kleine Klammern ZU STRENG (Stop vor Ziel in derselben Minute; Minutenspanne 2025/26 15-55 Pkt). Auf echten Ticks (277 Tage):
  1m -4,4 Pkt/Trade vs Tick -1,7 Pkt/Trade - aber auch auf Ticks ALLES negativ; brutto ~0 (= kein Vorteil), Kosten ~1,7 Pkt je Runde fressen alles. Muenze gleich gut.
- r344b: Scalping je Tagesart (Luecke, Nacht-Spanne, Vortag, ATR, Trend, Wochentag, Verfall, News) umschalten: nicht besser als Muenze. 21.09.2026 (Montag nach Verfall, grosse Luecke):
  kein besonderer Scalping-Tag (45 % der Regeln positiv); nur ORB-Mitlaufen +500 $, die gleichen Regeln verlieren uebers Jahr 10-45 k$.
- r344c: Plan-Bausteine an "schlechten" Tagesarten aussetzen (in Lernen UND Pruefen negativ): 10 von 12 Feldern im Test 2026 POSITIV -> Sharpe 2026 3,45 -> 2,27 (Zufall 2,55).
  → **Lektion 76: Scalping auf Kerzen-Signalen hat bei MNQ-Kosten keine Kante. Tagesart-Umschalten ist Kurvenanpassung. Sonderfaelle wie "der 21.09." sind Rueckschau.**
### Runde 345 (Nutzerwunsch): Risiko pro Trade statt fester Kontrakte
- Kontrakte = Risiko $ / (Stop-Abstand x 2 $): Sharpe 21-25 schlechter (2,0-2,6 statt 2,61), 2026 nur bei 60-100 $ besser (3,7 vs 3,45) - bei weniger Gewinn.
  Grund: C/B haben weite Stops (~86 Pkt) und sind die besten Bausteine -> risikobasiert werden sie verkleinert.
- Lucid: keine Kombination schlaegt "Eval wie heute / Funded L1 P1" robust (92 %, Median 3.021 $, 25 % 1.490 $); 300/100 hat hoeheren Median (4.022) aber 25 % nur 233 $.
  → **Lektion 77: Feste Kontrakte je Baustein beibehalten; risikobasierte Groesse bringt hier nichts.**
### Runde 346/346b (Nutzer-Setup): Absorptions-Scalp NQ, NY Kill Zone, echte Ticks mit Aggressor-Seite (09/2025-09/2026)
- Woertlich (Limit 1 Tick ueber POC, Stop 3 Ticks unter POC, 1:3): PF 0,2-0,7, Treffer ~18 % - Stop zu eng fuer NQ.
- E2 (Stop-Kauf 1 Tick ueber Hoch der Bestaetigung, Stop 3 Ticks unter Tief der Signal-Kerze), 2-Min, Docht-Delta 5 %, POC unter Koerper, Kill Zone, 1:3:
  165 Trades, 0,6 je Tag, 43 % Treffer, PF 1,66 (Lernen 1,51 / Test 2,08), ~190 $/Tag mit 1 NQ, ~18 $/Tag mit 1 MNQ.
- Nicht robust: 1 Min 1,05 | 1,5 Min 0,73 | 2,5 Min 0,87 | 3 Min 0,97. Orderflow-Bedingungen helfen etwas (ohne alle: PF ~1,1).
  → **Lektion 78: Footprint-Absorption ist der erste Scalping-Ansatz ueber der Muenze, aber nur auf 2-Min-Kerzen und 1 Jahr -> Paper-Test, mehr Tick-Historie noetig.**
### Runde 346c: Absorption auf Tick-Kerzen (250t-3000t)
- Woertlich (E1) auf allen Tick-Kerzen PF ~0,4. E2/E3: 250t-1000t negativ (PF 0,9-0,99), 1500t/3000t ~1,04-1,08, Auswahl-Test Top 20 -> PF Test 1,08.
  Kaum besser als Zufalls-Kerzen (Anteil Lernen+Test>1: 6 % vs 4 %). Die 2-Min-Kerze aus r346 bleibt die Ausnahme.
### Runde 347/347b: "Ziel 20 + Wiedereinstieg" mit weniger Risiko
- Enger Stop (8-25 Pkt) fuer Wiedereinstiege oder alle Trades, begrenzte Wiedereinstiege (1-5): alle schlechter, meist negativ.
  Grund: der Gewinn steckt im LETZTEN Wiedereinstieg, der den grossen Original-Lauf mitnimmt; enger Stop / Limit nimmt genau den weg.
- Tagesgrenze -400/-600/-1000 $: wirkungslos (schlechte Tage = ein grosser Verlust). Wiedereinstiege nur 1 Kontrakt: schlechtester Tag -858 statt -1.237 $, 40 statt 60 $/Tag.
  → **Lektion 79: Risiko kleiner machen geht hier nur ueber kleinere Groesse. Der Original-Plan (108 $/Tag, Sharpe 2,6/3,45) bleibt besser als jede Ziel-20-Variante.**
### Runde 348: Teilgewinne (MNQ, 1-4 Kontrakte, Stufen 1R..5R, mit/ohne Einstand) auf 500t und 2-Min
- 500t: ALLES negativ, -33 bis -49 $ je Tag und Kontrakt (PF 0,7-0,88). Kleine Kerzen -> kleines Risiko (wenige Pkt) -> 1,24 Pkt MNQ-Kosten je Kontrakt fressen alles. Teilgewinne aendern daran nichts.
- 2-Min: je Kontrakt 11-18 $/Tag, Teilgewinne NICHT besser als 1 MNQ mit 1:3 (17,8 $). Einstand nach 1. Ziel: Treffer 43 % -> 61 %, aber PF Test 2,0 -> 1,7.
  → **Lektion 80: Teilgewinne/Einstand machen die Kurve ruhiger, nicht profitabler. Auf 500t-MNQ ist das Absorptions-Setup nach Kosten negativ.**
### Runde 349b: alle 22 Scalping-Indikatoren x Filter x Klammern TICK-GENAU auf ALLEN Handelszeiten (Asien, London, NY-Vormittag, NY-Nachmittag; 01-09/2026, MNQ)
- Je Sitzung ganze Zeit: Median -1,6 bis -1,8 Pkt je Trade, nur 1-2 % der Regeln positiv. Lernen+Test > 1,1: Regeln 0,1-0,8 % vs Muenze 0,3-1,0 % -> Zufall.
- Auswahl-Test Top 12 je Sitzung: PF Test 0,64-1,17 (Muenze derselben Felder 0,69-1,03).
  → **Lektion 81: Auch in Asien/London/Nachmittag hat kein Kerzen-Indikator-Scalp eine Kante nach MNQ-Kosten.**
### Runde 350: Daytrading-Raster ueber ALLE Zeiten (jede halbe Stunde 18:00-15:30 NY bzw. jede Stunde UTC), 9 Familien x mit/gegen, alle Filter/Regime/Ausstiege, 5 Jahre
- MNQ: bestanden 7,1 % vs Muenze 8,0 % -> keine Kante; einzig "immer Long" (Index-Drift) und VWAP-Abstand ueber Muenze. Auswahl-Test Top 30: PF 2026 0,63 (Muenze 1,22).
- MGC: 4,8 % vs 4,2 %; NY-Tageszeit (09:00-13:30) etwas ueber Muenze, Nacht darunter.
- BTC: 3,9 % vs 3,7 %, ABER Auswahl-Test Top 30 PF 2026 1,47 (77 % > 1) vs Muenze 0,92: Cluster "US-Sitzung 14-17 UTC, Kurs > 0,3 ATR vom Tages-VWAP -> MIT,
  nur mit Tagestrend (SMA200 / Vortag), bis Tagesende oder 3 Tage" - mehrere Nachbar-Stunden/Filter gleich -> Kandidat (0,07-0,1 Trades/Tag, wenige Trades).
  → **Lektion 82: Uhrzeit allein ist keine Kante. Einziger neuer Kandidat: BTC-Momentum weg vom VWAP in der US-Sitzung mit Tagestrend - nur Beobachtung.**
### Runde 351/351b: Absorption durch die Lucid-50K-Regeln (09/2025-09/2026, MNQ), allein und mit dem Plan
- Plan allein (gleicher Zeitraum): 1. Auszahlung 68 %, Netto-Median 2.684 $ (kurzer Zeitraum -> niedriger als 5-Jahres-Wert 92 %).
- Plan + Absorption 2-Min 1 MNQ: 76 % / 4.277 $; 2 MNQ: 77 % / 7.153 $ (25 %: 1.288 $). 3-4 MNQ: Konten platzen (23-30 %).
- Alle anderen Charts verschlechtern den Plan: 500t 1 MNQ 62 % / 533 $; Tick 250-3000 meist schlechter; Range 4/8/16 und Renko 4/8 = 50-320 Trades/Tag,
  -34 bis -1.146 $/Tag je MNQ, Eval nie bestanden. Einzig Tick 1500 1 MNQ (80 % / 3.028 $) knapp besser - Nachbarn nicht.
  → **Lektion 83: Fuer Lucid nur Absorption 2-Min mit 1-2 MNQ als Zusatz denkbar (Papier zuerst). 500t/Range/Renko-Scalping nach MNQ-Kosten schaedlich.**
### Runde 348c: Nutzer-Teilgewinne (2 Lots: Haelfte 1,5R + Ziel 3R; Ziel 3R + Runner) - Absorption, MNQ-Ticks 09/2025-09/2026
- 2-Min: 2 Lots am Ziel 3R = 35,6 $/Tag (max. Rueckgang -2.195). Haelfte 1,5R + 3R: 35,2 $/Tag, Rueckgang -1.195 (fast halbiert), Treffer 43->53 %.
  Ziel 3R + Runner offen mit Stop auf +1R: 40,7 $/Tag (+14 %), Rueckgang -1.721. Nachziehen 1R bringt nichts.
- 1-Min und 500t: alle Varianten ~0 bzw. negativ (500t -57 bis -80 $/Tag mit 2 Lots).
  → **Lektion 84: Bei einem positiven Setup glaetten Teilgewinne die Kurve (Haelfte+Ziel) bzw. Runner mit Stop +1R holt etwas mehr. Aus einem negativen Setup machen sie nichts.**
### Runde 349 (Teil: Asien, London, NY-Nachmittag): Absorption kreuz und quer auf allen Handelszeiten (MNQ-Ticks 01-09/2026)
- Volles Setup besteht seltener als "jede Kerze" (Basis): Asien 2,3 vs 7,0 %, London 3,0 vs 9,4 %, NY-Nachmittag 0,7 vs 5,0 %. Median PF Test 0,74-0,80.
- Auswahl-Test: Top 15 London PF Test 1,55, aber Basis-Auswahl 2,10 (= Long-Drift nachts 2026, keine Orderflow-Kante). Range/Renko 4-8 stark negativ.
- Bedingungen: nur Bestaetigung (+0,03 PF) und POC (+0,02) minimal hilfreich; Delta-Divergenz/Farbe/Docht-Delta wirkungslos.
  → **Lektion 85: Ausserhalb NY-Vormittag (2-Min) hat das Absorptions-Setup keine Kante - in keiner Sitzung, keinem Chart.**
### Standard-Kennzahlen (Nutzerwunsch, ab Runde 354): nacht/metriken.py
- Zeitraum, Trades, Trades/Tag, Winrate, Profitfaktor, Schnitt/Trade, PnL/Tag, max. Gewinn-/Verlustserie (Trades), bester/schlechtester Tag,
  max. Plus-Tage-Serie, max. Einkommen in einer Plus-Tage-Serie, max. Minus-Tage-Serie, max. Rueckgang. Bei Summen-Kreuztests Serien nur fuer die besten nachrechnen.
### Runde 353: 19 Indikator-Scalps direkt auf Tick 500/1000/2000, Range 8/16, Renko 8/16, alle Sitzungen (MNQ-Ticks 01-09/2026)
- Bestanden 0,4 % = Muenze 0,4 %; Median -1,75 Pkt/Trade; je Sitzung/Chart Median -10 bis -186 $/Tag je MNQ, fast nichts positiv.
  → **Lektion 86: Auch auf Tick-/Range-/Renko-Charts keine Indikator-Scalp-Kante - die Kosten bei vielen kleinen Trades entscheiden.**
### Runde 356: Key-Level-Filter (VAH/VAL/POC Vortag, PDH/PDL, pwVAH/pwVAL/pwPOC, Sitzungs-/Wochen-VWAP) auf den Plan (5 Jahre)
- Plan-Trades an einem Level (<=4 Pkt, 15 % der Trades): PF 1,67 vs. ohne Level 1,65 -> kein Unterschied; PnL/Tag faellt auf 19 $ (von 101 $ ohne Netting).
- Einzelne Level (POC, PDH, Sitzungs-VWAP) PF > 2, aber nur 1-4 % der Trades; VAH/VAL schlechter (PF 0,85-1,06). W an Leveln deutlich schlechter.
  → **Lektion 87: Key-Level als Pflicht-Filter verbessert den Plan nicht; er kostet 85 % der Trades.**
### Runde 352: 34 TradingView-Indikatoren (5m/15m) x HTF-Zustaende (60m/240m/1D) in 11 Zeitfenstern rund um die Uhr, MNQ 5 Jahre
- Bestanden je Fenster 0,9-4,4 % vs Muenze 1,3-5,3 % -> insgesamt keine Kante; Auswahl-Test gemischt (00-02: 1,69, 11:30-13:30: 2,59, aber 09:30-11:30: 0,88).
- Einziges stabiles Buendel: 18-20 Uhr NY (Globex-Start), Supertrend 10/3 (5m) Wechsel bzw. Squeeze-Ausloesung (15m) GEGEN den Tagestrend-Zustand, 2 h halten:
  PF 1,6-2,2 / 1,8-2,4 / 1,1-1,5 ueber viele verschiedene Tagesfilter (Laguerre, Force, SSL, TSI, ZLEMA, VWMA ...), ~45 Trades/Jahr -> Kandidat, nur Beobachtung.
  → **Lektion 88: TV-Indikatoren sind zu keiner Uhrzeit allgemein besser als Muenze. Kandidat: Gegentrend-Supertrend zum Globex-Start (18-20 NY).**
### Runde 355: Key-Level-Filter auf Absorption + 19 Indikator-Scalps, 9 Charts, alle Sitzungen (MNQ-Ticks 01-09/2026)
- Median PF ohne/mit Level-Filter praktisch gleich (Absorption voll 0,82 -> 0,85 bei <=4 Pkt; Indikatoren 0,77 -> 0,76 = Muenze 0,76).
  Verluste je Tag kleiner nur weil viel weniger Trades (7,5 -> 1,2/Tag). Kein Level-Typ hebt den PF ueber 1 (alle Mediane 0,58-0,85).
- Auswahl-Test Top 12 mit Level-Filter je Sitzung ~ Muenze-Niveau.
  → **Lektion 89: Key-Level machen Scalps nicht profitabel - weder Absorption noch Indikatoren, in keiner Sitzung.**
- Runde 346d (NY-Vormittag Kreuztest volles Jahr) auf Wunsch des Nutzers abgebrochen (3x Speicherabbruch).
### Runde 357: Renko-Marktstruktur (Nutzer): BOS + HH/HL, Ruecksetzer, erste gruene/rote Kerze rein, Stop hinter letzter Gegenkerze, Trail 1 Stein je Kerze (MNQ-Ticks)
- Erster Lauf hatte einen Fehler (keine Shorts, Filter wirkungslos) -> Logik neu geschrieben (Steine erst bauen, dann Strategie je Stein, Stop tick-genau), am Einzeltag geprueft.
- Ergebnis alle Sitzungen, Steine 4-32 Ticks: PF 0,18-0,80, Winrate 19-31 %, z. B. NY-Vormittag 32 Ticks: 27 Trades/Tag, PF 0,77, -105 $/Tag je MNQ; 16 Ticks: 110 Trades/Tag, PF 0,61.
- Strukturfilter wirkungslos (streng = nur BOS = ohne Struktur). Gegen die Struktur PF bis 1,12 (London 24-32 Ticks), Test 0,94-1,09 -> Zufall.
  → **Lektion 90: Renko-Trendfolge mit Ruecksetzer-Einstieg ist bei MNQ nach Kosten klar negativ; Renko-Steine sind im Rauschen zu klein, die Struktur hilft nicht.**
### Runde 359/359b: Doppel-POC (2 Kerzen gleicher POC) + Key-Level, dann Doppel-POC-Absorption mit Delta-Divergenz, 500t, MNQ-Ticks, alle Sitzungen
- 359 Doppel-POC allein: Median PF 0,65-0,76 je Sitzung, nicht besser als Einzel-POC (0,72); Key-Level aendert nichts; Auswahl-Test Top 15 PF Test 0,71.
- 359b mit Delta-Divergenz / POC unter Koerper / Docht-Delta: Doppel-POC PF 0,58-0,67 (Einzel-POC 0,68-0,71) -> das "Doppel" macht es eher schlechter.
  Kern-Setup (Stufe C, E2, Stop hinter POC, 1:3): PF 0,57-0,65, 0,2-0,9 Trades/Tag. Auswahl-Test Top 15: PF Test 0,94.
  → **Lektion 91: Doppel-POC (auch mit Absorption + Delta-Divergenz + Key-Level) hat auf 500t-MNQ keine Kante.**
### Runde 360: Renko-6-Trendsystem des Nutzers (ATAS-Screenshot): BOS bis CHoCH, nach jedem roten Ruecksetzer erste gruene Kerze rein, Stop am Docht, raus bei roter Kerze
- Steinzahl geprueft gegen Screenshot (Asien 21:34-21:46, ~40 Pkt Spanne): Umkehr 1 -> 186-206 Steine, Umkehr 2 -> 103-112; Screenshot ~150 -> ATAS liegt dazwischen.
- Renko 6: NY-Vormittag 1.200 (Umkehr 2) bis 3.800 (Umkehr 1) Trades/Tag, Winrate 13-22 %, PF 0,14-0,29, schon VOR Kosten ~0 (brutto -0,7 Pkt/Trade inkl. Schlupf).
  Alle Sitzungen gleich; 4-12 Ticks PF 0,06-0,46; Trendfilter BOS/CHoCH aendert nichts (= ohne Filter); Stop nachziehen schlechter.
  → **Lektion 92: Renko-Trendfolge mit Einstieg je Ruecksetzer auf kleinen Steinen = Hunderte Trades/Tag im Rauschen; nach MNQ-Kosten nicht handelbar.**
### Runde 361: Renko-6-System mit Richtungsfiltern (EMA21 1m, EMA50 5m, Sitzungs-VWAP, kum. Delta, Delta 5 Min, 60m-Trend, Kombinationen), Trade-Zahl hoch halten
- Kein Filter aendert den Brutto-Ertrag je Trade: alle -0,15 bis -0,41 Pkt VOR Kosten (Kostenschwelle 1,74 Pkt). PF ohne Kosten 0,73-0,91, nach Kosten 0,14-0,51.
- Filter halbieren nur die Trade-Zahl (und damit den Verlust), Winrate bleibt 13/20/29 % (Renko 6 U1 / 6 U2 / 12 U2). Bester: 60m-Trend im NY-Nachmittag, brutto -0,15 Pkt.
  → **Lektion 93: Bei Hunderten Trades/Tag muss jeder Trade brutto > 1,74 Pkt bringen - kein Trendfilter schafft auch nur > 0. Hohe Frequenz auf MNQ ist mit diesen Kosten nicht machbar.**
### Runden 362/363/363b: Renko breit optimiert (5.119 Varianten) + Denkfehler-Suche
- 362: nur 0,5 % netto PF > 1, Brutto im Median negativ fuer alle Steingroessen (6: -0,22 ... 64: -1,18 Pkt), alle Ein-/Ausstiege/Filter.
- 363 Korrektur der Darstellung: Winrate 20 % war NACH Kosten. VOR Kosten 25-31 % (Umkehr 1 / 2). Gewinner 2,7-4,3 Pkt, Verlierer 1,2-2,2 Pkt (Renko 6).
  Struktur ueber grosse Swings (Zickzack 3-12 Steine) statt jeden Farbwechsel aendert nichts.
- 363b Obergrenze mit IDEALEN Fuellungen genau auf dem Steinpreis: Brutto ~0 (PF ohne Kosten 0,95-1,19) -> System ist vor Kosten ein Nullsummenspiel; reale Tick-Fuellung kostet ~0,25-0,3 Pkt.
  → **Lektion 94: Renko-Charts verstecken Rauschen und Fuellungsrutsch; im Chart sieht man die Trends, nicht die vielen 1-Stein-Verluste. Abgleich nur mit echtem Trade-Journal moeglich.**
### Runde 364: ECHTE LUCID-GEBUEHREN (support.lucidtrading.com): MNQ 0,50 $ je Seite = 1,00 $ Runde (bisher angenommen 2,48 $), MGC 0,80, NQ/ES 1,75 je Seite
- Plan heute 107,8 -> 112,9 $/Tag (PF 1,64 -> 1,69), Funded L1 P1 72,6 -> 75,8, Plan+NFP 116,8 -> 121,8, Ziel 20 + Wiedereinstieg 60,0 -> 83,2 $/Tag (PF 1,15 -> 1,21).
- Renko 6 bleibt negativ: PF bei 1,0 Pkt Kosten 0,26-0,46 (reale Fuellung), selbst ideal + ohne Schlupf 0,58-0,80.
  → **Lektion 95: Kosten immer gegen die echte Gebuehrenliste pruefen. Ab jetzt MNQ-Standard: 1,00 $ Gebuehr + 1 Tick Schlupf je Seite (= 1,0 Pkt je Runde).**
### Runde 365/365b: Visuelle Kontrolle Renko-Trenderkennung + "im Trend drinbleiben"
- Bilder (nacht/bilder/r365_*): Zickzack-Struktur (>= 5 Steine) erkennt die grossen Trends sauber; Farbwechsel-Struktur wechselt 10-19x je Vormittag.
- Eigentliches Leck: raus bei jeder roten Kerze + Wiedereinstieg bei gruener kostet je Ruecksetzer ~2 Steine raus + 2 Steine rein (Umkehr 2) plus Kosten.
- 365b drinbleiben (Stop unter Swing-Tief nachgezogen / nur CHoCH): PF 0,51 -> ~0,8, Trades 575 -> ~30/Tag, Brutto je Trade trotzdem -0,4 bis -0,6 Pkt; nur 1,8 % der Varianten PF > 1, beste ~1,0 (London, Renko 12-16).
  → **Lektion 96: Trenderkennung war nicht der Fehler. MNQ ist auf diesen Skalen innerhalb des Tages eher rueckkehrend als trendfolgend - Renko-Trendfolge hat brutto keine Kante.**

### Runde 366 – Maschinen-Pruefung mit Zufallstrades + Renko Mean Reversion
- Zufallstrades Ziel 4 / Stop 4 Ticks, Markteinstieg 1 Tick Schlupf: Winrate 37,4 % gemessen, theoretisch 3/8 = 37,5 % (Ziel effektiv 5 Ticks, Stop 3 Ticks weg). 4/12: 68,3 % vs. theoretisch 11/16 = 68,75 %. Maschine rechnet exakt richtig.
- Brutto je Zufallstrade -0,34 bis -0,57 Pkt allein durch Spread/Schlupf; + 0,5 Pkt Lucid-Gebuehr = ~1 Pkt Huerde je Trade.
- Ziel bei Beruehrung statt 1 Tick durch: +2 bis +4 Prozentpunkte Winrate, aendert das Gesamtbild nicht.
- Mean Reversion auf Renko (960 Varianten): nur 5,8 % PF > 1, Renko 6 Median PF 0,44-0,50, 48er 0,94-0,96. Beste mit >= 55 % Winrate und >= 10 Trades/Tag: Test-PF Median 0,94. Einziger knapper Kandidat London Renko 24, nach 3 Steinen gegen, Ziel 2 / Stop 4 Steine: 64 Trades/Tag, 68,6 % Winrate, PF 1,02/1,04, +24 $/Tag, Rueckgang -5.319 $ -> nicht handelbar.
  → **Lektion 97: Kein Rechenfehler in der Maschine. Hohe Winrate ist billig (kleines Ziel, grosser Stop), Gewinn nicht: jeder Trade kostet ~1 Pkt (Spread + Schlupf + Gebuehr). Sehr viele Trades brauchen eine Brutto-Kante > 1 Pkt je Trade, die es auf MNQ-Tick-Skalen nicht gibt.**

### Runde 367 – Renko-Trend mit LIMIT-Einstieg im Ruecksetzer
- 3.024 Varianten, alle Sitzungen, Lucid-Kosten, Limit 'durch' (1 Tick durch): erstmals 36 % Varianten brutto > 0 (Markteinstieg vorher ~0 %). Limit spart den Spread.
- Renko 6 bleibt tot (Median PF 0,56), 24/48/adaptiv q1-q2 um PF 1,0.
- Kandidaten >= 55 % Winrate, >= 10 Trades/Tag, Lernen UND Test > 1: Asien Renko 24, Swing 5, Ziel 4 Steine, Stop unter Swing: 10 Trades/Tag, 65,7 %, PF 1,10 (1,06/1,18), +28,5 $/Tag je MNQ, Rueckgang -1.588. London Renko 24 Ziel 4: 18,5 Trades/Tag, 60,6 %, PF 1,05.
  → **Lektion 98: Einstieg per Limit statt Markt dreht Renko-Trend von klar negativ auf knapp positiv. Kante duenn (PF 1,05-1,10), Robustheit (Nachbar-Steine, Monate, Lucid) noch pruefen.**

### Runde 368 – Instagram-Reel "VWAP-Durchbruch + EMA-Ausstieg" (Roboquant) auf MNQ
- Video: MES 3m, 395 Trades in 3,7 Jahren (0,3/Tag), 56,5 % Winrate, PF 1,69 – ausgewaehlt aus 2.520 Parametersaetzen ohne Testzeitraum; Risiko verdreifacht fuer 74 % "Bestehensquote".
- Nachbau MNQ 1m (277 Tage), Video-Einstellung 3m: 1,3 Trades/Tag, 38 % Winrate, PF 0,99, -0,7 $/Tag. 5m: PF 1,11, Test-PF 0,70.
- Top 15 nach Lernen -> Test-PF Median 0,51: klassische Ueberoptimierung.
  → **Lektion 99: Bestwert aus tausenden Parametersaetzen ohne Testzeitraum ist kein Beweis. Risiko hochdrehen aendert die Kante nicht, nur die Ruingefahr.**

### Runde 369 / 369b – Robustheit Renko-Limit-Ruecksetzer + Nacht-Paket
- 2.400 Varianten; robust = PF > 1 auf ALLEN Steinen 20/24/28/32. Alle robusten Regeln: Stop unter Swing, Swing 5-6, Asien/London. NY bleibt ohne robuste Regel (nur adaptive Steine q1.25-1.5 auffaellig).
- Asien Renko 24 Sw5 L3 Z4: 9,6 Trades/Tag, 64 %, PF 1,15 (Stress 2 Ticks: 1,12), +37 $/Tag je MNQ; Jan-Maerz negativ, ab April stark.
- London Renko 24 Sw6 L3 Z6: 11,6 Trades/Tag, 56 %, PF 1,09, +38 $/Tag; 7/9 Monate plus.
- Nacht-Paket Asien+London: 21 Trades/Tag, 60 %, PF 1,11, +76 $/Tag je MNQ, Rueckgang -1.304, 7/9 Monate plus. Lucid 1 MNQ: Eval 91 %, 1. Auszahlung 85 % nach Median 49 Handelstagen, Netto Median +1.707 $.
  → **Lektion 100: Zwei schwach-positive, wenig korrelierte Sitzungen zusammen glaetten die Kurve (Rueckgang kleiner als jede allein). Vorbehalt: nur 152 Tage, aus vielen Varianten gewaehlt, Limit-Fuellung entscheidend.**

### Runde 370 / 370e / 370f – Fehlerpruefung, ehrliche Auswahl, Filter, Psychologie
- FEHLER gefunden: Asien-Dateien kreuzen 0 Uhr UTC; an Rolltagen (03-18, 06-16, 09-16) Kontraktwechsel um 20:00 NY -> Sprung 211-316 Pkt. Wirkung r369-Gewinner: 06-16 -328 $ statt -2 $. Korrigiert (Rueckwaerts-Anpassung bei Sprung > 100 Pkt).
- Unabhaengige Tick-Pruefung von 600 Trades (Einstieg durchgehandelt, Ziel nicht uebersehen, Stop-Fuellung, Ueberlappung, PnL): 0 Fehler.
- Ehrliche Auswahl NUR im Lernzeitraum (Jan-Jun): 0 Regeln streng robust. r369 war geschoent, weil der starke Zeitraum Apr-Sep mit in die Auswahl floss. Test (Jun-Sep) ist fuer fast alles besser (PF_T > 1: 43 % vs PF_L 27 %) -> Marktphase.
- Kontrolle gegen den Trend: London mit Trend 1,06 / gegen 0,84 (echter Trendeffekt); Asien 1,06 / 1,03 (Vorteil kommt v. a. aus Limit + kleinem Ziel in ruhiger Sitzung).
- Psychologie-Tabelle: nur "ruhiger Ruecksetzer" (wenig Steine je 5 min) in Lernen UND Test besser (PF 1,21|1,31 vs hektisch 0,90|0,94); Panik-Volumen schlecht. Delta/Absorption, VWAP, "erster Ruecksetzer" NICHT stabil.
- Nacht v2 (nur Lern-Entscheidungen): Asien R24 Sw5 1 Tick Z3 + London R24 Sw5 Retr 0,382 Z4 + ruhig (Tempo <= Lern-60%-Quantil): ~18 Trades/Tag, 63 %, PF Lernen 1,08 -> Test 1,23, +54 $/Tag je MNQ, Lucid 1 MNQ: Eval 87 %, 1. Auszahlung 83 %, Netto Median +3.668 $.
  → **Lektion 101: Erst ehrlich trennen (Auswahl nur im Lernen), dann pruefen. Psychologie bestaetigt sich nur dort, wo sie in beiden Zeitraeumen gilt: Ruhe schlaegt Hektik.**

### Runde 371 – Mathematik + Psychologie kombiniert (Modelle nur im Lernen trainiert)
- 24 Merkmale je Trade (15 aus r370 + runde Zahlen, Stop-Jagd, Abstand Sitzungs-Extrem, Aufwand/Ergebnis, Kaufdruck 60 s, Tagesspanne).
- Neue Psychologie-Merkmale einzeln NICHT stabil (runde Zahlen, Stop-Jagd: in Asien sogar schlechter 1,01|0,90).
- Was ueberall traegt (logistische Gewichte, alle Gruppen gleiches Vorzeichen): grosse letzte Bewegung, hoher Renko-RSI, hohe Effizienz (+) = Ruecksetzer in STARKEM, sauberem Trend kaufen;
  Delta im Ruecksetzer (-) = kaufen, wenn die Gegenseite aggressiv verkauft (Limit nimmt ihre Panik auf).
- Asien + logistisches Modell (60 % behalten): Lernen PF 1,24 -> Test 1,30, 8,6 Trades/Tag, 78 % Winrate, +54 $/Tag; ohne Modell Test 1,18. Lernen ~ Test = nicht ueberangepasst.
- Nacht + Boosting (60 %): Test PF 1,14, 18,6 Trades/Tag, 70 %, +62 $/Tag. NY bleibt um PF 1,0 (auch mit Modell).
  → **Lektion 102: Einzelne Psychologie-Regeln sind schwach; die Kombination traegt dort, wo sie eine klare Geschichte erzaehlt: starker Trend + Panik der Gegenseite im Ruecksetzer + eigene Limit-Order.**

### Runde 372 / 372e – Renko-Erkenntnisse auf Tick- und Minuten-Charts
- 1.980 Varianten (Tick 250-3000, Minute 1-10, 4 Sitzungen), Zickzack in ATR, Limit im Ruecksetzer, Stop unter Swing, Ziel in ATR. Median PF ~1,0; T250 ueberall < 1.
- Nach Lern-Auswahl traegt nur London: Tick 1000 (Swing 2 ATR, 1 Tick unter Gegenkerze, Ziel 1,5 ATR): Lernen 1,07 -> Test 1,15, 11 Trades/Tag, 68 %, +52 $/Tag; Minute 3 (Retr 0,382, Ziel 2 ATR): 1,08 -> 1,27, 4/Tag.
- NY: keine Regel, die im Lernen UND Test traegt. Asien: Minutencharts zu wenige Trades, Renko 24 bleibt dort besser.
- Ruhe-Filter und Modell verbessern Tick-/Minutencharts NICHT verlaesslich (Median Test-PF 1,09 / 1,11 / 1,09) – Tick-Kerzen passen sich der Hektik schon selbst an.
  → **Lektion 103: Die Idee (Limit im Ruecksetzer eines klaren Trends) uebertraegt sich auf Tick-/Minutencharts nur in London; Renko bleibt fuer Asien die beste Darstellung.**

### Runde 373 – Nutzer-Idee "bis Trendende halten, Stop mit Luft nachziehen" + Renko-Bauweise vs ATAS
- ATAS-Bild MNQ 4REN (01.10.26 10:55-11:03): ~45 Kerzen/min; unser Renko 4 (klassisch, Umkehr 2) am 24.09. gleiches Fenster 62/min -> gleiche Bauweise (Umkehr 1 waere 65-120/min). ATAS erlaubt eigene Renko-Werte (Zeitrahmen -> Konfigurieren, Einheit Ticks) -> Renko 24 moeglich.
- Halten bis Trendende: Stop unter jedem neuen Swing-Tief oder 3/5/8/12 Steine hinter bestem Kurs (+ CHoCH). Winrate faellt auf ~28 %; Median PF schlechter als festes Ziel auf allen Renko-Groessen.
- Renko 4/6: alle Varianten deutlich negativ (PF 0,7-0,85, bis 170 Trades/Tag). Einzige Ausnahme: London Renko 24, Stop unter Swing: Lernen 1,09 -> Test 1,13, 6 Trades/Tag, 30 %, +31 $/Tag; Trail 12 Steine 1,06 -> 1,15.
  → **Lektion 104: Auf MNQ laufen Trends innerhalb des Tages selten weit genug, um Nachziehen zu bezahlen; festes Ziel schlaegt Trail – ausser London auf grossen Steinen.**

### Runde 374 / 375 – "Die eingezeichneten Wellen mitnehmen"
- Nutzer-Bild (01.10. NY): Wellen 35-50 Pkt in 2-3 min. Solche Wellen gibt es reichlich (NY-Vormittag ~45/Tag >= 35 Pkt).
- Zickzack mit Schwelle T (3-30 Pkt), alle Sitzungen: Wellenlaenge im Schnitt = 2,00 x T (Verhaeltnis 0,97-1,04) = Kennzeichen des Zufallswegs. Im Moment der Erkennung ist die Welle im Schnitt genau "halb vorbei"; nur 1/3 laeuft weit genug.
- Mitgehen ab Bestaetigung: Winrate 33 %, PF 0,72-0,83 in allen Sitzungen. Modell (13 Merkmale: Delta, Tempo, Volumen, Vorwelle, VWAP, EMA, Uhrzeit, Extrem-Abstand, Spanne, Kaufdruck, hoeheres Hoch) nur im Lernen: Test-PF hoechstens 0,99; Gewichte winzig und widerspruechlich.
  → **Lektion 105: Die Wellen sind nur im Nachhinein sichtbar. Beim Erkennen ist die Fortsetzung ein Muenzwurf; kein gemessenes Merkmal sagt sie voraus. Was traegt, ist das Gegenteil: im bestehenden Trend den Ruecksetzer per Limit kaufen.**

### Runde 376 / 376b – Pruefung nach Masters (Video neurotrader): In-Sample-Permutation + Walk-Forward + WF-Permutation
- Eigene Fehler im Vorgehen: kein Permutationstest; derselbe Testzeitraum (Jun-Sep) in r367-r375 immer wieder benutzt -> Auswahlverzerrung. Ruhe-Filter, Asien-Modell, Nacht v2 wurden nach Blick auf den Test gewaehlt -> deren Test-PF zu optimistisch.
- Familie Renko-Limit-Ruecksetzer (48 Varianten), Permutation = 1-Minuten-Bloecke der Tick-Aenderungen je Tag umordnen (Start/Ende/Schritte/Mikrostruktur bleiben, Lag-1 -0,149 vs -0,147).
- Asien: IS p 0,74, WF p 0,64 (Zufallsdaten sogar besser) -> DURCHGEFALLEN; Gewinn kam aus Mikrostruktur + Limit-Fuellung, nicht aus Trend.
- NY-Nachmittag p 0,48/0,49, NY-Vormittag p 0,76/0,19 -> DURCHGEFALLEN.
- LONDON: IS PF 1,14 vs Zufall Median 0,99 -> p 0,0075; WF (Apr-Sep, monatlich neu auf 3 Monaten) PF 1,10 vs Zufall 0,95 -> p 0,015 -> BESTANDEN.
  WF London 1 MNQ: 11,9 Trades/Tag, 70 %, +31 $/Tag, Rueckgang -1.542, Monate +1072/-664/-99/+2438/+157/+1060. Lucid 2 MNQ: Eval 85 %, 1. Auszahlung 77 % (Median 44 Tage), Netto Median +1.125 $.
  → **Lektion 106: Nur London hat einen echten Trend-Ruecksetzer-Vorteil. Jede neue Idee zuerst durch den In-Sample-Permutationstest, dann Walk-Forward, und Testdaten nie mehrfach verbrauchen.**

### Runde 377 – BTC (CME Micro Bitcoin MBT, echte Ticks 2025-01..2026-09) auf Renko 2-6
- FEHLER behoben: steine() reservierte nur so viele Plaetze wie Ticks; bei BTC mit 2-Tick-Steinen erzeugt ein Kurssprung viele Steine -> Speicher ueberschrieben (Absturz). Jetzt Platz = Ticks + Summe(|Sprung|/Stein). MNQ nie betroffen (Steine << Ticks).
- MBT: 1 Tick = 5 Pkt = 0,50 $; Kurs springt zwischen Abschluessen oft 10-35 Pkt (duenner Markt). Schon VOR Gebuehr verliert jede Renko-2-10-Variante ~1,7-2,2 $ je Trade (Spruenge/Schlupf).
- Renko 2-6: PF 0,00-0,55 (Gebuehr 2 $/Seite) bzw. 0,12-0,64 (1 $/Seite), 50-360 Trades/Tag, -100 bis -2.200 $/Tag je Kontrakt. Kein Lernergebnis > 1. Renko 20/40: ~PF 0,7-1,0, kaum Trades.
  → **Lektion 107: Auf MBT sind Kosten + Kursspruenge groesser als ein Renko-2-6-Stein; BTC-Scalping auf kleinen Steinen ist mathematisch ausgeschlossen.**

### Runde 379 – Umfassende Pruefung (5 Familien x 4 MNQ-Sitzungen) nach Masters + Runde 378 BTC (Vantage)
- Neustart des Rechners brach Download/Wartejob ab -> neu gestartet. Eigener Fehler: Wartejob mit pgrep -f (fand sich selbst) -> per PID beendet, jetzt Warten auf PID.
- BESTANDEN (IS p <= 0,01 und WF p < 0,05): London F1 Renko 20-32 Limit-Ruecksetzer: WF PF 1,10, 11,9 Trades/Tag, 70 %, +31 $/Tag (p 0,010 / 0,010).
- KNAPP: London F3 Renko 32 bis Trendende (Stop unter Swing): WF PF 1,16, 5/Tag, 33 %, +33 $/Tag (p 0,03 / 0,04). NY-Vormittag F4 Tick 2000 (Swing 3 ATR, Limit 1 Tick, Ziel 3 ATR): WF PF 1,12, 4,5/Tag, 64 %, +25 $/Tag (p 0,05 / 0,06).
- Vorsicht: p-Wert heisst nur "besser als Zufall", nicht "profitabel": NY-Vormittag F2 Renko 4/6 "knapp" bei PF 0,79 (-708 $/Tag) = verliert trotzdem. Asien F4/F5 PF 1,6, aber Zufallsdaten 1,7 -> Gewinn aus Mikrostruktur/Limit-Annahme, nicht aus Muster.
- Renko 4/6 (Nutzer-Auswahl) in ALLEN Sitzungen PF 0,76-0,80, 165-370 Trades/Tag.
- BTC Vantage (CME-BTC-Renko 2/4/6 = 10/20/30 $, Binance-Ticks Mrz-Sep 2026): schon vor Spread -12 bis -13 $ je Trade; mit Spread 12 $ PF 0,31-0,79, -300 bis -3.500 $/Tag je BTC. Grosse Steine (60-240 $) kaum Trades, kein Vorteil.
  → **Lektion 108: Nach ehrlicher Pruefung bleibt genau EIN belastbarer Vorteil: MNQ London, Trend + Limit im Ruecksetzer auf grossen Renko-Steinen. Bewertung immer: p-Wert UND Profitfaktor > 1.**

### Runde 380 – YouTube "The Simplest Renko Trading Strategy EVER!" (Renko Trader) auf MNQ
- Video (nur Untertitel, Videodownload von YouTube geblockt): Gold, Renko 50 Pips, 1. NY-Stunde, Einstieg beim Strukturbruch, Ziel 3 / Stop 3 Steine; 20 Gewinne/10 Verluste an EINEM Tag, ohne Kosten, im Nachhinein gezaehlt.
- MNQ 9:30-10:30, 275 Tage, Lucid-Kosten: Video-Regel PF 0,48 (Renko 4) ... 0,86 (Renko 24/32), Winrate 43-48 %; Zufallsdaten liefern exakt denselben PF (p 0,30-0,85).
  Renko 6: 480 Trades/Stunde, -1.153 $/Tag. Alle 75 Varianten PF < 1 (Lernen UND Test); Optimum aus Raster p 0,96.
  → **Lektion 109: Strukturbruch-Einstieg mit 1:1-Ziel ist auf MNQ reiner Muenzwurf minus Kosten – genau wie die Wellen-Analyse (r374/375) vorhersagte.**

### Nutzer-Regel (04.10.2026)
- KEIN London und KEIN Asien mehr testen, bis der Nutzer es ausdruecklich sagt. Nur New-York-Zeiten (NY-Zeitzone). Runde 381 deshalb auf NY-Vormittag/-Nachmittag umgestellt (London-Teil gesichert in r381_teil_london.log).

### Runde 383/384 – Marktstruktur nach SMC (Nutzer bestaetigt) + YouTube-Renko-Video neu, NY 07-11
- Struktur-Fehler im alten Zickzack: interne Ruecksetzer als Swing, LL/LH im Aufwaertstrend moeglich. Neu (r383): gueltiger Ruecksetzer >= m Steine, BOS = Bruch in Trendrichtung, CHoCH = Bruch des GESCHUETZTEN HL/LH; Pruefung 806 Tage / 8.656 Labels: 0 Verstoesse. Nutzer: "die neuen Bilder sehen richtig aus".
- Video-Regel mit korrekter Struktur, NY 07:00-11:00 (190 Tage): alle 120 Varianten PF < 1 im Lernen; Renko 6 PF 0,62 (-945 $/Tag), Renko 40 PF 0,84 (-55 $/Tag); Zufallsdaten gleich gut (p 0,05-1,0).
  → **Lektion 110: Auch mit richtig gelesener Struktur ist "Einstieg beim Strukturbruch, Ziel = Stop" auf MNQ ein Muenzwurf minus Kosten.**

### Runde 385 – Nutzer-Wende-Regel (Bruch des Einstiegs-Dochts -> sofort drehen), NY 07-11
- Einstieg SMC-Strukturbruch, Ziel 3 Steine, Wende am Docht der Einstiegs-Kerze (Kette). 72 Varianten: alle PF < 1 im Lernen UND Test, Zufall gleich (p 0,17-1,0).
- Winrate faellt auf 27-31 % (Docht ist naeher als 3 Steine -> viele Wenden); Renko 6: 1.117 Trades/Tag, -2.638 $/Tag; Renko 40: 33/Tag, PF 0,81, -124 $/Tag. Schlechter als fester Stop 3 Steine (r384).
  → **Lektion 111: Stop-und-Wende am Kerzen-Docht vervielfacht Trades und Kosten, ohne Vorteil – der Docht ist im Rauschen.**

- 04.10.2026 Nutzer: Asien und London fuer Renko-CHoCH-Tests wieder ausdruecklich erlaubt ("ueber den ganzen tag nicht nur ny auch asia und london"). ORB/IB/Winkler pausiert, Renko hat Vorrang.

## Lektion 112 (04.10.2026) – LuxAlgo-CHoCH auf Renko (1-Min-Basis wie TradingView), Stop 2 Steine, BE 5, Ziel Gegen-CHoCH (r392)
- 56 Varianten (Box 5/8/10/12/15/20 Pkt + ATR Vortag, Laenge 5/10/20/50, mit/ohne BE) x 4 Sitzungen, 189 Tage, Zufallstest N=100.
- Kein Bestehen: optimiert p 0,65 (ganzer Tag), 0,45 (NY), 0,74 (Asien), 1,00 (London); Test-PF nur bei 34 % der Varianten > 1.
- Winrate 5-16 %, Verlustserien 23-92 Trades. Einzelne "gute" Zeilen (NY 5 Pkt L50: PF 2,1 Lernen, 1,09 Test) kommen von wenigen Ausreissertagen (bester Tag 3.790 $) = Mehrfachtest-Zufall.
- Nutzer-Standard (5 Pkt, L5, ganzer Tag): 17,5 Trades/Tag, PF 0,85, -43 $/Tag je MNQ.

## Lektion 113 (04.10.2026) – dieselbe CHoCH-Regel auf Tick-Renko 40-120 Ticks, ganzer Tag (r391)
- Kein Bestehen: optimiert p 0,42 (ganzer Tag), 0,40 (NY), 0,99 (London); Test-PF > 1 nur bei 16-46 % der Varianten.
- Asien "p 0,01"-Zeilen sind Artefakte: 1-2 Trades ohne Verlust im Lernzeitraum (PF unendlich), im Test 0 Trades.
- Renko 40 L5: 13,4 Trades/Tag, Winrate 15 %, PF 0,87, -52 $/Tag je MNQ. Renko 64 L5: PF 0,99. Gleiches Bild wie r392 (1-Min-Renko).

## Lektion 114 (04.10.2026) – r381 Renko-Umkehrfaktor NY-Vormittag
- Beste Variante R48 (12 Pkt) Umkehr 1,5x: IS-PF 1,14, aber Zufall-Median 1,12 -> p 0,42, nicht bestanden. WF-PF 1,09 (4,8 Trades/Tag, 67 % WR, +20 $/Tag) ist damit kein belegter Vorteil.

## Lektion 115 (04.10.2026) – Warum TradingView auf Renko PF ~4-6 zeigt (r393)
- Gleiche Regel, gleiche Steine (1-Min-Close): TradingView-Fuellung (Steinpreise, Stop exakt) PF 2,4-5,1, echte Fuellung (naechster Tick) PF 0,73-1,43 (meist < 1).
- Ursache: bei Box 5 Pkt entstehen 49 % der Steine in derselben Minute wie der vorige (Box 10: 28 %, Box 12: 23 %). TradingView fuellt zu Zwischen-Steinpreisen, die real schon ueberschritten waren -> erfundener Gewinn (Box 5 L5: +581 $/Tag statt -43 $/Tag).

## Lektion 116 (04.10.2026) – Limit-Order auf den TradingView-Steinpreis (r394)
- Limit auf Schluss des CHoCH-Steins: 89-95 % gefuellt, PF trotzdem 0,71-1,20 (meist < 1), gleich schlecht wie Market. Gefuellt wird gerade dann, wenn der Kurs zurueckkommt (negative Auswahl). Der TradingView-Preis ist live nicht erreichbar, ausser der Kurs kehrt um.
- Beispiel 15.07.2026, Box 5, L5, NY: bei allen 12 Signalen lag der echte Kurs beim Signal 1,5-15,5 Pkt (Schnitt ~7,6) schlechter als der TradingView-Steinpreis.

## Lektion 117 (04.10.2026) – Nutzer-Regel CHoCH-Wende ohne Stop, BE nach 5 Steinen (r395-r397, echte Fuellung, 1-Min-Renko)
- Optimiert nicht bestanden: p 0,88 (ganzer Tag), 0,84 (NY). Box 10 L10 ganzer Tag: Lernen PF 1,01 (Gewinn nur im Testzeitraum Jul-Sep, PF 1,79).
- Einzig auffaellig: NY 9:30-16, Box 10 L10, BE5: Lernen PF 1,32 (Einzel-p 0,05), Test PF 1,61, gesamt 1,9 Trades/Tag, WR 28 %, PF 1,38, +40 $/Tag je MNQ, schlechtester Tag -1.202 $. Nach Mehrfachtest kein Beweis -> nur Paper-Vorwaertstest.

## Lektion 118 (04.10.2026) – TradingView-Export des Nutzers nachgerechnet (r398)
- Export: Renko Traditional 3, L5, Stop 2, BE5, 13.-24.09.: 259 Trades, PF 3,95, +12,4 Pkt/Trade.
- Nachbau mit TradingView-Fuellung trifft das (PF 4,05, +12,8 Pkt/Trade; 171/259 Einstiege gefunden, 112 exakt gleicher Preis) -> Nachbau stimmt.
- Gleiche Signale mit echter Fuellung: PF 0,90, Winrate 6 %, -0,07 Pkt/Trade, -246 $ statt +5.324 $ je 1 MNQ. Der gesamte TradingView-Gewinn ist Fuellungs-Artefakt.

## Lektion 119 (04.10.2026) – Fehlersuche im Nachbau (r399)
- Gefundener Fehler im VERGLEICH: Nutzer-Chart ist B-ADJ (rueckwaerts angepasst), unsere Ticks nicht -> vor dem Roll 16.09. Preise ~250-285 Pkt versetzt -> Fehlpaare. Bereinigt: 120 gepaarte Trades.
- Einstieg echt im Schnitt 6,3 Pkt (Median 4,75) schlechter als TV-Steinpreis, NIE besser (0 %): bei Long schliesst der Stein erst, wenn der Minutenschluss >= Steinpreis ist -> echter Kurs zwangslaeufig >= TV-Preis. Kein Programmierfehler, sondern Mechanik.
- Auf diesen 120 Trades: TV +10,4 Pkt/Trade, echt +2,0 Pkt/Trade (alle 217 Nachbau-Trades: -0,07).

## Lektion 120 (05.10.2026) – Jeder CHoCH, >= 20 Trades/Tag, alle Zeiten (r401)
- 46 Einstellungen mit >= 20 Trades/Tag (1-Min-Renko 2-5 Pkt, Tick-Renko 2-5 Pkt, L2/3/5, kein Stop+BE5 / Stop2+BE5), echte Fuellung: 0 mit PF > 1. Beste PF 0,94 (Box 5 L2, 23,5 Trades/Tag, -48 $/Tag je MNQ).
- Grund: bei kleinen Boxen fressen Kosten (~1 Pkt) + Einstiegsnachteil den Vorteil; mehr Trades = mehr Verlust. (L2 und L3 identisch: Renko-Geometrie.)

## Lektion 121 (05.10.2026) – Renko-Farbwechsel (r403) und BTC-CHoCH (r402)
- r403 Trend = Steinfarbe, Wende bei Farbwechsel (1-3 Steine Bestaetigung), 1-Min- und Tick-Renko 2-15 Pkt, echte Fuellung: 0 von 36 mit PF > 1; bei >= 20 Trades/Tag PF 0,57-0,97, -34 bis -10.000 $/Tag. Mehr Trades = mehr Verlust.
- r402 BTC (Binance-Ticks, Vantage-Spread 20 $, 207 Tage): 0 von 32 Varianten PF > 1 (beste 0,94). Ohne Spread PF 0,97-1,49 -> der Spread frisst alles.

## Lektion 122 (05.10.2026) – r400 CHoCH + Trendfilter (Swing L50), alle Sitzungen
- Nicht bestanden: ganzer Tag p 0,38, Asien p 0,14, London p 0,98, NY p 0,40. Der vorlaeufig gute Box 10 L10 Trendfilter (PF 1,60) ist nicht von Zufall zu unterscheiden (Zufall-Bestwert Median 1,74).

## Lektion 123 (05.10.2026) – r404 CHoCH-Trend + Limit-Ruecksetzer (Tick-Renko), alle Sitzungen
- London: In-Sample-Zufallstest BESTANDEN (p 0,0099 = Minimum bei N=100, Zufall-Bestwert Median 1,04 vs echt 1,23); 22 von 96 Varianten in Lernen UND Test > 1. Beste Lernvariante Renko 10 Pkt L10 Limit -3 Ziel 3 Stop 2 im Test aber PF 0,93 -> Walk-Forward noetig (r405).
- Asien p 0,27, NY p 0,50 (alle NY-Varianten < 1), ganzer Tag p 0,03 aber PF ~1,02. Bestaetigt r376b: Limit-Ruecksetzer im Trend funktioniert nur in London.

## Lektion 124 (05.10.2026) – N gleichfarbige Kerzen = Trend, Wende nach N Gegenkerzen (r406)
- Renko 1-Min/Tick 2-20 Pkt, Zeit-Kerzen 1/3/5 Min, N 3/4/5, echte Fuellung: ganzer Tag beste PF 1,05 (3-Min-Kerzen N5, 6,7 Trades/Tag, +25 $/Tag), NY 0 von 45 > 1.
- London: Renko 10 Pkt N4 PF 1,16 (5,6 Trades/Tag, +46 $/Tag; Lernen 1,06 / Test 1,37). Asien 12 von 45 in beiden Zeitraeumen > 1. Keine Variante mit >= 20 Trades/Tag profitabel. Ohne Zufallstest.

## Lektion 125 (05.10.2026) – 2. TV-Export (Jan-Aug, PF 2,79) + Stop-Order-Ansatz (r408/r409) + r407
- Nachbau Box 10 L5 mit TV-Fuellung PF 2,77 (Export 2,79). Gleiche Signale Market echt: PF 0,80, -45 $/Tag.
- Naeheste echte Umsetzung des TV-Preises: Stop-Order VORAB auf der CHoCH-Steingrenze. 44 % Fehlausloesungen (Kurs beruehrt Grenze, Minute schliesst darunter). Ergebnis L5: sofort raus PF 1,00 (+1 $/Tag), drin bleiben PF 1,05 (+15 $/Tag). L10: 0,96/0,97.
- r407 N-Kerzen nur Asien+London: optimiert p 0,27 nicht bestanden (16 von 33 in Lernen+Test > 1).

## Lektion 126 (05.10.2026) – EIGENER FEHLER gefunden: Stop-Order-Fuellung bei Kurssprung (r409/r410)
- Fuellung war zum Orderpreis, auch wenn der Kurs darueber sprang (Sessionstart 18:00, Wochenende) -> zu gut. Jetzt max(Kurs, Order).
- Korrigiert: r409 Stop-Order auf der Grenze PF 0,85-0,89 (vorher faelschlich 1,00-1,05). r410: Versatz +1 Box hilft: z.B. Box 15 L5 +1 Stop 3 ganzer Tag PF 1,53 (L 1,59/T 1,33, 1,4 Trades/Tag, +46 $/Tag); 23 von 96 in beiden > 1. Zufallstest r411.

## Lektion 127 (05.10.2026) – r411 Zufallstest Stop-Order mit Versatz
- Nicht bestanden: beste Box 15 L10 +1 Box Stop 3 ganzer Tag PF_L 2,38 / PF_T 1,03, p 0,19 (Zufall-Bestwert Median 1,72; nur 0,8 Trades/Tag). Box 15 L5 +1: PF_L 1,63 (Einzel-p 0,08), PF_T 1,12, 1,4 Trades/Tag, +44 $/Tag.

## Lektion 128 (05.10.2026) – BESTANDEN: London CHoCH-Trend + Limit-Ruecksetzer (r404 + r405)
- In-Sample-Zufallstest p 0,0099 (r404) UND Walk-Forward-Zufallstest p 0,030 (Zufall Median 0,92, 95 % 1,06) -> Standard erfuellt (IS p < 0,01, WF p < 0,05, PF > 1).
- WF Apr-Sep 2026: 1.034 Trades, 8,2/Tag, WR 60 %, PF 1,08, +14,4 $/Tag je MNQ, max. Verlustserie 7, schlechtester Tag -336 $, max. Rueckgang -638 $.
- Regeln: Tick-Renko 32-40 Ticks (8-10 Pkt), LuxAlgo-Struktur L5/L10 -> Trend; im Trend nach jedem neuen Stein-Hoch Limit 2-3 Steine darunter, Ziel 2-4 / Stop 2-3 Steine, raus bei Gegen-CHoCH. Nur Einstiege 0:00-9:30 NY. Zweiter bestandener Fund nach r376b, beide London + Limit-Ruecksetzer.

## Lektion 129 (05.10.2026) – r412 Delta-/VWAP-Filter fuer Stop-Order-Ansatz
- Filter helfen nicht: Lernen UND Test > 1: ohne Filter 7/18, Delta 5 Min 2/18, VWAP 2/18, Delta+VWAP 4/18.

## Lektion 130 (05.10.2026) – BESTANDEN und BESSER: Asien+London CHoCH-Trend + Limit-Ruecksetzer (r413)
- WF-Zufallstest Asien+London 18:00-9:30: p 0,010 (Zufall Median 0,93, 95 % 1,06) -> bestanden. WF Apr-Sep: 1.490 Trades, 11,8/Tag, WR 57 %, PF 1,12, +31,4 $/Tag je MNQ, max. Verlustserie 7, schlechtester Tag -510 $.
- Meist gewaehlt: Tick-Renko 36 Ticks (9 Pkt), L12, Limit -2 Steine, Ziel 3, Stop 3; BE nach 1 Stein nie gewaehlt.
- London allein mit feinem Raster: p 0,059 (knapp nicht). Asien+London ist robuster (mehr Trades, staerkerer Abstand zum Zufall).

## Lektion 131 (05.10.2026) – ChatGPT "Direct Break"-Code (r414)
- Logik identisch zu unserer CHoCH-Strategie (Signal bei Steinschluss ueber Struktur, Market). Auf Renko-Chart fuellt TradingView trotzdem zum naechsten Steinpreis: alle 554 Einstiege exakt auf Vielfachen von 3 (+1 Tick).
- 10.-24.09.: Export PF 3,74 / +6.456 $; Nachbau TV-Fuellung PF 3,98 / +6.329 $; ECHTE Fuellung PF 0,94 / -178 $ (1 MNQ).

## Lektion 132 (05.10.2026) – Zerlegung TradingView vs Realitaet (r415)
- Box 3 L5: TV PF 5,28 -> Market-Einstieg (Stop weiter an Steinen) 2,49 -> harter Tick-Stop 0,80. Groesster Verlust durch STOPS: TradingView sieht auf Renko keine Dochte innerhalb der Minute.
- Gegenmittel Stop auf 1-Min-Schlusskurs + Notstop: Box 5 L5 Market PF 1,03 (+17 $/Tag, L 0,98/T 1,14), Box 5 Limit 1,02. Box 3 bleibt < 1. -> r416 Ideen-Fabrik.

## Lektion 133 (05.10.2026) – Ideen-Fabrik r416 (648 Varianten, CHoCH auf 1-Min-Renko wie TradingView, ECHTE Fuellung)
- Walk-Forward Apr-Sep: PF 1,06, 8,8 Trades/Tag, WR 18 %, +17,8 $/Tag je MNQ. 285 von 648 Varianten PF > 1 ueber alles.
- Klar beste Familie: Box 6 Pkt, L7, LIMIT auf den Steinpreis, Stop 2 Steine nur auf 1-Min-Schlusskurs (+ Notstop), kein BE: PF 1,18 gesamt, 1.502 Trades (~8/Tag), +8.820 $ Jan-Sep je MNQ. WF waehlte sie in 5 von 6 Monaten.
- Erste Variante der Nutzer-Strategie (CHoCH auf TradingView-Renko), die mit echten Preisen im Plus ist. WF-Zufallstest folgt (r417).

## Lektion 134 (05.10.2026) – Kontraktzahl / Konto (r419, WF-Trades r417 Apr-Sep, 1.003 Trades)
- Je 1 MNQ: +54,6 $/Tag, aber max. Rueckgang -2.596 $, 54 % Minus-Tage, Monate +1836/+303/+3788/+1408/-1446/+942.
- Prop 50K / 2.000 $ DD (EOD-Trailing, fest ab Start): 1 MNQ historisch +6.831 $ ok, Monte-Carlo 60 Tage 34 % gesprengt; 2+ MNQ 61-86 % gesprengt. Tagesverlust-Grenze -150 $ je MNQ: 16 % gesprengt, Eval +3.000 $ in 75 % (Grenze aus 5 Werten gewaehlt = leicht optimistisch).
- Live 1.000 $: jede Groesse > 50 % Ruin (Rueckgang je MNQ > Konto). Prozent-Risiko (Zinseszins) erhoeht Ruin (3 %: 76 %, 5 %: 96 %).

## Lektion 135 (05.10.2026) – r418 Limit-Ausstieg beim Gegen-CHoCH + Asien/London-Filter (CHoCH-Renko-Fund)
- Limit-Ausstieg bringt nichts (Median PF 0,944 vs 0,940 Market). Asien+London: Lernen besser, Test schlechter (Median PF_T 0,81) -> WF PF 1,13, 3,7 Trades/Tag, +16 $/Tag = schlechter als ganzer Tag (r417 WF PF 1,21, +54 $/Tag).
- Box 6 dominiert die Bestenliste (L6 = L7 identisch, Renko-Geometrie) -> Abhaengigkeit von genau dieser Box beachten; Zufallstest r417 laeuft.

## Lektion 136 (05.10.2026) – Grenze des Erreichbaren mit ECHTER Fuellung (r420)
- Nutzer-Ziel: PF >= 4 bei ~8-30 Trades/Tag. Ueber 744 gespeicherte Varianten (r416/r418), in-sample herausgepickt (optimistisch): bester PF 1,24 (3,3/Tag), >= 8/Tag max. 1,10, >= 15/Tag 1,06, >= 30/Tag 1,00. Keine einzige Variante >= 1,5.
- r417-Zufallstest auf Nutzerwunsch gestoppt (erst PF >= 4 finden).

## Lektion 137 (05.10.2026) – Meta-Labeling mit maschinellem Lernen (r421)
- CHoCH-Signale (1-Min-Renko, Market, Schlusskurs-Stop) + Gradient-Boosting-Filter (Orderflow-Delta, Volumen, Spanne, VWAP-/Eroeffnungs-Abstand, Swing, Tempo, Uhrzeit), Walk-Forward je Monat.
- Ergebnis: kein Durchbruch. Box 3 L5: alle 34/Tag PF 0,98 -> oberste 10 % 3,2/Tag PF 1,23. Box 5: oberste 5 % PF 2,01 bei 0,5 Trades/Tag (zu wenig). Box 6 L7 ungefiltert 11,8/Tag PF 1,18 (+70 $/Tag), Filter max 1,40 bei 2/Tag. Box 10: Filter verschlechtert.
- Filter erhoeht PF nur bei stark sinkender Trade-Zahl und nicht stabil ueber Boxen -> PF 4 bei vielen Trades auch mit ML nicht erreichbar.

## Lektion 138 (05.10.2026) – Ueberschiessen innerhalb der Minute angreifen (r422)
- A) Renko aus 30/15/5-s-Schluss statt 60 s: schlechter (mehr Rauschen, mehr Trades): Box 5: 60 s PF 1,02 -> 5 s 0,89; Box 6 L7: 60 s 1,09 -> 5 s 0,94.
- B) Endspurt-Stop-Order nur letzte 10/20/30 s der Minute: 28-38 % Fehlausloesungen, PF ~ gleich (Box 6 L7: 1,05-1,06; Box 3: 0,88-0,89).
- Fazit: Der TradingView-Vorteil haengt am Wissen ueber den Minutenschluss; jede echte Annaeherung (schneller, frueher, per Order) verliert ihn wieder.

## Lektion 139 (05.10.2026) – CSV-Analyse: kann man die Gewinner-Trades vorher erkennen? (r423/r424)
- TradingView-Exporte: PF in JEDER Sitzung, jedem Wochentag, jeder Richtung 2,5-5 -> Artefakt wirkt gleichmaessig, nicht bei bestimmten Trades. Top-10 % der Trades = 75 % des Bruttogewinns (seltene grosse Trendlaeufe, Median-Gewinner 33 bzw. 99 Pkt).
- Echte Fuellung: Gewinner und Verlierer haben beim Einstieg fast identische Merkmale (Delta, Volumen, Spanne, Swing, Tempo, Uhrzeit). Entscheidungsbaum: Box 6 L7 Test PF 1,25 (5,6/Tag), Box 3 Test PF 1,12 (7/Tag).
- Gefundene Regel "ruhiger Bruch" (kleines 1-Min-Delta) haelt ueber Boxen NICHT: im Test oft "Schub" besser (Box 6: 1,27 vs 1,14). -> Gewinner beim Einstieg nicht erkennbar.

## Lektion 140 (05.10.2026) – Ideen-Generator 1.206 Ideen, 10 Familien weg von Renko (r425)
- Ausbruch/Fehlausbruch, Bollinger, VWAP, Delta-Divergenz, Volumen-Explosion, N-Kerzen, Session-ORB, Uhrzeit x 18 Ausstiege, echte Ausfuehrung, Jan-Sep.
- PF >= 4 in Lernen UND Test: 0. Sogar > 1,5 in beiden: 0. Bestes min(PF_L,PF_T) 1,24 (Uhrzeit-Muster, < 2 Trades/Tag); bei >= 5 Trades/Tag max. 1,04.

## Lektion 141 (05.10.2026) – Chart-Lerner: Modell lernt Chartformen selbst (r426)
- Eingabe: Form der letzten 30 Min (Renditen in ATR), Koerper/Dochte/Delta der letzten 10 Kerzen, Volumen, Uhrzeit; Ziel Richtung in 5/15/30 Min; Walk-Forward.
- Alle Stufen PF < 1 (0,78-0,96), auch nur die sichersten 1 %. (Monatsgrenzen ueber Tages-Index, nicht Kalender - grob, aendert das Bild nicht.)
- Fazit nach > 2.700 Varianten/Ideen mit echter Ausfuehrung: PF >= 1,5 nirgends stabil; PF 4 mit vielen Trades nicht erreichbar.

## Lektion 142 (05.10.2026) – Portfolio statt PF-4-Jagd (r427)
- S1 Asien+London (r413, bestanden) und S2 Renko6 (r417): Tages-Korrelation -0,12. Je 1 MNQ: S1 +31 $/Tag, max. Rueckgang -805 $; S2 +54 $/Tag, -2.596 $; S1+S2 +86 $/Tag, Sharpe 3,2, -2.386 $.
- Prop 50K/2.000 $ (MC 60 Tage, Tagesgrenze -150 $/Kontrakt): S1 x1 0,5 % gesprengt (Median +1.866 $), S1 x2 13 % (+3.572 $), S1 x3 30 %; S1+S2 je 1: 9-22 % (je nach Tagesgrenzen-Definition). -> Fuer Prop: S1 mit 1-2 MNQ.

## Lektion 143 (05.10.2026) – Grosssuche ~221.000 Varianten (r428: 48 Bausteine, 2er/3er-Kombinationen, Long/Short, 3 Ausstiege; MNQ 1-Min + BTC)
- MNQ: Teil 1 529 Kandidaten (bester PF 1,80), Teil 2 63, Endtest Top 20 Median PF 0,74 (25 % > 1). ZUFALLS-Eichung auf gemischten Kursen: 346 Kandidaten, bester PF 1,75, Endtest Median 0,78 -> echte Kurse nicht besser als Zufall.
- BTC (Vantage 20 $ Spread): nur 1 Kandidat (PF 1,23), Teil 2: 0; Zufall identisch (1, PF 1,21). Spread frisst jeden Minuten-Vorteil.
- Fazit: kombinatorisches Mischen erzeugt nur Rauschen; kein "krasserer Bot".

## Lektion 144 (05.10.2026) – 2-Stunden-Suche ohne Vorgaben, Teil 1: neue Richtungen (r429-r434)
Nutzer: "such nach allem, keine Regeln - du sagst wo es lang geht". Alle mit echter Fuellung, 3-Teil-Pruefung (55/20/25 % der Tage) und Zufalls-Eichung.
- r429 Limit-Fabrik (3.456 Varianten: Umfeld x Sitzung x Limit-Platz x Ziel/Stop/Zeit): echt bester PF1 1,29, 0 bestaetigt; Zufall gleich (1,29). Nichts.
- r430 Uhrzeit-Landkarte (5/15/30/60-Min-Fenster je Wochentag, 8.760 Fenster x Richtung): echt Endtest-Median PF 0,59 vs. Zufall (Tage gespiegelt) 0,61-1,11. Keine wiederkehrende Tageszeit-Richtung.
- r431 Krypto-Vorlauf (BTC/ETH/SOL Binance 1 Min -> MNQ): Korrelation Asien+London 0,013 (t ~ 5) ECHT, aber winzig; Handel PF1 1,25 vs. Zufall 1,10, nichts besteht Teil 2.
- r432 "Maschine entscheidet alles" (Gradient Boosting schaetzt Netto-Ertrag von 6 Aktionen je Minute, Walk-Forward): PF 0,92-1,00 bei jeder Schwelle = Zufall (0,88-0,95).
- r433 nie benutzte Werkzeuge (Varianz-Verhaeltnis/Hurst, Kalman-Steigung, Permutations-Entropie, Fourier-Zyklus, kNN-Analogsuche, neuronales Netz): Endtest-Median 0,76 vs. Zufall 1,01; kNN/Netz max. PF 1,08.
- r434 Fussabdruecke grosser Auftraege in Ticks (Sweeps >= 5/8/12 Preisstufen in derselben Millisekunde, Bloecke >= 30/80 Kontrakte; mit/gegen; 0,2 s / 1 s Latenz): bester PF1 0,93 - alles negativ.

## Lektion 145 (05.10.2026) – Genetische Programmierung (r435-r437): findet Zufallsspitzen, keine Kante
- r435 GP (6 Inseln x 240 x 35 Gen.): ein Fund "LONG NY, 15-Min-Trend hoch -> Limit 1,5 ATR unter Schluss, 5 Min halten" PF 2,3/1,2/2,0-2,2 (2,8/Tag).
- r436 Pruefung nach Nutzer-Standard: Nachbarschaft nur 1 % in allen 3 Teilen > 1; Short-Spiegel verliert ueberall (= Aufwaertsmarkt 2026); Kernregel ganzer Zeitraum PF 1,13 (Monate 0,84-1,81);
  IS-Permutation p = 0,069 (> 0,01), Walk-Forward PF 1,05, WF-Permutation p = 0,26 -> DURCHGEFALLEN.
- r437 GP robust (Fitness = schlechtester von 3 Zeitbloecken, >= 4 Trades/Tag, 12 Inseln x 300 x 40 Gen., 42 Merkmale): echt Endtest-Median 0,93, 0 Regeln mit PF2 >= 1,2; Zufall 0,98.
- Lehre: Evolution/Optimierer finden immer etwas im Lernteil; ohne Nachbarschafts- und Zufallspruefung waere r435 ein falscher "PF-2-Bot" gewesen.

## Lektion 146 (05.10.2026) – Sekunden-Vorlauf zwischen Maerkten (r438-r440): alles gleichzeitig
- r438 BTC (Binance-Ticks) -> MNQ: bei BTC-Sprung >= 10 bp in 3 s ist MNQ IM SELBEN MOMENT schon 7,2 Pkt mitgelaufen, danach +0,03 (1 s) ... -0,42 (60 s). Handel: Endtest Top 20 Median PF 0,43.
- r439 MNQ -> BTC (Vantage 20 $ Spread): BTC laeuft im selben Moment 34,6 $ mit, danach nur +3-5 $ < 20 $ Kosten. Endtest Median 0,37.
- r440 Binance -> CME-MBT (realistische Fuellung zum naechsten Ask/Bid-Trade): MBT macht 90 von 97 $ im selben 3-s-Fenster mit; Rest 0,3-0,8 $ je Kontrakt < Kosten.
- Lehre: Maerkte werden von Algorithmen in Millisekunden angeglichen; mit Retail-Latenz (>= 1 s) gibt es keinen handelbaren Vorlauf.

## Lektion 147 (05.10.2026) – 2-Stunden-Suche, Teil 2: Mikrostruktur, runde Zahlen, Krypto-Stimmung (r441-r444)
- r441 Mikrostruktur-Kennzahlen (Kyle-Lambda, Amihud, VPIN-Naeherung, Roll-Spread; oberes/unteres Drittel -> mit/gegen 5-Min-Bewegung bzw. 15-Min-Delta; Markt/Limit):
  echt bester PF1 1,34 (Zufall 1,01-1,09), 9 bestehen Teil 2, aber Endtest Top 20 Median 0,70. Nichts.
- r442 Uebernacht-Fenster (Wiederholung von r330 - eigenes Versehen, Stichwort nicht gefunden): Long-Nacht PF 1,03-1,16 = allgemeine Aufwaertsdrift 2026 (Buy&Hold +56 $/Tag). Kein eigener Effekt.
  Wochenende: BTC-Wochenendbewegung steckt bis Mo 00:00 in der MNQ-Luecke (Korr. +0,53/+0,59), danach eher Ruecklauf (-0,25..-0,42 bis Mo 09:30/16:00) - nur 37 Wochen, Haelften widerspruechlich -> Beobachtung.
- r443 runde Zahlen (Osler: Stops hinter runden Marken; Ausbruch per Stop-Order / Abprall per Limit; 50/100/250/500/1000 Pkt): echt = verschobene Marken (Median PF 0,66 vs. 0,66-0,68). Keine Sonderwirkung.
  EIGENER FEHLER im 1. Lauf: Ausbruch-Stop in der Einstiegskerze gegen das Kerzentief geprueft (lag VOR dem Einstieg) -> Median 0,21 falsch; behoben (Schlusskurs), altes Log r443_FEHLERHAFT_ausbruch_vor_fix.log.
- r444 Binance-Futures-Stimmung (OI-Aenderung, Taker-Verhaeltnis, Top-Trader-/Masse-Long/Short, 5 Min, mit Veroeffentlichungsverzug) -> MNQ: echt Median 0,86-0,89 = versetzt 0,85-0,90.
  (Eigener Fehler: Zeitstempel zuerst in falscher Einheit -> 1970; behoben vor der Auswertung.)

## Lektion 148 (05.10.2026) – Schlusseffekt kippt mit dem Regime (r445-r447)
- r445 Gamma-Hedging (Baltussen 2021: Tagesrendite setzt sich in den letzten 15-30 Min fort): verliert 2026; die UMKEHR (15:45 gegen die Bewegung seit 09:30, bis 15:59) gewinnt 2026 (PF bis 1,9).
- r446 Pruefung auf 5 Jahren echter MNQ-Daten (2021-26) + NAS100-Ersatz 2016-21: "gegen" 2021/22 PF 0,50/0,55, 2023-26 1,03-1,93; 2016-21 gewann dagegen "mit" (PF 1,12).
  Nutzer-Standard: IS-Permutation p = 0,73 (Lernteil 2021-25 = alte Phase) -> NICHT bestanden; WF (nur "gegen") PF 1,13, WF-p 0,010.
- r447 anpassend (WF waehlt monatlich mit/gegen aus 120 Varianten): 2016-21 WF PF 1,34 (p 0,010) besteht, 2021-26 WF PF 1,18 (p 0,11) besteht nicht. ~0,4 Trades/Tag.
  -> Beobachtung: Der Schlusseffekt ist echt, wechselt aber das Vorzeichen (vermutlich Optionshaendler-Gamma, 0DTE ab 2022/23). Kein PF-4-Kandidat; hoechstens Baustein.

## Lektion 149 (05.10.2026) – 5 Jahre echte MNQ-Daten (2021-09..2026-09) gefunden und genutzt (r448, r449, r452, r453)
- Im Arbeitsordner lagen Databento-1-Min-Daten MNQ/ES/MGC/MCL 2021-09..2026-09 (+ NAS100-Ersatz 2016-21) aus frueheren Runden -> kopiert nach daten/hist (gitignored).
- r448 robuste GP auf 5 Jahren (12 Inseln, Fitness = schlechtester von 3 Jahresbloecken): beste Regeln = reine LONG-Drift-Regeln (PF1 1,10-1,14), Teil 2 Median 0,97, Endtest 0,98; Zufall 0,95/0,97. Nichts.
- r449 Krypto-Vorlauf auf 5 Jahren: Korrelation BTC->MNQ (Asien+London) 0,0056 (noch kleiner als 2026); bester PF1 0,99 vs. Zufall 0,96-1,00. Nichts.
- r452 Tagestyp-Vorhersage (Gradient Boosting um 10:30 aus Nacht, Luecke, erster Stunde, Vortag, BTC-Nacht; Walk-Forward je Quartal): Grundregel "Richtung erste Stunde,
  Stop Gegenseite" PF 1,16 (2023-26, bekanntes MNQ-Momentum); der Lernfilter verschlechtert eher (0,87-1,05), vertauschte Trainingsziele liefern Median 1,12-1,21 -> Modell bringt nichts.
- r453 Nasdaq/S&P-Spread (z der MNQ-ES-Rendite-Differenz, Ruecklauf/Folge, nur MNQ gehandelt): echt Median 0,87/0,91/0,91 = ES-versetzt 0,87/0,91/0,91. Nichts.

## Lektion 150 (05.10.2026) – WICHTIG: S2 haelt ueber 5 Jahre NICHT; S1 vermutlich auch nicht (r450, r451)
- Ersatz-Tickstrom aus 1-Min-Kerzen (O,L,H,C bzw. O,H,L,C = Annahme des TradingView-Broker-Emulators), getrennt je Kontrakt.
- r450 S2 (CHoCH 1-Min-Renko, Limit Steinpreis, Stop 1-Min-Schluss + Notstop): Kern Box 6 L7 PF je Jahr 2021 0,51 | 2022 0,95 | 2023 0,88 | 2024 0,94 | 2025 0,77 | 2026 1,07;
  alle 24 r417-Varianten: kaum ein Jahr > 1 ausser 2026; Walk-Forward 2021-12..2026-09 PF 1,01 (2025: -8.309 $). -> S2 war ein 2026-Effekt. NICHT handeln.
- r451 S1 (Asien+London, Tick-Renko 36T, Limit-Ruecksetzer): Ersatz-Ticks bilden die echten 2026-Ticks NICHT nach (WF Apr-Sep 0,84 statt 1,116) -> fuer S1 ist die Naeherung ungeeignet,
  kein endgueltiges Urteil moeglich. Unter gleicher Naeherung war 2026 aber das BESTE Jahr (Kern 0,83 vs. 2021-25 0,60-0,80; Raster-Median 0,67 vs. 0,49-0,64; 0 % der Varianten in allen Jahren > 1).
  -> S1 vor jedem Einsatz mit echten Tickdaten 2021-25 pruefen (Databento, kostenpflichtig - nur mit Zustimmung des Nutzers).
- Lehre: Ein Fund auf 9 Monaten (auch mit WF + Zufallstest bestanden) kann ein Regime-Effekt sein. Mehrjahres-Pruefung ist Pflicht, bevor etwas empfohlen wird.

## Lektion 151 (05.10.2026) – Robuste GP auf GOLD (MGC) 5 Jahre (r454)
- Erste GP auf Gold; MGC-Kosten (1 Tick 0,1, 1 $ Gebuehr). Fitness = schlechtester von 3 Lernbloecken, >= 3 Trades/Tag: selbst die besten Regeln PF1 0,93 (Fitness negativ),
  Teil 2 Median 0,90, Endtest 0,94 (Zufall 0,87). Trotz Gold-Hausse 1.746 -> 4.324 $ traegt keine haeufige Regel die Kosten ueber mehrere Jahre.

## Lektion 152 (05.10.2026) – Grenze PF gegen Trade-Zahl + erster Mehrjahres-Kandidat "HOCHZONEN-DIP" (r455-r458)
- r455 robuste GP 5 Jahre MNQ mit nur >= 0,3 Trades/Tag: echt Endtest-Median 1,20 (88 % > 1), nach Teil-2-Filter 67 Regeln Median 1,33 (100 % > 1);
  Zufall 1,13 (55 %) bzw. 1,13 (62 %). -> Mit WENIG Trades gibt es echte Struktur; mit >= 3 Trades/Tag (r448) nicht.
- Kandidat "Hochzonen-Dip" (LONG, nur ab 09:30): Kurs nahe Nachthoch (nacht_hoch_ab < Q11) UND nahe Vortageshoch (vortag_hoch_ab < Q29) UND ruhige Volatilitaet
  (vol_verh < Q74) UND 5-Min-Ruecksetzer (r5 < Q14) -> Markt naechste Kerze, Stop 4 ATR(1 Min), Ziel 8 ATR, max 240 Min. ~0,5 Trades/Tag.
- r456: PF je Jahr 2021 1,65 | 2022 (Baerenjahr) 2,47 | 2023 1,84 | 2024 1,97 | 2025 1,60 | 2026 1,60; 81 Nachbarn (+-5 Quantile) in ALLEN Jahren > 1; Short-Spiegel uneinheitlich.
- r457 NUTZER-STANDARD (5 Jahre): Lernen 2/3 PF 2,00 / Test 1/3 PF 1,66 (Familie im Test 100 % > 1); IS-Permutation bestes-aus-81 echt 2,08 vs. Zufall max 1,56 -> p = 0,0099 BESTANDEN;
  Walk-Forward 529 Trades PF 1,79 (+8.915 $ je MNQ in ~4,75 Jahren), WF-Permutation p = 0,0099 BESTANDEN.
- r458: 2 Ticks Schlupf je Seite: PF 1,78 gesamt. UNABHAENGIG NAS100-Ersatz 2016-21 mit unveraenderten Schwellen: PF 1,18 (1 Tick) / 1,07 (2 Ticks), Jahre 0,90-1,48;
  Familie 100 % > 1 (Median 1,12); gemischte Kerzen 0,88 (max 1,11). -> Effekt existiert auch dort, aber schwaecher (dort Kosten relativ zur Bewegung ~4x hoeher).
- Vorbehalte: Regel stammt aus einer GP-Suche (Mehrfachtest), Teil 2 (2024-07..2025-06) diente der Auswahl; wirklich unberuehrt nur 2025-07..2026-09 (PF 1,58) und 2016-21 (1,18).
  Kein PF 4, nur ~2-3 Trades/Woche, ~+7-18 $ je Trade und MNQ. Naechster Schritt: Pine-Umsetzung + Paper-Trading.

## Lektion 153 (11.10.2026) – Gold-Crabel auf MNQ (r467) + neue Kennzahl Geld je Monat (r467b)
- Gold-Regel unveraendert auf MNQ (Vortag < 0,6 ATR20 + Trend >= 3, erster Schluss ausserhalb der Vortagesspanne 00-14 NY, Stop andere Vortagesseite, 2R):
  2021-26: 54 Trades, WR 54 %, PF 1,89 ($) / 1,39 (R), +4.697 $, Schnitt +82 $/Monat (bester +973, schlechtester -408), Stop Median 365 $.
  NAS100 2016-21: 89 Trades, WR 47 %, PF 1,13 / 1,06, +546 $. Nachbarn (NR7/Innenstab) auf MNQ 2021-26 im Minus (PF 0,88 $). Ziel 1R/2R/3R fast gleich (meist Tagesschluss).
  Nur RTH 09:30-14:00 in beiden Epochen PF_R 1,24 / 1,42, aber nur ~+20 $/Monat. -> Kein MNQ-Bot (bestaetigt Runde 2/4: Crabel versagt auf Aktienindizes).
- Gold neu gerechnet (rollover-bereinigt): 66 Trades, WR 71 %, PF 3,38 ($) / 2,79 (R), +7.822 $, Schnitt +135 $/Monat; alter Wert WR 75 %/PF 3,48 stammt von vor Runde 74.
  Gold-CFD 2016-21: 73 Trades, WR 45 %, PF 0,70 / 0,89, -1.095 $ -> durchgefallen.
- Geld je Monat (1 MNQ, 2021-26): Hochzonen-Dip Kernregel Schnitt +178 $ (bester +1.355, schlechtester -577, 74 % Plus-Monate);
  Sitzungsplan mit Plan-Groessen (L2 P2, Rest 1) Schnitt +2.065 $ (bester +8.856, schlechtester -2.748, 77 %); je 1 Kontrakt +1.449 $; NFP-Fade +85 $ (bester +742, schlechtester -401).

## Lektion 154 (19.11.2026) – Die drei MT5-Bots des Nutzers auf echten Ticks (r468)
- Daten (kostenlos, Binance): Gold/Silber/Platin-Perpetuals, EUR/USDT, BTC; CFD-Handelszeiten nachgebildet, Kerzen auf MT5-Serverzeit, Einstieg erster Tick
  der Folgekerze, Stop/Ziel Tick fuer Tick, Kosten je Runde (Gold 0,30, Silber 0,03, Platin 2,00, EUR 1 Pip, BTC 20 $), kein Swap. Zeitraum nur ~12/2025-11/2026.
- Signale mit den unveraenderten strategy.py/config.py der Bots (Kerze fuer Kerze, letzte BARS_HISTORY-1 Kerzen wie live).
- Haupt-Bot (konfig. Metalle H1, max 3 Pos.): 26 Trades, WR 38 %, PF 1,19, +3,2 R. Gold H1 PF 1,98 (10 Tr.), Silber 1,16, Platin 0,60, BTC 0,86.
- David-V2 (Gold H4 + EUR H1, Long+Short, Gewinnsicherung, Tageslimits): 46 Trades, WR 54 %, PF 1,87, +19,2 R (+9,6 % Konto bei 0,5 % Risiko), MaxDD 5,5 R.
  Einzeln: EUR H1 1,95 (37 Tr.), Gold H1 1,48, Silber H1 1,41, Platin H1 0,70, BTC H1 1,16.
- Divergenz Gold/Silber H4: nur 8 Trades, PF 0,66 (-2 R); H1 35 Trades PF 1,25.
- Vorbehalt: ein Jahr, 8-46 Trades je Test -> statistisch schwach; Bots wurden 08/2026 gebaut (Teil von 2026 evtl. in ihrer Entwicklung enthalten);
  Binance-Perps statt MT5-CFD. Kein Zufalls-/Permutationstest gemacht.

## Lektion 155 (19.11.2026) – Hochfrequenz 10 s bis 5 min: kein Vorteil ueber den Kosten (r469-r477, echte Ticks)
- Daten: 1-Sekunden-Balken aus Binance-Ticks (Gold/Silber/Platin-Perpetual, EUR/USDT, BTC; CFD-Handelszeiten), Orderbuch Gold (Tardis, 11 Monatserste),
  MNQ nur 1-Minute (mnq_1m_delta). Kosten CFD-typisch je Runde: Gold 0,25 $, Silber 0,025 $, Platin 1,5 $, EUR 0,8 Pip, BTC 15 $; MNQ 1 Pkt.
- r470 Breitensuche (Orderflow-Ungleichgewicht, Kurzfrist-Momentum/Umkehr, Volumen-Spitzen, grosse Trades, Ausbrueche, VWAP; ~376 Varianten je Markt,
  Lernen bis 06/2026, Test ab 07/2026, Zufallskontrolle): Silber/Platin/BTC/EUR 0 Varianten ueber den Kosten. Gold 6 (Zufall 0) = "nach Extrem-Sturz kaufen".
- EIGENER FEHLER (r471) gefunden und behoben: Kurssprung ueber die taegliche Pause 17-18 NY zaehlte als "Sturz" (Haeufung um 18:00:00). Jetzt Signale erst 15 Min nach Pausen.
- r472 Gold-Sturz als Strategie auf Ticks (Dollar-Schwellen 2-12 $, Verzoegerung 0,5 s, 80 Varianten): brutto meist <= 0; 1 von 80 besteht (8 $ / 5 Min) = Zufallsniveau,
  Nachbarn negativ. Mittelwerte haengen an wenigen Nachrichten-Spitzen (z. B. 06.11. 08:30). Nur 14 % der Gold-Stuerze mit Silber -> viele Binance-eigene Dochte.
- r473/r477 Orderbuch: Ungleichgewicht Bid/Ask ist ECHT (Korrelation 0,03-0,07 in Lernen UND Test, Richtung stabil), aber brutto nur 0,08-0,18 $ je Trade
  (< 0,15 $ selbst optimistisch) -> Effekt kleiner als die Kosten.
- r475/r476 Eroeffnungs-Impulse (02:00-14:00 NY): "Gold 09:30, 60 s Richtung, 5 Min mit" netto +0,63/+0,52 $ (L/T), aber unter 1.365 Tagesminuten sind 73 ebenso gut
  (Zufallsniveau), Nachbarn w=30/90 negativ -> kein Fund.
- r474 MNQ 1-5 Min (1-Min-Daten): echt 14 / Zufall 9 Varianten ueber Kosten -> nichts.
- EUR "Umkehr nach Bewegung" besteht bei 1/4 der Kosten (72 vs 0) = Bid-Ask-Bounce (84 % der Kursschritte kehren um, Tick = Spread) -> Messartefakt der Trade-Preise.
  → **Lektion 155: Auf 10 s - 5 min gibt es echte Mikrostruktur (Orderbuch-Ungleichgewicht, Kurzfrist-Momentum), aber sie ist 2-5x kleiner als Retail-Kosten.
  Hochfrequenz lohnt nur mit Kosten nahe Null (Maker-Rabatte, institutionell). Bestaetigt Lektion 97/230/434. Trade-Preise auf duennen Paaren immer auf Bounce pruefen.**
- Nachtrag r478-r480: Gold laeuft Silber (~1 s) und Platin (1-3 s) voraus (Korrelation 0,06 bzw. 0,11 bei 1 s Verzoegerung, stabil), Handel im Nachlaeufer
  aber nur 15-23 % der Kosten. ML (Gradient Boosting, monatlicher Walk-Forward, alle Merkmale + Silber/Platin + Uhrzeit): brutto 0,03-0,13 $ je Trade, 0-3/10 Monate netto plus.
  Orderbuch-Ungleichgewicht Stufe 1 (staerkste 1-5 %, 30-120 s): brutto 0,12-0,15 $ je Trade, an 10-11 von 11 Tagen positiv = stabilster Effekt;
  Gewinnschwelle bei ~0,13-0,15 $ Kosten je Runde (CFD real ~0,16-0,25 $). Nur mit Kosten <= 0,10 $ und schneller Ausfuehrung denkbar (ca. 500 Signale/Tag, nur 11 Tage Belege).

## Lektion 156 (20.11.2026) – Ein Jahr Ticks reicht nicht: Gold-Kern faellt im echten Aussertest (r481-r514)
- ICT (LuxAlgo-Bausteine), 13 Indikatoren und Malaysian SnR auf Binance-Ticks 2026: Gold/Silber-Familien wirkten robust (Nachbarschaft, Kosten, Latenz,
  Testteil PF 1,4-1,7). Auf HistData-TICKS 2023-2025 (vorher nie benutzt): Gold-Kern PF 0,88-0,99, 2023 klar negativ.
- Ursache: Kosten relativ zum Stop. Brutto-Median-PF aller 2.028 Gold-Intraday-Varianten in JEDEM Jahr 1,00-1,05; Kosten je Trade 0,22 R (2023) ->
  0,05 R (2026, hohe Volatilitaet). Ein "Vorteil" in einem Hochvolatilitaets-Jahr ist meist nur niedrige relative Kosten + Auswahl-Glueck.
- Regel: Intraday-Funde IMMER auf mehreren Jahren mit anderer Volatilitaet pruefen (HistData-Ticks Gold ab 2013 kostenlos, dl_histdata_ticks.py).
- Long-only-Systeme im Gold-Bullenmarkt 2023-26 sehen gut aus -> Kontrolle mit zufaelligen Longs im Aufwaertstrend und Baerenjahre (2013-15) Pflicht.
  Die Haupt-Bot-Logik auf Gold H1 (EMA150 + RSI14 kreuzt 35, Stop 2 ATR, 2R) sah auf 9 Jahren gut aus (8/9 plus), mit 2016-2020 nur 9/14 Jahre,
  PF 1,20, 3 Verlustjahre in Folge, Zufalls-Rang 57 % -> Gold-Beta. Regel: immer ALLE verfuegbaren Jahre pruefen, Luecken (2016-20) nicht auslassen.
- Sitzungsplan (MNQ) auf NAS100-CFD-Ticks (sekundengenau): 2021-26 jedes Jahr plus (PF 1,07-1,69), 2017-20 PF 0,98 -> ausserhalb der Auswahljahre
  nicht bestaetigt; MFFU ueber alle 10 Jahre: Median -107 \$/Jahr. Minuten- vs Sekunden-Ausfuehrung aendert wenig (PF 1,28 vs 1,24).
  Datenquellen-Pruefung 2026 (HistData vs Binance/Future) gleichgerichtet -> Ausfaelle in anderen Jahren sind echt, keine Daten-Artefakte.
- Baustein P (Vorboersen-Box 09:15-09:30, bis 16:00 halten) auf NQ 10 Jahre 8/10 plus, alle Nachbarn ohne Ziel im Gewinn; aber auf S&P und Gold nicht
  -> nach Ergebnis-Sicht gewaehlt und marktspezifisch: zerbrechlich. Einfache NQ-Familien (ORB, Intraday-Momentum) halten 9 Jahre nicht.
- Pandas-Falle (zweimal): .asi8 / Datums-Arithmetik haengen von der Zeitaufloesung ab (s statt ns) -> immer (t - Epoche) // Timedelta(...).
- MFFU (kein Uebernacht): keine mehrjaehrig haltbare Intraday-Strategie gefunden. Woechentliche Auszahlungen: mit keinem Ansatz realistisch.
- EINZIGER bestaetigter Fund der Nacht: Gold-Monatswechsel (Kauf Schluss letzter Handelstag, Verkauf nach 1-4 Handelstagen; r530-r532):
  2013-26 +0,18..+0,45 %/Trade, 9-10/14 Jahre plus, Rang 99-100 % gegen Zufallsfenster; ECHTER Aussertest 2009-12 (nie benutzt): +0,35..+0,58 %/Trade,
  4/4 Jahre (k=1), Rang 89-98 %. Mittel = Median (keine Ausreisser). Silber bestaetigt nicht, Indizes schwach; als MFFU-Einzelsitzung schwaecher (Rang 89 %).
  Nur ~12 Trades/Jahr, haelt ueber Nacht -> kleine, aber echte Kante; keine Auszahlungsmaschine.
  Einschraenkung (r534): 2013-18 (Gold fallend/seitwaerts) schwach (Tag 1 +0,01 %, Rang 73 %) -> auch dieser Effekt ist teils Marktphase.
- Eigener Fehler: Jahres-Stuecke mit Luecke (Silber 2016-20 fehlt) zusammengefuegt -> ein "Trade" ueber 5 Jahre (+96 %). Bei Luecken immer Spannen pruefen.

---
## Lektion 157 (20.11.2026) – BTC: Kombination unkorrelierter Kleinkanten schlaegt jede Einzelne, aber 2.000 EUR/Monat aus 500 EUR bleibt unmoeglich (r553-r559)
- Daten: Binance-Spot-1s 2019-01..2026-10 + echtes Funding (Long zahlte 11,6 %/J -> bei Perp-Long-Strategien immer einrechnen).
- Netz-Ideen: Quantpedia 21-23 UTC besteht den echten Aussertest 2023-26 (Stunde 22: t 3,0) - aber nur bei <= ~4 Bp Rundturn. Erste-halbe-Stunde-Momentum: nichts.
  Funding-Carry in flachen Trendphasen: negativ. Taker-/Liquidations-Ideen: schon frueher widerlegt (Lektion 47).
- Bot T+W+U (Trend-Ensemble long + CME-Wochenende mitgehen + 21-23 UTC): Korrelationen 0,0-0,2; V3 CAGR 93 %, MaxDD -39 %, Sharpe 1,49 vs. einzeln 0,64-1,22.
  Robust ueber Haelften, doppelte Kosten, 36 Gewichtsmischungen. Schwaeche: Seitwaertsjahre (2025 -12 %, 2026 -4 %), Monatsrenditen schief (Mittel 6,9 %, Median 0,9 %).
- Eigene Fehler: (1) DataFrame aus Series + neuer Index = alles NaN; (2) Uhrzeit-Maske vs. Positions-Semantik um 1 h verschoben; (3) Bot haette ohne frischen Tick
  Serverzeit = UTC angenommen. Immer: Semantik "Position gilt ab wann" explizit pruefen; Zeitversatz nie still auf 0 setzen.
  → **Lektion 157: Bei BTC entsteht Qualitaet durch das Buendeln unkorrelierter, einzeln bestandener Bausteine (keine Auswahl, Gleichgewichte). Kosten entscheiden,
  welche Bausteine leben (U nur < 4 Bp). Monatliche Auszahlungen in Hoehe von 2.000-3.000 EUR brauchen ~30-90 kEUR Kapital - Hebel ersetzt kein Kapital.**

---
## Lektion 158 (25.11.2026) – LuxAlgo-ICT und Malaysian SnR: nur der Breaker traegt; CFD-Ersatz taugt nicht fuer enge 1-Min-Stops (r560-r564)
- Ersatzdaten (Nasdaq-100-CFD 1-Min) bewegen sich wie MNQ (Korrelation 0,92), aber bei ICT-Setups mit engen Stops gehen 19 % der Trades anders aus
  (gleiche Trades PF 2,45 echt vs. 1,16 Ersatz). Fuer Mikro-Setups braucht es echte Futures-Daten; Familien-Aussagen sind trotzdem moeglich.
- LuxAlgo ICT Concepts (Standardwerte, 300 Varianten): MSS+FVG, IFVG, ORB+FVG, OB-Retest verlieren; nur Breaker-Retest (5m, NY-Vormittag, Swing-Stop) schlaegt die Gegenrichtung
  in allen Nachbarn (PF 1,07-1,16 vs. 0,83-0,85), 6-7/7 Jahre. Enge Stops an der Zonenkante verlieren immer (Kosten 1,74 Pkt).
- Malaysian SnR von 1h/4h/Tag: weder als Abpraller noch als Flip-Retest noch als Filter ein Vorteil; Storyline-Effekte widersprechen sich je Zeitebene (= Zufall).
  → **Lektion 158: Bestaetigt Lektion 25 auf neuen Jahren (2020-21) und neuem Indikator: nicht die Zone handeln, sondern ihr Scheitern (Breaker). Zusatzfilter aus
  hoeheren Zeitebenen (MSNR) verbessern nichts. Ein Indikator ohne feste Einstiegsregeln ist kein Handelssystem.**

---
## Lektion 159 (25.11.2026) – Testmaschinen selbst testen: 8 Logikfehler, davon einer, der die Gegenprobe systematisch benachteiligte
- Ohne eigenes Testprogramm haetten die v1-Ergebnisse die Strategie zu gut und die Kontrolle zu schlecht aussehen lassen (Gegen-Stop durch Extrem VOR der Fuellung,
  Limit-Fuellung bei exakter Beruehrung). Nach der Korrektur stieg der Median-PF der Gegenrichtung (Ersatzdaten) von 0,80 auf 0,90 - der Abstand schrumpfte.
- Vorgehen, das funktioniert: (1) Handrechnungen fuer Randfaelle, (2) zweiter, unabhaengig geschriebener Simulator - Trade fuer Trade identisch, (3) Abschneide-Test
  gegen Vorgriff, (4) Indikator gegen unabhaengige Rechnung, (5) Zufalls-Einstiege muessen genau die Kosten verlieren.
  → **Lektion 159: Jede neue Backtest-Maschine bekommt vor der ersten Auswertung ein Testprogramm mit diesen 5 Pruefungen. Kontrollen (Gegenrichtung) muessen
  exakt dieselbe Ausfuehrungslogik haben wie die Strategie - sonst misst man die Asymmetrie der Maschine, nicht die Kante.**

---
## Lektion 160 (25.11.2026) – Ueber 16 Jahre geprueft: Was 2019-26 glaenzt, ist oft ein Regime-Effekt (r565, r567)
- Vorab festgelegte Aussertests auf NQ 2010-2018: Breaker (2019-26 PF 1,2) -> 1,04-1,07; ORB30 (1,15) -> 0,90-0,94; 80-%-Regel (1,23-1,37) -> 1,03-1,07.
  Einziger Ueberlebender: Malaysian-SnR-Tageslevel-DURCHBRUCH (1,13-1,27, 8/9 Jahre bei kursproportionalen Kosten).
- Zwei Mess-Fallen: (1) feste Punktkosten benachteiligen Jahre mit niedrigem Kurs -> Kosten/R-Grenzen kursproportional; (2) rueckwaerts angepasste Futures-Kurse
  sind fuer Prozent-Rechnungen (Klassenbreite, Kostenfaktor) falsch -> dafuer immer den Rohkurs nehmen; fuer Punkt-Differenzen ist die Anpassung richtig.
  → **Lektion 160: Ein Kandidat zaehlt erst, wenn er auch 2010-2018 (andere Marktphase, vor MNQ) mit kursproportionalen Kosten traegt. Die meisten MNQ-Kanten
  der letzten Jahre tun das nicht.**

---
## Lektion 161 (25.11.2026) – PF 2,5 bei > 2 Trades/Tag gibt es auf MNQ-Ticks nicht (r570)
- 270 Orderflow-Varianten x 2 Richtungen auf 197 Tagen echter MNQ-Trades, Tick-genau ausgefuehrt: kein einziger PF > 1,05 bei >= 2 Trades/Tag; Median 0,67.
  Zufalls-Einstiege verlieren genau die Kosten (brutto -0,08) - die Maschine ist fair, der Markt gibt im Kurzfristbereich nichts her.
  → **Lektion 161: Hohe Trefferzahl und hoher PF schliessen sich bei MNQ mit 1,74 Pkt Kosten je Trade aus. Robuste Kanten (z. B. Malaysian-SnR-Tagesdurchbruch,
  PF 1,2-1,6) handeln selten (~0,3/Tag). Mehr Trades nur durch Buendeln mehrerer unabhaengiger seltener Kanten, nicht durch Hochfrequenz-Signale.**

---
## Lektion 162 (25.11.2026) – 228 weitere Indikatoren/Strategien: keine neue robuste Kante, nur ein kleiner echter Effekt (r573, r574)
- r573: 127 TA-Lib-Signale (inkl. 61 Kerzenmuster) x 2 Zeitebenen x 2 Ziele = 508 Varianten: 0 bestehen "mit"; 4 "gegen" (Oszillator-Fortsetzung) halten die
  vorab festgelegte Nachbarschaftspruefung nicht (24 % statt 50 %). r574: 101 Regel-Strategien: 12 "mit" vs. 3 "gegen" bestehen - die 12 sind eine Familie
  (Intraday-Momentum am Vormittag). Familien-Pruefung 560 Nachbarn: 27 %, Median 0,99 -> nicht robust; S&P-Aussertest der besten Teilfamilie: 43 %, Median 1,04-1,08.
- Was echt ist: "Tagesrichtung bis 10:00-11:30 folgen" ist auf Nasdaq UND S&P brutto positiv (Gegenrichtung 0,86-0,89), auch auf der Short-Seite (kein reiner Drift).
  Netto bleibt aber nur PF ~1,05 - nach Schlupf-Streuung nicht handelbar und deutlich schwaecher als der Malaysian-SnR-Tagesdurchbruch.
  → **Lektion 162: Wenn in einer grossen Suche eine ganze Familie oben steht, ist das ein Hinweis auf einen echten Effekt - aber die Einzel-Bestwerte (PF 1,2-1,3)
  ueberschaetzen ihn. Die ehrliche Groesse ist der Familien-Median (hier ~1,05), und erst ein fremder Markt zeigt, ob er traegt.**

---
## Lektion 163 (25.11.2026) – MFFU Builder 50K: 2.000 $ jeden Monat ist mit den Kontoregeln praktisch unerreichbar (r575)
- 2.000 $ an den Trader = 2.500 $ brutto pro Monat, bei nur 2.000 $ nachlaufendem Verlustlimit und nur EINEM erlaubten Funded-Konto. Das verlangt eine Jahres-
  Sharpe von etwa 6 (sonst reisst das Konto meist innerhalb eines Jahres). Die besten 16-Jahre-Kanten liegen bei 0,8-1,0.
- Simuliert (12-Monats-Fenster 2010-2025): Monate mit >= 2.000 $ Auszahlung 0-1 %, nie 12 von 12. Realistisch: ein paar Auszahlungen im Jahr, Median-Netto
  je nach Strom -1.400 $ bis +1.500 $ - und das Beste davon nur mit der unbestaetigten Momentum-Variante.
  → **Lektion 163: Erst rechnen, was das Ziel an Strategie-Qualitaet verlangt (Sharpe gegen Verlustlimit), dann suchen. Bei Prop-Konten entscheidet das
  Verhaeltnis Monatsziel : Verlustlimit; 1,25 : 1 pro Monat ist nur mit Ausnahme-Kanten zu halten.**

---
## Lektion 164 (25.11.2026) – Sitzungs-Eroeffnungen: das Volumen ist um 09:30, eine Kante nicht; Abschneide-Tests muessen INNERHALB des Tages schneiden (r576, test_neu)
- Volumen: 12-14 % des Tagesvolumens in den ersten 30 Min nach 09:30 NY; Asien/Europa < 1 %. 420 vorab festgelegte Eroeffnungs-Strategien: 2 "mit" / 1 "gegen"
  bestehen (Zufall); nachts verlieren sie, weil Kosten (1,99 Pkt) gegen kleine Spannen gross sind; 09:30/10:00 im Median PF ~1,0. Der beste Treffer
  (Vorlauf vor 09:30 faden) haelt die Nachbarschaft nicht (29 %).
- Pruefprogramm: Ein Abschneide-Test, der mittags schneidet, findet KEIN Zukunftswissen auf Tagesebene, wenn unvollstaendige Tage verworfen werden.
  Erst der Schnitt um 15:00 (Tag bleibt drin) fand zwei eigene Fehler (Tagesschluss bzw. naechste Datenzeile benutzt). Gegenprobe mit absichtlich falscher Regel
  beweist, dass der Test greift.
  → **Lektion 164: Jeder Zukunfts-Test braucht (a) einen Schnitt an der Stelle, an der der Fehler sitzen kann (innerhalb des Tages, nicht nur zwischen Tagen),
  und (b) eine Gegenprobe mit eingebautem Fehler. Sonst beweist "0 Fehler" nichts.**

---
## Lektion 165 (25.11.2026) – FVG-Kante mit Level-Ziel: bester Kandidat seit MSNR, aber knapp nicht robust; Orderflow hilft nicht (r578-r580)
- "Limit an der nahen FVG-Kante, Ziel = naechstes MSNR-/Volumen-Level" besteht auf 5-30 Min in allen drei Zeitraeumen (15 von 464, Gegenrichtung 0), die
  Nachbarschaft haelt mit 49 % knapp nicht (Soll 50 %). Minutenmodell = Tick-Ausfuehrung. Rein auf Ticks (169 Tage) bleibt 10 Min positiv (PF 1,2-1,3).
- 1-3-Minuten-FVGs verlieren klar (Kosten gegen kleine Stops). Volumenprofil-Level sind als Ziel schwaecher als MSNR-Level.
- Orderflow an der FVG (Delta, Grossauftraege) trennt gute und schlechte Trades nicht - auch nicht mit fairen Drittel-Gruppen und Pruefung ausserhalb.
  → **Lektion 165: Ein Filter braucht ausgeglichene Gruppen (Quantile statt Bauchschwellen) und eine Pruefung ausserhalb der Grenzbildung. Feste Schwellen,
  die 95 % der Faelle in eine Gruppe werfen, erzeugen PF-Fantasiewerte aus 5-20 Trades.**

---
## Lektion 166 (25.11.2026) – Fuer Prop-Konten in R messen, nicht in Punkten (r581)
- Mit festem Dollar-Risiko je Trade bekommt ein Trade mit 8-Punkte-Stop doppelt so viele Kontrakte wie einer mit 16 Punkten - die festen Kosten (1,74 Pkt je Kontrakt)
  fressen bei kleinen Stops einen viel groesseren Anteil des R. FVG-Kante 10m: PF in Punkten 1,14-1,30, in R nur 1,10; FVG 2R: Punkte 1,07, R 0,98.
- MFFU Builder 50K mit der besten Mischung (FVG-Kante + MSNR-Durchbruch): ~+2.500 $/Jahr Median, Auszahlung in 17-20 % der Monate, 2.000 $ nur in 3-4 % der Monate.
  → **Lektion 166: Die Bewertung muss zur spaeteren Positionsgroesse passen. Wer mit festem Risiko handelt, muss den PF der R-Vielfachen nach Kosten pruefen;
  ein Punkte-PF ueber 1,1 kann in R bei 1,0 liegen.**

---
## Lektion 167 (25.11.2026) – Eigene Tick-Indikatoren: Grossauftrags-Fluss sieht gut aus, haelt aber nicht in allen Bloecken (r582, r583)
- Auf 245 Tick-Tagen: Orderflow erklaert 2/3 der gleichzeitigen Kursbewegung, sagt die Zukunft aber nur schwach voraus (IC <= 0,08, bei ueberlappenden Horizonten
  nahe Zufall). Vier vorab festgelegte Strategien: Testblock positiv (PF 1,12-1,61), Block 0 aber negativ (0,80-0,95) -> nicht bestaetigt.
  → **Lektion 167: Bei nur 3 Datenbloecken entscheidet ein schlechter Block. Ein "funktioniert in 2 von 3" ist eine Hypothese, kein Ergebnis; den Testblock darf man
  danach nicht zum Nachjustieren nutzen. Neue, unberuehrte Daten sind der einzige faire Richter.**

---
## Lektion 168 (25.11.2026) – Frische Tick-Daten widerlegen die eigenen Orderflow-Strategien; Parallel-Downloads kosten Konten (r584)
- T1 Grossauftrags-Fluss und T3 Absorption (aus 2 Bloecken entwickelt, im 3. Block positiv) auf 314 neuen, nie gesehenen Tick-Tagen: PF 1,00/0,77 bzw. 1,20/0,92.
  Der Test-Block-Erfolg in r583 war Glueck/Phase. Die FVG-Kante mit 4h-MSNR-Ziel bleibt auf Ticks positiv (1,37/1,12), ist aber kein echter Aussertest.
- Drittes Databento-Konto gesperrt, wieder direkt nach 4 parallelen Downloads; eigener Waechter-Fehlalarm ("403" in einer Trade-Zahl) fuehrte zu einer halb
  geschriebenen Datei, die beim Neustart als "vorhanden" galt.
  → **Lektion 168: (1) Nur frische, unberuehrte Daten entscheiden - und sie entscheiden oft dagegen. (2) Dateien immer atomar schreiben (tmp + umbenennen),
  Fehlerfilter mit Fortschrittszeilen testen, und bei Datenanbietern nie parallel laden - drei gesperrte Konten sind der Beweis.**

---
## Lektion 169 (25.11.2026) – Fremde Strategien hart pruefen: TradingView-Mini-Stops sind Fantasie, eine veroeffentlichte Idee haelt (r585-r588)
- Malaysian SnR mit 3-Tick-Stop: TradingView PF 2,8, auf echten Ticks PF 0,29 bei 1 % Treffern - auf Kerzen muss TV raten, ob Stop oder Ziel zuerst kam.
- V3 Noise-Area (Zarattini/Aziz/Barbon, veroeffentlicht) besteht als erste Fremd-Strategie alles: 16 J. PF 1,25-1,36, 54/54 Nachbarn >= 1,05, Long und Short.
  Aber Sharpe 0,86 - fuer ein Prop-Konto mit 2.000 $ Verlustgrenze und Ziel 2.000 $/Monat zu schwankend.
- Eigener Fehler: "Tag hat >= 300 Minuten / eine 16:00-Kerze" vor dem Einstieg zu pruefen ist Zukunftswissen; und ein ps|grep-Stopp mit dem Dateinamen im eigenen
  Befehlstext beendete die eigene Shell.
  → **Lektion 169: Mini-Stops (wenige Ticks) nur auf Ticks bewerten. Veroeffentlichte, einfache Ideen mit eigener Logik (Rauschband + Trailing) halten eher als
  nachtraeglich gefundene Parameter-Kombinationen - Robustheit ist aber nicht gleich Prop-Tauglichkeit (Sharpe entscheidet).**

## Lektion 170 (25.11.2026) – 10 Konten = 10-facher Gewinn, aber nicht 10-fach glatter; die Gebuehrenart entscheidet (r590)
- Gleiche Trades auf 10 Konten: Gewinn genau x10 (Selbsttest), Risiko auch x10 - und alle Konten zahlen an denselben Tagen aus (weiter nur 18 % der Monate).
- 70 $ einmalig statt 107 $/Monat macht aus einem knapp positiven Konto (r589 ~2-2,6 Tsd./Jahr) ~3,1 Tsd./Jahr; die Evaluationsdauer kostet beim Abo am meisten.
- Schneeball (Gewinne in neue Konten) ist schlechter als gleich alle zu kaufen, wenn das Startgeld da ist - Zeit mit wenigen Konten ist verlorene Rendite.
- Grenze ist nicht die Mathematik, sondern die Firma: Konto-Hoechstzahl je Firma, Zusammenlegung im Live-Stadium, eigene Regeln je Firma.
- Eigener Fehler: Code per Textsuche ausschneiden - der Suchtext kam frueher schon vor. → Ausschnitte ab einem eindeutigen Anker, jede Ersetzung mit assert.
  → **Lektion 170: Mehr Konten skalieren den Erwartungswert, nicht die Gleichmaessigkeit. Glatter wird es nur mit verschiedenen (unkorrelierten) Strategien
  oder versetzten Starts je Konto. Vor dem Skalieren die Konto-Hoechstzahlen und Live-Regeln jeder Firma pruefen.**

## Lektion 171 (25.11.2026) – Der Auftragsfluss im MNQ ist in Sekunden eingepreist; ein t-Wert von 2 in einem Jahr ist kein Fund (r591/r592)
- Wer kauft? Meist 1-9-Lot-Auftraege; Grossauftraege laufen der Bewegung hinterher (Stops), danach kaum Weiterlauf. Kleinauftraege stehen gleichzeitig falsch.
- Was sagt der Fluss voraus? Fuer 15 Min praktisch nichts (R2 0,1 %) - in Uebereinstimmung mit r582-r584.
- Der einzige auffaellige Effekt (Level-Bruch mit Volumen, t ~2) hielt weder im Tick-Jahr 2 (PF 0,72) noch in 16 Jahren (0,92-0,98, Nachbarn 0 %).
  Er stammte aus ~6 Tabellen mit ~100 Zellen in EINEM Jahr - dort sind mehrere t ~2 zu erwarten.
- Gut war das Verfahren: Jahr 2 gesperrt, Regel vorab committet, Minuten-Fassung gegen Tick-Fassung geprueft, 16 Jahre + Nachbarn. Es hat den Zufall sauber entlarvt.
  → **Lektion 171: Aus einem Jahr Tickdaten nur Regeln bauen, deren Effekt t >= 3 hat oder schon in mehrjaehrigen Minutendaten sichtbar ist. Reiner Trade-Fluss
  (ohne Orderbuch) liefert im MNQ keinen handelbaren Vorsprung auf Minuten-Sicht; Robustes kam bisher nur aus einfachen Preis-Strukturen (V3-Rauschband, MSNR-Bruch).**

## Lektion 172 (25.11.2026) – Breite Suche mit sauberem Ablauf findet vor allem: nichts Neues (r593-r595)
- 103 neue Regeln in 3 Runden (Tick-Fluss + Preis/Volumen), Sieb -> vorab festgelegter Test: 0 voll bestaetigt. Unter Zufall erwartete Zahl gelockerter Zulassungen
  (6 + 2) und Test-Treffer (3 von 6 im Tick-Jahr 2, 0 von 2 auf MNQ) passt zu "keine Kante".
- Testdaten sind endlich: Tick-Jahr 2 und MNQ 2019-26 sind jetzt mehrfach benutzt. Weitere Runden darauf verlieren Aussagekraft.
  → **Lektion 172: Wenn breite, saubere Suche nichts findet, lohnt eher die Verbesserung robuster Kerne (Ensemble, Volatilitaets-Steuerung, Kombination) als
  die naechste Signal-Runde. Neue Signal-Runden brauchen neue, unbenutzte Daten (z. B. aeltere Tickjahre).**

## Lektion 173 (25.11.2026) – Ensemble und Volatilitaets-Steuerung glaetten, verbessern V3/MSNR aber nicht verlaesslich (r596)
- Beides verbessert 2010-18 und senkt Extremverluste, verschlechtert aber 2019-26. Die einfache Mischung V3 + MSNR (Sharpe 1,05) bleibt der beste robuste Kern.
  → **Lektion 173: "Verbesserungen", die nur in einem Zeitraum helfen, sind Anpassung. Fuer ein Prop-Konto kann Vol-Steuerung trotzdem sinnvoll sein (kleinere
  Tagesverluste vs. Tagesverlustgrenze) - das ist eine Risiko-, keine Ertragsentscheidung.**

## Lektion 174 (25.11.2026) – Nur auf Ticks: rund 1.200 Varianten, ein roter Faden (r597/r598)
- Gleiche Messlatte fuer alles (Tick-Ausfuehrung, strenge Kosten, 4 Halbjahre, Gegenrichtung als Zufalls-Eichung). Die meisten alten Erfolge (Indikatoren, Muster)
  bestehen auf Ticks nur auf Zufallsniveau. Was haelt, ist Eroeffnungs-Momentum - und es zeigt sich aus mehreren unabhaengigen Blickwinkeln.
- Punkte vs. R entscheidet erneut: FVG sieht in Punkten stark aus (PF bis 1,8), in R oft schwach (1,03-1,27, Halbjahre < 1).
  → **Lektion 174: Ein Effekt ist glaubwuerdiger, wenn verschiedene Messungen (Preis, Fluss, Grossauftraege, Footprint) dieselbe Richtung zeigen. Ohne frische
  Daten bleibt der Forward-Test der einzige echte Test.**

## Lektion 175 (25.11.2026) – "In beiden Jahren besser" ist eine schwache Huerde; Tagessperren bergen Zukunftswissen (r602)
- Unter Zufall verbessert eine wirkungslose Aenderung beide Jahre mit ~25 % Wahrscheinlichkeit -> bei 16 Aenderungen ~4 Zufallstreffer. Deshalb Nachbarn pruefen:
  B-Ende 11-14 Uhr glatt besser (echt), Tagessperre nur bei 600 $ (zweifelhaft).
- Eigener Fehler: Tagessperre im Test addierte das Endergebnis eines noch OFFENEN Trades -> zukuenftiges Wissen. Sperren nur mit bis dahin geschlossenen Trades rechnen.
  → **Lektion 175: Jede Regel, die auf "Tagesstand" reagiert, nur mit dem zu diesem Zeitpunkt bekannten Stand pruefen. Verbesserungen nur uebernehmen, wenn auch die
  Nachbarwerte helfen.**

## Lektion 176 (25.11.2026) – Was auf den 2 Tick-Jahren glaenzt, ist ueber 16 Jahre oft nur knapp positiv (r604c)
- Kern-Bot (auf den Tick-Jahren ausgewaehlt, PF dort 1,54): 16 Jahre PF 1,07 / 1,08 / 1,36; die besten Jahre sind genau die Auswahl-Jahre 2025/26.
- Die Richtung stimmt (in allen Zeitraeumen > 1, Fassung-5-Aenderungen helfen auch frueher), die Groesse nicht: langfristig ~300 $/Monat statt ~2.700 $ bei 3 MNQ.
  → **Lektion 176: Erwartung immer am laengsten verfuegbaren Zeitraum festmachen, nicht an den Jahren, auf denen gesucht wurde. "Live die Haelfte" war fuer den
  Kern-Bot noch zu optimistisch, wenn das Marktumfeld von 2025/26 nicht anhaelt.**

## Lektion 177 (25.11.2026) – Was in 3 Entwicklungsjahren klar hilft, kann in den 3 Testjahren schaden (r606)
- Nur 2021-heute (Nutzer). 26 vorab festgelegte Aenderungen an Fassung 5, Entwicklung 2021-23: Ziel 3R (+2,5R als Nachbar) und Trendfilter 20 Tage bestehen,
  zusammen Sharpe 1,57 statt 1,13, PF 1,47 statt 1,20. Einmaliger Test 2024-26: Sharpe 1,51 statt 2,14, 1.138 statt 2.039 $/Monat, nur 2024 besser -> NICHT verbessert.
- Diagnose: einzeln ebenfalls schlechter (Ziel 3R Sharpe 1,77, Trendfilter 1,77 vs 2,14). Der Trendfilter halbiert die Trades; 2025/26 lief der Impuls auch gegen
  den 20-Tage-Trend weiter. Fassung 5 bleibt unveraendert.
  → **Lektion 177: Ein Filter, der in ruhigen Jahren die Qualitaet hebt, kostet in starken Jahren die halbe Menge. Ohne getrennten Test haette ich ihn eingebaut.**

## Lektion 178 (25.11.2026) – Drei komplett andere Ansaetze, alle sauber vorab festgelegt, keiner besteht (r607-r609, nur 2021-heute)
- r607 Lernmodell (Gradient Boosting, 24 Vergangenheits-Merkmale, Ziel = naechste 15/30/60 Min): Trefferquote 50-52 %, keine der 9 Einstellungen PF >= 1,05 in beiden
  Pruefjahren (2022, 2023) -> kein Test. Selbsttest 300/300 Merkmale identisch mit Rohminuten.
- r608 8:30-Datentage (live per Volumen erkannt, 8:30-Minute >= 5x Mittel 8:00-8:29): Entwicklung "erste Minute ausfaden, bis 15:55" PF 1,57 (alle Jahre >= 1,16,
  Nachbarn 1,51/1,28); Test 2024-26 PF 1,13 (< 1,15), 2024 Verlust -> NICHT bestanden. Positiv, aber zu schwach/unregelmaessig.
- r609 Uhrzeit-Muster (Halbstunden-Richtung der letzten N Tage/Wochentage): 14/14 Varianten PF 0,84-0,92 schon in der Entwicklung; vor Kosten leicht GEGENlaeufig.
  → **Lektion 178: MNQ intraday ist nach Kosten fast effizient. Ohne festen Mechanismus (Eroeffnungs-Impuls, Vortages-Level) findet weder ein Lernmodell noch ein
  Kalender-/Uhrzeit-Muster etwas Handelbares. Ein Entwicklungs-PF von 1,57 auf 190 Trades schrumpft im Test auf 1,13 - typischer Schwund, Huerde richtig gesetzt.**

## Lektion 179 (26.11.2026) – Pyramiding ist bei Fassung 5 nur mehr Hebel, keine bessere Qualitaet (r612)
- 12 vorab festgelegte Varianten (Nachkauf bei +0,5/0,75/1R, Stop unveraendert/Break-even, +1/+3 MNQ), nur 2021-heute. Entwicklung 2021-23: nur "Stop unveraendert, +1 MNQ"
  besteht knapp (Sharpe 1,18 statt 1,13); Break-even-Varianten schaden deutlich (Sharpe 0,66-0,85). Test 2024-26 (k 1R, +1 MNQ): Sharpe 2,04 statt 2,14, PF 1,415 statt
  1,427, Rueckgang -9.011 statt -7.660 $, nur 2024 besser -> NICHT bestanden. Mehr $/Monat (+203) nur durch mehr Kontrakte.
  → **Lektion 179: Nachkaufen erhoeht Ertrag UND Risiko etwa im gleichen Mass; dieselbe Wirkung hat schlicht ein Kontrakt mehr. Fuer ein Prop-Konto mit 2.000 $
  Verlustlimit ist das eher schaedlich.**

## Lektion 180 (26.11.2026) – Ein guter BTC-Monat im MT5-Tester sagt nichts; ueber 6 Jahre ist der Kern-Bot auf BTC ~0 (r615)
- Nutzer testete den MT5-EA auf BTCUSD 11/2026: "+306.564" war in PIPS (Option "Gewinn in Pips"), real ~ +3.066 $ (3 BTC), 8 Trades, nur B (A durch Stop-Grenze 150 blockiert),
  7/8 Shorts in einem Monat mit BTC -20 %.
- r615 vorab festgelegt (Fassung 5 1:1 in ATR, Grenzen kursproportional 0,652 %, Kosten 0,04 %, eine Position), Binance BTCUSDT 1-Min 2021-01..2026-10, Selbsttest:
  derselbe Code trifft r606 auf MNQ exakt (1.411/1.161 Trades, 89.359 $). BTC: PF 1,01 (2021-23) / 1,12 (2024-26), 3/6 Jahre plus -> NICHT bestanden.
  Die MT5-Einstellung des Nutzers (Stop max. 150 $) ueber 6 Jahre: PF 1,00, +2 $/Monat je BTC. Nur-B 1,11/1,25 ist nachtraeglich gesehen (keine Auswahl).
  → **Lektion 180: Ein Tester-Monat mit 8 Trades ist Zufall plus Trend. Und die Kante des Kern-Bots ist MNQ-spezifisch (wie Lektion 22): auf BTC nach Kosten ~0.**

## Lektion 181 (26.11.2026) – Einstieg zum Kerzenschluss ist auf jedem Zeitrahmen schlechter als die Stop-Order (r618)
- Nutzer wollte den EA "auf dem Zeitrahmen, den ich einstelle" handeln lassen -> EA v1.20 Schalter "Nur zum Kerzenschluss". r618 (MNQ 2021-heute, eine Position):
  Standard 1 Min Stop-Order PF 1,225 / 1,429, Sharpe 1,25 / 2,18. Kerzenschluss M1/M2/M3/M5/M6/M10/M15/M30: PF 2021-23 0,98-1,12, 2024-26 1,12-1,47; KEIN Zeitrahmen
  in beiden Zeitraeumen gleichwertig (M2 2024-26 PF 1,467 aber Sharpe 2,10 und 2021-23 PF 1,00). Je groesser die Kerze, desto schlechter (M10-M30 PF 1,06-1,13 gesamt).
  → **Lektion 181: Beim Ausbruch zaehlt der Moment. Die Stop-Order nimmt ihn sofort; wer auf den Kerzenschluss wartet, steigt spaeter und schlechter ein und verpasst Tage.**

## Lektion 182 (26.11.2026) – Prop-Monte-Carlo nur so gut wie die Jahre, aus denen sie zieht (r620/r620b)
- LucidFlex 50K (Regeln aus dem Lucid-Hilfezentrum: EOD-MLL 2.000, Lock 52.100->50.100, Eval-Konsistenz 40 %, Auszahlung 5 Tage >= 150 $, 50 % bis 2.000, 90 %, 5 Ausz. -> live),
  Preis 150 $ (Annahme). MT5-Trades des Nutzers (Kerzenschluss M3, 2024-26, 6.672 Pkt): 3 MNQ Median +3.776 $/Jahr, P(>0) 86 %, 4,1 Auszahlungen, 7 Evals.
- Gegenprobe mit Backtest-Trades: Kerzenschluss M3 in 2021-23 -> Median -450 $/Jahr (P(>0) 27-37 %); Standard 1 Min Stop-Order 2021-23 -> +244..+1.166 (P(>0) 64-69 %).
  In 2024-26 sind beide gleich (~4.900 $ bei 3 MNQ).
  → **Lektion 182: Eine Monte-Carlo aus 3 guten Jahren verspricht zu viel. Immer auch die schwachen Jahre durchrechnen - dort trennt sich robust (Stop-Order) von zerbrechlich (Kerzenschluss).**

## Lektion 183 (26.11.2026) – BTC-Ticks: Mikrostruktur ist echt, aber 10x zu klein; nur der bekannte Kapitulations-Kauf traegt (r626-r628)
- r626 Ticks 2026-03..11 (238 Mio. Trades, Sekundenraster): Kaeuferdruck 10 s sagt die naechsten 10-60 s hochsignifikant voraus (t 15-39), aber nur 0,2-0,4 Bp je Seite.
  Staerkste Signale auf 15-60 Min (60-Min-Bewegung, Grosstrades netto -> Umkehr) 1-3 Bp Spanne oben/unten = unter den Kosten (~2 Bp Vantage). Volatilitaet: 13-15 UTC am hoechsten.
- r627 (Vorab-JSON 8d80c50, Entw. 2021-23 / Test 2024-26, 2 Bp): MNQ-A -> BTC PF 0,76 / 1,32 (Regimewechsel: erst seit 2024 positiv -> beobachten), MNQ-B -> BTC 0,89 / 1,09,
  beide 0,87 / 1,24, 60-Min-Extrem faden 0,93 / 0,98 -> nicht bestanden. Kapitulations-Kauf (z <= -4, 60 Min, bekannt aus r241) PF 1,45 / 1,28, Sharpe 1,58 / 1,04, 5/6 Jahre plus.
- r628 Pruefung: Nachbarn-Plateau (alle 12 Nachbarn PF > 1,09 beidseitig), Ticks 2026 PF 1,73 (78 Trades), 60 s Verzoegerung noch 1,38, Kosten bis 10 Bp > 1.
  ABER: ohne die besten 5 % Tage PF 0,99; schlechtester Trade -6,7 %; mit Notfall-Stop 3 % nur noch PF 1,12/1,10 (Sharpe 0,80/0,41); auch "nach Anstieg long" leicht positiv
  (Teil ist Long-Neigung). Korrelation zu MNQ F5 -0,05 -> als kleiner Zusatz glaettet er (Sharpe 1,69 -> 2,00 mit 0,3 BTC), ersetzt MNQ aber nicht.
  → **Lektion 183: Tick-Signale bei BTC sind statistisch echt, aber wirtschaftlich wertlos (Bruchteile eines Bp). Was traegt, sind seltene Extrem-Ereignisse
  (Kapitulation) - und die leben von wenigen Tagen und vertragen keinen engen Stop. Kein BTC-Ersatz fuer MNQ; hoechstens ein kleiner, unkorrelierter Zusatz.**

## Lektion 184 (26.11.2026) – Kapitulations-Kauf besteht den echten Aussertest 2017-18 (r629)
- Daten 2017-08..2018-12 neu (Binance, kostenlos, Pruefsummen ok; gespeichert im Datenrepo TruePicoSohn/BTC). Vorab-JSON 3b50129. Selbsttest: Code trifft r627 auf 2021-26 Trade fuer Trade.
- z <= -4 / 60 Min / kein Stop: 2017-08..2018-12 (nie gesehen) PF 1,73 (134 Trades), 2019-20 PF 1,27, gesamt 2017-20 PF 1,45 (4 Bp 1,42, 10 Bp 1,32), 4/4 Jahre plus -> BESTANDEN (auch streng).
- ABER ungleich verteilt: 2017 (Blase) PF 4,76 mit +232 Bp je Trade, 2018 (Baerenmarkt) PF 1,03. Ueber 10 Jahre: kein Jahr unter PF 0,99, Baerenjahre (2018, 2022) ~0.
  Ohne beste 5 % Tage PF 1,10. Schlechtester Trade -16,4 % (ohne Stop!). Mit Notfall-Stop 3 % PF 1,24. Kontrolle "nach Anstieg long" 2017-20 PF 0,90 -> hier keine blosse Long-Neigung.
  → **Lektion 184: Der Kapitulations-Kauf ist die erste BTC-Intraday-Regel, die einen nie gesehenen Zeitraum besteht. Er verdient in volatilen Phasen und steht im Baerenmarkt still,
  lebt aber von seltenen grossen Erholungen und hat ohne Stop extreme Einzelverluste -> nur klein und mit Notfall-Stop handeln.**

## Lektion 185 (26.11.2026) – Gold-Grid-Bot (EMA150/RSI5, Grid 1,50 $, Ziel 2,00 $, kein Stop, Equity-Boden): 100 % Gewinn-Stapel, trotzdem Verlust (r630)
- Daten: HistData XAUUSD-Ticks 2021-01..2026-11 (346 Mio. Ticks, echter Bid/Ask; Spread-Median 0,35 $ 2021-24, 0,60-0,66 $ 2025-26). Simulator tickgenau, Selbsttest ok.
- Standard (0,01 Lot, 2 Stufen, 10.000 $, Boden 8.000 $, Swap-Annahme L -5 %/S -1 %): 2.162 Stapel, ALLE mit Gewinn (Ø +3,37 $), Summe +7.294 $;
  aber 3x Boden (2025-04, 2026-01, 2026-03; -10.733 $), Swap -1.809 $ -> NETTO -5.249 $. 2021-24 nur ~+190 $/Jahr. Stapel haengen bis 421 Tage fest.
- Ohne Neustart: JEDER Start 2021..2026 endet am Boden (8.000 $), zwischen 04/2025 und 10/2026 (Short-Stapel gegen die Gold-Rally).
- Varianten: 3 Stufen -11.466 $, Martingale x2 -31.419 $, Lot 0,10 -135.661 $ (69x Boden). Nur Long +3.327 $ (= Gold-Aufwaertstrend, kein Grid-Vorteil), nur Short -5.502 $.
  Halber Spread +92 $ (1x Boden): Ergebnis haengt am Zeitpunkt einzelner Boden-Ereignisse.
  → **Lektion 185: Grid ohne Stop = viele kleine sichere Gewinne + seltener grosser Verlust. Die 100 % Trefferquote ist eine Illusion; ein Trend gegen den festhaengenden
  Stapel (Gold 2024-26) holt alles zurueck. Groessere Lots/Martingale beschleunigen nur den Ruin.**

## Lektion 186 (26.11.2026) – ORB-Preset des Nutzers (NQ 1m: Trigger 9:59:55, Stop 2,2 ATR / Ziel 0,3 ATR, 8 Min, relVol- und ATR-Regime-Filter) auf MNQ-TICKS (r631)
- REGEL ab jetzt (Nutzer 26.11.): **nur auf Ticks testen, bis der Nutzer wieder sein Okay gibt** (keine Minuten-Auswertungen berichten).
- Ticks 2024-11-25..2026-11-24 (Databento, 514 Tage): 182 Trades, 91,2 % Treffer (166 Ziel / 9 Stop / 7 Zeit), PF 1,15 bei 1,74 Pkt, 1,27 bei 1,2 Pkt, 1,42 bei 0,5 Pkt;
  6 MNQ +1.575 $ in 2 Jahren (64 $/Monat), max. Rueckgang -4.492 $. Jahr 1 PF 3,27, Jahr 2 PF 0,81. Bootstrap P(Summe < 0) 30 %.
- Gewinner Ø +6,0 Pkt, Verlierer Ø -54,5 Pkt (schlechtester -174,7 = -2.097 $ bei 6 MNQ); noetige Trefferquote 90,0 % vs. erreicht 91,2 % -> hauchduenn.
- Filter schaden: ohne Filter PF 1,33 (246 Trades); die von den Filtern abgelehnten Trades hatten PF 2,44.
  → **Lektion 186: Kleines Ziel + grosser Stop = hohe Trefferquote, aber die Kante liegt im Rauschen; ein einziger Stop frisst ~9 Gewinne. Preset-Filter (vermutlich
  auf NQ-Historie angepasst) helfen auf MNQ-Ticks nicht.**

## Lektion 187 (26.11.2026) – ORB verbessern auf MNQ-Ticks: 896 Varianten, keine traegt im Testjahr (r632)
- Vorab-JSON 78ec0f0; NUR Ticks (Sekundenraster aus allen Trades; Selbsttest: Preset 180 vs. 182 Trades exakt, Abweichung max. 0,25 Pkt). Entwicklung 12/24-11/25, Test 12/25-11/26.
- Raster: Range bis 9:35/9:45/10:00 x Einstieg (Momentaufnahme Range-Ende+5 s / 9:59:55 / 10:15; Stop-Order-Ausbruch bis 11/12 Uhr) x 8 Ausstiege x 4 Haltezeiten x Filter ja/nein.
- Gewaehlt (Nachbar-Sharpe): Preset ohne Zeitlimit (bis 15:55) - Entwicklung PF 4,51, TEST PF 0,87 / -1.151 $ (Preset -1.735 $) -> formal "besser", aber Verlust -> NICHT brauchbar.
- Nur 17 % aller Varianten im Testjahr PF > 1; Ausbruch per Stop-Order 3 %; Rangkorrelation Entwicklung/Test 0,29. Nur 2 von 896 in beiden Jahren PF >= 1,2 (Zufallsniveau);
  nachtraeglich auffaellig: Range 9:45, Momentaufnahme 9:59:55, Stop Gegenseite, Ziel 1R, bis 15:55, Preset-Filter (PF 1,76 / 1,28) -> nur mit neuen Daten pruefbar.
  → **Lektion 187: Das Preset passt auffaellig gut auf 2025 (vermutlich dort eingestellt) und scheitert 2026. Kein ORB-Umbau uebersteht das Testjahr; der Kern-Bot bleibt der Massstab.**

## Lektion 188 (26.11.2026) – Gold XAUUSD auf 6 Jahren Ticks: keine Intraday-Hypothese besteht, auch nicht ohne Spread (r633-r634b)
- r633 Marktbild (5-s-Raster aus 346 Mio. HistData-Ticks, Bid/Ask): Spread Median 0,34 $ (2021-23) / 0,52-0,60 $ (2024-26) = ~1,6-1,9 Bp; Stunden-Drift meist < 1 Bp;
  Folgerenditen nach grossen 15/60-Min-Bewegungen 0-4 Bp mit wechselndem Vorzeichen zwischen 2021-23 und 2024-26 -> nahe Zufallspfad.
  Eigener Fehler: erst Pandas-Falle (asi8 in Sekunden) -> Tabelle leer; behoben mit Sekunden direkt.
- r634 (Vorab-JSON 3389b33, Hypothesen aus frueheren Gold-Lektionen): Asien-Fehlausbruch ausfaden PF 0,73/0,69 (0/6 Jahre), Vortages-Fehlausbruch 0,96/0,71,
  Ausbruch mitgehen 0,87/1,20 (nur 2026 +13.059 $), London->NY Fortsetzung 0,82/1,47 (nur 2026), COMEX-Momentum 0,71/0,85, Asien-Drift long 0,76/1,09 -> alle durchgefallen.
- r634b ohne Spread (Brutto): Entwicklung 2021-23 bei allen PF 0,87-1,11 -> es gibt keine Brutto-Kante, die ein guenstigeres Konto retten koennte. Asien-Drift long 1,11/1,30 = Gold-Beta.
  → **Lektion 188: Die alte Gold-Regel "Fehlausbrueche kehren um" (Lektion 29) haelt auf echten Ticks 2021-26 nicht. Gold-Intraday ist 2021-23 ein Zufallspfad minus Spread;
  2024-26 tragen nur Trend-/Ausbruchs-Folger, und das fast ausschliesslich 2026 (Regime, keine Regel).**

## Lektion 189 (26.11.2026) – Grid-Bot-Code des Nutzers auf MNQ-Ticks: Endlosschleife nach dem Equity-Boden + Grid verliert (r635)
- Nachbau exakt nach Code (on_bar 1 Min aus Ticks, Fuellung erster Trade nach Kerzenschluss, nur eine Seite gleichzeitig, TP per Marktschliessung), Kosten 1,74 Pkt.
- CODE-FEHLER: nach dem Boden oeffnet der Bot neue Grids, der Waechter schliesst sie in der naechsten Kerze -> ~116.000 Schliessungen in 2 Jahren (Konto rechnerisch -384.669 $).
  Loesung: Merker "gestoppt" setzen und danach nicht mehr handeln.
- Bot stoppt am Boden: nach 141 Stapeln -2.007 $ (Boden in Jahr 1). Mit neuem 10k-Konto nach jedem Boden: Standard 1,5/2 Pkt 61x Boden, NETTO -125.709 $;
  ohne Kosten +30.201 $ (Kosten fressen die 2-Pkt-Ziele). Skaliert 12,5/17 -51.401 $ (27x Boden); 5/7 -26.800; 25/33 +19.163 (9x Boden); 50/67 -2.744 -> sprunghaft = Rauschen.
  Prop-tauglich (16:55 flat) ebenfalls negativ (-36.011 $ / -233.478 $).
  → **Lektion 189: Ein Equity-Boden ohne Handelsstopp ist schlimmer als keiner. Grid ohne Stop auf MNQ: viele kleine Gewinne, regelmaessig -2.000 $ am Boden; keine Einstellung traegt stabil.**
- Nachtrag r636 (50K-Konto, Nutzer): Normal 50K (Boden 40.000 $, ueber Nacht): Standard 1,5/2 -58.601 $ (6x Boden), kurs-skaliert 12,5/17 -39.940 $, 5/7 -18.672 $,
  25/33 +21.357 $ (2x Boden), 50/67 -10.028 $, 5 Stufen -69.004 $. Prop 50K (MLL 2.000 nachlaufend, 16:55 flat): Konto verloren 125x (Standard) bzw. 26-87x in 2 Jahren
  (Lebensdauer ~4-19 Handelstage), Handels-Sharpe -0,01..0,26 -> keine Auszahlungen zu erwarten. Wieder nur eine Einstellung positiv = Rauschen.
- Nachtrag r637 (Nutzer: Malaysian SnR "2.8PF" SL 3 / TP 200 Ticks mit 50K-Konto): MNQ-Ticks 11/2024-11/2026, 1 Kontrakt: 1-Min-Chart 12.150 Trades, 1 % Treffer, PF 0,29,
  50K -> 20.347 $ (0 von 25 Monaten im Plus); 5-Min-Chart PF 0,30, 50K -> 36.107 $. Prop 50K (MLL 2.000): 14 bzw. 6 Konten verloren, nie +3.000 $ erreicht. (= r586/Lektion 169)

## Lektion 190 (26.11.2026) – Malaysian SnR R&M optimiert (30 Varianten, nur Ticks): Auswahl faellt im Testjahr auf PF 1,01 (r638)
- Vorab-JSON abbd16b; r586-Motor Tick fuer Tick, 5-Min-Chart, 1 MNQ; Auswahl 12/24-11/25, Test 12/25-11/26.
- Gewaehlt: nur Continuation, SL hinter dem Extrem, Ziel Range-Extrem, alle Level: Auswahljahr PF 1,38 (+3.927 $), TEST PF 1,01 (+187 $) -> NICHT brauchbar.
- Muster ueber beide Jahre: Reversal an den Raendern verliert fast ueberall (PF 0,59-1,0); Continuation in der Mitte schwankt um PF 1,0-1,26 (Jahr 2: fresh-Level besser, Jahr 1: alle).
  Standard (beide, SL 100) PF 1,00 / 0,90. Nur 27 % der Varianten im Testjahr PF > 1, Rangkorrelation 0,44.
  → **Lektion 190: Auf MNQ laufen Brueche (Continuation), Umkehr am Rand verliert - wie Lektion 29. Die SnR-Continuation ist hoechstens Breakeven-Kandidat, kein Bot.**

## Lektion 191 (26.11.2026) – Fassung 5: groessere Kontogroesse lohnt nur mit mitskalierten Kontrakten (r639, nur Ticks)
- F5 auf MNQ-Ticks 11/2024-11/2026 (eine Position, Tagessperre 600 $ je 3 MNQ): 2.190 $/Monat Handelsergebnis bei 3 MNQ. LucidFlex-Regeln je Groesse aus dem Hilfezentrum.
- Immer 3 MNQ: 50K am besten (NETTO 2 J. +27.902 $ Trade-Ende / +16.095 voller Stop; MC-Median 8.025 / 2.510). 100K/150K weniger Brueche, aber Ziel 6.000/9.000 und
  Auszahlungsgrenzen 2.500/3.000 -> nicht mehr Geld (MC 5.548 / 3.771). 25K billig, aber bei vollem Stop MC-Median nur 375 $ (P 52 %).
- Mit Verlustgrenze skaliert (25K 2, 50K 3, 100K 4, 150K 7 MNQ): 150K/7 MNQ am staerksten (+70.822 $ Trade-Ende mit 1 Eval / +38.106 $ voller Stop; MC-Median 16.830 / 5.297,
  P(>0) 91/69 %, 5 %-Schlecht -1.440 / -5.175). 100K/4 MNQ wackelig (voller Stop -3.666 $ chronologisch).
  → **Lektion 191: Ein groesseres Konto bringt nur mehr, wenn die Kontrakte im gleichen Verhaeltnis zur Verlustgrenze wachsen (MLL/Kontrakt ~ 320-330 Pkt). Mit gleicher Groesse ist
  es nur ein teurerer Puffer mit hoeherem Ziel. Vorbehalte: nur 2 Jahre, Lucid schickt nach 5 Auszahlungen ins Live-Konto (hier: Funded bleibt Funded).**

## Lektion 192 (26.11.2026) – Gold: F5-Uebertragung und ~1.000 Indikator-Varianten auf 6 Jahren Ticks - nicht besser als Muenzwurf (r640, r641)
- r640 F5-Logik auf Gold (Sitzungen NY 09:30 / COMEX 08:20 / London 03:00, Parameter unveraendert, echtes Bid/Ask): PF 0,69/0,99, 0,70/0,95, 1,03/0,97 -> nicht bestanden;
  mit MGC-Kosten nur ~1,0.
- r641 Bibliothek (Vorab b7e8709): 31 Signale (Trend, Umkehr, Ausbruch, Kerzen, 3 Kombis) x 5m/15m/1h/4h x 4 Filter x 2 Ausstiege = 992 Varianten, intraday (flat 16:55), Bid/Ask.
  Entwicklung bestanden 0,8 % (Muenze 2,1 %), voll bestanden 2 (Muenze-Erwartung 2,5), Top-10-Paket Test PF 1,07.
  Die zwei "Ueberlebenden" (1h EMA 20/50 + EMA200-Trend, 4h MACD + EMA200-Trend; PF ~1,3 in beiden Haelften) liegen genau auf Zufallsniveau.
  → **Lektion 192: Auf Gold gibt es 2021-26 intraday keinen Baustein, der Fassung 5 aehnelt - die Trefferzahl entspricht dem Muenzwurf. MNQ bleibt der einzige belastbare Markt.**
- Nachtrag r642 (Nutzer: "die ueber 200 Indikatoren auch mitlaufen lassen"): TA-Lib-Bibliothek aus r302a (141 Regeln inkl. 61 Kerzenmuster) x 4 Zeitebenen x 4 Filter x 3 Ausstiege
  = 5.796 Varianten auf Gold-Ticks: Entwicklung bestanden 0,6 % (Muenze 2,9 %), voll bestanden 6 (Muenze-Erwartung 62,8), Top-10-Paket Test PF 0,93.
  r641 + r642 zusammen: 6.788 echte Varianten, 8 voll bestanden vs. ~51 bei Zufall. Auffaellig nur als Familie: Trendfolge auf 1h/4h MIT EMA200-Filter
  (4h Bollinger-Ausbruch, 4h MACD, 1h EMA 20/50; PF ~1,25-1,32 in beiden Haelften) - moeglicherweise Gold-Aufwaertstrend 2023-26; nur mit anderen Jahren pruefbar.

## Lektion 193 (26.11.2026) – Gold-Trendfolge: in 2021-26 echt besser als Zufall, im echten Aussertest 2013-2020 nicht (r643, r644)
- r643 (nur 2021-26): Trendfolge-Landschaft 1.080 Varianten, 22 % mit PF >= 1,1 in beiden Haelften vs. 12 % Muenze-mit-Trendfilter; Long und Short tragen.
  Auswahl mit Nachbar-Regel (30m EMA 20/50, EMA200, ruhig, Stop 1 ATR): Entw. PF 1,67 -> Test PF 1,56. Runde 25-$-Marken: kein Effekt (gleich verschobenen Marken).
- r644 ECHTER Aussertest (Gold-Ticks 2013-2020 neu geladen, nie gesehen): Auswahl PF 1,03 (3/8 Jahre, Baerenjahre 2013-15 PF 0,76) -> NICHT bestanden.
  Landschaft 2013-20: 9,5 % PF >= 1,1 vs. Muenze+Trend 8,8 %, Median-PF 0,88 vs. 0,90 -> kein Vorteil mehr. Der 2021-26-Effekt war ein Trendphasen-Effekt.
  Nachtraeglich auffaellig: 20 der 21 Varianten, die in ALLEN drei Zeitraeumen PF >= 1,1 haben, handeln nur in RUHIGEN Phasen (ATR14/ATR100 <= 1) - nur mit neuen Daten pruefbar.
  → **Lektion 193: Ohne echten Aussertest haette ich Gold-Trendfolge fuer echt gehalten (Auswahl bestand sogar 2024-26). Erst die nie gesehenen Jahre 2013-2020 zeigen:
  es war die Marktphase. Fuer jede Gold-Idee: mehrere Jahrzehnte-Phasen pruefen (Bullen- UND Baerenjahre).**

## Lektion 194 (26.11.2026) – Gold 2009-2012 (neu geladen): Familie "ruhige Phasen" verworfen, ein enger Trendfolge-Kern haelt aber in allen vier Zeitraeumen (r645)
- Vorab-JSON: Familie "Trendfolge nur in ruhigen Phasen" auf NIE gesehenen Ticks 2009-03..2012-12: Median-PF ruhig 0,98 vs. unruhig 1,02 -> VERWORFEN.
- Info-Teil: die 21 Varianten, die 2013-20, 2021-23 und 2024-26 je PF >= 1,1 hatten, auf 2009-12: 11 von 20 PF >= 1,1 (Median 1,14) vs. Grundrate 24 % / Muenze 16 %.
  Kern mit weitem Stop (2-3 ATR) + Ausstieg bei Gegensignal, EMA-Trendfilter, nur ruhige Phasen - PF in 2009-12 / 2013-20 / 2021-23 / 2024-26:
  30m EMA 20/50 + EMA200, Stop 2 ATR: 1,23 / 1,16 / 1,13 / 1,66; Stop 3 ATR: 1,55 / 1,08 / 1,47 / 1,38
  1h EMA 20/50 + EMA400, Stop 3 ATR: 1,53 / 1,16 / 1,39 / 1,38; 2h MACD + EMA400, Stop 3 ATR: 1,18 / 1,19 / 1,51 / 1,60
  Ertrag je 10 Unzen: ~130-800 $/Jahr (2009-20) bis 1.250-3.800 $/Jahr (2024-26, hoeherer Goldpreis). Enge Stops (1 ATR) und nachgezogener Stop 1,5 ATR scheitern.
  → **Lektion 194: Breite Familien halten nicht, ein enger Kern (Trendfolge mit langem Trendfilter, ruhige Phase, weiter Stop) besteht 4 Zeitraeume ueber 17,8 Jahre -
  bester Gold-Kandidat bisher, aber aus vielen Varianten nachtraeglich ausgewaehlt und duenn (PF 1,1-1,6, ~50 Trades/Jahr) -> Papier-Kandidat, kein fertiger Bot.**

## Lektion 195 (26.11.2026) – Gold 2009-2026 breite Suche: intraday Zufall, Asien-Drift echt aber zu klein, Tages-Trend nur mit Halten ueber Nacht (r646, r646b)
- Vorab b9c81ca, 5 Bloecke (2009-12/13-16/17-20/21-23/24-26), robust = PF >= 1,1 in >= 4/5 Bloecken.
- a Intraday (172 Signale x 30m/1h/4h x 3 Filter x 2 Ausstiege = 2.748): robust 6 (0,22 %) vs. Muenze 1,56 % (Erwartung 42,7) -> nicht besser als Zufall.
- c Sitzungen: Asien 18-02 NY steigt (Mitte) in 5/5 Bloecken, NY 08-12 faellt in 4/5 - fast der ganze Goldanstieg 2009-26 passierte nachts in Asien.
  Nach Kosten aber duenn: Long Asien je 1 MGC 2009-26 +19.169 $ mit MGC-Kosten (Sharpe 0,51, 5 Verlustjahre, 2025 allein +9.753 $), mit HistData-Spread -4.520 $.
  Vorab-Regel (netto mit Datenspread) -> nicht bestanden.
- b Swing (Tageskerzen, Swap): Trendregeln (Kurs/SMA200, SMA 20/100, Momentum 3-6 Monate) gesamt PF ~1,6-2,0, aber 2013-16 (Baerenmarkt) klar negativ und zu wenige Trades
  fuer das 30-Trades-je-Block-Kriterium (Kriterium passte nicht zu Swing; Kaufen-und-Halten-Kontrolle hatte einen Fehler: kein Trade gebucht).
- Datenbefund: HistData-Gold beginnt den Handelstag im Sommer ab 2014 erst um 19:00 NY (Feed in fester EST-Zeit) -> erste Asien-Stunde fehlt dann.
  → **Lektion 195: 17 Jahre Gold bestaetigen: intraday gibt es keine Indikator-Kante. Der einzige stabile Befund ist die Asien-Drift (steigt nachts) - zu klein fuer
  CFD-Spreads, mit Future-Kosten knapp positiv und schwankend.**

## Lektion 196 (26.11.2026) – Gold: Einstellungen des Trendfolge-Kerns + Hypothesen aus der Netzrecherche (r647, r647b)
- Vorab b589cef, Skript 1df11f7 (vor dem Lauf). Ticks 2009-03..2026-11, 5 Bloecke, robust = PF >= 1,1 in >= 4/5 Bloecken, Gesamt-PF >= 1,15, Stress +0,20 $/oz > 1.
- A Kern-Landschaft (30m/1h x EMA schnell 10-30 x langsam 40-80 x Trend-EMA 150-400 x ruhig ATR14/ATR100 0,8-1,1 x Stop 1,5-3 ATR = 2.560):
  robust 621 (24,3 %) vs. Muenze in Trend+ruhig 1/640 (0,2 %); Median-PF 1,21 vs. 1,005. Auch bei gleicher Trade-Zahl wie die Muenze ~21 % robust.
  Flaeche: ruhig 0,9 am besten (48 % robust), EMA schnell 20-30, 30m besser als 1h, Stop 2-3 ATR. -> Vorab-Urteil "echter Kern".
  ABER: die Familie wurde nachtraeglich auf denselben 17,8 Jahren gefunden (r643-r645) - die Landschaft zeigt Glaette, keinen Aussertest.
- Kern-Mitte (30m EMA 20/50, EMA200, ruhig <= 0,9, Stop 2,5 ATR) je 1 MGC: 746 Trades (0,8/Woche), Treffer 37 %, +11,7 $/Trade, PF 1,32, +8.752 $ in 17,7 J.,
  groesster Rueckgang 1.910 $; davon +4.166 $ allein 2026 (Goldpreis), 7 von 18 Jahren negativ; Short PF 1,54 traegt, Long PF 1,11. 1h-Mitte: PF 1,20, 2026 -1.314 $.
- B London-Fixing (Caminschi/Heaney): Drift vor dem PM-Fix (short 14:30-15:00) in 4/5 Bloecken richtig, aber ~0,07 $/oz je Tag << Kosten 0,22 -> alle 4 Regeln scheitern.
- C Monatswechsel: TOM-Tage in 4/5 Bloecken staerker, netto MGC nur 3/5 positiv -> nicht bestanden.
- D FOMC (Richtung der ersten 15 Min, Ausstieg 15:30): mit korrigierter Uhrzeit (bis 1/2013 14:15, PK-Termine 2011/12 12:30, ab 3/2013 14:00; vor dem Lauf korrigiert)
  PF 1,38, Placebo 0,82 -> formal bestanden; aber ohne die 3 besten Tage PF 1,07, ohne 5 PF 0,93, bis 2023 PF 1,00 - getragen von 2024-26-Ausreissern.
- E Asien long nur nach fallendem NY-Tag: formal bestanden (MGC 4/5 Bloecke, 2021-23 nur +1 $/oz), mit Datenspread 3/5 negativ.
  → **Lektion 196: Der Gold-Trendfolge-Kern ist in seiner Nachbarschaft glatt und weit ueber Zufall - die staerkste Gold-Spur bisher. Er bleibt nachtraeglich
  gefunden und duenn (+12 $/Trade je MGC, 7 Verlustjahre); FOMC/Asien bestehen nur formal und haengen an wenigen Tagen. Naechster ehrlicher Schritt: Aussertest
  auf einem anderen Markt (z. B. Silber 2021-26, Nutzer-Okay noetig) oder Papierhandel ab jetzt.**

## Lektion 197 (26.11.2026) – Gold-Kern uebertraegt sich nicht, Mechanismus nicht allgemein, Intraday-Momentum und Sitzungsfilter scheitern (r648)
- Vorab 68cffc2. A: identisches Kern-Raster (2.560) auf echten MNQ-Ticks 11/2024-11/2026: robust 9,5 % vs. Muenze in Trend+ruhig 28,3 % (Median-PF 1,02 vs. 1,17)
  -> uebertraegt sich NICHT; auf MNQ gewinnt schon der Zufallseinstieg in Trendrichtung (Aufwaertsdrift), das EMA-Kreuz ist schlechter als Zufall.
- B: andere Ausloeser in ruhiger Trendphase auf Gold (Donchian 10/20/40, MACD, RSI 50): 0/60 robust -> die Kante haengt am EMA-Kreuz selbst, kein allgemeiner Mechanismus.
- C: Intraday-Momentum (Gao u. a.) auf Gold: PF 0,80-0,86 mit MGC-Kosten, durchweg negativ.
- D: Sitzungsfilter (Long nur Asien, Short nur NY) verschlechtert den Kern: 9,6 % statt 24,3 % robust.
  → **Lektion 197: Der Gold-Kern ist eine enge, nicht uebertragbare Spur (nur EMA-Kreuz, nur Gold) - typisch fuer ein Suchartefakt trotz glatter Landschaft.
  Fuer echtes Vertrauen braucht er Daten, die nach seiner Festlegung entstehen (Papierhandel).**

## Lektion 198 (26.11.2026) – NEUER Gold-Befund: grosse Nachtbewegung setzt sich in der NY-Sitzung fort (r649 B, r650, r650b)
- r649 (Vorab 4390ebe, 4 neue Ideen-Klassen): Tagestrend intraday 0/48 robust, Wochenend-Luecke und Crabel NR4/NR7 + COMEX-Spanne scheitern.
  B "Nacht -> NY": wenn |Mitte(08:20) - Eroeffnung 18:00| > 0,5 x Tages-ATR20, Fortsetzung 08:20 -> 16:25: N 748, PF 1,28 (MGC), ALLE 5 Bloecke positiv,
  ueber Placebo-95 (1,20); Umkehr spiegelbildlich PF 0,73. k 1,0: PF 2,22 (N 87).
- r650 (Vorab 1a2f6e8) Umfeld 288 Varianten (Nachtbeginn 18/20/00 Uhr x Einstieg 08:20-10:00 x Ausstieg 12/14/16:25 x k 0,25-1,0 x Stop): 57 % robust
  (PF >= 1,15, >= 4/5 Bloecke, > Placebo-95), jede Einstellung mit robusten Varianten; klare Dosis-Wirkung: k 0,25 -> Median-PF 1,10, 0,5 -> 1,15, 0,75 -> 1,57, 1,0 -> 2,10.
  Beispiel Nacht ab 20:00, 08:20 -> 16:25, k 0,75: N 218, PF 2,32, Bloecke +150/+170/+96/+99/+884 $/oz.
- r650b Kontrolle: an bewegten Tagen faellt NY ohnehin ("immer Short" PF 1,26-1,77), ABER Fortsetzung schlaegt "immer Short" klar, und nach steigender Nacht
  verliert Short (PF 0,41-0,95) waehrend Long gewinnt (Nacht ab 20:00: PF 1,14/1,76/2,30 bei k 0,5/0,75/1,0) -> echte Fortsetzung + NY-Abwaertsdrift obendrauf.
- Uebertragung MNQ (Nacht 18:00 -> 09:30, Handel bis 15:55): k 0,5 PF 1,02 -> goldspezifisch. Datenspread statt MGC: PF 1,23 (k 0,5) - auch mit CFD-Kosten positiv.
- Schwaechen: wenige Trades (k 0,5: ~41/Jahr, k 0,75: ~12/Jahr); $ dominiert von 2026 (Goldpreis); alles auf denselben 17,8 Jahren (Klasse vorab, Umfeld danach).
  → **Lektion 198: Bester Gold-Befund aller Runden: vorab festgelegte Klasse, 5/5 Bloecke, breite Flaeche mit Dosis-Wirkung, Placebo und Asymmetrie-Kontrolle
  bestanden. Naechste Schritte: Bot-Regel festschreiben, Prop-Simulation mit risikobasierter MGC-Groesse, Papierhandel.**

## Lektion 199 (26.11.2026) – GNF effizienter: Nachtrichtung filtert den COMEX-Ausbruch stark, aber zu viel Schwankung fuer Prop-Konten (r651-r654)
- r651 GNF fest (20:00 -> 08:20, k 0,5, Stop 1 ATR, Ausstieg 16:25): 731 Trades (41/J.), PF 1,46, 55 % Treffer, +0,06 R/Trade, +2,5 R/Jahr, Rueckgang 7,9 R
  -> LucidFlex: viel zu langsam (Eval dauert Jahre).
- r652 weitere Sitzungsuebergaenge (Asien->London, London->NY ab 02:00, NY-Vormittag->Nachmittag, NY/Tag->Asien): 0/40 robust -> nur die GANZE Nacht -> NY traegt.
- r653 Vorab: COMEX-Eroeffnungsausbruch NUR in Nachtrichtung: 8/12 Varianten robust, GEGEN die Nachtrichtung 0/12 (PF 0,25-0,90) -> Filter wirkt klar.
  z. B. 08:20-08:35, k 0,5, Stop Spannenmitte: PF 1,72, 5/5 Bloecke, +0,71 R/Trade. GNF mit Stop 0,5 ATR: PF 1,57, 5/5, +4,8 R/Jahr.
- r654 GNF-ORB fest (k 0,5, alle 4 Varianten berichtet): +6,9 bis +13,0 R/Jahr (mit 0,20 $/oz Schlupf +4,8 bis +8,1), ABER Treffer 17-34 %, Rueckgang 19-49 R.
  LucidFlex (R 300 $ bei 50K, MLL ~6,7 R): Monte-Carlo 12 Monate P(>0) nur 0-5 %, Median = verlorene Eval-Gebuehren; chronologisch nur durch fruehe Glueckstraeger positiv.
  Lucid-Obergrenze laut Drittseiten 50K = 40 Micros (Skalierung im Funded 20/30/40), nicht von Lucid selbst bestaetigt.
  → **Lektion 199: Echte, gefilterte Kante (Nachtrichtung + Ausbruch) mit gutem R/Jahr - aber Ertrag/Rueckgang ~0,3-0,4 pro Jahr, also rund 10x schlechter als F5.
  Fuer Prop-Konten mit enger Verlustgrenze ungeeignet; hoechstens kleine Beimischung neben F5 oder eigenes Konto mit grossem Puffer. Papierhandel ab jetzt = einziger echter Aussertest.**

## Lektion 200 (26.11.2026) – Monte-Carlo mit Lots fuer GNF / GNF-ORB (r655)
- Auf heute skaliert (Gold 3.884 $, Tages-ATR20 90,5 $/oz; CFD-Kosten 0,82 $/oz = Median-Spread 2026 0,62 + Schlupf 0,20; MGC 0,42), 10.000 Pfade, Block-Bootstrap 20 Tage.
- Je 0,1 Lot (= 1 MGC), CFD, 12 Monate: GNF Stop 1 ATR Median +2.224 $, 5 % -2.513 $, P(Gewinn) 77 %, 95-%-Rueckgang 4.716 $ (Risiko je Trade 913 $!);
  ORB 08:35/Gegenseite +1.510 $, -1.397 $, 78 %, 2.387 $ (Risiko je Trade 118 $). 36 Monate: P(Gewinn) 85-94 %.
- Risiko 1 %/Trade (100K): Median-Rendite +4,4 % (GNF 0,5 ATR) bis +9,5 % (ORB 08:35/Gegenseite), 95-%-Rueckgang 8,5-23 %; 2 %: +8-17 %, aber P(Rueckgang >= 20 %) bis 71 % (ORB Mitte).
- Kleine Konten: GNF Stop 1 ATR braucht heute ~91 $ Risiko je 0,01 Lot -> bei 10K ist 0,5 % Risiko nicht darstellbar (Mindestlot erzwingt ~0,9 %).
  → **Lektion 200: Realistisch ~5-10 % Jahresrendite bei 1 % Risiko und ~10-20 % Rueckgang (95 %) - solide Beimischung, keine Goldgrube; Lots fuer 95-%-Rueckgang <= 10 %:
  50K ~0,10 Lot (GNF) bzw. 0,17-0,26 Lot (ORB).**

## Lektion 201 (26.11.2026) – F5 (MNQ) + Gold-Bot zusammen (r656)
- Gemeinsame 2 Jahre Ticks (11/2024-11/2026): Korrelation Tages-P&L F5 vs. GNF -0,05 (Tage mit beiden Trades -0,14), vs. ORB -0,04 / -0,16 -> leicht gegenlaeufig, gute Beimischung.
- Normales Konto, 12 Monate (10.000 Pfade): F5 allein (3 MNQ) Median +25.128 $, 5 % +9.599, 95-%-Rueckgang 8.592 $ (Median/Rueckgang 2,92).
  F5 + GNF 1 MGC: gemeinsamer Bootstrap (Gold 2024-26 stark) +30.262 / +13.691 / 7.073 (4,28); realistischer mit Gold aus 17,7 J. (heute skaliert, unabhaengig) +27.471 / +11.396 / 8.808 (3,12).
  F5 + ORB 2 MGC unabhaengig: +28.807 / +11.825 / 8.881 (3,24).
- LucidFlex MC 12 Monate: 50K Trade-Ende F5 allein Median 8.025 $, P(>0) 94 % -> mit GNF 1 MGC 11.272 $, 96 %; voller Stop 2.510/72 % -> 4.834/79 %;
  100K voller Stop chronologisch 10.589 -> 21.508 $. ABER 50K voller Stop chronologisch schlechter (16.095 -> 9.258 $, mehr geplatzte Evals durch offenes Gold-Risiko).
  ORB 2 MGC auf Lucid gemischt bis schlechter (50K voller Stop chronologisch -316 $).
  → **Lektion 201: Beide zusammen lohnt sich leicht: Gold haengt nicht an MNQ, bringt ~+2-5 Tsd. $/Jahr dazu und senkt die Schwankung kaum messbar.
  Auf Lucid lieber GNF mit 1 MGC (nicht ORB 2 MGC) und eher 100K/150K, weil auf 50K das zusaetzliche offene Risiko die Verlustgrenze oefter reisst.**

## Lektion 202 (26.11.2026) – Bestes Setup: 150K mit 7 MNQ (F5) + 2 MGC (GNF) (r657)
- F5 mit Kontrakten nach Verlustgrenze (50K 3 / 100K 4 / 150K 7 MNQ) allein vs. + GNF Stop 0,5 ATR (1 / 2 / 2 MGC), LucidFlex, 2 J. Ticks + MC 12 Monate.
- 150K: Trade-Ende MC-Median 16.830 -> 22.920 $, 5 % -1.440 -> -313 $, P(>0) 91 -> 95 %, chronologisch 70.822 -> 73.505 $ (1 Eval, 27/28 Auszahlungen);
  voller Stop MC-Median 5.297 -> 10.395 $, P(>0) 69 -> 77 %, chronologisch gleich (38.106 / 38.123 $).
- 100K: Trade-Ende 33.084 -> 45.870 $ (Evals 11 -> 4), voller Stop -3.666 -> +23.251 $; 50K: gemischt (voller Stop chronologisch schlechter).
  → **Lektion 202: Gold verbessert F5 auf jeder Kontogroesse im Monte-Carlo; am besten 150K mit 7 MNQ + 2 MGC GNF, danach 100K mit 4 MNQ + 2 MGC.
  Vorbehalt: Gold-Anteil in der Lucid-Rechnung aus den fuer Gold guten Jahren 2024-26; F5 nur 2 J. Ticks.**

## Lektion 203 (27.11.2026) – EIGENER DATENFEHLER: HistData-Gold-Zeiten im Sommer 1 h verschoben; GNF mit echten Zeiten schwaecher (r661)
- Fund durch den MT5-Strategietester-Bericht des Nutzers (Vantage Live, EA Gold_Nacht_GNF, 01/2024-11/2026, 0,1 Lot: 162 Trades, PF 1,94, +12.936).
  Vantage-Einstiegspreise passten im US-Winter zu meinem 08:20-Kurs, im Sommer aber zu meinem 09:20-Kurs.
- Ursache: HistData-XAUUSD-Etiketten sind NICHT festes EST (wie ich angenommen hatte). Sitzungsbeginn-Probe (Globex 18:00 NY):
  bis 2018 = New-Yorker Ortszeit MIT US-Sommerzeit, ab 2019 = London-Zeit - 5 h (EU-Sommerzeit). Meine Umrechnung "Etikett + 5 h" war in
  Sommermonaten 1 h zu spaet -> 3,9 von 6,2 Mio. Minuten betroffen. Alle Gold-Zeitfenster-Ergebnisse r633-r660 sind im Sommer um 1 h verschoben
  (mein "08:20" war dort echt 07:20 NY; Fruehere "Asien-Drift", London-Fix, FOMC, Sitzungs- und Kern-Ergebnisse muessen neu geprueft werden).
- Nach Korrektur (UTC - 1 h wenn [<=2018 und US-Sommerzeit] oder [>=2019 und EU-Sommerzeit]): Sitzungsbeginn liegt ganzjaehrig auf 18:00 NY;
  mein Backtest trifft den Vantage-Tester exakt: 160/160 Trades, gleiche Richtung 100 %, Einstieg |Diff| 0,12 $, PF 1,90 vs. 1,90, +12.401 vs. +12.402 $.
- ABER GNF 2009-2026 mit echten Zeiten: 798 Trades, PF 1,37 (vorher 1,50), Bloecke PF 1,06 / 1,11 / 1,22 / 0,96 / 1,90; je 0,1 Lot +392 / +700 / +1.435 / -272 / +12.401 $.
  -> "5/5 Bloecke positiv" gilt NICHT mehr; der Gewinn kommt fast ganz aus 2024-26 (sehr volatiles Gold).
  → **Lektion 203: Zeitzonen jeder Datenquelle an einem festen Marktereignis pruefen (Sitzungsbeginn), nie der Doku glauben. Ein unabhaengiger
  Broker-Test hat meinen Fehler aufgedeckt. GNF ist mit echten Zeiten ein Gold-2024-26-Effekt, ueber 17,7 J. nur duenn (PF 1,37).**

## Lektion 204 (27.11.2026) – Mit korrigierten Zeiten: Gold-Bot verbessert (Schwelle 0,75), ORB-Filter und Sitzungsbefunde schwaecher (r662, r663)
- r662 (Vorab 49933de, korrigierter Lader nacht/gold_lader_korr.py): GNF-Raster 1.920 Varianten, 51,9 % robust (PF >= 1,15, >= 4/5 Bloecke, > Placebo).
  Einstieg 07:20-08:20 gut (08:00 am besten, 74 %), 07:00 schlecht, ab 08:40 schwaecher; Schwelle entscheidet: k 0,25 -> 15 %, 0,5 -> 48 %, 0,75 -> 77 %, 1,0 -> 69 % robust.
  Im Umfeld Start 19-22 / Einstieg 07:20-08:20 / Ausstieg 15:25-16:25 / Stop 0,5: k 0,75 PF ~1,7-2,3 und meist 5/5 Bloecke, k 0,5 nur PF ~1,3-1,4.
  ORB mit Nachtfilter: nur noch 2/12 robust (frueher 8/12 - Zeitfehler). Sitzungsdrift: Asien steigt 4/5 (vorher 5/5), NY-Vormittag faellt nur 3/5.
- r663 GNF-0,75 (Zeiten wie bisher, nur Schwelle): 264 Trades (15/J.), Treffer 55 %, PF 2,07, Bloecke PF 3,43/1,48/1,34/1,27/2,67, groesster Rueckgang
  1.098 $ je 0,1 Lot (k 0,5: 2.308 $); die Tage 0,5-0,75 ATR bringen nach Kosten ~nichts. Vantage-Fills des Nutzers gefiltert: 60 Trades PF 2,68.
  Monte-Carlo je 0,1 Lot: Median +1.377 $, 5 % -1.434 $, 95-%-Rueckgang 2.484 $ (k 0,5: +1.658 / -2.949 / 4.577) -> doppelte Lots bei gleichem Risiko.
  Lucid 150K F5 7 MNQ + GNF-0,75 2 MGC: voller Stop MC-Median 11.343 $, P(>0) 80 % (F5 allein 5.297 $ / 69 %), Rueckgang 12.210 $ (F5 13.401 $).
- Alle 4 Gold-Bots auf 0,75 umgestellt und erneut gegen die Referenz geprueft (ATAS 266/266, MT5-Python 265/266). Datenrepo: histdata_echt_utc().
  → **Lektion 204: Die verbesserte Regel ist auf allen 5 Zeitbloecken positiv und halbiert den Rueckgang - aber die Schwelle wurde auf denselben
  Daten gewaehlt (Umfeld gleichmaessig, Zeiten unveraendert). Trend-Kern und weitere alte Gold-Befunde noch mit korrigierten Zeiten pruefen.**

## Lektion 205 (27.11.2026) – Virale "72 %-Trefferquote"-Regel (PropLens-Reel, 9:15-Range) auf MNQ-Ticks (r665)
- Reel: Range 09:15-09:30 NY, erste 15-Min-Kerze mit Schluss ausserhalb -> Einstieg, Stop anderes Kerzenende, Ziel 0,5 R (behauptet 72 %, PropLens selbst 67,1 %,
  PF 0,98, -9,4 R auf NQ-5-Min 2021-26) bzw. 2 R (+135 R, 5/6 Jahre). Vorab 8931c3a, Ticks 2024-11..2026-11 (514 Tage), Kosten 1,74 Pkt.
- Nachbau trifft die Reel-Zahlen in den gemeinsamen Jahren: 0,5 R 2025 +0,4 R (Reel -1,2), 2026 +15,0 (Reel +10,6); 2 R 2025 +28,3 (Reel +33,9), 2026 -4,8 (Reel -1,9).
- 0,5 R: 513 Trades, Treffer 69,8 % bei noetigen ~68 % -> PF 1,05, Jahr 1 PF 1,00, +1.605 $ je MNQ in 2 Jahren, Sharpe 0,30. Kein Vorteil.
- 2 R: Treffer 40,5 %, PF 1,08 (R-gewichtet 1,11), +30,8 R, Jahr 1 PF 1,19 / Jahr 2 1,01, Sharpe 0,51, Rueckgang 5.771 $ je MNQ (Stop Median 88 Pkt).
  Placebo-Richtung: echt ueber dem 95-%-Quantil (p 0,033), aber PF < 1,2 und Jahr 2 ~0 -> NICHT BESTANDEN. Getragen von Shorts (+31,1 R, PF 1,22), Longs -0,3 R.
- Nachbarn (144): 12,5 % mit PF >= 1,1 in beiden Jahren vs. Zufallsrichtung 4,2 % (95 %: 6,6 %) -> echter Eroeffnungs-Fortsetzungseffekt, bester Bereich
  Stop an der Range-Gegenseite, 10-Min-Kerze, Ziel 2,5-3 R (PF ~1,2 in beiden Jahren, aber aus 144 ausgesucht).
- Gegen Kern-Bot F5 (3 MNQ): Tageskorrelation +0,55, 340 gemeinsame Tage; F5 allein Sharpe 2,58 / Rueckgang 5.743 $, F5 + Regel Sharpe 1,59 / 19.220 $.
  → **Lektion 205: Die Reel-Botschaft stimmt (Trefferquote ist keine Kante); die 72-%-Fassung ist nach Kosten Null. Die 2-R-Fassung erntet denselben
  Eroeffnungsimpuls wie F5, nur viel schlechter - neben F5 schadet sie. Virale Regeln immer gegen die noetige Trefferquote und gegen F5 pruefen.**

## Lektion 206 (27.11.2026) – F5 mit den Erkenntnissen aus r665 (Vor-Eroeffnungs-Range) und GNF (Nachtrichtung) verbessern: nichts besteht (r666)
- Vorab dd13c01, NUR TICKS (1-Min aus Ticks, Pine-Nachbau, 11/2024-11/2026). Basis trifft r639 exakt: Sharpe 2,88 / 2,39 (J1/J2), 2.190 $/Monat (3 MNQ),
  PF 1,52, Rueckgang 5.743 $. Urteil: beide Jahre besser + Nachbarn >= Basis + (Filter) besser als 300 Zufallsfilter.
- V1 A nur ausserhalb der Range 09:15-09:29: nur 7 Trades weniger, neutral. V3 A nur in Nachtrichtung (GNF-Idee): Sharpe 2,11 -> schadet, auch Nachbarn.
- V4 B nicht gegen die Tagesrichtung (erste 15-Min-Kerze ausserhalb der Range): J2 besser, J1 schlechter, nicht besser als Zufall.
- V5 Reel-Regel als dritter Teil C: Sharpe 1,98, Rueckgang 8.582 $ -> schadet (V5b mit dem r665-Bestnachbarn 1,99).
- Knapp daneben: V2 A-Stop an der Range-Gegenseite: gesamt Sharpe 2,78 / PF 1,65 / 2.341 $ im Monat, Nachbarn 2,74-2,82 - aber nur Jahr 2 besser
  (J1 2,42 statt 2,88), Rueckgang 7.545 $. V7 B nur bis 11:00: beide Jahre leicht besser (2,96 / 2,51), aber Nachbar 10:30 2,46 und nicht besser als Zufall.
- Info: Shorts tragen in beiden Teilen mehr (A short +32 / long +7 Pkt je Trade, B +33 / +20) - zwei Jahre mit scharfen Abverkaeufen, keine Regel daraus.
  → **Lektion 206: Die neuen Befunde sind in F5 schon enthalten (derselbe Eroeffnungsimpuls). Nachtrichtung hilft Gold, nicht MNQ. Fassung 5 bleibt;
  V2 und V7 waeren nur mit laengeren Daten (Minuten 2010-2024, Nutzer-Okay noetig) oder im Papierhandel zu klaeren.**

## Lektion 207 (27.11.2026) – "Die letzten 2 Jahre gut = gut fuer den jetzigen Markt?" am Beispiel V2 (r666b, Diagnose)
- V2 (A-Stop an der Range-Gegenseite) gegen F5, 3 MNQ: erste 12 Monate Sharpe 2,58 vs. 3,03 (Rueckgang 7.545 vs. 3.907 $), letzte 12 Monate 2,98 vs. 2,27,
  letzte 6 Monate 2,79 vs. 1,26, letzte 3 Monate 3,44 vs. 1,17. Halbjahre: V2 nur 2025-H1 (knapp) und 2026-H2 (+6.100 $) besser; bis Juni 2026 lag V2 2.400 $ hinten.
- Gepaarter Block-Bootstrap: V2 besser mit 72 % (90 %: -0,47 .. +1,01 Sharpe); V7 85 %, aber nur +0,10.
- LucidFlex 150K 7 MNQ voller Stop: V2 MC-Median 10.423 $ / P(>0) 77 % vs. F5 5.297 $ / 69 %; 50K 3 MNQ chronologisch V2 schlechter (10.671 vs. 16.095 $).
  → **Lektion 207: F5 laeuft seit Mitte 2026 schwaecher (Sharpe 1,3 im letzten Halbjahr), V2 haelt besser - aber der ganze Vorsprung stammt aus ~5 Monaten.
  Ob das ein neuer Markt oder Zufall ist, entscheiden laengere Daten oder Papierhandel, nicht noch ein Blick auf dieselben Monate.**

## Lektion 208 (27.11.2026) – V2 (A-Stop an der Vor-Eroeffnungs-Range) besteht den Aussertest 2010-2024 (r667, Minutendaten mit Nutzer-Freigabe)
- Vorab f73d2d1. Selbsttest trifft r604c exakt (NQ 2010-18 1.769 Trades PF 1,05 Sharpe 0,28; MNQ 2019-22 728 / 1,09 / 0,49). Tick-Zeit ausgeschlossen.
- 2010-06..2024-11-24 (3 MNQ, 2010-18 normiert): F5 Sharpe 0,42 / 255 $ im Monat / Rueckgang 22.759 $; V2 0,50 / 330 $ / 21.273 $;
  Nachbarn Ziel 1,5R 0,46, 2,5R 0,54. Bloecke V2 besser 4/5 (nur 2013-15 schlechter), Jahre 9/15. Alle 4 Kriterien erfuellt -> V2 wird Standard (Fassung 6).
- Wie sicher: Block-Bootstrap 14 Jahre P(V2 besser) 71 % (90 %: -0,13 .. +0,26 Sharpe), auf den Ticks 72 %; Tageskorrelation F5/V2 0,88.
- Bots noch NICHT geaendert (Nutzer: "bot noch nicht bauen bis ich ja sage").
  → **Lektion 208: Erste F5-Aenderung, die einen Test auf Daten besteht, auf denen sie nicht gefunden wurde. Der Vorsprung ist klein (+0,08 Sharpe,
  ~+65 $ im Monat je 3 MNQ langfristig) und nur zu ~70 % sicher - eine Verbesserung, kein neuer Bot. Das Grundniveau von F5 bleibt langfristig bescheiden.**

## Lektion 209 (27.11.2026) – Neue Suche Gold (korrigierte Zeiten) + MNQ: nichts schlaegt das bestehende Setup (r668, r668b)
- Vorab c0f49bc / 91e2e92. Gold 2009-26 Ticks mit echten Zeiten, MNQ-Ticks 2024-26.
- Gold A Eroeffnungsimpuls (F5-Mechanismus) 03:00/08:20/09:30: 2,9 % robust, traegt nicht -> F5-Idee gibt es auf Gold auch mit echten Zeiten nicht.
- Gold B Fenster->Fenster (1.980): TRAEGT (6,0 % vs. Muenze 1,5 %), fast nur Fortsetzung (mit 11,8 %, gegen 0,2 %), Signal bis 09:30 am staerksten
  (00:00/20:00 -> 09:30: 29 %) = die GNF-Familie. Neuer Ableger G1 "06:00-09:30 -> 09:30-16:25, k 1,5" 5/5 Bloecke, PF 1,33, Korrelation zu GNF 0,26 -
  aber GNF + G1 Sharpe 0,80 statt 0,83 (G1 allein 0,37), Lucid 150K Median 12.405 statt 12.010 $, P(>0) gleich 81 % -> Urteil (a) verfehlt, nicht empfohlen.
- Gold C FOMC mit echten Zeiten: PF 1,34, ohne die besten 3 Tage 1,05, ohne 5 0,92 -> wie bisher von Ausreissern getragen.
- MNQ Fenster->Fenster (1.732): 4,6 % vs. Muenze 4,2 % -> Zufall. Sichtbare Haeufung "Vormittag -> Nachmittag mit" = bekanntes Intraday-Momentum
  (Lektion 162: ueber viele Jahre netto nur PF ~1,05) - auf 2 Tick-Jahren PF 1,5, die bekannte 2-Jahres-Falle.
- Nebenbefund Lucid 150K (voller Stop): V2 + GNF 2 echt 69.510 $ (1x geplatzt) vs. F5 + GNF 2 40.700 $ (11x), MC-Median 13.097 vs. 12.010 $, P(>0) beide 81 %.
  → **Lektion 209: Mit echten Zeiten zeigt Gold eine klare Zeitstruktur (Fortsetzung in die NY-Sitzung), aber GNF ist bereits ihr bestes Mitglied.
  Die beste verfuegbare Verbesserung bleibt V2 (Fassung 6) + GNF - neue Bausteine bringen auf dieser Datenlage nichts mehr.**

## Lektion 210 (27.11.2026) – MT5-EA Fassung 6 (V2) + Auszahlungs-Zeitplan auf Lucid (r669)
- Nutzer: "gib mir den mq5 bot fuer v2 und gnf" -> mt5/Kern_Bot_MNQ_F6_EA.mq5 v1.30 = F5-EA + Schalter "Stop A" (Range 09:15-09:29 Gegenseite = Standard /
  ATR = Fassung 5), Range aus M1 unabhaengig vom Chart-Zeitrahmen, < 5 Kerzen -> kein A, Magic 20261130. Gold: mt5/Gold_Nacht_GNF_EA.mq5 v1.10 unveraendert.
  Nicht kompiliert (kein MetaEditor hier) - Logik 1:1 zur Python-Referenz r666 (kandidaten2, a_rangestop=2.0).
- r669 Lucid-Lauf mit Ereignisprotokoll (Selbsttest = r639 lauf exakt), Tick-Zeit, voller Stop:
  150K V2 7 MNQ + GNF 2 MGC: 1. Eval platzt 31.12.2024, 2. Eval 02.01.-20.02.2025 (35 Handelstage), 1. Auszahlung 03.03.2025 (7 Handelstage spaeter),
  danach alle ~14 Handelstage (~20 Kalendertage) 2.700 $ (Hoechstbetrag), 26 Auszahlungen = 70.200 $, netto 69.510 $; Mai-Aug 2025 vier Monate ohne
  Auszahlung (Konto im Minus seit der letzten, nicht geplatzt); 17/25 Monate mit Auszahlung, ab Sep 2025 jeden Monat 1-2.
  50K V2 3+1: 21 Auszahlungen, aber 11x geplatzt (12 Evals); 100K V2 4+2: nur 8 Auszahlungen, 15x geplatzt; F5 150K: 17 Auszahlungen, 11x geplatzt.
  → **Lektion 210: Auf Lucid entscheidet die Kontogroesse mehr als die Strategie-Feinheit: 150K mit 7 MNQ + 2 MGC hat den Puffer, kleinere Konten platzen
  mit denselben Bots oft. Auch im besten Fall gibt es Durststrecken von Monaten ohne Auszahlung.**

## Lektion 211 (27.11.2026) – KORREKTUR zu Lektion 208: der V2-Vorteil 2010-2024 hing an der Kurs-Umrechnung (r670, r670b)
- Nutzer: "wie waren sie auf aelteren 1-Min-Daten?" -> alles auf heutiges Kursniveau umgerechnet (MNQ 28.828, Gold 4.433 $/oz, Kosten auf heutigem Niveau).
- r670b (3 MNQ, 2010-06..2024-11): (a) wie r667 (NQ auf 20.000, MNQ 2019-24 roh): F5 0,42 / V2 0,50; (b) alles auf Kurs 2026, Grenze 150: F5 0,36 / V2 0,24;
  (c) ohne Grenze: 0,48 / 0,47; (d) alles auf 20.000: 0,49 / 0,56; (e) Kurs 2026, Grenze 250: 0,55 / 0,56. -> Die feste 150-Pkt-Grenze streicht bei heutigem
  Kurs viele A-Trades, die weiten V2-Stops am meisten. Ohne diesen Effekt sind F5 und V2 gleich. Mein r667-"Aussertest bestanden" galt nur in der dortigen Umrechnung.
- EA (v1.31) und Pine: Standard wieder "Stop A = ATR" (Fassung 5), V2 nur als Schalter fuer Papierhandel, Kopftexte korrigiert.
- r670 Langzeit (heutiges Niveau, Grenze 150): F5 7 MNQ Sharpe 0,36 / PF 1,06 / Rueckgang 56.453 $; V2 0,24 / 1,04; GNF 2 MGC 0,78 / 1,79 / 4.238 $;
  F5 + GNF 0,44, 960 $ im Monat, 11/15 Jahre plus (Minusjahre 2015 -30.807, 2017 -12.799, 2020 -19.021, 2022 -18.417 $).
  Lucid 150K chronologisch 14,5 Jahre: F5 + GNF Trade-Ende +44.897 $ (39 Auszahlungen, 146x geplatzt), voller Stop -31.275 $ (22 / 248x);
  V2 + GNF Trade-Ende +50.420 $ (41 / 148x), voller Stop -41.724 $. Laengste Pause ohne Auszahlung 28-56 Monate.
- Nebenbefund (neue Hypothese, ungeprueft): eine kursproportionale Stop-Grenze (heute ~250 statt 150) hob F5 2010-24 von 0,36 auf 0,55.
  → **Lektion 211: Feste Punkt-Grenzen machen Langzeittests von der Kurs-Umrechnung abhaengig - immer mehrere Umrechnungen zeigen. Die 2 Tick-Jahre
  (26 Auszahlungen) sind auf Lucid 150K die Ausnahme; ueber 14,5 Jahre ~3 Auszahlungen im Jahr bei ~10 geplatzten Konten im Jahr.**

## Lektion 212 (27.11.2026) – BTC-Zeitstruktur wie Gold-GNF: Familie knapp nicht bestanden, aber klare Haeufung "US-Vormittag setzt sich fort" (r671)
- Vorab ff51c63. Daten: Binance BTCUSDT 1-Min 2017-11..2026-10; geprueft: 5.760/5.760 Minuten identisch mit Kerzen aus Binance-Ticks.
  Handelstag 18:00-17:00 NY, Werktags-Sitzungen, Kosten 0,08 % je Trade, 5 Bloecke (2018-19/20-21/22/23-24/25-26).
- B Fenster->Fenster (1.980): robust 4,7 % vs. Muenze 1,5 % -> Vorab-Kriterium (>= 2x Muenze UND >= 5 %) um 0,3 Punkte verfehlt -> traegt NICHT.
  Fortsetzung (mit 7,4 %) >> Umkehr (gegen 2,1 %). Haeufung: Signal bis 11:00 NY (09:30-11:00: 33 %, 08:30-11:00: 31 %), Handel 11:00 -> 16:00/17:00 (24-26 %).
  Beispiel 08:30-11:00 -> 11:00-16:00 mit, k 1,5: 209 Trades (24/Jahr), PF 1,81 (0,04 %: 1,92), 5/5 Bloecke, 9/9 Jahre plus, Long PF 1,61 / Short 2,10, 40 Bp je Trade.
- W Wochenende (Replik r555): Richtung "mit" positiv (PF 1,3-1,9), "gegen" negativ, aber nur 75 Trades -> nicht robust.
  → **Lektion 212: Auch BTC zeigt eine Zeitstruktur der Fortsetzung, hier um die US-Aktienzeit (Vormittag -> Nachmittag). Vorab-Kriterium knapp verfehlt
  -> kein Kandidat; ehrlicher naechster Schritt waere ein fremder Markt (z. B. ETH, Download braucht Nutzer-Okay) mit vorab festgelegter Teilfamilie.**

## Lektion 213 (27.11.2026) – ETH bestaetigt die BTC-Haeufung NICHT (r672)
- Vorab d696f90, Nutzer-Okay fuer den Download. ETHUSDT 1-Min 2017-11..2026-10 (108 Binance-Zips, Pruefsummen ok, Datenrepo be265e3), gleicher Code wie r671.
- Teilfamilie "US-Vormittag (08:30/09:30 -> 11:00) -> 11:00-13:30/16:00/17:00 mitgehen" (24 Varianten): nur 2/24 mit PF >= 1,15 und >= 4/5 Bloecken
  (noetig 16). Hauptvariante 08:30-11:00 -> 11:00-16:00 k 1,5: ETH PF 1,09, Bloecke 2/5 (BTC: 1,81, 5/5). Median-PF "mit" ETH 1,12 / BTC 1,43,
  Gegenrichtung ETH 0,73 -> Fortsetzung schlaegt Umkehr zwar auch bei ETH, aber nach Kosten zu schwach und fast nur 2025-26.
  → **Lektion 213: Die BTC-Haeufung war zum grossen Teil Auswahl-Glueck. Ein fremder (sogar stark korrelierter) Markt trennt das sofort.
  Kein BTC-Zeitstruktur-Bot. Bestehende BTC-Spuren bleiben: langsame Tages-Trendfolge, Kapitulations-Kauf, Wochenend-Mitgehen (wenige Trades).**

## Lektion 214 (27.11.2026) – BTC hat echte Zeitstruktur, aber die beste Einzelregel ist nicht besser als Glueck (r673)
- Nutzer: "vielleicht funktioniert es bei BTC und bei anderen Maerkten nicht?" -> ganze r671-Landschaft 200x mit Zufallsrichtung je Trade.
- (1) Varianten mit PF >= 1,15 und >= 4/5 Bloecken: echt 109, Zufall Median 45, 95 % 56, Maximum 60 -> p < 0,005: BTC hat klar MEHR Struktur als Zufall.
- (2) bester kleinster Block-PF: echt 1,28, Zufall Median 1,23, 95 % 1,53 -> p 0,36: die Bestwerte einzelner Regeln sind mit Glueck vereinbar.
- (3) Teilfamilie US-Vormittag (nachtraeglich gewaehlt): Median-PF echt 1,43, Zufall maximal 0,96. Auf ETH: Signal ab 09:30 (NYSE-Eroeffnung) alle 12
  Varianten PF 1,09-1,38 (5/12 mit >= 4/5 Bloecken), Signal ab 08:30 PF 0,97-1,27 (0/12) -> die 09:30-Fassung haelt teilweise auch auf ETH.
- Vorab-Urteil (beide < 5 %) verfehlt -> "mit Auswahl-Glueck vereinbar". Mittlere statt beste Regel waere: 09:30-11:00 -> 11:00-16:00 mit,
  k 1,0, Stop 0,5 ATR: BTC 556 Trades (63/Jahr), PF 1,43, 5/5 Bloecke; ETH PF 1,13, 4/5.
  → **Lektion 214: Eine Landschaft kann echte Struktur haben, ohne dass man die richtige Einzelregel sicher benennen kann. Dann nicht die beste,
  sondern eine mittlere, auf dem Nachbarmarkt mindestens positive Regel waehlen - und nur auf Papier pruefen, bis neue Daten entscheiden.**

## Lektion 215 (27.11.2026) – Keine der 10 vorab festgelegten Verbesserungen der BTC-Grundregel besteht auf BTC UND ETH (r674)
- Vorab 884db58. Grundregel (aus Lektion 214): Signal 09:30-11:00 NY, |Signal| > 1,0 x ATR20 x Wurzel(1,5/23), Einstieg 11:00 mit, Stop 0,5 ATR, Ausstieg 16:00.
  BTC 556 Trades, PF 1,43, 5/5 Bloecke; ETH 483 Trades, PF 1,13, 4/5 (2020-21 -21 %).
- Zaehlt nur, wenn auf BTC UND ETH: PF hoeher, nicht weniger positive Bloecke, >= 50 % der Trades. Ergebnis: 0/10.
  Auf BTC schlaegt KEINE Variante die Grundregel (hoeherer PF nur mit einem verlorenen Block: Nacht gleich 1,51, Schwelle 1,5 1,49, ruhig 1,45).
  Auf ETH helfen mehrere (Nacht gleich 1,35, Tagestrend 1,29, ruhig 1,32 mit 5/5, Schwelle 1,5 1,33, frueher 10:30 1,16 mit 5/5).
- Klar schlechter auf beiden: Signal schon 10:00 (PF 0,97/0,94) und Ausstieg 17:00 statt 16:00 (1,30/1,18) -> die vollen 90 Minuten Signal und
  der Ausstieg vor der letzten Stunde gehoeren zur Regel. Gegenprobe Nacht gegen: ETH 0,94 -> Nachtrichtung zaehlt bei ETH (nachtraegliche Beobachtung).
  → **Lektion 215: Die mittlere Regel aus Lektion 214 ist auf BTC schon das Beste in ihrer Nachbarschaft; Verbesserungen helfen nur dem schwaecheren
  Markt (ETH) und waeren dort Nachjustieren. "Nacht in Signalrichtung" ist der einzige Kandidat, der auf beiden den hoechsten PF hat - aber er kostet
  auf BTC einen Block und ist darum hoechstens ein Papierhandel-Vergleich, keine Regel. Grundregel bleibt unveraendert.**

## Lektion 216 (27.11.2026) – Erster Fund ueber 4 Maerkte: Ausbruch ueber Vorwochen-Hoch/-Tief traegt, Fehlausbruch verliert ueberall (r675)
- Nutzer: "such nach was komplett anderes". Vorab 4669aa1: Niveaus der hoeheren Zeitebene (Vorwoche W, Vormonat M, 20 Sitzungen D20), Ausbruch per Stop-Order (A)
  oder Fehlausbruch zurueck ins Niveau (F), Stop 0,25/0,5 ATR20, Ziel 2R oder Zeit, Einstieg 18:00-14:00, raus 15:55; MNQ 2021-26, Gold 2009-26 (5 s), BTC/ETH 2018-26.
- Vorab-Urteil KANDIDAT: W-A (Vorwochen-Ausbruch) robust auf Gold, BTC, ETH und PF > 1 auf MNQ in 3 Varianten (0,25/Zeit, 0,5/2R, 0,5/Zeit).
  Ganze W-A-Familie (4 Varianten) auf allen 4 Maerkten PF > 1: MNQ 1,17-1,31, Gold 1,18-1,34, BTC 1,18-1,35, ETH 1,53-1,90; ~40-46 Trades/Jahr je Markt.
- Pruefung r675b (nachtraeglich): 200 Zufalls-Landschaften (Muenze je Einstieg) erfuellen das Kriterium NIE (0 %); robuste Markt-Varianten echt 22 vs. Zufall Median 2, Max 9.
  W-A 0,5/2R: MNQ PF 1,31 (doppelte Kosten 1,28), 4/6 Jahre plus (2023, 2026 minus); Gold 1,34 (1,24), 14/18 Jahre; BTC 1,35 (1,24), 8/9; ETH 1,63 (1,54), 9/9.
- Schwaechen: MNQ allein nicht robust (P95 nicht geschlagen, nur 6 Jahre); Krypto zuletzt schwaecher (BTC 2025 +1 %, 2026 -9 %); Gold-Summe (in $/oz) von 2025-26 getragen;
  Long-PF meist > Short-PF (Rueckenwind der Aufwaertsmaerkte), Short aber meist auch > 1. Monats-Ausbruch nur auf Gold stark (MNQ 57 Trades, PF 0,6-0,8).
- Fehlausbruch ("Sweep" der Vorwoche, ICT-beliebt) verliert auf allen 4 Maerkten (Median-PF 0,49-0,96) - wie bei allen frueheren Umkehr-Familien.
  → **Lektion 216: Erstmals besteht ein vorab festgelegter Mechanismus auf mehreren fremden Maerkten zugleich und weit ueber Zufall: Ausbrueche ueber das Hoch/Tief
  der VORWOCHE setzen sich am selben Tag fort. Noch in-sample; naechste ehrliche Schritte: NQ 2010-2020 als Aussertest (braucht Nutzer-Okay), Korrelation zu F5/GNF,
  dann Papierhandel. Kein Bot ohne Nutzer-Okay.**

## Lektion 217 (27.11.2026) – Vorwochen-Ausbruch faellt im echten Aussertest auf NQ 2010-2020 durch; nur Gold bleibt als Zusatz denkbar (r676)
- Vorab 2a5ba9e, Nutzer-Okay "ja teste alles". Regel unveraendert aus r675 (W-A, Hauptvariante 0,5 ATR / 2R).
- Teil 1 NQ-Minuten 2010-06..2020-12 (nie gesehen), Kosten 0,70 Pkt: Hauptvariante PF 1,06, Bloecke 2/4 (2010-12 -292, 2013-15 -58, 2016-18 +423, 2019-20 +364),
  unter P95 (1,11) -> NICHT BESTANDEN. Alle 4 W-A-Varianten zwar PF > 1 (1,01-1,14), ohne Kosten 1,06-1,21, aber 6/11 Jahre plus. Fehlausbruch wieder klar negativ (PF 0,73-0,80).
- Teil 2 DAX/Nikkei/FTSE (Tageskerzen 2017-26, ohne Stop bis Schluss, Info): PF 0,97 / 1,05 / 0,93, Short ueberall < 1 -> Mechanismus nicht bestaetigt.
- Teil 3 Tick-Check MNQ 2025-03..2026-11: Ticks (5 s) und 1-Min finden dieselben 82 Ereignisse, PF/Summe fast gleich (0,5/2R: 1,24 vs. 1,25) -> Minutenmodell ist realistisch.
- Teil 4: Korrelation W-A MNQ ~ F5 +0,11, W-A Gold ~ GNF +0,05 (kaum Ueberschneidung). LucidFlex Tick-Zeit (2024-11..2026-11, fuer W-A in-sample und
  Gold-Rally!): 150K V2 7 + GNF 2 = 26 Auszahlungen; + W-A 2 MGC 26-27, Sharpe 3,06 -> 3,22; + W-A 2 MNQ + 2 MGC: Trade-Ende 30, aber voller Stop 7x geplatzt.
  50K + W-A 1 + 1: voller Stop 24x geplatzt (Basis 11) -> zu viel Risiko fuer die kleine Verlustgrenze.
  → **Lektion 217: Ein Fund auf mehreren Maerkten ist noch kein Zeit-Aussertest. Der Vorwochen-Ausbruch ist bei Aktienindizes (NQ alt, DAX, FTSE) nach Kosten kaum
  vorhanden; stark ist er nur in Trendmaerkten der Probe (Gold, Krypto). MNQ-Teil verworfen. Gold-W-A (17 Jahre, 14/18 plus, kaum mit GNF korreliert) bleibt ein
  Papierhandel-Kandidat als kleiner Zusatz auf 150K - ein echter Gold-Aussertest fehlt noch (Silber, Download nur mit Nutzer-Okay).**

## Lektion 218 (28.11.2026) – Eval-Warteschlange aus dem Reel: kein Zaubertrick; weniger Schwelle = weniger Kante (r677)
- Vorab f79fed7. Reel chaseftrs: "Momentum Night Hold" (Trade-PF 1,17), 10 Evals/5 Funded im Rundlauf, 1.096 Evals -> 273 Auszahlungen (eigener Backtest).
- A: V2 3 MNQ + GNF 1 MGC, LucidFlex 50K (r639-Regeln, Selbsttest = lauf), Eval 130 $. Netto Einzelkonto vs. Warteschlange:
  Tick-Zeit 2024-26: 32.606 vs. 24.298 $ (voller Stop), 36.233 vs. 26.324 $ (Trade-Ende) -> Einzelkonto besser.
  2021-26: 18.388 vs. 35.090 $ (voller Stop), 39.326 vs. 45.191 $ (Trade-Ende) -> Warteschlange besser, aber 80-107 Evals und mehr Startgeld (1.400-2.200 $).
  Kontrolle Zufallsrichtung: voller Stop Median -2.600 bis -7.100 $ (3-11 von 50 im Plus) -> Gewinn kommt von der Strategie; ABER Trade-Ende 2021-26
  Median +3.000/+4.100 $ (35-38/50 im Plus): mit optimistischer Pruefung verdient sogar eine Muenze an der Prop-Mathematik -> Reel-Zahlen nicht ohne vollen Stop glauben.
- B: kleinere Schwellen fuer mehr Trades zerstoeren die Kante: GNF k 0,75 PF 2,07 (15/Jahr, 5/5) -> k 0,5 1,38 -> k 0,25 1,12 (116/Jahr, 2/5) -> k 0 1,02;
  BTC-Regel k 1,0 PF 1,43 -> k 0,5 1,05 -> k 0 0,93 (ETH aehnlich). Keine Regel mit >= 125 Trades/Jahr besteht.
- B3: V2 handelt schon an 66 % der Tage (181 Trades/Jahr, PF 1,37 auf 2021-26), V2+GNF an 69 %.
  → **Lektion 218: Haeufigkeit kauft man mit Kante: die Vorteile stecken in den starken Bewegungen. "Mind. jeder zweite Tag" erfuellt V2 bereits. Die Warteschlange
  verteilt Risiko ueber Konten, erzeugt aber keine Kante; ob sie hilft, haengt vom Zeitraum ab, und optimistische Pruefung laesst auch Zufall gewinnen.**

## Lektion 219 (28.11.2026) – Teilziele ("3 Lot am halben Ziel, 4 voll") machen keinen Bot besser (r678)
- Vorab 86bef57. P1 = 3/7 am halben Zielweg (ohne Ziel: 1R), Rest wie bisher; P2 = P1 + Einstand nach TP1; P3 = Haelfte + Einstand. V2 im Original-Motor
  (ausstieg im Speicher umhuellt, 399/399 und 1.346/1.346 Trades zugeordnet), GNF/W-A/BTC/ETH mit eigenem Motor; Selbsttest Lucid P0 = r676b (26 Auszahlungen).
- Kennzahlen (P0 -> P1 -> P2): GNF PF 2,07 -> 1,97 -> 1,83, Summe -16 %/-30 %, Sharpe 0,83 -> 0,84 -> 0,81; W-A Gold PF 1,34 -> 1,30 -> 1,29;
  V2 Tick PF 1,65 -> 1,67 -> 1,63, Sharpe 2,78 -> 2,87 -> 2,72 (Summe -13 %/-21 %); V2 2021-26 PF 1,37 -> 1,34 -> 1,31, Sharpe 1,81 -> 1,71 -> 1,55;
  BTC Sharpe 0,95 -> 0,98 -> 0,96; ETH 0,31 -> 0,39 -> 0,36 (2. Haelfte schlechter).
  Urteil: nur V2-Tick-P1 und BTC-P1 knapp "besser" (beide Haelften), auf 2021-26 bzw. ETH nicht -> keine Variante traegt. Einstand nach TP1 hebt die
  Trefferquote (50 -> 60 %), kostet aber Gewinn.
- Lucid: 150K Tick-Zeit P0 26 Auszahlungen / 1 geplatzt, P1 24 / 5, P2 21 / 13; 2021-26 P0 34 Auszahlungen (voller Stop), P1 23, P2 27. Nur 50K 2021-26 P1 etwas besser.
  → **Lektion 219: Unsere Bots verdienen an den vollen Laeufen (Fortsetzung). Teilgewinne und Einstand fuehlen sich sicherer an (mehr Gewinntrades),
  schneiden aber genau die Trades ab, die das Geld bringen. Bots bleiben wie sie sind.**

## Lektion 220 (28.11.2026) – Andere Maerkte (Silber, Euro, Rohoel, BTC): keine uebertragene Regel besteht; Silber, Rohoel und BTC haben aber Zeitstruktur (r681)
- Vorab 1162e4b. Databento-Schluessel fehlte -> kostenlose HistData-Ticks -> 1-Min (Zeit korrigiert, Pause 17-18 NY in allen Jahren geprueft), Datenrepo 44f70b3.
  EIGENE FEHLER, vor der Auswertung behoben: (1) Lader zaehlte einen Monat als fertig, wenn ein paar Stunden der Vormonatsdatei hineinreichten (Silber 02/2013,
  Euro 07/2014 fehlten) -> nur Monate mit > 10.000 Minuten; (2) Tagesende 17:00 aus dem BTC-Code -> bei Maerkten mit 17-18-Uhr-Pause fielen fast alle Tage weg
  (Silber 580 statt 3.374 Sitzungen) -> Tagesende 16:55 wie bei Gold; erster Lauf als *_FEHLER_tagesende1700.txt behalten.
- T1 Gold-Nacht-Regel unveraendert: Silber PF 1,35 (17/Jahr, 4/5 Bloecke, aber unter P95 1,57, 7/14 Jahre plus), Rohoel 1,09, Euro 0,91, BTC 0,91.
  T2 Eroeffnungsimpuls: Rohoel 09:00 PF 1,15 (2/5), sonst < 1. T3 Vorwochen-Ausbruch: Silber 1,23 (2/5), Rohoel 0,25/2R 1,11 (5/5, unter P95), Euro < 1.
  T4 Zeitstruktur (robuste Varianten echt vs. Zufall-Max): Silber 89 vs. 63, Rohoel 90 vs. 77, BTC 85 vs. 52, Euro 13 vs. 19.
  → **Lektion 220: Die drei bestaetigten Regeln (GNF, Eroeffnungsimpuls, Vorwochen-Ausbruch) sind marktspezifisch - uebertragen tragen sie nirgends robust.
  Silber zeigt die Gold-Nacht-Idee nur schwach (PF 1,35, zu wenige Trades), Euro hat gar keine Struktur. Silber, Rohoel und BTC haben Zeitstruktur ueber Zufall,
  aber wie bei BTC (Lektion 214) ist damit noch keine Einzelregel benannt -> jeder Fund braucht einen zweiten Markt (Silber<->Gold, WTI<->Brent).**

## Lektion 221 (28.11.2026) – Kreuzbestaetigung Schwester-Maerkte: Silber/Gold und BTC/ETH teilen echte Zeitstruktur, WTI/Brent nur knapp (r682, r682b)
- Vorab be5a194, nur kostenlose Daten (Brent HistData 2017-26 neu). Landschaft 1.980 Varianten je Markt; robust: Silber 89, Gold 211, WTI 90, Brent 91, BTC 85, ETH 99.
- r682 Vorab-Test (A -> B, Anteil robust auf B gegen Grundanteil): alle 6 Richtungen p < 0,0001 (z. B. Silber -> Gold 44,9 % vs. 10,7 %).
  ABER Schwester-Maerkte sind korreliert -> nachtraegliche faire Probe r682b: gleiche Zufallsrichtung je Tag fuer beide Maerkte (Korrelation bleibt):
  robust auf beiden echt vs. Zufall-Max: Silber/Gold 40 vs. 16, BTC/ETH 33 vs. 17, WTI/Brent 23 vs. 20 (knapp).
- Familien (robust auf beiden, in-sample): Metalle MITGEHEN: Signal 18:00/00:00 -> 11:00, Handel 11:00-13:30, k 1,5 (Gold PF 2,10 / Silber 2,69, ~9-10/Jahr);
  Signal 03:00 -> 09:30, Handel 09:30-13:30 (Gold 1,83 / Silber 2,53, ~11/Jahr). Krypto GEGEN die Vor-Eroeffnungs-Bewegung: Signal 08:30 -> 09:30, Handel
  09:30-16:00, k 1,5 (BTC 1,71 / ETH 1,82, ~13/Jahr); Signal 06:00 -> 09:30, Handel 09:30-13:30, k 1,0 (BTC 1,70 / ETH 2,38, ~25/Jahr).
  → **Lektion 221: Bei korrelierten Maerkten ist "auf beiden robust" nur mit einer gemeinsamen Zufallsprobe aussagekraeftig. Silber/Gold und BTC/ETH bestehen sie
  deutlich - dort gibt es echte gemeinsame Zeitstruktur. Die Familien sind in-sample; naechster Schritt: dritter Markt (z. B. LTC/XRP/SOL fuer Krypto) und
  Ueberschneidung der Metall-Familie mit GNF pruefen.**

## Lektion 222 (28.11.2026) – MNQ + Gold: FTMO 100K 2-Step schlaegt Lucid 150K deutlich; Einsatz x1,25 ist der beste Hebel (r683-r685)
- Gleiche Trades (MNQ F5/V2 7 MNQ + Gold ALT+NEU 0,2+0,2 Lot), Monte-Carlo 12 Monate aus 20-Tage-Bloecken, Grundlage 2021-26 (streng / mild):
  Lucid 150K F5: Median 2 / 4 Auszahlungen, Netto +1.031 / +6.030 $, Verlustjahre 44 % / 21 % (r683).
  FTMO 100K F5: Median 7 / 8 Auszahlungen, Netto +15.450 / +17.304 $, Verlustjahre 11 % (r684/r685). Grund: fester 10-%-Puffer (6-7 R bei 1 R ~ 1.500 $)
  statt 4.500 $ nachlaufend (~3 R, nach Auszahlung noch weniger) und 80 % des ganzen Gewinns alle 14 Tage statt Deckel 3.000 $ + 5 Gewinntage.
- Einsatz x m auf FTMO (streng, 2021-26, F5 / V2): x1,0 +15.450 / +19.185 $; x1,25 +18.549 / +24.236 $ (Verlustjahre 9 / 6 %); x1,5 +19.115 / +23.535 $
  (aber 4 Challenges/Jahr); x2 +12.533 / +16.401 $ (9 Challenges, 18-23 % Verlustjahre); x2,5 und x3 negativ. Mild liegt das Optimum bei x1,5-2.
  → **Lektion 222: Die Kontoregeln entscheiden so viel wie die Strategie. Ein fester Puffer erlaubt etwas mehr Einsatz, aber die 5-%-Tagesgrenze begrenzt:
  x1,25 ist in beiden Rechnungen besser als x1, ab x2 kippt es. Mehr Einsatz = mehr Challenges, nicht mehr Gewinn.**

## Lektion 223 (28.11.2026) – Prozent-Einsatz auf FTMO: vom Kontostand = wie feste Lots, vom Puffer = deutlich schlechter (r686)
- (a) Groesse ~ Kontostand: Groesse schwankt nur 0,9-1,9x, weil alle 14 Tage ausgezahlt wird (Konto zurueck auf 100.000). Monte-Carlo 2021-26 streng
  F5 x1 / x1,25 / x1,5: +15.073 / +17.251 / +16.144 $ (fest r685: +15.450 / +18.549 / +19.115 $) -> kein Vorteil, eher leicht schlechter.
- (b) Groesse ~ Abstand zur 10-%-Grenze: nach Gewinnen bis 3-8x (reisst die 5-%-Tagesgrenze), nach Verlusten winzig (kommt nicht mehr hoch):
  m 1: +3.599 $ (36 % Verlustjahre), ab m 1,5 negativ.
  → **Lektion 223: Mit regelmaessigen Auszahlungen gibt es keinen Zinseszins - fester Einsatz (x1,25) ist so gut wie Prozent vom Konto und einfacher.
  Groesse nach Puffer (nach Gewinnen mehr) ist bei einer Tagesgrenze gefaehrlich.**

## Lektion 224 (28.11.2026) – FTMO ohne Auszahlung: mit festen Lots gut (Puffer waechst), mit Prozent-Einsatz schlecht (feste 5.000-$-Tagesgrenze) (r687)
- Monte-Carlo, Grundlage 2021-26, streng, Netto-Median F5 / V2:
  12 Monate: alle 14 Tage auszahlen x1 +14.917 / +19.629 $; ohne Auszahlung fest x1 +14.992 / +19.711 $, x1,25 +18.594 / +26.597 $;
  ohne Auszahlung Prozent vom Konto x1 +11.371 / +17.752 $, x1,25 +5.849 / +9.998 $.
  24 Monate: auszahlen x1 +43.064 / +49.535 $, x1,25 +49.745 / +60.050 $; ohne Auszahlung fest x1 +46.669 / +54.422 $, x1,25 +51.217 / +70.612 $;
  Prozent vom Konto x1 +19.972 / +19.544 $, x1,25 +3.657 / +7.242 $ (FTMO-Konto in 56-94 % der Pfade geplatzt, im Mittel 35-65 k$ Gewinn verloren).
- Ohne Auszahlung platzt das FTMO-Konto seltener (12-20 % statt 75-95 % der 24-Monats-Pfade), weil die Gesamtgrenze fest bei 90.000 bleibt und der Puffer waechst.
  → **Lektion 224: Gewinn stehen lassen hilft nur mit FESTEN Lots. Waechst der Einsatz mit dem Konto, waechst das Tagesrisiko, die Tagesgrenze aber nicht -
  ein schlechter Tag nimmt dann den ganzen angesammelten Gewinn mit.**

## Lektion 225 (28.11.2026) – FTMO mit Puffer beim Auszahlen: 10.000 $ stehen lassen ist der beste Mittelweg (r688)
- FTMO erlaubt laut FAQ Rollover (Teil des Gewinns im Konto lassen). Alle 14 Tage nur den Teil ueber 100.000 + P auszahlen; Monte-Carlo 24 Monate, 2021-26, streng:
  F5 x1: P 0 +43.142 $ (Konto in 73 % der Pfade geplatzt), P 5k +45.287 $ (30 %), P 10k +45.896 $ (16 %), nie +45.976 $ (12 %).
  F5 x1,25: P 0 +49.074 $ (93 %), P 10k +55.022 $ (49 %), nie +50.558 $ (39 %, 11 % Verlustpfade, im Mittel 9.646 $ Gewinn verloren).
  V2 x1,25: P 10k +66.842 $ (37 %), P 20k +68.099 $, nie +68.121 $. x1,5: mehr Brueche (77-91 %), streng nicht besser.
  → **Lektion 225: Ein Puffer von ~10.000 $ im Konto holt fast den ganzen Vorteil von "nie auszahlen" (seltenere Brueche an der Gesamtgrenze), sichert aber
  trotzdem ~20 Auszahlungen in 2 Jahren. Gegen die Tagesgrenze hilft kein Puffer - dort hilft nur der Einsatz (x1,25 statt mehr).**

## Lektion 226 (28.11.2026) – Festes Risiko je Trade: so gut wie feste Lots, aber planbarer; Gold in R gerechnet viel schwaecher als in $ (r692, r692b, r693)
- r692 Gold-Bericht ab 04/2026 mit festem Risiko 3.300 $ je Trade (Lots 0,37-0,86): Monte-Carlo FTMO +1.950 $/Monat, 4 % Verlustjahre - ABER r692b auf 17 Jahren
  (GNF ALT+NEU 2009-26, Ergebnis in R): PF nur 1,19 (3.300 $ je Trade) bzw. 1,30 (1.650 $ je Teil), ~10.100 $/Jahr; FTMO-Monte-Carlo 12 Monate Median -98 bis -147 $/Monat
  (Phasen +15.000 $ in 12 Monaten selten geschafft), tatsaechlich 2009-26 +345 bis +442 $/Monat bei 10-31 Challenges. Der PF 2,07 in $/oz kam vor allem von den
  hohen Goldpreisen 2024-26 (in $ wiegen spaete Jahre viel mehr) - je Risikoeinheit ist die Gold-Kante klein. Gold allein: keine Prop-Firm-Loesung.
- r693 MNQ + Gold, festes Risiko R je Trade (Gold: ALT+NEU-Tage R, nur ALT R/2), FTMO 100K, 10.000 $ Puffer, Monte-Carlo 24 Monate, Grundlage 2021-26, streng, F5 / V2:
  R 1.000 $: 1.799 / 1.668 $/Monat (Konto geplatzt 16 %); R 1.250 $: 2.317 / 2.189 $ (31-33 %); R 1.500 $: 2.820 / 2.681 $ (48-53 %); R 2.000 $: 2.964 / 2.660 $
  (94 %, 6-7 Challenges); R 2.500 $: negativ. Feste Lots x1 / x1,25: 1.948 / 2.332 $ (F5), 2.189 / 2.810 $ (V2).
  → **Lektion 226: Festes Risiko je Trade bringt dasselbe wie gleich grosse feste Lots, macht aber den groessten Verlust planbar (wichtig fuer die Tagesgrenze).
  Sinnvoll 1.250-1.500 $ je Trade (1,25-1,5 % von 100K); ab 2.000 $ reisst die 5.000-$-Tagesgrenze zu oft. Kennzahlen immer auch in R pruefen, nicht nur in $.**

## Lektion 227 (28.11.2026) – ATAS-Bots Fassung 6 + Gold ALT+NEU: Simulation alles gleich, aber keine fertige DLL ohne echte ATAS-Bibliotheken (r696)
- Nutzer: "bau mir die beiden Bots fuer ATAS, direkt DLL rausgeben". Neu: atas/KernBotF6 (Stop A ATR oder Range 09:15-09:29, festes Risiko je Trade,
  Tagessperre in PUNKTEN je Kontrakt: 100 Pkt = 600 $ bei 3 MNQ = 1.400 $ bei 7 MNQ -> gleiche Sperre bei jeder Groesse) und atas/GoldNachtAltNeu
  (ALT 0,5 + NEU 0,75 als eine Position, feste Kontrakte oder festes Risiko je Teil).
- Simulation (Platzhalter-Broker): F6 Standard == F5-Bot, 2.276 Fuellungen identisch; V2 1.057/1.057 Bot-Trades auch im Python-Backtest (6 nur Python:
  Einstieg in derselben Minute wie der vorige Ausstieg); festes Risiko 1.250 $: gleiche 1.138 Trades, Kontrakte in 3.693 Signalen richtig.
  Gold: NEU allein == alter Bot (532 Fuellungen), ALT+NEU 798 Trades an denselben Tagen wie ALT, 2 Kontrakte genau an den 266 NEU-Tagen.
- Eigener Fehler unterwegs: Kontrakte aus der UNGERUNDETEN Stopweite berechnet (23 von 3.693 um 1 daneben) -> jetzt aus der auf Ticks gerundeten Stopweite.
- Keine fertige DLL: Gegen Platzhalter gebaut koennte sie in ATAS still falsch handeln (Enum-Werte fuer Order-Typ/-Status sind nur geraten).
  ATAS-Installer ist ein Web-Installer (laedt erst unter Windows nach); Entpacken hier wurde nicht erlaubt. Weg: build.bat oder Nutzer schickt die 5 DLLs.
  → **Lektion 227: Eine Plattform-DLL nur gegen die echten Plattform-Bibliotheken bauen. Groessen-unabhaengige Sperren (Punkte je Kontrakt) statt $-Sperren,
  wenn die Groesse vom Risiko abhaengt.**

## Lektion 228 (28.11.2026) – Nutzer-Orderflow "gefangene Aggressoren" (Big Trade im Docht + POC/UB, 15-min-Extrem, 1:3) auf 2 Jahren MNQ-Ticks: woertlich keine Kante (r697)
- Vorab 92dac96. Big Trade = aggressive Order (gleicher ns-Zeitstempel + Seite) >= 168 Kontrakte, komplett im Docht; POC aussen oder Unfinished Business;
  Docht = neues 15-min-Hoch/Tief; Markt nach Kerzenschluss, Stop 3 Ticks hinter Kugel bzw. POC; Kosten 0,62 Pkt + 1 Tick Schlupf (Einstieg, Stop).
- Hauptregel 3R: Jahr 1 1.432 Trades (4,9/Tag), Treffer 24 %, PF 0,85, -0,155 R/Trade | Jahr 2 1.852 Trades, Treffer 26 %, PF 0,98, -0,058 R.
  Nicht ueber Zufallsrichtung (95 %-Quantil), Gegenrichtung schlechter (-0,24/-0,12 R) -> Richtung hat etwas Information, reicht nach Kosten nicht.
  Ohne Big Trade (nur Docht + POC/UB): 80 Trades/Tag, PF 0,80/0,87. Ziel 2R-5R, Schwelle 100-400, Rueckblick 15-60 min, Bestaetigungskerze, Doji: nichts traegt;
  nur 3 % der 648x4 Varianten PF > 1 in beiden Jahren.
- Einziger Hinweis: ALLE DREI (Big Trade + POC aussen + Unfinished Business), 3R: Jahr 1 n 49, PF 1,25, -0,04 R | Jahr 2 n 87, Treffer 40 %, PF 1,78, +0,52 R.
  Nur ~0,2 Trades/Tag, Jahr 1 flach -> beobachten, nicht handeln. Nutzer-Erfahrung "50 % bei 1:3" passt nur zu Jahr 2 dieser Teilmenge.
  → **Lektion 228: Big Trades im Docht machen das Absorptions-Muster nicht profitabel (wie r346-r359). Wenn ueberhaupt, dann nur die seltene Kombination aller drei
  Merkmale - und die muss erst auf weiteren Daten / den echten Nutzer-Trades bestaetigt werden.**

## Lektion 229 (28.11.2026) – CRV, Ausstiege, Stops, Kerzenlaenge, Sitzungen retten das Orderflow-Setup nicht; nur seltene UB-Varianten in NY 1 Min halten in beiden Jahren (r698)
- Vorab dfb12d1 (+ Nachtrag Sitzungen e9a1ec5 vor der Auswertung). 336 Varianten x 1/2/3/5 Min x 6 Sitzungen, MNQ-Ticks 11/2024-11/2026.
- Hauptregel: JEDER Ausstieg negativ (fest 1,5-5R, Einstand ab 1R, Haelfte 1,5R/2R + Rest, Nachziehen 1R/2R, Zeitstopp) auf JEDER Kerzenlaenge:
  PF 0,63-0,99, R/Trade -0,06 bis -0,27. Stop am Dochtende ~ gleich wie hinter der Kugel. Laengere Kerzen schlechter (Median-PF 1 Min 0,87/0,99, 5 Min 0,73/0,92).
  Sitzungen: NY 0,90/0,90, NY-Vormittag 0,90/0,93, Asien 0,63/1,12 - keine Sitzung macht die Hauptregel positiv.
- Vorab-Auswahl (bester PF Jahr 1, n >= 60): NY-Nachmittag 2 Min BT+UB Nachziehen 2R: PF 1,93 -> Jahr 2 0,35. Klassische Ueberanpassung.
  PF > 1,2 und R > 0 in beiden Jahren: 1,5 % der Varianten (~Zufallsniveau).
- Wiederkehrendes Buendel: 1 Min, Schwelle 168, NY-Sitzung, Unfinished Business dabei (BT+UB oder alle drei), quer ueber Ausstiege/Stops positiv,
  z. B. alle drei / fest 3R: Jahr 1 n 38 PF 1,67 +0,17 R | Jahr 2 n 55 PF 1,72 +0,51 R. Nur ~0,15-0,2 Trades/Tag -> winzig, Sitzung nachtraeglich gewaehlt.
  → **Lektion 229: An Ausstieg/CRV/Kerzenlaenge liegt es nicht - der Einstieg selbst hat keine Kante. Einziger Rest-Hinweis: Unfinished Business am Extrem
  in NY auf 1 Min (selten). Nur Papierhandel/Beobachtung; Teilziele/Einstand/Nachziehen verbessern nichts (wie r348/r678).**

## Lektion 230 (28.11.2026) – Value-Area-Rotation (Robbins-Cup-Idee) + Absorption: keine Kante, auch nicht mit laufendem Profil und Teilgewinn am POC (r699)
- Vorab 5df5c85. RTH; Profil Vortag bis 10:00, dann laufendes RTH-Profil (70 %); Docht beruehrt VAH/VAL, Schluss zurueck, Big Trade im Docht + POC/UB;
  Stop 3 Ticks hinter Kugel/POC; Ausstiege POC / Haelfte POC + Runner (Einstand) bis Gegenkante / Gegenkante / 3R; 1/2/3/5 Min; MNQ-Ticks 11/2024-11/2026.
- Nutzer-Variante 1 Min, Haelfte POC + Runner: Jahr 1 174 Trades, Treffer 37 %, PF 1,13, -0,01 R | Jahr 2 172 Trades, PF 0,85, -0,05 R; Jahr 2 nicht ueber Zufall.
  Alles am POC 1,09/0,96; Gegenkante 1,33/0,73; 3R 1,01/0,92. Laengere Kerzen schlechter. Stops ~15 Pkt -> nur ~0,7 Trades/Tag.
- VA-Abpraller OHNE Absorption: 10 Trades/Tag, PF 0,78-0,93 (wie r250). Absorption an der Kante (Tol 4, 15-min) 1,06/1,05 vs. nicht an der Kante 0,87/1,00:
  die Kante hilft minimal, macht aber nichts profitabel. Vortags-Profil allein: wenige Trades, meist schlecht; laufendes Profil ~ Nutzer-Variante.
- Vorab-Auswahl: Vortag/BT/2 Min/3R PF 3,72 -> Jahr 2 0,67 (Ueberanpassung). PF > 1,2 & R > 0 in beiden Jahren: 0,4 % (unter Zufallsniveau).
  → **Lektion 230: Value-Area-Rotation bleibt auch mit laufendem Profil, Absorptions-Einstieg und POC-Teilgewinn ohne Kante (bestaetigt Lektion 19).
  Wettbewerbs-Strategien leben von Auswahl und Ermessen, nicht von der mechanischen Regel (wie Lektion 36).**
- Nachtrag 28.11.2026: Der Nutzer hat die 5 echten ATAS-DLLs geschickt. KernBotF6 und GoldNachtAltNeu bauen dagegen ohne Fehler und ohne Warnung
  (Signaturen der Platzhalter stimmten). Fertige DLLs geliefert (nicht im Repo, ATAS-Bibliotheken auch nicht). Strategien-Ordner laut ATAS-Hilfe:
  Dokumente\ATAS\Strategies (meine Batch hatte zuerst %APPDATA% benutzt - korrigiert).

## Lektion 231 (28.11.2026) – Absorption an den VWAP-Baendern (1-3 Sigma, RTH- und Tages-VWAP): keine Kante; nur +-3 Sigma auf 5 Min als schwacher Hinweis (r700)
- Vorab 3a1a7fa. Docht erreicht das aeusserste Band, Schluss zurueck, Big Trade im Docht + POC/UB; Ziele naechstinneres Band / VWAP / Haelfte + Runner / 3R.
- Nutzer-Variante (RTH-VWAP, jedes Band, Haupt 168, 1 Min, Haelfte Band + Runner VWAP): Jahr 1 317 Trades, PF 0,74, -0,16 R | Jahr 2 300 Trades, PF 0,85, -0,15 R;
  nicht ueber Zufallsrichtung. Alle Ausstiege 1 Min negativ (0,70-0,87). Band-Abpraller ohne Absorption 0,80-0,96, Absorption nicht am Band 0,73-1,01.
- Vorab-Auswahl: Tag-VWAP, 3 Sigma, 5 Min, Haelfte + Runner PF 2,05 -> Jahr 2 0,50. PF > 1,2 & R > 0 in beiden Jahren: 0,6 % (8 von 1.292).
- Diese 8 sind alle "3-Sigma-Band, 5 Min" (z. B. Tag-VWAP, BT 168, Ziel VWAP: Jahr 1 n 79 PF 1,42 +0,18 R | Jahr 2 n 99 PF 1,71 +0,42 R).
  Logisch (extreme Abweichung -> zurueck zum VWAP), aber unter Zufallsniveau als Anteil und nachtraeglich gefunden -> nur beobachten.
  → **Lektion 231: VWAP-Baender machen das Absorptions-Muster nicht profitabel, ebenso wenig wie Value Area (r699), Sitzung oder Ausstieg (r698).
  Einziger Rest: Fade am 3-Sigma-Band zurueck zum VWAP auf 5 Min - als eigene Idee ohne Orderflow vorab neu testen, falls gewuenscht.**
- Nachtrag (Nutzerwunsch "kombiniere beides"): Big Trade im Docht + POC oder UB, Tages-VWAP, Schwelle 168, Ziel VWAP - war schon Teil des r700-Rasters:
  jedes Band 1-5 Min PF 0,66-0,92 (beide Jahre negativ); 2-3 Sigma 0,62-0,97; nur 3 Sigma: 1 Min J1 n 27 R -0,35 | J2 n 46 R +0,02; 5 Min J1 n 41 PF 0,94 R -0,20 |
  J2 n 56 PF 1,49 R +0,13; NY-Filter ohne klare Verbesserung. Die POC/UB-Bedingung macht den 3-Sigma-Hinweis schwaecher (mit "nur BT" waren es +0,18/+0,42 R).
  Keine neue Erkenntnis moeglich: Kombination nachtraeglich aus denselben Daten gewaehlt. Echter Test nur fuer den VWAP-Teil auf Minutendaten 2019-2024 (ohne Orderflow).

## Lektion 232 (28.11.2026) – VWAP-Band-Rueckkehr optimiert (2.000 Varianten, MNQ 1 Min 2021-26): nichts haelt, der Fade ist sogar schlechter als die Gegenrichtung (r701)
- Vorab 9ca97f3. Anker Tag 18:00 / RTH 09:30; Baender 2/2,5/3/3,5 Sigma; Kerzen 1/3/5/15 Min; Einstieg Schluss zurueck oder Limit am Band; Stop hinter Docht oder
  k+0,5/k+1 Sigma; Ziel VWAP / inneres Band / Haelfte + Runner / 1R / 2R; Sitzung alle/Asien/London/NY. Entwicklung 2021-23, Test 2024, Info 2024-26.
- Hinweis aus r700 ohne Orderflow (Tag, 3 Sigma, 5 Min, Docht, Ziel VWAP, alle): PF 0,89 / 0,91 / 0,97 - negativ in allen drei Zeitraeumen (~900 Trades/Jahr).
- Optimierungs-Gewinner (Tag, 3,5 Sigma, 1 Min, Stop k+1 Sigma, 2R, London): Entw PF 1,39 (R -0,03) -> Test 1,10 -> Info 0,92. Durchgefallen.
- Familie: PF > 1 in Entw UND Test 1,8 % (Gegenrichtung 5,1 %), in allen drei 0,6 % (Gegenrichtung 1,6 %); 0 Varianten mit PF > 1,2 und R > 0 in allen drei.
  Median-PF 0,82 / 0,86 / 0,90. Asien am schlechtesten (0,73/0,69/0,85).
  → **Lektion 232: Die Rueckkehr von VWAP-Baendern zum VWAP ist auf MNQ keine Kante - in keiner Sitzung, keiner Kerzenlaenge, keinem Band, mit keinem Ausstieg.
  Der 3-Sigma-Hinweis aus r700 war Zufall der Auswahl. Damit ist die Familie Absorption / Value Area / VWAP-Baender (r697-r701) abgeschlossen.**

## Lektion 233 (28.11.2026) – Absorptions-Muster auf BTC (unabhaengiger Markt, echter Orderflow): brutto kaum etwas, nach Kosten klar negativ (r702)
- Vorab 4783e7e. Binance BTCUSDT Spot aggTrades 03-11/2026 (262 Tage), Big Trade >= 10 BTC (Seltenheit wie 168 MNQ), Zeilen 1 $; Entwicklung Maerz-Juni, Test Juli-November.
- Hauptregel 3R: brutto PF 0,95 / 1,03, R +0,06 / +0,13 (nicht ueber Zufallsrichtung); mit CME-Micro-Bitcoin-Kosten 0,025 %/Runde PF 0,69 / 0,76, R -0,46 / -0,38;
  Binance-Taker 0,08 % PF 0,37 / 0,42. Stop im Median nur 51 $ (0,07 %) -> Kosten ~0,35 R je Trade fressen alles.
- Ohne Big Trade (Docht + 15-min-Extrem + POC/UB): brutto PF 1,11 / 1,14, R +0,19 / +0,18 bei ~180 Trades/Tag - eine kleine BRUTTO-Rueckkehr am 1-Min-Extrem,
  nach Kosten aber -1,3 / -1,8 R (winzige Stops). Nicht handelbar mit Taker-Gebuehren.
- Vorab-Auswahl (CME-Kosten): BT+UB, 10 BTC, USA-Stunden, 5R: PF 1,79 -> Test 1,05 (R -0,14). PF > 1,2 & R > 0 in beiden: 0 %. USA-Stunden am besten (Median 0,93/0,88).
  → **Lektion 233: Auch auf BTC traegt das Big-Trade-Absorptions-Muster nicht. Der Big Trade verbessert nichts gegenueber der reinen Docht-Rueckkehr; die kleine
  Brutto-Kante am Extrem ist kleiner als jede Gebuehr. Fuer Scalps mit 1-Min-Stops muss die Brutto-Kante > ~0,4 R sein - das liefert kein getestetes Orderflow-Muster.**

## Lektion 234 (28.11.2026) – Kursproportionale Stop-Grenze besteht den Aussertest NICHT; die feste 150-Pkt-Grenze bleibt (r703)
- Vorab aa0de28. Hypothese aus r670b (Lektion 211): Grenze 0,87 % vom Kurs (~250 Pkt) statt 150. Pruefung auf 11/2024-11/2026 (dort nicht gefunden), 3 MNQ, Kosten 1,74 Pkt.
- F5: 150 -> Sharpe 2,56, 2.267 $/Monat, PF 1,51 | proportional -> 2,35, 2.140 $, 1,46 | ohne Grenze -> 2,34. Jahr 2 klar schlechter (1,88 statt 2,25).
- V2: 150 -> Sharpe 2,75, 2.410 $/Monat | proportional -> 2,01, 1.995 $, Rueckgang 10.343 statt 7.112 $.
- Die zusaetzlichen A-Trades mit sehr weitem Stop (hyper-volatile Tage, z. B. April 2025) verlieren im Schnitt; die feste Grenze filtert sie sinnvoll.
  → **Lektion 234: Ein Nebenbefund aus dem Langzeittest haelt auf neuen Daten nicht - die heutige Einstellung (Stop hoechstens 150 Pkt) bleibt. Gut, dass vorab getestet wurde.**
- Nachtrag ATAS (r704): Im 5-Tage-Replay fehlt der Verlauf fuer ATR (14 Tage) bzw. ATR20 (20 Tage) -> kein Signal. Neues Feld "Vorgaben" (ATR/Vortag je Tag);
  simuliert: 5-Tage-Lauf mit Vorgaben = exakt dieselben Trades wie der volle Lauf (MNQ beide Testwochen, Gold). DLLs neu gegen echte ATAS-Bibliotheken gebaut.

## Lektion 235 (28.11.2026) – Alle Key-Level als Zonen + Absorption 1:1 (mit und ohne Volumenfilter): keine Kante, nach Kosten klar negativ (r705, r706)
- Vorab r705 f3b807c, r706 930d1e8 (Nutzer waehrend des Laufs: "auch einen Volumenfilter mit rein"; r705-Lauf nach 2 Min ohne Ergebnis gestoppt,
  r706 fuehrt den r705-Code unveraendert aus + Volumen-Merkmale). MNQ-Ticks 11/2024-11/2026, 506 Sitzungen, 24 Zonentypen (VWAP Tag/Woche/Monat; POC/VAH/VAL
  von Vortag, heute, Vorwoche, Monat, Vormonat; PDH/PDL, PWH/PWL, letzte 4h-Kerze), Big Trade >= 168 im Docht + POC aussen/UB, Stop 3 Ticks hinter Kugel/POC.
- Nutzer-Regel (Toleranz 4 Ticks, 1:1): Jahr 1 807 Trades, 49,3 % Treffer, PF 0,90, R -0,094 | Jahr 2 1.240 Trades, 48,8 %, PF 0,90, R -0,094 (-8 $/Tag je MNQ).
  Zufallsrichtung 95 %: -0,054/-0,060 -> nicht besser als Zufall. 2R/3R schlechter (R -0,13 bis -0,28). Absorption ohne Zone R -0,12; Zone ohne Absorption -0,22 bis -0,29.
- Volumenfilter (Haupttest RVOL >= 2 = Kerzenvolumen >= 2x Mittel der 20 Kerzen davor): Jahr 1 PF 0,87 / R -0,097, Jahr 2 PF 1,02 / R -0,060 -> NEIN.
  Weitere (Hinweis): RVOL 1,5/3, Docht-Anteil 30/50 %, Big Trade 300/500, RVOL+Docht: in keinem Jahr-Paar beide PF > 1,2; R ueberall <= +0,04.
- Brutto ist das Muster eine Muenze (Treffer ~49 % bei 1:1); die Kosten (~1,1 Pkt bei Median-Stop 12,5 Pkt = 0,09 R) machen es negativ.
  Beschreibend: Trades an 4+ Zonen gleichzeitig R +0,07 (41 Trades), td_POC / VWAP_W / pd_VAL leicht positiv, VWAP_M / pm_POC / pw_POC klar negativ - alles nachtraeglich, klein.
  → **Lektion 235: Mehr Zonen und ein Volumenfilter machen aus dem Absorptions-Muster keine Kante. Die Familie (r697-r706, MNQ und BTC, 1-15 Min, VA, VWAP,
  Bander, alle Key-Level, Volumen) ist damit abgeschlossen: Orderflow-Absorption mit engem Stop traegt die Kosten nicht.**

## Lektion 236 (28.11.2026) – Alles zusammen (MNQ V2 + Gold + BTC + Oel) 2021-2026: ~1.750 $/Monat, PF 1,36-1,39; BTC und Oel bringen fast nichts (r707)
- Vorab ee7323f, beschreibend, Groessen vorab: 3 MNQ (Sperre 600 $), Gold ALT+NEU 1+1 MGC, BTC US-Vormittag MBT mit 300 $ Risiko, Oel WTI Vorwochen-Ausbruch
  (0,25 ATR/2R) MCL mit 300 $ Risiko. 2021-01..2026-10 (70 Monate), netto, ohne Prop-Regeln. Kontrolle MNQ V2 11/2024-11/2026: 2.359 $/Monat (r703: 2.410).
- MNQ V2: 1.306 $/Monat (Median 1.164), PF 1,35, 76 % Plus-Monate, Rueckgang 7.559 $, Sharpe 1,75; Jahre 13,8k/13,1k/9,0k/5,7k/27,0k/22,8k.
  Gold: 276 $/Monat (Median 52), PF 1,72, 53 % Plus-Monate, Rueckgang 3.297 $ - fast alles 2025-26 (4,6k/12,5k), 2021-23 ~0.
  BTC (nur Papier): 158 $/Monat, PF 1,41, Rueckgang 2.629 $, 2025 -1.118 $. Oel (nur 2021-23, kostenlose Daten enden 12/2023): 6 $/Monat, PF 1,02, Rueckgang 4.937 $.
- Kern MNQ V2 + Gold: 1.582 $/Monat, PF 1,39, 76 % Plus-Monate, schlechtester Monat -3.921 $, Rueckgang 8.669 $, Sharpe 2,01.
  + BTC: 1.740 $/Monat, PF 1,39, Rueckgang 8.295 $, Sharpe 2,14. + Oel: 1.746 $/Monat, PF 1,36, Sharpe 2,11 (Oel nur Laerm).
  Tageskorrelationen alle |r| <= 0,08 -> Streuung hilft dem Rueckgang etwas, aber die Ertragsquelle bleibt der MNQ-Bot (~75 %).
  → **Lektion 236: Mehr Maerkte bringen nur dann mehr, wenn jeder Baustein eine eigene Kante hat. BTC (+158 $/Monat, unbestaetigt) und Oel (0) aendern das Bild
  kaum. Bei dieser Groesse liegt der groesste Rueckgang bei ~8.300 $ -> fuer 50K-Konten mit 2.000 $ Trailing-Grenze viel zu gross (siehe Lektion 222: FTMO/100K).**

## Lektion 237 (28.11.2026) – Investor-Rechnung: nur statische CFD-Konten tragen die Skalierung; Konten mit nachlaufender Grenze und Alpha Capital fallen raus (r708, r709)
- r708 (1 -> 5 -> 10 -> 20 -> 40 Konten, MNQ V2 7 MNQ + Gold 2+2 MGC je Konto, Grundlagen MT5-Berichte / Tickdaten / Langzeit 2021-26): FTMO 100K je Konto
  Median 1.949 $/Monat (Langzeit) bzw. 4.610 $ (letzte 2 Jahre); LucidFlex 150K bei dieser Groesse zu eng (2 Verluste = Bruch, Langzeit 326 $/Monat, halbe Groesse 144 $).
  MT5-Bericht des Nutzers (MNQ V2 0,7 Lot) = 5.636 $/Monat vs. eigene Tickdaten 5.623 $ -> Plattform bestaetigt die Zahlen.
- r709 (Nutzer: nur FTMO + statische CFD-Anbieter, Ziel 2 Mio.): Stufen 1 FTMO -> 4 FTMO (400K-Grenze) -> +4 The5ers -> +8 Hola Prime -> +4 weiterer Anbieter.
  Langzeit, selbstfinanziert: 400K nach Median 13 Monaten, 2 Mio. nach 17 (98 % der Pfade), Kasse nach 36 Monaten Median 968k $ (5 %: 94k), Eigeneinsatz Median 593 $;
  Endausbau ~39k $/Monat (Langzeit) bzw. ~94k $ (letzte 2 Jahre), schwaches Jahr ~8k $. Investorgeld beschleunigt nur wenig (2 Mio. nach 15 statt 17 Monaten, Bedarf ~6.700 $).
- Anbieter-Pruefung: FTMO max. 400.000 $ je Trader/Strategie; Alpha Capital erlaubt nur Trade-Management-EAs (autonome EAs verboten) -> ungeeignet;
  The5ers/Hola Prime erlauben eigene EAs, Obergrenzen nicht amtlich belegt.
  → **Lektion 237: Fuer Bot-Skalierung zaehlen drei Dinge: feste (statische) Verlustgrenze, ausdrueckliche EA-Erlaubnis und die Obergrenze je Trader/Strategie.
  Mehr Konten vervielfachen Ertrag UND Risiko (alle handeln dieselben Signale); geplant wird mit der Langzeit-Grundlage, nicht mit den zwei sehr guten Jahren.**

## Lektion 238 (28.11.2026) – MCL/Oel: EIA-Bericht, Intraday-Momentum zur Settlement-Zeit und Drift nach dem Settlement tragen NICHT (r711)
- Vorab (Commit vor dem Lauf). Kostenlose HistData-Minuten: WTI 2017-01..2023-11 (HistData bietet WTI danach nicht mehr an), Brent bis 11/2026.
  Entwicklung WTI 2017-21, Tests WTI 2022-23 und Brent 2024-26; Ergebnis in R (netto/ATR20), Kosten 0,035 $/bbl je Runde (MCL).
- 288 Varianten in 3 Familien (A EIA Mittwoch 10:30, Kontrolle Di+Do; B erste halbe Stunde -> letzte halbe Stunde vor Settlement 14:30; C nach dem Settlement):
  0 robuste Varianten in jeder Familie (Zufall-Maximum 2-38). Mittel R je Trade -0,02 = genau die Kosten -> brutto eine Muenze. Bestes EIA-Ergebnis (Fade 10:35->14:30)
  PF_R 1,25 in der Entwicklung, Test WTI 2022-23 nur 0,46. Zeitachse geprueft: 1-Min-Bewegungen > 0,1 ATR um 10:30 fast nur am EIA-Mittwoch.
  → **Lektion 238: Die bekannten Oel-Zeitpunkte (EIA, Settlement) bewegen den Preis stark, aber nicht vorhersagbar in eine Richtung. Zusammen mit r681/r682
  (uebertragene Regeln und WTI/Brent-Landschaft nur knapp) gibt es fuer MCL intraday keinen Kandidaten. Offene Richtung: langfristige Trendfolge auf Tagesbasis
  (lange freie Tagesreihen noetig, Download nur mit Nutzer-Okay).**

## Lektion 239 (28.11.2026) – Oel auf Tagesbasis: Trend + Carry (Backwardation) besteht 18 Jahre Aussertest - erster echter MCL-Kandidat, aber bescheiden (r712)
- Vorab (Commit vor dem Lauf). Kostenlose Daten (Datenrepo BTC: eia/, cftc/): NYMEX-Crude Kontrakt 1-4 taeglich 1985..2024-04 (EIA hat die Reihe 04/2024 eingestellt),
  WTI-Spot bis 11/2026, CFTC COT 1986-2026. Gerollter Front-Kontrakt (Verfall 3 Handelstage vor dem 25.; Pruefung: Versatz 0 passt klar am besten), Kosten 0,035 $/bbl.
  Entwicklung 1986-2005, Test 2006-2024 einmal; risikonormiert (Tagesergebnis / 60-Tage-Std.-Abw.).
- Familien gegen zirkulaer verschobene Signale: Trend 11/12 robust (verschoben 95 % = 6), Carry 4/4 (2), Trend+Carry 4/4 (2) -> tragen; COT traegt nicht.
  Auswahl vorab: Trend 60 Tage + Carry C1-C2 (nur handeln, wenn beide gleich): Entwicklung Sharpe 0,68 -> Test 0,55, 3/3 Bloecke, 13/19 Jahre -> BESTANDEN.
  Carry C1-C2 long/flat: 0,63 -> 0,41 (bestanden). Alle 4 Trend+Carry-Varianten im Test 0,40-0,62 mit 3/3 Bloecken. Buy & Hold gerollt im Test -0,11 (Contango kostet).
- In Dollar (1 MCL fest): Test 18.596 $ in 18 Jahren (~1.000 $/Jahr), davon 10.160 $ allein 2008; groesster Rueckgang 9.620 $; 10,5 Trades/Jahr, PF 1,70, Haltedauer Median 4 Tage.
  Korrelation zu MNQ V2 / Gold 0,09 / 0,04 (Tage 2021-24). Trend allein auf WTI-Spot 2024-26 schwach (Sharpe -0,40); Trend+Carry dort mangels Kurve nicht pruefbar.
  → **Lektion 239: Bei Oel steckt die Kante nicht im Tagesverlauf, sondern in der Terminkurve: Backwardation (Kontrakt 1 teurer als 2) + mittelfristiger Trend.
  Das ist ein echter, langer Aussertest - aber eine bescheidene Kante (Sharpe ~0,5) mit mehrtaegigen Positionen: geeignet als Beimischung auf eigenem Konto oder
  CFD-Swing-Konto, nicht fuer Futures-Prop-Konten mit Pflicht zum Tagesschluss.**

## Lektion 240 (28.11.2026) – Horizont erweitert: Trend+Carry traegt bei Heizoel, nicht bei Benzin/Erdgas; Goldman Roll und Lagerbestaende tot (r713, r713b)
- Vorab (Commit vor dem Lauf), kostenlose EIA-Daten (Erdgas-Futures, US-/Cushing-Bestaende neu im Datenrepo).
- EIGENER FEHLER: Das vorab geplante datengetriebene Rollen traf an Rohoel nur 19 % der echten Wechseltage (Tagesbewegungen ueberdecken den Spread) ->
  Teil 1 mit den Verfallsregeln der Boerse neu gerechnet (r713b), jede Regel per Versatz-Pruefung bestaetigt (Versatz 0 am besten in allen Maerkten).
- Teil 1 (Oel-Regel Trend 60 + Carry unveraendert): Heizoel Sharpe 0,43 (Test 2006-24 0,41, 3/3 Bloecke), Propan 0,81 (nur 1994-2009), Benzin 0,18, Erdgas 0,06
  -> 2 von 4 -> Vorab-Kriterium NICHT erfuellt. Energie-Portfolio 2006-24 Sharpe 0,46 (Rohoel allein 0,55) - Mischen hilft hier nicht.
  Carry versagt in den stark saisonalen Maerkten (Erdgas long/flat -0,11, Benzin 0,31/Test 0,06): dort spiegelt die Kurve die Jahreszeit, keine Knappheit (nachtraegliche Deutung).
- Teil 2 Goldman Roll (Spread Tag 4 -> 9): Rohoel 2005-10 +0,11 $/bbl (t 1,4), nach Veroeffentlichung 2011-24 +0,02 (t 0,8) -> tot; Erdgas 2011-24 sogar negativ (t -2,9).
- Teil 3 Lagerbestand vs. 5-Jahres-Mittel: Entwicklung Sharpe 0,10, Test 0,00 -> nichts; korreliert 0,27-0,42 mit Carry (gleiche Information, schwaecher).
  → **Lektion 240: Die Oel-Kante (Backwardation + Trend) ist echt, aber eng: sie gilt fuer Rohoel und Heizoel, nicht fuer saisonale Energiemaerkte.
  Bekannte, veroeffentlichte Anomalien (Goldman Roll) sind nach der Veroeffentlichung weg. Datengetriebene Hilfsschritte (Rolltage) immer gegen eine bekannte Regel pruefen.**

## Lektion 241 (28.11.2026) – Rohoel Kalender, Raffineriemarge, Brent-WTI: keine Familie traegt (r714)
- Vorab (Commit vor dem Lauf), Rahmen wie r712 (gerollter Front-Kontrakt 1986-2024, Entwicklung 1986-2005, Test 2006-2024).
- Kalender 1/10 robust (verschoben 95 % = 2): Jahreszeit-Regel Entwicklung Sharpe 0,77 -> Test -0,07 (Musterbeispiel Ueberanpassung); Monatswechsel 0,09/-0,15;
  Wochentage alle negativ; Verfallswoche nichts. Vor Feiertag Entwicklung -0,07, Test 0,41 (nicht vorab gewaehlt, nur Hinweis).
- Raffineriemarge: 0/5 robust in der Entwicklung (Sharpe 0,00-0,24), im Test aber 0,44-0,53 mit 3/3 Bloecken -> Regime-Wechsel nach 2006 denkbar, nur Hinweis.
- Brent-WTI-Spread: 0/4 (Entwicklung -0,27 bis 0,08); Spot 2024-26 positiv (0,30-0,55), aber nicht vorab tragend.
  → **Lektion 241: Saisonale und kalendarische Oel-Muster sind Zufall der Stichprobe. Die Raffineriemarge ist der einzige neue Hinweis, aber nur nach 2006 -
  dafuer braucht es neue Daten (ab 2024) als echten Test. Fuer MCL bleibt Trend + Carry (r712) die einzige bestaetigte Regel.**

## Lektion 242 (28.11.2026) – Reel-Regel "Kontext + Level + Orderflow" auf echten MNQ-Ticks: keine Kante (r715)
- Regel aus dem Instagram-Reel (tradingelder): Value wandert (Vortags-POC ueber Vorvortags-VAH bzw. heutiger POC ueber Vortags-VAH),
  Ruecksetzer an P1/P2-VAH/VAL oder Naked POC, gefangene Gegenseite (Big Trade komplett jenseits des Koerpers) + Delta.
  Vorab nacht/r715_vorab.json (Commit 96202a9), 2 Jahre MNQ-Ticks, Jahr 1 Entwicklung, Jahr 2 Test, 1008 Varianten.
- Haupt-Regel (= NorthTrader-Bot Standard, BT168 + Delta >= 1): nur 11 Trades in 2 Jahren (4 / 7) - eine Verkaeufer-Order >= 168
  unter dem Koerper UND positives Delta in derselben Kerze ist selten. PF 0,80 / 1,01 -> durchgefallen (< 30 Trades).
- Kontext-Filter: Haupt-Regel vs. Kontext aus R je Trade -0,07 vs. 0,45 (Jahr 1) und 0,09 vs. -0,20 (Jahr 2) -> nicht in beiden besser.
- Vorab-Auswahl (beste Jahr-1-Variante: Kontext Vortag, alle Level, BT168, ohne Delta, 3R, ohne Einstand): Jahr 1 PF 1,77 (59 Trades)
  -> Jahr 2 PF 0,96, R -0,02 -> durchgefallen.
- Kerzen-Ersatz (was der NorthTrader-Backtest ohne Orderflow-Historie handelt): PF 0,66 / 0,85.
- Familie: 11 % der Varianten PF > 1 in beiden Jahren (r699: 9 %), 2,7 % PF > 1,2 & R > 0. Auffaellig nur BT168 ohne Delta
  (Median PF 1,19 / 1,25, ~55 Trades je Jahr), aber BT100 (PF 0,95 / 1,00) und BT250 (0,59 / 1,30) tragen nicht -> keine robuste
  Schwelle, vermutlich Zufall; selbst wenn echt: ~10-30 $ im Monat je MNQ.
  → **Lektion 242: Ein Kontext-Filter macht aus Absorption an Levels keine Kante. Die Orderflow-Familie (r697-r700, r705, r715) bleibt
  geschlossen. "Context, location, trigger" klingt nach System, ist auf 2 Jahren echter Ticks aber nicht besser als Zufall.**

## Lektion 243 (28.11.2026) – Live-Konto-Ideen: Gewinner ueber Nacht halten hilft MNQ nicht; Gold-Longs in die Asien-Nacht nur formal - Nutzer will kein Uebernacht (r721-r724)
- r721/r722: MT5-Test des Nutzers (Vantage-EA V2, Zinseszins 2 %, NAS100ft 2024-01..2026-11) gegen Python: 495/509 Trades gleich, 98 % gleicher Ausgang,
  Punkte +10.938 vs +10.766; +511 % vs +404 %; groesster relativer Rueckgang in beiden 32,5 % (Jan-Apr 2024). Eigener EA-Fehler: an US-Feiertagen/Halbtagen
  (Schluss ~13:00 NY) kam der 15:55-Ausstieg nie -> 4 Trades ueber Nacht (bis 32 Std.) -> Kern_Bot_NAS100_V2_Vantage_Feiertag_EA.mq5 (Ausstieg 12:55).
  Bericht lief mit "Gewinn in Pips": Prozente gueltig, Lots/Dollar nicht.
- r723: Risiko waechst mit dem Konto (Stufen 1 -> 2 %, unter Start 0,75/0,5 %): liegt zwischen fest 1 % und fest 2 %; 2024-26 +212 % bei 18 % Rueckgang
  (fest 2 %: +395 % / 36 %); 36-Monats-Bootstrap Median x2,6, Rueckgang > 30 % in 7 % (fest 2 %: 30 %). Kein Trick, nur andere Mischung aus Ertrag und Rueckgang.
- r724 (Vorab bf97ba8): MNQ V2 M1 Gewinner bis 09:25 / M2 bis 15:55 naechster Tag / M3 Feiertage auslassen -> ALLE nicht bestanden
  (Entw. +72,9 R -> +57,3 / +61,6 / +72,4 R; Feiertags-Trades waren leicht positiv).
  Gold GNF: G1 Long-Gewinner bis 02:00 3/5 Bloecke (nicht bestanden); G2 alle offenen Longs bis 02:00 formal BESTANDEN (4/5, +4.504 statt +2.859 $/oz,
  aber 2021-23 schwaecher und vor allem 2024-26 getragen); Kontrolle C1 Short-Gewinner ueber Nacht 0/5 (passt zur Asien-Drift).
  Nutzer danach: "kein Uebernacht mehr" -> G2 wird nicht verfolgt.
  → **Lektion 243: Ueber Nacht halten verbessert den MNQ-Kern nicht; bei Gold traegt nur die bekannte Asien-Drift (Longs), und das ist fuer den Nutzer ausgeschlossen.
  Intraday bleibt das bestehende Setup (V2 + GNF) unverbessert; der wirksame Hebel ist die Risiko-Steuerung (Stufen), nicht eine neue Regel.**

## Lektion 244 (28.11.2026) – 1.752 neue Varianten nur mit MNQ- und Gold-Daten (Kreuz-Signale, Filter), nur intraday: nichts besteht (r725, r725b)
- Nutzer: "1000 neue Sachen", "kein Uebernacht", "nur MNQ und Gold". Vorab fa33877. Gemeinsame Tage 2021-01-04..2026-11-13 (Entw. 773 / Test 742).
- Raster 1.728 (Ziel MNQ <- Signal Gold und Ziel Gold <- Signal MNQ; 8 Einstieg/Ausstieg x 3 Fenster x 4 Typen mit/gegen/Aufholen/gegen-Aufholen x 3 Schwellen x 3 Stops):
  Ziel MNQ robust 4,3 % vs Muenze 4,9 % / Placebo 2,1 % -> Familie NICHT bestanden; Ziel Gold 1,3 % vs 2,2 % / 3,0 % -> NICHT bestanden.
  Einzige Haeufung (nur Hinweis): MNQ "gegen Aufholen" im Fenster letzte Stunde (MNQ-Vorboersen-Staerke relativ zu Gold, 09:30/10:00 -> 14:00/15:55) 8,3 % robust,
  Kandidaten Test-PF 1,16-1,37 - aber die Familie liegt unter der Muenze, also nicht verwertbar.
- 24 Filter (V2 durch Gold-Bewegung, GNF durch MNQ-Nacht/-Vortag): 0/24 ueber dem 95-%-Wert von 500 Zufallsfiltern in beiden Zeitraeumen.
  → **Lektion 244: Zwischen MNQ und Gold gibt es intraday keine nutzbare Kreuz-Information; die bestehenden Bots lassen sich durch den anderen Markt nicht filtern.
  Zusammen mit r724 (MNQ ueber Nacht schlechter) bleibt das Setup V2 + GNF intraday unverbessert. Mehr Varianten auf denselben Daten wuerden nur Zufallstreffer liefern.**

## Lektion 245 (29.11.2026) – BTC: laenger halten hilft nur der US-Vormittag-Regel ein wenig; Kapitulations-Kauf haelt auf ETH, aber nicht laenger halten (r730)
- Vorab deff4bd. Uebertragung der Gold-Erkenntnis (Longs laenger halten) auf die zwei BTC-Spuren, Haltekosten 0,05 %/Tag (Stress 0,10 %), Gegenprobe ETH.
- Familie A (US-Vormittag 09:30-11:00 -> 11:00-16:00, 0,08 %): A1 Longs bis 20:00 formal BESTANDEN: BTC PF 1,42 -> 1,44, Summe +119,9 -> +133,5 %, 4/5 Bloecke
  (2025-26 schlechter: +6,4 -> +1,8 %), ETH +45,9 -> +59,7 %. A2 00:00 / A3 04:00 / A4 alle bis 00:00 nicht bestanden (PF sinkt, 2025-26 negativ).
  Die Grundregel selbst bleibt schwach und nur Papier (ETH PF 1,13; 2025-26 fast null).
- Familie B (Kapitulations-Kauf z <= -4, 60 Min): 4/12/24 Std. halten alle schlechter (PF 1,37 -> 1,31 / 1,15 / 1,14). NEU als Nebenbefund: dieselbe Regel auf ETH
  2017-2026 PF 1,37 (+272 % Summe, 4 Bp) bzw. 1,31 (8 Bp) - der Kapitulations-Kauf haelt auf dem Nachbarmarkt (Abstuerze fallen aber oft zusammen).
  BTC zuletzt schwaecher: 2023-24 / 2025-26 je ~+15 % (4 Bp), ~+6 % (8 Bp).
  → **Lektion 245: Die Gold-Erkenntnis "laenger halten" ist marktspezifisch (Asien-Drift bei Gold). Bei BTC traegt nur eine kleine Verlaengerung bis 20:00 bei der
  ohnehin schwachen US-Vormittag-Regel; der Kapitulations-Kauf lebt von der ersten Stunde nach dem Absturz. Bester BTC-Kandidat bleibt der Kapitulations-Kauf
  (60 Min), jetzt auch auf ETH bestaetigt - klein, mit Notfall-Stop, und zuletzt mit weniger Ertrag.**

## Lektion 246 (29.11.2026) – Nacht-Suche BTC/ETH + Oel "komplett anders": Querschnitt, Stimmung, Mehr-Coin-Kapitulation, BTC->Alts, neue Oel-Familien - nichts besteht (r731-r734, r736)
- r731 Krypto-Querschnitt (Binance 1d, ~40 Coins inkl. delisteter, Top 20 nach Umsatz, woechentlich, 10 Bp/Seite, 200 Zufalls-Rangfolgen): 0/22 robust.
  Querschnitt-Momentum 14/28 Tage in 2020-22 stark (Sharpe 1,1-1,3), ab 2023 weg (0,2 / -0,3) - typische abgenutzte Anomalie. Zeitreihen-Trend nicht besser als
  zufaellige Vorzeichen (Krypto-Beta), Niedrig-Volatilitaet nichts.
- r733 Fear & Greed Index (alternative.me 2018-2026) als Signal: 0/48. "Angst kaufen" nicht besser als Zufallstage; "Gier verkaufen" klar negativ (Trend laeuft weiter).
  -> Antwort auf "Bot liest Nachrichten": eine verdichtete Stimmungszahl taugt nicht als Signal; echte Schlagzeilen-Historie fehlt kostenlos.
- r732 (Binance 1h, ~40 Coins): Kapitulations-Kauf ueber alle Coins 1/6 robust (nur z <= -5, 4 Std.: PF 1,85 -> 1,22, mit 20 Bp 1,12) -> Familie nicht bestanden;
  BTC-Schock -> Alts in BTC-Richtung 0/12, klar negativ (PF 0,6-0,9) - nach BTC-Ausschlaegen laufen Alts eher zurueck, aber nach Kosten auch gegen ~0.
- r734 Oel taeglich (EIA 1986-2024): Extremtage (Umkehr/Fortsetzung), Kurvenwechsel, Kurvenextrem, Wochentag - keine Familie besteht (Kurvenextrem "mit" = Carry).
  O4 Vol-gesteuerte Groesse fuer Trend 60 + Carry: Test-Sharpe 0,63 statt 0,55 (bestanden) - r736 Gegenprobe: nur Heizoel ebenfalls besser, Erdgas/Propan/Benzin
  schlechter (1/4) -> nicht bestaetigt; Energie-Portfolio 0,46 -> 0,52.
  → **Lektion 246: Auch "komplett andere" Ansaetze (Querschnitt, Stimmung, Lead-Lag ueber 40 Coins) finden bei Krypto nach 2022 keine Kante - Querschnitt-Momentum
  war echt, ist aber verschwunden. Bei Oel bleibt Trend+Carry der einzige Kandidat; Feinschliff (Vol-Steuerung) haelt auf den Nachbarmaerkten nicht.**
- Nachtrag r735 Funding-Querschnitt (Binance USDT-M Funding 2020-2026, ~40 Perps, woechentlich, Kurs + Funding, 200 Zufalls-Rangfolgen): 0/8 robust.
  Niedriges Funding long / hohes short traegt nicht (Test -0,6 bis +0,1); einzig "Aenderung des Fundings 7 gegen 30 Tage" in beiden Zeitraeumen leicht positiv
  (Sharpe 0,46/0,36 bzw. 0,66/0,43), aber unter dem 95-%-Wert der Zufalls-Rangfolgen -> nicht verwertbar.

## Lektion 247 (29.11.2026) – "Was bei BTC die letzten 2 Jahre krass lief" nachkaufen funktioniert nicht (r738)
- Vorab a664689. BTC-Landschaft r671 B (1.980 Varianten, 0,08 %). (a) Top der letzten 2 Jahre (11/2024-10/2026): PF 1,9-2,9, aber nur 32-60 Trades;
  50 Varianten mit PF >= 1,5, davon 26 vorher PF < 1. Einzige Ausnahme mit gleichbleibender Staerke: 08:30-11:00 -> 11:00-16:00 mit, k 1,5 (PF 1,87 / davor 1,79,
  81 Trades) - die schon in r671 gefundene Variante, die auf ETH nicht bestaetigt wurde (Lektion 213).
- (b) Walk-forward (alle 6 Monate die Top 10 der letzten 24 Monate handeln, 2020-2026): Folge-PF > 1 nur in 43 % der Halbjahre, Mittel 0,87; 2025-2026 durchweg
  0,39-0,64 (schlechter als Zufallsauswahl). Rueckblick-PF der Sieger 2,5-13,7.
  → **Lektion 247: Die Sieger der letzten zwei Jahre sind bei BTC fast immer Glueck (wenige Trades, viele Varianten). Wer sie nachkauft, verliert im naechsten
  Halbjahr eher - zuletzt besonders deutlich. Nur Regeln, die vorher UND nachher halten (und auf einem Nachbarmarkt), kommen in Frage.**

## Lektion 248 (29.11.2026) – "Was lief die letzten 4 Jahre in JEDEM Jahr?" (r740)
- Vorab 6a0f689. Kandidaten je Jahr 2023/24/25/26 (8 Bp): ETH Kapitulations-Kauf ohne Stop 1,21/1,52/1,04/1,38 (gesamt 2017-26 1,31) - jedes Jahr > 1;
  BTC Kapitulation nicht (0,97/1,13/1,19/0,95). BTC US-Vormittag: Signal 08:30-11:00 k1,0 Stop 0,5: 1,23/1,57/1,14/1,28 (gesamt 1,36, 479 Tr.);
  08:30 k1,5 ohne Stop 1,51/1,41/2,66/2,28 (gesamt 1,81, nur 209 Tr.); 09:30 k1,5: 2,12/1,59/1,28/1,83 (1,49). ETH US-Vormittag 09:30 k1,0: 1,06/1,09/1,70/1,61 (gesamt nur 1,13).
- Walk-forward "4 Jahre jedes Jahr positiv" auf der BTC-Landschaft (2022-2026): Folge-PF > 1 in 60 % der Halbjahre, Mittel 1,10, in 80 % ueber Zufall ->
  Vorab-Kriterium (70 %) verfehlt, aber klar besser als "letzte 2 Jahre" (Mittel 0,87).
  → **Lektion 248: Vier Jahre Konstanz sind ein besserer Filter als zwei Jahre, aber keine Garantie. Was ueber 2018-2026 UND in jedem der letzten 4 Jahre traegt
  (ETH-Kapitulation, BTC US-Vormittag ab 08:30), ist der beste verfuegbare Krypto-Kandidat - klein und auf Demo, weil die Auswahl nachtraeglich bleibt.**

## Lektion 249 (29.11.2026, r744) - Zinseszins BTC/ETH
- Die EAs rechnen die Groesse schon vom aktuellen Konto -> Zinseszins ist live automatisch an; r742 "ohne Zinseszins" war nur die Rechenweise.
- Allein bringen BTC (0,5 %) und ETH (20 %) je nur ~4 % im Jahr (x1,28 in 5,8 J.). Groesse x2: BTC+ETH 18 %/J., Rueckgang 15 %.
- Im Paket senkt Krypto x2 den groessten Rueckgang (19,6 -> 16,9 %), weil die Krypto-Bots kaum mit Nasdaq/Gold zusammenhaengen. x3 bringt mehr, aber ein ETH-Trade (-16 %) waere dann ~-10 % vom Konto.
- Vorsicht: beschreibend auf denselben Jahren, 2025-26 aussergewoehnlich; BTC/ETH schwaecher belegt als Nasdaq/Gold.

## Lektion 250 (29.11.2026, r747-r749b) - Spread, FTMO mit allen Bots, Lucid 50K Flex
- Krypto-Bots vertragen nur ~0,26-0,27 % Kosten je Runde (ETH PF 1,33 bei 0,08 % -> 0,83 bei 0,40 %). Vantage-Tester zeigt ETH-Spread 0,41 % -> ETH dort nicht handeln.
- FTMO 100K: Krypto klein halten (ETH 50 % Positionswert kann an einem Tag > 5.000 $ verlieren). Nasdaq+Gold+BTC 625 $ = Median 2.749 $/Monat (statt 2.379).
- Lucid 50K Flex: V2 3 MNQ + Gold 1+1 in der Eval, im Funded 2 MNQ + Gold 1 = robusteste Aufstellung (weniger Evals, besseres 5 %-Quantil);
  2021-26 nur ~130-320 $/Monat, letzte 2 Jahre ~500-800 $/Monat. Die Auszahlungsdeckel (2.000 $) und die 2.000-$-Verlustgrenze begrenzen stark.
- "Trade auslassen, wenn sein Stop die Verlustgrenze reissen koennte" friert das Konto ein (keine Trades mehr, keine Auszahlung) -> nie so bauen.

## Lektion 251 (29.11.2026, r752) - Wochentag weglassen? (alle 4 Bots, Lernen/Pruefen getrennt, vorab festgelegt)
- Index: Montag war in Lernen (2021-23) UND Pruefen (2024-26) der schwaechste Tag, aber in 2024-26 trotzdem im Plus (+0,15 R je Tag) -> weglassen kostet Gewinn (97 -> 83 R), PF nur 1,41 -> 1,45.
- Gold: schwaechster Lern-Tag Montag (2009-20) war 2021-26 der BESTE Tag (PF 2,81). BTC: Mittwoch 2021-26 leicht negativ, war 2018-20 aber der beste Tag (PF 4,29), Zufalls-p 0,11.
  ETH: Samstag im Lernen schlecht, im Pruefen gut; Dienstag/Donnerstag 2021-26 schwach, im Lernen normal.
- Mittwoch weglassen (Nutzer-Beispiel): bei keinem Bot echt (Gewinn sinkt bei Index/Gold/ETH, BTC +1,6 R bei p 0,11).
  → **Lektion 251: Der "schlechteste Wochentag" wandert von Zeitraum zu Zeitraum. Wochentag-Filter sind Rauschen - nicht einbauen (wie schon r299/r324/r333).**

## Lektion 252 (29.11.2026, r754/r754b) - Kalendermonat weglassen?
- Vorab-Regel (schlechtester Lern-Monat, wenn negativ): Index Apr, Gold Jun, BTC Maer -> im Pruefen jeweils weniger Gewinn; ETH Aug -> Pruefen +2,1 R (131,6 -> 133,7), PF 1,33 -> 1,37, Zufalls-p 0,20 -> nicht belegt.
- 5 von 48 Bot-Monaten sind in Lernen UND Pruefen negativ (Gold Maer/Mai/Jul, BTC Jan, ETH Aug); Zufall ergibt im Mittel 2,9 (95 %-Grenze 6, p 0,15) -> im Rahmen des Zufalls.
  Beitraege winzig (Gold je Monat -0,6 bis -3,4 R in 12 Jahren). Index-Juni 2024-26 stark negativ, 2021-23 positiv.
  → **Lektion 252: Wie bei Wochentagen gibt es keinen verlaesslich schlechten Kalendermonat. Hoechstens ETH-August beobachten (2017-20 sehr schwach, 2021-26 leicht negativ), nicht einbauen.**

## Lektion 253 (29.11.2026, r755-r758e) - Massive-Daten (2 Jahre Minuten, News ab 2021)
- Marktbreite (11 Nasdaq-Schwergewichte laufen mit) als Filter fuer den Nasdaq-Bot: im Lernen 2025 kein Gewinn -> kein Filter (Trades mit wenig Zustimmung liefen 2025 sogar am besten).
- News-Menge vor 09:30 (2021-2026): kein Fuenftel verlaesslich schlecht -> kein Filter. Stimmung (ab 07/2024): Trades GEGEN die Netto-Stimmung liefen 2025 UND 2026
  besser (+0,56/+0,49 R gegen +0,29/+0,24 R, je ~30 Trades) - nur Beobachtung, kein Filter (Regel waere nur Weglassen bei negativem Lern-Ergebnis).
- Gegenproben auf fremden Kursen: BTC 93 % gleiche Signaltage, PF 1,44 (Binance 1,43); ETH 91 % gleiche Trades, PF 1,45 (Binance 1,16); Gold Spot 93 % gleiche Tage,
  100 % gleiche Richtung, PF 2,56 (MT5 2,79). -> Die Kanten haengen nicht an einer Datenquelle.
- Eigene Fehler im Gegenproben-Skript (ETH-Zeitstempel in ms, Gold-ATR-Ende 1675 statt 1015, Gold-Ausstieg ueber Uhrzeit statt Sitzungsminute) - gefunden, weil das
  Ergebnis unplausibel war (PF 0,42 bei 100 % gleicher Richtung). → **Lektion 253: Unplausible Abweichungen bei gleichen Signalen sind fast immer Rechenfehler im Nachbau.**

## Lektion 254 (29.11.2026, r760) - Neue Strategien mit Massive-Aktiendaten (11 Nasdaq-Schwergewichte als CFDs, News)
- Vorab 20cc8e4. Lernen 12/2024-11/2025, Pruefen 12/2025-11/2026, Kosten 0,05 % je Runde, je Familie EINE Variante (bester Lern-Schnitt) einmal geprueft.
- A Eroeffnungsimpuls je Aktie (12 Varianten): gewaehlt k 0,15 / Stop 0,5 ATR / ohne Ziel: Lern-PF 1,00, Pruef-PF 1,01 (1.733 Trades), p 0,057 (streng je Tag 0,21) -> durch.
  Im Pruefen positiv nur NVDA/MSFT/GOOGL/TSLA - nachtraegliches Auswaehlen waere Datenschnueffeln. Auf dem Index (NQ) traegt die Regel, auf Einzelaktien nicht.
- B Querschnitt-Momentum (24): gewaehlt 10:00 staerkste Aktie kaufen bis 15:55: Lern-PF 1,06 -> Pruef-PF 0,85, p 0,61. Fast alle 24 Varianten im Pruefen < 1.
- D News-Schock (4): gewaehlt "gegen die Luecke" (>= 2x Median): Lern-PF 1,15 -> Pruef-PF 0,94, p 0,43. "mit Luecke >= 3x" im Pruefen 1,34, im Lernen 0,96 -> Zufall.
- E Uebernacht long: Lern-PF 1,15 -> Pruef 1,04 (+0,022 %/Nacht) - der bekannte Uebernacht-Effekt, aber kleiner als der CFD-Swap (~0,02-0,03 %/Nacht).
- Die naheliegende Alternative "bestehende Regeln auf fremde Maerkte" war schon erledigt: r681 (Lektion 220: GNF auf Silber PF 1,35, Indizes/Oel/Euro nichts),
  r672-r674 (Lektionen 213-215: BTC-Regel auf ETH PF 1,13). Deshalb keine neuen Downloads.
  → **Lektion 254: 0 von 4 neuen Familien bestehen. Einzelaktien sind fuer die Intraday-Regeln zu verrauscht, Querschnitt und News tragen nicht. Die drei Bots
  (Nasdaq, Gold, BTC) bleiben das Beste; weitere Suche auf denselben Daten liefert vor allem Zufallstreffer - besser Papier-/Live-Vorwaertstest der Bots.**

## Lektion 255 (29.11.2026, r761/r761b) - Devisen-Fixing (London/Tokio) und Gold/Silber-Verhaeltnis
- Vorab 3ab1f25 / r761b nach dem Lauf vor der Gegenprobe. Lokale Daten: EURUSD 1 Min 2013-26, Gold 5 s (Zeit im Speicher korrigiert), Silber 1 Min. Lernen 2013-19, Pruefen 2020-26.
- EIGENE FEHLER im 1. Lauf: Zeitstempel in Mikrosekunden statt Nanosekunden (asi8 // 1e9 -> 0 Trades) und Jahresmaske mit Tagen ohne Kurs - behoben, kein Einfluss auf die Auswahl.
- F1 London-Fixing 16:00 (12 Varianten, Richtung aus der Literatur fest): gewaehlt "vor 30 Min, Monatsende" Lern-PF 1,08 -> Pruef-PF 0,62 -> durch. Fast alle Varianten < 1.
- F2 Tokio-Fixing 09:55 JST: gewaehlt "EURUSD short 60 Min vor dem Fix am Monatsletzten": Lern-PF 1,25 -> Pruefen 1,41 (79 Trades, +1 Pip netto je Trade),
  p 0,015 gegen zufaellige Uhrzeiten -> formal BESTANDEN (Literatur: Gotobi/Monatsletzter, Importeure kaufen Dollar zum Fixing).
- r761b Gegenprobe (unveraendert auf Gold/Silber 2013-26): brutto zeigen alle drei Maerkte die Dollar-Staerke (EURUSD +0,014 %, Gold +0,020 %, Silber +0,056 %),
  aber Gold nach Kosten 0,00 % (PF 0,99, p 0,30 - im Rahmen der Uhrzeit-Streuung), Silber nach Kosten klar negativ -> NICHT bestanden. Korrelation Monate EUR/Gold +0,24.
- F3 Gold/Silber-Verhaeltnis gegen die Abweichung (8 Varianten): alle stark negativ (Lern-PF 0,37-0,70, Pruefen 0,34-0,79) - das Verhaeltnis laeuft im Trend
  (53 -> 79), Rueckkehr-Wetten verlieren plus Kosten/Swap. (Gegenrichtung = Verhaeltnis-Trend nicht vorab -> nur Hinweis.)
  → **Lektion 255: Der Tokio-Monatsletzte ist ein echter, aber winziger Dollar-Effekt (~1 Pip netto, 12x im Jahr = bei 10 Lots ~100 $/Monat) - fuer einen Bot zu klein,
  und die Gegenprobe auf Gold traegt nach Kosten nicht. Bester Pruefmarkt waere USDJPY (Gotobi-Effekt), dafuer fehlen lokale Daten (Download nur mit Nutzer-Okay).**

## Lektion 256 (29.11.2026, r763) - Risiko je Bot auf FTMO 100K optimiert: der heutige Plan bleibt
- Nutzer will Nasdaq/Gold/BTC optimiert statt neuer Strategien. Regel-Optimierungen sind ausgeschoepft (r602, r606, r662, r666, r674, r703, r724, r725, r730,
  r752, r754, r756/757) -> Konto-Ebene: 120 Kombinationen Risiko Nasdaq x Gold x BTC, FTMO-Regeln streng (offenes Risiko zaehlt), Vorab db49493.
- Lernen (Pfade aus 2021-23): gewaehlt Nasdaq 2.000 / Gold 0 / BTC 0 (Median 2.539 $/Monat vs. Plan 1.767), aber 72 % der Pfade mit geplatztem Funded-Konto.
- Pruefen (Pfade aus 2024-26): Plan 1.250/1.250/625 Median 3.941 $/Monat (geplatzt 32 %, echter Verlauf ab 01/2024 4.383 $/Monat) vs. Auswahl 3.729 (geplatzt 79 %)
  -> KEIN Wechsel. Gold und BTC trugen 2021-23 kaum (Summe +2,8 / +13,6 R), 2024-26 stark (+42 / +37 R) - darum waehlte das Lernen sie ab; Streuung ueber Bots hilft.
- Klippe: Nasdaq 1.500 -> 87 % geplatzt, BTC 1.000 -> 99 % geplatzt (Teil 2 ohne Stop: offenes Risiko gegen die 5.000-$-Tagesgrenze). Der Plan liegt knapp darunter.
  → **Lektion 256: Die Einsatzhoehen des FTMO-Plans sind schon das robuste Optimum. Mehr Einsatz bringt im Median kaum mehr, laesst Konten aber sprunghaft
  platzen. Nur auf die guten Lernjahre zu optimieren haette die zwei Bots abgewaehlt, die 2024-26 die Haelfte des Gewinns brachten.**

## Lektion 257 (29.11.2026, r762) - Gotobi/Tokio-Fixing auf USDJPY: NACH dem Fixing faellt USDJPY am Monatsletzten - erster echter Devisen-Kandidat
- Vorab ed21939, USDJPY HistData-Ticks 2013-01..2026-11 neu (Nutzer: "such weiter" auf die Download-Frage; Datenrepo e0b0f23), Kosten 1,0 Pip je Runde.
- H1 (r761-Regel unveraendert: long 60 Min VOR dem Fix am Monatsletzten): PF 0,98, p 0,20 -> NICHT bestanden (Lernen 0,69, Pruefen 1,28).
- H2 (18 Varianten, Auswahl im Lernen 2013-19): "short 2 h NACH dem Fix (00:55-02:55 UTC) am Monatsletzten" Lern-PF 1,87 -> Pruefen 2020-26 PF 2,86,
  +0,058 %/Trade (~8 Pip netto, ~57 $ je Standard-Lot), 83 Trades, p 0,001, 7/7 Jahre > 1 -> BESTANDEN.
- Robust: alle 6 "nach"-Varianten an Gotobi-Tagen/Monatsletzten in BEIDEN Zeitraeumen > 1 (Lernen 1,05-2,06, Pruefen 1,68-3,26); ohne die 3 besten Trades
  Schnitt +0,044 %; Median positiv. Gotobi W120 (alle 5./10./.../Monatsletzter, ~76/Jahr) Lernen 1,61 / Pruefen 1,68 - mehr Trades, nicht vorab gewaehlt.
- Risiko: schlimmster Trade -0,55 % (31.07.2023), groesste Gegenbewegung im Fenster 0,66 % - Monatsletzte fallen oft mit BoJ-Sitzungen zusammen -> Not-Stop noetig.
- Gegen r761: EURUSD zeigt das "nach"-Muster NICHT (Pruefen 0,49) -> der Effekt ist Yen-spezifisch (japanische Firmen am Fixing), kein allgemeiner Dollar-Effekt.
  → **Lektion 257: Erster Devisen-Kandidat mit echtem Aussertest und glatter Nachbarschaft: USDJPY nach dem Tokio-Fixing am Monatsletzten verkaufen.
  Klein (12 Trades/Jahr, ~200-300 $/Monat bei 5 Lots auf 100K), aber unabhaengig von Nasdaq/Gold/BTC -> Papierhandel / kleine Beimischung. Weil die Literatur
  (Gotobi) die Richtung vorgab und die Nachbarn tragen, ist Auswahl-Glueck unwahrscheinlich - trotzdem nur eine Datenquelle (HistData).**
- Nachtrag r762 (EIGENER FEHLER, beim Bau des MT5-EA gefunden): Der Backtest zaehlte den 12.11.2026 als "Monatsletzten", weil die Daten am 13.11. enden
  (letzter Werktag MIT Daten statt Kalender). Ohne diesen falschen Trade (-0,15 %): Pruefen 2020-10/2026 82 Trades, PF 3,03, +0,060 % je Trade (statt 2,86).
  EA-Kalender (letzter Werktag des Monats, Gotobi mit Freitag davor) trifft sonst genau dieselben Tage wie der Backtest (166/166, Gotobi 1.062/1.062).

## Lektion 258 (29.11.2026, r765/r765b) - "Mehr Lots, weil der PF hoch ist?" - Gold nein, USDJPY bis 1,5-2 %
- Was-waere-wenn auf FTMO 100K streng (wie r763): Nasdaq 1.250 / BTC 625 fest, Gold und USDJPY (Not-Stop 0,70 %, 1 Pip) variiert.
- Gold 1.875 / 2.500 statt 1.250: Median 2024-26 3.790 / 4.159 statt 3.941 $/Monat, aber geplatzte Funded-Konten 66-70 % statt 32 % -> lohnt nicht.
  (Hoher PF heisst nicht mehr Einsatz: der PF bleibt bei mehr Lots gleich, nur die Schwankung gegen die feste 5.000-$-Tagesgrenze waechst.)
- USDJPY Gotobi + Gold 1.250: 1.000 / 1.500 / 2.000 $ -> Median 2024-26 4.147 / 4.253 / 4.351 $/Monat (Plan 3.945), echter Verlauf ab 2024 4.730 / 4.831 / 4.996
  (Plan 4.383), geplatzt 31-33 % wie der Plan. KANTE: 2.250 $ -> 66-88 % geplatzt, 2.500 $ -> 97-99 % (offenes Risiko aller Bots am selben Tag > 5.000 $).
  Nur Monatsletzter: Kante ebenfalls ab 2.250 $, Gewinn kleiner (4.083 bei 1.500 $).
  → **Lektion 258: Das Maximum, das noch gut ist: USDJPY mit Gotobi-Tagen und 1,5 % Risiko (+300-450 $/Monat, gleiches Platz-Risiko). 2 % ist die
  aeusserste Grenze, 2,25 % kippt. Gold, Nasdaq und BTC bleiben beim Plan - die 5.000-$-Tagesgrenze ist mit allen Bots zusammen fast voll.**

## Lektion 259 (29.11.2026, r766/r766b) - Endgueltiger FTMO-100K-Plan mit allen Bots + Zinseszins (Skalierung, Auszahlungen in weitere Konten)
- Einstellungen (aus r763/r765b, keine neue Auswahl): Nasdaq 1.250 $ (1,25 %), Gold 625 $ je Teil, BTC 625 $, USDJPY Gotobi 1.500 $ (1,5 %, Not-Stop 0,70 %).
- Ohne Prop-Regeln 2021-11/2026 (100K, Kosten): 30,6 Trades/Monat, PF 1,37 (Trades) / 1,47 (Tage), Treffer 49 %, Schnitt 4.744 $/Monat (Median 4.347),
  51/71 Monate im Plus, schlechtester Monat -13.515 $, groesster Rueckgang 26.325 $. Je Bot PF: Nasdaq 1,32, Gold 1,70, BTC 1,36, USDJPY 1,59; Korrelationen ~0.
- FTMO 1 Konto (streng, 80 %, 10.000 $ Puffer): Start jede Woche -> Phase 1 Median 7 Wochen, funded 13, erste Auszahlung 24 Wochen (Starts 2025: 12),
  netto Median 4.294 $/Monat (10 % schlechteste <= 3.590, kein Start mit Verlust); Monte-Carlo 24 Monate Median 2.981 $/Monat (schwache Bloecke 2.001, starke 4.253).
- Zinseszins (bis 4 Konten aus eigenen Auszahlungen + FTMO-Skalierung): ftmo.com sagt "25 % alle 4 Monate", aber nicht ob vom Start- oder aktuellen Saldo
  -> vorsichtig linear (+25.000 $) gerechnet; geometrisch (r750) kaum anders. Monte-Carlo: Jahr 1 Median 2.192 $/Monat, Jahr 2 16.471 $/Monat (schwach 7.687,
  stark 25.732), 97 % erreichen 400K funded in 24 Monaten, Verlust nach 24 Monaten 0,3 %. Echter Verlauf ab 2024: 400K funded ab 02/2025, letzte 12 Monate 42.781 $/Monat.
  → **Lektion 259: Der eigentliche Hebel bei FTMO ist nicht mehr Risiko je Trade, sondern mehr Konten (aus den ersten Auszahlungen) und die Skalierung -
  das vervielfacht die Auszahlungen bei gleichem Platz-Risiko je Konto. Alle Konten handeln aber dieselben Trades (Korrelation 1): schlechte Phasen treffen alle zugleich.**

## Lektion 260 (29.11.2026, r767/r768) - USDJPY im MT5 bestaetigt, Plan "nur Monatsletzter", Investor-PDF ohne Zieldeckel
- MT5-Test des Nutzers (MetaQuotes-Ticks, 2025-01..2026-10, Monatsletzter): 21 Trades, 20 mit gleicher Richtung wie der HistData-Backtest, Korrelation 0,94,
  PF 3,70 ohne Kosten -> zweite, unabhaengige Datenquelle bestaetigt die Regel. Bericht stand auf "Gewinn in Pips" (Lots/Betraege falsch); 2026-02-27 fehlt (Journal pruefen).
- Nutzerwunsch: USDJPY nur Monatsletzter (hoher PF, 1 Trade/Monat) statt Gotobi. Plan r768 (Index 1,25 % / Gold 0,625 % je Teil / BTC 0,625 % / USDJPY 1,5 %):
  PF 1,37, Schnitt 4.541 $/Monat, 53/71 Monate im Plus; USDJPY allein PF 3,07, 68 % Treffer. 1 FTMO-Konto Monte-Carlo Median 2.833 $/Monat (schwach 1.837, stark 4.083).
- Investor-PDF (r767_pdf_de, ohne Zieldeckel, Skalierung linear +25.000 $): A nur FTMO (bis 4 Konten + Skalierung, Hoechstgrenze 2 Mio.) nach 4 Jahren Median
  29.723 $/Monat, Kasse 0,85 Mio.; B maximal (+The5ers, Blue Guardian halbes Risiko, 8 Platzhalter-Anbieter, bis 41 Konten) 147.164 $/Monat, Kasse 4,3 Mio.,
  4 Mio. Handelskapital nach 18 Monaten (99 %). Ohne Deckel begrenzt nur die Zahl der Anbieter; 10 Mio. nicht erreichbar.
  → **Lektion 260: Eine Regel ist erst dann belastbar, wenn eine zweite Datenquelle (hier der Broker-Tester) dieselben Trades liefert - fuer USDJPY ist das jetzt erfuellt.
  "Max Win" bei Prop-Firmen kommt aus der Kontozahl, nicht aus den Lots; Szenario B haengt an Anbietern, deren Regeln noch niemand geprueft hat.**

## Lektion 261 (29.11.2026, r769) - EIGENER FEHLER in r765/r765b: USDJPY stand im Tag zuletzt, laeuft aber zuerst -> Kante bei ~5 % statt 2,25 %
- r765 haengte den USDJPY-Trade (00:55-02:55 UTC) an das Ende der Tagesliste; die strenge Rechnung pruefte sein volles Risiko daher gegen eine Tagesgrenze, die
  Gold/Nasdaq/BTC schon belastet hatten. Chronologisch richtig ist er der erste Trade des FTMO-Tages. Kontrolle: "hinten" reproduziert r765b exakt.
- Richtige Reihenfolge, nur Monatsletzter: 1,5 % -> 4.082 $/Monat (2024-26), geplatzt 29/32 %; 3 % -> 4.210, 31/34 %; 4 % -> 4.283, 33/37 %; 5 % -> 64 % geplatzt (2021-23).
  "hinten" bei 2,5 / 3 %: 85 % geplatzt - der Unterschied ist allein die Reihenfolge.
- Lektion 258 ("2,25 % kippt") ist damit fuer USDJPY ueberholt; neue Empfehlung 3 % (EA-Voreinstellung). Investor-PDF/Plan r768 rechnen noch mit 1,5 % und USDJPY hinten
  -> dort vorsichtiger als noetig (Unterschied ~+130 $/Monat je Konto).
  → **Lektion 261: In Tages-Simulationen mit Grenzen zaehlt die Reihenfolge der Trades innerhalb des Tages. Immer chronologisch einreihen (Nacht vor Tag),
  sonst werden Grenzbrueche erfunden oder uebersehen.**
- Nachtrag r770 (endgueltiger Plan + Investor-PDF): USDJPY nur Monatsletzter, 3 %, im Tag zuerst. 100K ohne Prop-Regeln PF 1,37 / Tage 1,46, Schnitt 4.669 $/Monat;
  1 FTMO-Konto Monte-Carlo Median 2.920 $/Monat (schwach 1.888, stark 4.210), geplatzt 31-34 %; erste Auszahlung Median 5,7 Monate.
  Skalierung (linear): A nur FTMO nach 4 Jahren 30.383 $/Monat (Kasse 0,88 Mio.), B maximal 148.944 $/Monat (Kasse 4,5 Mio., 4 Mio. Handelskapital nach 17 Monaten).
  PDF berichte/Investor_FTMO_4_Systeme_Max_DE.pdf (7 Seiten, mit Begriffs-Kasten Handelskapital/Puffer/Kasse), Excel berichte/FTMO_100K_Alle_Bots_Plan_Final.xlsx.

## Lektion 262 (29.11.2026) - Konten auf Namen der Eltern? Nach FTMO-Regeln verboten; 400K-Grenze je Trader UND je Strategie bestaetigt
- ftmo.com/en/forbidden-trading-practices: "You must not allow any third party to access or otherwise use your FTMO Account" und "You must not access, or
  perform simulated trades on, any other person's FTMO Account". Folgen: Entfernen von Trades, Ausschluss, "forfeiture of any potential Rewards", Kuendigung aller Vertraege.
- ftmo.com/en/faq/how-many-accounts-can-i-have: "limited to $400,000 per trader or strategy (prior to any scaling)"; "Circumventing these limits through different
  registrations is strictly prohibited"; gleiche oder sehr aehnliche Trades auf mehreren Konten -> Sperre. Mehr nur mit Premium-Programm.
  -> Selbst wenn Eltern selbst handeln wuerden: derselbe EA = dieselbe Strategie = dieselbe 400K-Grenze. Szenario A (4 x 100K + Skalierung) ist genau das Erlaubte.
  → **Lektion 262: Prop-Grenzen gelten je Strategie, nicht nur je Person. Wachstum nur ueber Skalierung, Premium-Programm, andere Anbieter im eigenen Namen oder eigenes Kapital.**

## Lektion 263 (29.11.2026, r772/r773) - Erst FTMO bis 100.000 $ netto, dann Live-Konto mit denselben Bots (FTMO laeuft weiter), Reinvestitions-Regeln
- Live-Konto allein (Zinseszins, Risiko wie FTMO-Plan x1): 2021 +46 %, 2022 +42 %, 2023 +49 %, 2024 +30 %, 2025 +150 %, 2026 +129 %; gesamt x23, groesster Rueckgang 23 %
  (x0,5: x5, Rueckgang 12 %). Gleiche Signale wie die FTMO-Konten -> in der Simulation an denselben Tagen gezogen.
- 100.000 $ netto von FTMO im Median nach 17,9 Monaten (25-75 %: 14-22,5). Nach 48 Monaten (Median, x1): 100K einmal + FTMO behalten 1,10 Mio.; alles reinvestieren 1,68 Mio.
- Nutzer-Regel "je 100K Gewinn 20K in die Bots, Rest raus" (monatlich: 80 % der Live-Gewinne und der FTMO-Auszahlungen entnommen): Entnahme Jahr 3 Median 23.100 $/Monat,
  Jahr 4 33.400 $/Monat (5 %: 8.800), Live-Konto nach 48 M 245.000 $, Vermoegen 1,07 Mio. 50/50-Regel: Jahr 4 28.200 $/Monat, Live 607.000 $, Vermoegen 1,24 Mio.
  Echter Verlauf ab 2021 (20 %-Regel x1): 1,38 Mio. entnommen, letzte 12 Monate 60.900 $/Monat.
  → **Lektion 263: Die 20-%-Regel macht aus dem Plan vor allem Einkommen - der groesste Teil kommt weiter von FTMO, das Live-Konto waechst langsam. Neue Live-Konten
  oder hoehere Lots sind bei %-Risiko dasselbe; mehrere Konten/Broker erst bei grossen Summen (Lot-Grenzen, Schlupf). Live ist echtes Geld: Rueckgang bis ~23 % (x1).**
- Nachtrag r774 ("je Auszahlung 20 % ins Live-Konto", Live-Gewinne bleiben drin, 80 % fuer den Nutzer; Median 48 Monate, x1):
  V1 ab 1. Auszahlung (Live ab Monat 5,5): fuer dich 12.300 / 18.900 / 23.700 $/Monat in Jahr 2/3/4, Live-Konto nach 4 J. 356.000 $ (5 %: 94.000), Vermoegen 1,04 Mio.
  V2 erst 100K sammeln (Live ab Monat 18): 6.200 / 17.400 / 23.600 $/Monat, Live-Konto 611.000 $ (5 %: 200.000), Vermoegen 1,22 Mio. -> V2 mehr Vermoegen, V1 frueher Geld.
  Echter Verlauf ab 2021: V1 Live 1,09 Mio. + 1,01 Mio. bar; V2 Live 1,90 Mio. + 0,93 Mio. bar. Live-Rueckgang Median 16-18 %, 95 %: 26-27 % (x0,5: halb).
- Nachtrag r775 (Live 50/50 zum Leben: FTMO 80 % fuer dich / 20 % ins Live; Live-Gewinn monatlich halb raus, halb drin; Median, x1):
  V2 (erst 100K): gesamt fuer dich 7.400 / 21.900 / 30.300 $/Monat in Jahr 2/3/4 (Jahr 4: 5 % 7.200, 95 % 67.000; davon FTMO 23.600, Live 7.100),
  Live-Konto nach 4 J. 345.000 $ (5 %: 151.000). V1: 12.700 / 20.800 / 27.800 $/Monat, Live-Konto 222.000 $. Echter Verlauf ab 2021 (V2): letzte 12 Monate 56.500 $/Monat.

## Lektion 264 (29.11.2026, r776) - "Schnell rein, wenn es laut ATR laeuft, bis 30 Min halten, direkt wieder rein" (Nutzerfrage, beschreibend)
- Signal: Bewegung der letzten N Min > k x ATR(1 Min, 30) x Wurzel(N), Einstieg naechste Minute, Ausstieg nach h Min, sofort neu pruefen. MNQ RTH 2021-26 (0,75 Pkt), Gold 2021-26 (0,30 $).
- GOLD: brutto ~0 in allen 12 Varianten, netto klar negativ (PF 0,48-0,88) -> kein Kurzfrist-Momentum ueber den Kosten (wie Lektion 155/188).
- MNQ: kleine Bewegungen (k 1,5) ~0; grosse (k 2,5) laufen weiter: ganzer Tag z. B. N5 k2,5 h5 PF 1,27/1,33 - aber der staerkste Teil ist die ERSTE HALBE STUNDE
  (09:30-10:00 = Eroeffnungsimpuls des Kern-Bots, 607 Trades +2.120 Pkt). Ab 10:00: N5 k2,5 h5 366 Trades (60/Jahr) +3,9 Pkt, PF 1,24/1,36; h15 1,09/1,13; h30 1,22/1,14;
  N15-Varianten nur 4-78 Trades bzw. 2024-26 < 1 -> nicht robust. Gegenrichtung ueberall negativ (Momentum, keine Umkehr).
  → **Lektion 264: Nach sehr starken Minuten-Bewegungen laeuft MNQ leicht weiter, vor allem zur Eroeffnung (schon im Kern-Bot). Ausserhalb der Eroeffnung ist der Effekt
  klein (~1 Trade/Woche, ~+4 Pkt) und nicht vorab geprueft; Gold hat ihn nicht. Mehr Lots aendern den PF nicht, nur die Schwankung gegen die Tagesgrenze.**

## Lektion 265 (29.11.2026, r777) - Neue Ansichten fuer mehr Trades: MNQ-Momentum-Schub ab 10:00 und USDJPY-Zeitstruktur bestehen nicht
- Vorab 5455fa9. F1 (27 Varianten, Lernen 2021-23): gewaehlt N5 k2,5 h30 (Lernen +3,75 Pkt PF 1,22) -> Pruefen 2024-26 PF 1,14, Zufallsrichtung p 0,30,
  QQQ-Gegenprobe (Massive) PF 0,85 -> NICHT bestanden. Einzelne Nachbarn sehen im Pruefen gut aus (N5 k2,5 h5 1,36), aber Auswahl und Zweitquelle tragen nicht.
- F2 USDJPY Fenster -> Folgefenster (432 Varianten, 2013-19 / 2020-26): 2 robuste vs. Kontrolle 95 % = 1 (Familie p 0,01), aber winzig (+0,3 bis +1,0 Bp je Trade)
  und die 3 besten Lern-Varianten fallen im Pruefen (PF 0,84 / 0,95 / 1,13) -> nichts.
  → **Lektion 265: Auch die neuen Blickwinkel liefern keine zusaetzlichen Trades mit gutem PF. Mehr Trades gibt es nur mit kleinerem Vorteil - und der ist nach Kosten weg.
  Die vier Bots bleiben das Maximum; Wachstum kommt aus mehr Kapital (Konten, Skalierung, Live), nicht aus mehr Trades.**

## Lektion 266 (29.11.2026, r778) - Mehr-Markt-Trendfolge ueber Tage (CTA-Stil, feste Regel 20/60/120/250): durchgefallen
- Vorab 691da28. Korb Gold, Silber, EURUSD, USDJPY (2013-), Brent (2017-), BTC (2019-), MNQ (2021-), gleiches Risiko, Swap 0,02 %/Tag, Umschlagkosten je Markt.
- Sharpe nach Kosten: Lernen 2013-19 -0,53, Pruefen 2020-26 0,06 (Kontrolle 95 % 0,13, p 0,085). Einzelmaerkte nur BTC (0,78) und MNQ (0,28) im Plus; Rueckgang 23 %.
  Keine einzelne Trendlaenge besser. Korrelation zu den Tages-Bots +0,01 (waere gute Beimischung gewesen - wenn sie verdienen wuerde).
  → **Lektion 266: Klassische Trendfolge ueber Tage traegt auf diesen CFD-Maerkten 2013-2026 nicht - Swap/Haltekosten fressen den kleinen Trend-Vorteil. Bestaetigt
  Lektion 193 (Gold-Trend nicht im Aussertest) und 239-241 (nur Oel mit Carry). Tages-Bots bleiben die Basis.**

## Lektion 267 (29.11.2026, r779-r783) - Eigene Erfindungen (Nutzer: "versuch selber Sachen zu erfinden"): 0 von 9 bestehen
- Jede Idee vorab festgelegt und committet (r779 5a5b1fd, r780 b5fa9a5, r781 5ab3172, r782 6a1e04e, r783 527e8f4), je Idee EINE Regel ohne Parameterwahl.
- r779 Gold-Nacht + Yen als Sicherer-Hafen-Bestaetigung: Pruefen bestaetigt R +0,189 vs. nicht bestaetigt +0,194, p 0,50 -> nichts.
- r780 Dollar-Echo nach dem Tokio-Fix: Gold Monatsletzter PF 0,86, Gold Gotobi PF 1,03, EURUSD PF 0,65; Pensions-Umschichtung NQ (letzte Stunde am Monatsletzten
  gegen den Monat) Lernen 0,68 / Pruefen 0,93. ERKENNTNIS: Gold und EURUSD bewegen sich im Fenster 00:55-02:55 UTC am Monatsletzten brutto gar nicht ->
  der USDJPY-Effekt ist reine YEN-Staerke (japanische Firmen), kein Dollar-Verkauf. Ein zweiter Markt fuer denselben Fluss existiert in unseren Daten nicht.
- r781 H1 US-Aktienmonat als Filter fuer den USDJPY-Monatsletzten: kein Unterschied (p 0,83) -> festes Risiko 3 % bleibt.
  H2 London-Fix (15:30-16:00 London, Monatsletzter) USDJPY GEGEN den NQ-Monat: PF 0,40 = gedreht PF 1,93 (2013-19 2,35 / 2020-26 1,64), Placebo-Tage brutto 0.
- r782 Gegenprobe der gedrehten Richtung am unabhaengigen Markt EURUSD (NQ-Monat): PF 0,74; r783 mit DAX-Monat: PF 0,71 -> Absicherungs-Idee nicht uebertragbar.
  → **Lektion 267: Selbst erfundene Fluss-Ideen scheitern wie die Literatur-Ideen. Der Monatsletzten-Trade bleibt ein Yen-Einzelfall. Das gedrehte
  USDJPY-London-Fix-Signal ist nachtraeglich gefunden und am Euro nicht bestaetigt -> nur Papier-Beobachtung, kein Bot, kein Geld.**

## Lektion 268 (29.11.2026, r784) - Weitere FTMO-Maerkte: Yen-Effekt bestaetigt, sonst nichts Neues
- Vorab 1d8d6f5. Daten: HistData 1-Min (kostenlos) fuer 32 FTMO-Maerkte 2013-2026, Zeit wie Ticks korrigiert (gegen Tick-Minuten USDJPY Versatz 0;
  Indizes: groesste Bewegung genau zur Eroeffnungsminute). Gesichert im neuen Repo TruePicoSohn/ftmo-1 (Liste + SHA-256: nacht/r784_daten_liste.csv).
  EIGENER FEHLER: erster Lader-Test schrieb in histdata/USDJPY_1m/ des Datenrepos BTC und ueberschrieb USDJPY_1m_2026.parquet -> per git
  wiederhergestellt, neue Daten nur noch in eigenem Ordner. Speicher lief einmal voll (alte Zwischendateien geloescht, GBPCHF 2026 nachgeladen).
- F1 USDJPY-Monatsletzter-Regel unveraendert auf Yen-Kreuzen: EURJPY PF 2,24, CHFJPY 2,25, GBPJPY 1,66, CADJPY 1,40 (je beide Zeitraeume > 1, p 0,001)
  BESTANDEN; AUDJPY 0,95 und NZDJPY 1,00 nicht (Rohstoff-Waehrungen). Korrelation zum USDJPY-Trade 0,74-0,82.
  r784b: Korb (gleiches Risiko) nicht besser als USDJPY allein (Gewinn/Schwankung je Trade 0,256 vs. 0,316) -> USDJPY-Bot bleibt allein.
- F2 Nasdaq-Kern (A+B, skalenfrei) zur eigenen Boersen-Eroeffnung: Kontrolle NSXUSD besteht (1,22/1,25, p 0,000 - Umsetzung stimmt).
  S&P 1,15/1,11, DAX 1,12/1,10, Nikkei 1,16/1,11 schwach positiv, aber unter der Schwelle 1,2; FTSE, CAC, AUS200, HK50 nichts (auch nachtraeglich
  mit Futures-Eroeffnung AUS200 09:50 / HK50 09:15 nicht). EU50 bei HistData nur bis 2019.
- F3 Eroeffnungsimpuls zur London-Eroeffnung auf 22 Devisenpaaren: 0 von 22 (beste CADJPY 1,08/1,15, AUDJPY 1,08/1,09).
  → **Lektion 268: Der Yen-Fluss am Monatsletzten ist echt (4 weitere Paare zeigen ihn unabhaengig), aber er ist EIN Effekt - mehr Paare bringen
  kein zusaetzliches Geld. Der Eroeffnungsimpuls ist im Kern ein Nasdaq-Effekt (bei S&P/DAX/Nikkei nur halb so stark, bei Devisen gar nicht).
  Neue FTMO-Maerkte liefern keinen weiteren Bot.**

## Lektion 269 (29.11.2026, r785/r785b) - "Beste Regel je Markt" (36 FTMO-Maerkte, je ~470 Varianten): 0 von 36
- Vorab 6cb5d43. Je Markt 5 Familien (Zeitfenster 432, Nacht/Tag 4 nur Indizes, Monatswechsel 18, RSI2 6, Donchian 3), Auswahl hoechster t-Wert
  im Lernen 2013-19, Pruefen 2020-26 einmal, Bonferroni (0,05/35; tatsaechlich 36 Maerkte).
- EIGENE FEHLER (vor dem Endurteil behoben, alle Laeufe aufbewahrt): Lauf 1 waehlte bei S&P/Nikkei/Dollar-Index Uhrzeiten ohne Kurse im Pruefzeitraum
  (HistData-Luecken) -> nur noch Varianten mit >= 30 Pruef-Trades waehlbar. Lauf 2 rechnete Devisen-Kosten mit dem HEUTIGEN Kurs in % um ->
  Yen-Kreuze in fruehen Jahren zu billig -> Lauf 3 mit Kurs zum Einstieg.
- Lauf 2 hatte einen Treffer: CHFJPY "Bewegung 20-22 UTC, dann 22:00-02:00 dagegen" (Pruefen PF 1,41, p 0,0005). r785b: 5 Min spaeter
  einsteigen -> PF 0,84 (Sommer UND Winter), feste NY-Zeiten 1,02; der ganze Vorteil liegt in den 5 Minuten nach 22:00 UTC, wo die Spreads
  3-7x breiter sind (USDJPY 17:00 NY 3,6 statt 0,5 Pips) und HistData nur Geldkurse hat -> Rollover-/Datenartefakt, nicht handelbar.
- Lauf 3 (Endergebnis): 0 von 36. Pruef-PF der im Lernen besten Variante: Median 0,91, nur 12 von 36 ueber 1 -> die Lernsieger sind Zufall.
  → **Lektion 269: Eine eigene "beste Regel" je Markt aus ~470 Varianten haelt nirgends; der Lernsieger faellt im Mittel unter PF 1.
  Uhrzeit-Funde rund um 22:00 UTC (Rollover) immer mit 5-30 Min spaeterem Einstieg pruefen - HistData-Geldkurse erzeugen dort Schein-Umkehrungen.**

## Lektion 270 (29.11.2026, r786) - Fuenf neue Strategie-Klassen auf den FTMO-Daten: keine besteht; NFP-Fade zeigt in die richtige Richtung
- Vorab fd0afc2. NFP-Termine 2013-20 nach BLS-Regel (trifft 2021-24 alle Termine), 2021-26 aus kalender.py.
- S1 NFP-Fade (r310b unveraendert, echter Zeit-Aussertest 2013-2020): NSXUSD PF 1,41 (p 0,11), SPXUSD 1,29 (p 0,17) -> formal NICHT bestanden
  (Vorab: PF > 1,3 UND p < 0,05 bei beiden). ABER gleiche Richtung auf allen 5 Indizes (GER40 1,26, FRA40 1,56, UK100 1,30), NSX 12/14 Jahre plus,
  2021-26 auf HistData NSX 2,51 / SPX 1,86. Devisen nicht (EURUSD 1,22, USDJPY 0,87, GBPUSD 0,86). -> bleibt Papier-Beobachtung; ~12 Trades/Jahr
  reichen fuer einen Nachweis nicht (94 Termine ergeben p 0,1-0,2 trotz PF 1,4).
- S2 Waehrungs-Momentum (8 Waehrungen, monatlich, L 1/3/6/12): Sharpe Lernen -1,00 / Pruefen -0,61 (alle 4 negativ, auch nach Haltekosten 0,005 %/Tag).
- S3 Waehrungsstaerke Asien -> London (staerkste gegen schwaechste): alle 4 Varianten PF 0,76-0,90.
- S4 S&P-Tag -> Asien-Kassasitzung: mitgehen PF 0,70-0,83 (Info steckt schon im Eroeffnungskurs), gegen 0,95-1,07 -> nichts.
- S5 r778-Trendkorb auf 36 Maerkten: Sharpe Lernen -0,60 / Pruefen -0,15 (nur 2022/2023 plus) - mit Kosten und Haltekosten keine Trendpraemie.
  → **Lektion 270: Auch klassische Querschnitts- und Zeitzonen-Strategien tragen auf FTMO-Maerkten 2013-2026 nach Kosten nicht. Der NFP-Fade auf
  Aktienindizes ist der einzige Effekt mit gleicher Richtung ueber 5 Maerkte und zwei Zeitraeume, aber mit 12 Terminen im Jahr statistisch nicht
  zu sichern -> Papierhandel, kein Geld.**

## Lektion 271 (29.11.2026, r787) - CFTC-Positionsdaten (COT) auf 14 FTMO-Maerkten: keine der 4 Familien traegt
- Vorab 22e23b8. COT legacy 1986-2026 (Stand 17.11.2026), Devisen-Tagesschluesse 2000-2026 neu (HistData M1 2000-12 nur als Tagesschluss gespeichert,
  NZDUSD erst ab 2005), weitere 7 Maerkte 2013-2026. Einstieg Montag nach Veroeffentlichung, Wochenhaltung, gleiches Risiko je Markt, Kosten + Haltekosten,
  Shutdown-Berichte 2013/2018-19 flat.
- C1 Spekulanten-Extrem GEGEN: Devisen 2000-12 Sharpe -0,51, alle 2013-26 -0,16 (Kontrolle Median -0,46, p 0,11) - besser als Zufall, aber nach Kosten negativ.
- C2 Spekulanten-Fluss MIT: -0,11 / -1,42 (unter der Kontrolle, haeufige Wechsel kosten). C3 Commercials-Extrem MIT: -0,47 / -0,46.
  C4 Spekulanten-Richtung MIT: +0,14 / -0,42 (EURUSD/AUDUSD 2000-12 positiv, danach nicht mehr).
- Kontroll-Mediane -0,44 bis -0,96: Wochenhandel mit Haltekosten (Devisen ~1,8 %/Jahr, Indizes ~7 %/Jahr) frisst jede schwache Kante.
  → **Lektion 271: Die Positionierung der grossen Spekulanten/Hedger (COT) gibt auf Devisen, Metallen, Oel und Indizes nach Kosten keinen Vorteil -
  weder konträr noch mitlaufend (bestaetigt r712 fuer Oel). Neue kostenlose Datenquellen ohne Kursbezug sind damit ebenfalls ausgeschoepft.**

## Lektion 272 (29.11.2026, r788/r788b) - 200 Internet-Strategien auf MNQ, Gold, BTC: 9 bestehen (alle Nasdaq-Rueckkauf auf Tagesbasis), 2 davon auch streng
- Vorab 172549b. Katalog r788_katalog.py: 118 Tagesregeln (Connors, Quantified Strategies, Pruitt, Turtle, 40 Indikatoren, 16 Kerzenmuster, Kalender),
  12 Tages-Stop-Einstiege (Williams Oops/VB/Smash, Dual Thrust, R-Breaker, Raschke 80-20, Turtle Soup, Inside Day, Camarilla), 4 Uhrzeit-Regeln (Gold-Hut-Form,
  Gold 10/14 Uhr, BTC-Wochenende), 66 Intraday-Indikatoren (5/15/60 Min). 110 der 200 Namen kamen im Protokoll schon einmal vor. 492 gueltige Tests.
- EIGENE FEHLER im Schnelltest (vor dem Lauf behoben): 15/60-Min-Kerzen kollabierten (pandas-Mikrosekunden statt Nanosekunden), Tages-Stop-Motor ohne
  Datumsindex (0 Trades), fehlender Import. 
- Ergebnis: Gold 0, BTC 0 bestanden (robust 10 bzw. 17 bei Zufall 5,2 bzw. 4,6 erwartet; Intraday auf BTC Pruef-PF Median 0,61-0,82 = Kosten).
  MNQ 9 bestanden, alle "nach Ruecksetzer kaufen, 1-5 Tage halten": D01 IBS<0,2, D06 IBS<0,25+RSI21<45, D12 RSI2 zwei Tage<25, D14 5-Tage-Tief, D18 %R(2),
  D28 Z<-2, D32 Schluss<Vortagestief+IBS<0,3, D35 BB+RSI2, D118 RSI2<5. Robust MNQ-Tagesregeln 26 bei Zufall 2,9.
- r788b STRENGER (der Zufallsrichtungs-Test bevorzugt Long-Regeln im steigenden Nasdaq): gegen ZUFALLS-KAUFTAGE mit gleicher Haltedauer und mit
  FTMO-CFD-Kosten (1,5 Pkt + 0,02 %/Tag) bestehen in BEIDEN Zeitraeumen nur
  D01 IBS < 0,2 (raus IBS > 0,8 / 5 Tage): CFD PF 1,37 / 1,60, p 0,031 / 0,011, 28 Trades/Jahr, 15/17 Jahre plus, 32 % der Tage im Markt;
  D06 IBS < 0,25 & RSI21 < 45 (raus Schluss > Vortag): CFD PF 1,92 / 2,18, p 0,006 / 0,000, 11 Trades/Jahr.
  Die anderen 7 nur in einem Zeitraum (z. B. D18 nur 2018-26). Korrelation der Tages-PnL zu den 4 Bots 2021-26: 0,00 (haelt ueber Nacht, die Bots nicht).
  → **Lektion 272: Aus 200 Internet-Strategien bleibt genau EINE Familie: Nasdaq-Rueckkauf nach schwachem Tagesschluss (IBS, Quantified Strategies).
  Echt gegen Zufallskauftage, unkorreliert zu den Bots, aber ueber Nacht und ohne Stop - Kandidat fuer FTMO Swing, erst Papier/Demo.**
- Nachtrag r789 (Nutzerfrage, beschreibend): Nasdaq-V2 (FTMO-Plan 1,25 %) + D01 + D06 (NAS100-CFD, 1,5 Pkt + 0,02 %/Tag) 2021-01..2026-11 auf 100K:
  V2 allein +3.173 $/Monat, 72 % Monate plus, Rueckgang 29.558 $. Dazu je 25 % Nennwert: +3.406 $/Monat, 76 %, Rueckgang 30.192 $, schlechtester Tag -3.082 $;
  je 50 %: +3.639 $/Monat, 75 %, schlechtester Tag -5.703 $ (2 Tage unter -5.000 $ = FTMO-Tagesgrenze); je 100 %: +4.106 $, 8 Tage unter -5.000 $.
  Korrelation V2 <-> IBS -0,03. IBS 2021-26 schwaecher als 2010-20 (D01 PF 1,34, D06 1,63 mit CFD-Kosten). Empfehlung: hoechstens je 25-35 % Nennwert.
- Nachtrag (Lucid + Zusammenfuehrung): Lucid verbietet Halten ueber Nacht -> Tagesvariante "D06-Signal, naechster Tag 09:30-16:00 long"
  einmal geprueft: PF 1,37 / 1,75 (p 0,03 / 0,000 gegen Zufallstage; alle Tage 1,00 / 1,03); D01-Signal nur 1,08 / 1,26. Ohne Stop schlechtester Tag
  -2.259 $/MNQ (> Lucid-Grenze 2.000) -> Not-Stop 1,5 %: PF 1,35 / 1,46, ~+1.900 $/Jahr je MNQ. NorthScript "MNQ IBS-Folgetag - Lucid 50K Flex"
  (northtrader/mnq-ibs-folgetag-lucid50k.north). Netting: nicht mit V2 auf demselben Konto.
  NorthTrader-Test des Nutzers 22.09.-27.11.2026: 8 Trades, PF ~0,76, ca. -320 Pkt; 7 von 7 gemeinsamen Trades = Python (Kurse +-10 Pkt);
  19./20.10. fehlen wegen RSI21-Vorlauf (Test startete erst 22.09.). 3 Stops in Folge (17./20./23.11., Abverkauf) - 4x seit 2010;
  22 % aller 8-Trade-Fenster seit 2010 so schlecht. Der Stop ersparte am 20.11. -1.188 Pkt.
  MT5: FTMO_Index_Plan_IBS_EA.mq5 = Nasdaq-V2 + IBS D01/D06 in einer Datei (eigene Magic Numbers).

## Lektion 273 (30.11.2026, r792) - Runner-Meldung "veralteter Feed" liegt nicht am Skript; IBS + Kern-Bot in einem Skript nur mit IBS-Vorrang
- NorthTrader Algo Runner meldete fuer MNQ- und Gold-Bot "veralteter Feed" (Montag 03:10 NY, Markt offen, Konto verbunden,
  Chart-Handel geht). Test: Fassungen OHNE request.security (1TF) -> gleiche Meldung. Also nicht der Code, sondern
  Konto-/Datenanbindung (Sonntag kam schon die Sperre "keine aktuellen Kontodaten von Rithmic"). Naechster Schritt beim
  Nutzer: Runner im Simulations-Modus, Kontostand/GuV im Konto-Bereich pruefen, Rithmic mit Handels-Login neu verbinden,
  sonst NorthTrader-Support.
- r792: IBS-Folgetag (D06 Tagesvariante) vs. Kern-Bot (F5-Simulation, 3 MNQ) 01/2021-11/2026: an 51 von 122 IBS-Tagen will der
  Kern-Bot short, waehrend IBS long ist. Diese Kern-Shorts: zusammen -2.725 $. Kern-Vorrang (IBS schliessen) kostet IBS
  3.535 $; IBS-Vorrang (keine Kern-Shorts, solange IBS offen) bringt Kern +1.545 statt +1.349 $/Monat, Rueckgang 6.808 statt
  7.086 $, schlechtester Tag -1.282 statt -1.144 $. Im Nachhinein gemessen (51 Tage) - Richtung plausibel (ueberverkaufte
  Tage drehen eher hoch), Hoehe unsicher. Umgesetzt als "Kern-Bot MNQ V2 + IBS - Lucid 50K Runner" (NorthTrader, neu),
  inkl. Tagessperre nur aus Kern-Trades und "kein Handel" an US-Feiertagen/Halbtagen (vorher fehlte das im NT-Kern-Bot:
  CME-Fruehschluss 13:00/13:15 haette eine Position bis 18:00 liegen lassen).
- Nachtrag r793 (ATAS, Nutzerwunsch): "Kern-Bot MNQ V2 + IBS (Lucid 50K)" = KernBotF6 + IBS-Modul (eigene Buchfuehrung,
  IBS-Vorrang). Simulation nur 2 Jahre (Credits): IBS 35/35 = Python, Kern 369/379 = F6 V2 (die 10 fehlenden = blockierte
  Kern-Shorts). ACHTUNG: in diesen 2 Jahren haetten die blockierten Shorts +1.719 $ gebracht (2021-26 dagegen -2.725 $) ->
  der Vorrang ist kein sicherer Vorteil; IBS selbst +315 $/Monat (PF 2,09). Gesamt +2.728 statt +2.485 $/Monat.

## Lektion 274 (30.11.2026, r795) - 200 neue Intraday-Strategien (flat zum Sitzungsende) auf MNQ und Gold: 0 von 397 bestehen
- Vorab festgelegt (r795_vorab.json, Katalog + Motor committet vor dem Lauf 1fb4a22): 11 Familien (Eroeffnung, Extreme, Luecken,
  VWAP, Kalender, Vortag, Umkehr, Zeitfenster, Volumen/Kerzen, Momentum, Struktur), MNQ 09:30-16:00 (1 Pkt Kosten, Lernen 2010-17,
  Pruefen 2018-26), Gold 08:20-16:30 (0,25 $/oz, 2013-19 / 2020-26). p = max(Vorzeichen-Zufall 2.000, Zufallszeit 1.000), BH q 0,10.
- Ergebnis: 397 gueltig, BESTANDEN 0. Kein p kommt unter die BH-Grenze (Rang 1 braucht 0,00025; kleinstes p 0,001 = Aufloesungsgrenze).
  Etwas mehr kleine p als reiner Zufall (p<=0,01: 23 statt ~4; p<=0,05: 62 statt ~20) -> schwache Spuren, aber nichts Belastbares.
- PF > 1,2 in beiden Zeitraeumen (ohne Signifikanz): MNQ S07 "Vortag breite Spanne -> gegen Vortagesrichtung" 1,39/1,62 (p 0,006),
  P10 "Eroeffnung ausserhalb Overnight-Spanne -> folgen" 1,27/1,46 (p 0,008), Z01 "1. Kerze Koerper > 0,15 ATR -> folgen"
  1,21/1,32 (p 0,015); Gold C10 "Volumenspitze ausserhalb Eroeffnungsstunde -> folgen" 1,71/1,47 (p 0,037, n 88/122),
  K23 erste 2 Monatstage long 1,29/1,24 (p 0,17), S27 1,67/1,40 (n 57/72, p 0,12).
- Viele "nur im Pruefzeitraum gut" (K17 Montag, O17-O19, M12, Z15: Lernen PF < 1) = typisches Zeitraum-Rauschen, nicht verwenden.
- Lehre: Wie r788 - intraday auf Indexfutures/Gold ist mit einfachen Regeln kaum noch etwas Neues zu holen; P10/Z01 sind Verwandte
  des Eroeffnungsimpulses, den der Kern-Bot schon handelt (Wiederholung, keine Entdeckung). Kern-Bot V2 bleibt die Intraday-Kante.
  Kandidaten S07/P10/Z01/C10 nur in einer NEUEN, vorab festgelegten Runde (z. B. andere Maerkte ES/RTY als Bestaetigung) weiter.

## Lektion 275 (30.11.2026, r796) - Dauer bis FTMO-funded (100K 2-Step): Kern-Bot traegt, 9 Regeln allein viel zu langsam
- Gleitender Start an jedem Handelstag, Phase 1 +10.000 / Phase 2 +5.000, Tag -5.000, gesamt -10.000, mind. 4 Tage, Phase 2 einen Tag spaeter.
- MT5-Tester des Nutzers 2026 (Starts bis 29.05.): nur 9 Regeln je 10 % (+728/Monat) -> in 11 Monaten nicht einmal Phase 1.
  Kern-Bot V2 + 9 Regeln (ohne Zinseszins +4.861/Monat): 100 % funded, Median 115 Tage (Phase 1 ~70), schnellster ~55 Tage;
  Kern allein Median 127 Tage. Start Maerz 2026 = 154 Tage (Phase 1 haengt Maerz-Juli).
- Laengere Rechnung r794 2021-26 (inkl. offener Positionen und Haltekosten): V2 + 9 Regeln 82 % im ersten Versuch, 18 % verlieren
  die Challenge (-10.000); mit Neustart Median 120 Tage, 78 % innerhalb 6, 100 % innerhalb 12 Monaten, im Mittel 1,25 Challenges.
  V2 allein: 77 % / Median 139 Tage / 1,35 Challenges. 9 Regeln allein: Median ~1.040 Tage (~3 Jahre).
- 2026 war fuer den Kern-Bot ueberdurchschnittlich (4.136 statt 3.173 $/Monat) -> realistisch eher 4 als 3,5 Monate rechnen.
- Nachtrag r797 (Nutzerfrage "bei 2.000 auszahlen und 3 weitere Konten kaufen"): Flotte bis 4 Konten, alle derselbe Bot (volle
  Korrelation), Gebuehr 540 (Erstattung mit 1. Auszahlung), 80 %, Auszahlung fruehestens alle 14 Tage. r794-Reihe 2021-26:
  24 Monate netto Median A (1 Konto, ab 10.000) +43.500 | B (1 Konto, ab 2.000) +46.400 | C (ab 2.000 + 3 Konten nachkaufen) +145.700
  (schlechtester Start +49.500, aber im Mittel 5,5 verlorene Konten, max. 12) | D (ab 10.000 + nachkaufen) +121.400.
  12 Monate: C +35.000 vs. A +17.600; schlechtester Start bei allen -1.620 (3 Challenges aus eigener Tasche).
  Tester 2026: C +71.100 vs. A +28.100. Frueh auszahlen kostet etwas Puffer (mehr verlorene Konten), bringt aber mehr, weil
  ausgezahltes Geld sicher ist und die neuen Konten frueher starten. Eigenes Geld nie mehr als 3 Gebuehren.
- Nachtrag r798 (Zeitplan Plan C): Tester 2026 ab 02.01.: funded 04.03., 1. Auszahlung 14.04. (+4.009 inkl. Gebuehr), Konten 2-4
  am 15.04. gekauft, funded 19.08., ab Oktober ~+19.000-27.000/Monat. r794 2021-26 (47 Starts): 1. Konto funded Median 123 Tage
  (44-280), 1. Auszahlung Median 161 Tage (67-377), 4 Konten gleichzeitig funded Median 319 Tage; Summe nach 12 Monaten Median
  +16.600 (25-75 %: +9.600..+47.500), nach 24 Monaten +145.700; Monate 7-24 im Mittel +8.000/Monat, aber 37 % der Monate ohne Auszahlung.
- Nachtrag r799 (Auszahlungs-Schwelle, Plan C): Schwelle 1 / 500 / 1.000 / 2.000 / 3.000 / 5.000 / 10.000 -> 1. Auszahlung Median
  147 / 147 / 152 / 161 / 161 / 171 / 223 Tage; 24 Monate netto +141k / +141k / +141k / +146k / +148k / +131k / +121k.
  Unter 2.000 bringt nichts mehr: der Engpass ist die Challenge (+10.000 / +5.000, ~4 Monate) plus 14 Tage, nicht die Schwelle.
- Nachtrag r800 (Nutzer: "mit allen Bots, BTC, USDJPY, Gold"): Plan C, 47 Starts je 24 Monate, Tagessummen.
  V2+9: 1. Auszahlung 5,3 Mon., 12 M +16.600, 24 M +145.700 | alle Bots (r770): 4,5 Mon., 12 M +24.900, 24 M +168.400 (schlechtester +75.900)
  | alle Bots + 9 Regeln: 4,6 Mon., 4 Konten funded 8,9 Mon., 12 M +44.200, 24 M +211.200 (schlechtester +98.800), Monate 13-24 ~+12.900/Monat.
  Strenge r770-Rechnung (Reihenfolge im Tag, 1 Konto) hatte 1. Auszahlung 5,7 Mon. -> realistisch 4,5-5,5 Monate.

## Lektion 276 (01.12.2026, r801) - 200 weitere neue MNQ-Strategien (Globex-Nacht, Termin-Tage, Wochenlevel, Volumenprofil, runde Marken, MTF): 0 von 193 bestehen
- Vorab 9097e64 (Katalog, Motor, Regeln vor dem Lauf). Lernen 2010-17 / Pruefen 2018-26, Kosten RTH 1,0 / Globex 1,5 Pkt, p = max(Vorzeichen 2.000, Zufallszeit 1.000), BH q 0,10.
- 193 gueltig, BESTANDEN 0; p <= 0,01: 7 (Zufall ~2), p <= 0,05: 22 (~10) -> wieder nur schwache Spuren.
- Kleinste p (0,003-0,004) haben Trendfolger, die im Lernzeitraum VERLIEREN und erst 2018-26 gewinnen: O02 Open Drive (PF 0,93 / 1,50), O01 Eroeffnung
  am Extrem der ersten 30 Min (1,06 / 1,55), W07 Montags-Spanne-Ausbruch (0,88 / 1,32), R02 100er-Durchbruch, Ichimoku 15 Min -> Regimewechsel
  (Intraday-Trend seit 2018 staerker), keine stabile Kante. Gleiches Muster wie r795 (P10/Z01) und der Kern-Bot-Eroeffnungsimpuls selbst.
- Robust (PF > 1,1 beide, nicht signifikant): alles Kaufen nach Schwaeche - T17 5-Tage-Rendite < -2 Sigma long (1,19 / 1,49), T16 Vortag IBS < 0,1
  + Luecke ab -> erste Stunde long (1,25 / 1,24), T30 Dienstag nach rotem Montag (1,11 / 1,25), E18 Montag nach Verfall long (2,02 / 1,47),
  N12 Nacht-Drift nach Minustag (1,10 / 1,36) - Verwandte der 9 Rueckkauf-Regeln (r788), die schon laufen. E04 FOMC 14:00-Kerze dagegen 1,14 / 1,38 (n 58/70).
- EIGENE SCHWAECHE im Katalog: Prozent-Schwellen (T05 -1,5 %, N12 -1 %) auf RUECKGERECHNETEN Kursen sind 2010-17 ~3x strenger (Kurs ~5.700 statt ~1.800)
  -> T05 nur 4 Lern-Trades (ungueltig), N12 nur 46. Kuenftig Prozent-Regeln mit echten Kursen (nq_1m_db o/h/l/c) oder ATR-Schwellen.
- Lehre: Nach ~800 getesteten MNQ-Intraday-Regeln (r788, r795, r801) ist klar: neue einfache Intraday-Regeln bringen auf MNQ nichts Belastbares mehr.
  Die vorhandenen Kanten (Kern-Bot V2 Eroeffnungsimpuls/Vortages-Ausbruch, IBS/Rueckkauf) bleiben die Basis.

## Lektion 277 (01.12.2026, r802) - ATAS live: Bot ging B-Long; ATAS-Stop/Ziel-Vorlage und doppelte Schliess-Orders als Risiko; Lucid-Konsistenz-Deckel
- Erster Live-Tag KernBotIBS (Lucid 50K Eval): B-Long 3 MNQ ueber Vortageshoch 27.238 (Stop 150 Pkt = Obergrenze, Ziel 2R). Im ATAS-Log
  "ApplyDefaultTemplate SL=True 10T TP=True 10T" (ATAS-Chart-Trader-Vorlage) + Rithmic "Cancellation rejected - order complete".
  Risiko: schliesst etwas ausserhalb des Bots die Position, bleiben Bot-Stop/Ziel liegen und der Zeitausstieg haette eine GEGENposition eroeffnet.
  -> Abgleich mit CurrentPosition (2 Kerzen flat -> eigene Orders streichen), Schliessen nie mehr als im Konto liegt, nie Gegenposition.
- Gold-Bot: ab 16:25 rief LiveTick bei jedem Tick Schliessen() -> live (asynchrone Fuellung) mehrere Schliess-Orders moeglich; in der
  Simulation unsichtbar, weil dort Markt-Orders sofort gefuellt werden. -> laufende Schliess-Order wird abgewartet.
  LEHRE: Simulationen mit Sofort-Fuellung finden keine Doppel-Order-Fehler - jede Schliess-Logik pro Tick braucht eine "laeuft schon"-Sperre.
- Lucid-Eval-Konsistenz 40 % (Nutzer): gemeinsamer Tagesgewinn-Deckel 1.150 $ fuer MNQ- und Gold-Bot (Datei je Bot/Konto in Dokumente\ATAS).
  Regression: Deckel aus -> MNQ 808/808 Fuellungen identisch (11/2024-11/2026), Gold identisch 2009-2026. Deckel an (MNQ-Sim):
  +2.503 statt +2.709 $/Monat, Eval (3.000 $, bester Tag <= 40 %, vereinfacht -2.000 statisch) bestanden 86 vs 87 %, Median 12 statt 15 Handelstage.

## Lektion 278 (04.12.2026, r803/r803b) - 27 ICT-Bausteine auf dem Kern-Bot V2: keiner besteht; nur "Level nachts schon geholt -> B weglassen" zeigt in beide Richtungen nach oben
- Vorab nacht/r803_vorab.json (Commit f8daef5). Basis V2 (A + B, 3 MNQ, Sperre 600 $), Selbsttest 1.715/1.715 Kandidaten gleich r667.
  Lernen NQ 2010-18 (normiert) Sharpe 0,36 | Pruefen MNQ 2019-26 Sharpe 1,39, +944 $/Monat, Rueckgang 12.369 $.
- Bias-Filter (Midnight-Open, 08:30-Open, Wochen-Open, Vortageskerze, PO3, Tagesstruktur, Premium/Discount, ORG, Judas/London-Sweep, ICT-Score):
  fast alle SCHLECHTER in beiden Zeitraeumen (Pruefen -0,1 bis -0,6 Sharpe). Die starken Eroeffnungsimpulse laufen oft GEGEN den "ICT-Bias".
- ICT-Einstieg an FVG-Mitte / OTE 62 % / 50 % statt Markt: deutlich schlechter (Pruefen 0,89-0,97, Lernen ~0) - die verpassten Trades sind die besten (Negativauswahl).
- Ziel an Liquiditaet, Ausstieg 11:00/12:00, B-Retest-Einstieg: gleich oder schlechter.
- F07 (B entfaellt, wenn die Globex-Nacht das Vortages-Hoch/-Tief schon erreicht hat): Lernen 0,36 -> 0,61, Pruefen 1,39 -> 1,54, Rueckgang 12,4k -> 6,5k $,
  $/Monat 944 -> 925; aber p_boot 0,24 (Zufallsfilter 0,058) -> nach BH nicht signifikant. r803b: B-Trades mit nachts schon geholtem Level PF 0,91 / 1,03
  (Lernen/Pruefen), ohne PF 1,25 / 1,43; besser in 11 von 17 Jahren, 2026 aber -10k $ gegenueber Basis. Ausreisser 2015-08-24 erklaert es nicht (ohne ihn 0,45 -> 0,61).
  Status: BEOBACHTEN (nicht live), Richtung entgegen ICT-Lehre (die sagt: geholte Liquiditaet = Umkehr; hier: Ausbruch hat einfach weniger Schub).
  → **Lektion 278: ICT als Zusatz zum Kern-Bot bringt nichts Belastbares - Bias-Regeln und Rueckkauf-Einstiege schaden einem Momentum-System systematisch.
  Einziger Hinweis: Ein Vortages-Level, das die Nacht schon beruehrt hat, taugt als Ausbruchs-Level kaum noch.**

## Lektion 279 (04.12.2026, r804-r805) - Kontext-Analyse Kern-Bot: "B nur bei Level fern vom Vortagesschluss" ist der staerkste Nasdaq-Befund seit langem, aber nicht allgemein
- r804a/a2 Erkundung NUR NQ 2010-18: B-Ausbrueche an Levels < 0,25 ATR vom Vortagesschluss PF 0,81 (n 471), weiter weg 1,20-3,06; A ohne Eroeffnungsluecke
  (< 0,1 ATR) PF 0,72; tiefes Vol-Drittel schwach; Tages-Long nach >= 4 Rueckkauf-Signalen +203 $/Tag (aber nicht monoton).
- r804 Vorab 0f686ed, einmal geprueft auf MNQ 2019-26 (Basis Sharpe 1,39, +944 $/M, DD 12.369 $):
  H1 B nur bei Level >= 0,25 ATR vom Vortagesschluss: 1,71 | +1.066 $/M | DD 9.117 $ (Lernen 0,36 -> 0,73), p 0,021 / Zufall 0,006, BH 0,105 -> knapp NICHT bestanden.
  H2 A nur bei Luecke >= 0,1 ATR: 1,38 (nichts). H3 kein Handel im ruhigen Vol-Drittel: 1,04 (schadet, obwohl Lernen +0,23 -> Regime-Effekt 2010-18).
  H4 keine Shorts nach >= 4 Rueckkauf-Signalen: 1,46 (p 0,17). H5 Tages-Long nach Tiefschlag: Pruefen PF 1,11, p 0,24 (Lernen 1,31) -> nichts.
- r804c Plateau H1: jede Schwelle 0,10-0,60 ATR besser in BEIDEN Zeitraeumen (Pruefen 1,52-1,74), Pruefen 7/8 Jahre besser; B nah PF 0,89 vs. fern 1,50.
- r805 Gegenprobe (Vorab 4fd01ba) auf 8 fremden Indizes (HistData-M1 2013-26): Gesamt fern -0,050 R vs. nah -0,058 R, p 0,38, nur 3/8 Maerkte positiv
  (SPX +0,09 p 0,09, EU50, HSI) -> NICHT BESTANDEN. Der Nasdaq-CFD (nicht gezaehlt) zeigt den Effekt stark (+0,20 R, p 0,002) = kein Datenfehler.
  Auffaellig: B selbst hat auf ALLEN fremden Indizes PF < 1 (0,84-0,99) - der Vortages-Ausbruch ist eine Nasdaq-Eigenheit, also auch seine Verfeinerung.
  → **Lektion 279: Ein Befund, der auf 2 Nasdaq-Zeitraeumen, im Plateau und in 7/8 Jahren haelt, aber auf fremden Maerkten nicht, ist eine Nasdaq-Eigenheit -
  plausibel (nahe Levels = leichte Fehlausbrueche), aber ohne allgemeinen Mechanismus. Status H1: BEOBACHTEN; als Schalter (Standard aus) denkbar.
  Volatilitaets-Filter aus 2010-18 schaden 2019-26 (Regime-Wechsel) - nie aus nur einem Jahrzehnt ableiten.**

## Lektion 280 (04.12.2026, r807) - 2.112 Indikator-/Strategie-Varianten fuer ">= 3 Trades/Tag mit super PF": 0 bestehen, die Grenzkurve ist eindeutig
- Vorab ed6dff1. 66 Grundsignale (45 Familien) x MIT/GEGEN x 5/15 Min x 4 Ausstiege x 2 Fenster, Lernen 2010-17 / Pruefen 2018-26, Kosten 1,74 Pkt, flat 16:00.
- PF >= 1,2 in beiden Zeitraeumen: 0 von 2.112 (!). PF > 1 im Pruefen: 286. BH: 0.
- Grenzkurve Pruefen (bester / Median-PF): < 0,5 Trades/Tag 1,35 / 0,97 | 0,5-1: 1,27 / 0,93 | 1-2: 1,17 / 0,92 | 2-3: 1,16 / 0,89 | >= 3: 1,05 / 0,87.
  Nach LERN-PF ausgewaehlt (ehrlich): >= 3/Tag -> Pruef-PF 1,05 (VWAP-1SD-Ausbruch, Lernen 0,75).
  → **Lektion 280: Bestaetigt Lektion 161/265 mit 2.112 neuen Varianten: Je haeufiger, desto naeher an PF 1 minus Kosten. Bei >= 3 Trades/Tag gibt es auf MNQ
  keinen PF ueber ~1,05 - weder mit Indikatoren noch mit Mustern. Mehr Ertrag nur ueber mehr Kapital/Konten auf den seltenen guten Trades (Kern-Bot).**

## Lektion 281 (04.12.2026, r809/r809b) - 118 Tagesregeln auf 31 FTMO-CFD-Maerkten: 0 von 2.507 bestehen streng; Rueckkauf-Familie wirkt aber auf vielen Indizes
- Vorab a821f73. r788-Tageskatalog (118 Regeln) auf 7 Indizes + 24 Devisen/Dollar-Index (HistData-M1, Tageskerze = Kassasitzung bzw. 17:00 NY),
  Lernen 2013-19 / Pruefen 2020-26, CFD-Kosten + Swap. Pruef-PF Median: Indizes 0,83, Devisen 0,81 (Kontrolle Nasdaq-CFD 1,02).
- EIGENER FEHLER: p aus 1.000/2.000 Zufallslaeufen hat Untergrenze 0,001, BH verlangte bei 2.507 Tests fuer Rang 1 p <= 0,00004 -> nichts haette
  bestehen koennen. r809b: 18 Kandidaten mit 200.000 Laeufen neu, Kriterien unveraendert -> bester p 0,00012 (SPX D18) -> weiter 0 bestanden.
  → Merke: Zahl der Zufallslaeufe muss zur Zahl der Tests passen (Laeufe >> Tests / q).
- Familien-Befund: Rueckkauf nach Schwaeche traegt auf vielen Aktienindizes: S&P D35 PF 2,71/7,44, D31 1,56/3,70, D18 1,21/2,98, D06 1,88/2,77,
  D01 1,14/1,87 (p 0,0001-0,006); Nikkei D31 1,16/2,74; D06 und D35 auf 11 Maerkten robust (PF > 1,1 beide). Bindend war meist die Zufallstage-Probe
  (Long-Regeln reiten den Aufwaertstrend), wie in r788b. Devisen: Einzeltreffer mit Lern-PF < 1 = Zufall.
  → **Lektion 281: Die Nasdaq-Rueckkauf-Familie ist kein Nasdaq-Zufall - sie zeigt sich auf S&P, Nikkei, ASX in derselben Richtung. Ein neuer Bot ist
  das nicht: S&P-Rueckkauf faellt auf dieselben US-Schwaechetage wie der Nasdaq-Rueckkauf (mehr vom Gleichen). Nur Nikkei waere echte Streuung -
  Kandidat fuer Papier-Vorwaertstest, nicht fuer das Investor-Konto.**

## Lektion 282 (04.12.2026, r810) - 4.224 Intraday-Varianten auf 8 CFD-Maerkten fuer "mehrere Trades am Tag": keine einzige mit PF >= 1,2 in beiden Zeitraeumen
- Vorab (Commit nach a821f73, r810_vorab.json). 66 Signale (r807) x MIT/GEGEN x 4 Ausstiege, 5 Min, S&P/DAX/Nikkei/FTSE + GBPUSD/USDJPY/AUDUSD/EURJPY,
  Lernen 2013-19 / Pruefen 2020-26, Kosten 0,02 % (Indizes) / 0,015 % (Devisen), flat zum Sitzungsende.
- PF >= 1,2 beide: 0 von 4.224. Grenzkurve Pruefen (bester / Median): < 0,5/Tag 1,21 / 0,81 | 1-2: 1,09 / 0,80 | 2-3: 1,07 / 0,76 | >= 3: 1,01 / 0,71.
  Je Markt bei >= 2/Tag bester Pruef-PF: S&P 1,07, Nikkei 1,02, FTSE 0,97, DAX 0,95, Devisen 0,88-0,96 (Median 0,64-0,79).
  → **Lektion 282: Wie Lektion 161/280 auf MNQ - auf CFDs noch deutlicher (hoehere relative Kosten): Haeufig handeln = PF unter 1. Mehrere Trades am Tag
  gibt es nur als Summe mehrerer seltener Bots (heute schon ~2 je Handelstag im 200K-Plan).**

## Lektion 283 (04.12.2026, r811) - ICT echt optimiert (Walk-Forward, 2.112 Varianten je Markt): optimiertes ICT verdient auf MNQ und US100-CFD nichts
- Vorab 132c5c1. 11 ICT-Setups (Sweep+MSS, IFVG, Turtle Soup, Silver-Bullet-FVG, Displacement-FVG, Judas) x 5/15 Min x 4 Fenster x MIT/GEGEN
  x 4 Ausstiege x 3 Bias = 2.112 Varianten. Jedes Jahr die besten 5 nur aus den 4 Vorjahren gewaehlt, im Folgejahr gehandelt (je 1/5 R).
- MNQ (Lucid) 2014-26: PF 1,02, +0,002 R/Trade, Sharpe 0,09, 6/13 Jahre positiv, p 0,36 -> NICHT bestanden. 2026 -14,7 R.
  US100-CFD (FTMO) 2017-26: PF 0,96, Sharpe -0,18, 3/10 Jahre, p 0,72 -> NICHT bestanden. Top-1 und wachsendes Fenster ebenfalls ~PF 1.
- Varianten mit t > 3 ueber den GANZEN Zeitraum (also voll eingepasst): 0 von 2.112 auf beiden Maerkten - nicht einmal In-Sample gibt es eine starke ICT-Variante.
- Einziger Hinweis: In-Sample-Bester auf BEIDEN Maerkten derselbe - F1b|15 Min|13:30-15:00|GEGEN (Globex-Tief geholt, Erholung bricht Struktur ->
  SHORT statt long, Stop Tagesextrem, 2R): MNQ t 2,54 (n 153, PF 1,76), US100 t 2,87; klassisch Lernen 2010-17 gewaehlt -> Pruefen 2018-26 t 1,83 (n 71).
  Gleicher Basiswert (Nasdaq), also keine unabhaengige Bestaetigung; aus 2.112 gewaehlt -> nur BEOBACHTEN. Richtung wie Lektion 49/278: auf Nasdaq laeuft
  die Bewegung nach dem Liquiditaets-Griff eher weiter, die ICT-Umkehr ist falsch herum.
  → **Lektion 283: ICT wird durch Optimieren nicht profitabel - die Auswahl aus der Vergangenheit sagt das naechste Jahr nicht vorher (Walk-Forward ~PF 1).
  Damit ist ICT auf Nasdaq als eigene Strategie und als Filter (r803) erschoepft. Weitere ICT-Laeufe nur mit neuer Datenart, nicht mit neuen Parametern.**

## Lektion 284 (04.12.2026, r812) - Kern-Bot und Gold-Bot an NFP-Tagen ausschalten? Nein
- Vorab b44588d. Kern-Bot V2 (3 MNQ, Sperre 600 $): NFP-Tage 2010-18 -44 $/Tag (PF 0,85, n 79) vs. sonst +20 $; 2019-26 aber +114 $/Tag (PF 1,47, n 58)
  vs. sonst +66 $. Gegen Zufalls-Freitage p 0,33. Ohne NFP: Sharpe 0,36 -> 0,41 (2010-18), aber 1,39 -> 1,32 (2019-26). Schlechtester NFP-Tag 2019-26 -925 $
  (schlechtester Tag sonst -1.305 $) -> fuer die Lucid-Grenze nicht gefaehrlicher.
- Gold-Bot GNF (Einstieg 08:20, 10 Min vor NFP): handelt nur an ~10 % der NFP-Tage (19 Trades in 17 Jahren). 2009-17 -59 $/Tag, 2018-26 +266 $/Tag, p 0,79.
- Beide Bots: NICHT ausschalten. Unterschied zur alten Lektion 13 (ORB an News-Tagen aus): der Kern-Bot ist ein anderes System, NFP schadet ihm nicht beständig.
  → **Lektion 284: An NFP-Tagen normal weiter handeln. Ein Termin-Filter braucht dieselbe Richtung in beiden Zeitraeumen - hier dreht das Vorzeichen.**

## Lektion 285 (04.12.2026, r813) - "Jeden Tag ein Trade" auf FTMO-CFDs: taegliche Rotation und Paar-Trades - 0 von 60 bestehen
- Vorab 5c3ba9c. A Devisen-Rotation (23 Paare, long schwaechste/short staerkste k=1/3), B Index-Rotation (9 Indizes, Eroeffnung -> Eroeffnung,
  kein Vorgriff), C 5 Paar-Trades; Signale ret1/5/20 (Vol-normiert), IBS, RSI2; je REV/MOM. Jeden Tag volle Runde + Swap. Lernen 2013-19 / Pruefen 2020-26.
- PF >= 1,1 in beiden Zeitraeumen: 0. Abdeckung 89-99 % der Wochentage (Ziel erreicht), aber Geld verdient keine Variante.
- Lehrreich: Devisen-Querschnitts-Umkehr (IBS) schlaegt die Zufallsauswahl deutlich (p 0,0005, BH), BRUTTO ~+1,5 Bp/Tag - die Kosten (2,5 Bp/Tag)
  fressen es komplett (PF 0,92-1,00). Index-Momentum L1 ret5 Pruefen PF 1,40, aber Lernen 0,95 -> Regime 2020-26. Paar-Trades: Lernen PF 0,5-0,8.
  → **Lektion 285: Wer jeden Tag handelt, zahlt jeden Tag Kosten - auch mit 30 Maerkten und Querschnitts-Auswahl bleibt der Brutto-Vorteil (1-2 Bp)
  unter den Kosten. Taegliche Aktivitaet kommt im 200K-Plan schon aus der Summe der seltenen Bots (93 % der Wochentage).**

## Lektion 286 (04.12.2026, r814) - Devisen-Umkehr mit Tages-Tranchen auf FRISCHEN Daten 2003-2012: 0 von 16; alte HistData braucht Fehldruck-Filter
- Vorab 0829c8f (+ Nachtrag Datenfehler aeaf88e). Jeden Tag neuer Korb (long 3 schwaechste / short 3 staerkste von bis zu 23 Paaren), H = 1/3/5/10 Tage
  gehalten -> Kosten je Tag 0,02 %/H + Swap. Frische Daten: HistData-M1 2003-2012 neu geladen (13 Paare ab 2003, 23 ab 2008), gesichert im Repo ftmo-1.
- DATENFEHLER: Erstlauf frisch PF 7-15 bei Sharpe 0,42 = kaputte Kurse (AUDJPY Mai 2005 Faktor 100, EURCHF/EURGBP/GBPCHF 26./29.03.2004 -36/+56 %,
  Minutenspannen bis 50-fach). Filter: Minutenkerzen > 3 % vom 61-Min-Median, Tage > 10 % vom 11-Tage-Median oder Spanne > 30 % verworfen.
  Danach bleiben nur echte Ereignisse (2008, SNB 2011/2015, Brexit). Erstlauf als r814_log_roh.txt behalten.
- Bereinigt: ALLE 16 Varianten PF < 1 frisch (0,86-0,98) UND 2013-26 (0,88-0,99). Laengeres Halten senkt die Kosten, aber der Vorteil verschwindet
  mit (Umkehr wirkt nur ~1 Tag). RSI2|H10 schlaegt Zufall (p 0,0007), bleibt aber bei -0,15 Bp/Tag.
  → **Lektion 286: Die Devisen-Querschnitts-Umkehr ist echt, aber zu klein fuer Handel nach Kosten - auf 24 Jahren, auch mit Tranchen. Und: alte
  HistData-Jahre (vor 2008) IMMER mit Fehldruck-Filter laden, sonst entstehen Fantasie-PF.**

## Lektion 287 (04.12.2026, r815) - Reel "ORB + Momentum-Filter" nachgebaut: die Filter wirken wirklich, aber ORB bleibt zu schwach (0 von 48 bestanden)
- Vorab 69093db. ORB 15/30 Min (Stop Gegenseite, raus 16:00 oder 2R), erster Ausbruch der den Filter besteht. Filter aus Papers: F1 Rauschband
  (Zarattini/Aziz/Barbon), F2 relatives Volumen (Zarattini/Aziz "in play"), F3 starke Kerze, F6 enge Spanne (Crabel), F7 Trend SMA20, F8 Lueckenrichtung.
- Basis-ORB schwach: MNQ PF Lernen 0,87-0,90 / Pruefen 1,05-1,10; US100 0,91-0,95 / 1,03-1,08.
- F1, F7, F8 verbessern den ORB in ALLEN 12 Kombinationen auf BEIDEN Maerkten in BEIDEN Zeitraeumen (Sharpe hoeher), im Pruefen gegen Zufallsfilter gleicher
  Strenge signifikant (p 0,0003-0,03, BH). Beste: MNQ ORB15|2R|F8 Luecke PF 1,02 / 1,24, Sharpe 0,09 / 1,09; US100 ORB15|2R|F1 PF 1,03 / 1,20.
  Aber PF >= 1,2 in BEIDEN Zeitraeumen schafft keine -> NICHT bestanden. F2 (Volumen), F3 (Kerze), F6 (enge Spanne) helfen nicht.
- Vergleich: Kern-Bot V2 (Eroeffnungsimpuls + Vortages-Ausbruch) Pruefen PF 1,28 / Sharpe 1,39 - schon besser als jeder gefilterte ORB. Der Kern-Bot IST
  ein ORB mit Momentum-Filter (Impuls > 0,15 ATR). Lueckenrichtung auf Kern-Bot A war in r803 (F11) schaedlich -> nicht uebertragbar.
  → **Lektion 287: Die Reel-Aussage stimmt im Kern: Momentum-Filter (Rauschband, Trend, Lueckenrichtung) trennen schwache von starken Ausbruechen, robust
  auf MNQ und US100. Aus einem schwachen Basis-ORB wird damit aber nur ein mittelmaessiger (PF ~1,0 / 1,2) - kein Ersatz fuer den Kern-Bot.**

## Lektion 288 (04.12.2026, r816/r816b) - MNQ Hochfrequenz, 3.600 Varianten auf 10/30/60 s: vor Kosten genau PF 1,0, nach Kosten keine einzige ueber 0,77
- Vorab faffd00 (+ Nachtrag 50fdf1f). 75 Signale (66 Indikatoren/Muster aus r807 + 10 neue Auftragsfluss-Signale aus Kaeufer-/Verkaeufer-Volumen) x 10/30/60 s
  x MIT/GEGEN x 4 Mini-Ausstiege (Stop/Ziel 2/2 bis 4/8 Pkt) x 2 Fenster. Tick-Jahr 1 Entwicklung / Jahr 2 Test, Kosten 1,0 Pkt je Runde.
- EIGENER FEHLER (r816 Erstlauf, als _roh gesichert): Ausstiege auf den Signalkerzen mit "Stop zuerst" -> bei 2-Pkt-Stops in 60-s-Kerzen fast immer Verlust,
  Brutto-Median PF 0,39-0,69 = Mess-Artefakt. Korrektur r816b: Ausstiege auf 5-s-Kerzen, Gleichstand nach Naehe zur Eroeffnung; Eichung mit Zufallseinstiegen
  brutto PF 1,03 / 0,99 (vorher ~0,4). Merke: Mini-Stops NIE auf groben Kerzen pruefen, IMMER zuerst mit Zufallseinstiegen eichen (soll brutto ~1,0 geben).
- Ergebnis r816b: Brutto-Median PF 0,99-1,00 in JEDER Haeufigkeitsklasse und jedem Zeitrahmen (= kein Vorsprung), bester brutto 1,10-1,20 (Auswahl aus 3.600).
  Netto (1 Pkt): Median 0,54-0,55, bester 0,77; selbst bei 0,5 Pkt bester 0,92. Auftragsfluss-Signale wie Indikatoren: brutto ~1,0. 0 von 3.600 bestanden.
  → **Lektion 288: Auf Sekunden-Ebene ist MNQ fuer Kerzen-/Fluss-Signale ein Muenzwurf - und jeder Trade kostet 1 Pkt bei 2-4 Pkt Risiko. Hochfrequenz lohnt
  nur mit echtem Vorsprung im Orderbuch/in der Latenz (Market Making, Co-Location), nicht mit Indikatoren. Bestaetigt Lektion 161/280/288-Kurve: je haeufiger,
  desto sicherer PF < 1.**

## Lektion 289 (05.12.2026, r818) - Kern-Bot + Staerke-Bestaetigungen: B-Qualitaet ist der rote Faden, statistisch aber (noch) nicht streng gesichert
- Vorab 17ad6f1 (r817 auf fremden Indizes vom Nutzer abgebrochen, nicht gelaufen: "nur Nasdaq"). 7 Verbindungen auf Kern-Bot V2, Lernen NQ 2010-18 / Pruefen MNQ 2019-26.
- B-Filter, die STAERKE/ABSTAND messen, verbessern B in BEIDEN Zeitraeumen:
  V1 B mit H1 + F07 (Level weit vom Vortagesschluss UND nachts unberuehrt): Sharpe 0,36 -> 0,58 / 1,39 -> 1,64, Rueckgang 12,4k -> 6,5k $, schlechtester Tag -1.305 -> -925 $,
     $/Monat gleich (957), p Zufalls-Streichung 0,008, Block-Bootstrap 0,135 -> BH 0,47 -> NICHT bestanden.
  V2 B mit Rauschband: 0,37 / 1,59, Rueckgang 6,6k, p 0,034 / 0,10. V7 Konfluenz (A Rauschband + B H1+F07+Rauschband): 0,68 / 1,53, PF 1,41, aber weniger $/Monat.
- Was NICHT hilft: Lueckenrichtung fuer B (V3), Trend SMA20 fuer A oder B (V4/V6, schadet), Rauschband fuer A (V5, A misst Staerke schon selbst).
- Lucid 50K Eval (3 MNQ): Basis 46 % (24 Tage) -> V1 55 % (33), V2 54 % (30), V7 54 % (36) - weniger Kontosprengungen, dafuer langsamer.
  → **Lektion 289: Das grosse Bild auf Nasdaq: A (Eroeffnungsimpuls) ist schon ein Staerke-Filter; B (Vortages-Ausbruch) braucht einen. Drei unabhaengige
  B-Staerkemasse (H1 r804, F07 r803, Rauschband r818) verbessern jeweils beide Zeitraeume und halbieren den Rueckgang - die Richtung ist konsistent, aber kein
  einzelner Test schafft die strenge Huerde (Block-Bootstrap der Sharpe-Differenz hat wenig Trennschaerfe). Status: BEOBACHTEN / Vorwaertstest als Schalter
  (H1 ist im ATAS-Bot schon als Schalter "BAbstand" vorhanden), nicht stillschweigend live. Trendfilter bleiben fuer den Kern-Bot schaedlich.**

## Lektion 290 (05.12.2026, r819) - ">= 3 Trades am Tag" auf Nasdaq geht nur als Verbund - und der Verbund ist BESSER als der Kern-Bot allein
- Vorab aae042f. Feste Gewichte (je Baustein 1 MNQ, nichts optimiert), 16 Jahre, strenge Kosten 1,74 Pkt. Bausteine aus geprueftem Code:
  Kern-Bot V2 (0,7-0,8 Trades/Tag), V3 Rauschband (0,3-0,7), MSNR-Durchbruch (0,16), FVG-Kante 10 Min mit MSNR-4h-Ziel (2,1).
- Verbund: 3,40 / 3,65 Trades je Tag (2010-18 / 2019-26), an 75 / 77 % der Tage >= 3 Trades, nur 1-3 % Tage ohne Trade.
  Sharpe 0,93 / 1,81 (Kern-Bot allein 0,36 / 1,39), PF (Tage) 1,19 / 1,43, Korrelationen untereinander nur 0,08-0,22.
- Lucid 50K Eval bei GLEICHER Tages-Schwankung wie Kern-Bot 3 MNQ: 47 % -> 55 % bestanden, +944 -> +1.230 $/Monat (Median 25 -> 33 Tage).
- Grenzen: FVG-Baustein war in r578b "knapp nicht robust" (traegt hier aber in beiden Zeitraeumen); alle Bausteine auf MNQ -> auf einem Konto netten sich
  Gegenpositionen (Simulation rechnet getrennt); V3/MSNR/FVG gibt es noch nicht als ATAS-Bot.
  → **Lektion 290: Viele Trades mit Vorsprung entstehen nicht aus EINER schnellen Strategie (Lektion 288), sondern aus mehreren seltenen, schwach korrelierten
  Bausteinen zu verschiedenen Tageszeiten. Der Verbund erfuellt ">= 3 Trades/Tag" im Schnitt UND verbessert Sharpe in beiden Zeitraeumen.**

## Lektion 291 (05.12.2026, r820) - Breakeven hilft dem Kern-Bot nicht; fuer Lucid sind WENIGER Lots besser (2 statt 3 MNQ), Verbund mit 1 MNQ je Baustein am besten
- Vorab c0bf2a0. Teil 1 Breakeven (Kern-Bot V2, gleicher Minutenpfad): ab +0,5R/+1R/+1,5R auf Einstieg bzw. +0,1R/+0,5R.
  Keine Variante in BEIDEN Zeitraeumen besser. BE10 (ab +1R auf Einstieg): Lernen 0,36 -> 0,53, aber Pruefen 1,39 -> 1,32, $/Monat 944 -> 842, Rueckgang 12,4k -> 8,1k.
  BE05 klar schlechter (Treffer 44 % -> 24 %). Bestaetigt Lektion 104/fruehere: Stop nicht nachziehen - die 2R-Gewinner laufen oft erst nach einem Ruecksetzer.
- Teil 2 Lots, Lucid 50K Eval (2019-26, 10.000 Pfade): Kern-Bot 1/2/3/4/6 MNQ -> bestanden 32/55/46/38/26 %, Konto weg 12/41/54/62/74 %;
  mittlerer Rueckgang im Pfad schon bei 2 MNQ 1.650 $ (Grenze 2.000 $) -> mehr Lots erhoehen nur das Sprengrisiko. Dynamisch (mehr Lots bei Gewinn/Puffer) 43-47 %, nicht besser.
  Verbund r819: 1 MNQ je Baustein 62 % bestanden / 32 % weg (Median 49 Tage), 2 je Baustein nur 41 %.
  → **Lektion 291: Fuer die 2.000-$-Grenze ist die Groesse der wichtigste Hebel - und zwar nach UNTEN: Kern-Bot mit 2 statt 3 MNQ besteht oefter (55 vs. 46 %).
  Breakeven-Stops schneiden die spaeten 2R-Laeufe ab. Mehr Lots lohnen erst mit mehr Puffer (funded, groesseres Konto).**

## Lektion 292 (05.12.2026, r821) - Mehr Bausteine machen den Verbund schlechter (Auswahl-Ueberanpassung); Tick-Bestaetigung: Kern, V3, FVG halten, MSNR verliert 2025-26
- Vorab 269b0ad. r821a: 291 Kandidaten aus der r578-Bibliothek + VB85/V1-ORB, Auswahl NUR auf 2010-18 (38 zulaessig, 4 aufgenommen: FVG 15m/30m Ziel VP-Monat,
  C MSNR-4h-Durchbruch + FVG 60m, FVG 15m Ziel VP-Tag). Lernen Sharpe 0,93 -> 1,45, Pruefen 2019-26 aber 1,81 -> 1,63 (Lucid 62 -> 57 % bei gleicher Schwankung)
  -> NICHT besser. Der vierte Zusatz war im Pruefen sogar negativ (PF 0,97). Wer aus 291 waehlt, passt sich dem Lernzeitraum an.
- r821b Tick-Bestaetigung (625 echte MNQ-Tick-Tage, Fuellung/Stop/Ziel Tick fuer Tick, gleiche Signale): Minute und Tick praktisch identisch (Korrelation 1,00):
  FVG-10m-MSNR-4h PF 1,26 -> 1,25 (1.034 Trades), Kern-Bot V2 1,58 -> 1,57 (405), V3 1,30 -> 1,30 (266 Tage) = BESTAETIGT.
  MSNR-Durchbruch 0,86 -> 0,86 (78 Trades, -660 Pkt): Modell stimmt, aber der Baustein verliert in diesen 2 Jahren -> nach Vorab-Regel nicht bestaetigt.
  Verbund auf Ticks (4 Bausteine, je 1 MNQ): PF (Tage) 1,63, Sharpe 2,50, +1.628 $/Monat.
  → **Lektion 292: Der Verbund-Effekt kommt von WENIGEN, gut begruendeten, schwach korrelierten Bausteinen - nicht davon, moeglichst viele Varianten zu stapeln.
  Fuer die MT5-Umsetzung: Kern-Bot + V3 + FVG-10m-MSNR-4h (alle tick-bestaetigt, zusammen ~3,5 Trades/Tag); MSNR-Durchbruch vorerst weglassen.**

## Lektion 293 (05.12.2026, r822) - Im FTMO zaehlt die Schwankung, nicht der Ertrag: mehr Bausteine nur zum VERTEILEN der Groesse nutzen
- Vorab 6b9187d (beschreibend, 2021-26 = Pruefzeitraum der Bausteine). FTMO 200K Swing, flotte r797, 47 Starts je 24 Monate, Puffer 10.000 $.
- V3 + FVG zusaetzlich mit voller Groesse (gleiche $/Pkt wie der Kern-Bot): +19.400 statt +10.300 $/Monat ohne Prop-Regeln, aber 23 Tage < -10.000 $
  -> Konto 8,2x in 24 Monaten verloren (statt 0,72x), Median netto 24 M nur +132.600 statt +125.400.
- Gleicher Nasdaq-Intraday-Teil auf die Schwankung des alten V2 allein skaliert (x0,45): Sharpe 2,42 -> 2,51, Rueckgang 47.900 -> 29.100 $,
  Konto verloren 0,72x -> 0,06x (94 % der Starts ohne Verlust), Median 24 M +131.900, schlechtester Start +98.100 statt +68.700.
  Nur Nasdaq (V2+V3+FVG x0,45 + 9 Regeln, = EIN EA FTMO_Nasdaq_Alles_EA): verloren 1,15x -> 0,09x, Median +89.300 -> +103.200.
- Korrelation V3+FVG zu V2 0,23, zu den 9 Rueckkauf-Regeln 0,04, zu Gold/BTC/USDJPY 0,05.
  → **Lektion 293: Bei festen Verlustgrenzen bringt ein neuer, schwach korrelierter Baustein nur dann etwas, wenn die Gesamtgroesse gleich bleibt
  (Risiko verteilen statt aufstocken). Dann sinkt die Ruin-Rate stark, der Ertrag bleibt etwa gleich oder steigt leicht.**

## Lektion 294 (05.12.2026, r823 + MT5-Test des Nutzers) - Lot-Gitter: aktuelle Groessen nahe am guten Bereich; Netting zerstoert Mehr-Teile-EAs
- Vorab 07045e3. 624 Kombinationen (Kern/V3/FVG/Rueckkauf je x0/0,5/1/1,5/2 der EA-Einstellung), FTMO 200K, Puffer 10.000, 47 Starts.
- Allein besteht kaum ein Baustein FTMO sinnvoll (Kern x1: Median +18.500, verloren 0,26x; Rueckkauf x1: besteht nie). Nur der Verbund traegt.
- Mit Gold/BTC/USDJPY: aktuell Median +131.800, verloren 0,06x, Rueckgang 29.100, Sharpe 2,51. Regel-Wahl Kern 0,5 / V3 1,5 / FVG 1 / Rueckkauf 1,5:
  Median +144.100, verloren 0,02x, Rueckgang 25.400, in beiden Start-Haelften besser (stabil) - ABER 6 statt 1 Tage < -8.000 $ (Tagesschluss),
  2 Tage < -9.000 (V3 x1,5: 20.02.2026 V3 allein -7.471) -> naeher an der 10.000-$-Tagesgrenze; intraday nicht gerechnet. Nur Bot: Regel-Wahl NICHT stabil.
  Hoechster Median (Kern 2 / V3 1,5 / FVG 1,5 / Rueckkauf 1,5): +191.700, aber Konto 2,4x verloren.
- MT5-Test des Nutzers 01.-20.01.2026: 200.000 -> 16.000 $, Python gleicher Zeitraum +7.461 $ (schlechtester Tag -2.365). Sehr wahrscheinlich Netting-Konto:
  mehrere Teile mit eigener Magic auf EINEM Symbol finden ihre Position nicht mehr und handeln nach. EA startet jetzt nicht mehr auf Netting, Gesamt-Schutz -9 %.
  → **Lektion 294: Ein Mehr-Teile-EA muss Netting verweigern und eine harte Gesamtbremse haben; und bei festen Tagesgrenzen zaehlen Tage nahe an der Grenze
  mehr als ein paar Prozent Median.**

## Lektion 295 (05.12.2026, r824) - MT5-Test entlarvt FVG: ict_lib.sim hatte einen Zukunftsblick bei mehreren wartenden Limit-Auftraegen
- MT5-Test des Nutzers (Vantage NAS100ft, 2026-01..11, 200K EUR, alle Teile): +89.220 EUR, PF 1,19. Je Teil gegen Python (r808/r819):
  Kern +47.800 vs +42.700 (Tage-Korr. 0,96), V3 +41.500 vs +43.800 (0,95), Rueckkauf +24.000 vs +16.500 (Monate 0,91, Swap im Tester 0),
  FVG -30.500 vs +25.600 (Korr. 0,29, 618 statt 491 Trades). -> Kern/V3/Rueckkauf richtig zusammengebaut, FVG nicht reproduzierbar.
- Zwei Ursachen: (1) EA-Fehler: V3/FVG werteten jede M1-Kerze beim ersten Tick aus (CopyRates lieferte die laufende Kerze mit; der Kern-Teil
  filterte r.time < t0, die neuen Teile nicht) -> V3 1 Min. zu frueh, FVG mehr Signale. In Python nachgestellt: erklaert die Trade-Zahl, nicht den Verlust.
  (2) Python-Fehler: ict_lib.sim nimmt bei ueberlappenden Setups den AELTEREN und den neueren nur, wenn der aeltere bis zum Ablauf nie gefuellt wird.
  Das ist ein Zukunftsblick: gerade die Trades, durch die der Kurs danach durchlaeuft, werden uebersprungen. Kausal (erste Fuellung gewinnt):
  MNQ 2019-25 PF 1,18 -> 0,92, 2026 1,15 -> 0,76. Die Tick-Bestaetigung r821b hat das NICHT gefunden (gleiche Trade-Auswahl auf Ticks nachgespielt).
- Folgen: FVG aus dem EA (Schalter aus). r819-r823 mit FVG sind ueberholt; ohne FVG (r823-Gitter, FVG 0): nur Bot Median +41.200 $/100K/24 M (verloren 0,09x),
  mit Gold/BTC/USDJPY +53.700 $ (0,06x). VERDAECHTIG und neu zu pruefen: alles mit ict_lib.sim und mehreren gleichzeitigen Limit-Setups
  (r563 ICT, r575 MSNR-Durchbruch, r578-r581 FVG-Familie, r589, r811). Eigene Engines (Kern r803, V3 g5, Rueckkauf, Gold/BTC/USDJPY r770) nicht betroffen.
  → **Lektion 295: Eine Tick-Bestaetigung prueft nur die Ausfuehrung, nicht die Trade-AUSWAHL. Jede Simulation mit mehreren wartenden Auftraegen muss
  streng zeitlich laufen (wer zuerst gefuellt wird, gewinnt). Der echte Plattform-Test (MT5) ist Pflicht, bevor ein Baustein als bestaetigt gilt.**

## Lektion 296 (05.12.2026, r825) - Nach Fehlerbereinigung bleibt wenig Luft: Kalender-Effekte meist weg nach CFD-Kosten
- Vorab 6a1c7b4. NQ 2010-06..2026-11, Kosten 1,5 Pkt + 0,02 %/Tag, Netto je Trade: Monatswechsel 2010-18 -0,01 % / 2019-26 +0,15 % (t 0,5),
  Vor-Feiertag -0,10 / +0,02 % (t -0,9), Ueber-Nacht -0,025 / -0,002 % (t -1,6) -> durchgefallen. Vor-FOMC +0,001 / +0,237 % (t 2,23, FDR ok) -> formal bestanden,
  aber der Effekt fehlt 2010-18 komplett (Lucca/Moench-Drift war nach Veroeffentlichung erst weg, kam 2019-26 wieder).
- V3 mit Vol-Steuerung (Paper): Sharpe 0,80 -> 0,82 (Lernen), 0,94 -> 0,82 (Pruefen) -> nein (wie Lektion 173).
- FTMO 100K Gitter (108 Kombinationen, nur Nasdaq): Kern 1 / V3 1 / Rueckkauf 15 % / Vor-FOMC 30 %: Median 24 M +42.200 statt +41.200 $, Rueckgang 12.400 statt 13.000,
  verloren 0,09x unveraendert. Mit Gold/BTC/USDJPY +58.000 $ (0,11x).
  → **Lektion 296: Mit sauberer Rechnung ist der Nasdaq-Teil weitgehend ausgereizt (Kern, V3, Rueckkauf, etwas Vor-FOMC). Groessere Spruenge kommen nur noch
  von anderen Maerkten (Gold/BTC/USDJPY, Rueckkauf auf anderen Indizes) oder mehr Konten - nicht von weiteren Nasdaq-Varianten.**

## Lektion 297 (05.12.2026, r826) - Der Rueckkauf-Korb ist ein US-Effekt: auf Nikkei, ASX, DAX, CAC, FTSE, HSI im Pruefen weg
- Vorab dcd4f17. Genau die 9 Bot-Regeln je Index (keine Neuauswahl), 10 % Nennwert je Regel, Kosten 0,03 %/Runde + 0,02 %/Tag, Lernen 2013-19 / Pruefen 2020-26.
  Sharpe Lernen -> Pruefen: Nikkei 0,85 -> 0,23 (PF 1,07), ASX 0,30 -> -0,10, DAX 0,10 -> -0,23, CAC 0,33 -> -0,07, FTSE -0,04 -> 0,03, HSI -0,27 -> -0,01,
  S&P 0,45 -> 0,92 (p 0,006, einziger bestandener), Kontrolle NSXUSD 0,65 -> 1,03 (Korr. 0,92 zum r789-Korb = Rechnung stimmt).
- S&P-Korb laeuft zu 0,81-0,87 mit dem Nasdaq-Korb -> keine echte Streuung. FTMO 100K: Rueckkauf-NQ 10 % + S&P 5 % = Median +43.300 statt +42.200 $ (gleiche
  Verlustquote, erste Start-Haelfte schlechter) - im Rauschen; mehr S&P-Gewicht erhoeht die Kontoverluste (0,5-1,8x).
  → **Lektion 297: Mean-Reversion nach schwachen Tagen ist (2020-26) vor allem ein US-Index-Effekt. Andere Indizes bringen nach CFD-Kosten nichts.
  Formal "besser" (+1.000 $) lohnt den Mehr-Symbol-Umbau nicht - neue Fehlerquelle ohne echten Streueffekt.**

## Lektion 298 (05.12.2026, r827/r828) - FTMO-Tagesgrenze zaehlt OFFENE Verluste aus Vortagen: Rueckkauf 15 % war viel zu gross
- 2. MT5-Test des Nutzers (R823-Fassung, NAS100 Vantage, 2025-01..2026-11, 100K EUR): +61.883 EUR, PF 1,15. Je Teil gegen Python (gleiche Groessen):
  Kern +31.900 vs +25.300 (Korr. Tage 0,92), V3 +32.600 vs +50.700 (0,96 - Hoehe nur 64 %, beim NAS100ft-Test 95 %: Kosten/Kurse des Cash-CFD),
  FVG -7.400 vs +37.200 (erwartet, r824), Rueckkauf +8.000 vs +16.200 - 73 Rueckkauf-Ausstiege ausserhalb der Regel (-35.116 EUR) durch den Konto-Schutz,
  oft um 00:00 FTMO-Zeit: die ueber Nacht gehaltenen Positionen lagen im Minus.
- FTMO (ftmo.com/en/trading-objectives): Grenze = Kontostand 00:00 CE(S)T - 5 %, Equity (inkl. offener Positionen) darf nicht darunter -> offene Verluste aus
  Vortagen zaehlen voll. flotte (r797) pruefte nur den Tagesverlust -> neu flotte(carry=...). Rueckkauf (10 %/Regel) lag bis -4.347 $ offen zum Vortagesschluss.
- r828 (72 Kombinationen, richtige Regel): bisherige Empfehlung (Rueckkauf 15 %, Vor-FOMC 30 %) Median +26.400 $ und 4,7x verloren (alte Regel: +42.200 / 0,09x).
  Neu: Kern 1 / V3 1 / Rueckkauf 5 % / FOMC aus: Median +33.100 $, 0x verloren, Schutz-Tage 0. Mit Gold/BTC/USDJPY +45.900 $ (deren Nachthaltung ohne carry -> optimistisch).
  Ueberholt: Groessen aus r822/r823/r825/r826 (alle ohne carry).
  → **Lektion 298: Bei Swing-Konten mit Tagesgrenze muss die Simulation den offenen Verlust der Nachtpositionen zum Tagesbeginn mitzaehlen. Ein Bot-Teil, der in
  fallende Kurse kauft und haelt, braucht dann viel kleinere Groesse - sonst schliesst der Schutz genau im Tief. Der echte MT5-Test hat es gezeigt.**

## Lektion 299 (05.12.2026, r829) - Mitternachts-Neustart hilft nicht; V3-Luecke im Cash-CFD = Kosten + vom Schutz gesperrte Tage
- Vorab f5fa61d. Rueckkauf-Positionen im Minus vor dem FTMO-Tageswechsel (01:00 Server, GMT+2+DST laut FTMO) schliessen und neu eroeffnen (Kosten 1,5 Pkt,
  ~200 $/Jahr bei 10 %): schlimmster Offenbetrag nur -4.347 -> -3.995 $. Gitter (72): beste weiterhin Kern 1 / V3 1 / Rueckkauf 5 % / FOMC 0 - Median +32.956 vs
  +33.139 $ ohne Neustart -> NICHT besser, nicht eingebaut. Grenze sind die Tagesverluste selbst und die Wochenend-Offenbetraege, nicht die normalen Naechte.
- Stress V3 x0,65 (MT5 NAS100-Cash lieferte 64 %): Empfehlung Median +27.000 $, verloren 0,06x -> realistische Spanne je 100K/24 M etwa +27.000 bis +33.000 $.
- V3 MT5 vs Python je Tag (2025-26): Python +4.290 Pkt (1,74 Pkt Kosten/Trade), MT5 +2.969 Kurs-Pkt; gemeinsame Tage -1,96 Pkt je Trade zusaetzlich (Spread des
  Cash-CFD), dazu fehlende Trend-Tage (04.04.2025 Python +378, MT5 kein Trade - Konto-Schutz hatte nach den grossen Rueckkauf-Verlusten gesperrt).
  → **Lektion 299: Auf CFDs rechne fuer V3 mit ~3,5-4 Pkt Kosten je Trade statt 1,74. Und ein Teil, der den Konto-Schutz ausloest, kostet auch die anderen Teile -
  Groesse jedes Teils muss zur gemeinsamen Tagesgrenze passen.**

## Lektion 300 (05.12.2026, r830) - Gesamtplan FTMO 100K mit echter Tagesgrenze: alle 4 Bots, ~+42-46k $ je Konto in 24 Monaten
- Pruefung (keine Auswahl): Nasdaq-EA (Kern 1, V3 1, Rueckkauf 5 %) + Gold 0,625+0,625 % + BTC 0,625 % + USDJPY 3 % (r770). BTC und USDJPY halten nicht ueber
  den FTMO-Tageswechsel; Gold haelt Longs bis 02:00 NY, Verlust durch Stop <= 1,25 %.
- Median 24 M +45.900 $, 0x verloren; mit V3 x0,65 (CFD-Kosten) +42.000 $, 0x. Ganz vorsichtig (Gold-Vortagesverlust zaehlt nochmals) 0,51x - einziger Tag
  06.08.2024 (Nasdaq -2.662, offener Rueckkauf -1.134, Gold -1.278); der Gold-Verlust war ein voller Stop am 05.08. (verbucht) -> Doppelzaehlung, real kein Riss.
  USDJPY 2 statt 3 % aendert daran nichts -> bleibt 3 %.
  → **Lektion 300: Erst wissen, welcher Teil wann ueber den Tageswechsel haelt, dann den knappsten Tag zerlegen - nicht pauschal Groessen kuerzen.**

## Lektion 301 (06.12.2026, r831) - Instagram-Gold-Bots (Stop-and-Reverse-Trailer, Stop-Gitter): nach Kosten in keiner Fassung profitabel
- Vorab 81f50d4. Reel 1 (EK99): immer im Markt, Stop + Gegen-Stop dicht hinter dem Kurs. Reel 2 (Steev GTS): 11 Buy-Stops / 11 Sell-Stops im Abstand 0,30 $.
  HistData-XAUUSD jeder Tick 2009-03..2026-11 (4.559 Tage), Mittelkurs, Stops zum ersten Tick jenseits des Levels gefuellt, Kosten 0,10/0,20/0,35 $ je Runde.
- Stop-and-Reverse d = 0,3/0,5/1/2/5 $: 20-2.275 Wenden am Tag, brutto ~1 Cent je Wende, netto bei 0,10 $ Kosten PF 0,00-0,65 (Summe -14k bis -910k $ je 0,01 Lot).
  Stop-Gitter: brutto PF 0,97-1,17 (Zufall), netto bei 0,20 $ PF 0,00-0,99; bestes (g = 3 $, Ziel 20g, kein Stop) 0,99. Bestanden: keine.
- Methodik: v1 (Sekunden-Raster, Stop-Fuellung zum Level) ergab Brutto-PF bis 223 - Artefakt: zwischen zwei Abtastungen uebersprungene Levels wurden zum
  besseren Level statt zum Kurs gefuellt. Stops IMMER zum Kurs fuellen und auf Tick-Ebene rechnen, wenn die Abstaende klein sind.
  → **Lektion 301: Werbe-Reels zeigen Minuten mit Gewinn. Mechaniken, die sehr oft handeln (Wenden, Gitter), verlieren den Spread viel schneller,
  als ihr Mini-Vorteil einbringt. Und: ein unglaublich guter Brutto-PF ist fast immer ein Fuellungs-Fehler in der eigenen Simulation.**

## Lektion 302 (06.12.2026, r832) - Auch "optimiert" (Zeitfenster, ATR-Abstaende, Trendrichtung) bekommen die Instagram-Gold-Bots keinen Vorteil
- Vorab 433917d. 45 Varianten (Gitter 36, Stop-and-Reverse 9), jeder Tick 2009-26, Kosten 0,20 $: im Lernen 2009-17 erreicht KEINE PF > 1,1 -> nichts zu pruefen.
  Bestes: Gitter ganztags, Abstand 0,1 x ATR14, nur in Trendrichtung (Vortag vs. SMA20), Korb-Ziel 20g ohne Stop: PF 1,05 (Lernen) / 1,04 (Pruefen), bei 0,35 $ 1,01
  -> der Trend-Filter macht aus dem Zufall einen sehr duennen Trendfolger, nach Kosten praktisch null. London-/NY-Fenster schlechter (Pruefen PF 0,77-0,98).
  → **Lektion 302: Ein Mechanismus ohne Vorteil wird durch Filter nicht profitabel - er wird nur seltener. Zeit nicht in Werbe-Bots stecken.**

## Lektion 303 (06.12.2026, r833) - Fixing-Fluesse: Yen-Kreuze bestehen, sind aber derselbe Fluss wie der USDJPY-Bot; London-Fix durchgefallen
Vorab r833_vorab.json (Commit 3e0b3da).
- F1 Tokio-Fix Monatsletzter (Verkauf 00:55, raus 02:55 UTC) auf Yen-Kreuzen, netto Pips je Trade, Lernen 2013-19 / Pruefen 2020-26:
  EURJPY PF 1,38/3,99 (p 0,0000) | CADJPY 1,37/1,62 (p 0,033) | CHFJPY 1,56/4,01 (p 0,0000) = bestanden; GBPJPY 1,20/2,73 knapp nicht (Lernen = 1,20); AUDJPY, NZDJPY durchgefallen. USDJPY-Kontrolle 1,90/2,95 (= laufender Bot).
- F2 London-Fix Monatsletzter, Richtung Melvin/Prins: alle 6 Paare im Lernen PF 0,70-0,97 -> durchgefallen.
- r833b: Korrelation der Kreuze mit USDJPY 0,77-0,82 (untereinander bis 0,92). Mittel/Std je Trade: USDJPY allein 0,31, Korb aus 4 0,28, nur Kreuze 0,25; schlechtester Tag fast gleich (-0,55 / -0,54 / -0,53 %).
  -> derselbe Yen-Fluss, kein zweiter Vorteil. Die Kreuze bestaetigen, dass der USDJPY-Bot echt ist, bringen aber keine Streuung.
  → **Lektion 303: Ein bestandener Test auf einem verwandten Markt ist oft derselbe Vorteil nochmal. Erst Korrelation pruefen, dann einbauen - Risiko auf 4 Paare verteilen = gleiches Risiko wie 1 Paar groesser.**

## Lektion 304 (06.12.2026, r835) - MT5-Tests aller 4 Bots 2021-2026 bestaetigen die Rechnung; Puffer 2.500 $ ist der beste Kompromiss
- Nutzer-Tests (Vantage, EUR, Zinseszins) je 100K normiert: Nasdaq-EA PF 1,34 +2.130 $/Mon | Gold 1,69 +790 | BTC 1,51 +566 | USDJPY 2,84 +240.
  Python (r830): Gold +793, USDJPY +256, BTC +447 = deckungsgleich; Nasdaq 23 % darunter (V3-CFD-Kosten, wie r827). Gesamt PF 1,43, +3.716 $/Mon, Tages-Korrelation ~0.
- FTMO-Simulation (nur geschlossene Trades): Phase 1 Median 74 Tage, Phase 2 bis Tag 140, 1. Auszahlung Tag 176 (Puffer 0) / 196 (2.500) / 217 (5.000).
  Puffer 0 = 0,43x verloren je 24 M, 2.500 und 5.000 = 0,02x -> **2.500 $ Puffer: gleiche Sicherheit, 3 Wochen frueher Geld, mehr netto.**

## Lektion 305 (06.12.2026, r837) - Gold mit >= 0,7 Trades/Tag: auch mit echtem (niedrigerem) Spread keine Regel mit gutem PF
- Vorab e7fb34e. Neue Daten: XAUUSD 1-Min 2009-2026 aus Ticks (Repo BTC, histdata/XAUUSD_1m). Kosten 0,30 $/oz (FTMO-Schaetzung), auch 0,20/0,40.
- H1 Asien long jeden Abend 18:05-02:00 NY: 0,97 Trades/Tag, PF 1,10 (2009-17) / 1,04 (2018-26), Bloecke 1,11/1,11/0,85/0,98/1,10, p 0,135; selbst bei 0,20 $ nur 1,06.
  H2a (nur Trend) 1,00/1,02, H2b (nach fallendem NY-Tag) 1,04/0,93, H3 NY-Vormittag short 0,94/1,00, H4 beide 1,00/1,02 -> 0 von 5 bestanden.
- Die Asien-Drift ist echt, aber im Schnitt nur ~0,47 $/oz brutto je Nacht bei ~10 $ Schwankung - nach jeder realistischen Kostenannahme bleibt PF ~1,0-1,1.
  → **Lektion 305: Bei Gold gibt es keine taegliche Regel mit gutem PF - mehr Trades heisst hier PF gegen 1. Mehr Gold-Trades nur ueber weitere seltene, echte Effekte
  (oder Silber mit gleicher Zeitstruktur), nicht ueber Haeufigkeit.**

## Lektion 306 (06.12.2026, r839) - Stop-and-Reverse-Trailer auf Nasdaq 1-Min: auch hier nach Kosten kein Vorteil
- Vorab 871b406. NQ 1-Min 2010-06..2026-11, 09:30-15:55, immer im Markt, Stop = bestes Extrem -/+ d, Treffer -> sofort umdrehen. d = 0,05/0,10/0,20/0,30 x ATR14.
- Netto 1,5 Pkt: PF Lernen 0,01 / 0,02 / 0,30 / 0,63, Pruefen 1,41 / 0,51 / 0,84 / 1,00 (3,0 Pkt: 0,31 / 0,20 / 0,63 / 0,86) -> 0 von 4.
  Brutto-PF 9-16 bei d = 0,05 ATR ist ein Artefakt (Stop-Fuellung zum Level auf 4-Punkt-Kerzenweg, wie r831 v1) - selbst mit diesem geschenkten Vorteil scheitert es netto.
  → **Lektion 306: Stop-and-Reverse mit staendigem Trailing ist auf Gold (r831/r832) UND Nasdaq ein Kostenfresser: viele Runden, Brutto nahe PF 1. Der funktionierende
  Verwandte ist V3 (Rauschband + VWAP-Trail, nur alle 30 Min entscheiden) - wenige, breite Ausbrueche statt jede Minute.**

## Lektion 307 (06.12.2026, r841) - "Feierabend" (NY-ORB + enges Trailing): 83 % Treffer, aber der Spread frisst alles; auch mit 1 Trade/Tag kaum Vorteil
- MT5-Test des Nutzers (NAS100 Vantage 2026-01..11, 8 Lot): 15.300 Trades (~68/Tag, 45 s Haltedauer), Gewinner 15 EUR / Verlierer 112 EUR, PF 0,66, -99.712 EUR (Konto weg).
  Spread ~1 Pkt x 15.300 x 8 Lot ~ 110.000 EUR = der ganze Verlust -> brutto ~0. Ursache: nach jedem Ausstieg sofort Wiedereinstieg + Trailing sichert nur +0,5 Pkt.
- r841 (Vorab 111e1d5) NQ 1-Min 2010-26, 1 Trade/Tag, breite Ausstiege, 1,5 Pkt: F1 Stop ORB-Gegenseite 2R PF 0,78/1,06, F2 Stop 0,25 ATR 0,78/1,01,
  F3 mit Trendfilter 0,74/1,11, F4 ohne Ziel 0,78/1,06 -> 0 von 4 (erst ab 2021 leicht positiv).
  → **Lektion 307: Hohe Trefferquote mit Mini-Gewinnen und vollen Verlusten ist ein Kosten-Trick, kein Vorteil. Die belastbare Form der Eroeffnungs-Idee ist
  Kern-Bot A (Bewegung 09:30-09:44 > 0,15 ATR, Stop 0,25 ATR, 2R) - schon im Nasdaq-EA.**

## Lektion 308 (06.12.2026, r842-r843) - NEUER FUND: 5-Min-Opening-Range (Zarattini/Aziz) mit engem ATR-Stop - PF ~1,5 auf NQ 2010-2026, auf Ticks bestaetigt
- Netz: Zarattini/Aziz 2023 (SSRN 4416622) 5-Min-ORB QQQ; Nachbauten auf Index-CFDs "netto null", NQ-Variante mit Gap/Volumen-Filter aussertest verloren.
- r842 (Vorab 5a96fc7, 30 Varianten, NQ 1-Min 2010-26, Kosten 0,006 % = 1,5 Pkt bei 25.000): bestanden 9, beste "A L5 th0,1 Stop 0,1 ATR Ziel 10R":
  0,46 Trades/Tag, PF 1,51 (2010-17) / 1,55 (2018-26), Bloecke 1,32/1,49/1,48/1,49/1,64, bei fest 3 Pkt 1,41, p < 0,0001; Korrelation mit Kern-Bot A 0,46.
  Stop am Kerzen-Extrem (Paper) nur PF ~1,2; Momentum-Burst B k2,5 h30 1,20/1,31 (Korrelation -0,03).
- r842b echte MNQ-Trades 2024-11..2026-11 (Stop = erster Trade jenseits = echter Schlupf): PF 1,53 vs 1-Min 1,57, Tages-Korrelation 0,99.
- r842c 135 Nachbarn (L 3/5/10 x Koerper x Stop 0,05-0,2 ATR x Ziel 5R/10R/Schluss): alle PF > 1, Median 1,31, 81 % > 1,2; Gewinner jedes Jahr 2010-2026 im Plus (+9 bis +96 R).
- r843 FTMO-Plan (mit FTMO-Kosten, Nacht-Verluste): + ORB 0,25 %/Trade: +4.742 statt +3.439 $/Mon, 24 M Median +58.400 statt +40.200, verloren 0,21x statt 0,06x;
  1 Konto ab 2021 mit 10K Puffer: 68 Auszahlungen / 246.800 $ statt 58 / 171.800 $. 0,5 % -> 1,1x verloren (zu viel; Treffer nur ~21 %, lange Verlustserien).
  → **Lektion 308: Der Unterschied zu allen frueheren ORB-Tests ist der ENGE Stop (0,1 ATR) mit grossem Ziel (1 ATR) nach einer klaren ersten 5-Min-Kerze -
  wenige grosse Gewinner bezahlen viele kleine Verluste. Glatt, jedes Jahr positiv, auf Ticks bestaetigt -> EA Feierabend_ORB5 (0,25 %). Erst Demo.**

## Lektion 309 (06.12.2026, r844/r845) - ORB 5 Min ist Nasdaq-spezifisch; Momentum-Burst bringt FTMO-Risiko statt Gewinn
- r844 (Vorab, Regel unveraendert, HistData M1 2013-26, 0,01 %): NSXUSD (2. Nasdaq-Quelle) PF 1,63/1,51, 14/14 Jahre plus = BESTANDEN;
  S&P 1,34/1,04, DAX 1,50/1,00, FTSE 1,02/0,86, CAC 1,22/0,95, Nikkei 1,53/1,08, Hang Seng 1,21/1,15, ASX 0,99/1,00 -> durchgefallen (wie Lektion 22: Nasdaq-Momentum).
- r845: r842-B "Momentum-Burst k2,5 h30" (formal bestanden, Korrelation ORB 0,01) im FTMO-Plan: schlimmster Tag -16,8 R -> mit 0,1 % verloren 0,72x statt 0,21x,
  Median sogar kleiner -> NICHT einbauen.
  → **Lektion 309: Ein Fund, der auf einer zweiten Datenquelle haelt, aber auf Nachbarmaerkten nicht, ist marktspezifisch (Nasdaq-Eroeffnungsmomentum) - trotzdem echt.
  Neue Teile nur einbauen, wenn sie die FTMO-Tagesgrenze nicht reissen: seltene -15R-Tage machen jeden Zusatzgewinn wertlos.**

## Lektion 310 (06.12.2026, r846-r848) - Weitere Bots: die ORB-Struktur wirkt NUR zur Nasdaq-Kassaeroeffnung; Nasdaq-Nacht und Gold-Sitzungsmomentum zu schwach
- r846 (Vorab e582dd0): 5-Min-Eroeffnungs-Struktur an 10 anderen Eroeffnungen: NQ 03:00/08:30/10:00, Gold 03:00/08:20/09:30, BTC 09:30/00:00 UTC, USDJPY Tokio/London
  -> 0 von 10 (bestes NQ 03:00 0,80/1,17; Gold 08:20 1,01/1,01; BTC PF 0,5-0,7).
- r847 (bekannte r762-Variante): USDJPY Gotobi-Tage ohne Monatsletzte PF 1,58/1,51 (64/Jahr); im FTMO-Plan mit 1 %: +140 $/Mon, verloren 0,19x statt 0,21x.
  Nutzer will nur Gold/Nasdaq -> nicht eingebaut (EA-Aenderung zurueckgenommen), als Option notiert.
- r848 (Vorab f02b258): Nasdaq Nacht-Long N1-N3 PF 1,02-1,04 / 1,09-1,11 (doppelte Kosten < 1); Gold Asien->London G1/G2 durchgefallen;
  Gold COMEX-90-Min-Bewegung > 0,75 ATR -> bis 16:25 mitgehen (G4) PF 1,42/1,73, aber nur 7 Trades/Jahr, p 0,03 (BH verlangt 0,014) -> nicht bestanden, Beobachtungskandidat.
  → **Lektion 310: Der ORB-Fund ist an den Nasdaq-Kassastart gebunden (Eroeffnungsauktion/Orderfluss der US-Aktien). Gold- und Nasdaq-Nebenzeiten tragen nach Kosten nicht.**

## Lektion 311 (06.12.2026, r849-r851) - Intensive Gold/Nasdaq-Runde: bestehende Ausstiege sind schon die besten, ORB-Kante nur in der ersten 5-Min-Kerze, Gold-Swing = Regime
- r849 (Vorab b4c9d27, Auswahl im Lernen, Bestaetigung im Pruefen): enger Stop + grosses Ziel auf Kern A (Lern-Bester 0,1/10R: Pruefen PF 1,41 > 1,26, aber Summe 376 < 402 R),
  Kern B (Pruefen 1,12 < 1,20), Gold-Nachtsignal (1,20 < 1,37) -> ueberall bleibt der bestehende Ausstieg. ORB-Ausstiege: Stop auf Einstieg ab +1R PF 1,81/1,71 (hoeher),
  aber weniger Gewinn (390 statt 572 R) -> Basis bleibt.
- r850: ORB-Zusatzsignale: zweite Kerze 09:35-09:40 (S2) 1,00/1,19, dritte (S3) 0,87/1,06, Umkehr nach Stopp U1 0,60/0,63, U2 0,89/0,86 -> 0 von 4.
- r851: Gold-Swing-Trendfolger (Donchian 55/20, SMA 20/100, je lang+kurz oder nur lang): Lernen 2009-17 PF 0,47-0,87, Pruefen 2018-26 1,49-5,15 -> reiner Gold-Bullenmarkt, 0 von 4.
  → **Lektion 311: Wenn Verfeinerungen eines bestehenden Bots im Pruefen nicht beides schaffen (PF UND Summe), bleibt er wie er ist. Die Suche nach weiteren Gold/Nasdaq-Bots ist auf den
  vorhandenen Kursdaten weitgehend ausgeschoepft - Neues braucht neue Information (z. B. Wirtschaftskalender, Optionsdaten, Orderbuch).**

## Lektion 312 (06.12.2026, r852) - Wirtschaftskalender (08:30-Nachrichten, FOMC) fuer Gold + Nasdaq: kein neuer Bot; ORB an Nachrichtentagen weiter handeln
- BLS-Archiv blockt (403) -> Nachrichtentage aus den Daten: NQ-Kerze 08:30 Spanne UND Volumen > 4x Median 08:00-08:29 -> 859 Tage (52/Jahr), 86 % der NFP-Regeltage erkannt.
- Vorab 7051c54: Nasdaq 08:30-Kerze mitgehen A1 PF 0,51/0,58 (klar negativ: Nachrichten-Kerze dreht), Fade A2 0,87/1,11; FOMC 14:00 F1 0,90/0,62, F2 1,09/0,67;
  Gold 08:30 mitgehen G1 0,97/0,82, Fade G2 1,17/0,91, Gold FOMC G3 3,11/1,08 (Ausreisser) -> 0 von 7.
- Filter fuer ORB 5 Min: an Nachrichtentagen nur mit der 08:30-09:29-Richtung (O1) oder ganz auslassen (O2): PF minimal hoeher (1,62 -> 1,63/1,67), aber Summe 905 -> 800/763 R
  -> ORB an Nachrichtentagen ist profitabel, NICHT abschalten.
  → **Lektion 312: Die Nachrichtenkerze um 08:30 laeuft eher zurueck als weiter, aber nicht genug fuer die Kosten. Kalender-Filter kosten den ORB-Teil Gewinn - Nachrichtentage bleiben drin.**

## Lektion 313 (06.12.2026, r855) - BTC-Bot mit FTMO-Kosten: Longs bis 20:00 halten verbessert ihn; enger Stop und Kapitulations-Kauf nicht
- Vorab 52c6ec7, Binance 1-Min 2019-26, Kosten 0,09 %/Runde, Auswahl im Lernen 2019-22, Bestaetigung im Pruefen 2023-26 (R bei gleichem Risiko).
- Teil-1-Ausstieg: Lern-Bester "Longs bis 20:00" PF 1,52 -> 1,71 / Pruefen 1,22 -> 1,32, Summe +16,4 -> +25,8 R -> UEBERNOMMEN (bestaetigt r730 A1).
  Enger Stop 0,15-0,35 ATR mit Ziel 3R/5R: Pruefen PF 0,99-1,28, nicht besser. Schwelle k 1,5: PF 1,49 aber Summe gleich (16,0 vs 16,4) -> Basis.
  Teil 2 mit Stop 0,5 ATR: schlechter (PF 1,49 vs 1,61) -> ohne Stop bleibt.
- Kapitulations-Kauf (z <= -4, 60 Min): mit FTMO-Kosten PF 1,28 / 1,05 (doppelte Kosten 0,84), mit 3-%-Stop 1,13 / 0,93 -> NICHT eingebaut.
  → **Lektion 313: Die "enger Stop + grosses Ziel"-Struktur ist kein Allheilmittel - sie wirkt nur beim Nasdaq-ORB. Bei BTC hilft die Asien-/Abend-Drift
  (Longs laenger halten); bei 0,09 % FTMO-Kosten ueberleben nur Regeln mit grossen Bewegungen je Trade.**

## Lektion 314 (06.12.2026, r856) - BTC mit FTMO-Kosten: nur der Tages-Trend (long ueber SMA50) traegt, knapp nicht bestanden
- Vorab 004c971, Kosten 0,09 %/Runde + 0,05 %/Nacht, Lernen 2019-22 / Pruefen 2023-26.
- W1 CME-Wochenende mitgehen PF 1,06/0,95; X1 BTC folgt Nasdaq-ORB 1,09/1,02 -> durchgefallen.
- Tages-Trend long: T1 Schluss > SMA50 PF 4,93/3,40 (74 Trades, doppelte Kosten 2,45), T2 Donchian 20/10 5,10/1,74, T3 SMA 20/100 8,00/2,14 (nur 14 Trades);
  alle verfehlen den vorab festgelegten t-Test (p 0,06-0,09; wenige, schiefe Trades).
- r856b (nachtraeglich, beschreibend): T1 gegen Zufallseinstiege mit gleichen Haltedauern: +700 % vs Median +192 %, 95 %-Grenze +541 % -> Rang-p 0,009 (Timing echt, nicht nur Beta).
  Als optionaler Teil TREND im FTMO_BTC_Plan_EA eingebaut, Standard AUS (20 % Nennwert).
  → **Lektion 314: Bei seltenen, schiefen Trend-Trades ist der t-Test schwach; der Zufalls-Vergleich mit gleicher Haltedauer ist der bessere Pruefstein - kuenftig vorab festlegen.**

## Lektion 315 (06.12.2026, r859/r860) - Mind. 3 Trades/Woche: ORB mit kleinerem Mindest-Koerper ist besser; Tages-Trends zu selten
- r859 (Vorab, Zufallsvergleich als Kriterium): Nasdaq long ueber SMA50 PF 1,20/1,85 aber Rang-p 0,78 (= nur Beta), ueber SMA200 1,06/5,47 Rang-p 0,65 -> durchgefallen;
  ETH long ueber SMA50 PF 4,15/1,81, Rang-p 0,049 -> BESTANDEN, aber nur ~10 Trades/Jahr (Nutzer will >= 3/Woche) und eng mit BTC-Trend verwandt -> nicht eingebaut.
- r860 (Vorab): ORB 5 Min Mindest-Koerper 0,05 ATR: 3,6 Trades/Woche, PF 1,38/1,45, Summe Lernen +419 (statt +332), Pruefen +634 (statt +572) R;
  FTMO-Plan 24 M Median +62.700 statt +58.400 $, verloren 0,11x statt 0,21x -> UEBERNOMMEN (Alles-EA + Feierabend_ORB5). Koerper 0: 4,9/Woche, PF 1,20/1,31.
  r860b: 0,30 % je Trade -> verloren 0,40x -> Risiko bleibt 0,25 %.
  → **Lektion 315: Mehr Trades lohnen sich, wenn die Nachbarschaft glatt ist - der etwas niedrigere PF wird durch mehr Gewinner und ruhigere Kurve mehr als ausgeglichen.**

## Lektion 316 (06.12.2026, r862) - "Sitzungs-Uebergabe" ueber ALLE Sitzungswechsel (Asien/London/NY/Abend) auf NQ, Gold, BTC: nichts mit >= 3 Trades/Woche
- Vorab 5f26eba: 7 Sitzungspaare x 3 Maerkte x Schwelle 0,25/0,5 ATR x mitgehen/dagegen = 80 Varianten, FTMO-Kosten.
- 0 in BH-FDR; bestes Gold "US-Tag -> Abend dagegen" (k 0,5) PF 1,38/1,05, 0,45/Tag; Gold Nacht->US-Tag mit (k 0,25) 1,07/1,12; NQ US-Vormittag->Nachmittag 1,00/1,11;
  BTC alle Paare mit 0,09 % Kosten deutlich < 1.
  → **Lektion 316: Die bestandenen Bots leben von SELTENEN, grossen Signalen (GNF > 0,5 ATR, ORB-Koerper, BTC > 1 Schwelle). Senkt man die Schwelle fuer >= 3 Trades/Woche,
  verschwindet der Vorteil in fast allen Sitzungen. Haeufigkeit gibt es nur dort, wo die Kante selbst haeufig ist (ORB 5 Min).**

## Lektion 317 (06.12.2026, r863) - Seltene grosse Asien/London/Wochenend-Signale: knapp daneben; bester Fund ueberschneidet sich mit dem Gold-EA
- Vorab (r863_vorab.json), 36 Varianten (Wochenend-Luecken > 1 ATR zu selten, < 20 Faelle). 0 in BH-FDR (Rang 1 braucht p <= 0,0028).
- Bestes: Gold London-Extrem (03:00-09:30 > 1,5 x ATR x Wurzel-Anteil) -> US-Sitzung mitgehen: PF 1,74/1,59, doppelte Kosten 1,53, 110/110 Trades, p 0,005.
  Aber 48 % dieser Tage sind ohnehin Gold-EA-Tage (Ergebnis-Korrelation 0,66); ohne diese Tage nur PF 1,29 (+6,8 % in 17 J.) -> im Kern derselbe Gold-Nacht-Effekt.
- NQ Asien-Extrem -> London 1,00/1,43, BTC ueberall < 1 im Pruefen oder nach doppelten Kosten.
  → **Lektion 317: Ausserhalb NY gibt es fuer Gold einen echten Fortsetzungs-Effekt nach grossen Bewegungen - der Gold-EA nutzt ihn schon. Nasdaq und BTC zeigen ausserhalb
  ihrer Hauptzeiten nichts Belastbares.**

## Lektion 318 (06.12.2026, r864) - MT5-Test BTC-Plan-EA 2026: Signale 100 % gleich, aber Long20 zahlt Nacht-Swap, den r855 nicht gerechnet hat
- MT5 Vantage 01.01.-27.11.2026: 122 Trades, +5.129 EUR, PF 1,22 (Teil1 75 / +365, Teil2 37 / +3.836, TREND 10 / +928 nach -1.882 Swap).
- Bis Python-Datenende 29.10.: Teil1 66/66 Tage gleich, Teil2 32/32, TREND 10/10 Trades gleiche Daten; Korr. 1,00, Vorzeichen 95 % / 100 %.
  MT5 etwas besser als Python (Vantage-Spread < angesetzte FTMO-Kosten). 2026 ist fuer Teil1 schwach (Python selbst nur +0,4 R; 2025 +0,5 R).
- Fehler gefunden: Teil1-Longs bis 20:00 NY laufen ueber den Tageswechsel 17:00 NY -> Swap ~0,038 R je Long (30 von 37 Longs 2026). r855 rechnete nur 0,09 %.
  Nachgerechnet: Long20-Vorteil Pruefen 2023-26 +9,4 R -> nach Swap ~+5,5 R (Lernen +8,7 -> ~+5,6). Bleibt positiv, aber nur gut halb so gross.
  → **Lektion 318: Jede Haltezeit ueber 17:00 NY (FTMO-Rollover) kostet Swap - auch Intraday-Verlaengerungen wie "bis 20:00". Immer pruefen, ob der Ausstieg nach dem Rollover liegt.**

## Lektion 319 (06.12.2026, r866/r867) - Indikatoren und hoehere Zeiteinheiten helfen weder als Filter noch als eigene Strategie
- r866: 20 Filter (Tag: SMA20/50/200, SMA-Kreuz, Vortag, RSI, Donchian-Mitte, MACD; Woche; 1h/4h-EMA20; Luecke; Regime ADX/ATR-Verhaeltnis/Choppiness)
  auf ORB, Gold-Nacht, BTC T1/T2: 0 von 61 in BH; bestes BTC-T1 Vorwoche gruen (p 0,02 Lernen, haelt im Pruefen, aber nicht signifikant).
- r867: 8 feste Regeln HTF-Richtung + Ausloeser auf 39 FTMO-Maerkten (Devisen, Indizes, Rohstoffe, Krypto): 0 von 312; Median-PF im Pruefen 0,80-0,89.
  → **Lektion 319: Die bestehenden Kanten sind schon "rein" - Indikator-Filter schneiden Gewinner wie Verlierer. Klassische Indikator-Regeln tragen die FTMO-Kosten nicht.**

## Lektion 320 (06.12.2026, r868) - Positionen mit festen Lots IMMER nach Marktwert pro Tag simulieren, nie am Ausstiegstag verbuchen
- BTC-TREND (20 % Nennwert beim Einstieg) war in r858/r865 am Ausstiegstag verbucht: 2021 = +120.000 $ je 100K (ein Trade 10/2020 -> 2021, +350 %).
- Nach Marktwert: 2021 +20.700; die Position waechst mit dem Kurs auf > 40 % des Kontos, ein BTC-Crashtag kostet bis -5,8 % -> FTMO-Tagesgrenze -> 90 % Kontoverlust.
- Ohne TREND: Plan +4.800 $/Monat je 100K (2021-26), Rueckgang -16.300, Verlust 12 % der Pfade in 4 Jahren; TREND 10 %: +5.070, 14 %.
  → **Lektion 320: Fuer Prop-Regeln zaehlt der schlimmste TAG nach Marktwert. Lange gehaltene Positionen mit festen Lots wachsen in Trends ueber jede Risikogrenze.**

## Lektion 321 (06.12.2026, r869-r871) - 2. Suchblock "schneller auszahlbar": weder Kombinationen noch Kontosteuerung noch ORB-Ausbau bestehen
- r869 A Indikator-Paare/Konsens 0/580, B Bots zusammen 0/12, C Risiko nach Kontostand: Lern-Sieger (Bremse) im Pruefen 92 % Kontoverlust.
- r870 ORB Stop-and-Reverse/Wiedereinstieg/ueber Nacht 0/4: ein gescheiterter ORB laeuft NICHT verlaesslich in die Gegenrichtung.
- r871 16 neue Indikatoren 0/49; Gold-Trendfilter kippen um 2018 (Lernen stark positiv, Pruefen negativ) -> Regimewechsel, kein fester Filter.
  → **Lektion 321: Mehr Kombinationen = mehr Zufallstreffer, nicht mehr Kante. Fuer ein 100K-Konto bleibt der Scaling-Plan der einzige belegte Weg zu 10.000 $/Monat.
  Knappe Kandidaten (ORB bei ER < 0,15, BTC-T1 mit Trend-Konsens, Gold-Nacht gegen Trend) nur vorwaerts beobachten, nicht nachtraeglich bauen.**

## Lektion 322 (06.12.2026, r872-r877) - 3. Suchblock: neue Informationsquellen (Devisen-Querschnitt, Fixing, VIX, COT) - nichts besteht, aber Gold-Nacht zeigt ein stimmiges Muster
- r872 Devisen-Querschnitt/Momentum 0/8 (FX-Momentum seit 2013 negativ), r873 Monatsende-Fixing 0/7, r874 ORB-Struktur auf Devisen 0/7, r876 VIX 0/22, r877 COT 0/13.
- r875 Puffer: 1. Auszahlung bei allen Puffern ~Monat 6; 10 % bleibt (wenig weniger Geld, deutlich weniger Kontoverlust).
- Gold-Nacht in drei unabhaengigen Quellen besser in "Stress/gegen den Strom": gegen den Tagestrend (r869/r871), bei VIX > 30 (r876), gegen die COT-Positionierung (r877);
  jeweils Lernen UND Pruefen in gleicher Richtung, aber einzeln nicht signifikant und vermutlich EIN Effekt (Spekulanten folgen dem Trend).
  → **Lektion 322: Ein Muster, das in mehreren Quellen auftaucht, ist ein Hinweis, kein Beweis - alle Daten 2009-2026 sind gesehen. Nur vorwaerts pruefen
  (Gold-Nacht-Trades ab jetzt mit Trend-/VIX-/COT-Lage protokollieren), nicht nachtraeglich einbauen.**

## Lektion 323 (06.12.2026, r878/r878b) - 13.279 Indikator-/Kerzen-Varianten auf allen FTMO-Maerkten: weniger Treffer als reiner Zufall
- 32 Indikator-Regeln x H1/H4/D1 x mit/ohne HTF-Trend x 40 Maerkte + 61 TA-Lib-Kerzenmuster; Haltedauer kurz (8/6/5) und lang (24/18/20); FTMO-Kosten + Finanzierung.
- 13.279 auswertbar (Rest < 50/30 Trades). BH q 0,05: 0. p < 0,01 im Lernen: 11 - bei reinem Zufall waeren ~133 zu erwarten: die Kosten schieben die Verteilung nach links.
- Pruefen PF > 1 nur bei 22 %. PF > 1,2 in BEIDEN Zeitraeumen (n >= 100): 34 statt ~14 bei Unabhaengigkeit, Korrelation PF Lernen/Pruefen 0,18
  -> etwas Bestaendigkeit, aber sie kommt aus dem Marktcharakter (Trendmaerkte Gold/BTC/ETH/USDJPY, Seitwaertspaare EURGBP/AUDCAD), nicht aus der Regel.
  → **Lektion 323: Mehr Varianten finden keine neue Kante - klassische Indikatoren und Kerzenmuster haben nach FTMO-Kosten keinen Vorteil.
  Die einzige bestaendige Information ist "welcher Markt trendet", und die nutzen Gold- und BTC-Trendteil schon.**

## Lektion 324 (06.12.2026, Fehlerpruefung r868c) - Wochenend-Tage bei 24/7-Maerkten einzeln fuehren; "erwartete Zufallstreffer" nur mit gleichen Kosten vergleichen
- r868 hatte BTC-TREND-Ergebnisse von Sa/So auf den Montag gelegt -> zwei der schlimmsten Tage kuenstlich vergroessert. Mit eigenen Wochenend-Tagen (r868c):
  TREND 20 % -> 60 % Kontoverlust (statt 90 %), TREND 10 % -> 14 %, ohne TREND -> 10 %. Schlimmster echter Tag bleibt Di 23.02.2021 (-6.045 $/100K) -> Schluss gilt.
  Achtung: r868c-Absolutwerte (Auszahlung/Monat) sind zu hoch, weil Wochenend-Zeilen die 10-Zeilen-Auszahlungsfrist und das 84-Zeilen-Scaling-Fenster verkuerzen; nur der Vergleich der Trend-Stufen gilt.
- r878: "11 statt ~133 Zufallstreffer" ist kein "schlechter als Zufall" - die 133 gelten fuer Mittel 0 ohne Kosten; zufaellige Einstiege MIT Kosten haetten aehnlich wenige.
- HistData-Zeitstempel (ftmo-1) direkt geprueft: richtig.
  → **Lektion 324: Bei 24/7-Maerkten zaehlt jeder Kalendertag einzeln fuer die Tagesgrenze. Zufalls-Vergleiche immer gegen Zufallseinstiege mit denselben Kosten formulieren.**

## Lektion 325 (06.12.2026, r879/r880) - Neue Daten (Einzelaktien, Orderflow-Ticks, EIA-Termine) bringen ebenfalls keinen neuen Bot
- r879 A: Zarattini "Stocks in Play" mit 11 Mega-Caps (2 Jahre): PF 0,72-1,04 - der Effekt lebt von vielen kleineren Aktien mit Nachrichten, nicht von AAPL/NVDA & Co.
- r879 B: Delta der ORB-Kerze ist fast immer (96 %) in Kerzenrichtung -> Orderflow verdoppelt nur die Kerzeninformation.
- r880: Oel-EIA-Termin 10:30: weder 5- noch 15-Min-Eroeffnungsstruktur traegt; Kontrolltage gleich schlecht.
  → **Lektion 325: Die Nasdaq-Eroeffnung ist ein Sonderfall (Kassamarkt oeffnet ueber einem rund um die Uhr gehandelten Future mit sehr vielen Teilnehmern).
  Weder Einzelaktien noch Nachrichtentermine anderer Maerkte wiederholen diese Struktur.**

## Lektion 326 (06.12.2026, r881-r883) - Orderflow gezielt: Fluss wirkt nur ueber Stunden und meist schon im Preis; der beste Fund ist ein Regime seit 2021
- Gelernt im Markt: Fluss erklaert die gleichzeitige Bewegung (BTC Korr 0,33 je Minute, 0,45 je Fenster), sagt die naechsten Minuten nicht voraus (|Korr| < 0,005).
  Ueber Stunden zaehlt, ob eine Bewegung von Aggressoren GETRAGEN war (BTC: +27 vs -1,5 bp) - aber Signale mit grosser Bewegung sind fast immer getragen.
- r881 BTC: Filter im Pruefen 2023-26 nicht bestaetigt. r882 MNQ: Nacht-Fluss in ORB-Richtung in BEIDEN Tick-Jahren besser (+0,88/-0,01 und +0,67/+0,04 R),
  Pruef-p 0,085 (Huerde 0,025) -> knapp nicht; alle Nachbar-Fenster gleiche Richtung.
- r883: Preis-Version (09:00-09:30) auf 14 unberuehrten Jahren durchgefallen: 2010-17 umgekehrt, seit 2021 jedes Jahr "mit" besser (6/6 inkl. Ticks).
  → **Lektion 326: Zwei gute Tick-Jahre koennen ein Regime sein, kein Gesetz - lange Minutendaten entlarven das. Ein Effekt, der erst seit 2021 gilt, ist nur
  vorwaerts zu pruefen. Fuer Orderflow-Regeln auf FTMO (MT5) fehlt ausserdem der Futures-Fluss; man braeuchte ATAS als Datenquelle.**

## Lektion 327 (06.12.2026, r884) - Orderflow x HTF/VWAP/Tagestrend/FVG: nichts; und ein gefaehrlicher Simulationsfehler bei Limit-Fuellungen
- 5 Orderflow-Ereignisse x 5 Rahmen x 1/5/15 Min (58 auswertbar) auf MNQ-Tick-Kerzen, Kosten 1,5 Pkt: 0 bestanden. Rahmen helfen minimal (Median-PF Pruefen
  ohne 0,86, mit Tagestrend/Nacht-Fluss 1,00/1,02), 15 Min besser als 1 Min (Kosten), aber nichts traegt.
- FEHLER im 1. Lauf: Limit-Einstieg im Kerzenverlauf, danach Pfad ab "nahem Extrem" - lag das Hoch VOR der Fuellung am Tief, zaehlte es als Ziel.
  Ergebnis: FVG-Limit PF 1,7-2,4 mit 31 Trades/Tag in beiden Jahren (unmoeglich gut). Korrigiert (Stop zuerst, Ziel nur mit dem Extrem NACH der Fuellung): PF 0,86-1,18.
  → **Lektion 327: Limit-Fuellungen in Kerzen-Simulationen sind die gefaehrlichste Fehlerquelle - nach der Fuellung darf nur der Rest der Kerze zaehlen, Stop vorsichtig
  zuerst. Ein PF ueber 1,6 bei vielen Trades/Tag ist IMMER zuerst ein Fehlerverdacht.**

## Lektion 328 (06.12.2026, r885-r893) - Orderflow-Block: kein Einstiegssignal, aber ein Regime - und ein selbst-anpassender Filter faengt es ein
- r885-r890: Krypto-Orderflow (7 J.), Nasdaq-Tagesstruktur, Fluss-Staerke, institutionelle Teilnahme, Fluss-Ausstiege, Krypto-Bestaetigung: zusammen 0 von ~45.
- Wiederkehrend: ORB/Kern laufen besser, wenn die Risiko-Stimmung VOR/BEI der Eroeffnung in Signalrichtung zeigt (NQ-Nachtfluss, NQ-Preis 09:00-09:30, BTC-Fluss,
  Grossauftraege in der ORB-Kerze) - aber nur in manchen Jahren (2010-17 eher umgekehrt, seit 2021/2023 deutlich).
- Selbst-anpassender Filter (nur Vergangenheit, 250 Trades): ORB gesamt +150 R (p 0,007, vor 2017 leicht schlechter); Kern-A BESTANDEN in beiden Haelften
  (Sharpe 0,082->0,094, p 0,014, +27 % R), Nachbarn 7/9. BTC-Trend-Konsens bestand formal, aber nur bei einer Schwelle (Spitze) -> verworfen.
  → **Lektion 328: Wenn ein Effekt kommt und geht, ist ein fester Filter falsch, ein adaptiver (nur Vergangenheit) testbar ueber die ganze Historie.
  Bestanden zaehlt erst mit Nachbar-Plateau: Kern-A ja (7/9), BTC-Konsens nein (Spitze bei 8).**

## Lektion 329 (06.12.2026, r894-r898) - Der adaptive Vor-Eroeffnungs-Filter haelt auf der zweiten Datenquelle (CFD) und im Permutationstest
- CFD (HistData NAS100 2013-2026, alle Signale neu gebaut): ORB p 0,0007, Kern-A p 0,0006, beide Haelften besser; Nachbarn je 7/9; Permutation (Jahre gemischt) ORB p < 0,001, KA 0,002.
- FTMO: Gewicht 1,25/0,75 bringt ~+1.000 $/Monat bei weniger Kontoverlust; 1,5/0,5 mehr Geld, aber mehr Verlust.
  → **Lektion 329: Ein Filter zaehlt erst, wenn er auf einer unabhaengigen Datenquelle, mit Nachbarn UND gegen Zufalls-Mischung haelt. Gewicht moderat waehlen - die Tagesgrenze entscheidet.**

## Lektion 330 (06.12.2026, r899-r908) - Orderflow lang: geschaetztes Delta ist nur Preis; echtes Volumen als "Aufwand gegen Ergebnis" wirkt beim ORB
- BVC-Delta aus 1-Min-Kerzen trifft echtes Tick-Delta gut (Korr 0,82), zeigt aber an 82 % der Tage wie der Preis - Kopf-an-Kopf gegen den Preis 0/8.
- Echtes Volumen: |Koerper 09:30-09:35| / Volumen (relativ 20 Tage) - leichte Eroeffnung -> ORB +0,53 R statt +0,14 R, 14 von 17 Jahren, schlaegt reine Koerpergroesse (p 0,034).
- Gleiches Prinzip woanders: Kern-A/Kern-B/30-Min-Momentum alle in gleicher Richtung, aber nicht signifikant; QQQ/Aktien gleiche Richtung (2 J., zu wenig); am Level und bei BTC nichts.
- FTMO-Simulation: der schlechteste Tag des Plans liegt schon bei -4.745 $ (06.08.2024) - ein 1,5-Gewicht reisst die 5-%-Grenze und die Verlustquote springt von 11 auf 57 %.
  → **Lektion 330: Orderflow-Schaetzungen aus Kerzen immer gegen den reinen Preis pruefen. Echtes Volumen hilft als "wie leicht bewegt sich der Markt" - nicht als Richtung.
  Bei FTMO bestimmt der schlechteste Tag die Gewichtung, nicht die Durchschnittsrendite.**

## Lektion 331 (06.12.2026, r909-r927) - "Leichte Eroeffnung" ist der Kern - und braucht gar kein Volumen
- Gegenproben zum EFF-Fund: EFF wirkt vor allem bei kleinen ORB-Koerpern (r911); Koerper >= 0,1 ATR allein besteht auch (r912), EFF + Koerper schlaegt Koerper (p 0,013).
- Pfad-Effizienz der fuenf Minuten-Kerzen (reiner Preis) ist fast gleich gut wie EFF (0,127 vs 0,128, Unterschied p 0,24), besteht auf Futures UND CFD,
  Nachbarn 6/9 auf beiden -> EA-Standard, unabhaengig vom FTMO-Tick-Volumen. Gleiches Prinzip hilft Kern B nach 09:35 (Futures p 0,020, CFD p 0,006).
- Kern-A-Vor-Eroeffnungsfilter auch auf der EA-Fassung (Range-Stop) bestanden (r922). Selbstpruefung r915: kein Hebel-Effekt. Breiter Lauf r919 (80 Filter):
  weniger Treffer als Zufall -> die adaptive Methode erzeugt keine Scheinfunde.
- Nichts bei: COT, Funding, Gold-Kreuzmaerkte, Tick-Volumen Gold, Rueckkauf-Orderflow, V3, Krypto-EFF, Volumen-Schock-Bremse.
- FTMO: der schlechteste Plan-Tag (-4.950 $) besteht aus Nasdaq-Tagesverlust + offenen Nacht-Verlusten (Rueckkauf/Gold) -> jede Risiko-Erhoehung reisst die Grenze.
  → **Lektion 331: Wenn ein Orderflow-Merkmal wirkt, immer pruefen, ob ein reines Preis-Merkmal dasselbe misst - das ist im Live-Betrieb robuster.
  Ein Fund zaehlt erst mit zweiter Datenquelle (hier: CFD = der Markt, den man wirklich handelt).**

## Lektion 332 (07.12.2026, r928-r947) - Das Konto stirbt am Rueckgang, nicht am schlechten Tag; eine Bremse halbiert das Risiko fast kostenlos
- r944: In der FTMO-Simulation gehen ALLE verlorenen Konten ueber die 10-%-Gesamtgrenze, keines ueber die 5-%-Tagesgrenze (bei Grundrisiko).
- r945: Risiko aller Bots halbieren, solange das Konto >= 4 % unter dem Start liegt: Verlustquote 13 % -> 4 % (Pruefen 2024-26) bei nur 1 % weniger Auszahlung;
  glattes Plateau ueber Schwelle 2-5 % und Faktor 0,33-0,67. Gegenprobe r946: "Gas" (Risiko hoch im Gewinn) reisst die Tagesgrenze -> 60 % Verlust.
- Leichte Eroeffnung: wirkt nur an Aktienindex-Kassa-Eroeffnungen (US500, Nasdaq; HK50 nur ohne Kosten), nicht bei Gold/Devisen/Krypto, nicht zu anderen Uhrzeiten;
  US500-ORB ist ein zweiter Nasdaq-ORB (Korr 0,63) und erhoeht die Verlustquote.
  → **Lektion 332: Bei Prop-Konten zuerst messen, WORAN Konten scheitern. Gegen die Gesamtgrenze hilft eine Rueckgangs-Bremse, gegen die Tagesgrenze nur
  kleineres Risiko. Risiko nie im Gewinn erhoehen - der eine schlechte Tag kommt immer.**
- Nachtrag r948: In ECHTER Reihenfolge (rollende Starts) senkt die Bremse x0,5 ab -4 % die Verluste nicht (5 -> 5 von 48) und kostet 15 % Auszahlung;
  erst strengere Bremsen (ab -3 % oder x0,33) verhindern Verluste, kosten aber 15-21 %. Gemischte Monate unterschaetzen, wie lange Pechstraehnen dauern.
  → Zusatz zu Lektion 332: Risiko-Regeln immer auch in echter Reihenfolge pruefen - Monats-Bootstrap zerlegt Pechstraehnen und macht Bremsen zu billig.

## Lektion 333 (07.12.2026, r949-r964) - Echte Reihenfolge bestaetigt die Filter; Kosten zur Eroeffnung sind der groesste Hebel
- r949: Die EA-Filter halten in echter Reihenfolge (+27 % Auszahlung in 24 Monaten), anders als die Rueckgangs-Bremse (r948).
- r954: Jeder Bot traegt bei - BTC allein schwach, aber ohne BTC gehen in echter Reihenfolge 23 statt 5 von 48 Konten verloren (Diversifikation 2022).
- r961: In echter Reihenfolge waechst die Auszahlung mit dem FTMO-Scaling: Jahr 1 ~1.800, Jahr 4 ~16.000 $/Monat (Jahr 3-4 lagen in starken Jahren).
- r963/r964: ORB verliert je 2 Punkte Spread ~800 $/Monat im Plan und +6 Pp Verlustquote -> die Ausfuehrung zur Eroeffnung zaehlt mehr als jeder weitere Filter.
- Viele neue Ideen (Gap-Fill, Oel-ORB, Gao, glatter Schluss, Eroeffnungs-Merkmale, Vormittags-Regime) halten auf der zweiten Datenquelle nicht.
  → **Lektion 333: Jede Konto-Regel und jeden Filter auch in echter Reihenfolge pruefen. Bei einer Eroeffnungs-Strategie zuerst die Kosten zur Eroeffnung
  messen (Spread, Schlupf) - sie entscheiden ueber Gewinn oder Verlust des ganzen Kontos.**
