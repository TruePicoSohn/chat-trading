# r887: Staerke des Eroeffnungs-Orderflows als Hilfe fuer ORB/Kern-A. Vorab r887_vorab.json. Aufruf: cd backtest/nacht && python3 r887_staerke.py
import glob, numpy as np, pandas as pd
from math import erf, sqrt
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
B = pd.read_parquet("r884_mnq_1m.parquet"); GR = pd.Timestamp("2025-12-01")
def merk(bis):
    x = B[B.m < bis].groupby("tag").agg(o=("o", "first"), c=("c", "last"), v=("v", "sum"), dl=("delta", "sum"), big=("big", "sum"))
    return pd.DataFrame({"S": x.dl.abs() / x.v, "P": (x.c - x.o).abs() / x.dl.abs().clip(lower=1), "G0": x.big / x.v})
X = pd.read_parquet("r866_trades.parquet"); O = X[X.bot == "ORB"].set_index("tag")[["d", "R"]]
N = pd.read_parquet("r849_nasdaq.parquet")["KA|Basis"].dropna()
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/NQ_1m_202[456]*.parquet"))]).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); K.index = ny; mi = ny.hour * 60 + ny.minute
o930 = K.o[mi == 570]; c944 = K.c[mi == 584]; o930.index = o930.index.normalize(); c944.index = c944.index.normalize()
KA = pd.DataFrame({"R": N}); KA["d"] = np.sign((c944 - o930).reindex(KA.index)); KA = KA.dropna()
E = []
for bot, T_, bis in (("ORB", O, 5), ("Kern-A", KA, 15)):
    Bx = T_.join(merk(bis), how="inner"); Bx["G"] = Bx.G0 * Bx.d; L, P = Bx.index < GR, Bx.index >= GR
    for k in ("S", "P", "G"):
        gr = Bx[k][L].quantile(2 / 3); ag = (Bx[k] >= gr).values
        a1, b1, a2, b2 = Bx.R[L & ag], Bx.R[L & ~ag], Bx.R[P & ag], Bx.R[P & ~ag]
        t1 = (a1.mean() - b1.mean()) / sqrt(a1.var() / len(a1) + b1.var() / len(b1)); t2 = (a2.mean() - b2.mean()) / sqrt(a2.var() / len(a2) + b2.var() / len(b2)); w = Bx.R * np.where(ag, 1.5, 0.5)
        E.append(dict(h=f"{bot} {k}", p=pw(t1), p2=pw(t2), ok2=(a2.mean() > b2.mean()) and pw(t2) < 0.05 and sh(w[P]) > sh(Bx.R[P]) and pf(a2) > pf(Bx.R[P]),
                      txt=f"Lernen {a1.mean():+.3f}/{b1.mean():+.3f} (n {len(a1)}/{len(b1)}) p {pw(t1):.3f} | Pruefen {a2.mean():+.3f}/{b2.mean():+.3f} (n {len(a2)}/{len(b2)}) p {pw(t2):.3f} | Sharpe {sh(Bx.R[P]):.3f}->{sh(w[P]):.3f}"))
E = pd.DataFrame(E).sort_values("p").reset_index(drop=True); m = len(E); E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]
print(f"r887 - Staerke des Eroeffnungs-Orderflows (oberes Drittel / Rest, R je Trade): BH {E.bh.sum()} | bestaetigt {(E.bh & E.ok2).sum()}")
for r in E.itertuples(): print(f"  {r.h:9s} {r.txt} | {'BH' if r.bh else '-'} {'BESTANDEN' if (r.bh and r.ok2) else 'nicht'}")
