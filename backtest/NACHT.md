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
