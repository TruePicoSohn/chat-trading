# r884a: RTH-Kerzen 1/5/15/60 Min mit Delta, Volumen, Grossauftrags-Netto (Prints >= 10) aus MNQ-Ticks (Hauptkontrakt). Aufruf: cd backtest/nacht && python3 r884a_kerzen.py
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/btc"); from lesen import lies
NS = 10**9; OUT = {1: [], 5: [], 15: [], 60: []}
for f in sorted(glob.glob("/home/user/btc/databento/MNQ_trades/20*/*.parquet")):
    tag = pd.Timestamp(f[-18:-8])
    if tag.day_of_week >= 5: continue
    a = (tag + pd.Timedelta(hours=9, minutes=30)).tz_localize("America/New_York").tz_convert("UTC").value; b = a + 390 * 60 * NS
    d = lies(f); d = d.to_pandas() if hasattr(d, "to_pandas") else d; d = d[(d.t >= a) & (d.t < b)]
    if len(d) < 10000: continue
    d = d[d.inst == d.groupby("inst")["size"].sum().idxmax()]
    sg = np.where(d.side.values == "B", 1.0, np.where(d.side.values == "A", -1.0, 0.0)); s = d["size"].values.astype(float); p = d.price.values; mn = (d.t.values - a) // (60 * NS)
    for tf in OUT:
        k = (mn // tf).astype(int)
        df = pd.DataFrame({"k": k, "p": p, "s": s, "sd": s * sg, "big": np.where(s >= 10, s * sg, 0.0), "pv": p * s})
        g = df.groupby("k").agg(o=("p", "first"), h=("p", "max"), l=("p", "min"), c=("p", "last"), v=("s", "sum"), delta=("sd", "sum"), big=("big", "sum"), pv=("pv", "sum"))
        g["tag"] = tag; g["m"] = g.index * tf; OUT[tf].append(g.reset_index(drop=True))
for tf, L in OUT.items():
    X = pd.concat(L, ignore_index=True); X.to_parquet(f"r884_mnq_{tf}m.parquet"); print(tf, len(X), X.tag.nunique())
