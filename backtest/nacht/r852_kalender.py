# r852: Wirtschaftskalender fuer Gold + Nasdaq. Vorab r852_vorab.json (Commit 7051c54). Aufruf: cd backtest/nacht && python3 r852_kalender.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
s9 = open("r849_ausstiege.py").read(); exec(s9[s9.index("@numba.njit(cache=True)"):s9.index("RASTER =")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
FOMC = {pd.Timestamp(z.strip()) for z in open("fomc_termine.txt") if z.strip()[:2] == "20"}
def nfp_regel(j, mo):                                                    # Release fuer Vormonat: 3. Freitag nach der Woche (So-Sa) mit dem 12. des Vormonats
    v = pd.Timestamp(j, mo, 1) - pd.Timedelta(days=1); d12 = pd.Timestamp(v.year, v.month, 12); sa = d12 + pd.Timedelta(days=(5 - d12.weekday()) % 7)
    return sa + pd.Timedelta(days=20)
NFPR = {nfp_regel(j, mo) for j in range(2010, 2027) for mo in range(1, 13)}
def lade(muster, sp=("o", "h", "l", "c")):
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(muster))]).drop_duplicates("t").sort_values("t")
    K.index = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); return K[list(sp)]
K = lade("/home/user/btc/databento/NQ_1m/*.parquet", ("o", "h", "l", "c", "v")); mi = K.index.hour * 60 + K.index.minute
K = K[(mi >= 480) & (mi < 960)].copy(); K["m"] = (K.index.hour * 60 + K.index.minute).astype(np.int64)
R = {k: {} for k in ("A1", "A2", "F1", "F2", "ORB", "O1", "O2")}; N08 = set(); sp = []
for tag, g in K.groupby(K.index.normalize()):
    rth = g[g.m >= 570]
    if len(rth) < 300: continue
    if len(sp) >= 14:
        atr = float(np.mean(sp[-14:])); m, o, h, l, c = g.m.values, g.o.values, g.h.values, g.l.values, g.c.values
        vor = g[(g.m >= 480) & (g.m < 510)]; b = g[g.m == 510]
        news = len(vor) >= 20 and len(b) == 1 and (b.h.iloc[0] - b.l.iloc[0]) > 4 * (vor.h - vor.l).median() and b.v.iloc[0] > 4 * vor.v.median()
        if news: N08.add(tag)
        def kerze(a, z):
            ia, iz = np.searchsorted(m, a), np.searchsorted(m, z)
            if iz >= len(m) or m[ia] != a or m[iz] != z: return 0, -1
            bd = c[iz - 1] - o[ia]; return (0, -1) if bd == 0 or abs(bd) <= 0.10 * atr else ((1 if bd > 0 else -1), iz)
        R0 = 0.10 * atr
        if news:
            d, i = kerze(510, 515)
            if d != 0:
                e = o[i]; R["A1"][tag] = (aus(m, o, h, l, c, i, e, d, R0, 10.0, 0, 0, 0, 955, 0) - 0.00006 * e) / R0
                R["A2"][tag] = (aus(m, o, h, l, c, i, e, -d, R0, 10.0, 0, 0, 0, 955, 0) - 0.00006 * e) / R0
        if tag in FOMC and tag >= pd.Timestamp("2013-03-01"):
            d, i = kerze(840, 845)
            if d != 0: e = o[i]; R["F1"][tag] = (aus(m, o, h, l, c, i, e, d, R0, 10.0, 0, 0, 0, 955, 0) - 0.00006 * e) / R0
            ia, iz = np.searchsorted(m, 840), np.searchsorted(m, 855)
            if iz < len(m) and m[ia] == 840 and m[iz] == 855 and abs(c[iz - 1] - o[ia]) > 0.15 * atr:
                d = 1 if c[iz - 1] > o[ia] else -1; e = o[iz]; R["F2"][tag] = (aus(m, o, h, l, c, iz, e, d, 0.25 * atr, 2.0, 0, 0, 0, 955, 0) - 0.00006 * e) / (0.25 * atr)
        d, i = kerze(570, 575)
        if d != 0:
            e = o[i]; r = (aus(m, o, h, l, c, i, e, d, R0, 10.0, 0, 0, 0, 955, 0) - 0.00006 * e) / R0; R["ORB"][tag] = r
            if news:
                i0830, i0929 = np.searchsorted(m, 510), np.searchsorted(m, 570) - 1; nd = np.sign(c[i0929] - o[i0830])
                if nd == d: R["O1"][tag] = r
            else: R["O1"][tag] = r; R["O2"][tag] = r
    sp.append(rth.h.max() - rth.l.min())
alle_tage = sorted({t for t in K.index.normalize().unique()})
nfp_in = [t for t in NFPR if t in set(alle_tage)]; treff = np.mean([t in N08 for t in nfp_in])
q(f"r852 - Kalender: N08-Tage {len(N08)} ({len(N08) / 16.4:.0f}/Jahr) | davon NFP-Regeltage erkannt: {treff:.0%} von {len(nfp_in)} | FOMC ab 2013-03: {len([t for t in FOMC if t >= pd.Timestamp('2013-03-01')])}")
# Gold
G = lade("/home/user/btc/histdata/XAUUSD_1m/*.parquet"); td = (G.index + pd.Timedelta(hours=6)).normalize()
D = G.groupby(td).agg(H=("h", "max"), L=("l", "min"), C=("c", "last")); D = D[D.index.day_of_week < 5]
tr = np.maximum(D.H - D.L, np.maximum((D.H - D.C.shift()).abs(), (D.L - D.C.shift()).abs())); ATRG = tr.rolling(20).mean().shift(1)
gm = (G.index.hour * 60 + G.index.minute).to_numpy().astype(np.int64); go, gh, gl, gc = (G[k].to_numpy() for k in "ohlc"); gi = G.index
for k in ("G1", "G2", "G3"): R[k] = {}
def gold(tag, a, z, t_aus, namen, fade=False):
    if tag not in ATRG.index or not np.isfinite(ATRG[tag]): return
    atr = ATRG[tag]; i0 = gi.searchsorted(tag + pd.Timedelta(minutes=a)); i1 = gi.searchsorted(tag + pd.Timedelta(minutes=z)); i2 = gi.searchsorted(tag + pd.Timedelta(minutes=t_aus))
    if i2 >= len(gi) or gm[i0] != a or gm[i1] != z or gi[i2].normalize() != tag: return
    bd = gc[i1 - 1] - go[i0]
    if bd == 0 or abs(bd) <= 0.10 * atr: return
    d = 1 if bd > 0 else -1; e = go[i1]; R0 = 0.10 * atr; sl_ = slice(i1, i2 + 1); mm = gm[sl_]
    R[namen[0]][tag] = (aus(mm, go[sl_], gh[sl_], gl[sl_], gc[sl_], 0, e, d, R0, 10.0, 0, 0, 0, t_aus, 0) - 0.00012 * e) / R0
    if fade: R[namen[1]][tag] = (aus(mm, go[sl_], gh[sl_], gl[sl_], gc[sl_], 0, e, -d, R0, 10.0, 0, 0, 0, t_aus, 0) - 0.00012 * e) / R0
for t in sorted(N08): gold(t, 510, 515, 985, ("G1", "G2"), fade=True)
for t in sorted(FOMC):
    if t >= pd.Timestamp("2013-03-01"): gold(t, 840, 845, 1015, ("G3",))
E = {}
for k in ("A1", "A2", "F1", "F2", "G1", "G2", "G3"):
    x = pd.Series(R[k]).sort_index(); j = x.index.year; gr = 2019 if k in ("F1", "F2", "G3") else 2017; L, P = j <= gr, j > gr
    E[k] = dict(pfL=pf(x[L]), pfP=pf(x[P]), nL=L.sum(), nP=P.sum(), p2=pf((x - 0.06)[P]), p=pw(x.mean() / x.std() * np.sqrt(len(x))) if len(x) > 2 else 1.0)
    e = E[k]; q(f"  {k}: Trades {len(x):4d} | PF Lernen {e['pfL']:.2f} (n {e['nL']}) Pruefen {e['pfP']:.2f} (n {e['nP']}) | doppelte Kosten ~{e['p2']:.2f} | {x.sum():+.0f} R | p {e['p']:.4f}")
ps = sorted(E, key=lambda k: E[k]["p"]); bh = set()
for i, k in enumerate(ps, 1):
    if E[k]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
OK = [k for k in E if k in bh and min(E[k]["pfL"], E[k]["pfP"]) > 1.15 and min(E[k]["nL"], E[k]["nP"]) >= 30 and E[k]["p2"] > 1.0]
for k in ("O1", "O2"):
    x, b = pd.Series(R[k]), pd.Series(R["ORB"]); jx, jb = x.index.year, b.index.year
    gut = all(pf(x[(jx <= 2017) == s]) > pf(b[(jb <= 2017) == s]) and x[(jx <= 2017) == s].sum() > b[(jb <= 2017) == s].sum() for s in (True, False))
    q(f"  Filter {k}: ORB {len(b)} -> {len(x)} Trades | PF Lernen {pf(b[jb <= 2017]):.2f} -> {pf(x[jx <= 2017]):.2f}, Pruefen {pf(b[jb > 2017]):.2f} -> {pf(x[jx > 2017]):.2f} | "
      f"Summe {b.sum():+.0f} -> {x.sum():+.0f} R -> {'BESSER' if gut else 'nicht besser'}")
    if gut: OK.append(k)
q(f"=============== ERGEBNIS r852: bestanden {OK or 'keine'}")
pd.DataFrame({k: pd.Series(v) for k, v in R.items()}).to_parquet("r852_R.parquet"); open("r852_log.txt", "w").write("\n".join(LOG) + "\n")
