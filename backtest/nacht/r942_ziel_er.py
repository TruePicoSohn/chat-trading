# r942: ORB-Ziel je nach Eroeffnungs-Art. Vorab r942_vorab.json. Aufruf: cd backtest/nacht && python3 r942_ziel_er.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
s70 = open("r870_orb_weiter.py").read(); exec(s70[s70.index("@numba.njit(cache=True)\ndef walk"):s70.index("def weiter(")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
ERG = {}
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
            if len(sp) >= 14 and abs(body) > 0.05 * np.mean(sp[-14:]) and np.isfinite(rel):
                A = float(np.mean(sp[-14:])); d = 1 if body > 0 else -1; e = o[i0]; R = 0.1 * A; z = dict(tag=tag, rel=rel)
                for nm, tg in (("t10", 10.0), ("t3", 3.0), ("t0", 0.0)):
                    x, _, _, _ = walk(o, h, l, c, i0, 1, d, e, e - d * R, e + d * tg * R if tg > 0 else 0.0, iend); z[nm] = (d * (x - e) - kost * e) / R
                Z.append(z)
            if np.isfinite(er): ers.append(er)
        sp.append(h.max() - l.min())
    ERG[quelle] = (pd.DataFrame(Z).set_index("tag"), grenze)
H = []
for k, maske, a, b in (("X1 schwer: 3R vs 10R", lambda D: D.rel <= 1, "t3", "t10"), ("X2 leicht: ohne Ziel vs 10R", lambda D: D.rel > 1, "t0", "t10")):
    ok = True; ts = []; txt = []
    for quelle, (D, gr) in ERG.items():
        X = D[maske(D)]; d = X[a] - X[b]; h1, h2 = d[d.index.year <= gr], d[d.index.year > gr]
        ok &= h1.mean() > 0 and h2.mean() > 0; t = d.mean() / d.std() * np.sqrt(len(d)); ts.append(t)
        txt.append(f"{quelle}: n {len(X)} | {a} {X[a].mean():+.3f} vs {b} {X[b].mean():+.3f} | Diff H1 {h1.mean():+.3f} H2 {h2.mean():+.3f} p {pw(t):.4f}")
    p = pw(np.mean(ts)); H.append(dict(k=k, p=p, ok=ok, txt=" || ".join(txt)))
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]
q("r942 - ORB-Ziel je nach Eroeffnungs-Art")
for r in H.itertuples(): q(f"  {r.k}: {r.txt} | gepoolt p {r.p:.4f} | {'BESTANDEN' if (r.ok and r.bh and r.p < 0.05) else 'nicht'}")
open("r942_log.txt", "w").write("\n".join(LOG) + "\n")
