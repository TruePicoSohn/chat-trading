# r953: Nasdaq-ER5 als Bestaetigung fuer BTC_T1/T2. Vorab r953_vorab.json. Aufruf: cd backtest/nacht && python3 r953_btc_nq.py
import numpy as np, pandas as pd
s19 = open("r919_breit_adaptiv.py").read(); exec(s19[:s19.index("X = pd.read_parquet")])
F = pd.read_parquet("r924_orb_er.parquet")      # nur ORB-Tage; fuer alle Tage neu rechnen:
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")])
s = (mi >= 570) & (mi < 575); W5 = K[s].copy(); W5["tg"] = tag[s]; W5["mi"] = mi[s]
W5["schritt"] = np.where(W5.mi == 570, (W5.c - W5.o).abs(), W5.groupby("tg").c.diff().abs())
g = W5.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum"), n_=("c", "size")); g = g[(g.n_ >= 4) & (g.weg > 0)]
er = rel((g.c - g.o).abs() / g.weg); ri = np.sign(g.c - g.o)
X = pd.read_parquet("r866_trades.parquet"); E = []; LOG = []
for k, bot, n, mitR in (("Q1", "BTC_T1", 150, False), ("Q2", "BTC_T2", 80, False), ("Q3", "BTC_T1", 150, True), ("Q4", "BTC_T2", 80, True)):
    D = X[X.bot == bot].set_index("tag").sort_index(); D = D[er.reindex(D.index).notna()]
    b = er.reindex(D.index) > 1
    if mitR: b = b & (ri.reindex(D.index) == D.d)
    p, beide, s0, s1, mm = bewerte(D, b, n, 2022); E.append(dict(k=f"{k} {bot}{' +Richtung' if mitR else ''}", p=p, beide=beide, txt=f"n {mm:3d} | Sharpe {s0:.3f}->{s1:.3f} | b/nicht {D.R[b].mean():+.3f}/{D.R[~b].mean():+.3f} (Anteil {b.mean():.0%})"))
E = pd.DataFrame(E).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & E.beide & (E.p < 0.05)
q(f"r953 - Nasdaq-ER5 fuer BTC-Bots | BESTANDEN: {E.ok.sum()}")
for r in E.itertuples(): q(f"  {r.k:20s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r953_log.txt", "w").write("\n".join(LOG) + "\n")
