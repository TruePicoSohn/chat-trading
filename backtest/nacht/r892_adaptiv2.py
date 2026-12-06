# r892: adaptiver Filter fuer Gold-Nacht und BTC T1. Vorab r892_vorab.json. Aufruf: cd backtest/nacht && python3 r892_adaptiv2.py
import glob, zipfile, numpy as np, pandas as pd
from math import erf, sqrt
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std(); pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
def adaptiv(R, b, n):
    w = np.ones(len(R)); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = 1.5 if b[i] else 0.5
    return w
X = pd.read_parquet("r866_trades.parquet"); G = X[X.bot == "GOLD"].set_index("tag").sort_index(); Bt = X[X.bot == "BTC_T1"].set_index("tag").sort_index()
lv = lambda f: pd.read_csv(f"/home/user/btc/cboe/{f}.csv", parse_dates=["DATE"], date_format="%m/%d/%Y").set_index("DATE").CLOSE
vix = lv("VIX").shift(1).reindex(G.index, method="ffill")
T = []
for f in sorted(glob.glob("/home/user/btc/cftc/deacot*.zip")):
    z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), low_memory=False, dtype={"CFTC Contract Market Code": str})
    T.append(d[["CFTC Contract Market Code", "As of Date in Form YYYY-MM-DD", "Open Interest (All)", "Noncommercial Positions-Long (All)", "Noncommercial Positions-Short (All)"]])
C = pd.concat(T); C.columns = ["code", "dat", "oi", "nl", "ns"]; C = C[C.code.str.strip() == "088691"]; C["dat"] = pd.to_datetime(C.dat); C = C.drop_duplicates("dat").sort_values("dat").set_index("dat")
net = (C.nl - C.ns) / C.oi; z = (net - net.rolling(156, min_periods=52).mean()) / net.rolling(156, min_periods=52).std(); z.index = z.index + pd.Timedelta(days=6); zc = z.reindex(G.index, method="ffill")
RICHT = ["D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "W1", "W2", "H1", "H4", "G1"]
kons = sum((Bt[f] == Bt.d).astype(int) - (Bt[f] == -Bt.d).astype(int) for f in RICHT)
V = {"G1": (G, (G.D2 == -G.d), 100, 2017), "G2": (G, (vix > 20), 100, 2017), "G3": (G, (np.sign(zc) == -G.d), 100, 2017),
     "B1": (Bt, (kons >= 8), 60, 2022), "B2": (Bt, (Bt.W2 == Bt.d), 60, 2022)}
out = []
for k, (D, b, n, teil) in V.items():
    msk = b.notna() if hasattr(b, "notna") else np.ones(len(D), bool); R = D.R[msk]; bb = b[msk].fillna(False).astype(bool); w = adaptiv(R, bb, n); g = R * w
    R2, g2 = R.iloc[n:], g.iloc[n:]; dlt = g2 - R2; t = dlt.mean() / dlt.std() * np.sqrt(len(dlt)); h1, h2 = R2.index.year <= teil, R2.index.year > teil
    ok = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
    out.append(dict(k=k, p=pw(t), ok=ok, txt=f"{len(R2)} Trades | gesamt Sharpe {sh(R2):.3f}->{sh(g2):.3f} (Summe {R2.sum():+.0f}->{g2.sum():+.0f}) | bis {teil} {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | ab {teil + 1} {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f}"))
O = pd.DataFrame(out).sort_values("p").reset_index(drop=True); m = len(O); O["bh"] = O.p <= 0.10 * (np.arange(m) + 1) / m; O["bh"] = O.bh[::-1].cummax()[::-1]
print(f"r892 - adaptiver Filter: BH {O.bh.sum()} | bestanden {(O.bh & O.ok).sum()}")
for r in O.itertuples(): print(f"  {r.k}: {r.txt} | p {r.p:.4f} | {'BESTANDEN' if (r.bh and r.ok) else 'nicht'}")
