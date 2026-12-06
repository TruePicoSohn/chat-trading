# r902: Zerlegung ORB x EFF (Volumen oder Koerpergroesse?). Vorab r902_vorab.json. Aufruf: cd backtest/nacht && python3 r902_zerlegung.py
import numpy as np, pandas as pd
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")]); exec(s01[s01.index("X = pd.read_parquet"):s01.index("H = []")])
o900 = K.o[mi == 540]; o900.index = o900.index.normalize(); o900 = o900[~o900.index.duplicated()]
LOG = []
def relb(x, nb): return x / x.rolling(nb, min_periods=int(0.75 * nb)).mean().shift(1)
body, vol = (E5.c - E5.o).abs(), E5.v
D = O.copy(); D = D[relb(body / vol, 50).reindex(D.index).notna()]
D["EFF"] = (relb(body / vol, 20) > 1).reindex(D.index).astype(bool); D["BODY"] = (relb(body, 20) > 1).reindex(D.index).astype(bool)
D["A1"] = (np.sign(o930 - o900).reindex(D.index) == D.d)
q(f"r902 - ORB {len(D)} Trades | Anteil EFF {D.EFF.mean():.0%} BODY {D.BODY.mean():.0%} | Uebereinstimmung EFF/BODY {(D.EFF == D.BODY).mean():.0%}")
for a in (True, False):
    for b in (True, False):
        s = D.R[(D.EFF == a) & (D.BODY == b)]; q(f"  EFF {'ja ' if a else 'nein'} BODY {'ja ' if b else 'nein'}: n {len(s):4d} Mittel {s.mean():+.3f} R")
n = 250; ev = np.arange(len(D)) >= n; h1, h2 = (D.index.year <= 2017)[ev], (D.index.year > 2017)[ev]
W = {"EFF": adaptiv(D.R, D.EFF, n), "BODY": adaptiv(D.R, D.BODY, n), "A1": adaptiv(D.R, D.A1, n)}
k = D.EFF.astype(int).values + D.A1.astype(int).values; w3 = np.ones(len(D)); r = D.R.values
for i in range(n, len(D)):
    kk, rr = k[i - n:i], r[i - n:i]
    if (kk == 2).any() and (kk == 0).any() and rr[kk == 2].mean() - rr[kk == 0].mean() > 0: w3[i] = (0.5, 1.0, 1.5)[k[i]]
W["KOMB"] = w3; W["BASIS"] = np.ones(len(D))
H = []
def kopf(nm, a, b):
    ga, gb = (D.R * W[a])[ev], (D.R * W[b])[ev]; d = ga - gb; t = d.mean() / d.std() * np.sqrt(len(d))
    beide = sh(ga[h1]) > sh(gb[h1]) and sh(ga[h2]) > sh(gb[h2])
    H.append(dict(k=f"{nm} {a} vs {b}", p=pw(t), beide=beide, txt=f"Sharpe {sh(gb):.3f}->{sh(ga):.3f} | H1 {sh(gb[h1]):.3f}->{sh(ga[h1]):.3f} | H2 {sh(gb[h2]):.3f}->{sh(ga[h2]):.3f} | Summe {gb.sum():+.0f}->{ga.sum():+.0f} R"))
kopf("Z1", "BODY", "BASIS"); kopf("Z2", "EFF", "BODY"); kopf("Z3", "EFF", "A1"); kopf("Z4", "KOMB", "EFF")
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"\n  {m} Hypothesen | BH q 0,10: {H.bh.sum()} | BESTANDEN: {H.ok.sum()}")
for r_ in H.itertuples(): q(f"  {r_.k:18s} {r_.txt} | p {r_.p:.4f} | {'beide' if r_.beide else '-'} {'BH' if r_.bh else '-'} {'BESTANDEN' if r_.ok else 'nicht'}")
q("\n  Nachbarn EFF (Basis Vortage x Schwelle): Sharpe gesamt | beide Haelften besser")
ok = 0
for nb in (10, 20, 50):
    for th in (0.8, 1.0, 1.25):
        b = (relb(body / vol, nb) > th).reindex(D.index).astype(bool); w = adaptiv(D.R, b, n); g = (D.R * w)[ev]; R2 = D.R[ev]
        be = sh(g[h1]) > sh(R2[h1]) and sh(g[h2]) > sh(R2[h2]); ok += be
        q(f"    {nb:2d} Tage, > {th:.2f}: {sh(R2):.3f}->{sh(g):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g[h1]):.3f} H2 {sh(R2[h2]):.3f}->{sh(g[h2]):.3f} | {'ja' if be else '-'}")
q(f"  -> {ok} von 9 in beiden Haelften besser")
q("  EFF-Filter je Jahr (b-Mittel / nicht-b-Mittel R): " + " ".join(f"{j}:{D.R[(D.index.year == j) & D.EFF].mean():+.2f}/{D.R[(D.index.year == j) & ~D.EFF].mean():+.2f}" for j in sorted(set(D.index.year))))
pd.DataFrame({"R": D.R, "d": D.d, "EFF": D.EFF, "BODY": D.BODY, "A1": D.A1, "wEFF": W["EFF"], "wKOMB": W["KOMB"]}).to_parquet("r902_orb_eff.parquet")
open("r902_log.txt", "w").write("\n".join(LOG) + "\n")
