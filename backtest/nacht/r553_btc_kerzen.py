# r553: aus den Binance-1-Sekunden-Kerzen (BTCK19..26) Minutenkerzen bauen -> daten/btc_1m.parquet (UTC, o h l c vb vs n)
# Danach koennen Stunden-/Tageskerzen jederzeit per resample gebildet werden (siehe lade()).
import glob, numpy as np, pandas as pd, os, sys
def baue():
    teile = []
    for p in sorted(glob.glob("daten/hf/BTCK*_1s.parquet")):
        d = pd.read_parquet(p, columns=["o", "h", "l", "c", "vb", "vs", "n"])
        d = d[d.c.notna()]
        m = (d.index.to_numpy() // 60) * 60
        g = d.groupby(m)
        k = pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last(), "vb": g.vb.sum(), "vs": g.vs.sum(), "n": g.n.sum()})
        teile.append(k); print(p, len(k), flush=True)
    K = pd.concat(teile); K = K[~K.index.duplicated()].sort_index()
    K.index = pd.to_datetime(K.index, unit="s"); K.index.name = "zeit"
    K.to_parquet("daten/btc_1m.parquet"); print("gesamt", len(K), K.index[0], K.index[-1])
def lade(regel=None):
    K = pd.read_parquet("daten/btc_1m.parquet")
    if regel is None: return K
    return K.resample(regel, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last", "vb": "sum", "vs": "sum", "n": "sum"}).dropna(subset=["c"])
if __name__ == "__main__":
    baue()
