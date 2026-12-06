# r870: ORB 5 Min weiterdenken - Stop-and-Reverse (S1/S2), Wiedereinstieg (S3), Gewinner ueber Nacht (H1). Vorab r870_vorab.json (Commit 7c3a5f2).
# Aufruf: cd backtest/nacht && python3 r870_orb_weiter.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); KOST = 0.00006
@numba.njit(cache=True)
def walk(o, h, l, c, k0, s0, d, e, sl, tp, kend):
    k = k0; s = s0
    while k < kend:
        if h[k] - o[k] < o[k] - l[k]: nr, fr = h[k], l[k]
        else: nr, fr = l[k], h[k]
        while s < 3:
            p = o[k] if s == 0 else (nr if s == 1 else fr)
            if d == 1:
                if p <= sl: return (p if s == 0 else sl), k, s, 1
                if tp > 0 and p >= tp: return (p if s == 0 else tp), k, s, 2
            else:
                if p >= sl: return (p if s == 0 else sl), k, s, 1
                if tp > 0 and p <= tp: return (p if s == 0 else tp), k, s, 2
            s += 1
        k += 1; s = 0
    return o[kend], kend, 0, 0
def weiter(k, s): return (k, s + 1) if s < 2 else (k + 1, 0)
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/*.parquet"))]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
o, h, l, c = (K[x].to_numpy().astype(float) for x in "ohlc"); mi = (ny.hour * 60 + ny.minute).to_numpy(); dat = ny.normalize()
rth = (mi >= 570) & (mi < 960); idx = np.flatnonzero(rth)
tage = pd.Series(idx).groupby(dat[idx]).agg(["first", "last", "size"])
sp, Z = [], []
tl = list(tage.itertuples())
for n_, r in enumerate(tl):
    a, b, nn = r.first, r.last, r.size
    if nn < 300: continue
    rng_ = h[a:b + 1].max() - l[a:b + 1].min()
    if mi[a] == 570 and len(sp) >= 14:
        atr = float(np.mean(sp[-14:])); i935 = a + int(np.searchsorted(mi[a:b + 1], 575)); i1555 = a + int(np.searchsorted(mi[a:b + 1], 955))
        if mi[i935] == 575 and mi[i1555] == 955:
            body = c[i935 - 1] - o[a]
            if body != 0 and abs(body) > 0.05 * atr:
                d = 1 if body > 0 else -1; e = o[i935]; R = 0.1 * atr; sl = e - d * R; tp = e + d * 10 * R
                x, k, s, kind = walk(o, h, l, c, i935, 1, d, e, sl, tp, i1555)
                z = {"tag": r.Index, "base": d * (x - e) / R - KOST * e / R, "k": KOST * e / R}
                if kind == 1:
                    d2 = -d; e2 = x; k2, s2 = weiter(k, s); x2, _, _, _ = walk(o, h, l, c, k2, s2, d2, e2, e2 - d2 * R, e2 + d2 * 10 * R, i1555)
                    z["S1"] = d2 * (x2 - e2) / R - KOST * e2 / R
                    if mi[k] < 660: z["S2"] = z["S1"]
                    if mi[k] < 660:
                        i11 = a + int(np.searchsorted(mi[a:b + 1], 660))
                        for j in range(k + 1, i11):
                            if (d == 1 and h[j] >= e) or (d == -1 and l[j] <= e):
                                if d * (o[j] - e) >= 0: e3, k3, s3 = o[j], j, 1
                                else:
                                    nr = h[j] if h[j] - o[j] < o[j] - l[j] else l[j]
                                    e3 = e; k3, s3 = (j, 2) if d * (nr - e) >= 0 else (j + 1, 0)
                                x3, _, _, _ = walk(o, h, l, c, k3, s3, d, e3, e3 - d * R, e3 + d * 10 * R, i1555)
                                z["S3"] = d * (x3 - e3) / R - KOST * e3 / R; break
                if kind == 0 and d * (x - e) / R >= 2 and n_ + 1 < len(tl):
                    nx = tl[n_ + 1]; kn = nx.first
                    if mi[kn] == 570:
                        x4, _, _, _ = walk(o, h, l, c, i1555, 1, d, e, e, 0.0, kn)
                        naechte = (nx.Index - r.Index).days
                        z["H1"] = d * (x4 - x) / R - 0.0002 * naechte * x / R
                Z.append(z)
    sp.append(rng_)
R = pd.DataFrame(Z).set_index("tag")
ref = pd.read_parquet("r860_R.parquet")[0.05].dropna(); jj = R.index.intersection(ref.index)
q(f"r870 - ORB weiterdenken. Basis nachgebaut: {len(R)} Trades, mit r860 gleiche Tage {len(jj)}/{len(ref)}, Korr. {R.base[jj].corr(ref[jj]):.3f}, PF {pf(R.base):.2f}")
L, P = R.index.year <= 2017, R.index.year > 2017; E = []
for v in ("S1", "S2", "S3", "H1"):
    x = R[v].dropna(); xl, xp = x[x.index.year <= 2017], x[x.index.year > 2017]
    t = xl.mean() / xl.std() * np.sqrt(len(xl)); kost = KOST * 1.0
    x2p = xp - (R.k.reindex(xp.index) if v != 'H1' else 0.0)                       # doppelte Kosten (H1 hat keine zusaetzliche Runde)
    E.append(dict(v=v, n=len(x), nL=len(xl), nP=len(xp), pfL=pf(xl), pfP=pf(xp), mL=xl.mean(), mP=xp.mean(), p2=pf(x2p), p=pw(t), sP=xp.sum()))
E = pd.DataFrame(E).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & (E.pfP > 1.15) & (E.mP > 0) & (E.p2 > 1.0)
q(f"  Kosten je Trade im Schnitt {R.k.mean():.3f} R")
for r in E.itertuples():
    q(f"  {r.v}: Zusatz-Trades {r.n:4d} | Lernen n {r.nL} PF {r.pfL:.2f} Mittel {r.mL:+.3f} R p {r.p:.4f} | Pruefen n {r.nP} PF {r.pfP:.2f} Mittel {r.mP:+.3f} R doppelte Kosten {r.p2:.2f} Summe {r.sP:+.0f} R | {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
for v in ("S1", "S2", "S3", "H1"):
    g = R.base + R[v].fillna(0); e0, e1 = R.base[P].cumsum(), g[P].cumsum()
    q(f"  ORB gesamt Pruefen mit {v}: PF {pf(R.base[P]):.2f} -> {pf(g[P]):.2f} | Summe {R.base[P].sum():+.0f} -> {g[P].sum():+.0f} R | groesster Rueckgang {(e0 - e0.cummax()).min():+.0f} -> {(e1 - e1.cummax()).min():+.0f} R")
R.to_parquet("r870_R.parquet"); open("r870_log.txt", "w").write("\n".join(LOG) + "\n")
