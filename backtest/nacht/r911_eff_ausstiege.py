# r911 (Diagnose, Robustheit r901): EFF-Filter auf allen ORB-Ausstiegs-Varianten aus r849 (gleiche Signaltage, andere Ausstiege). Aufruf: cd backtest/nacht && python3 r911_eff_ausstiege.py
import numpy as np, pandas as pd
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")])
LOG = []
eff = rel((E5.c - E5.o).abs() / E5.v); N = pd.read_parquet("r849_nasdaq.parquet"); ok = 0; n = 250
q("r911 - EFF (r901) auf ORB-Ausstiegs-Varianten r849 | Sharpe Basis -> adaptiv | Haelften | b/nicht")
for col in [c for c in N.columns if c.startswith("ORB")]:
    D = pd.DataFrame({"R": N[col].dropna()}); D = D[eff.reindex(D.index).notna()]; D["b"] = eff.reindex(D.index) > 1
    w = adaptiv(D.R, D.b, n); g = (D.R * w).iloc[n:]; R2 = D.R.iloc[n:]; d = g - R2; t = d.mean() / d.std() * np.sqrt(len(d))
    h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; be = sh(g[h1]) > sh(R2[h1]) and sh(g[h2]) > sh(R2[h2]); ok += be
    q(f"  {col:9s} n {len(R2):4d} | {sh(R2):.3f}->{sh(g):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g[h1]):.3f} H2 {sh(R2[h2]):.3f}->{sh(g[h2]):.3f} | p {pw(t):.4f} | b/nicht {D.R[D.b].mean():+.3f}/{D.R[~D.b].mean():+.3f} | {'beide' if be else '-'}")
q(f"  -> {ok} von {len([c for c in N.columns if c.startswith('ORB')])} Varianten in beiden Haelften besser")
open("r911_log.txt", "w").write("\n".join(LOG) + "\n")
