# r958: leichter Kassa-Schluss -> Fortsetzung ueber Nacht. Vorab r958_vorab.json. Aufruf: cd backtest/nacht && python3 r958_schluss.py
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
    D = R.groupby(tg).agg(h=("h", "max"), l=("l", "min"), n_=("h", "size")); D = D[D.n_ >= 300]
    s = R[(R.m >= 930) & (R.m < 960)].copy(); s["tg"] = s.index.normalize(); s["schritt"] = s.groupby("tg").c.diff().abs()
    G = s.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum"), n_=("c", "size")); G = G[(G.n_ >= 25) & (G.weg > 0)]
    o930 = R.o[R.m == 570].groupby(tg[R.m == 570]).first(); c959 = R.c[R.m == 599].groupby(tg[R.m == 599]).first()
    tage = D.index; atr = (D.h - D.l).rolling(14).mean().shift(1)
    er = (G.c - G.o).abs() / G.weg; err = er / er.rolling(20, min_periods=15).mean().shift(1)
    Z = []
    for i in range(len(tage) - 1):
        t0, t1 = tage[i], tage[i + 1]
        if t0 not in G.index or not np.isfinite(atr.get(t0, np.nan)) or t1 not in o930.index: continue
        mv = G.c[t0] - G.o[t0]
        if abs(mv) <= 0.1 * atr[t0] or not np.isfinite(err.get(t0, np.nan)) or err[t0] <= 1: continue
        d = np.sign(mv); e = G.c[t0]; n_n = (t1 - t0).days
        for k, x in (("bis 09:30", o930.get(t1, np.nan)), ("bis 10:00", c959.get(t1, np.nan))):
            if np.isfinite(x): Z.append(dict(tag=t0, k=k, r1=d * (x / e - 1) - kost - 0.0001 * n_n, r2=d * (x / e - 1) - 2 * kost - 0.0002 * n_n))
    Zd = pd.DataFrame(Z)
    for k, X in Zd.groupby("k"):
        X = X.set_index("tag"); j = X.index.year; L, P = j <= grenze, j > grenze; x = X.r1
        E[(quelle, k)] = dict(pfL=pf(x[L]), pfP=pf(x[P]), nL=L.sum(), nP=P.sum(), p2=pf(X.r2[P]), p=pw(x.mean() / x.std() * np.sqrt(len(x))))
        e_ = E[(quelle, k)]; q(f"  {quelle:7s} {k}: n {len(x):4d} | PF Lernen {e_['pfL']:.2f} Pruefen {e_['pfP']:.2f} dopp.K {e_['p2']:.2f} | Mittel {x.mean() * 100:+.3f} % | p {e_['p']:.4f}")
ks = sorted(E, key=lambda k: E[k]["p"]); bh = set()
for i, k in enumerate(ks, 1):
    if E[k]["p"] <= 0.10 * i / len(ks): bh = set(ks[:i])
ok1 = {k for k in E if k in bh and min(E[k]["pfL"], E[k]["pfP"]) > 1.15 and E[k]["p2"] > 1 and min(E[k]["nL"], E[k]["nP"]) >= 40}
OK = [h for h in ("bis 09:30", "bis 10:00") if ("Futures", h) in ok1 and ("CFD", h) in ok1]
q(f"r958 - leichter Kassa-Schluss ueber Nacht | BESTANDEN: {OK or 'keine'}")
open("r958_log.txt", "w").write("\n".join(LOG) + "\n")
