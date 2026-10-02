# Runde 291a: MNQ-Ticks (Databento trades, side B = Kaeufer-Aggressor, A = Verkaeufer) -> 1m-Kerzen mit Kauf-/Verkaufsvolumen (Delta). 09:14-16:15 NY.
import glob, os, numpy as np, pandas as pd
out = []
for f in sorted(glob.glob("daten/ticks_MNQ/trades/*.parquet")):
    dt = os.path.basename(f)[:10]; teile = [pd.read_parquet(f, columns=["price", "size", "side", "t"])]
    f2 = f"daten/ticks_MNQ/trades_nachmittag/{dt}.parquet"
    if os.path.exists(f2): teile.append(pd.read_parquet(f2, columns=["price", "size", "side", "t"]))
    x = pd.concat(teile).sort_values("t", kind="stable"); x["m"] = x.t // 60000
    x["buy"] = np.where(x.side == "B", x["size"], 0); x["sell"] = np.where(x.side == "A", x["size"], 0)
    g = x.groupby("m").agg(o=("price", "first"), h=("price", "max"), l=("price", "min"), c=("price", "last"), v=("size", "sum"), buy=("buy", "sum"), sell=("sell", "sum"))
    g["dt"] = dt; out.append(g)
B = pd.concat(out).reset_index(); B["t"] = B.m * 60; B.drop(columns="m").to_parquet("daten/mnq_1m_delta.parquet")
print(len(B), B.dt.nunique(), "Tage", B.dt.min(), B.dt.max(), "Nachmittag ab", sorted({os.path.basename(f)[:10] for f in glob.glob("daten/ticks_MNQ/trades_nachmittag/*")})[0])
