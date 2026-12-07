# r956b (vorab in r956 festgelegte CFD-Gegenprobe): ORB x CLV, KA x GAP, KA x CLV auf NAS100-CFD; dazu (Zusatz) KB x WICK und Ueberlappung CLV/ER5 beim ORB.
# Aufruf: cd backtest/nacht && python3 r956b_cfd.py
import numpy as np, pandas as pd
s95 = open("r895_cfd.py").read(); s95 = s95[:s95.index("out = []")]
alt = 'Z["KB"].append(dict(tag=tag, d=d, R=(d * (x - e) - KOST * e) / R, b=best == d))'
exec(s95.replace(alt, 'Z["KB"].append(dict(tag=tag, d=d, R=(d * (x - e) - KOST * e) / R, b=best == d, t=int(m[i])))'))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
w5 = K[(K.m >= 570) & (K.m < 575)]; g = w5.groupby(w5.index.normalize()).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), n_=("c", "size")); g = g[g.n_ >= 4]
r = K[(K.m >= 570) & (K.m < 960)]; G = r.groupby(r.index.normalize()).agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), n_=("h", "size")); G = G[G.n_ >= 300]
atr = (G.h - G.l).rolling(14).mean().shift(1).reindex(g.index); vc = G.c.shift(1).reindex(g.index); gap = (g.o - vc) / atr
W5 = K[(K.m >= 570) & (K.m < 575)].copy(); W5["tg"] = W5.index.normalize(); W5["schritt"] = np.where(W5.m == 570, (W5.c - W5.o).abs(), W5.groupby("tg").c.diff().abs())
e5 = W5.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum")); er = ((e5.c - e5.o).abs() / e5.weg); er = er / er.rolling(20, min_periods=15).mean().shift(1)
def clv(D):
    x = g.reindex(D.index); sp = (x.h - x.l).replace(0, np.nan); return pd.Series(np.where(D.d > 0, (x.c - x.l) / sp, (x.h - x.c) / sp), index=D.index) > 0.75
def wick(D):
    x = g.reindex(D.index); sp = (x.h - x.l).replace(0, np.nan); return pd.Series(np.where(D.d > 0, (np.minimum(x.o, x.c) - x.l) / sp, (x.h - np.maximum(x.o, x.c)) / sp), index=D.index) < 0.25
def teste(nm, D, b):
    D = D[g.reindex(D.index).notna().all(axis=1) & atr.reindex(D.index).notna()].copy(); D["b"] = b.reindex(D.index).fillna(False).astype(bool)
    w = adaptiv(D.R, D.b); R2 = D.R.iloc[250:]; g2 = R2 * (w[250:] / w[250:].mean()); d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
    h1, h2 = R2.index.year <= 2019, R2.index.year >= 2020; be = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
    q(f"  {nm:12s} n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g2):.3f} | bis 2019 {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} ab 2020 {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | b/nicht {D.R[D.b].mean():+.3f}/{D.R[~D.b].mean():+.3f} | p {pw(t):.4f} | {'BESTANDEN' if (be and pw(t) < 0.05) else 'nicht'}")
O = pd.DataFrame(Z["ORB"]).set_index("tag").sort_index(); KA_ = pd.DataFrame(Z["KA"]).set_index("tag").sort_index(); KB_ = pd.DataFrame(Z["KB"]).set_index("tag").sort_index(); KB_ = KB_[KB_.t >= 575]
q("r956b - NAS100-CFD Gegenprobe")
teste("ORB x CLV", O, clv(O)); teste("KA x GAP", KA_, (gap.abs() > 0.2).reindex(KA_.index)); teste("KA x CLV", KA_, clv(KA_)); teste("KB x WICK (Zusatz)", KB_, wick(KB_))
c_ = clv(O); e_ = (er.reindex(O.index) > 1); q(f"  Ueberlappung ORB: CLV und ER5 gleich eingestuft an {(c_ == e_).mean():.0%} der Trades")
open("r956b_log.txt", "w").write("\n".join(LOG) + "\n")
