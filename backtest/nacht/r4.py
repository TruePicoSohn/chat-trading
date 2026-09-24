# Runde 4: Crabel (NR7/Inside/NR4) + symmetrischer Trend auf allen 4 Maerkten, Varianten
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht"); import numpy as np, pandas as pd, itertools, markt, lib, scalp
from trend5 import trend_minute
GR = pd.Timestamp("2024-01-01").value // 10**9
def auftr(t, dr, st, zi): return pd.DataFrame({"t": np.asarray(t, np.int64), "dir": np.asarray(dr, int), "typ": 0, "px": 0.0, "stop": st, "ziel": zi, "bis": 0})
rows = []; TR = {}
for m in ("MGC", "MCL", "MNQ", "ES"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m); d["t_close"] = d.t + 60
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    trd = trend_minute(m)
    tg = d[d.nymin < 16*60+10].groupby("tag").agg(H=("h", "max"), L=("l", "min")); rng = tg.H - tg.L
    flags = pd.DataFrame({"nr7": rng == rng.rolling(7).min(), "nr4": rng == rng.rolling(4).min(), "inside": (tg.H < tg.H.shift()) & (tg.L > tg.L.shift())})
    flags["nr7|inside"] = flags.nr7 | flags.inside
    vor = pd.concat([tg.shift(), flags.shift()], axis=1).dropna()
    for filt, (von, bis), stopart in itertools.product(("nr7", "inside", "nr7|inside", "nr4"), ((3*60, 12*60), (8*60, 12*60), (0, 14*60)), ("seite", "mitte")):
        lv = vor[vor[filt].astype(bool)][["H", "L"]]
        x = d[(d.nymin >= von) & (d.nymin < bis)].join(lv, on="tag", how="inner")
        x = x[(x.c > x.H) | (x.c < x.L)].groupby("tag").head(1); x = x.assign(dir=np.where(x.c > x.H, 1, -1))
        ref = np.where(x.dir == 1, x.L, x.H) if stopart == "seite" else (x.H + x.L) / 2
        st = np.abs(x.c - ref) + 2 * tick
        tt = trd.reindex(x.t_close.to_numpy()).to_numpy()
        for ab, zm in itertools.product((0, 1, 3, 5), (0, 1, 2)):
            a = auftr(x.t_close, x.dir, st, zm * st if zm else np.zeros(len(x)))
            keep = (a.stop >= 3 * (2 * tick * pv + 1.24) / pv) & ((a.dir.to_numpy() * tt >= ab) if ab else True)
            tr = lib.backtest(SA, a[keep], tick=tick, pv=pv, fee=1.24)
            if len(tr) < 30: continue
            y = tr.t_ein < GR; key = (m, filt, f"{von//60}-{bis//60}", stopart, ab, zm)
            rows.append(dict(markt=m, filt=filt, fenster=key[2], stop=stopart, trend=ab, ziel=zm, n=len(tr), wr=(tr.R > 0).mean(),
                             pf=scalp.pf(tr.R), IS=scalp.pf(tr.R[y]), OOS=scalp.pf(tr.R[~y]), sumR=tr.R.sum()))
            TR[key] = tr[["t_ein", "t_aus", "dir", "R"]]
    print(m, "fertig", flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r4.pkl"); pd.to_pickle(TR, "nacht/r4_tr.pkl")
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 100)
for m in e.markt.unique():
    x = e[e.markt == m]
    print(f"\n{m}: {len(x)} Var., PF>1 {(x.pf>1).mean():.2f}, Median-PF je Trendschwelle", x.groupby("trend").pf.median().round(2).to_dict())
    print(x[(x.IS > 1.2) & (x.OOS > 1.2)].sort_values("pf", ascending=False).head(12).round(2).to_string(index=False))
