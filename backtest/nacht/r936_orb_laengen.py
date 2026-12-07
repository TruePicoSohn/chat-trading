# r936: Pfad-Effizienz bei ORB-Laengen 3/10/15 (Futures + CFD). Vorab r936_vorab.json. Aufruf: cd backtest/nacht && python3 r936_orb_laengen.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
s70 = open("r870_orb_weiter.py").read(); exec(s70[s70.index("@numba.njit(cache=True)\ndef walk"):s70.index("def weiter(")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
def adaptiv(R, b, n=250):
    w = np.ones(len(R)); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = 1.5 if b[i] else 0.5
    return w
def bauen(K, kost):
    Z = {L: [] for L in (3, 10, 15)}; sp = []
    for tag, g in K[(K.m >= 570) & (K.m < 960)].groupby(K[(K.m >= 570) & (K.m < 960)].index.normalize()):
        if tag.day_of_week >= 5 or len(g) < 300: continue
        m, o, h, l, c = g.m.values, g.o.values.astype(float), g.h.values.astype(float), g.l.values.astype(float), g.c.values.astype(float)
        if m[0] == 570 and len(sp) >= 14 and (m == 955).any():
            A = float(np.mean(sp[-14:])); iend = int(np.flatnonzero(m == 955)[0])
            for L in Z:
                i0 = np.flatnonzero(m == 570 + L)
                if not len(i0): continue
                i0 = int(i0[0]); body = c[i0 - 1] - o[0]; weg = abs(c[0] - o[0]) + np.abs(np.diff(c[:i0])).sum()
                er = abs(body) / weg if weg > 0 else np.nan
                if abs(body) > 0.05 * A:
                    d = 1 if body > 0 else -1; e = o[i0]; R = 0.1 * A
                    x, _, _, _ = walk(o, h, l, c, i0, 1, d, e, e - d * R, e + d * 10 * R, iend); Z[L].append(dict(tag=tag, R=(d * (x - e) - kost * e) / R, er=er))
                else: Z[L].append(dict(tag=tag, R=np.nan, er=er))
        sp.append(h.max() - l.min())
    return Z
H = []
for quelle, pfad, kost, grenze in (("Futures", "/home/user/btc/databento/NQ_1m/*.parquet", 0.00006, 2017), ("CFD", "/home/user/ftmo-1/histdata_m1/NSXUSD_1m/*.parquet", 0.0001, 2019)):
    K = pd.concat([pd.read_parquet(f, columns=["t", "o", "h", "l", "c"]) for f in sorted(glob.glob(pfad))]).drop_duplicates("t").sort_values("t")
    ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); K.index = ny; K["m"] = ny.hour * 60 + ny.minute
    for L, z in bauen(K, kost).items():
        D = pd.DataFrame(z).set_index("tag"); D["rel"] = D.er / D.er.rolling(20, min_periods=15).mean().shift(1); D = D.dropna(); D["b"] = D.rel > 1
        w = adaptiv(D.R, D.b); R2 = D.R.iloc[250:]; g = R2 * (w[250:] / w[250:].mean()); d = g - R2; t = d.mean() / d.std() * np.sqrt(len(d))
        h1, h2 = R2.index.year <= grenze, R2.index.year > grenze; be = sh(g[h1]) > sh(R2[h1]) and sh(g[h2]) > sh(R2[h2])
        H.append(dict(k=f"{quelle} ORB {L:2d} Min", p=pw(t), beide=be, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g[h1]):.3f} H2 {sh(R2[h2]):.3f}->{sh(g[h2]):.3f} | b/nicht {D.R[D.b].mean():+.3f}/{D.R[~D.b].mean():+.3f}"))
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m_ = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m_) + 1) / m_; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"r936 - leichte Eroeffnung bei ORB 3/10/15 Min | {m_} Hypothesen | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:18s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r936_log.txt", "w").write("\n".join(LOG) + "\n")
