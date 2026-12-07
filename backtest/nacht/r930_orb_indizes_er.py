# r930: ORB + leichte Eroeffnung (ER5) auf 7 Index-CFDs. Vorab r930_vorab.json. Aufruf: cd backtest/nacht && python3 r930_orb_indizes_er.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
src = open("r842_orb_netz.py").read(); exec(src[src.index("@numba.njit(cache=True)\ndef pfad_exit"):src.index("@numba.njit(cache=True)\ndef burst")].replace("@numba.njit(cache=True)", "@numba.njit"))
s44 = open("r844_orb_indizes.py").read(); exec(s44[s44.index("IDX = {"):s44.index("E = {}")])
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
E = {}
for sym, (tz, auf, zu) in IDX.items():
    if sym == "NSXUSD": continue
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{sym}_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
    lt = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert(tz).tz_localize(None)
    K.index = lt; mm = lt.hour * 60 + lt.minute; K = K[(mm >= auf) & (mm < zu)].copy(); K["m"] = ((K.index.hour * 60 + K.index.minute) - auf + 570).astype(np.int64)
    sp, Z = [], []
    for tag, g in K.groupby(K.index.normalize()):
        if len(g) < 0.6 * (zu - auf): continue
        w5 = g[(g.m >= 570) & (g.m < 575)]
        er = np.nan
        if len(w5) >= 4:
            weg = abs(w5.c.iloc[0] - w5.o.iloc[0]) + np.abs(np.diff(w5.c.values)).sum()
            if weg > 0: er = abs(w5.c.iloc[-1] - w5.o.iloc[0]) / weg
        if len(sp) >= 14 and g.m.iloc[0] <= 571:
            atr = float(np.mean(sp[-14:])); a = (g.m.values, g.o.values, g.h.values, g.l.values, g.c.values)
            mm2 = a[0].copy(); mm2[mm2 >= 570 + (zu - auf) - 5] = 955
            p, e = orb(mm2, a[1], a[2], a[3], a[4], 5, 0.05 * atr, 1, 0.10 * atr, 10.0)
            Z.append(dict(tag=tag, er=er, r1=(p - 0.0001 * e) / (0.1 * atr) if np.isfinite(p) else np.nan, r2=(p - 0.0002 * e) / (0.1 * atr) if np.isfinite(p) else np.nan))
        sp.append(g.h.max() - g.l.min())
    R = pd.DataFrame(Z).set_index("tag"); R["rel"] = R.er / R.er.rolling(20, min_periods=15).mean().shift(1); R = R.dropna(subset=["r1"])
    for v, X in (("U", R), ("F", R[R.rel > 1])):
        j = X.index.year; L, P = j <= 2019, j >= 2020; x = X.r1
        E[(sym, v)] = dict(pfL=pf(x[L]), pfP=pf(x[P]), nL=L.sum(), nP=P.sum(), p2=pf(X.r2[P]), p=pw(x.mean() / x.std() * np.sqrt(len(x))), mL=x[L].mean(), mP=x[P].mean())
        e = E[(sym, v)]
        q(f"  {sym} {'ohne Filter' if v == 'U' else 'mit ER5   '}: n {len(x):4d} | PF Lernen {e['pfL']:.2f} ({e['mL']:+.3f} R) Pruefen {e['pfP']:.2f} ({e['mP']:+.3f} R) dopp.K {e['p2']:.2f} | p {e['p']:.4f}")
F = {k[0]: v for k, v in E.items() if k[1] == "F"}; ps = sorted(F, key=lambda k: F[k]["p"]); bh = set()
for i, k in enumerate(ps, 1):
    if F[k]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
OK = [k for k in F if k in bh and min(F[k]["pfL"], F[k]["pfP"]) > 1.15 and min(F[k]["nL"], F[k]["nP"]) >= 40 and F[k]["p2"] > 1.0]
q(f"r930 - ORB + ER5 auf 7 Indizes: BH {sorted(bh) or 'keine'} | BESTANDEN {OK or 'keine'}")
open("r930_log.txt", "w").write("\n".join(LOG) + "\n")
