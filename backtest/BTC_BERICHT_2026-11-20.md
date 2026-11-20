# BTC-Bericht 20.11.2026: Recherche, Tests und Bot (Runden r553–r559)

Auftrag: „Konzentriere dich auf Bitcoin … recherchiere neue Strategien, teste sie, nimm die besten, würfel sie zusammen, teste wieder … 2.000–3.000 € Auszahlung im Monat, Start mit 500 €, Vantage oder Binance, Slippage und Kosten beachten.“

## Kurzfassung

- **Daten:** Binance-Spot-BTCUSDT-1-Sekunden-Kerzen von Januar 2019 bis Oktober 2026 (≈ 246 Mio. Sekunden). Die Börse bildet sie aus allen Trades, inklusive Käufer-Volumen. Dazu kommt die echte Binance-Funding-Historie ab 2020.
- **Kostenmodelle:**
  - V3 = 3 Bp je Rundturn. Grundlage ist die Vantage-Tabelle vom 11/2025 (BTCUSD-Spread 15 $ bei ~100k $) plus Schlupf.
  - BM4 = Binance Maker.
  - BT12 = Binance Taker plus Schlupf.
  - Funding immer echt. Long hat 2020–26 im Mittel **11,6 %/Jahr** gezahlt.
- **Gefunden:** Ein Bot aus drei Bausteinen, die jeweils einzeln bestehen:
  1. **T: Tages-Trend nur Long.** Ensemble aus 8 Regeln mit Volatilitäts-Ziel. CAGR 45 %, MaxDD −46 %.
  2. **W: CME-Wochenende mitgehen.** PF 1,34, schlägt 96 % zufälliger Richtungen.
  3. **U: Long 21–23 UTC.** Die Quantpedia-Saisonalität besteht ihren echten Außertest 2023–26.
- **Bot T+W+U (V3):** CAGR 93 %, MaxDD −39 %, Sharpe 1,49, 56 % der Monate im Plus. Zum Vergleich Kaufen+Halten: CAGR 31 %, MaxDD −79 %.
- **Aber:**
  - **2025 −12 %, 2026 −4 %.** Trendfolge leidet in Seitwärtsphasen.
  - U lebt nur bei sehr niedrigen Kosten. Mit Binance-Taker verliert U.
  - Die Monatsrenditen sind schief: Mittel 6,9 %, Median 0,9 %.
- **2.000–3.000 €/Monat aus 500 € ist nicht machbar.** Mit Hebel 1 sind es im Mittel ~34 €/Monat (Backtest), realistisch eher die Hälfte. Mit Hebel 10 kommt es zu 6 Totalverlust-Monaten in 94.
- **Für 2.000 €/Monat im Mittel** braucht man ~29.000 € (Backtest) bzw. ~58.000 € (realistisch, halbe Rückrechnung). Für 3.000 € sind es ~44.000 / ~87.000 €. Auch dann erreichen nur ~37 % der Monate das Ziel.

## 1. Recherche (Quellen) und was daraus wurde

| Idee | Quelle | Ergebnis hier |
|---|---|---|
| Long 21–23 UTC (Saisonalität) | [Quantpedia: Seasonality of Bitcoin](https://quantpedia.com/the-seasonality-of-bitcoin/), [Strategie-Seite](https://quantpedia.com/strategies/intraday-seasonality-in-bitcoin) (Daten 2015–22) | **Außertest 2023–26 bestanden:** Stunde 21 +2,6 Bp (t 2,0), Stunde 22 +4,0 Bp (t 3,0). Mit V3: CAGR 18 %, MaxDD −29 %, 6/8 Jahre plus. Mit Taker-Kosten tot. |
| Rendite außerhalb der NYSE-Zeiten / Wochenende | [Quantpedia: Overnight Sessions](https://quantpedia.com/how-to-profitably-trade-bitcoins-overnight-sessions/), [Intraday/Overnight-Anomalien](https://quantpedia.com/are-there-seasonal-intraday-or-overnight-anomalies-in-bitcoin/) | Stimmt beschreibend (2023–24 fast alles außerhalb 10–16 ET). Als Strategie nicht besser als Kaufen+Halten. Wochenende long: CAGR 15 %, 7/8 Jahre. |
| Erste halbe Stunde sagt letzte voraus | [Shen/Urquhart/Wang 2022, Financial Review](https://centaur.reading.ac.uk/100181) | Erste halbe Stunde: nichts (−0,9 Bp). Tagesverlauf → letzte halbe Stunde: +4,1 Bp (t 5,2), aber auf ~1 Bp geschrumpft (2023–26) und damit unter den Kosten. |
| Kauf am 20-Tage-Hoch (MAX) | [Quantpedia: Trend vs. Mean-Reversion neu geprüft](https://quantpedia.com/revisiting-trend-following-and-mean-reversion-strategies-in-bitcoin/) | Bestätigt. Donchian 20/20 long: CAGR 36 %, PF 2,8. Geht ins Trend-Ensemble ein. |
| Funding als Signal / Carry | [Presto Research](https://prestolabs.io/research/can-funding-rate-predict-price-change), [BitMEX](https://www.bitmex.com/blog/xbtusd-funding-mean-reversion-strategy), [Robot Wealth](https://edgealchemy.robotwealth.com/p/hyperliquid-carry-looks-trendy) | Früher (r299) nur knapp. Carry nur, wenn der Trend flach ist: **−2,2 %/Jahr** (flache Phasen haben wenig Funding, jeder Wechsel kostet 0,3 %). Verworfen. |
| Volatilitäts-Ausbruch (Larry Williams) | diverse Blogs, nichts Unabhängiges | Schon in r304 getestet: kein Vorteil (Lektion 45). |
| Taker-Ungleichgewicht / Liquidationen | nur Kommentare, keine Tests | Schon in r306 mit echten Taker-Daten getestet: kein Vorteil (Lektion 47). |
| Kosten | [Binance Futures-Gebühren](https://www.binance.com/support/faq/360033544231) (0,02 % Maker / 0,05 % Taker), [Vantage Krypto](https://www.vantagemarkets.com/en-au/markets/cryptocurrency/) (Spread 15 $, Perpetual-Konto mit Funding) | Siehe Kostenmodelle oben. **Vantage-Kosten im Demo prüfen!** Frühere Runden hatten 8–12 Bp angenommen. |

## 2. Neue Tests (r554) – Auszug

Alle Ergebnisse mit echtem Funding und ohne Vorgriff. Die Uhrzeit-Masken sind korrigiert: v1 war um eine Stunde verschoben, ein eigener Fehler, inzwischen behoben.

| Strategie | Kosten | CAGR | MaxDD | Sharpe | Jahre plus |
|---|---|---|---|---|---|
| Long 21–23 UTC | V3 | 18 % | −29 % | 1,12 | 6/8 |
| Long 21–23 UTC | BM4 | 14 % | −32 % | 0,90 | 6/8 |
| Long 21–23 UTC | BT12 | −15 % | −78 % | −0,90 | 2/8 |
| Long 21–23 UTC, nur Tage mit hoher Vola | V3 | 15 % | −17 % | 1,12 | 7/8 |
| Long nur Wochenende | V3 | 15 % | −44 % | 0,63 | 7/8 |
| SMA50 long | BT12 | 51 % | −58 % | 1,18 | 7/8 |
| SMA50 long, Vola-Ziel 50 % | BT12 | 61 % | −57 % | 1,31 | 6/8 |
| Donchian 55/20 long | BT12 | 33 % | −39 % | 0,98 | 5/8 |
| Kaufen+Halten (Perp, mit Funding) | BT12 | 31 % | −79 % | 0,75 | 5/8 |

## 3. Frühere Überlebende neu geprüft (r555)

- **CME-Wochenende mitgehen** (408 Wochenenden):
  - Ziel 1R: PF 1,36. Ziel 2R: 1,34. Ziel 3R: 1,39 (V3).
  - Mit Taker-Kosten PF 1,23–1,29.
  - Zufallskontrolle: Rang 96 %.
  - Beide Richtungen tragen bei.
  - 2025 schwach (PF 0,76 bei 2R).
- **Ichimoku 1D nur Long:** CAGR 40 %, MaxDD −38 %. Die Short-Seite verliert.
- **Wochenend-Sprung > 2 Sigma mitgehen:** tot (PF 0,90–0,92).

## 4. Der Bot (r556) und seine Prüfung (r557–r559)

| | CAGR | MaxDD | Sharpe | Monate plus | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T (V3) | 45 % | −46 % | 1,22 | 39 % | +149 | +213 | +13 | −36 | +99 | +82 | −16 | +8 |
| W (V3) | 15 % | −37 % | 0,64 | 59 % | −1 | +1 | +28 | +51 | +21 | +48 | −13 | −0 |
| U (V3) | 18 % | −29 % | 1,11 | 62 % | +36 | +56 | +39 | −22 | +13 | +32 | +21 | −10 |
| **BOT T+W+U (V3)** | **93 %** | **−39 %** | **1,49** | 56 % | +225 | +373 | +93 | −24 | +160 | +247 | −12 | −4 |
| BOT T+W (Binance-Taker) | 56 % | −41 % | 1,15 | 50 % | +129 | +191 | +34 | −8 | +122 | +151 | −31 | +2 |

- **Korrelationen der Tagesrenditen:** T/W 0,15, T/U 0,21, W/U 0,00. Die Bausteine ergänzen sich wirklich.
- **Hälften** (V3): 2019–22 CAGR 118 %, 2023–26 CAGR 70 %. Die letzten 12 Monate: +13 %.
- **Doppelte Kosten:** T+W+U (6 Bp) kommt noch auf 69 %/J. T+W (24 Bp) noch auf 44 %/J. U stirbt bei 24 Bp.
- **Gewichte:** T, W und U je 0,5 / 1 / 1,5, ergibt 36 Mischungen. Alle sind positiv, Sharpe 0,98–1,52. Es wurde nichts ausgewählt; der Bot nutzt 1/1/1.
- **Short-Varianten des Trends** (r558): verschieben nur die guten Jahre (2022 und 2026 besser, 2023–24 schlechter). Der Sharpe sinkt von 1,49 auf 1,21–1,26. Deshalb bleibt es bei nur Long.
- **Funding-Carry in flachen Phasen:** schadet (siehe oben).

## 5. Die Geldfrage: 500 € Start, 2.000–3.000 € im Monat

**Jeden Monat mit 500 € neu starten und den Gewinn auszahlen** (Bot T+W+U, V3, 94 Monate):

| Hebel | Ø Gewinn/Monat | Median | Monate mit Auszahlung | Monate ≥ 2.000 € | Totalverlust-Monate |
|---|---|---|---|---|---|
| 1 | +34 € | +4 € | 56 % | 0 | 0 |
| 3 | +109 € | −4 € | 48 % | 0 | 0 |
| 5 | +184 € | −48 € | 44 % | 3 | 0 |
| 10 | +291 € | −213 € | 31 % | 6 | 6 |

**Kapitalbedarf für 2.000 / 3.000 € im Monatsmittel:**

| | 2.000 €/Monat | 3.000 €/Monat | Monate, die das Ziel erreichen |
|---|---|---|---|
| Backtest T+W+U (V3) | ~29.000 € | ~44.000 € | 37 % |
| Realistisch (halbe Rückrechnung) | ~58.000 € | ~87.000 € | 37 % |
| Backtest T+W (Binance-Taker) | ~42.000 € | ~63.000 € | 33 % |
| Realistisch T+W (Binance) | ~84.000 € | ~126.000 € | 33 % |

**Zinseszins ab 500 € ohne Entnahme** (Backtest V3, Hebel 1): Kontostand zu jedem Jahresende 2019–2026: 1.623 / 7.676 / 14.828 / 11.218 / 29.145 / 101.081 / 89.172 / 85.244 €. Das ging nur, weil BTC von 3.700 $ auf 78.000 $ gestiegen ist. 2025–26 ist das Konto geschrumpft. Bei halber Rendite (~44 %/Jahr) dauert es ~13 Jahre bis zum Kapital für 2.000 €/Monat.

## 6. Bot-Code

`backtest/mt5_bots/5_btc_bot/` (Vantage MT5):
- `strategy.py` ist gegen den Backtest geprüft: Das Trend-Ziel ist auf allen 2.861 Tagen identisch.
- `bot.py` bringt mit:
  - Demo-Schutz;
  - Gesamthebel-Grenze;
  - Margen-Prüfung;
  - Tagesverlust-Stopp 15 %;
  - kein Handel, solange der Serverzeit-Versatz unbekannt ist;
  - U wird ausgelassen, wenn der Spread über 4 Bp liegt.
- `LIESMICH.txt` enthält die Prüfliste.
- Getestet ist der Bot nur mit einem nachgebauten MT5-Modul auf echten Kursen. Im echten MT5 ist er noch nicht gelaufen, deshalb **erst Demo**.

**Vor Echtgeld unbedingt im Demo messen:**
1. BTC-Spread um 21–23 UTC, also zur Rollover-Zeit des Brokers, und am Sonntag um 18:00 New York.
2. Swap bzw. Funding bei BTCUSD.
3. Mindest-Lot 0,01 BTC. Unter ~1.500–2.000 € lassen sich die Bausteine nicht sauber abbilden.
4. Für EU-Privatkunden ist Krypto-Hebel oft auf 2:1 begrenzt.

## 7. Eigene Fehler in dieser Runde (ehrlich)

1. **Download-Skript v1:** Der DataFrame wurde aus Series mit neuem Index gebaut, dadurch waren alle Werte NaN. Bemerkt, bevor irgendetwas getestet wurde. Behoben mit `.to_numpy()`.
2. **r554 v1:** Die Uhrzeit-Masken waren um eine Stunde verschoben. „21–23“ war in Wahrheit 22–24, und das sah schlecht aus. Korrigiert über `halte()` in btc_lib.
3. **Bot-Rauchtest:** Ohne frischen Tick hätte der Bot still mit Serverzeit = UTC gerechnet und damit 2–3 Stunden falsch getaktet. Jetzt handelt er erst, wenn der Versatz bekannt ist (oder fest eingetragen).
