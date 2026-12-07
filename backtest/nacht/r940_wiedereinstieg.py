# r940: ORB-Wiedereinstieg nach fruehem Stop. Vorab r940_vorab.json. Aufruf: cd backtest/nacht && python3 r940_wiedereinstieg.py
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
    Z = []; sp = []; ers = []
    for tag, g in K[(K.m >= 570) & (K.m < 960)].groupby(K[(K.m >= 570) & (K.m < 960)].index.normalize()):
        if tag.day_of_week >= 5 or len(g) < 300: continue
        m, o, h, l, c = g.m.values, g.o.values.astype(float), g.h.values.astype(float), g.l.values.astype(float), g.c.values.astype(float)
        if m[0] == 570 and (m == 575).any() and (m == 955).any():
            i0 = int(np.flatnonzero(m == 575)[0]); iend = int(np.flatnonzero(m == 955)[0]); body = c[i0 - 1] - o[0]
            weg = abs(c[0] - o[0]) + np.abs(np.diff(c[:i0])).sum(); er = abs(body) / weg if weg > 0 else np.nan
            rel = er / np.mean(ers[-20:]) if len(ers) >= 15 and np.isfinite(er) else np.nan
            if np.isfinite(er): ers.append(er)
            if len(sp) >= 14 and abs(body) > 0.05 * np.mean(sp[-14:]):
                A = float(np.mean(sp[-14:])); d = 1 if body > 0 else -1; e = o[i0]; R = 0.1 * A
                x, k, s, typ = walk(o, h, l, c, i0, 1, d, e, e - d * R, e + d * 10 * R, iend)
                if typ == 1 and m[k] < 630 and k + 1 < iend and d * (c[k] - o[0]) > 0:
                    e2 = o[k + 1]; x2, _, _, _ = walk(o, h, l, c, k + 1, 1, d, e2, e2 - d * R, e2 + d * 10 * R, iend)
                    Z.append(dict(tag=tag, rel=rel, R=(d * (x2 - e2) - kost * e2) / R, k=kost * e2 / R))
        sp.append(h.max() - l.min())
    D = pd.DataFrame(Z).set_index("tag")
    for v, X in (("ER5", D[D.rel > 1]), ("alle", D)):
        j = X.index.year; L, P = j <= grenze, j > grenze; x = X.R
        E[(quelle, v)] = dict(n=len(x), pfL=pf(x[L]), pfP=pf(x[P]), nL=L.sum(), nP=P.sum(), p2=pf((X.R - X.k)[P]), p=pw(x.mean() / x.std() * np.sqrt(len(x))))
        e_ = E[(quelle, v)]; q(f"  {quelle:7s} {v:4s}: Wiedereinstiege {e_['n']:4d} | PF Lernen {e_['pfL']:.2f} (n {e_['nL']}) Pruefen {e_['pfP']:.2f} (n {e_['nP']}) dopp.K {e_['p2']:.2f} | p {e_['p']:.4f}")
ks = sorted(E, key=lambda k: E[k]["p"]); bh = set()
for i, k in enumerate(ks, 1):
    if E[k]["p"] <= 0.10 * i / len(ks): bh = set(ks[:i])
OK = [k for k in E if k in bh and min(E[k]["pfL"], E[k]["pfP"]) > 1.15 and E[k]["p2"] > 1 and min(E[k]["nL"], E[k]["nP"]) >= 40]
q(f"r940 - ORB-Wiedereinstieg | BESTANDEN: {OK or 'keine'}")
open("r940_log.txt", "w").write("\n".join(LOG) + "\n")
