# r888: institutionelle Teilnahme / Fluss-Staerke im BTC-Fenster 08:30-11:00 als Hilfe fuer T1/T2. Vorab r888_vorab.json. Aufruf: cd backtest/nacht && python3 r888_btc_teilnahme.py
import glob, zipfile, numpy as np, pandas as pd
from math import erf, sqrt
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
def fen(sym):
    T = []
    for f in sorted(glob.glob(f"/home/user/btc/binance/{sym}USDT_1m_klines/{sym}USDT-1m-*.zip")):
        if int(f[-11:-7]) < 2018: continue
        z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 4, 5, 8, 9]); d.columns = ["t", "o", "c", "v", "n", "tb"]
        d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T.append(d)
    K = pd.concat(T).drop_duplicates("t").sort_values("t"); K.index = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    mi = K.index.hour * 60 + K.index.minute; W = K[(mi >= 510) & (mi < 660)]
    F = W.groupby(W.index.normalize()).agg(o=("o", "first"), c=("c", "last"), v=("v", "sum"), n=("n", "sum"), tb=("tb", "sum"), k=("v", "size")); F = F[F.k >= 140]
    F["imb"] = (2 * F.tb - F.v) / F.v; F["gs"] = F.v / F.n; F["gs_r"] = F.gs / F.gs.rolling(20, min_periods=10).median().shift(1)
    F["imp"] = (np.log(F.c / F.o)).abs() / (2 * F.tb - F.v).abs().clip(lower=1e-9); F["imp_r"] = F.imp / F.imp.rolling(20, min_periods=10).median().shift(1); return F
B, E = fen("BTC"), fen("ETH"); R = pd.read_parquet("r855_R.parquet"); out = []
for teil, sp in (("T1", "T1|L20"), ("T2", "T2|Basis")):
    X = R[[sp]].dropna().rename(columns={sp: "R"}).join(B, how="inner"); X["d"] = np.sign(X.c - X.o); X["eimb"] = E.imb.reindex(X.index)
    y = X.index.year; L, P = (y >= 2019) & (y <= 2022), y >= 2023
    Z = {"G": X.gs_r >= X.gs_r[L].quantile(2 / 3), "E": np.sign(X.eimb) == X.d, "P": X.imp_r >= X.imp_r[L].quantile(2 / 3), "S": X.imb.abs() >= X.imb.abs()[L].quantile(2 / 3)}
    for k, ag in Z.items():
        ag = ag.fillna(False).astype(bool).values; a1, b1, a2, b2 = X.R[L & ag], X.R[L & ~ag], X.R[P & ag], X.R[P & ~ag]
        if min(len(a1), len(b1), len(a2), len(b2)) < 15: print(f"  {teil} {k}: zu wenige ({len(a1)}/{len(b1)} | {len(a2)}/{len(b2)})"); continue
        t1 = (a1.mean() - b1.mean()) / sqrt(a1.var() / len(a1) + b1.var() / len(b1)); t2 = (a2.mean() - b2.mean()) / sqrt(a2.var() / len(a2) + b2.var() / len(b2)); w = X.R * np.where(ag, 1.5, 0.5)
        out.append(dict(h=f"{teil} {k}", p=pw(t1), ok2=(a2.mean() > b2.mean()) and pw(t2) < 0.05 and sh(w[P]) > sh(X.R[P]) and pf(a2) > pf(X.R[P]),
                        txt=f"Lernen {a1.mean():+.3f}/{b1.mean():+.3f} (n {len(a1)}/{len(b1)}) p {pw(t1):.3f} | Pruefen {a2.mean():+.3f}/{b2.mean():+.3f} (n {len(a2)}/{len(b2)}) p {pw(t2):.3f} | Sharpe {sh(X.R[P]):.3f}->{sh(w[P]):.3f}"))
O = pd.DataFrame(out).sort_values("p").reset_index(drop=True); m = len(O); O["bh"] = O.p <= 0.10 * (np.arange(m) + 1) / m; O["bh"] = O.bh[::-1].cummax()[::-1]
print(f"r888 - BTC-Teilnahme/Fluss-Staerke als Hilfe (zustimmend / Rest): BH {O.bh.sum()} | bestaetigt {(O.bh & O.ok2).sum()}")
for r in O.itertuples(): print(f"  {r.h:5s} {r.txt} | {'BH' if r.bh else '-'} {'BESTANDEN' if (r.bh and r.ok2) else 'nicht'}")
