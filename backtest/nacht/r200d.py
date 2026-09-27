# Runde 200d: Macro-Setup mit "Premium/Discount"-Filter (Bild: Premium PD array): Short nur wenn Sweep-Hoch ueber der Mitte der Vortages-Range
# (09:30-16:00), Long nur darunter. Zusaetzlich Trendfilter-Variante (mit Richtung Vortag). 5 J. Kerzen + 2026 Ticks.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
from r200 import kerzen, ausf, macro_baer, gesp, MACROS, hm, ROLL
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
def lauf(Sd, tage, LB, typen, filt):
    u = []
    for i in range(1, len(tage)):
        dt, vt = tage[i], tage[i - 1]; V = Sd[vt]; w = (V[0] >= hm(930)) & (V[0] < hm(1600))
        if w.sum() < 100: continue
        mitte = (V[2][w].max() + V[3][w].min()) / 2; trend = np.sign(V[4][w][-1] - V[1][w][0])
        K = kerzen(Sd[dt], 1)
        for a, b in MACROS:
            for dr, KK in ((-1, K), (1, gesp(K))):
                for typ, t0, sh, sz in macro_baer(*KK, hm(a), hm(b), 1, 0, LB):
                    if typen not in ("beide", typ): continue
                    stop = -sh if dr > 0 else sh
                    if filt == "PD" and not ((dr < 0 and stop > mitte) or (dr > 0 and stop < mitte)): continue
                    if filt == "PD-gegen" and ((dr < 0 and stop > mitte) or (dr > 0 and stop < mitte)): continue
                    if filt == "Trend" and dr != trend: continue
                    r = ausf(Sd[dt], t0, dr, stop, zR=2.0)
                    if r: u.append((dt, r[0]))
    v = np.array([x[1] for x in u]); j = np.array([x[0][:4] for x in u])
    return f"N {len(v):5d} PF {pf(v):.2f} Summe {v.sum():+8,.0f} $ | " + " ".join(f"{y}:{pf(v[j == y]):.2f}" for y in sorted(set(j)))
d = markt.lade("MNQ"); d = d[(d.t >= pd.Timestamp("2021-10-01").timestamp()) & (d.t < pd.Timestamp("2026-01-01").timestamp())].reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy()
d["s"] = (ny.dt.hour * 3600 + ny.dt.minute * 60).to_numpy(np.float64); d = d[d.s < hm(1615)]
B = {dt: np.stack([g.s.to_numpy(), g.o.to_numpy(), g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy()]) for dt, g in d.groupby("dt") if len(g) > 600}
Z = np.load("nacht/r200_sek.npz"); S26 = {k: Z[k] for k in sorted(Z.files)}
for LB, typen in ((60, "beide"), (30, "Breaker"), (120, "beide")):
    for filt in ("ohne", "PD", "PD-gegen", "Trend"):
        print(f"Macro tf1 LB{LB} {typen:7s} 1:2 Filter {filt:8s} | 5J Kerzen {lauf(B, sorted(B), LB, typen, filt)}")
        print(f"{'':45s}| 2026 Ticks {lauf(S26, sorted(S26), LB, typen, filt)}")
