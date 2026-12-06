# r901: echtes Volumen (Teilnahme, Aufwand/Ergebnis) als adaptive Bestaetigung ORB/KA, NQ 2010-2026. Vorab r901_vorab.json. Aufruf: cd backtest/nacht && python3 r901_volumen.py
import glob, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
def adaptiv(R, b, n):
    w = np.ones(len(R)); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = 1.5 if b[i] else 0.5
    return w
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); K.index = ny; mi = ny.hour * 60 + ny.minute
tag = ny.normalize()
def fenster(a, b):
    s = (mi >= a) & (mi < b); g = K[s].groupby(tag[s]).agg(v=("v", "sum"), o=("o", "first"), c=("c", "last"), n_=("v", "size")); return g[g.n_ >= 0.8 * (b - a)]
rel = lambda x: x / x.rolling(20, min_periods=15).mean().shift(1)
E5, E15, P = fenster(570, 575), fenster(570, 585), fenster(480, 570)
sN = (mi >= 1080) | (mi < 570); tN = (ny[sN] + pd.Timedelta(hours=6)).normalize(); VN = K[sN].groupby(tN).v.sum()
F = {"ORB": {"RV_E": rel(E5.v) > 1, "EFF": rel((E5.c - E5.o).abs() / E5.v) > 1}, "KA": {"RV_E": rel(E15.v) > 1, "EFF": rel((E15.c - E15.o).abs() / E15.v) > 1}}
for k in F: F[k]["RV_P"] = rel(P.v) > 1; F[k]["RV_N"] = rel(VN) > 1
X = pd.read_parquet("r866_trades.parquet"); O = X[X.bot == "ORB"].set_index("tag")[["d", "R"]].sort_index()
o930 = K.o[mi == 570]; o930.index = o930.index.normalize(); c944 = K.c[mi == 584]; c944.index = c944.index.normalize(); o930, c944 = o930[~o930.index.duplicated()], c944[~c944.index.duplicated()]
Nq = pd.read_parquet("r849_nasdaq.parquet")["KA|Basis"].dropna(); KA = pd.DataFrame({"R": Nq}); KA["d"] = np.sign((c944 - o930).reindex(KA.index)); KA = KA.dropna(); KA = KA[KA.d != 0]
H = []; n = 250; nr = {("ORB", "RV_E"): "V1", ("KA", "RV_E"): "V2", ("ORB", "RV_P"): "V3", ("KA", "RV_P"): "V4", ("ORB", "EFF"): "V5", ("KA", "EFF"): "V6", ("ORB", "RV_N"): "V7", ("KA", "RV_N"): "V8"}
for nm, D0 in (("ORB", O), ("KA", KA)):
    for fk, ser in F[nm].items():
        ok_ = ser.reindex(D0.index); D = D0[ok_.notna() & (rel(E5.v).reindex(D0.index).notna())].copy(); D["b"] = ser.reindex(D.index).astype(bool)
        w = adaptiv(D.R, D.b, n); g = D.R * w; R2, g2 = D.R.iloc[n:], g.iloc[n:]; d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
        h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; beide = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
        a, b_ = D.R[D.b], D.R[~D.b]
        H.append(dict(k=f"{nr[(nm, fk)]} {nm} x {fk}", p=pw(t), beide=beide, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g2):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | H2 {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | b/nicht {a.mean():+.3f}/{b_.mean():+.3f} (Anteil {D.b.mean():.0%}) | aktiv {(w[n:] != 1).mean():.0%}"))
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"r901 - echtes Volumen als adaptive Bestaetigung | {m} Hypothesen | BH q 0,10: {H.bh.sum()} | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:16s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r901_log.txt", "w").write("\n".join(LOG) + "\n")
