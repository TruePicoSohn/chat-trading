# Runde 8: Crabel mit einfachen Trendfiltern statt 5-Signal-Trend (Robustheit), Gold und Oel
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht"); import numpy as np, pandas as pd, itertools, markt, lib, scalp
from trend5 import trend_minute
GR = pd.Timestamp("2024-01-01").value // 10**9
for m in ("MGC", "MCL"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m); d["t_close"] = d.t + 60
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    tg = d[d.nymin < 16*60+10].groupby("tag").agg(H=("h", "max"), L=("l", "min"), C=("c", "last")); rng = tg.H - tg.L
    eng = ((rng == rng.rolling(7).min()) | ((tg.H < tg.H.shift()) & (tg.L > tg.L.shift())))
    F = {"5-Signal>=3": None, "Tag SMA50": np.sign(tg.C - tg.C.rolling(50).mean()), "Tag SMA20": np.sign(tg.C - tg.C.rolling(20).mean()),
         "20-Tage-Momentum": np.sign(tg.C - tg.C.shift(20)), "kein Filter": pd.Series(0, index=tg.index)}
    k4 = lib.kerzen(d, 240); e4 = k4.c.ewm(span=50, adjust=False).mean(); t4 = pd.Series(np.where(k4.c > e4, 1, -1), index=k4.tc)
    vor = pd.concat([tg[["H", "L"]].shift(), eng.shift().rename("eng")], axis=1).dropna(); lv = vor[vor.eng.astype(bool)][["H", "L"]]
    for von, bis in ((0, 14*60), (8*60, 12*60)):
        x = d[(d.nymin >= von) & (d.nymin < bis)].join(lv, on="tag", how="inner")
        x = x[(x.c > x.H) | (x.c < x.L)].groupby("tag").head(1); x = x.assign(dir=np.where(x.c > x.H, 1, -1))
        st = np.abs(x.c - np.where(x.dir == 1, x.L, x.H)) + 2 * tick
        trd = trend_minute(m).reindex(x.t_close.to_numpy()).to_numpy()
        i4 = np.searchsorted(t4.index.to_numpy(), x.t_close.to_numpy(), side="right") - 1; tr4 = t4.to_numpy()[np.clip(i4, 0, None)]
        for fn, f in list(F.items()) + [("4h EMA50", None)]:
            if fn == "5-Signal>=3": ok = x.dir.to_numpy() * trd >= 3
            elif fn == "4h EMA50": ok = x.dir.to_numpy() == tr4
            elif fn == "kein Filter": ok = np.ones(len(x), bool)
            else: ok = x.dir.to_numpy() == f.shift().reindex(x.tag.to_numpy()).to_numpy()     # Vortageswert
            a = pd.DataFrame({"t": x.t_close.to_numpy(np.int64), "dir": x.dir.to_numpy(), "typ": 0, "px": 0.0, "stop": st, "ziel": 2 * st, "bis": 0})[ok]
            a = a[a.stop >= 3 * (2 * tick * pv + 1.24) / pv]
            tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24); y = tr.t_ein < GR
            print(f"{m} {von//60:02d}-{bis//60:02d} {fn:18s} n={len(tr):4d} WR={(tr.R>0).mean():.2f} PF={scalp.pf(tr.R):.2f} IS={scalp.pf(tr.R[y]):.2f} OOS={scalp.pf(tr.R[~y]):.2f}", flush=True)
