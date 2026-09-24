# Nacht-Forschung (Stand wird fortgeschrieben)
Regeln: kein Pine, sparsam, Ergebnisse -> nacht/ergebnis_*.txt, Bericht -> repo backtest/NACHT.md
Queue:
1 [x] Zeit/Kalender: Intraday-Momentum (1. vs letzte 30 min), Nacht vs Tag, Monatswechsel, Wochentag, Pre-FOMC  (alle 4 Maerkte)
2 [x] Ausbrueche: Crabel NR7/Inside-Day, Williams Vola-Ausbruch, Asien-Spanne -> London   (+Trendfilter bei Gold)
3 [ ] Gewinner in Prop-Sim + Kombi mit Fib+Korb
4 [ ] weitere Ideen aus Netz (z. B. Gold/US-Zins, Wochenend-Effekt, Vola-Regime-Filter fuer Korb)
Ergebnisse: r1 Kalender: Gold nichts; MNQ/ES Montag long t~3.3 aber erst seit 2023; Pre-FOMC MNQ/ES t~2 (n=40).
r2: Crabel inside/NR7 + Trend>=3 auf MGC PF~2, WR~70%, IS~1.9/OOS~2.1 (n~67). -> r4 vertieft (alle Maerkte, Varianten)
r4: Crabel+Trend: MGC 97% der 288 Var. PF>1, Median-PF steigt mit Trend (0:1.16 1:1.39 3:1.61 5:1.92). MCL auch (79%, NR7 8-12 Trend5 PF~2.2).
    MNQ/ES versagen (27%/8%). -> r5: Crabel MGC (nr7|inside, 0-14, Stop Seite, Trend>=3, 2R) + MCL (nr7|inside 8-12 Mitte Trend>=3 2R) in Kombi + Prop-Sim
r5: Crabel+Fib+Korb (MGC) + Crabel MCL: n=1832 PF 1.26 +146R DD 13.4R, jedes Jahr + ; Lucid 250$: 65% bestanden, 58% Auszahlung, 2.416$/Konto (Fib+Korb: 57%/48%/2.234)
    nur Crabel MGC+MCL: WR 61% PF 2.19 DD 4.5R, aber nur 3.5 Trades/Monat -> r6: echte ganze Kontrakte + Auslassen wenn 1 Kt > Risiko, hoehere Risiken fuer Crabel-only
