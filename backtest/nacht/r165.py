# Runde 165: Kapitulation + "duenner Markt" (Verkaufsanteil der Taker im 60-Min-Absturz <= 0,555 = Median 2019-22, VORHER festgelegt).
# Je Jahr auf BTC/ETH/SOL (Binance) und auf CME MBT (Verkaufsanteil aus echten Tick-Aggressoren), Vergleich mit allen Kapitulationen.
import sys; sys.path.insert(0, "nacht"); sys.path.insert(0, ".")
import numpy as np, pandas as pd, r158
E = pd.read_pickle("nacht/r164.pkl"); pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
for mk, g in E.groupby("markt"):
    for nm, x in (("alle Kapitulationen", g), ("nur duenner Markt   ", g[g.verkaufsanteil <= 0.555])):
        print(f"{mk[:3]} {nm}: n={len(x):4d} Ø {x.bp.mean():+6.1f} Bp PF {pf(x.bp.to_numpy()):.2f} Treffer {(x.bp > 0).mean():.0%} | " + " ".join(f"{y}:{x[x.jahr == y].bp.mean():+.0f}" for y in sorted(x.jahr.unique())))
M = r158.mbt(); z, v, s = r158.merkmale(M); lc = np.log(M.c.to_numpy()); o = np.log(M.o.to_numpy())
sell = ((M.v.rolling(60).sum() - M.d.rolling(60).sum()) / 2 / M.v.rolling(60).sum().replace(0, np.nan)).to_numpy()
T = pd.read_pickle("nacht/r161_mbt.pkl"); T["m"] = ((T.zeit - pd.Timestamp("1970-01-01")) // pd.Timedelta(minutes=1)).astype("int64") - 1
T["sell"] = pd.Series(sell, index=M.index).reindex(T.m).to_numpy()
for nm, x in (("alle", T), ("duenner Markt", T[T.sell <= 0.555]), ("starker Verkaufsdruck", T[T.sell > 0.555])):
    print(f"MBT tick-genau {nm:22s}: n={len(x)} Ø {x.usd.mean():+.2f} $ PF {pf(x.usd.to_numpy()):.2f} | " + " ".join(f"{y}: PF {pf(g.usd.to_numpy()):.2f} ({len(g)})" for y, g in x.groupby(x.zeit.dt.year)))
