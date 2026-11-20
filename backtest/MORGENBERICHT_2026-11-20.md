# Morgenbericht – Nachtforschung 19./20.11.2026

Alle Tests liefen **nur auf echten Tickdaten** (keine Minutendaten). Es wurde Tick für Tick bzw. Sekunde für Sekunde ausgeführt, mit Kosten.
Die Datenquellen:
- **Binance:** Gold, Silber, Platin, EUR und BTC, Dez 2025 – Nov 2026.
- **HistData-Ticks (Bid/Ask):** Gold, Silber, EURUSD, GBPUSD und USDJPY, jeweils für 2013–2015 und 2021–2025.

Mit HistData stehen jetzt **9 Jahre Gold-Ticks** zur Verfügung. Damit war zum ersten Mal ein echter Außertest möglich, also ein Test auf Daten, die bei der Auswahl nie benutzt wurden.

## Kurzfassung

1. **Eine Auszahlung jede Woche ist mit keinem getesteten Ansatz realistisch.** Das gilt für ICT, Malaysian SnR, Indikatoren, Hochfrequenz, Tageszeit-Effekte und deine drei Bots. Ehrlich erreichbar sind eher „alle paar Wochen bis Monate“.
2. **Mein „Gold-Kern“ aus der ersten Nachthälfte ist im echten Außertest durchgefallen.**
   - 2026 sah er stark aus: PF 1,8; im Testteil 1,44–1,70.
   - Auf Gold-Ticks 2023–2025 kommt er nur auf **PF 0,88–0,99**, und 2023 war klar negativ.
   - Die Ursache: 2026 ist Gold so volatil, dass die Kosten nur ~0,05 R je Trade betragen. 2023 waren es ~0,22 R.
   - Ohne Kosten hat fast jede Intraday-Variante PF ≈ 1,00–1,05, in jedem Jahr. Es gibt also keine stabile Struktur, nur eine günstige Phase plus Auswahl-Glück.
   - → Das MT5-Modul `mt5_bots/4_gold_kern` und `pine/gold-kern-mffu.pine` tragen jetzt eine deutliche **WARNUNG. Nicht mit Geld handeln.**
3. **Der robusteste Fund: dein Haupt-Bot, nur auf Gold H1.**
   - 9 Jahre: 2013–15, 2021–25 und 2026. 8 von 9 Jahren sind im Plus, auch im Gold-Crash 2013 (−29 %).
   - 153 Trades, **PF 1,42, +38,6 R**, max. Rückgang 10,2 R.
   - Gegen zufällige Long-Einstiege im Aufwärtstrend liegt er im Schnitt auf Rang 70 % (Zufall wäre 50 %, grob p ≈ 0,02).
   - Aber: nur **~17 Trades pro Jahr (1 Trade alle 3 Wochen)** und **~4–5 R pro Jahr**. Bei 1 % Risiko sind das **~4–5 % pro Jahr**.
   - Die Einstellung liegt an einer günstigen Stelle: Nachbar-Zeiteinheiten (30 min, 2 h) sind deutlich schlechter.
4. **MFFU Builder 50K:** Ich habe **keine** Strategie gefunden, die mehrjährig hält **und** abends flach ist. MFFU verbietet Positionen über Nacht.
   - Der Haupt-Bot hält ~1 Tag (63 % der Trades über Nacht).
   - Mit „flat 16:50 New York“ bringt er in 9 Jahren nur +5,9 R, und die Nachbar-Einstellungen sind überwiegend negativ.
   - **Dein MNQ-Sitzungsplan**, jetzt erstmals auf Ticks: Nasdaq-100-CFD-Ticks, sekundengenaue Ausführung, MNQ-Kosten.
     - 2021–2025, also der Zeitraum, in dem er ausgewählt wurde: PF 1,24, jedes Jahr im Plus. Früher auf Future-Minuten waren es 1,81.
     - **2017–2020, nie benutzt: PF 0,98** (0,91 / 1,23 / 0,98 / 0,83), auch mit kursskalierten Punkten (0,94).
     - → Der Plan ist außerhalb seines Auswahl-Zeitraums **nicht bestätigt**.
   - Einfache Nasdaq-Intraday-Familien über 9 Jahre: ORB 09:30, Intraday-Momentum und die ersten 30 Minuten. Sie wirken nur in Trendjahren (2022, 2024), keine hält.
5. **Vantage mit 300 €:** zu klein für Gold.
   - Das kleinste Lot ist 0,01 (= 1 Unze). Der typische Stop des Haupt-Bots liegt 2026 bei ~42 $. Das wären **~13 % Risiko pro Trade**.
   - Für 1 % Risiko bräuchte es bei der heutigen Gold-Volatilität **~4.000 $**.
   - Selbst dann sind es nur ~4–5 % pro Jahr, also bei 4.000 $ grob **3–4 $ pro Woche** im Schnitt.

## Was die Nacht im Einzelnen ergab

| Runde | Was | Ergebnis |
|---|---|---|
| r481–r484 | ICT-Bausteine (LuxAlgo: MSS/BOS, FVG, VI, Sweep, Killzones), 13 Indikatoren, Malaysian SnR (A/V-Level) auf Ticks 2026 | Nur Gold/Silber mit Treffern; Malaysian SnR ohne Familien-Vorteil (Median-PF 0,90) |
| r485–r492 | Portfolio und Konten (MFFU-Regeln exakt, Vantage) | Woechentliche Auszahlung unrealistisch; MFFU bei 250 $ Risiko erste Auszahlung nach ~2 Monaten (nur wenn der Vorteil echt waere) |
| r493–r494 | Rollierender Walk-Forward ueber 4.000 Varianten | PF 1,06–1,08 (ehrlicher Wert schon damals klein) |
| r498–r504 | Gold-Kern als MT5-Modul (1:1 abgeglichen), Pine-Version, Kosten-/Latenz-Test, Nachbarschaft, Ausstiege | 2026 robust gegen Kosten/Latenz; Vortag-London faellt in Nachbarschaft durch |
| **r505** | **Echter Aussertest Gold-Kern auf Ticks 2023–2025** | **PF 0,88 / 0,99 → durchgefallen** |
| r506 | Alle 2.028 Gold-Varianten auf 4 Jahren Ticks | Nur 0,7 % in allen Jahren PF>1; Lern 2023-24 → 2025 PF 0,96; Walk-Forward 0,77–0,98 |
| r507 | Deine 3 Bots unveraendert auf 2023–2025 (Gold/Silber/EUR/GBP/JPY) | David Original-Kombi PF 0,86–0,82 → durchgefallen; Haupt Gold H1 1,67; Divergenz H1 1,32 |
| r508 | Silber 2023–2025 | klar negativ (Kosten bei kleinen Stops) |
| r509 | David-Logik Nachbarschaft + Zufalls-Kontrolle | ueberwiegend „Gold steigt“ (Beta), nur 12 % der Nachbarn in allen Jahren plus |
| r510 | Tageszeit-Drift Gold 4 Jahre | keine nutzbare Stunde/kein Fenster (bestes t = 0,74) |
| r511 | MFFU-Regeln als „Option“ (Zufallshandel) | rechnerisch bei sehr hohem Risiko leicht positiv, ABER ~35 Evals/Jahr, haengt voll an Regeldetails → **keine Empfehlung** |
| **r512–r513** | **Stress-Test 2013–15 (Gold-Crash) und 2021–22 (seitwaerts)** | **Haupt Gold H1 bleibt plus (1,27 / 1,10); Divergenz und Silber fallen durch** |
| **r515** | **MNQ-Sitzungsplan auf NAS100-Ticks (sekundengenau, MNQ-Kosten)** | **2021–25 PF 1,24 (jedes Jahr plus), 2017–20 (nie benutzt) PF 0,98 → nicht bestaetigt** |
| r516 | NAS100 9 Jahre: ORB, Intraday-Momentum, erste 30 min (ATR-skaliert) | keine Familie haelt; ORB nur in Trendjahren |
| r517 | Haupt-Logik auf NAS100 H1 | 7/9 Jahre plus, aber nur Markt-Beta (Rang gegen Zufall 57 %); flat 16:00 ~0 |

### Deine Bots im Überblick (unverändert, Tick-Ausführung, PF je Zeitraum)

| Bot | 2013–15 | 2021–22 | 2023–25 | 2026 | Urteil |
|---|---|---|---|---|---|
| **Haupt – nur Gold H1** | **1,27** | **1,10** | **1,67** | **1,98** | einziger Kandidat, aber wenig Trades/Ertrag |
| Haupt – Gold+Silber H1 | 1,11 | 0,77 | 1,31 | – | Silber schadet |
| Divergenz Gold/Silber H1 | 0,83 | 0,92 | 1,32 | 1,25 | nur im Bullenmarkt gut |
| Divergenz H4 | 0,77 | 1,49 | 3,09 | 0,66 | unstet (wenige Trades) |
| David – nur Gold H1 | 1,00 | 0,88 | 1,39 | 1,48 | Gold-Beta, Short-Seite verliert |
| David – Original (EUR/GBP/JPY H1 + Gold H4) | – | – | 0,86 | – | durchgefallen |

**Wichtiger Vorbehalt zum Haupt-Bot:** In `config.py` steht „PF 1.92 im 1h-Fixed-Test“. Die Einstellungen wurden also schon früher auf irgendwelchen Daten ausgewählt. Wenn das 2013–2025 war, ist dieser Zeitraum für die Auswahl nicht unberührt.
- Sicher unberührt sind nur meine Kontrollen, also Zufalls-Rang und Nachbarschaft.
- 2026 ist wahrscheinlich unberührt: 10 Trades, PF 1,98.

## Meine Empfehlung

1. **Nichts davon mit echtem Geld für „wöchentliche Auszahlungen“ einsetzen.** Das Ziel ist mit diesen Methoden nicht erreichbar.
2. Wenn du überhaupt etwas weiterführen willst:
   - Den **Haupt-Bot nur mit `MARKETS = {"XAUUSD": "H1"}`**, zuerst **auf Demo**, mehrere Monate lang. Silber, Platin und die H4-Paare raus.
   - Erwartung: ~1 Trade alle 3 Wochen, ~4–5 % pro Jahr bei 1 % Risiko.
   - Rückgänge von ~10 R (= 10 % bei 1 % Risiko) sind normal.
3. **MFFU:** Momentan habe ich keinen Kandidaten. Das gilt auch für den Sitzungsplan, der 2017–2020 auf Ticks durchfällt. Ein Eval-Kauf wäre ohne nachgewiesenen Vorteil ein Glücksspiel. Die Option-Rechnung (r511) zeigt: Das Ergebnis hängt an Regeldetails, die ich nicht vollständig kenne, etwa Auszahlungs-Ablehnungen und „Gambling“-Klauseln.
4. **Vantage 300 €:** Gold ist mit 0,01 Lot zu groß für das Konto. Entweder deutlich mehr Kapital oder ein Cent-/Mikro-Konto mit kleineren Kontrakten (Spread prüfen).

## Fehler und Korrekturen in dieser Nacht

- Die Zeitstempel im Nachtprotokoll waren zweimal falsch, einmal zu spät eingetragen. Ich habe sie korrigiert und danach nur noch mit `date` geschrieben.
- Ein paralleler Lauf ist am Speicher gescheitert (XAUH25). Ich habe ihn einzeln neu gestartet.
- Der Worker wurde einmal neu gestartet. Die Daten blieben erhalten, und die abgebrochenen Läufe habe ich wiederholt.
- Die Gold-Kern-Empfehlung vom Abend (Demo-Vorwärtstest) war zu optimistisch. Der Außertest hat sie widerlegt. Die Module sind jetzt entsprechend markiert.

## Dateien

- Nachtprotokoll mit allen Zahlen: `backtest/NACHT_PLAN_2026-11-20.md`
- Skripte und Trade-Listen: `backtest/nacht/r481_…` bis `r514_…`
- Haupt Gold H1, alle 9 Jahre, Trade für Trade: `backtest/nacht/r514_haupt_gold_h1_9jahre.csv`
- Neue Datenlader: `backtest/nacht/dl_histdata_ticks.py` (HistData-Ticks), `r505_histdata_sekunden.py`, `r507_histdata_tickordner.py`. Die Tickdaten liegen nur lokal (gitignored) und lassen sich mit dem Lader in Minuten neu laden.
