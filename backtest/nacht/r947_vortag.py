# r947: glatter Vortag als Bestaetigung ORB/KA. Vorab r947_vorab.json. Aufruf: cd backtest/nacht && python3 r947_vortag.py
import numpy as np, pandas as pd
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")]); exec(s01[s01.index("X = pd.read_parquet"):s01.index("H = []")])
LOG = []
s = (mi >= 570) & (mi < 960); W = K[s].copy(); W["tg"] = tag[s]; W["mi"] = mi[s]
W["schritt"] = W.groupby("tg").c.diff().abs()
g = W.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum"), n_=("c", "size")); g = g[(g.n_ >= 300) & (g.weg > 0)]
ert = rel((g.c - g.o).abs() / g.weg).shift(1); richt = np.sign(g.c - g.o).shift(1)
H = []; n = 250
for k, D0, extra in (("T1 ORB x ER_T", O, False), ("T2 KA x ER_T", KA, False), ("T3 ORB x ER_T+Richtung", O, True), ("T4 KA x ER_T+Richtung", KA, True)):
    D = D0[ert.reindex(D0.index).notna()].copy(); b = ert.reindex(D.index) > 1
    if extra: b = b & (richt.reindex(D.index) == D.d)
    D["b"] = b; w = adaptiv(D.R, D.b, n); ev = np.arange(len(D)) >= n; R2 = D.R[ev]; g2 = R2 * (w[ev] / w[ev].mean()); d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
    h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; be = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
    H.append(dict(k=k, p=pw(t), beide=be, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g2):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} H2 {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | b/nicht {D.R[D.b].mean():+.3f}/{D.R[~D.b].mean():+.3f} (Anteil {D.b.mean():.0%})"))
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"r947 - glatter Vortag | {m} Hypothesen | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:22s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r947_log.txt", "w").write("\n".join(LOG) + "\n")
