# r890: Krypto-Fluss 09:30-09:35 als ORB-Bestaetigung. Vorab r890_vorab.json. Aufruf: cd backtest/nacht && python3 r890_krypto_bestaetigung.py
import glob, zipfile, numpy as np, pandas as pd
from math import erf, sqrt
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
def f5(sym):
    T = []
    for f in sorted(glob.glob(f"/home/user/btc/binance/{sym}USDT_1m_klines/{sym}USDT-1m-*.zip")):
        if int(f[-11:-7]) < 2019: continue
        z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 4, 5, 9]); d.columns = ["t", "o", "c", "v", "tb"]
        d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T.append(d)
    K = pd.concat(T).drop_duplicates("t").sort_values("t"); K.index = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    mi = K.index.hour * 60 + K.index.minute; W = K[(mi >= 570) & (mi < 575)]
    g = W.groupby(W.index.normalize()).agg(o=("o", "first"), c=("c", "last"), v=("v", "sum"), tb=("tb", "sum"), k=("v", "size")); g = g[g.k == 5]
    return pd.DataFrame({"imb": np.sign(2 * g.tb - g.v), "pr": np.sign(g.c - g.o)})
Bt, Et = f5("BTC"), f5("ETH"); X = pd.read_parquet("r866_trades.parquet"); O = X[X.bot == "ORB"].set_index("tag")[["d", "R"]]; O = O[O.index >= "2019-01-01"]
O = O.join(Bt.add_prefix("b_"), how="inner").join(Et.add_prefix("e_"), how="left"); y = O.index.year; L, P = y <= 2022, y >= 2023
Z = {"K1": O.b_imb == O.d, "K2": O.b_pr == O.d, "K3": O.e_imb == O.d, "K4": (O.b_imb == O.d) & (O.e_imb == O.d)}; out = []
for k, ag in Z.items():
    ag = ag.fillna(False).values.astype(bool); a1, b1, a2, b2 = O.R[L & ag], O.R[L & ~ag], O.R[P & ag], O.R[P & ~ag]
    t1 = (a1.mean() - b1.mean()) / sqrt(a1.var() / len(a1) + b1.var() / len(b1)); t2 = (a2.mean() - b2.mean()) / sqrt(a2.var() / len(a2) + b2.var() / len(b2)); w = O.R * np.where(ag, 1.5, 0.5)
    out.append(dict(h=k, p=pw(t1), ok2=(a2.mean() > b2.mean()) and pw(t2) < 0.05 and sh(w[P]) > sh(O.R[P]) and pf(a2) > pf(O.R[P]),
                    txt=f"Lernen {a1.mean():+.3f}/{b1.mean():+.3f} (n {len(a1)}/{len(b1)}) p {pw(t1):.3f} | Pruefen {a2.mean():+.3f}/{b2.mean():+.3f} (n {len(a2)}/{len(b2)}) p {pw(t2):.3f} | Sharpe {sh(O.R[P]):.3f}->{sh(w[P]):.3f} | PF hart {pf(a2):.2f} vs {pf(O.R[P]):.2f}"))
R_ = pd.DataFrame(out).sort_values("p").reset_index(drop=True); m = len(R_); R_["bh"] = R_.p <= 0.10 * (np.arange(m) + 1) / m; R_["bh"] = R_.bh[::-1].cummax()[::-1]
print(f"r890 - Krypto-Bestaetigung der ORB-Kerze ({len(O)} ORB-Trades 2019-2026; BTC in ORB-Richtung bei {(O.b_imb == O.d).mean():.0%}) | BH {R_.bh.sum()} | bestaetigt {(R_.bh & R_.ok2).sum()}")
for r in R_.itertuples(): print(f"  {r.h} {r.txt} | {'BH' if r.bh else '-'} {'BESTANDEN' if (r.bh and r.ok2) else 'nicht'}")
