# r844: r842-Regel unveraendert auf 8 Indizes (HistData M1 2013-2026). Vorab r844_vorab.json. Aufruf: cd backtest/nacht && python3 r844_orb_indizes.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
src = open("r842_orb_netz.py").read(); exec(src[src.index("@numba.njit(cache=True)\ndef pfad_exit"):src.index("@numba.njit(cache=True)\ndef burst")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
IDX = {"NSXUSD": ("America/New_York", 570, 960), "SPXUSD": ("America/New_York", 570, 960), "GRXEUR": ("Europe/Berlin", 540, 1050), "UKXGBP": ("Europe/London", 480, 990),
       "FRXEUR": ("Europe/Paris", 540, 1050), "JPXJPY": ("Asia/Tokyo", 540, 900), "HKXHKD": ("Asia/Hong_Kong", 570, 960), "AUXAUD": ("Australia/Sydney", 600, 960)}
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
E = {}
q("r844 - 5-Min-ORB (Koerper > 0,1 ATR, Stop 0,1 ATR, Ziel 10R) auf 8 Indizes, HistData M1 2013-2026, Ergebnis in R, Kosten 0,01 %")
for sym, (tz, auf, zu) in IDX.items():
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{sym}_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
    lt = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert(tz).tz_localize(None)
    K.index = lt; mm = lt.hour * 60 + lt.minute; K = K[(mm >= auf) & (mm < zu)].copy()
    K["m"] = ((K.index.hour * 60 + K.index.minute) - auf + 570).astype(np.int64)                 # auf 09:30-Raster verschoben (Logik von r842 unveraendert)
    sp, Z = [], []
    for tag, g in K.groupby(K.index.normalize()):
        if len(g) < 0.6 * (zu - auf): continue
        if len(sp) >= 14 and g.m.iloc[0] <= 571:
            atr = float(np.mean(sp[-14:])); a = (g.m.values, g.o.values, g.h.values, g.l.values, g.c.values)
            mm2 = a[0].copy(); mm2[mm2 >= 570 + (zu - auf) - 5] = 955                                # Ausstieg 5 Min vor Kassa-Schluss = "955" im Raster
            p, e = orb(mm2, a[1], a[2], a[3], a[4], 5, 0.10 * atr, 1, 0.10 * atr, 10.0)
            if np.isfinite(p): Z.append(dict(tag=tag, r1=(p - 0.0001 * e) / (0.1 * atr), r2=(p - 0.0002 * e) / (0.1 * atr)))
        sp.append(g.h.max() - g.l.min())
    R = pd.DataFrame(Z).set_index("tag"); j = R.index.year; L, P = j <= 2019, j >= 2020; x = R.r1
    E[sym] = dict(pfL=pf(x[L]), pfP=pf(x[P]), nL=L.sum(), nP=P.sum(), p2=pf(R.r2[P]), p=pw(x.mean() / x.std() * np.sqrt(len(x))))
    e = E[sym]; jj = x.groupby(j).sum()
    q(f"  {sym}: Trades {len(x)} ({len(x) / max(len(sp), 1):.2f}/Tag) | PF Lernen {e['pfL']:.2f} Pruefen {e['pfP']:.2f} (0,02 %: {e['p2']:.2f}) | Jahre im Plus {(jj > 0).sum()}/{len(jj)} | {x.sum():+.0f} R | p {e['p']:.4f}")
ps = sorted(E, key=lambda k: E[k]["p"]); bh = set()
for i, k in enumerate(ps, 1):
    if E[k]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
OK = [k for k in E if k in bh and min(E[k]["pfL"], E[k]["pfP"]) > 1.15 and min(E[k]["nL"], E[k]["nP"]) >= 40 and E[k]["p2"] > 1.0]
q(f"=============== ERGEBNIS r844: bestanden {OK or 'keine'}")
open("r844_log.txt", "w").write("\n".join(LOG) + "\n")
