# r941: S&P bestaetigt Nasdaq-ORB? Vorab r941_vorab.json. Aufruf: cd backtest/nacht && python3 r941_spx_bestaetigung.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
s38 = open("r938_komb.py").read(); exec(s38[:s38.index("H = []")])
def lade(pfad):
    K = pd.concat([pd.read_parquet(f, columns=["t", "o", "h", "l", "c"]) for f in sorted(glob.glob(pfad))]).drop_duplicates("t").sort_values("t")
    ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); K.index = ny; K["m"] = ny.hour * 60 + ny.minute; return K
def koerper_atr(K):
    w = K[(K.m >= 570) & (K.m < 575)]; g = w.groupby(w.index.normalize()).agg(o=("o", "first"), c=("c", "last"), n_=("c", "size")); g = g[g.n_ >= 4]
    r = K[(K.m >= 570) & (K.m < 960)]; s = r.groupby(r.index.normalize()).agg(h=("h", "max"), l=("l", "min"), n_=("h", "size")); s = s[s.n_ >= 300]
    atr = (s.h - s.l).rolling(14).mean().shift(1); return (g.c - g.o), (g.c - g.o).abs() / atr.reindex(g.index)
SPX = lade("/home/user/ftmo-1/histdata_m1/SPXUSD_1m/*.parquet"); sb, sa = koerper_atr(SPX)
X = pd.read_parquet("r866_trades.parquet"); Of = X[X.bot == "ORB"].set_index("tag")[["d", "R"]].sort_index()
NQ = lade("/home/user/btc/databento/NQ_1m/*.parquet"); nb, na = koerper_atr(NQ)
s95 = open("r895_cfd.py").read(); exec(s95[:s95.index("out = []")]); Oc = pd.DataFrame(Z["ORB"]).set_index("tag").sort_index()[["d", "R"]]
cb, ca = koerper_atr(K)
H = []
def teste(nm, D, b, grenze):
    D = D[b.reindex(D.index).notna()].copy(); D["b"] = b.reindex(D.index).astype(bool)
    w = adaptiv(D.R, D.b); ev = np.arange(len(D)) >= 250; R2 = D.R[ev]; g = R2 * (w[ev] / w[ev].mean()); d = g - R2; t = d.mean() / d.std() * np.sqrt(len(d))
    h1, h2 = R2.index.year <= grenze, R2.index.year > grenze; be = sh(g[h1]) > sh(R2[h1]) and sh(g[h2]) > sh(R2[h2])
    H.append(dict(k=nm, p=pw(t), beide=be, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g[h1]):.3f} H2 {sh(R2[h2]):.3f}->{sh(g[h2]):.3f} | b/nicht {D.R[D.b].mean():+.3f}/{D.R[~D.b].mean():+.3f} (Anteil {D.b.mean():.0%})"))
j = lambda D, x: x.reindex(D.index)
teste("I1 Futures x S1", Of, (np.sign(j(Of, sb)) == Of.d).where(j(Of, sb).notna()), 2017)
teste("I2 CFD x S1", Oc, (np.sign(j(Oc, sb)) == Oc.d).where(j(Oc, sb).notna()), 2019)
teste("I3 Futures x S2", Of, (j(Of, na) > j(Of, sa)).where(j(Of, na).notna() & j(Of, sa).notna()), 2017)
teste("I4 CFD x S2", Oc, (j(Oc, ca) > j(Oc, sa)).where(j(Oc, ca).notna() & j(Oc, sa).notna()), 2019)
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"r941 - S&P bestaetigt Nasdaq-ORB | {m} Hypothesen | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:16s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r941_log.txt", "w").write("\n".join(LOG) + "\n")
