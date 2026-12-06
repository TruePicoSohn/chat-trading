# r927 (Diagnose): Nachbarn der ORB-Pfad-Effizienz (EA-Standard): Bezug 10/20/50 Tage x Schwelle 0,8/1,0/1,25, Futures UND CFD. Aufruf: cd backtest/nacht && python3 r927_pfad_nachbarn.py
import glob, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
def adaptiv(R, b, n=250):
    w = np.ones(len(R)); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = 1.5 if b[i] else 0.5
    return w
def nachbarn(nm, D, er, grenze):
    ok = 0; q(f"\n{nm}: {len(D)} Trades")
    for nb in (10, 20, 50):
        for th in (0.8, 1.0, 1.25):
            r_ = er / er.rolling(nb, min_periods=int(0.75 * nb)).mean().shift(1); X = D[r_.reindex(D.index).notna()]; b = r_.reindex(X.index) > th
            w = adaptiv(X.R, b); R2 = X.R.iloc[250:]; g = R2 * (w[250:] / w[250:].mean()); d = g - R2; t = d.mean() / d.std() * np.sqrt(len(d))
            h1, h2 = R2.index.year <= grenze, R2.index.year > grenze; be = sh(g[h1]) > sh(R2[h1]) and sh(g[h2]) > sh(R2[h2]); ok += be
            q(f"  {nb:2d} Tage > {th:.2f}: Sharpe {sh(R2):.3f}->{sh(g):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g[h1]):.3f} H2 {sh(R2[h2]):.3f}->{sh(g[h2]):.3f} | p {pw(t):.4f} | {'ja' if be else '-'}")
    q(f"  -> {ok} von 9 in beiden Haelften besser")
def er_aus(K, mcol):
    W5 = K[(K[mcol] >= 570) & (K[mcol] < 575)].copy(); W5["tg"] = W5.index.normalize()
    W5["schritt"] = np.where(W5[mcol] == 570, (W5.c - W5.o).abs(), W5.groupby("tg").c.diff().abs())
    g = W5.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum"), n_=("c", "size")); g = g[(g.n_ >= 4) & (g.weg > 0)]
    return (g.c - g.o).abs() / g.weg
s01 = open("r901_volumen.py").read(); exec(s01[s01.index("K = pd.concat"):s01.index("tag = ny.normalize()")]); K["m"] = mi
X = pd.read_parquet("r866_trades.parquet"); O = X[X.bot == "ORB"].set_index("tag")[["d", "R"]].sort_index()
nachbarn("ORB NQ-Futures", O, er_aus(K, "m"), 2017)
s95 = open("r895_cfd.py").read(); exec(s95[:s95.index("out = []")])
nachbarn("ORB NAS100-CFD", pd.DataFrame(Z["ORB"]).set_index("tag").sort_index(), er_aus(K, "m"), 2019)
open("r927_log.txt", "w").write("\n".join(LOG) + "\n")
