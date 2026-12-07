# r960: Gao-Intraday-Momentum mit glatter erster halber Stunde. Vorab r960_vorab.json. Aufruf: cd backtest/nacht && python3 r960_gao_er.py
import glob, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
E = {}
for quelle, pfad, kost, grenze in (("Futures", "/home/user/btc/databento/NQ_1m/*.parquet", 0.00006, 2017), ("CFD", "/home/user/ftmo-1/histdata_m1/NSXUSD_1m/*.parquet", 0.0001, 2019)):
    K = pd.concat([pd.read_parquet(f, columns=["t", "o", "h", "l", "c"]) for f in sorted(glob.glob(pfad))]).drop_duplicates("t").sort_values("t")
    ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); K.index = ny; K["m"] = ny.hour * 60 + ny.minute
    R = K[(K.m >= 570) & (K.m < 960)]; tg = R.index.normalize()
    D = R.groupby(tg).agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), n_=("h", "size")); D = D[D.n_ >= 300]
    s = R[(R.m >= 570) & (R.m < 600)].copy(); s["tg"] = s.index.normalize(); s["schritt"] = np.where(s.m == 570, (s.c - s.o).abs(), s.groupby("tg").c.diff().abs())
    G = s.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum"), n_=("c", "size")); G = G[(G.n_ >= 25) & (G.weg > 0)]
    er = (G.c - G.o).abs() / G.weg; err = er / er.rolling(20, min_periods=15).mean().shift(1)
    o1530 = R.o[R.m == 930].groupby(tg[R.m == 930]).first(); c1559 = R.c[R.m == 959].groupby(tg[R.m == 959]).first()
    vc = D.c.shift(1); atr = (D.h - D.l).rolling(14).mean().shift(1); Z = []
    for t in D.index:
        if t not in G.index or t not in o1530.index or t not in c1559.index or not np.isfinite(vc.get(t, np.nan)) or not np.isfinite(atr.get(t, np.nan)): continue
        mv = G.c[t] - vc[t]
        if abs(mv) <= 0.1 * atr[t]: continue
        d = np.sign(mv); e, x = o1530[t], c1559[t]; Z.append(dict(tag=t, rel=err.get(t, np.nan), r1=d * (x / e - 1) - kost, r2=d * (x / e - 1) - 2 * kost))
    Zd = pd.DataFrame(Z).set_index("tag")
    for v, X in (("ER30", Zd[Zd.rel > 1]), ("ohne", Zd)):
        j = X.index.year; L, P = j <= grenze, j > grenze; x = X.r1
        E[(quelle, v)] = dict(pfL=pf(x[L]), pfP=pf(x[P]), nL=L.sum(), nP=P.sum(), p2=pf(X.r2[P]), p=pw(x.mean() / x.std() * np.sqrt(len(x))))
        e_ = E[(quelle, v)]; q(f"  {quelle:7s} {v:4s}: n {len(x):4d} | PF Lernen {e_['pfL']:.2f} Pruefen {e_['pfP']:.2f} dopp.K {e_['p2']:.2f} | Mittel {x.mean() * 100:+.4f} % | p {e_['p']:.4f}")
F = {k[0]: v for k, v in E.items() if k[1] == "ER30"}; ks = sorted(F, key=lambda k: F[k]["p"]); bh = set()
for i, k in enumerate(ks, 1):
    if F[k]["p"] <= 0.10 * i / len(ks): bh = set(ks[:i])
ok = all(k in bh and min(F[k]["pfL"], F[k]["pfP"]) > 1.15 and F[k]["p2"] > 1 and min(F[k]["nL"], F[k]["nP"]) >= 40 for k in F)
q(f"r960 - Gao + glatte erste halbe Stunde | {'BESTANDEN' if ok else 'nicht bestanden'}")
open("r960_log.txt", "w").write("\n".join(LOG) + "\n")
