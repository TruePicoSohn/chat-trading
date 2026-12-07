# r956: breiter Lauf Eroeffnungs-Merkmale. Vorab r956_vorab.json. Aufruf: cd backtest/nacht && python3 r956_eroeffnung_breit.py
import numpy as np, pandas as pd
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")]); exec(s01[s01.index("X = pd.read_parquet"):s01.index("H = []")])
LOG = []
s = (mi >= 570) & (mi < 575); W5 = K[s].copy(); W5["tg"] = tag[s]
g = W5.groupby("tg").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), n_=("c", "size")); g = g[g.n_ >= 4]
srth = (mi >= 570) & (mi < 960); G = K[srth].groupby(tag[srth]).agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), n_=("h", "size")); G = G[G.n_ >= 300]
atr = (G.h - G.l).rolling(14).mean().shift(1).reindex(g.index); vc = G.c.shift(1).reindex(g.index)
rng = (g.h - g.l) / atr; rngb = rng > rng.rolling(20, min_periods=15).median().shift(1); gap = (g.o - vc) / atr
KB = pd.read_parquet("r905_kb_fut.parquet")[["d", "R", "t"]]; KB = KB[KB.t >= 575]
T = pd.read_parquet("r819_tage.parquet"); T.index = pd.Timestamp("2000-01-01") + pd.to_timedelta(T.index, unit="D"); V3 = pd.DataFrame({"R": T.V3[T.V3 != 0]})
def richt(D, art):
    x = g.reindex(D.index); d = D.d; sp = (x.h - x.l).replace(0, np.nan)
    if art == "CLV": return np.where(d > 0, (x.c - x.l) / sp, (x.h - x.c) / sp) > 0.75
    if art == "WICK": return np.where(d > 0, (np.minimum(x.o, x.c) - x.l) / sp, (x.h - np.maximum(x.o, x.c)) / sp) < 0.25
    if art == "GAPDIR": return (np.sign(gap.reindex(D.index)) == d).values
H = []; n = 250
def teste(nm, D, b):
    ok = pd.Series(b, index=D.index).notna() if not isinstance(b, pd.Series) else b.notna()
    b = pd.Series(b, index=D.index).astype(float); D = D[g.reindex(D.index).notna().all(axis=1) & atr.reindex(D.index).notna()].copy(); D["b"] = b.reindex(D.index).fillna(0).astype(bool)
    w = adaptiv(D.R, D.b, n); ev = np.arange(len(D)) >= n; R2 = D.R[ev]; g2 = R2 * (w[ev] / w[ev].mean()); d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
    h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; be = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
    H.append(dict(k=nm, p=pw(t), beide=be, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g2):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} H2 {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | b/nicht {D.R[D.b].mean():+.3f}/{D.R[~D.b].mean():+.3f} (Anteil {D.b.mean():.0%})"))
for snm, D in (("ORB", O), ("KA", KA), ("KB", KB)):
    for art in ("CLV", "WICK", "GAPDIR"): teste(f"{snm} x {art}", D, pd.Series(richt(D, art), index=D.index))
    teste(f"{snm} x RNG", D, rngb.reindex(D.index)); teste(f"{snm} x GAP", D, (gap.abs() > 0.2).reindex(D.index))
teste("V3 x RNG", V3, rngb.reindex(V3.index)); teste("V3 x GAP", V3, (gap.abs() > 0.2).reindex(V3.index))
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"r956 - Eroeffnungs-Merkmale | {m} Hypothesen | BH: {H.bh.sum()} | BESTANDEN: {H.ok.sum()} | p < 0,05: {(H.p < 0.05).sum()}")
for r in H.itertuples(): q(f"  {r.k:13s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r956_log.txt", "w").write("\n".join(LOG) + "\n")
