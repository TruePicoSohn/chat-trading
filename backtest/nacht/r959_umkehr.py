# r959: Umkehr nach glattem Kassa-Schluss, ungesehene Indizes. Vorab r959_vorab.json. Aufruf: cd backtest/nacht && python3 r959_umkehr.py
import glob, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
M = {"SPXUSD": ("America/New_York", 570, 960, 0.0001), "GRXEUR": ("Europe/Berlin", 540, 1050, 0.00008), "UKXGBP": ("Europe/London", 480, 990, 0.0002), "JPXJPY": ("Asia/Tokyo", 540, 900, 0.0002)}
E = {}; SER = {}
for sym, (tz, auf, zu, kost) in M.items():
    K = pd.concat([pd.read_parquet(f, columns=["t", "o", "h", "l", "c"]) for f in sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{sym}_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
    lt = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert(tz).tz_localize(None); K.index = lt; K["m"] = lt.hour * 60 + lt.minute
    R = K[(K.m >= auf) & (K.m < zu)]; tg = R.index.normalize()
    D = R.groupby(tg).agg(h=("h", "max"), l=("l", "min"), n_=("h", "size")); D = D[D.n_ >= 0.6 * (zu - auf)]
    s = R[(R.m >= zu - 30)].copy(); s["tg"] = s.index.normalize(); s["schritt"] = s.groupby("tg").c.diff().abs()
    G = s.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum"), n_=("c", "size")); G = G[(G.n_ >= 20) & (G.weg > 0)]
    op = R.o[R.m == auf].groupby(tg[R.m == auf]).first(); atr = (D.h - D.l).rolling(14).mean().shift(1)
    er = (G.c - G.o).abs() / G.weg; err = er / er.rolling(20, min_periods=15).mean().shift(1); tage = D.index; Z = []
    for i in range(len(tage) - 1):
        t0, t1 = tage[i], tage[i + 1]
        if t0 not in G.index or t1 not in op.index or not np.isfinite(atr.get(t0, np.nan)) or not np.isfinite(err.get(t0, np.nan)): continue
        mv = G.c[t0] - G.o[t0]
        if abs(mv) <= 0.1 * atr[t0] or err[t0] <= 1: continue
        d = -np.sign(mv); e = G.c[t0]; x = op[t1]; nn = (t1 - t0).days
        Z.append(dict(tag=t0, r1=d * (x / e - 1) - kost - 0.0001 * nn, r2=d * (x / e - 1) - 2 * kost - 0.0002 * nn))
    X = pd.DataFrame(Z).set_index("tag"); j = X.index.year; L, P = j <= 2019, j >= 2020; x = X.r1; SER[sym] = x
    E[sym] = dict(pfL=pf(x[L]), pfP=pf(x[P]), nL=L.sum(), nP=P.sum(), p2=pf(X.r2[P]), p=pw(x.mean() / x.std() * np.sqrt(len(x))))
    e_ = E[sym]; q(f"  {sym}: n {len(x):4d} | PF Lernen {e_['pfL']:.2f} (n {e_['nL']}) Pruefen {e_['pfP']:.2f} (n {e_['nP']}) dopp.K {e_['p2']:.2f} | Mittel {x.mean() * 100:+.3f} % | p {e_['p']:.4f}")
ks = sorted(E, key=lambda k: E[k]["p"]); bh = set()
for i, k in enumerate(ks, 1):
    if E[k]["p"] <= 0.10 * i / len(ks): bh = set(ks[:i])
OK = [k for k in E if k in bh and min(E[k]["pfL"], E[k]["pfP"]) > 1.15 and E[k]["p2"] > 1 and min(E[k]["nL"], E[k]["nP"]) >= 40]
q(f"r959 - Umkehr nach glattem Kassa-Schluss (ungesehene Indizes) | BESTANDEN: {OK or 'keine'}")
pd.DataFrame(SER).to_parquet("r959_serien.parquet"); open("r959_log.txt", "w").write("\n".join(LOG) + "\n")
