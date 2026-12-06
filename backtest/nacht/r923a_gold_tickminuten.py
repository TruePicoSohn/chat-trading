# r923a: Gold-Ticks (HistData 2009-2026) -> Minuten mit Tick-Zahl (= MT5-tick_volume-Ersatz) und letztem Mittelkurs, echte UTC-Zeit. Aufruf: cd backtest/nacht && python3 r923a_gold_tickminuten.py
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/btc"); from lesen import lies, histdata_echt_utc
OUT = []
for f in sorted(glob.glob("/home/user/btc/histdata/XAUUSD_ticks/*/*.parquet")):
    d = lies(f)
    if len(d) == 0: continue
    t = histdata_echt_utc(d.t.values) // 60000; mid = (d.bid.values + d.ask.values) / 2
    u, st, cnt = np.unique(t, return_index=True, return_counts=True); last = mid[np.r_[st[1:], len(t)] - 1]
    OUT.append(pd.DataFrame({"m": u, "n": cnt, "c": last}))
X = pd.concat(OUT).groupby("m").agg(n=("n", "sum"), c=("c", "last")).reset_index()
X.to_parquet("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r923_gold_min.parquet"); print(len(X), pd.to_datetime(X.m.min() * 60, unit="s"), pd.to_datetime(X.m.max() * 60, unit="s"))
