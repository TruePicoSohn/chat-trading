# r868c (Fehlerpruefung zu r868): BTC-TREND nach Marktwert mit Sa/So als EIGENE FTMO-Tage (r868 hatte sie auf Montag gelegt). EIN 100K-Konto, Scaling an.
# Aufruf: cd backtest/nacht && python3 r868c_wochenende.py
import glob, zipfile, numpy as np, pandas as pd
s9 = open("r869c_risiko.py").read(); exec(s9[:s9.index("V = [")]); LOG.clear()             # T, orb, l20, C, konto(...,'C0'), lauf
src68 = open("r868_trend_korrektur.py").read(); a = src68.index("T_ = []"); b = src68.index("mtm = pd.Series(pnl, index=D.index)") + len("mtm = pd.Series(pnl, index=D.index)")
exec(src68[a:b])                                                                              # mtm: Trend-Tagesergebnis nach Marktwert, alle Kalendertage
basis = (T.y + orb + l20)
for anteil in (0.0, 0.5, 1.0):                                                                # Trend 0 / 10 / 20 % Nennwert
    tage = basis.index.union(mtm.index[(mtm.index >= "2021-01-01") & (mtm.index <= basis.index.max())])
    y_ = basis.reindex(tage).fillna(0) + anteil * mtm.reindex(tage).fillna(0); c_ = C.reindex(tage).fillna(0)
    globals().update(Y=y_, C=c_, dt=tage)                                                      # lauf() nutzt Y, C, dt
    x = y_[y_.index >= "2021-01-01"]; e = x.cumsum()
    q(f"\nTREND {20 * anteil:.0f} % (Wochenende eigene Tage): {x.groupby(x.index.to_period('M')).sum().mean():+,.0f} $/Monat je 100K | groesster Rueckgang {(e - e.cummax()).min():+,.0f} | schlimmster Tag inkl. offen {(x + c_[x.index].clip(upper=0)).min():+,.0f}")
    for von, bis, zn in (("2021-01-01", "2026-12-31", "NORMAL 21-26"), ("2025-01-01", "2026-12-31", "STARK 25-26")):
        E = lauf(von, bis, "C0", n=1000)
        q(f"  {zn}: Auszahlung J1 {E.j1.median():5,.0f} J2 {E.j2.median():6,.0f} $/Mon | 4 J. {E.summe.median() / 48:6,.0f} $/Mon | 1. Auszahlung Monat {E.erste.median():.0f} | Konto verloren {(E.verl > 0).mean():4.0%}")
open("r868c_log.txt", "w").write("\n".join(LOG) + "\n")
