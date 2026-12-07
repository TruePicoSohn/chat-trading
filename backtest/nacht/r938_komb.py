# r938: A1 + Pfad-Effizienz kombiniert. Vorab r938_vorab.json. Aufruf: cd backtest/nacht && python3 r938_komb.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
def adaptiv(R, b, n=250):
    w = np.ones(len(R)); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = 1.5 if b[i] else 0.5
    return w
def adaptiv3(R, k, n=250):
    w = np.ones(len(R)); r = R.values
    for i in range(n, len(R)):
        rr, kk = r[i - n:i], k[i - n:i]
        if (kk == 2).any() and (kk == 0).any() and rr[kk == 2].mean() - rr[kk == 0].mean() > 0: w[i] = (0.5, 1.0, 1.5)[k[i]]
    return w
def er5(K):
    W5 = K[(K.m >= 570) & (K.m < 575)].copy(); W5["tg"] = W5.index.normalize()
    W5["schritt"] = np.where(W5.m == 570, (W5.c - W5.o).abs(), W5.groupby("tg").c.diff().abs())
    g = W5.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum"), n_=("c", "size")); g = g[(g.n_ >= 4) & (g.weg > 0)]
    e = (g.c - g.o).abs() / g.weg; return e / e.rolling(20, min_periods=15).mean().shift(1)
H = []
def kopf(nm, D, einzel, grenze):
    D = D.dropna(subset=["er"]); k = (D.a1.astype(int) + (D.er > 1).astype(int)).values
    wK = adaptiv3(D.R, k); wE = adaptiv(D.R, D.a1 if einzel == "A1" else (D.er > 1))
    ev = np.arange(len(D)) >= 250; R2 = D.R[ev]; gK = R2 * (wK[ev] / wK[ev].mean()); gE = R2 * (wE[ev] / wE[ev].mean()); d = gK - gE
    t = d.mean() / d.std() * np.sqrt(len(d)); h1, h2 = R2.index.year <= grenze, R2.index.year > grenze; be = sh(gK[h1]) > sh(gE[h1]) and sh(gK[h2]) > sh(gE[h2])
    H.append(dict(k=nm, p=pw(t), beide=be, txt=f"n {len(R2):4d} | Sharpe {einzel} {sh(gE):.3f} -> KOMB {sh(gK):.3f} | H1 {sh(gE[h1]):.3f}->{sh(gK[h1]):.3f} H2 {sh(gE[h2]):.3f}->{sh(gK[h2]):.3f}"))
# Futures
s93 = open("r893_kern_adaptiv.py").read(); exec(s93[:s93.index("R, b = KA.R")]); K["m"] = mi; ERf = er5(K)
KAf = pd.DataFrame({"R": KA.R, "a1": KA.best.astype(bool), "er": ERf.reindex(KA.index)})
A1 = np.sign(o930 - o900).reindex(O.index) == O.d; Of = pd.DataFrame({"R": O.R, "a1": A1.astype(bool), "er": ERf.reindex(O.index)})
kopf("K1 KA Futures", KAf, "A1", 2017); kopf("K3 ORB Futures", Of, "ER", 2017)
# CFD
s95 = open("r895_cfd.py").read(); exec(s95[:s95.index("out = []")]); ERc = er5(K)
for nm, key, einzel, lab in (("KA", "KA", "A1", "K2 KA CFD"), ("ORB", "ORB", "ER", "K4 ORB CFD")):
    D = pd.DataFrame(Z[key]).set_index("tag").sort_index(); D = pd.DataFrame({"R": D.R, "a1": D.b.astype(bool), "er": ERc.reindex(D.index)}); kopf(lab, D, einzel, 2019)
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"r938 - A1 + ER5 kombiniert | {m} Hypothesen | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:14s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r938_log.txt", "w").write("\n".join(LOG) + "\n")
