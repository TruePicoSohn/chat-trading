# Crabel mit Signal auf 5/15/30m-Kerzenschluss statt 1m (fuer laengere TradingView-Tests)
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht"); import numpy as np, pandas as pd, markt, lib, scalp
from trend5 import trend_minute
GR = pd.Timestamp("2024-01-01").value // 10**9
for m, von, bis, stopart in (("MGC", 0, 14*60, "seite"), ("MCL", 8*60, 12*60, "mitte")):
    tick, pv = markt.SPEC[m]; d = markt.lade(m); d["t_close"] = d.t + 60
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    tg = d[d.nymin < 16*60+10].groupby("tag").agg(H=("h", "max"), L=("l", "min")); rng = tg.H - tg.L
    eng = (rng == rng.rolling(7).min()) | ((tg.H < tg.H.shift()) & (tg.L > tg.L.shift()))
    lv = pd.concat([tg.shift(), eng.shift().rename("e")], axis=1).dropna(); lv = lv[lv.e.astype(bool)][["H", "L"]]
    trm = trend_minute(m)
    for n in (1, 5, 15, 30):
        k = d if n == 1 else lib.kerzen(d, n).rename(columns={"tc": "t_close"})
        x = k[(k.nymin >= von) & (k.nymin < bis)].join(lv, on="tag", how="inner")
        x = x[(x.c > x.H) | (x.c < x.L)].groupby("tag").head(1); x = x.assign(dir=np.where(x.c > x.H, 1, -1))
        ref = np.where(x.dir == 1, x.L, x.H) if stopart == "seite" else (x.H + x.L) / 2
        st = np.abs(x.c - ref) + 2 * tick
        ok = x.dir.to_numpy() * trm.reindex(x.t_close.to_numpy(), method="ffill").to_numpy() >= 3
        a = pd.DataFrame({"t": x.t_close.to_numpy(np.int64), "dir": x.dir.to_numpy(), "typ": 0, "px": 0.0, "stop": st, "ziel": 2 * st, "bis": 0})[ok]
        a = a[a.stop >= 3 * (2 * tick * pv + 1.24) / pv]
        tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24); y = tr.t_ein < GR
        yy = pd.to_datetime(tr.t_ein, unit="s").dt.year; z = tr[yy >= 2025]
        print(f"   ab 2025: n={len(z)} WR={(z.R>0).mean():.2f} PF={scalp.pf(z.R):.2f} | je Jahr " + " ".join(f"{j}:{scalp.pf(tr.R[yy==j]):.2f}" for j in range(2021,2027)))
        print(f"{m} Signal auf {n:2d}m: n={len(tr)} WR={(tr.R>0).mean():.2f} PF={scalp.pf(tr.R):.2f} IS={scalp.pf(tr.R[y]):.2f} OOS={scalp.pf(tr.R[~y]):.2f}", flush=True)
