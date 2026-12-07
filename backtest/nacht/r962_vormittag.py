# r962: glatter Vormittag fuer V3 / spaete Kern-B-Ausbrueche. Vorab r962_vorab.json. Aufruf: cd backtest/nacht && python3 r962_vormittag.py
import numpy as np, pandas as pd
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")])
LOG = []
def pfad(a, b):
    s = (mi >= a) & (mi < b); W = K[s].copy(); W["tg"] = tag[s]; W["mi"] = mi[s]
    W["schritt"] = np.where(W.mi == a, (W.c - W.o).abs(), W.groupby("tg").c.diff().abs())
    g = W.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum"), n_=("c", "size")); g = g[(g.n_ >= 0.8 * (b - a)) & (g.weg > 0)]
    return rel((g.c - g.o).abs() / g.weg)
er30, er90 = pfad(570, 600), pfad(570, 660)
T = pd.read_parquet("r819_tage.parquet"); T.index = pd.Timestamp("2000-01-01") + pd.to_timedelta(T.index, unit="D"); V3 = pd.DataFrame({"R": T.V3[T.V3 != 0]})
KB = pd.read_parquet("r905_kb_fut.parquet")[["d", "R", "t"]]; KB = KB[KB.t >= 660]
H = []
for k, D0, x, n in (("V1 V3 x ER30", V3, er30, 250), ("V2 KB>=11:00 x ER90", KB, er90, 150)):
    D = D0[x.reindex(D0.index).notna()].copy(); D["b"] = x.reindex(D.index) > 1
    w = adaptiv(D.R, D.b, n); ev = np.arange(len(D)) >= n; R2 = D.R[ev]; g2 = R2 * (w[ev] / w[ev].mean()); d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
    h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; be = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
    H.append(dict(k=k, p=pw(t), beide=be, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g2):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} H2 {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | b/nicht {D.R[D.b].mean():+.3f}/{D.R[~D.b].mean():+.3f}"))
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"r962 - glatter Vormittag | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:20s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r962_log.txt", "w").write("\n".join(LOG) + "\n")
