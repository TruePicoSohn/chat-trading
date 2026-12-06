# r894: adaptiver Bestaetigungs-Filter fuer Kern-B, Gold-Nacht, BTC T1. Vorab r894_vorab.json. Aufruf: cd backtest/nacht && python3 r894_adaptiv_bots.py
import glob, zipfile, numpy as np, pandas as pd
from math import erf, sqrt
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
def adaptiv(R, b, n):
    w = np.ones(len(R)); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = 1.5 if b[i] else 0.5
    return w
def nyk(muster):
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(muster))]).drop_duplicates("t").sort_values("t")
    K.index = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); return K
def preis(K, hhmm):
    mi = K.index.hour * 60 + K.index.minute; s = K.o[mi == hhmm]; s.index = s.index.normalize(); return s[~s.index.duplicated()]
NQ = nyk("/home/user/btc/databento/NQ_1m/*.parquet"); nq_pre = np.sign(preis(NQ, 570) - preis(NQ, 540))
# Kern-B Richtung nach r849-Logik
mi = NQ.index.hour * 60 + NQ.index.minute; R_ = NQ[(mi >= 540) & (mi < 960)].copy(); R_["m"] = (R_.index.hour * 60 + R_.index.minute)
kb = {}; vH = vL = None
for tag, g in R_.groupby(R_.index.normalize()):
    rth = g[g.m >= 570]
    if len(rth) < 300: continue
    if vH is not None and rth.m.iloc[0] <= 571:
        pre = g[g.m < 570]; sH = len(pre) > 0 and pre.c.iloc[-1] >= vH; sL = len(pre) > 0 and pre.c.iloc[-1] <= vL
        for hh, ll, mm in zip(rth.h.values, rth.l.values, rth.m.values):
            if mm >= 720: break
            if not sH and hh >= vH + 0.25: kb[tag] = 1; break
            if not sL and ll <= vL - 0.25: kb[tag] = -1; break
    vH, vL = rth.h.max(), rth.l.min()
N = pd.read_parquet("r849_nasdaq.parquet"); KB = pd.DataFrame({"R": N["KB|Basis"]}).dropna(); KB["d"] = pd.Series(kb).reindex(KB.index); KB = KB.dropna()
KB["b"] = nq_pre.reindex(KB.index) == KB.d
GO = nyk("/home/user/btc/histdata/XAUUSD_1m/*.parquet"); G = pd.DataFrame({"R": pd.read_parquet("r849_gold.parquet")["GNF|Basis"]}).dropna()
X = pd.read_parquet("r866_trades.parquet"); gd = X[X.bot == "GOLD"].set_index("tag").d; G["d"] = gd.reindex(G.index); G = G.dropna()
G["b"] = np.sign(preis(GO, 500) - preis(GO, 470)).reindex(G.index) == G.d
bt = X[X.bot == "BTC_T1"].set_index("tag")[["d", "R"]]
T_ = []
for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
    if int(f[-11:-7]) < 2019: continue
    z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1]); d.columns = ["t", "o"]
    d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T_.append(d)
BK = pd.concat(T_).drop_duplicates("t").sort_values("t"); BK.index = pd.to_datetime(BK.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
B3 = bt.copy(); B3["b"] = np.sign(preis(BK, 660) - preis(BK, 630)).reindex(B3.index) == B3.d
B4 = bt.copy(); B4["b"] = nq_pre.reindex(B4.index) == B4.d; B4 = B4[nq_pre.reindex(B4.index).notna()]
out = []
for k, D, n, teil in (("H1 Kern-B + NQ vor Eroeffnung", KB, 250, 2017), ("H2 Gold + Gold 07:50-08:20", G, 100, 2017), ("H3 BTC T1 + BTC 10:30-11:00", B3, 60, 2022), ("H4 BTC T1 + NQ vor Eroeffnung", B4, 60, 2022)):
    D = D.sort_index(); w = adaptiv(D.R, D.b, n); g = D.R * w; R2, g2 = D.R.iloc[n:], g.iloc[n:]; dl = g2 - R2; t = dl.mean() / dl.std() * np.sqrt(len(dl))
    h1, h2 = R2.index.year <= teil, R2.index.year > teil; ok = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
    out.append(dict(k=k, p=pw(t), ok=ok, txt=f"{len(R2)} Trades | gesamt {sh(R2):.3f}->{sh(g2):.3f} (Summe {R2.sum():+.0f}->{g2.sum():+.0f}) | bis {teil} {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | ab {teil + 1} {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f}"))
O = pd.DataFrame(out).sort_values("p").reset_index(drop=True); m = len(O); O["bh"] = O.p <= 0.10 * (np.arange(m) + 1) / m; O["bh"] = O.bh[::-1].cummax()[::-1]
print(f"r894 - adaptiver Filter auf weiteren Bots: BH {O.bh.sum()} | bestanden {(O.bh & O.ok).sum()}")
for r in O.itertuples(): print(f"  {r.k:32s} {r.txt} | p {r.p:.4f} | {'BESTANDEN' if (r.bh and r.ok) else 'nicht'}")
