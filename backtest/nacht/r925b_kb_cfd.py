# r925b (vorab in r925 festgelegte Gegenprobe): KB x ER5 auf NAS100-CFD (HistData 2013-2026, KB aus r895 mit Einstiegsminute). Aufruf: cd backtest/nacht && python3 r925b_kb_cfd.py
import numpy as np, pandas as pd
s95 = open("r895_cfd.py").read(); s95 = s95[:s95.index("out = []")]
alt = 'Z["KB"].append(dict(tag=tag, d=d, R=(d * (x - e) - KOST * e) / R, b=best == d))'; assert s95.count(alt) == 1
exec(s95.replace(alt, 'Z["KB"].append(dict(tag=tag, d=d, R=(d * (x - e) - KOST * e) / R, b=best == d, t=int(m[i])))'))
W5 = K[(K.m >= 570) & (K.m < 575)].copy(); W5["tg"] = W5.index.normalize()
W5["schritt"] = np.where(W5.m == 570, (W5.c - W5.o).abs(), W5.groupby("tg").c.diff().abs())
g = W5.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum"), n_=("c", "size")); g = g[(g.n_ >= 4) & (g.weg > 0)]
er = (g.c - g.o).abs() / g.weg; ERr = er / er.rolling(20, min_periods=15).mean().shift(1)
D = pd.DataFrame(Z["KB"]).set_index("tag").sort_index(); D = D[(D.t >= 575) & ERr.reindex(D.index).notna()]; D["ER"] = ERr.reindex(D.index) > 1
n = 250; w = adaptiv(D.R, D.ER, n); R2 = D.R.iloc[n:]; g2 = R2 * (w[n:] / w[n:].mean()); d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
h1, h2 = R2.index.year <= 2019, R2.index.year >= 2020; beide = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
L = f"r925b - NAS100-CFD KB (ab 09:35) {len(D)} Trades | ER b/nicht {D.R[D.ER].mean():+.3f}/{D.R[~D.ER].mean():+.3f} (Anteil {D.ER.mean():.0%}) | Sharpe {sh(R2):.3f}->{sh(g2):.3f} | bis 2019 {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | ab 2020 {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | p {pw(t):.4f} | {'BESTANDEN' if (beide and pw(t) < 0.05) else 'nicht'}"
print(L); open("r925b_log.txt", "w").write(L + "\n")
