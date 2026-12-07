# r952: Gap-Fill an Tagen mit zerhackter Eroeffnung. Vorab r952_vorab.json. Aufruf: cd backtest/nacht && python3 r952_gapfill.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
s70 = open("r870_orb_weiter.py").read(); exec(s70[s70.index("@numba.njit(cache=True)\ndef walk"):s70.index("def weiter(")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
E = {}
for quelle, pfad, kost, grenze in (("Futures", "/home/user/btc/databento/NQ_1m/*.parquet", 0.00006, 2017), ("CFD", "/home/user/ftmo-1/histdata_m1/NSXUSD_1m/*.parquet", 0.0001, 2019)):
    K = pd.concat([pd.read_parquet(f, columns=["t", "o", "h", "l", "c"]) for f in sorted(glob.glob(pfad))]).drop_duplicates("t").sort_values("t")
    ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); K.index = ny; K["m"] = ny.hour * 60 + ny.minute
    Z = []; sp = []; ers = []; vc = None
    for tag, g in K[(K.m >= 570) & (K.m < 960)].groupby(K[(K.m >= 570) & (K.m < 960)].index.normalize()):
        if tag.day_of_week >= 5 or len(g) < 300: continue
        m, o, h, l, c = g.m.values, g.o.values.astype(float), g.h.values.astype(float), g.l.values.astype(float), g.c.values.astype(float)
        if m[0] == 570 and (m == 575).any() and (m == 955).any() and vc is not None:
            i0 = int(np.flatnonzero(m == 575)[0]); iend = int(np.flatnonzero(m == 955)[0]); body = c[i0 - 1] - o[0]
            weg = abs(c[0] - o[0]) + np.abs(np.diff(c[:i0])).sum(); er = abs(body) / weg if weg > 0 else np.nan
            rel = er / np.mean(ers[-20:]) if len(ers) >= 15 and np.isfinite(er) else np.nan
            if np.isfinite(er): ers.append(er)
            if len(sp) >= 14 and np.isfinite(rel):
                A = float(np.mean(sp[-14:])); gap = o[0] - vc; e = o[i0]
                if abs(gap) > 0.2 * A and (e - vc) * np.sign(gap) > 0:
                    d = -int(np.sign(gap)); R = 0.25 * A; tp = vc
                    if d * (tp - e) > 0:
                        x, _, _, _ = walk(o, h, l, c, i0, 1, d, e, e - d * R, tp, iend); Z.append(dict(tag=tag, rel=rel, r1=(d * (x - e) - kost * e) / R, r2=(d * (x - e) - 2 * kost * e) / R))
        sp.append(h.max() - l.min()); vc = c[-1]
    D = pd.DataFrame(Z).set_index("tag")
    for v, X in (("zerhackt", D[D.rel < 1]), ("alle", D)):
        j = X.index.year; L, P = j <= grenze, j > grenze; x = X.r1
        E[(quelle, v)] = dict(pfL=pf(x[L]), pfP=pf(x[P]), nL=L.sum(), nP=P.sum(), p2=pf(X.r2[P]), p=pw(x.mean() / x.std() * np.sqrt(len(x))))
        e_ = E[(quelle, v)]; q(f"  {quelle:7s} {v:8s}: n {len(x):4d} | PF Lernen {e_['pfL']:.2f} Pruefen {e_['pfP']:.2f} dopp.K {e_['p2']:.2f} | Mittel {x.mean():+.3f} R | p {e_['p']:.4f}")
F = {k[0]: v for k, v in E.items() if k[1] == "zerhackt"}; ks = sorted(F, key=lambda k: F[k]["p"]); bh = set()
for i, k in enumerate(ks, 1):
    if F[k]["p"] <= 0.10 * i / len(ks): bh = set(ks[:i])
OK = [k for k in F if k in bh and min(F[k]["pfL"], F[k]["pfP"]) > 1.15 and F[k]["p2"] > 1 and min(F[k]["nL"], F[k]["nP"]) >= 40]
q(f"r952 - Gap-Fill bei zerhackter Eroeffnung | BESTANDEN: {OK or 'keine'}")
open("r952_log.txt", "w").write("\n".join(LOG) + "\n")
