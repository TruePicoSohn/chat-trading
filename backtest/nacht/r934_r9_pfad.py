# r934: Pfad-Effizienz letzte Stunde fuer die 9 Rueckkauf-Regeln. Vorab r934_vorab.json. Aufruf: cd backtest/nacht && python3 r934_r9_pfad.py
import numpy as np, pandas as pd
s16 = open("r916_r9_fluss.py").read(); exec(s16[:s16.index("LOG = []")])
LOG = []
s = (mi >= 900) & (mi < 958); W = K[s].copy(); W["tg"] = tag[s]; W["mi"] = mi[s]
W["schritt"] = np.where(W.mi == 900, (W.c - W.o).abs(), W.groupby("tg").c.diff().abs())
g = W.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum"), n_=("c", "size")); g = g[(g.n_ >= 46) & (g.weg > 0)]
er = rel((g.c - g.o).abs() / g.weg)
H = []; n = 250
for k, b in (("Q1 ER_L > 1", er > 1), ("Q2 ER_L < 1", er < 1)):
    D = T9[er.reindex(T9.index).notna().values].copy(); D["b"] = b.reindex(D.index).fillna(False).values
    w = adaptiv(D.R, D.b, n); ev = np.arange(len(D)) >= n; R2 = D.R[ev]; g2 = R2 * (w[ev] / w[ev].mean()); d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
    h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; beide = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
    H.append(dict(k=k, p=pw(t), beide=beide, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g2):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | H2 {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | b/nicht {D.R[D.b].mean() * 100:+.3f}/{D.R[~D.b].mean() * 100:+.3f} %"))
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"r934 - Rueckkauf x Pfad-Effizienz letzte Stunde | {m} Hypothesen | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:12s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r934_log.txt", "w").write("\n".join(LOG) + "\n")
