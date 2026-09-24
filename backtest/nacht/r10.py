# Runde 10: Crabel-Erweiterungen auf Gold/Oel (Trend 5-Signal>=3, Stop andere Seite, 2R):
#  Enge-Definition (NR7|Inside, Spanne < k x ATR20, zwei Innenstaebe), Einstieg auch am 2. Tag, Zeitfenster
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht"); import numpy as np, pandas as pd, itertools, markt, lib, scalp
from trend5 import trend_minute
GR = pd.Timestamp("2024-01-01").value // 10**9
for m, (von, bis) in (("MGC", (0, 14*60)), ("MCL", (8*60, 12*60))):
    tick, pv = markt.SPEC[m]; d = markt.lade(m); d["t_close"] = d.t + 60
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    tg = d[d.nymin < 16*60+10].groupby("tag").agg(H=("h", "max"), L=("l", "min")); rng = tg.H - tg.L; atr20 = rng.rolling(20).mean()
    ins = (tg.H < tg.H.shift()) & (tg.L > tg.L.shift())
    DEF = {"NR7|Inside": (rng == rng.rolling(7).min()) | ins, "Spanne<0.6xATR20": rng < 0.6 * atr20, "Spanne<0.75xATR20": rng < 0.75 * atr20,
           "2 Innenstaebe": ins & ins.shift(), "NR7|Inside|<0.6ATR": (rng == rng.rolling(7).min()) | ins | (rng < 0.6 * atr20)}
    trm = trend_minute(m)
    tags = np.array(sorted(tg.index))
    for nm, flag in DEF.items():
        for tage2 in (False, True):
            lv = pd.concat([tg[["H", "L"]].shift(), flag.shift().rename("f")], axis=1).dropna()
            lv = lv[lv.f.astype(bool)][["H", "L"]]
            if tage2:   # Spanne gilt auch am Folgetag, wenn am 1. Tag kein Ausbruch (vereinfachend: Folgetag nutzt dieselbe Spanne)
                nxt = pd.Series(tags[1:], index=tags[:-1]); lv2 = lv.copy(); lv2.index = nxt.reindex(lv.index).to_numpy(); lv2 = lv2[~pd.isna(lv2.index)]
                lv = pd.concat([lv.assign(tagn=1), lv2.assign(tagn=2)])
            else: lv = lv.assign(tagn=1)
            x = d[(d.nymin >= von) & (d.nymin < bis)].merge(lv, left_on="tag", right_index=True, how="inner")
            x = x[(x.c > x.H) | (x.c < x.L)].sort_values(["tagn", "t"]).groupby(["tag"]).head(1)
            x = x.assign(dir=np.where(x.c > x.H, 1, -1)); st = np.abs(x.c - np.where(x.dir == 1, x.L, x.H)) + 2 * tick
            ok = x.dir.to_numpy() * trm.reindex(x.t_close.to_numpy()).to_numpy() >= 3
            a = pd.DataFrame({"t": x.t_close.to_numpy(np.int64), "dir": x.dir.to_numpy(), "typ": 0, "px": 0.0, "stop": st, "ziel": 2 * st, "bis": 0})[ok]
            a = a[a.stop >= 3 * (2 * tick * pv + 1.24) / pv]
            tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24); y = tr.t_ein < GR
            print(f"{m} {nm:20s} {'+2.Tag' if tage2 else '      '} n={len(tr):4d} WR={(tr.R>0).mean():.2f} PF={scalp.pf(tr.R):.2f} IS={scalp.pf(tr.R[y]):.2f} OOS={scalp.pf(tr.R[~y]):.2f} sumR={tr.R.sum():.1f}", flush=True)
