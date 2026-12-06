# r911b (Diagnose): wirkt EFF nur bei kleinen ORB-Koerpern (0,05-0,1 ATR)? r866-ORB (th 0,05) nach Koerper/ATR geteilt. Aufruf: cd backtest/nacht && python3 r911b_eff_koerper.py
import numpy as np, pandas as pd
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")]); exec(s01[s01.index("X = pd.read_parquet"):s01.index("Nq = ")])
LOG = []
RT = fenster(570, 960); atr = (RT.c * 0 + K[(mi >= 570) & (mi < 960)].groupby(tag[(mi >= 570) & (mi < 960)]).agg(h=("h", "max"), l=("l", "min")).pipe(lambda x: x.h - x.l)).rolling(14).mean().shift(1)
eff = rel((E5.c - E5.o).abs() / E5.v); kb = ((E5.c - E5.o).abs() / atr)
D = O.copy(); D["eff"] = eff.reindex(D.index) > 1; D["kb"] = kb.reindex(D.index); D = D.dropna()
for lab, s in (("Koerper 0,05-0,10 ATR", D.kb < 0.10), ("Koerper >= 0,10 ATR", D.kb >= 0.10)):
    X_ = D[s]; r = []
    for jl, js in (("alle", slice(None)), ("bis 2017", X_.index.year <= 2017), ("ab 2018", X_.index.year > 2017)):
        Y_ = X_[js]; a, b = Y_.R[Y_.eff], Y_.R[~Y_.eff]; t = (a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b))
        r.append(f"{jl}: EFF {a.mean():+.3f} (n {len(a)}) / nicht {b.mean():+.3f} (n {len(b)}) p {pw(t):.3f}")
    q(f"r911b {lab:22s} n {len(X_):4d} Mittel {X_.R.mean():+.3f} | " + " | ".join(r))
open("r911b_log.txt", "w").write("\n".join(LOG) + "\n")
