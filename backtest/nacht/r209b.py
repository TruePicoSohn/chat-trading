# Runde 209b: London-ORB (L) auf ECHTEN Ticks 2026 (Sekunden-Ausfuehrung) vs. 1m-Kerzen - gleiche Regel wie r209.genL.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, bib
from r200 import kerzen, ausf, hm, T, ROLL
d = markt.lade("MNQ").reset_index(drop=True); tt = bib.trend_minute("MNQ").reindex(d.t + 60).fillna(0).to_numpy()
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); key = ny.dt.strftime("%Y-%m-%d") + " " + (ny.dt.hour * 60 + ny.dt.minute).astype(str)
TT = dict(zip(key, tt))
Z = np.load("nacht/r200_sek.npz"); tage = [t for t in sorted(Z.files) if t not in ROLL]
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
aus_t, aus_k = [], []
for t in tage:
    S = Z[t]; st, o, h, l, c = kerzen(S, 1)
    bx = (st >= hm(300) - 2 * 3600) & (st < hm(315) - 2 * 3600)          # 03:00-03:15
    if bx.sum() < 12: continue
    bH, bL = h[bx].max(), l[bx].min()
    for k in np.flatnonzero((st >= 3 * 3600 + 900) & (st < 3 * 3600 + 900 + 3600)):
        m = int(st[k] // 60)
        if (m - 195 + 1) % 5: continue
        dr = 1 if c[k] > bH else -1 if c[k] < bL else 0
        if dr == 0: continue
        if abs(TT.get(f"{t} {m}", 0)) >= 3:
            SS = S if dr > 0 else np.stack([S[0], -S[1], -S[3], -S[2], -S[4]])
            r = ausf(SS, st[k] + 60, 1, (SS[1][np.searchsorted(SS[0], st[k] + 60)] + T) - 30.0, zR=0, ziel=1e12, t_end=hm(1600))
            M = np.stack([x.astype(float) for x in kerzen(SS, 1)])
            rk = ausf(M, st[k] + 60, 1, (M[1][np.searchsorted(M[0], st[k] + 60)] + T) - 30.0, zR=0, ziel=1e12, t_end=hm(1600))
            if r: aus_t.append((t, r[0], r[2]))
            if rk: aus_k.append((t, rk[0], rk[2]))
        break
a = np.array([x[1] for x in aus_t]); b = np.array([x[1] for x in aus_k])
print(f"L 2026 echte Ticks (Sekunden): N {len(a)} Treffer {(a > 0).mean():.0%} PF {pf(a):.2f} Summe {a.sum():+,.0f} $")
print(f"L 2026 1m-Kerzen aus denselben Ticks:  N {len(b)} Treffer {(b > 0).mean():.0%} PF {pf(b):.2f} Summe {b.sum():+,.0f} $")
m = pd.Series([x[1] for x in aus_t], index=pd.to_datetime([x[0] for x in aus_t])).resample("ME").sum()
print("Monate (Ticks):", " ".join(f"{i.strftime('%b')}:{v:+,.0f}" for i, v in m.items()))
