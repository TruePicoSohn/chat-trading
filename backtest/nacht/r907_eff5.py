# r907: EFF der ersten 5 Minuten fuer Kern-A und Kern-B. Vorab r907_vorab.json. Aufruf: cd backtest/nacht && python3 r907_eff5.py
import numpy as np, pandas as pd
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")]); exec(s01[s01.index("X = pd.read_parquet"):s01.index("H = []")])
LOG = []
eff5 = rel((E5.c - E5.o).abs() / E5.v) > 1; eff5 = eff5[rel((E5.c - E5.o).abs() / E5.v).notna()]; r5 = np.sign(E5.c - E5.o)
KB = pd.read_parquet("r905_kb_fut.parquet")[["d", "R", "t"]]; KB = KB[KB.t >= 575]
H = []
def teste(nm, D0, flag, n=250):
    D = D0[flag.reindex(D0.index).notna()].copy(); D["b"] = flag.reindex(D.index).astype(bool)
    w = adaptiv(D.R, D.b, n); g = D.R * w; R2, g2 = D.R.iloc[n:], g.iloc[n:]; d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
    h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; beide = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
    H.append(dict(k=nm, p=pw(t), beide=beide, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g2):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | H2 {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | b/nicht {D.R[D.b].mean():+.3f}/{D.R[~D.b].mean():+.3f} (Anteil {D.b.mean():.0%})"))
teste("J1 KA x EFF5", KA, eff5); teste("J2 KB x EFF5", KB, eff5)
teste("J3 KB x EFF5+Richtung", KB, (eff5 & (r5.reindex(eff5.index) == KB.d.reindex(eff5.index))).where(eff5.index.isin(KB.index)))
teste("J4 KA x EFF5+Richtung", KA, (eff5 & (r5.reindex(eff5.index) == KA.d.reindex(eff5.index))).where(eff5.index.isin(KA.index)))
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"r907 - EFF 09:30-09:35 fuer Kern-A/Kern-B | {m} Hypothesen | BH q 0,10: {H.bh.sum()} | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:22s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r907_log.txt", "w").write("\n".join(LOG) + "\n")
