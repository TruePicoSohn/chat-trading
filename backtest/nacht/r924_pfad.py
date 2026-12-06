# r924: Pfad-Effizienz 09:30-09:35 (ohne Volumen) vs EFF fuer den ORB. Vorab r924_vorab.json. Aufruf: cd backtest/nacht && python3 r924_pfad.py
import numpy as np, pandas as pd
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")]); exec(s01[s01.index("X = pd.read_parquet"):s01.index("Nq = ")])
LOG = []
s5 = (mi >= 570) & (mi < 575); W5 = K[s5].copy(); W5["tg"] = tag[s5]; W5["mi"] = mi[s5]
W5["schritt"] = np.where(W5.mi == 570, (W5.c - W5.o).abs(), W5.groupby("tg").c.diff().abs())
g = W5.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum"), n_=("c", "size")); g = g[(g.n_ >= 4) & (g.weg > 0)]
er = (g.c - g.o).abs() / g.weg; ERr = rel(er); EFr = rel((E5.c - E5.o).abs() / E5.v)
D = O.copy(); D = D[ERr.reindex(D.index).notna() & EFr.reindex(D.index).notna()]
D["ER"] = ERr.reindex(D.index) > 1; D["EFF"] = EFr.reindex(D.index) > 1; D["ODER"] = D.ER | D.EFF; D[["R", "ER", "EFF"]].to_parquet("r924_orb_er.parquet")
q(f"r924 - ORB {len(D)} Trades | Anteil ER {D.ER.mean():.0%} EFF {D.EFF.mean():.0%} | gleich eingestuft {(D.ER == D.EFF).mean():.0%} | b/nicht ER {D.R[D.ER].mean():+.3f}/{D.R[~D.ER].mean():+.3f}")
n = 250; ev = np.arange(len(D)) >= n; h1, h2 = (D.index.year <= 2017)[ev], (D.index.year > 2017)[ev]
W = {k: adaptiv(D.R, D[k], n) for k in ("ER", "EFF", "ODER")}; W["BASIS"] = np.ones(len(D)); H = []
def kopf(nm, a, b):
    wa, wb = W[a][ev] / W[a][ev].mean(), W[b][ev] / W[b][ev].mean(); ga, gb = D.R[ev] * wa, D.R[ev] * wb; d = ga - gb
    t = d.mean() / d.std() * np.sqrt(len(d)); H.append(dict(k=f"{nm} {a} vs {b}", p=pw(t), beide=sh(ga[h1]) > sh(gb[h1]) and sh(ga[h2]) > sh(gb[h2]),
        txt=f"Sharpe {sh(gb):.3f}->{sh(ga):.3f} | H1 {sh(gb[h1]):.3f}->{sh(ga[h1]):.3f} | H2 {sh(gb[h2]):.3f}->{sh(ga[h2]):.3f}"))
kopf("P1", "ER", "BASIS"); kopf("P2", "EFF", "ER"); kopf("P3", "ODER", "EFF")
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"  {m} Hypothesen | BH q 0,10: {H.bh.sum()} | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:18s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r924_log.txt", "w").write("\n".join(LOG) + "\n")
