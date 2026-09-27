# Runde 209c: L 2026 Trade fuer Trade: markt-1m (wie r209) vs. Tick-Sekunden (r209b). Wo entsteht der Unterschied?
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, bib
from r200 import kerzen, ausf, hm, T, ROLL
d = markt.lade("MNQ").reset_index(drop=True); tt = bib.trend_minute("MNQ").reindex(d.t + 60).fillna(0).to_numpy()
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["dt"] = ny.dt.strftime("%Y-%m-%d"); d["mi"] = ny.dt.hour * 60 + ny.dt.minute; d["tt"] = tt
d = d[(d.dt >= "2026-01-01")]
Z = np.load("nacht/r200_sek.npz")
def L_trade(st, o, h, l, c, ttf, t):
    bx = (st >= 180 * 60) & (st < 195 * 60)
    if bx.sum() < 12: return None
    bH, bL = h[bx].max(), l[bx].min()
    for k in np.flatnonzero((st >= 195 * 60) & (st < 255 * 60)):
        m = int(st[k] // 60)
        if (m - 195 + 1) % 5: continue
        dr = 1 if c[k] > bH else -1 if c[k] < bL else 0
        if dr == 0: continue
        if abs(ttf(m)) < 3: return ("kein Trend", dr, m)
        return ("Trade", dr, m, bH, bL)
    return None
rows = []
for t, g in d.groupby("dt"):
    g = g[g.mi < 975]; st = g.mi.to_numpy() * 60.0
    A = L_trade(st, g.o.to_numpy(), g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy(), lambda m: g.tt[g.mi == m].iloc[0] if (g.mi == m).any() else 0, t)
    B = None
    if t in Z.files:
        S = Z[t]; k1 = kerzen(S, 1); TTd = dict(zip(g.mi, g.tt))
        B = L_trade(k1[0], k1[1], k1[2], k1[3], k1[4], lambda m: TTd.get(m, 0), t)
    # Ergebnis je Quelle
    def erg(src, X):
        if not X or X[0] != "Trade": return np.nan
        dr, m = X[1], X[2]
        M = np.stack([st, g.o.to_numpy(), g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy()]) if src == "k" else Z[t]
        SS = M if dr > 0 else np.stack([M[0], -M[1], -M[3], -M[2], -M[4]])
        i = np.searchsorted(SS[0], (m + 1) * 60); e = SS[1][i] + T
        r = ausf(SS, (m + 1) * 60, 1, e - 30.0, zR=0, ziel=1e12, t_end=hm(1600)); return r[0] if r else np.nan
    rows.append(dict(dt=t, kerze=A[:3] if A else None, tick=B[:3] if B else None, usd_k=erg("k", A), usd_t=erg("t", B) if t in Z.files else np.nan,
                     boxK=f"{A[4]}-{A[3]}" if A and A[0] == "Trade" else "", boxT=f"{B[4]}-{B[3]}" if B and B[0] == "Trade" else ""))
R = pd.DataFrame(rows); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
a = R.usd_k.dropna().to_numpy(); b = R.usd_t.dropna().to_numpy()
print(f"Kerzen (markt): N {len(a)} PF {pf(a):.2f} Summe {a.sum():+,.0f} | Ticks: N {len(b)} PF {pf(b):.2f} Summe {b.sum():+,.0f}")
diff = R[(R.kerze.astype(str) != R.tick.astype(str)) | ((R.usd_k - R.usd_t).abs() > 5)]
print(f"Tage mit Unterschied: {len(diff)}"); print(diff.to_string(index=False))
