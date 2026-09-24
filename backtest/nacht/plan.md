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
r6/r7: realistisch (ganze Kt): Crabel Gold+Oel Lucid 1000$ max10Kt: 90% bestanden, 10% geplatzt, 89% Auszahlung, 4.746$/Konto, WR 61%.
    COMEX-ORB nur an engen Tagen (NR7/Innenstab) + Trend>=5: PF 2.22 (n=45), Trend>=3: 1.89 (n=64). Thema: Vola-Kontraktion + Trend.
r8: Crabel mit anderen Trendfiltern (Tages-SMA50, 20-Tage-Momentum, 4h-EMA50) -> Robustheit
r8: Crabel robust gegen Trendfilter-Wahl: alle 12 Filter-Varianten je Markt PF>1 (Gold 1.34-2.50, Oel 1.09-1.76), selbst ohne Filter 1.17-1.34.
r9: Portfolio Crabel Gold+Oel + COMEX-ORB enge Tage (Trend>=3) Prop-Sim
r10: enger = besser (Gold Spanne<0.6xATR20: WR 75% PF 3.48 n=67; NR7|Inside|<0.6ATR: n=120 WR 68% PF 2.70 IS/OOS 2.69/2.70). 2. Tag: mehr Trades, PF ~1.6-1.8.
r11: Prop-Sim mit erweiterten Crabel-Varianten
r11: Erweiterungen (breitere Enge-Def., 2. Tag) verbessern Prop NICHT (beste: 91%/9%/2.824$ bei 750 Lucid; mit 2. Tag schlechter). -> Original (NR7|Inside) bleibt.
Naechste Ideen (niedrige Prio): Korb-Stop 2 ATR/Vola-Filter; Crabel auf weiteren Rohstoffen (Daten noetig, kostet -> nur mit Freigabe)
r12/r13: enger Vortag hilft auch Fib (1.25->1.66) und ORB (1.60->2.22), Korb eher an weiten Tagen. Paket Crabel G+O + ORB eng + Fib eng, 500$ Lucid: 97% bestanden, 3% geplatzt, 96% Auszahlung, 5.233$/Konto; MFFU 87/3/85%/3.054$.
r14: Paket mit nur 1 Gold-Position gleichzeitig (Crabel>ORB>Fib): 221 Gold-Trades PF 1.89; Lucid 500$: 95%/5%/91%/4.039$, 750$: 91%/9%/89%/5.336$. Bestaetigt.
