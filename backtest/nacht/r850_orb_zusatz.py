# r850: Zusatzsignale rund um ORB 5 Min. Vorab r850_vorab.json. Aufruf: cd backtest/nacht && python3 r850_orb_zusatz.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
s9 = open("r849_ausstiege.py").read(); exec(s9[s9.index("@numba.njit(cache=True)"):s9.index("RASTER =")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
@numba.njit
def stopzeit(m, o, h, l, c, i0, e, d, R, tgt):
    """Wie aus() ohne Extras, gibt (Punkte, Index der Stop-Kerze oder -1, Stop-Kurs)."""
    sl = e - d * R; tp = e + d * tgt * R
    for i in range(i0, len(m)):
        if m[i] >= 955: return d * (o[i] - e), -1, 0.0
        a, b = (h[i], l[i]) if h[i] - o[i] < o[i] - l[i] else (l[i], h[i])
        for k in range(4):
            if k == 0 and i == i0: continue
            p = o[i] if k == 0 else (a if k == 1 else (b if k == 2 else c[i]))
            if (d == 1 and p <= sl) or (d == -1 and p >= sl): f = p if k == 0 else sl; return d * (f - e), i, f
            if (d == 1 and p >= tp) or (d == -1 and p <= tp): return d * ((p if k == 0 else tp) - e), -1, 0.0
    return d * (c[len(m) - 1] - e), -1, 0.0
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
K.index = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
mi = K.index.hour * 60 + K.index.minute; K = K[(mi >= 570) & (mi < 960)].copy(); K["m"] = (K.index.hour * 60 + K.index.minute).astype(np.int64)
sp, Z = [], []
for tag, g in K.groupby(K.index.normalize()):
    if len(g) < 300: continue
    if len(sp) >= 14 and g.m.iloc[0] == 570:
        atr = float(np.mean(sp[-14:])); m, o, h, l, c = g.m.values, g.o.values, g.h.values, g.l.values, g.c.values; z = {"tag": tag}
        def sig(a, b):                                                   # Kerze [a, b) -> (Richtung, Einstiegsindex) oder (0, -1)
            ia, ib = np.searchsorted(m, a), np.searchsorted(m, b)
            if ib >= len(m) or m[ia] != a or m[ib] != b: return 0, -1
            bd = c[ib - 1] - o[ia]
            return (0, -1) if bd == 0 or abs(bd) <= 0.10 * atr else ((1 if bd > 0 else -1), ib)
        d1, i1 = sig(570, 575); R0 = 0.10 * atr
        if d1 != 0:
            e = o[i1]; p, ist, f = stopzeit(m, o, h, l, c, i1, e, d1, R0, 10.0); z["ORB"] = (p - 0.00006 * e) / R0
            if ist >= 0 and m[ist] < 630:                               # gestoppt bis 10:30 -> Umkehr ab der Stop-Kerze (Rest der Kerze pessimistisch)
                z["U1"] = (aus(m, o, h, l, c, ist, f, -d1, R0, 10.0, 0.0, 0.0, 0.0, 955, 1) - 0.00006 * f) / R0
                z["U2"] = (aus(m, o, h, l, c, ist, f, -d1, 2 * R0, 5.0, 0.0, 0.0, 0.0, 955, 1) - 0.00006 * f) / R0
        else:
            d2, i2 = sig(575, 580)
            if d2 != 0: e = o[i2]; z["S2"] = (aus(m, o, h, l, c, i2, e, d2, R0, 10.0, 0.0, 0.0, 0.0, 955, 0) - 0.00006 * e) / R0
            else:
                d3, i3 = sig(580, 585)
                if d3 != 0: e = o[i3]; z["S3"] = (aus(m, o, h, l, c, i3, e, d3, R0, 10.0, 0.0, 0.0, 0.0, 955, 0) - 0.00006 * e) / R0
        Z.append(z)
    sp.append(g.h.max() - g.l.min())
R = pd.DataFrame(Z).set_index("tag"); E = {}
q(f"r850 - ORB-Zusatzsignale NQ {R.index[0].date()}..{R.index[-1].date()}, R je Trade (Einheit Stop 0,1 ATR), Kosten 0,006 %")
for nm in ("ORB", "S2", "S3", "U1", "U2"):
    x = R[nm].dropna(); j = x.index.year; L, P = j <= 2017, j >= 2018
    x2 = x - 0.00006 * 0  # doppelte Kosten: grob 0,06 R je Trade zusaetzlich (0,006 % bei Stop ~0,1 ATR ~ 0,1-0,2 % vom Kurs)
    E[nm] = dict(pfL=pf(x[L]), pfP=pf(x[P]), nL=L.sum(), nP=P.sum(), p=pw(x.mean() / x.std() * np.sqrt(len(x))), p2=pf((x - 0.06)[P]))
    e = E[nm]; q(f"  {nm:3s} Trades {len(x):5d} ({len(x) / len(R):.2f}/Tag) | PF Lernen {e['pfL']:.2f} Pruefen {e['pfP']:.2f} (doppelte Kosten ~{e['p2']:.2f}) | {x.sum():+.0f} R | p {e['p']:.4f}")
T = [k for k in E if k != "ORB"]; ps = sorted(T, key=lambda k: E[k]["p"]); bh = set()
for i, k in enumerate(ps, 1):
    if E[k]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
OK = [k for k in T if k in bh and min(E[k]["pfL"], E[k]["pfP"]) > 1.15 and min(E[k]["nL"], E[k]["nP"]) >= 40 and E[k]["p2"] > 1.0]
q(f"=============== ERGEBNIS r850: bestanden {OK or 'keine'}")
R.to_parquet("r850_R.parquet"); open("r850_log.txt", "w").write("\n".join(LOG) + "\n")
