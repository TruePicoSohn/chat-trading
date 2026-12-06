# r919: 80 adaptive Filter (r866-Merkmale x 4 Bots). Vorab r919_vorab.json. Aufruf: cd backtest/nacht && python3 r919_breit_adaptiv.py
import numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
def adaptiv(R, b, n):
    w = np.ones(len(R)); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = 1.5 if b[i] else 0.5
    return w
def bewerte(D, b, n, grenze):
    w = adaptiv(D.R, b, n); ev = np.arange(len(D)) >= n; R2 = D.R[ev]; g = R2 * (w[ev] / w[ev].mean()); d = g - R2
    t = d.mean() / d.std() * np.sqrt(len(d)) if d.std() > 0 else 0; h1, h2 = R2.index.year <= grenze, R2.index.year > grenze
    return pw(t), (sh(g[h1]) > sh(R2[h1]) and sh(g[h2]) > sh(R2[h2])), sh(R2), sh(g), len(R2)
X = pd.read_parquet("r866_trades.parquet")
RICHT = ["D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "W1", "W2", "H1", "H4", "G1"]; REG = ["R1", "R2", "R3", "R4", "R5", "R6"]
BOT = {"ORB": (250, 2017), "GOLD": (100, 2017), "BTC_T1": (150, 2022), "BTC_T2": (80, 2022)}
E = []
for bot, (n, gr) in BOT.items():
    B = X[X.bot == bot].set_index("tag").sort_index()
    for f in RICHT + REG:
        x = B[f]; ok = x.notna(); D = B[ok]
        if len(D) < n + 50: continue
        b = (D[f] == D.d) if f in RICHT else D[f].astype(bool)
        p, beide, s0, s1, m_ = bewerte(D, b, n, gr); E.append(dict(bot=bot, f=f, p=p, beide=beide, s0=s0, s1=s1, n=m_, nn=n, gr=gr))
E = pd.DataFrame(E).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & E.beide & (E.p < 0.05)
q(f"r919 - {m} adaptive Filter | BH q 0,10: {E.bh.sum()} | BESTANDEN: {E.ok.sum()} | p < 0,05: {(E.p < 0.05).sum()} (Zufall ~{0.05 * m:.0f}) | beide Haelften besser: {E.beide.sum()}")
for r in E.head(15).itertuples(): q(f"  {r.bot:6s} {r.f:3s} n {r.n:4d} | Sharpe {r.s0:.3f}->{r.s1:.3f} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
for r in E[E.ok].itertuples():
    B = X[X.bot == r.bot].set_index("tag").sort_index(); D = B[B[r.f].notna()]; b = (D[r.f] == D.d) if r.f in RICHT else D[r.f].astype(bool)
    q(f"  Nachbarn {r.bot} {r.f}: " + " | ".join(f"n {nn}: p {bewerte(D, b, nn, r.gr)[0]:.4f} beide {bewerte(D, b, nn, r.gr)[1]}" for nn in (int(r.nn * 0.6), int(r.nn * 1.5))))
E.to_csv("r919_ergebnis.csv", index=False); open("r919_log.txt", "w").write("\n".join(LOG) + "\n")
