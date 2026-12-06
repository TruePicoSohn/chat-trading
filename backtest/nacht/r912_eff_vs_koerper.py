# r912: EFF gegen Koerper/ATR Kopf-an-Kopf (r866-ORB). Vorab r912_vorab.json. Aufruf: cd backtest/nacht && python3 r912_eff_vs_koerper.py
import numpy as np, pandas as pd
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")]); exec(s01[s01.index("X = pd.read_parquet"):s01.index("Nq = ")])
LOG = []
srth = (mi >= 570) & (mi < 960); G = K[srth].groupby(tag[srth]).agg(h=("h", "max"), l=("l", "min"), n_=("h", "size")); G = G[G.n_ >= 300]
atr = (G.h - G.l).rolling(14).mean().shift(1)
eff = rel((E5.c - E5.o).abs() / E5.v); kb = (E5.c - E5.o).abs() / atr.reindex(E5.index)
D = O.copy(); D["EFF"] = eff.reindex(D.index) > 1; D["KB"] = kb.reindex(D.index) >= 0.10; D = D[eff.reindex(D.index).notna() & kb.reindex(D.index).notna()]
D["KOMBI"] = D.KB | D.EFF
q(f"r912 - ORB {len(D)} Trades | Anteil EFF {D.EFF.mean():.0%} KB {D.KB.mean():.0%} | gleich eingestuft {(D.EFF == D.KB).mean():.0%} | Koerper/ATR Median {kb.reindex(D.index).median():.3f}")
n = 250; ev = np.arange(len(D)) >= n; h1, h2 = (D.index.year <= 2017)[ev], (D.index.year > 2017)[ev]
W = {k: adaptiv(D.R, D[k], n) for k in ("EFF", "KB", "KOMBI")}; W["BASIS"] = np.ones(len(D)); H = []
def kopf(nm, a, b):
    ga, gb = (D.R * W[a])[ev], (D.R * W[b])[ev]; d = ga - gb; t = d.mean() / d.std() * np.sqrt(len(d))
    H.append(dict(k=f"{nm} {a} vs {b}", p=pw(t), beide=sh(ga[h1]) > sh(gb[h1]) and sh(ga[h2]) > sh(gb[h2]),
                  txt=f"Sharpe {sh(gb):.3f}->{sh(ga):.3f} | H1 {sh(gb[h1]):.3f}->{sh(ga[h1]):.3f} | H2 {sh(gb[h2]):.3f}->{sh(ga[h2]):.3f} | Summe {gb.sum():+.0f}->{ga.sum():+.0f} R"))
kopf("Y1", "KB", "BASIS"); kopf("Y2", "EFF", "KB"); kopf("Y3", "KOMBI", "KB")
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"  {m} Hypothesen | BH q 0,10: {H.bh.sum()} | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:20s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
q(f"  zum Vergleich EFF gegen Basis: Sharpe {sh(D.R[ev]):.3f} -> {sh((D.R * W['EFF'])[ev]):.3f}")
for a in (True, False):
    for b in (True, False):
        s = D.R[(D.KB == a) & (D.EFF == b)]; q(f"  KB {'ja ' if a else 'nein'} EFF {'ja ' if b else 'nein'}: n {len(s):4d} Mittel {s.mean():+.3f}")
D[["R", "d", "EFF", "KB"]].assign(wKB=W["KB"], wEFF=W["EFF"]).to_parquet("r912_orb.parquet")
open("r912_log.txt", "w").write("\n".join(LOG) + "\n")
