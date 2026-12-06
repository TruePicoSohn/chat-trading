# r904: EFF (Aufwand gegen Ergebnis) auf BTC-Bots und NQ-Vor-Eroeffnung. Vorab r904_vorab.json. Aufruf: cd backtest/nacht && python3 r904_eff_weiter.py
import glob, zipfile, numpy as np, pandas as pd
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")]); exec(s01[s01.index("X = pd.read_parquet"):s01.index("H = []")])
LOG = []
P9 = fenster(540, 570); o900 = K.o[mi == 540]; o900.index = o900.index.normalize(); o900 = o900[~o900.index.duplicated()]
effpre = rel((o930 - o900).abs().reindex(P9.index) / P9.v) > 1
s85 = open("r885_krypto_fluss.py").read(); exec(s85[s85.index("KOST, NACHT"):s85.index("def stunden")])
Dk = lade("BTC"); m_ = Dk.index.hour * 60 + Dk.index.minute; s = Dk[(m_ >= 510) & (m_ < 660)]
g = s.groupby(s.index.normalize()).agg(o=("o", "first"), c=("c", "last"), v=("v", "sum"), n=("n", "sum"), k=("v", "size")); g = g[g.k >= 140]
effv, effn = rel((g.c - g.o).abs() / g.v) > 1, rel((g.c - g.o).abs() / g.n) > 1
effv, effn = effv[rel(g.v).notna()], effn[rel(g.n).notna()]
H = []
def teste(nm, D0, ser, n, grenze):
    D = D0[ser.reindex(D0.index).notna()].copy(); D["b"] = ser.reindex(D.index).astype(bool)
    w = adaptiv(D.R, D.b, n); gg = D.R * w; R2, g2 = D.R.iloc[n:], gg.iloc[n:]; d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
    h1, h2 = R2.index.year <= grenze, R2.index.year > grenze; beide = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
    a, b_ = D.R[D.b], D.R[~D.b]
    H.append(dict(k=nm, p=pw(t), beide=beide, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g2):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | H2 {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | b/nicht {a.mean():+.3f}/{b_.mean():+.3f} (Anteil {D.b.mean():.0%}) | aktiv {(w[n:] != 1).mean():.0%}"))
B1 = X[X.bot == "BTC_T1"].set_index("tag")[["d", "R"]].sort_index(); B2 = X[X.bot == "BTC_T2"].set_index("tag")[["d", "R"]].sort_index()
teste("E1 BTC_T1 x EFF_v", B1, effv, 150, 2022); teste("E2 BTC_T2 x EFF_v", B2, effv, 80, 2022)
teste("E3 BTC_T1 x EFF_n", B1, effn, 150, 2022); teste("E4 BTC_T2 x EFF_n", B2, effn, 80, 2022)
teste("E5 ORB x EFF_pre", O, effpre[rel(P9.v).notna()], 250, 2017); teste("E6 KA x EFF_pre", KA, effpre[rel(P9.v).notna()], 250, 2017)
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"r904 - EFF weiter | {m} Hypothesen | BH q 0,10: {H.bh.sum()} | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:18s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r904_log.txt", "w").write("\n".join(LOG) + "\n")
