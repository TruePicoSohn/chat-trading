#!/usr/bin/env python3
# r788a: einheitliche 5-Min-Kerzen + Tageskerzen fuer MNQ(NQ), Gold, BTC -> Scratchpad r788_<markt>_5m.parquet / _tag.parquet
import sys, glob, zipfile, io, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/btc"); from lesen import histdata_echt_utc
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
def zu5(t, o, h, l, c, v):
    k = t // 300 * 300; df = pd.DataFrame({"k": k, "o": o, "h": h, "l": l, "c": c, "v": v}).groupby("k")
    return pd.DataFrame({"t": df.o.first().index.values, "o": df.o.first().values, "h": df.h.max().values, "l": df.l.min().values, "c": df.c.last().values, "v": df.v.sum().values})
# NQ
d = pd.read_parquet("backtest/daten/nq_1m_db.parquet", columns=["t", "o_adj", "h_adj", "l_adj", "c_adj", "v"]).sort_values("t")
N5 = zu5(d.t.values.astype(np.int64), d.o_adj.values, d.h_adj.values, d.l_adj.values, d.c_adj.values, d.v.values.astype(float)); N5.to_parquet(SP + "r788_NQ_5m.parquet"); print("NQ", len(N5)); del d
# Gold (5 s, Mitte, Zeit korrigiert)
Z = np.load(SP + "gold5s.npz"); t = (histdata_echt_utc(Z["t"].astype(np.int64) * 1000) // 1000).astype(np.int64); q = Z["q"]; n = Z["n"]
o, h, l, c = [(q[:, i].astype(np.float64) + q[:, i + 4]) / 2 for i in range(4)]; del q, Z
s = np.argsort(t, kind="stable"); G5 = zu5(t[s], o[s], h[s], l[s], c[s], n[s].astype(float)); G5.to_parquet(SP + "r788_GOLD_5m.parquet"); print("GOLD", len(G5)); del t, o, h, l, c, n
# BTC (Binance 1m, Zeit ms oder us)
T = []
for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/*.zip")):
    z = zipfile.ZipFile(f); x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 5])
    x = x[pd.to_numeric(x[0], errors="coerce").notna()].astype(float); ts = x[0].values; ts = np.where(ts > 1e14, ts / 1e6, ts / 1e3).astype(np.int64)
    T.append(pd.DataFrame({"t": ts, "o": x[1].values, "h": x[2].values, "l": x[3].values, "c": x[4].values, "v": x[5].values}))
B = pd.concat(T).drop_duplicates("t").sort_values("t"); B5 = zu5(B.t.values, B.o.values, B.h.values, B.l.values, B.c.values, B.v.values); B5.to_parquet(SP + "r788_BTC_5m.parquet"); print("BTC", len(B5))
