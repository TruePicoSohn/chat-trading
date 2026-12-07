# r969 (Diagnose, Knapp-Verfehlung r925 E2): Kern-A x Pfad-Effizienz 09:30-09:34 auf NAS100-CFD - nur zur Einordnung, keine Entscheidung. Aufruf: cd backtest/nacht && python3 r969_ka_er_cfd.py
import numpy as np, pandas as pd
s39 = open("r939_jahre.py").read(); exec(s39[s39.index("s95 = open"):s39.index("C_ = pd.DataFrame")])
D = pd.DataFrame(Z["KA"]).set_index("tag").sort_index(); D = D[er.reindex(D.index).notna()]; D["ER"] = er.reindex(D.index) > 1
w = adaptiv(D.R, D.ER); R2 = D.R.iloc[250:]; g = R2 * (w[250:] / w[250:].mean()); d = g - R2; t = d.mean() / d.std() * np.sqrt(len(d))
h1, h2 = R2.index.year <= 2019, R2.index.year >= 2020
L = f"r969 - KA x ER5 auf CFD: n {len(R2)} | Sharpe {sh(R2):.3f}->{sh(g):.3f} | bis 2019 {sh(R2[h1]):.3f}->{sh(g[h1]):.3f} ab 2020 {sh(R2[h2]):.3f}->{sh(g[h2]):.3f} | b/nicht {D.R[D.ER].mean():+.3f}/{D.R[~D.ER].mean():+.3f} | p {pw(t):.4f}"
print(L); open("r969_log.txt", "w").write(L + "\n")
