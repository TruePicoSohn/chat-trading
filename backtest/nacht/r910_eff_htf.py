# r910: EFF Vortag/Nacht als adaptive Bestaetigung ORB/KA/KB. Vorab r910_vorab.json. Aufruf: cd backtest/nacht && python3 r910_eff_htf.py
import numpy as np, pandas as pd
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")]); exec(s01[s01.index("X = pd.read_parquet"):s01.index("H = []")])
LOG = []
RT = fenster(570, 960); effT = (rel((RT.c - RT.o).abs() / RT.v)).shift(1)               # Vortag (Zeile davor = voriger Handelstag)
o1800 = K.o[mi == 1080]; o1800.index = (o1800.index + pd.Timedelta(hours=6)).normalize(); o1800 = o1800[~o1800.index.duplicated()]
VNs = VN[VN.index.day_of_week < 5]; effN = rel(((o930 - o1800).abs()).reindex(VNs.index) / VNs)
KB = pd.read_parquet("r905_kb_fut.parquet")[["d", "R"]]
H = []
def teste(nm, D0, x, n=250):
    D = D0[x.reindex(D0.index).notna()].copy(); D["b"] = (x.reindex(D.index) > 1)
    w = adaptiv(D.R, D.b, n); g = D.R * w; R2, g2 = D.R.iloc[n:], g.iloc[n:]; d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
    h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; beide = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
    H.append(dict(k=nm, p=pw(t), beide=beide, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g2):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | H2 {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | b/nicht {D.R[D.b].mean():+.3f}/{D.R[~D.b].mean():+.3f} (Anteil {D.b.mean():.0%})"))
for nm, D0 in (("ORB", O), ("KA", KA), ("KB", KB)):
    teste(f"{ {'ORB': 'T1', 'KA': 'T2', 'KB': 'T3'}[nm]} {nm} x EFF_T", D0, effT)
for nm, D0 in (("ORB", O), ("KA", KA), ("KB", KB)):
    teste(f"{ {'ORB': 'T4', 'KA': 'T5', 'KB': 'T6'}[nm]} {nm} x EFF_N", D0, effN)
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"r910 - EFF Vortag/Nacht | {m} Hypothesen | BH q 0,10: {H.bh.sum()} | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:16s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r910_log.txt", "w").write("\n".join(LOG) + "\n")
