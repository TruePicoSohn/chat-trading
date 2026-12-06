# r925: Pfad-Effizienz fuer Kern-A, Kern-B, V3. Vorab r925_vorab.json. Aufruf: cd backtest/nacht && python3 r925_pfad_rest.py
import numpy as np, pandas as pd
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")]); exec(s01[s01.index("X = pd.read_parquet"):s01.index("H = []")])
LOG = []
def pfad(a, b):
    s = (mi >= a) & (mi < b); W = K[s].copy(); W["tg"] = tag[s]; W["mi"] = mi[s]
    W["schritt"] = np.where(W.mi == a, (W.c - W.o).abs(), W.groupby("tg").c.diff().abs())
    g = W.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum"), n_=("c", "size")); g = g[(g.n_ >= 0.8 * (b - a)) & (g.weg > 0)]
    return rel((g.c - g.o).abs() / g.weg)
ER5, ER15 = pfad(570, 575), pfad(570, 585)
KB = pd.read_parquet("r905_kb_fut.parquet")[["d", "R", "t"]]; KB = KB[KB.t >= 575]
T = pd.read_parquet("r819_tage.parquet"); T.index = pd.Timestamp("2000-01-01") + pd.to_timedelta(T.index, unit="D"); V3 = pd.DataFrame({"R": T.V3[T.V3 != 0]})
H = []; n = 250
for k, D0, x in (("E1 KA x ER15", KA, ER15), ("E2 KA x ER5", KA, ER5), ("E3 KB x ER5", KB, ER5), ("E4 V3 x ER5", V3, ER5)):
    D = D0[x.reindex(D0.index).notna()].copy(); D["b"] = x.reindex(D.index) > 1
    w = adaptiv(D.R, D.b, n); ev = np.arange(len(D)) >= n; R2 = D.R[ev]; g = R2 * (w[ev] / w[ev].mean()); d = g - R2; t = d.mean() / d.std() * np.sqrt(len(d))
    h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; beide = sh(g[h1]) > sh(R2[h1]) and sh(g[h2]) > sh(R2[h2])
    H.append(dict(k=k, p=pw(t), beide=beide, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g[h1]):.3f} | H2 {sh(R2[h2]):.3f}->{sh(g[h2]):.3f} | b/nicht {D.R[D.b].mean():+.3f}/{D.R[~D.b].mean():+.3f} (Anteil {D.b.mean():.0%})"))
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"r925 - Pfad-Effizienz fuer KA/KB/V3 | {m} Hypothesen | BH q 0,10: {H.bh.sum()} | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:14s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r925_log.txt", "w").write("\n".join(LOG) + "\n")
