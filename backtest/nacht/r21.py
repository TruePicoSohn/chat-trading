# Runde 21: jedes Swing-Hoch/-Tief auf 1m: Limit bei 0,79-Ruecksetzer, Stop 0,88, Ziel 0 (altes Extrem). 4 Maerkte.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht"); import numpy as np, pandas as pd, itertools, markt, lib, scalp, strat2
from trend5 import trend_minute
GR = pd.Timestamp("2024-01-01").value // 10**9
rows = []
for m in ("MGC", "MCL", "MNQ", "ES"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m)
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    K = lib.kerzen(d, 1); A = lib.atr(K, 14); trm = trend_minute(m)
    minst = 3 * (2 * tick * pv + 1.24) / pv
    for n, matr, fen in itertools.product((3, 5, 10), (4, 8, 15), ("alle", "lon+ny")):
        a = strat2.fibonacci(K, A, 0.79, 0.88, "0", fen, min_atr=matr, n=n, gueltig=60, puf=0.0)
        if a.empty: continue
        a = a[a.stop >= minst]
        tt = trm.reindex(a.t.to_numpy(), method="ffill").to_numpy()
        for tf in (0, 3):
            aa = a if not tf else a[a.dir.to_numpy() * tt >= tf]
            tr = lib.backtest(SA, aa, tick=tick, pv=pv, fee=1.24)
            if len(tr) < 40: continue
            y = tr.t_ein < GR
            rows.append(dict(markt=m, pivot=n, min_atr=matr, fenster=fen, trend=tf, n=len(tr), proMon=len(tr)/60, wr=(tr.R > 0).mean(),
                             pf=scalp.pf(tr.R), IS=scalp.pf(tr.R[y]), OOS=scalp.pf(tr.R[~y]), avgR=tr.R.mean(), dauer=((tr.t_aus - tr.t_ein)/60).median()))
        print(m, n, matr, fen, "ok", flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r21.pkl"); pd.set_option("display.width", 220); pd.set_option("display.max_rows", 120)
print("Median-PF je Markt:", e.groupby("markt").pf.median().round(2).to_dict(), "| Anteil PF>1:", round((e.pf > 1).mean(), 2))
print(e.sort_values("pf", ascending=False).head(20).round(2).to_string(index=False))
