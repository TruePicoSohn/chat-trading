# Runde 301b: Detailpruefung der Tages-Kandidaten aus r301 (Ichimoku, Keltner, Bollinger-Squeeze) - je Jahr, Rueckgang, Trades, vs. Kaufen-und-Halten.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r301.py").read(); exec(src.split("rows = []")[0])
x = b.resample("1D").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), buy=("buy", "sum"), sell=("sell", "sum")).dropna()
R, F = regeln(x); ret = np.log(x.c).diff().fillna(0).to_numpy() * 1e4; trend = np.sign(x.c.to_numpy() - SMA200.reindex(x.index).to_numpy()); jahr = x.index.year
bh = pd.Series(ret, index=jahr).groupby(level=0).sum() / 100; print("Kaufen und Halten je Jahr (%):", bh.round(0).to_dict())
for rn in ("Ichimoku Wolke+TK", "Keltner-Ausbruch 2 ATR", "Bollinger-Squeeze-Ausbruch", "CCI 20 Momentum"):
    for fn in ("kein", "SMA200-Richtung", "Chop<50"):
        pr = np.nan_to_num(np.asarray(R[rn], float))
        pr = np.where(np.sign(pr) == trend, pr, 0) if fn == "SMA200-Richtung" else pr * F[fn]
        for modus, kost, sw in (("Long Binance", 20, 0), ("L/S Vantage", 8, 1.9)):
            p = np.clip(pr, 0, None) if modus.startswith("Long") else pr; ps = np.r_[0, p[:-1]]
            r = ps * ret - np.abs(np.diff(np.r_[0, ps])) * kost / 2 - np.where(ps > 0, sw, 0); eq = np.cumsum(r) / 100
            tr = int(np.abs(np.diff(ps)).sum() / 2); jj = pd.Series(r, index=jahr).groupby(level=0).sum() / 100
            print(f"{rn:28s} {fn:16s} {modus:12s} | Trades {tr:3d} ({tr / 5:.0f}/Jahr) | Summe {eq[-1]:+5.0f} % | max. Rueckgang {(eq - np.maximum.accumulate(eq)).min():5.0f} % | je Jahr {jj.round(0).astype(int).to_dict()}")
