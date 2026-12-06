# r837a: XAUUSD-Ticks (HistData, Bid/Ask) -> 1-Min-Kerzen (Mitte) mit korrigierter UTC-Zeit (lesen.histdata_echt_utc, Lektion 203)
# -> /home/user/btc/histdata/XAUUSD_1m/XAUUSD_1m_JJJJ.parquet (t = UTC-Sekunde, o h l c, n Ticks, sp Median-Spread) - gleiches Format wie USDJPY_1m.
# Aufruf: cd backtest/nacht && python3 r837a_gold_minuten.py
import glob, sys, numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, "/home/user/btc"); from lesen import lies, histdata_echt_utc
def tag(f):
    x = lies(f); t = histdata_echt_utc(x.t.to_numpy()) // 1000; b, a = x.bid.to_numpy(), x.ask.to_numpy()
    ok = np.isfinite(b) & np.isfinite(a); m = (b + a) / 2; sp = np.abs(a - b)                  # fruehe Jahre: Bid/Ask vertauscht -> Mitte + |Spread|
    d = pd.DataFrame({"t": t[ok] // 60 * 60, "m": m[ok], "sp": sp[ok]})
    if d.empty: return None
    g = d.groupby("t"); return pd.DataFrame({"o": g.m.first(), "h": g.m.max(), "l": g.m.min(), "c": g.m.last(), "n": g.m.size(), "sp": g.sp.median()}).reset_index()
if __name__ == "__main__":
    for j in range(2009, 2027):
        fs = sorted(glob.glob(f"/home/user/btc/histdata/XAUUSD_ticks/{j}/*.parquet"))
        with Pool(4) as p: K = [k for k in p.map(tag, fs) if k is not None]
        K = pd.concat(K).sort_values("t"); K = K.groupby("t", as_index=False).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("n", "sum"), sp=("sp", "median"))
        K.to_parquet(f"/home/user/btc/histdata/XAUUSD_1m/XAUUSD_1m_{j}.parquet", compression="zstd"); print(j, len(K), f"Spread-Median {K.sp.median():.3f}", flush=True)
