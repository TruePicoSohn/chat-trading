# r918: Orderflow/Volumen als Tages-Bestaetigung fuer V3 Rauschband. Vorab r918_vorab.json. Aufruf: cd backtest/nacht && python3 r918_v3_fluss.py
import numpy as np, pandas as pd
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")])
LOG = []
T = pd.read_parquet("r819_tage.parquet"); T.index = pd.Timestamp("2000-01-01") + pd.to_timedelta(T.index, unit="D")
V = T.V3[T.V3 != 0]; q(f"r918 - V3 Handelstage {len(V)} {V.index[0].date()} - {V.index[-1].date()} | Wochentage-Check: {pd.Series(V.index.day_of_week).value_counts().sort_index().to_dict()}")
E15 = fenster(570, 585); o930 = K.o[mi == 570]; o930.index = o930.index.normalize(); o930 = o930[~o930.index.duplicated()]
o1800 = K.o[mi == 1080]; o1800.index = (o1800.index + pd.Timedelta(hours=6)).normalize(); o1800 = o1800[~o1800.index.duplicated()]
VNs = VN[VN.index.day_of_week < 5]
f = {"W1": rel((E5.c - E5.o).abs() / E5.v), "W2": rel(E5.v), "W3": rel(((o930 - o1800).abs()).reindex(VNs.index) / VNs), "W4": rel((E15.c - E15.o).abs() / E15.v)}
H = []; n = 250
for k, x in f.items():
    D = pd.DataFrame({"R": V}); D = D[x.reindex(D.index).notna()]; D["b"] = x.reindex(D.index) > 1
    w = adaptiv(D.R, D.b, n); ev = np.arange(len(D)) >= n; R2 = D.R[ev]; g = R2 * (w[ev] / w[ev].mean()); d = g - R2; t = d.mean() / d.std() * np.sqrt(len(d))
    h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; beide = sh(g[h1]) > sh(R2[h1]) and sh(g[h2]) > sh(R2[h2])
    H.append(dict(k=k, p=pw(t), beide=beide, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g[h1]):.3f} | H2 {sh(R2[h2]):.3f}->{sh(g[h2]):.3f} | b/nicht {D.R[D.b].mean():+.0f}/{D.R[~D.b].mean():+.0f} (Anteil {D.b.mean():.0%}) | aktiv {(w[ev] != 1).mean():.0%}"))
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"  {m} Hypothesen | BH q 0,10: {H.bh.sum()} | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r918_log.txt", "w").write("\n".join(LOG) + "\n")
