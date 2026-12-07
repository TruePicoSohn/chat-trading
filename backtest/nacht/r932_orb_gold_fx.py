# r932: ORB + ER5 auf Gold/Devisen-Sitzungen. Vorab r932_vorab.json. Aufruf: cd backtest/nacht && python3 r932_orb_gold_fx.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
src = open("r842_orb_netz.py").read(); exec(src[src.index("@numba.njit(cache=True)\ndef pfad_exit"):src.index("@numba.njit(cache=True)\ndef burst")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
M = {"XAU_COMEX": ("XAUUSD", "America/New_York", 500), "XAU_LON": ("XAUUSD", "America/New_York", 180), "XAU_NY": ("XAUUSD", "America/New_York", 570),
     "EURUSD_LON": ("EURUSD", "America/New_York", 180), "GBPUSD_LON": ("GBPUSD", "America/New_York", 180), "USDJPY_TOK": ("USDJPY", "Asia/Tokyo", 540)}
def kosten(sym, px):
    if sym == "XAUUSD": return 0.25 + 0.000028 * px
    return {"EURUSD": 1.1, "GBPUSD": 1.3, "USDJPY": 1.3}[sym] * (0.01 if sym.endswith("JPY") else 0.0001)
DAT = {}
E = {}
for nm, (sym, tz, auf) in M.items():
    if sym not in DAT:
        fs = sorted(glob.glob(f"/home/user/btc/histdata/{sym}_1m/*.parquet")) or sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{sym}_1m/*.parquet"))
        DAT[sym] = pd.concat([pd.read_parquet(f, columns=["t", "o", "h", "l", "c"]) for f in fs]).drop_duplicates("t").sort_values("t")
    K = DAT[sym].copy(); lt = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert(tz).tz_localize(None); K.index = lt
    mm = lt.hour * 60 + lt.minute; zu = auf + 300; K = K[(mm >= auf) & (mm < zu)].copy(); K["m"] = ((K.index.hour * 60 + K.index.minute) - auf + 570).astype(np.int64)
    sp, Z = [], []
    for tag, g in K.groupby(K.index.normalize()):
        if len(g) < 0.6 * 300 or tag.day_of_week >= 5: continue
        w5 = g[(g.m >= 570) & (g.m < 575)]; er = np.nan
        if len(w5) >= 4:
            weg = abs(w5.c.iloc[0] - w5.o.iloc[0]) + np.abs(np.diff(w5.c.values)).sum()
            if weg > 0: er = abs(w5.c.iloc[-1] - w5.o.iloc[0]) / weg
        if len(sp) >= 14 and g.m.iloc[0] <= 571:
            atr = float(np.mean(sp[-14:])); a = (g.m.values, g.o.values, g.h.values, g.l.values, g.c.values)
            mm2 = a[0].copy(); mm2[mm2 >= 570 + 300 - 5] = 955
            p, e = orb(mm2, a[1], a[2], a[3], a[4], 5, 0.05 * atr, 1, 0.10 * atr, 10.0)
            if np.isfinite(p): k_ = kosten(sym, e); Z.append(dict(tag=tag, er=er, r1=(p - k_) / (0.1 * atr), r2=(p - 2 * k_) / (0.1 * atr)))
        sp.append(g.h.max() - g.l.min())
    R = pd.DataFrame(Z).set_index("tag"); R["rel"] = R.er / R.er.rolling(20, min_periods=15).mean().shift(1)
    for v, X in (("U", R), ("F", R[R.rel > 1])):
        j = X.index.year; L, P = j <= 2019, j >= 2020; x = X.r1
        E[(nm, v)] = dict(pfL=pf(x[L]), pfP=pf(x[P]), nL=L.sum(), nP=P.sum(), p2=pf(X.r2[P]), p=pw(x.mean() / x.std() * np.sqrt(len(x))), mL=x[L].mean(), mP=x[P].mean())
        e = E[(nm, v)]; q(f"  {nm:10s} {'ohne' if v == 'U' else 'ER5 '}: n {len(x):4d} | PF Lernen {e['pfL']:.2f} ({e['mL']:+.3f}) Pruefen {e['pfP']:.2f} ({e['mP']:+.3f}) dopp.K {e['p2']:.2f} | p {e['p']:.4f}")
F = {k[0]: v for k, v in E.items() if k[1] == "F"}; ps = sorted(F, key=lambda k: F[k]["p"]); bh = set()
for i, k in enumerate(ps, 1):
    if F[k]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
OK = [k for k in F if k in bh and min(F[k]["pfL"], F[k]["pfP"]) > 1.15 and min(F[k]["nL"], F[k]["nP"]) >= 40 and F[k]["p2"] > 1.0]
q(f"r932 - ORB + ER5 Gold/Devisen: BH {sorted(bh) or 'keine'} | BESTANDEN {OK or 'keine'}")
open("r932_log.txt", "w").write("\n".join(LOG) + "\n")
