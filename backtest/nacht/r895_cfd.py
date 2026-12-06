# r895: ORB/Kern-A/Kern-B auf NSXUSD-CFD 2013-2026 + adaptiver Vor-Eroeffnungs-Filter. Vorab r895_vorab.json. Aufruf: cd backtest/nacht && python3 r895_cfd.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
s70 = open("r870_orb_weiter.py").read(); exec(s70[s70.index("@numba.njit(cache=True)\ndef walk"):s70.index("def weiter(")].replace("@numba.njit(cache=True)", "@numba.njit"))
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std(); pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); KOST = 0.0001
K = pd.concat([pd.read_parquet(f, columns=["t", "o", "h", "l", "c"]) for f in sorted(glob.glob("/home/user/ftmo-1/histdata_m1/NSXUSD_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); K.index = ny; K["m"] = (ny.hour * 60 + ny.minute)
def adaptiv(R, b, n=250):
    w = np.ones(len(R)); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = 1.5 if b[i] else 0.5
    return w
Z = {"ORB": [], "KA": [], "KB": []}; sp = []; vH = vL = None
for tag, g in K[(K.m >= 540) & (K.m < 960)].groupby(K[(K.m >= 540) & (K.m < 960)].index.normalize()):
    if tag.day_of_week >= 5: continue
    rth = g[g.m >= 570]; pre = g[g.m < 570]
    if len(rth) < 300 or rth.m.iloc[0] != 570: 
        if len(rth) >= 300: sp.append(rth.h.max() - rth.l.min()); vH, vL = rth.h.max(), rth.l.min()
        continue
    m, o, h, l, c = rth.m.values, rth.o.values.astype(float), rth.h.values.astype(float), rth.l.values.astype(float), rth.c.values.astype(float)
    iend = int(np.searchsorted(m, 955))
    p900 = pre.o[pre.m == 540]; best = np.sign(o[0] - p900.iloc[0]) if len(p900) else np.nan
    if len(sp) >= 14 and iend < len(m) and m[iend] == 955:
        A = float(np.mean(sp[-14:]))
        for nm, L, th, st, tg in (("ORB", 5, 0.05, 0.1, 10.0), ("KA", 15, 0.15, 0.25, 2.0)):
            i0 = int(np.searchsorted(m, 570 + L))
            if m[i0] != 570 + L: continue
            body = c[i0 - 1] - o[0]
            if abs(body) <= th * A or body == 0: continue
            d = 1 if body > 0 else -1; e = o[i0]; R = st * A
            x, _, _, _ = walk(o, h, l, c, i0, 1, d, e, e - d * R, e + d * tg * R, iend); Z[nm].append(dict(tag=tag, d=d, R=(d * (x - e) - KOST * e) / R, b=best == d))
        if vH is not None:
            sH = len(pre) > 0 and pre.c.iloc[-1] >= vH; sL = len(pre) > 0 and pre.c.iloc[-1] <= vL
            for i in range(len(m)):
                if m[i] >= 720: break
                d = 0
                if not sH and h[i] >= vH: d, lv = 1, vH
                elif not sL and l[i] <= vL: d, lv = -1, vL
                if d:
                    e = max(lv, o[i]) if d == 1 else min(lv, o[i]); R = 0.3 * A
                    x, _, _, _ = walk(o, h, l, c, i, 1 if e == o[i] else 2, d, e, e - d * R, e + d * 2 * R, iend); Z["KB"].append(dict(tag=tag, d=d, R=(d * (x - e) - KOST * e) / R, b=best == d)); break
    sp.append(rth.h.max() - rth.l.min()); vH, vL = rth.h.max(), rth.l.min()
out = []
for nm, L_ in Z.items():
    D = pd.DataFrame(L_).set_index("tag").sort_index(); w = adaptiv(D.R, D.b); g = D.R * w; R2, g2 = D.R.iloc[250:], g.iloc[250:]; dl = g2 - R2; t = dl.mean() / dl.std() * np.sqrt(len(dl))
    h1, h2 = R2.index.year <= 2019, R2.index.year >= 2020; ok = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
    out.append(dict(k=nm, p=pw(t), ok=ok, txt=f"{len(D)} Trades (Basis PF {pf(D.R):.2f}) | ab Vorlauf {len(R2)}: gesamt {sh(R2):.3f}->{sh(g2):.3f} (Summe {R2.sum():+.0f}->{g2.sum():+.0f}) | bis 2019 {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | ab 2020 {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f}"))
O = pd.DataFrame(out).sort_values("p").reset_index(drop=True); mm = len(O); O["bh"] = O.p <= 0.10 * (np.arange(mm) + 1) / mm; O["bh"] = O.bh[::-1].cummax()[::-1]
print(f"r895 - NAS100-CFD (HistData) 2013-2026, adaptiver Vor-Eroeffnungs-Filter: BH {O.bh.sum()} | bestanden {(O.bh & O.ok).sum()}")
for r in O.itertuples(): print(f"  {r.k:3s} {r.txt} | p {r.p:.4f} | {'BESTANDEN' if (r.bh and r.ok) else 'nicht'}")
