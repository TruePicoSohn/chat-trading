# Notizen – Trading-Bots, Konten, Forschung (Stand 04.12.2026)

Zusammenfassung aller Gespräche dieser Sitzung (inkl. der Teile vor der Kontext-Kürzung).
Details stehen im Lernprotokoll `backtest/journal/LERNPROTOKOLL.md` (Lektionen 274–317) und in den Skripten `backtest/nacht/r79x–r852`.

> **Arbeitsregeln des Nutzers (06.12.2026):** (1) Fragt der Nutzer nach Ergebnissen früherer Tests → aus den vorhandenen Logs/Notizen lesen, NICHT neu rechnen. (2) MQ5-Bots erst bauen, wenn der Nutzer ausdrücklich **„go“** sagt – vorher nur testen und mit ihm besprechen.

---

## 1. Konten und Ziele

| Konto | Plattform | Bots | Regeln |
|---|---|---|---|
| **Lucid 50K Flex** | ATAS (Rithmic), NorthTrader | Kern-Bot MNQ (KernBotIBS) + Gold-Bot MGC (GoldNachtAltNeu) | Verlustgrenze 2.000 $ unter höchstem Tagesschluss, Eval-Ziel 3.000 $, Eval-Konsistenz 40 %, **nichts über Nacht** |
| **FTMO 200K Swing** (neu, Investor) | MT5 | **neu: EIN Nasdaq-EA `FTMO_Nasdaq_Alles_EA` (Kern V2 + V3 + FVG-10m + 9 Rückkauf-Regeln, r822)** + Gold ALT+NEU, BTC US-Vormittag, USDJPY Monatsletzter | P1 +10 %, P2 +5 %, Tagesverlust 5 %, Gesamtverlust 10 % (statisch), Halten über Nacht/Wochenende erlaubt |
| FTMO 100K (alter Plan) | MT5 | wie oben ohne Swing-Teil | wie oben |
| Vantage | MT5 | Live-Fassungen | – |

**Ab jetzt immer zwei Tests:** einmal mit den Regeln von FTMO 200K Swing, einmal mit den Regeln von Lucid 50K Flex.

---

## 2. FTMO 200K Swing – Plan für den Investor

**Einsatz je Trade (200K = 100K-Plan × 2):**

| Bot | Einsatz | % |
|---|---|---|
| Nasdaq V2 (US100) | 2.500 $ bis Stop | 1,25 % |
| Gold ALT + NEU (XAUUSD) | je Teil 1.250 $ (beide = 2.500 $) | 0,625 % je Teil |
| BTC US-Vormittag | 1.250 $ bis Stop Teil 1, Teil 2 gleiche Lots ohne Stop | 0,625 % |
| USDJPY Monatsletzter | 6.000 $ bis Not-Stop 0,70 % | 3 % |
| 9 Rückkauf-Regeln (nur Swing, über Nacht) | 20.000 $ Nennwert je Regel (max. 180.000 $) | 10 % je Regel |

**Kennzahlen 2021-01 bis 2026-11 (Tagesbasis, r808c):**

| Bot | Handelstage/Jahr | PF | Treffer | $/Monat | max. Rückgang | schlechtester Tag |
|---|---|---|---|---|---|---|
| Nasdaq V2 | 171 | 1,34 | 48 % | +6.381 | 59.116 | −5.276 |
| Gold | 45 | 1,70 | 54 % | +1.594 | 19.941 | −2.603 |
| BTC | 64 | 1,36 | 50 % | +900 | 9.632 | −4.544 |
| USDJPY | 12 | 3,07 | 68 % | +514 | 5.486 | −4.748 |
| 9 Rückkauf-Regeln | 174 | 1,25 | 46 % | +941 | 19.447 | −7.984 |
| **Gesamt** | **239** | **1,50** | **52 %** | **+10.331** | **47.949** | **−7.984** |

- Jahre gesamt: 2021 +95k, 2022 +80k, 2023 +101k, 2024 +70k, 2025 +194k, 2026 (bis Nov.) +188k.
- Korrelation zwischen den Bots ≈ 0 → 79 % Monate im Plus.
- Achtung: größter Rückgang ohne Prop-Regeln (48k) > FTMO-Verlustgrenze (20k) → Konto geht zwischendurch verloren.

**FTMO-Ablauf (r808/r808b, 47 Starts, je 24 Monate):**

| | ohne Puffer | **10.000 $ Puffer stehen lassen (empfohlen)** |
|---|---|---|
| Phase 1 / Phase 2 / funded (Median) | 1,4 / 3,4 / 3,5 Mon. | gleich |
| 1. Auszahlung | 4,6 Mon. (~6.000 $) | 5,4 Mon. (~5.500 $) |
| netto 12 Monate (Median / schlechtester) | +47.800 / +10.100 $ | +41.600 / +1.900 $ |
| netto 24 Monate (Median / schlechtester) | +129.300 / +73.900 $ | +125.400 / +68.700 $ |
| Konto verloren in 24 Monaten | 1,8 × | **0,7 ×** |

Netto = nach Gebühren und 80 % Anteil, vor Aufteilung mit dem Investor.

**STAND 05.12.2026 spät (r828): FTMO zählt offene Verluste aus Vortagen gegen die Tagesgrenze → Rückkauf nur 5 %, Vor-FOMC aus.** `FTMO_Nasdaq_Alles_EA` = Kern 0,56 % + V3 7,9 $/Pkt je 100K + Rückkauf 5 % (max. 0,3 Lot). Je 100K/24 M: Median +33.100 $, 0× verloren. Frühere Zahlen (+41.200/+42.200/+53.700/+58.000) überholt.

**STAND 05.12.2026 abends (r824): FVG ist ein Rechenfehler → AUS.** Zu benutzen: `mt5/FTMO_Nasdaq_Alles_EA.mq5` = Kern 0,56 % + V3 7,9 $/Pkt je 100K + Rückkauf 15 %. MT5-Test Vantage 2026 bestätigt Kern/V3/Rückkauf (Korr. 0,91–0,96); FVG −25.800 EUR. Neue Erwartung je 100K/24 M: nur Nasdaq-EA +41.200 $ (verloren 0,09×), mit Gold/BTC/USDJPY (Rückkauf 10 %) +53.700 $ (0,06×). Tabellen unten mit FVG sind überholt. R823-EA veraltet.

**ACHTUNG (05.12.2026): FTMO Swing gibt es nur bis 100K.** Beide Nasdaq-EAs stehen jetzt auf `InpStartKapital = 100000`
(alle Größen in % → Ergebnisse unten genau halbieren, Verlustquote gleich). Gold-/BTC-/USDJPY-EAs ebenfalls auf 100000 stellen.
Zwei 100K-Swing-Konten mit denselben EAs = die 200K-Zahlen (laufen aber gleich, gewinnen/verlieren zusammen).

**NEU r822 – Nasdaq alles in EINEM EA (`mt5/FTMO_Nasdaq_Alles_EA.mq5`, Paket `MT5_FTMO_Nasdaq_Alles.zip`):**
Kern V2 0,56 % je Trade + V3 Rauschband + FVG-10m-Ziel-MSNR-4h (je 7,9 $/Pkt je 100K) + 9 Rückkauf-Regeln (10 %) + Konto-Schutz 4,5 %/Tag.
Ersetzt `FTMO_Index_Plan_R9_EA`. Nasdaq-Intraday-Teil ×0,45 = gleiche Schwankung wie V2 allein.

| 24 Monate, Puffer 10.000 $ | Median netto | schlechtester Start | Konto verloren | ohne Verlust |
|---|---|---|---|---|
| alter Plan (alle Bots + 9 Regeln) | +125.400 $ | +68.700 $ | 0,72 × | 43 % |
| **neu: Nasdaq-EA + Gold/BTC/USDJPY** | **+131.900 $** | **+98.100 $** | **0,06 ×** | **94 %** |
| nur Nasdaq-EA | +103.200 $ | +62.800 $ | 0,09 × | 91 % |

**EA-Einstellungen für 200K (wichtig!):**
- `FTMO_Index_Plan_R9_EA`: `InpStartKapital = 200000`, `InpR9_Basis = 0` (= Kontostand) oder 200000, `InpR9_MaxLots = 1.2`. EA neu auf den Chart ziehen (MT5 behält alte Werte).
- `FTMO_Gold_Plan_EA`: `InpStartKapital = 200000`.
- Danach im Strategietester prüfen: Lot-Zeile im Journal ≈ 0,8–0,95 Lots US100 je Rückkauf-Regel.
- Offen bei FTMO zu klären: Swing-Hebel (Rückkauf braucht bis 90 % Nennwert), Teilauszahlung mit Rest im Konto.

---

## 3. Lucid 50K Flex – ATAS-Bots (Paket v5)

Datei: `ATAS_Lucid50K_Paket_v5.zip` (KernBotIBS + GoldNachtAltNeu, DLL + Quellcode + LIESMICH). Quellcode in `atas/`.

**KernBotIBS (MNQ):** Kern-Bot V2 (A Eröffnungsimpuls, B Vortages-Ausbruch, 3 MNQ, Ausstieg 15:55) + IBS-Folgetag (1 MNQ, Not-Stop 1,5 %).
**GoldNachtAltNeu (MGC):** Gold-Nacht ALT+NEU, Ausstieg 16:25, kein Halten über Nacht.

Eingebaute Schutzfunktionen:
- Tagessperre Kern (100 Pkt je Kontrakt = 600 $ bei 3 MNQ).
- Konsistenz-Deckel 1.150 $ (MNQ + Gold zusammen, Lucid-Eval 40 % von 3.000 $; funded 0 = aus).
- **Neu: Not-Aus gemeinsam −1.500 $** (MNQ + Gold zusammen inkl. offen) → beide schließen, Tag gesperrt.
- Tagesdatei wird auch bei Deckel 0 geschrieben.
- Abgleich Konto/Position, Schutz gegen Doppel-Schließen, kein Neu-Scharfmachen nach Hand-Löschung, Feiertage bis Ende 2027.
- **Neu: Trades im Chart** (Einstieg grau gestrichelt, SL rot, TP grün, Ergebnis in $).
- **Neu: Schalter H1 „B-Abstand“** (Standard aus, Test: 0,25) – B nur, wenn das Vortages-Level ≥ 0,25 ATR vom Vortagesschluss entfernt ist.

Hinweise:
- Beide Bots auf **demselben Konto** laufen lassen (gemeinsame Datei `Documents\ATAS\Tagesgewinn_<Bot>_<Konto>.txt`).
- ATAS-Standard-SL/TP-Vorlage auf „None“ stellen.
- Gold bei ~4.600 $/oz: 2 MGC ohne festes Risiko = bis ~1.800 $ Tagesrisiko → für Lucid „Größe aus festem Risiko je Teil“ = an, 250 $ je Teil.
- Feiertagsliste endet 2027 → rechtzeitig verlängern.

**Lucid-Eval Monte Carlo (r806, 3 MNQ, mit Tagesdeckel):** V2 live bestanden 45 % (Median 24 Tage), V2 + H1 55 % (30 Tage). Mit 3 MNQ ist die 2.000-$-Grenze eng.

---

## 4. Forschung dieser Sitzung (alles vorab festgelegt, Lernen/Prüfen getrennt, Zufallskontrollen, BH-Korrektur)

| Runde | Was | Ergebnis |
|---|---|---|
| r803 | 27 ICT-Bausteine auf Kern-Bot V2 | 0 bestanden; nur F07 (Level nachts schon berührt → B weg) leicht besser, nicht signifikant |
| r804 | Kontext-Analyse: 5 Hypothesen | **H1** (B nur bei Level ≥ 0,25 ATR vom Vortagesschluss): Sharpe 1,39 → 1,71, +944 → +1.066 $/M, Rückgang 12,4k → 9,1k; p 0,021, BH 0,105 (knapp nicht bestanden); Plateau 0,10–0,60 in beiden Zeiträumen besser |
| r805 | H1 auf 8 fremden Indizes | nicht bestätigt (Nasdaq-Eigenheit) → H1 = Beobachten, Demo-Test |
| r806 | Monte Carlo V2 vs. V2+H1 | H1: Jahresgewinn +12,8k statt +11,1k, Verlustjahr 3 % statt 8 % |
| r807 | 2.112 Intraday-Varianten MNQ, Ziel ≥ 3 Trades/Tag | 0 bestanden; ≥ 3/Tag bester PF 1,05 |
| r808 | FTMO 200K Swing Plan + Puffer-Regel + alle Zahlen | siehe Abschnitt 2 |
| r809 | 118 Tagesregeln auf 31 FTMO-CFD-Märkten | 0 von 2.507 streng; Rückkauf-Familie wirkt aber auf S&P/Nikkei/ASX (S&P meist gleiche Tage wie Nasdaq) |
| r810 | 4.224 Intraday-Varianten auf 8 CFD-Märkten, ≥ 2 Trades/Tag | 0 mit PF ≥ 1,2 in beiden Zeiträumen |
| r811 | ICT optimiert (2.112 Varianten je Markt, Walk-Forward), MNQ + US100-CFD | nicht bestanden: MNQ PF 1,02 (p 0,36), US100 PF 0,96 |
| r812 | Kern-Bot + Gold-Bot an NFP-Tagen ausschalten? | nein – Vorzeichen dreht zwischen den Zeiträumen |
| r813/r814 | „jeden Tag ein Trade“ CFD: Rotation, Paare, Devisen-Umkehr mit Tranchen (frische Daten 2003-12) | 0 von 76 – Vorteil < Kosten |
| r815 | Reel QuantORB: ORB + Momentum-Filter (Rauschband, Trend, Lücke, Volumen…) | Filter wirken (signifikant), aber ORB+Filter nur PF ~1,0/1,2 → 0 bestanden; Kern-Bot besser |
| r816 | MNQ Hochfrequenz: 3.600 Varianten auf 10/30/60 s (Indikatoren + Auftragsfluss), Ausstiege auf 5-s-Kerzen | brutto PF ≈ 1,00, netto bester 0,77 → 0 bestanden |
| r818 | Kern-Bot + Stärke-Bestätigungen (H1, F07, Rauschband, Lücke, Trend) | B mit H1+F07: Sharpe 1,39→1,64, Rückgang halbiert, Lucid 46→55 %; nicht streng bestanden → Vorwärtstest als Schalter |
| r819 | Nasdaq-Verbund Kern-Bot + V3 Rauschband + MSNR + FVG-10m (je 1 MNQ) | **3,5 Trades/Tag** (77 % der Tage ≥ 3), Sharpe 0,93/1,81 statt 0,36/1,39, Lucid 47→55 % – Ziel erreicht; ATAS-Bots für V3/MSNR/FVG fehlen noch |
| r820 | Breakeven-Stop + Lot-Größen (Lucid) | Breakeven hilft nicht; Kern-Bot besser mit 2 statt 3 MNQ (55 vs. 46 % bestanden); Verbund 1 MNQ je Baustein (62 %) |
| r821 | Verbund erweitern (291 Kandidaten) + Tick-Bestätigung | Erweiterung schlechter (1,81→1,63); Ticks bestätigen Kern, V3, FVG (Minute = Tick), MSNR verliert 2025-26 → weglassen |
| r822 | Verbund (V3+FVG) + 9 Rückkauf-Regeln im FTMO 200K Swing | volle Größe: Konto 8× verloren; Nasdaq-Teil ×0,45: verloren 0,72× → 0,06×, Median 24 M +131.900 $ → **ein EA `FTMO_Nasdaq_Alles_EA`** |
| r823 | Lot-Gitter 624 Kombinationen (Kern/V3/FVG/Rückkauf) | aktuell Median +131.800 / verloren 0,06×; Regel-Wahl Kern 0,5 V3 1,5 FVG 1 R9 1,5: +144.100 / 0,02×, aber 6 statt 1 Tage < −8.000 $ → nicht eindeutig besser; MT5-Test 200K→16K = Netting-Fehler (Python +7.461 $) → EA verweigert Netting, Gesamt-Schutz −9 % |
| r824 | MT5-Test Vantage 2026 je Teil gegen Python | Kern/V3/Rückkauf stimmen (0,91–0,96); FVG −25.800: ict_lib.sim nahm bei überlappenden Limit-Aufträgen den älteren (Zukunftsblick) – kausal PF 0,92 → **FVG raus**; EA-Fehler (Kerze beim 1. Tick) behoben |
| r825 | Swing-Bausteine (Monatswechsel, Vor-Feiertag, Vor-FOMC, Über-Nacht) + V3-Vol-Steuerung, dann FTMO-100K-Gitter | nur Vor-FOMC besteht (2010-18 aber ohne Effekt); als Teil 5 in den EA (30 %): Median +41.200 → +42.200 $/100K; Rest nicht bestanden |
| r826 | Rückkauf-9er-Korb auf Nikkei, ASX, DAX, CAC, FTSE, HSI, S&P | nur S&P besteht (Korr. 0,81 zum Nasdaq-Korb); andere im Prüfen 2020-26 weg (Nikkei Sharpe 0,85→0,23); FTMO +1.000 $ = Rauschen → nicht umgesetzt |
| r827/r828 | 2. MT5-Test (R823-Fassung) + FTMO-Regel mit offenen Verlusten | Kern/V3 stimmen; Konto-Schutz schloss 73 Rückkauf-Positionen (−35.116 €); mit richtiger Regel: Rückkauf 15 % = 4,7× verloren → **Rückkauf 5 %, FOMC aus: +33.100 $/100K, 0×** |
| r829 | Mitternachts-Neustart der Rückkauf-Positionen + Stress V3 ×0,65 | Neustart bringt nichts (+32.956 vs +33.139 $) → nicht eingebaut; realistisch je 100K/24 M +27.000 bis +33.000 $; V3-Lücke = CFD-Spread (~2 Pkt/Trade) + vom Schutz gesperrte Tage |
| r830 | Gesamtplan FTMO 100K (Nasdaq-EA + Gold + BTC + USDJPY) mit echter Tagesgrenze | Median +45.900 $ (V3 mit CFD-Kosten +42.000 $), 0×; Paket `mt5/MT5_FTMO_100K_Alle_Maerkte.zip` |
| r831 | 2 Instagram-Gold-Bots (Stop-and-Reverse-Trailer EK99, Stop-Gitter Steev GTS) auf HistData-Ticks 2009-26 | alle 14 Fassungen nach Kosten im Minus (bestes Gitter PF 0,99 bei 0,20 $) → nicht nutzbar |
| r832 | Instagram-Gold-Bots optimiert (45 Varianten: Zeitfenster, ATR-Abstände, Trendrichtung) | keine besteht das Lernen (PF > 1,1); bestes PF 1,05/1,04 = praktisch null → aufgegeben |
| r833 | Fixing-Flüsse: Tokio-Fix Monatsletzter auf Yen-Kreuzen, London-Fix Melvin/Prins | EURJPY/CADJPY/CHFJPY bestanden, aber Korrelation 0,77–0,82 mit USDJPY-Bot, Korb nicht besser (0,28 vs 0,31) → nicht zusätzlich eingebaut; London-Fix durchgefallen |
| r834 | Größe der Yen-Kreuze im FTMO-100K-Plan | je Paar 0,5 %: Median +47.800 $ (statt +45.000), verlorene Konten gleich; 1,0 % verdoppelt sie → EA `mt5/Yen_Kreuze_Tokio_Fixing_EA.mq5` (EURJPY/CHFJPY/CADJPY in einem EA, Magic 20261234) |
| r835 | 4 MT5-Tests des Nutzers (Vantage 2021–11/2026: Nasdaq-EA, Gold, BTC, USDJPY) gemeinsam, je 100K normiert + FTMO-Simulation | PF gesamt 1,43, +3.716 $/Monat (Python +3.880 mit CFD-Kosten), 79 % Monate im Plus, Rückgang 11.463; FTMO: 1. Auszahlung Median 196 Tage (Puffer 2.500), netto 24 M Median +45.800 $, verloren 0,02× → Puffer 2.500 empfohlen |
| r836 | MT5-Tests auf FTMO-Kosten umgerechnet (Vantage-Spreads aus den Füllungen gemessen) + 1 Konto ab 01/2021, Puffer 10.000 $ | PF 1,43 → 1,39, +3.439 $/Monat; 58 Auszahlungen, 171.800 $ ausgezahlt, 0 Konten verloren, 1. Auszahlung 04.10.2021; FTMO-Kosten ×1,5: 53 / 154.400 $ |
| r837 | Gold ≥ 0,7 Trades/Tag (Asien-Drift long, NY-Vormittag short, Filter) mit echtem Spread 0,30 $ | 0 von 5 bestanden; bestes H1 Asien long 0,97/Tag PF 1,10/1,04 → keine tägliche Gold-Regel mit gutem PF |
| r838 | Prognose 4 Jahre FTMO 100K (Monats-Bootstrap, FTMO-Kosten, Puffer 10.000 $) | stark wie 2025–26: ohne Scaling 55 Auszahlungen / 179.800 $, mit Scaling 65 / 424.800 $ (Konto → 325K); normal wie 2021–26: 110.400 $ bzw. 217.200 $, 6–10 % Pfade mit Kontoverlust |
| r839 | Stop-and-Reverse-Trailer 1-Min auf Nasdaq (NQ 2010–2026, 4 ATR-Abstände) | 0 von 4 bestanden (netto PF ≤ 1,00 im Prüfzeitraum, Lernen 0,01–0,63) → kein EA |
| r840/r840b | Gold NY ORB Trail (EA von 09/2026) auf Ticks 2009–26, normal und umgedreht | normal PF 0,49–0,87, umgedreht 0,58–0,89, ohne Spread beide ~1,0, 0/18 Jahre im Plus → Ausbruch sagt nichts voraus |
| r841 | „Feierabend“ (NY-ORB 09:30–09:45 + Trailing 1,5/1,0) optimieren | MT5: 15.300 Trades, 83 % Treffer, PF 0,66, Spread = ganzer Verlust; 1 Trade/Tag mit breiten Ausstiegen PF 0,74–0,78 / 1,01–1,11 → 0 von 4; beste Form = Kern-Bot A |
| r842–r843 | **5-Min-ORB nach Zarattini/Aziz mit Stop 0,1 ATR, Ziel 10R** (NQ 2010–26, 30 Varianten vorab) | PF 1,51/1,55, alle 17 Jahre plus, 135/135 Nachbarn PF > 1, Ticks 2024–26 PF 1,53; FTMO + 0,25 %: +1.300 $/Mon, 24 M Median +58K statt +40K → EA `mt5/Feierabend_ORB5_EA.mq5` |
| r844–r845 | ORB 5 Min auf 8 Indizes (Außertest) + Momentum-Burst im FTMO-Plan | nur Nasdaq (2. Datenquelle PF 1,63/1,51) besteht, andere nicht; Burst erhöht Kontoverluste (0,21 → 0,72×) → nicht eingebaut; ORB als Teil 6 im Nasdaq-Alles-EA (0,25 %) |
| r846–r848 | Weitere Bots: ORB-Struktur an 10 anderen Eröffnungen, USDJPY-Gotobi, Nasdaq Nacht-Long, Gold Sitzungs-Momentum | 0 von 10 / Gotobi PF 1,58/1,51 (Option, nicht eingebaut) / 0 von 7 (Gold G4 PF 1,42/1,73 nur 7 Trades/Jahr, p 0,03) |
| r849–r851 | Intensive Runde Gold/Nasdaq: enger Stop auf Kern A/B/Gold-Signal, ORB-Ausstiege, ORB-Zusatzsignale, Gold-Swing | nichts schlägt die bestehenden Regeln im Prüfzeitraum (PF UND Summe); ORB-Kante nur erste 5-Min-Kerze; Gold-Swing nur Bullenmarkt 2018–26 |
| r852 | Wirtschaftskalender (08:30-Nachrichtentage aus Daten, FOMC) für Gold + Nasdaq | 0 von 7 Regeln; ORB an Nachrichtentagen weiter handeln (Filter kosten 100–140 R) |
| r853 | MT5-Test Nasdaq-Alles-EA MIT ORB (Vantage 2026) | +69.862 EUR, PF 1,46; ORB PF 1,64 (+22.909), 129/135 Tage = Python, Korr. 0,95 → bestätigt; Feiertags-Sperre für ORB ergänzt; Gold-Trendfolger als Teil TREND in FTMO_Gold_Plan_EA (Nutzerwunsch, Test nicht bestanden, 0,5 %) |
| r854 | ORB 5 Min umgedreht (Nutzerfrage, beschreibend) | Original 19 % Treffer PF 1,56 (+905 R); Gegenrichtung gleicher Stop/Ziel 11 % PF 0,75 (−439 R); Spiegelbild (Ziel 1R/Stop 10R) 81 % Treffer PF 0,57 (−1.099 R) → nicht umdrehen |
| r855 | BTC-Bot mit FTMO-Kosten verbessern + Kapitulations-Kauf | Teil-1-Longs bis 20:00: Prüfen PF 1,22 → 1,32, Summe +16,4 → +25,8 R → im FTMO_BTC_Plan_EA eingebaut; enger Stop, k 1,5, Teil-2-Stop, Kapitulations-Kauf (PF 1,28/1,05) nicht |
| r856 | BTC weiter (FTMO-Kosten): Wochenende, Tages-Trend, Nasdaq-ORB→BTC | nur Tages-Trend long (Schluss > SMA50) stark: PF 4,93/3,40, Zufall-Rang-p 0,009, aber vorab-t-Test p 0,059 → Kandidat, als Teil TREND im BTC-EA (Standard AUS) |
| r857 | MT5-Test Gold-EA mit TREND (Vantage 2026) | +34.243 EUR, PF 5,98; Gold-Nacht 41/41 Python-Tage gleich (+2 nach Datenende) → bestätigt; TREND hat nicht gehandelt (vermutlich zu wenig Tageskerzen-Historie im Tester), Python hätte 2026 2 Verlierer (−3,8 %/−4,3 %, ~−1.000 EUR) gemacht → Hinweis im Journal ergänzt |
| r858 | Tage bis zur 1. FTMO-Auszahlung mit allen aktuellen Bots | alter Plan 246 T (5K Puffer) / 287 T (10K); + ORB 176 / 226 T; + ORB + BTC-Verbesserungen 161 / 204 T (verloren 0,43x / 0,09x) → 10K Puffer empfohlen |
| r859–r860 | Tages-Trend Nasdaq/ETH; ORB mit >= 3 Trades/Woche | Nasdaq-Trend = Beta (Rang-p 0,65–0,78); ETH-Trend bestanden (Rang-p 0,049) aber 10/Jahr; **ORB Mindest-Körper 0,05: 3,6/Woche, FTMO Median +62,7K, verloren 0,11x → übernommen** |
| r861 | Nur Gold-EA auf FTMO 100K (MT5-Test, FTMO-Kosten) | 1x: +762 $/Mon, Phase 1 Median 448 T, in 79 % der Starts keine Auszahlung binnen 24 M; 2x/3x schneller, aber 0,66x/2,6x Konten verloren → Gold allein ungeeignet, nur im Verbund |
| r862 | Sitzungs-Übergabe über alle Sitzungswechsel (Asien/London/NY/Abend) auf NQ/Gold/BTC, ≥ 3 Trades/Woche | 0 von 80; bestes Gold US-Tag→Abend dagegen PF 1,38/1,05 (0,45/Tag) |
| r863 | Seltene große Asien/London/Wochenend-Signale NQ/Gold/BTC (ohne 3/Woche) | 0 von 36; bestes Gold London-Extrem→US PF 1,74/1,59 (p 0,005, BH verlangt 0,0028), aber 48 % Gold-EA-Tage → gleicher Effekt |
| r864 | MT5-Test BTC-Plan-EA 2026 (Vantage, Teil1+Long20+Teil2+TREND) gegen Python | +5.129 EUR, PF 1,22; Teil1 66/66, Teil2 32/32, TREND 10/10 gleich (Korr. 1,00) → bestätigt; 2026 schwaches Teil1-Jahr (Python +0,4 R); Long20 zahlt Nacht-Swap (in r855 vergessen): Vorteil nach Swap ~+5,5 statt +9,4 R → bleibt an |
| r865/r865b | Kontogröße für 10.000 $/Monat (EIN Konto) | ÜBERHOLT durch r868 (BTC-TREND war am Ausstiegstag verbucht → zu optimistisch) |
| r866 | Indikator-/HTF-Filter (SMA, RSI, MACD, ADX, Choppiness, Woche, 1h/4h-EMA) für ORB, Gold-Nacht, BTC T1/T2 | 0 von 61 (BH 0); Gewichtung ändert Sharpe kaum (ORB 0,116→0,117) |
| r867 | 8 HTF-Richtung + Indikator-Auslöser-Regeln (RSI2, EMA-Rücksetzer, Donchian 4h, MACD, Supertrend, Bollinger, Innenstab, Vortageshoch) auf 39 FTMO-Märkten | 0 von 312; nur 4h-Trendfolge auf Gold/BTC/ETH leicht positiv (bekannter Trend-Effekt) |
| r868/r868b | **KORREKTUR BTC-TREND** nach Marktwert: Lots fix beim Einstieg → Position wächst auf > 40 % des Kontos, schlimmster Plan-Tag −6.045 $/100K (Di 23.02.2021) → KORREKTUR r868c: Wochenenden waren auf Montag gelegt; als eigene Tage 60 % statt 90 % Kontoverlust (2021–26), ohne TREND 10 %, TREND 10 % 14 %. r858-Tage bis Auszahlung und r865 zu optimistisch | **TREND aus (InpTR_An=false) oder max. 10 %**. Ohne TREND: 100K ~3.800 $/Mon (normal) / 5.300 (stark); 200K ~7.500 / 10.600 $/Mon (ABER: FTMO Swing gibt es laut Nutzer nicht mehr als 200K → nur 100K; 10K/Monat nur über Scaling: ab Monat ~20 normal / ~13 stark); Verlust 12 % in 4 J.; Risiko ×1,15 nicht tragbar |
| r869 A | Indikator-Paare (190 je Bot) + Konsens als Filter/Gewicht für ORB/Gold/BTC | 0 von 580; auffällig (nicht signifikant): BTC-T1 mit Trend-Konsens, Gold-Nacht gegen Trend |
| r869 B | Bots zusammen (ORB/Gold/BTC/NQ-Bewegung am selben Tag gleich/entgegen) | 0 von 12 |
| r869 C | Risiko nach Kontostand (Challenge x1,5/x2, Bremse unter Startwert, Boost) | Lern-Wahl C3 (Bremse) im Prüfen 92 % Kontoverlust → nicht bestanden; Challenge x1,5: 1. Auszahlung ~1 Monat früher, aber mehr Neukäufe |
| r870 | ORB weiterdenken: Stop-and-Reverse, Wiedereinstieg, Gewinner über Nacht | 0 von 4 (PF Prüfen 0,91/0,92/0,88/1,01) → Basis-ORB bleibt |
| r871 | 16 neue Indikatoren (Kaufman-ER, Hurst, TTM-Squeeze, Aroon, Vortex, Fisher, KAMA, Connors-RSI, Ulcer, Z-Score, Regression, 55-Kanal, Vola-Perzentil, Konsens) als Hilfe | 0 von 49; Gold-Trendfilter kippen 2018 (vorher besser, danach schlechter); ORB bei ER<0,15 PF 1,77 im Prüfen (nicht signifikant) |
| r872 | Devisen-Querschnitt (stärkste vs schwächste Währung, 1/4/13 Wochen, Momentum/Umkehr) + Zeitreihen-Momentum je Paar (24 FTMO-Paare) | 0 von 8; FX-Momentum 2013–26 negativ; 4-Wochen-Umkehr Sharpe 0,21/0,60 (nicht signifikant) |
| r873 | Monatsende-Absicherungsflüsse zum London-Fixing (Melvin & Prins) | 0 von 7 (seit Fixing-Reform weg) |
| r874 | 5-Min-Eröffnungsstruktur auf Devisen (London 08:00, NY 08:30, Tokio 09:00) | 0 von 7 (PF 0,60–1,02) → ORB-Kante nur Nasdaq |
| r875 | Puffer 2,5/5/7,5/10 % (EIN 100K, korrigierter Plan) | 1. Auszahlung ~Monat 6 bei allen; 4 J. ~7.000–7.100 $/Mon (normal) / 11.400–11.700 (stark); Verlust 11 % (10 %) bis 43 % (2,5 %) → 10 % bleibt |
| r876 | VIX + Laufzeitstruktur als Hilfe (Daten CBOE → btc/cboe/) | 0 von 22; Gold-Nacht bei VIX > 30 besser in beiden Zeiträumen (nicht signifikant) |
| r877 | COT-Positionierung (CFTC) als Hilfe | 0 von 13; Gold-Nacht GEGEN die Spekulanten besser (+0,80/+1,56 R vs +0,05/+0,47), MIT ihnen schlechter → Beobachtungsliste |
| r878/r878b | **13.279 neue Varianten**: 32 Indikator-Regeln × H1/H4/D1 × mit/ohne HTF-Trend × 40 FTMO-Märkte + 61 Kerzenmuster, kurze und lange Haltedauer | 0 bestanden (BH q 0,05: 0); p < 0,01 im Lernen nur 11 statt ~133 Zufall (Kosten drücken alles ins Minus); Prüfen PF > 1 nur 22 %; 34 mit PF > 1,2 in beiden Zeiträumen (Zufall ~14) = Marktcharakter (Trend bei Gold/BTC/ETH/USDJPY, Seitwärts bei EURGBP/AUDCAD), schon in den Bots |
| Fehlerprüfung 06.12. | (1) HistData-Zeitstempel geprüft: richtig (US-Daten 12:30/13:30 UTC Sommer/Winter, DAX 09:00 Ortszeit). (2) r868 Wochenend-Fehler → r868c. (3) r878-Satz „schlechter als Zufall“ falsch formuliert: die ~133 erwarteten Treffer gelten ohne Kosten; fair ist „nicht besser als zufällige Einstiege mit gleichen Kosten“ | Schluss „TREND aus oder max. 10 %“ bleibt |
| r879 A | ORB 5 Min auf 11 US-Mega-Caps „im Spiel“ (relatives Volumen, Massive 12/2024–11/2026) | 0 von 4 (PF 0,72–1,04 bei 0,03 % Kosten; bei 0,15 % ~0,6) → Zarattini-Effekt fehlt bei Mega-Caps |
| r879 B | ORB + Orderflow-Delta der ORB-Kerze (MNQ-Ticks) | nicht auswertbar: Delta zeigt an 96 % der Tage in Kerzenrichtung (keine Zusatzinformation); hohes Volumen widersprüchlich |
| r880 | ORB-Struktur zu den EIA-Öldaten (Mi 10:30) auf Brent/WTI | 0 von 4 (PF 0,53–1,14); EIA-Tage nicht besser als Kontrolltage |
| r881 | BTC-Orderflow (Binance-Taker 2019–26) im Signalfenster 08:30–11:00 als Hilfe für BTC T1/T2 | Beobachtung 2019–22 klar (getragene Bewegung +27 bp vs −1,5 bp), aber an Signaltagen ist der Fluss schon zu 87 % in Richtung → im Prüfen 2023–26 nicht bestätigt |
| r882 | MNQ-Tages-Orderflow (Nacht-Delta, Großaufträge, Kyle-Lambda, Volumen) für ORB/Kern | Nacht-Fluss in ORB-Richtung: J1 +0,88/−0,01 R, J2 (ungesehen) +0,67/+0,04 R, p 0,085 → knapp nicht bestanden; alle Nachbar-Fenster gleiche Richtung, am stärksten 09:00–09:30 (gepoolt t 3,4, nachträglich gewählt) |
| r883 | Preis-Version 09:00–09:30 in ORB-Richtung auf 14 unberührten Jahren NQ 2010–2024 | NICHT bestanden: 2010–17 umgekehrt (+0,09 vs +0,53 R), 2018–24 mit besser; seit 2021 jedes Jahr „mit“ besser → neues Regime, nur vorwärts beobachten |
| r884 | Orderflow-Ereignisse (Initiative, Absorption, CVD-Divergenz, FVG mit Fluss, Großaufträge) × Rahmen (60-Min-EMA, VWAP, Tagestrend, Nacht-Fluss) × 1/5/15 Min, MNQ-Ticks | 0 von 58 (nach Fehlerkorrektur); 1. Lauf zeigte FVG PF ~2 = FEHLER (Limit-Füllung zählte Kerzen-Extrem VOR der Füllung) → korrigiert PF 0,86–1,18; Median-PF 1 Min 0,74/0,78, 15 Min 0,97/1,09 |
| r885 | BTC/ETH-Orderflow 7 J. (Wale, Trade-Schübe, Sitzungs-Übergabe, Fluss-Trend, ETH→BTC, Wochenende) + BTC-Fluss als ORB-Hilfe | 0/13 Strategien, 0/3 Hilfen; BTC-Fluss 09:00–09:30 in ORB-Richtung erst ab 2023 wirksam |
| r886 | Nasdaq-Tagesstruktur aus Orderflow (erste 30 Min, letzte Stunde, Großaufträge/Tag, 60-Min-Delta, Lücke) | 0/5 |
| r887 | Stärke des Eröffnungs-Orderflows (|Delta|/Vol, Preiseinfluss, Großaufträge) für ORB/Kern-A | 0/6; Großaufträge in ORB-Richtung beide Jahre besser (p 0,11) |
| r888 | BTC: institutionelle Teilnahme (Ø Tradegröße), ETH-Bestätigung, Preiseinfluss, Fluss-Stärke | 0/8 |
| r889 | Orderflow als AUSSTIEG (starke Gegen-Kerze) für ORB/Kern-A | 0/4 (ändert 4–10 % der Trades, ±0) |
| r890 | Krypto-Fluss 09:30–09:35 als ORB-Bestätigung (7 J.) | 0/4; 6 von 8 Jahren besser, 2023–26 stark |
| r891/r891b | **adaptiver** Bestätigungs-Filter ORB (Gewicht 1,5/0,5 nur wenn in letzten 250 Trades wirksam) | NQ 09:00–09:30: gesamt +150 R, p 0,007, aber bis 2017 leicht schlechter → knapp nicht; alle 9 Nachbarn positiv |
| r892/r892b | adaptiver Filter BTC T1 (Trend-Konsens) / Gold-Nacht (gegen Trend, VIX, COT) | B1 bestanden (p 0,007), aber nur Schwelle 8 (Spitze, 14/27) → nicht robust; G1 nur SMA50 → nicht einbauen |
| **r893/r893b** | **Kern-A + adaptiver Vor-Eröffnungs-Filter (NQ 09:00–09:30 in Signalrichtung), 2012–2026** | **BESTANDEN**: Sharpe 0,082→0,094, beide Hälften besser, p 0,014, +500→+635 R; Nachbarn 7/9 (09:00/09:15-Fenster alle p < 0,02) → Kandidat für den Nasdaq-EA (nur nach „go“) |
| r894 | Kern-B + adaptiver Vor-Eröffnungs-Filter (Futures) | beide Hälften besser, p 0,031 → BH knapp verfehlt |
| **r895** | ORB/Kern-A/Kern-B auf NAS100-CFD (HistData 2013–2026) neu gebaut + adaptiver Filter aus CFD-Kursen | **ORB BESTANDEN** (0,109→0,121, p 0,0007), **KA BESTANDEN** (0,079→0,105, p 0,0006); KB nicht |
| r896/r896b | FTMO-Wirkung adaptiver Filter (1 Konto 100K, ohne TREND) | 1,25/0,75: 8.147 $/Mon (normal) bei 11 % statt 13 % Verlust; 1,5/0,5: 8.974 $ aber 16 % |
| r897 | Permutationstest (Bestätigung jahresweise gemischt, 1.000×) | ORB p 0,003 (Fut) / <0,001 (CFD), KA 0,016 / 0,002, KB 0,15 |
| r898 | CFD-Nachbarn (Fenster 08:30/09:00/09:15 × N 150/250/500) | ORB 7/9, KA 7/9 beide Hälften besser; Filter aktiv seit 2017 |
| r899 | Orderflow lang: BVC-Delta aus 1-Min-Kerzen (NQ 2010–26), echter Binance-Taker-Fluss (BTC-Bots) | BVC trifft echtes MNQ-Delta (Korr 0,82, Vorzeichen 85 %); KA × BVC-Nacht formal bestanden; BTC-Fluss = Signalrichtung (redundant) |
| r900 | BVC-Delta gegen reinen Preis Kopf-an-Kopf | **0/8 – geschätztes Delta bringt nichts über den Preis hinaus** (an Divergenz-Tagen gewinnt eher der Preis) |
| **r901** | echtes Volumen (relatives Volumen, Aufwand/Ergebnis) als adaptiver Filter ORB/KA | **ORB × EFF BESTANDEN** (|Körper 09:30–09:35| / Volumen, relativ 20 Tage > 1): Sharpe 0,118→0,128, beide Hälften, p < 0,0001; b +0,53 R vs nicht +0,14 R |
| **r902** | Zerlegung EFF: Volumen oder nur Körpergröße? | **EFF schlägt reine Körpergröße** (p 0,034, beide Hälften) → Volumen trägt bei (Wyckoff „Aufwand gegen Ergebnis“); Nachbarn 5/9; 14 von 17 Jahren b > nicht-b; Kombination mit A1 bringt nichts |
| r903 | FTMO-Wirkung EFF + Tick-Volumen-Tauglichkeit | ORB EFF 1,25/0,5 + KA A1 1,25/0,75: **8.172 $/Mon (normal) bei 9 % Verlust, 12.112 $ (stark) bei 2 %**; 1,5/0,5 reißt Tagesgrenze am 06.08.2024 (−5.014 $) → nie über 1,25; Tradezahl/Preiswechsel stufen EFF zu 98/95 % gleich ein wie Volumen (MT5-tick_volume tauglich, FTMO-Feed selbst ungeprüft) |
| r904 | EFF auf BTC-Bots (echtes Volumen/Tradezahl) + NQ-Vor-Eröffnung | 0/6 |
| r905 | Kern-B auf NQ-Futures neu (Korr 0,99) + Aufwand/Ergebnis VOR dem Level-Bruch | 0/4 – keine Absorption am Vortages-Level messbar |
| r906 | EFF-Fund auf QQQ + 11 Großaktien (Massive, 2 J.) | Richtung gleich (QQQ +0,40 vs +0,01 R; Aktien 7/11), nicht signifikant (p 0,12/0,14) |
| r907 | EFF 09:30–09:35 für Kern-A/Kern-B | 0/4, aber alle positiv (p 0,05–0,20) |
| r908 | leichte Bewegung als eigene Strategie (Nacht, Vor-Eröffnung, erste 30 Min) | 0/6; EFF verdoppelt das Mittel beim 30-Min-Momentum im Prüfen, Lernen nicht signifikant |
| r909 | Volumen-Schock (NQ-Nacht) als Risikobremse für das FTMO-Konto | nicht bestanden – schlechtester Tag 06.08.2024 hatte normales Nacht-Volumen (1,3×) |
| r910 | EFF Vortag / Nacht als Bestätigung ORB/KA/KB | 0/6 |
| r911/r911b | Robustheit EFF: ORB-Ausstiegs-Varianten (Körper > 0,1 ATR) | 0/6 – EFF wirkt vor allem bei kleinen Körpern |
| **r912** | EFF gegen Körper ≥ 0,10 ATR (ohne Volumen) | Körper besteht (0,118→0,122); **Körper+EFF schlägt Körper allein (p 0,013)** → Volumen trägt zusätzlich bei; EFF beste Sharpe 0,128 → EA-Schalter `InpOR_FilterArt` (1 = Körper als Ersatz) |
| r913 | COT Nasdaq (Spekulanten-Fluss/-Position) als Bestätigung | 0/6 |
| r914 | Gold-Nacht × Silber/EURUSD/USDJPY im Signalfenster (adaptiv) | 0/3 (Silber zu 98 % gleich) |
| **r915** | Selbstprüfung: adaptive Filter mit auf Mittel 1 normierten Gewichten + Jahres-Bootstrap | alle Funde halten (ORB×EFF p 0,0002, KA×A1 Fut 0,016 / CFD 0,0007; Bootstrap 82–99 %) → kein Hebel-Effekt |
| r916 | Orderflow letzte Stunde für die 9 Rückkauf-Regeln | 0/4 |
| r917 | EFF-Stundenmomentum Krypto als eigene Strategie | 0/4 (PF 0,72–0,93) |
| r918 | Orderflow-Tagesbestätigung für V3 Rauschband | 0/4 |
| r919 | 80 adaptive Filter (alle r866-Indikatoren/HTF × ORB/Gold/BTC) | 0 bestanden, p < 0,05 nur 2 (Zufall ~4) → die adaptive Methode erzeugt keine Scheinfunde |
| r920 | ORB-Grundrisiko 0,30/0,35 % mit Filter | schlechtester Tag reißt 5.000 $ (Verlust 57–60 %) → bleibt 0,25 %; schlechteste Tage = Nasdaq-Tagesverlust + offene Nachtverluste Rückkauf/Gold |
| r921 | BTC-Funding (gegen/mit der Menge) für BTC-Bots | 0/4 (T1 gegen Menge p 0,033, Daten erst ab 2020 → Beobachtungsliste) |
| **r922** | A1-Filter auf Kern-A **V2 (Range-Stop wie im EA)** | **BESTANDEN**: 0,076→0,085 (1,25/0,75), p 0,012, beide Hälften |
| r923 | Gold-Nacht × EFF mit Tick-Volumen (HistData-Ticks 2009–26) | 0/2 |
| **r924/b/c** | **Pfad-Effizienz** 09:30–09:34 (|Körper| / Summe der Minuten-Schritte, OHNE Volumen) für ORB | **Futures 0,118→0,127 (p 0,0006), CFD p 0,020**; EFF vs ER p 0,24; FTMO 8.053 $/Mon bei 11 % (EFF 8.172 / 9 %) → **EA-Standard** (kein Tick-Volumen nötig) |
| **r925/b** | Pfad-Effizienz für KA/KB/V3 | **KB (ab 09:35) BESTANDEN: Futures p 0,020, CFD p 0,006** → im EA 1,25/0,75; KA p 0,052 knapp nicht; V3 nichts |
| r926 | Pfad-Effizienz Gold-Nacht / BTC-Bots | 0/3 |
| r927 | Nachbarn ORB-Pfad-Effizienz (Bezug 10/20/50 × Schwelle) | Futures 6/9, CFD 6/9 |
| r928 | FTMO-Endfassung mit Kern-B-Filter | KB-Filter +11 $/Mon, Verlust 11 → 13 % → im EA Standard AUS (`InpB_PfadAn=false`) |
| r929 | Bot-Gewichtung (Nasdaq/Gold/BTC/USDJPY/ORB) Lernen 21–23 → Prüfen 24–26 | Auswahl hält nicht → aktuelle Gewichte bleiben |
| **r930/b/c** | ORB + leichte Eröffnung auf 7 weiteren Index-CFDs | US500 (1,48/1,18) und HK50 bestanden; HK50 mit echten Kosten 0,04 % tot; US500 korreliert 0,63 mit Nasdaq-ORB, im Plan schon 0,10 % → Verlust 11 → 19 % → nicht aufnehmen |
| r931 | ORB-Gewichte hart/weich im FTMO-Plan | keine Variante dominiert 1,25/0,5 |
| r932 | ORB + ER5 auf Gold/Devisen-Sitzungen | 0/6 (PF < 1) – Effekt nur an Aktienindex-Kassa-Eröffnungen |
| r933 | Nasdaq-ORB zu anderen Uhrzeiten (03:00/08:30/10:00/14:00) | 0/4 – nur 09:30 trägt |
| r934 | Rückkauf × Pfad-Effizienz letzte Stunde | 0/2 |
| r935 | Auszahlungs-Puffer 4–12 % | 10 % ist optimal |
| r936 | leichte Eröffnung bei ORB 10/15 Min | 3/6 bestanden, b/nicht überall ≈ +0,35 / 0 R → Mechanismus breit |
| r937 | EU50 ORB + ER5 | Lernen PF < 1 |
| r938 | A1 + Pfad-Effizienz kombiniert | 0/4 |
| r939 | ORB-Pfad-Effizienz je Jahr | Futures 15/17, CFD 11/14 Jahre bestätigt > nicht, 2026 stark |
| r940 | ORB-Wiedereinstieg nach frühem Stop | 0/4 |
| r941 | S&P bestätigt Nasdaq-ORB | 0/4 (CFD p 0,028 knapp) |
| r942 | ORB-Ziel je nach Eröffnungs-Art | 0/2 – 10R bleibt |
| r943 | Krypto-ORB 09:30 + ER5 | 0/2 |
| **r944** | Warum gehen FTMO-Konten verloren? | **100 % über die 10-%-Gesamtgrenze**, nie über die Tagesgrenze (Phase 1/2/3: 44/64/86) |
| **r945/b** | **Rückgangs-Bremse: Risiko aller Bots ×0,5, solange Konto ≤ −4 % unter Start** | **BESTANDEN** (Lernen 21–23 → Prüfen 24–26): Verlust 13 → 4 %, Auszahlung 9.277 → 9.177 $/Mon; 2021–26: 11 → 3 %, 8.053 → 7.882 $; Nachbarn (2–5 % × 0,33–0,67) glattes Plateau – noch NICHT in den EAs (nur nach „go“) |
| **r948** | Bremse in ECHTER Reihenfolge (48 rollende 24-Monats-Starts ab 2021) | **nicht bestanden**: X4/0,5 Verluste 5 → 5, Auszahlung −15 %; X3/0,5 5 → 1 bei −15 %; X4/0,33 0 Verluste bei −21 % → in echten Pechsträhnen kostet die Bremse viel Auszahlung (Erholung dauert) – Abwägung Sicherheit gegen Geld, kein Gratis-Gewinn |
| r946 | Bremse + Gas (Risiko hoch bei Gewinn) | katastrophal 2024–26 (Verlust 60–65 %, Tagesgrenze) → nie Gas |
| r947 | glatter Vortag als Bestätigung | 0/4 |
| **r949** | EA-Filter in echter Reihenfolge (48 Starts × 24 Monate) | **bestätigt**: Median 78.300 → 99.500 $ (+27 %), Verluste 6 → 5, schlechtester Start 37.700 → 51.100 $ |
| r950 | US500-ORB nur an Tagen ohne Nasdaq-ORB | Prüfen PF 0,63 |
| r951 | weniger Risiko nur in der Challenge | weniger Verluste, aber −16 bis −32 % Auszahlung → nicht |
| r952 | Gap-Fill bei zerhackter Eröffnung | 0/2 |
| r953 | Nasdaq-ER5 für BTC-Bots | 0/4 |
| **r954** | Beitrag je Bot | alle tragen bei; **ohne BTC 23/48 echte Starts verloren** (Diversifikation), ohne ORB Auszahlung halbiert |
| r955/b | feste Gewichte (EA-Startzustand neues Konto) vs adaptiv | ORB-ER und Kern-A-A1 fest ≈ adaptiv, schlechtestes Jahr ≈ −20 R → unkritisch |
| r956/b | breiter Lauf Eröffnungs-Merkmale (CLV, Lücke, Docht, Spanne) | Futures 4/17, CFD hält nur Kern-B-Docht → nichts für den Plan |
| r957 | Öl-ORB + ER5 | 0/3 |
| r958/r959 | glatter Kassa-Schluss → über Nacht | Nasdaq läuft klar ZURÜCK (PF 0,7–0,9), Umkehr auf S&P/DAX/FTSE/Nikkei nicht bestätigt |
| r960 | Gao-Momentum + glatte erste halbe Stunde | PF 0,84–0,93 |
| **r961** | echte Reihenfolge 48 Monate (24 Starts 2021–22) | Jahr 1/2/3/4: 1.840 / 5.372 / 8.532 / 16.195 $/Mon, 0 Verluste; Jahr 4 ≥ 10.000 in allen Starts (Jahre 3–4 = starke 2024–26) |
| r962 | glatter Vormittag für V3 / späte Kern-B | 0/2 |
| **r963/r964** | Kosten-Empfindlichkeit ORB / FTMO-Plan | ORB mit Filter PF 1,51/1,38/1,27/1,08 bei 2/4/6/10 Pkt Kosten; je +2 Pkt: −800 $/Mon, +6 Pp Verlust → **Spread zur Eröffnung entscheidend** (EA-Spreadsperre 5 Pkt) |
| r965 | ORB + Pfad-Effizienz auf echten MNQ-Trades (2 J.) | gleiche Richtung (+0,41 vs +0,23 R), nicht signifikant; 2025 umgekehrt, 2026 stark |
| **r966** | Filter an den ECHTEN MT5-Trades des Nutzers 2026 (Vantage) | Kern A: bestätigt +258 $ vs +140 $ je Trade (Gewichte +650 $); ORB: leicht +178 $ vs +252 $ (nur 34 unbestätigte, Gewichte ±0); KB/V3 kein Unterschied → in 2026 echten Fills trägt der ORB-Filter nicht, Kern-A-Filter schon |
| r967 | echte MT5-ORB 2026 vs CFD-Simulation an denselben Tagen | Richtung 100 % gleich, Ergebnis-Korr 0,95; Sim: leichte Eröffnung +0,78 vs +0,31 R, echt (in R): +0,60 vs +0,64 R (nur 34 unbestätigte) → kleine Stichprobe, Filter weiter beobachten |
| r968 | Gold-Nacht × Bewegung kurz vor dem Einstieg (08:00/07:20 → 08:19) | 0/2 |
| r969 | Kern-A × Pfad-Effizienz auf CFD (Knapp-Verfehlung r925) | p 0,18 → bestätigt sich nicht |
| r970 | ORB-/KA-Gewichte in echter Reihenfolge | EA-Standard (ORB 1,25/0,5, KA 1,25/0,75) bester Median 99.500 $; alle Varianten 5/48 Verluste |
| r971 | optionaler Yen-Kreuze-EA zur Endfassung | Bootstrap +300–500 $/Mon bei +1–2 Pp Verlust, echte Reihenfolge ≈ gleich (98.800–100.600 $) → bleibt optional |
| r972 | **Lucid 50K** (MNQ, 2019–26): Kern 3 MNQ + ORB / Filter | ORB erhöht finanziertes Jahr (+2.500 bis +6.500 $), senkt aber Eval-Bestehen (48 → 38–45 %) – die 2.000-$-Grenze bindet |
| **r973** | Lucid: kleinerer Kern + ORB nur an leichten Tagen | **Kern 2 MNQ (A 3/1 nach Vor-Eröffnung) + ORB 1 MNQ nur an EFF-Tagen**: Eval 46 → 58 % (2019–22 38 → 51 %, 2023–26 54 → 62 %), Konto weg im finanzierten Jahr 62 → 44 %; Jahresgewinn gesamt 11.150 → 11.650 $, aber 2023–26 17.100 → 15.400 $ → Vorab-Kriterium knapp verfehlt (1 von 6), risikobereinigt klar besser; Kern 2 MNQ allein schon 55 % |
| **MT5** | `mt5/FTMO_Nasdaq_Alles_Fluss_EA.mq5` + Paket `mt5/MT5_FTMO_100K_Paket_Fluss.zip` (Nasdaq-Fluss, Gold, BTC, USDJPY) | Filter ORB × leichte Eröffnung (Standard Pfad-Effizienz, Option EFF/Körper) 1,25/0,5 + Kern A × Vor-Eröffnung 1,25/0,75 + Kern B ab 09:35 × Pfad-Effizienz 1,25/0,75, adaptiv aus Konto-Historie; BTC- und Gold-TREND Standard AUS; nicht kompiliert |

**Kernaussagen:**
- Viele Trades pro Tag mit gutem PF gibt es nicht (MNQ und CFDs): je häufiger, desto näher an PF 1 minus Kosten.
- Mehr Trades nur als Summe mehrerer seltener Bots (200K-Plan: ~2 aktive Bots je Handelstag).
- Wachstum kommt aus mehr Kapital/Konten, nicht aus mehr Trades.
- Eigene Fehler gefunden und behoben: p-Untergrenze bei zu wenigen Zufallsläufen (r809), kaputte Zeile in r806, R9-EA-Basis für 200K.

---

## 5. Frühere Punkte dieser Sitzung (vor der Kürzung)

- r796–r800: FTMO-Dauer bis funded, Flotte bis 4 Konten, Auszahlung ab 2.000 $, Zeitplan erste Auszahlung mit allen Bots.
- TradingView-Pine für alle FTMO-Bots: `pine/ftmo/` (Nasdaq V2, Gold ALT+NEU, BTC, USDJPY, Rückkauf 9 Regeln).
- r801: 200 neue MNQ-Strategien → 0 bestanden.
- ATAS live: erster B-Long; Risiken behoben (ATAS-SL/TP-Vorlage, verwaiste Exits, Doppel-Schließen Gold, B-Short nach Hand-Löschung); Lucid-Konsistenz-Deckel eingebaut.
- Werkzeuge für spätere Sitzungen installiert: rtk (Token sparen bei git/grep), graphify (Code-Graph), ponytail (kurze Antworten) – in `.claude/`.

---

## 6. Offene Punkte / Nächste Schritte

1. **FTMO 200K:** EAs mit den neuen Einstellungen auf den Chart, im Tester Lots prüfen, Swing-Hebel und Teilauszahlung bei FTMO klären, Puffer-Regel 10.000 $ anwenden.
2. **Lucid:** Paket v6 (07.12.2026, r973 W4 + r974 Abgleich: Kern 2 MNQ, A 3/1 nach Vor-Eroeffnung, ORB 1 MNQ nur EFF-Tage; ORB 810/810 Trades = Python) erst im Replay/SIM testen, dann installieren (beide Bots, gleiches Konto), Gold auf festes Risiko 250 $ je Teil stellen.
3. **Demo/Vorwärtstest:** H1 (B-Abstand 0,25) und ggf. Nikkei-Rückkauf mitlaufen lassen.
4. Feiertagsliste der ATAS-Bots vor Ende 2027 verlängern.
5. Weitere Forschung nur mit neuen Daten (VIX-Laufzeitstruktur, Quartalszahlen-Termine, FRED-Makro) oder eigener konkreter Idee – weitere Kataloge auf denselben Daten bringen nach ~30.000 Varianten nichts mehr.

## 6b. r975 Eine-Kerze-spaeter-Test (11.12.2026, Reel 'Backtest-Bugs')
- Jeder Einstieg 1 Min spaeter (Niveaus vom Signal): kein Kollaps -> kein Blick-in-die-Zukunft-Fehler.
- MNQ 2019-26: A 95 %, B 87 %, ORB alle 103 %, ORB EFF 109 % der Summe; NQ 2010-18: A 82 %, B 154 %, ORB 65 % / 74 %.
- Vorab-Kriterium: ORB (alle/EFF) bestanden; Kern A/B nicht bestanden, weil schon OHNE Verzoegerung PF 1,08/1,05 in NQ 2010-18 (bekannt seit r604), nicht wegen der Verzoegerung.

## 6c. r976/r977 VIX-Laufzeitstruktur (FRED, neue Daten, 11.12.2026)
- r976: VIX/VIX3M, VXN, VXN-Praemie, VIX-Sprung als adaptiver Filter fuer ORB/ORB-EFF/Kern A/Kern B (NQ+MNQ 2010-26): 0/20.
- Auffaellig: Tag nach VIX-Sprung > +10 % (~9 % der Tage): ORB +0,02 vs +0,35 R, ORB-EFF +0,05 vs +0,53 R, Kern A -0,04 vs +0,09 R.
- r977 (vorab, CFD 2013-26): SPXUSD-ORB bestanden (Sprung -0,25 vs +0,36 R, Sharpe beide Haelften hoeher); NSXUSD gemischt (2013-19 umgekehrt, 2020-26 bestaetigt).
- -> Beobachtungsliste, nicht in die Bots. Umsetzung waere einfach (Datum in 'Kein Handel an' / Feiertagsliste eintragen).

## 6d. r978/r978b Big-Trade-ORB (Nutzer-Idee, 16.12.2026)
- ORB 15 Min (09:30-09:44), Ausbruch per 1-Min-Schluss, Stop Range-Rand (S1) / Mitte (S2), Ziel 2R; echte MNQ-Trades 2024-11..2026-11 (490 Ausbruchstage); Gold = Binance XAUUSDT-Perp 18:00-18:59 NY (218 Tage).
- Basis MNQ: S1 PF 1,05 (+0,03 R), S2 PF 0,94 -> der 15-Min-ORB mit 1:2 ist auf MNQ 2024-26 kaum profitabel (unser 5-Min-ORB mit 10R: PF 1,3-1,6).
- Big-Trade P99 je Aggressor-Order filtert nicht (100 % der Tage, P99 = 11 Kontrakte); P99,9 98 %; 2-Min-Netto-Cluster 26 %: kein Vorteil. Umkehr bei Absorption PF 0,92-0,94.
- Gold: P99 S2 +0,14 vs -0,20 R (p 0,07) knapp nicht. 0/18 bestanden.

## 6e. r979 Big-Trade-ORB zu allen Sitzungen + Stop unter dem Big Trade (16.12.2026)
- MNQ Globex/Asien/London/NY, Gold (Binance-Perp) Globex/Asien/London/NY/COMEX, Range 15 Min, Ziel 2R: 0/99 bestanden.
- ORB ohne Filter: MNQ Asien PF 1,07, NY 1,06, London 0,99, Globex 0,86; Gold Asien 1,12/1,26 (S1/S2, 1 Jahr Binance), sonst < 1.
- Stop unter dem Big Trade (S3): Stop nur 0,5-3 Pkt (P99) vom Einstieg -> nach Kosten -1 bis -2,4 R je Trade; brutto auf 1-Min-Kerzen nicht belastbar.
- Nahe dran (nicht bestanden, Mehrfachtest): MNQ Asien P99,9 Stop Mitte (PF 1,15, p 0,035).

## 6f. Fehlerpruefung r975-r979 (16.12.2026)
- Fehler 1: Gleitkomma-Rest bei Gold (Tick 0,01) -> R ~ 1e-13 -> absurde R-Vielfache (r979 Gold NY S3). Behoben (Trade nur bei R >= 1/2 Tick), Gold neu gerechnet, Ergebnis gleich.
- Fehler 2: r978 Gold-Zeitausstieg 16:24 statt 16:25 (1 Minute). Behoben, Abweichung <= 0,001 R.
- Geprueft ohne Befund: Einstieg erst zur naechsten Eroeffnung, Big-Trade-Fenster nur VOR dem Einstieg, Schwellen nur aus Vortagen, FRED-Wert vom Vortag (r976), UTC-Tagesdateien, Hauptkontrakt-Filter (keine Spreads), BH-Verfahren, Selbsttest r975 (Verzoegerung 0 = kand()).
- Grenze (kein Fehler): 1-Min-Kerzen raten bei sehr engen Stops die Reihenfolge Stop/Ziel (S3 mit 1-3 Pkt Stop).

## 6g. r980-r982 (16.12.2026)
- Daten neu aufgebaut (nacht/db_minuten_aus_repo.py): MNQ 2.664.867 / NQ 5.576.992 Minuten, Kern 1.715 / ORB 1.399 Trades = wie frueher.
- r980: 5-Min-ORB (10R) an Globex 18:00 / Tokio 09:00 / Hongkong 09:30: 0/6 (PF 0,64-0,91 in beiden Zeitraeumen); Kontrolle NY 09:30 PF 1,34/1,35 (ER 1,51/1,49) = bekannt.
- r981: dieselben Nacht-ORB als Fade: 0/6 (PF 0,62-0,84) -> nachts frisst der Spread beide Richtungen.
- r982: VIX-Sprung-Regel (kein Handel am Tag nach VIX > +10 %, 9 % der Tage) im Lucid-Plan BESTANDEN (in-sample): v6 Eval 57 -> 64 %, Konto weg 45 -> 37 %, finanziertes Jahr +11.520 -> +12.372 $; alle 3 Zeitraeume besser; 6 von 8 Jahren schlechter an Sprung-Tagen (2019, 2025 nicht). Kandidat: manuell ueber 'Kein Handel an'.

## 6h. r983 VIX-Sprung-Regel im FTMO-100K-Plan (16.12.2026)
- Basis reproduziert r949 exakt (5/48 Verluste, Median 99.536 $, Bootstrap 8.053 $/Mon, 11 %).
- N1 (Kern A + ORB an Sprung-Folgetagen aus): echte Reihenfolge Median 103.296 $ (+3,8 %), schlechtester 51.094 -> 55.207 $, Verluste 5/48 gleich; Bootstrap 8.475 $/Mon, aber Verlust 11 -> 12 % -> NICHT bestanden (vorab: Verlust nicht hoeher).
- N2 (+ Kern B, V3 aus): schlechter - Kern B (+231 vs +69 $/Trade) und V3 (+50 vs +28) laufen an Sprung-Folgetagen sogar besser.
- Fazit FTMO: Regel nicht einbauen (hoechstens Kern A + ORB, Wirkung klein). Lucid (r982) dagegen deutlich besser.

## 6i. r984 Reel DhBMVRdy8Gz: Gold-M5-Zonen mit Nachkaufen (17.12.2026)
- Reel: Gold M5, Indikator-Zonen (Regel unbekannt, kein Ton/Text), Kauf/Verkauf in der Zone, Nachkaufen 0,02 Lot, Ziel Gegen-Zone; KI-Sprecherin, Werbung.
- Auslegung klassische Angebots-/Nachfragezone (Impuls >= 1,5 ATR, letzte Gegenkerze), HistData 2013-26, 25.327 Trades: einzeln PF 0,39 / 0,64, Nachkaufen PF 0,41 / 0,72.
- Gegenrichtung genauso schlecht (Differenz -0,015 / +0,001 R) -> Zonen haben KEINE Richtungsaussage; Verlust = Kosten. Eigener Kontrollfehler (Spiegel-Fuellung vor Beruehrung) vor Auswertung behoben.

## 6j. r985-r987 (17.12.2026)
- r985: US500-ORB im FTMO-Plan auch mit VIX-Regel 0/4 (0,05 %: Verlust 11 -> 14-15 %, 0,10 %: 19 %) -> bleibt draussen.
- r986: Lucid-Kern-Tagessperre 300/450/600/900 $ (mit VIX-Regel): 600 $ bleibt (300 schlechter, 450/900 gleich). Kontrolle bestaetigt r982 (57 -> 64 % Eval).
- r987: FRED Zins-/Kredit-/Dollar-Sprung, inverse Zinskurve als adaptiver Filter: 0/16.

## 6k. r988 ORB-Zielhoehe 'fast immer erreicht' (20.12.2026)
- MNQ 2019-26, 1.399 ORB-Trades: ohne Stop erreichen 95 % mind. 0,047 ATR (~9,5 Pkt), 90 % 0,085 ATR (~17 Pkt); VOR dem Stop 0,1 ATR nur 0,009 ATR (~2 Pkt).
- Kleine Ziele: 0,02 ATR (~5 Pkt) trifft 91/84 %, Ergebnis nach Kosten aber -0,02/-0,06 R; auch mit Stop 0,25 ATR (96 % Treffer) negativ. 10R bleibt klar am besten (+0,43/+0,23 R).
- Tick-Pruefung 378 Tage: Trefferquoten 1-Min = Ticks (max. 1 Pp Abweichung) -> Minuten-Backtest fuer ORB genau.

## 6l. r989 Stop/Ziel-Raster alle Bots, '70-80 % Treffer und profitabel?' (20.12.2026)
- ORB, Kern A, Kern B (NQ 2010-18 Suche / MNQ 2019-26 Pruefung), Gold-Nacht (2013-19 / 2020-26), je 20 Kombinationen: ALLE Kombinationen mit >= 70 % Treffern liegen bei -0,05 bis +0,02 R nach Kosten.
- Einziger Kandidat (Kern A Stop 1,0 / Ziel 0,2 ATR, 75 %, +0,019 R) faellt in der Pruefung auf +0,001 R -> 0 bestanden.
- Plus nur bei grossen Zielen/niedriger Trefferquote (ORB 10R bleibt bestes). Beobachtung (nicht vorab): Gold-Nacht Stop 0,5 / Ziel 0,5 ATR +0,14 / +0,13 R in beiden Zeitraeumen -> evtl. eigener Test gegen GNF ohne Ziel.

## 6m. r990/r991 (20.12.2026)
- r990 Umkehr nach gescheitertem NY-ORB (70 % der ORB werden bis 10:30 ausgestoppt): 3 Varianten PF 0,85-0,92 in NQ 2010-18 UND MNQ 2019-26 -> 0/3.
- r991 Gold-Nacht mit Ziel 0,5 ATR vs ohne Ziel: ohne Ziel besser (gesamt +0,21 vs +0,13 R; 2020-26 PF 1,84 vs 1,41), Silber ohne Wirkung -> GNF bleibt ohne Ziel. Nachbau bestaetigt GNF (PF 1,43 / 1,84).

## 6n. r992/r993 neue Familien (20.12.2026)
- r992 Optionsverfall (3. Freitag): Filter fuer ORB/Kern 0/12; Wochen-Bot (long OPEX-Woche / short Woche danach) 0/2 - OPEX-Woche 2019-26 sogar schlechter.
- r993 Quartalszahlen der Nasdaq-Schwergewichte (SEC 8-K 2.02, daten/earnings_8k_202.csv, 780 Meldungen -> 556 Reaktionstage): Filter 0/4, Luecken-Bot 0/2.
  Beobachtungsliste: ORB an Reaktionstagen +0,55 vs +0,28 R (ORB-EFF +0,92 vs +0,40), adaptiv p 0,09 nicht beide Haelften; Luecken-Fade an Reaktionstagen PF 1,22 / 1,30 (p 0,059) knapp verfehlt.

- r994 Gegenprobe US500-CFD 2013-26 (Luecken-Fade an Zahlen-Tagen): PF 1,02 (+0,02 R, n 386), andere Tage 0,99; 2020-26 negativ -> nicht bestanden, Nasdaq-Knapp-Fund (r993 H3) war wohl Zufall.

## 7. Feste Regeln (vom Nutzer)

- Immer auf Deutsch antworten, Credits sparen.
- Nichts im Repo löschen; bei Platzmangel neues Repo anlegen.
- API-Schlüssel nie speichern, nur über Umgebungsvariablen (DBK, MASSIVE_KEY); keine Databento-Abfrage nach Schlüssel.
- Investor-Material darf die Handelslogik nicht verraten.
- ATAS-DLLs nicht ins Repo committen.
- ATAS-Pakete IMMER gegen die echten DLLs bauen (Scratchpad `atas_lib_echt`, -p:AtasLib=...), nie gegen `stubdlls` (07.12.2026: v6 mit Platzhaltern -> "Could not load type Utils.Common.Logging.LogExtensions").
- NorthTrader-Skripte nur nach Rückfrage überschreiben.
