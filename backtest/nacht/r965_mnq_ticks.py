# r965 (Diagnose, dritte Datenquelle): ORB + Pfad-Effizienz auf echten MNQ-Trades (Ticks -> 1-Min, RTH, 11/2024-11/2026). Aufruf: cd backtest/nacht && python3 r965_mnq_ticks.py
import numpy as np, pandas as pd, numba
s70 = open("r870_orb_weiter.py").read(); exec(s70[s70.index("@numba.njit(cache=True)\ndef walk"):s70.index("def weiter(")].replace("@numba.njit(cache=True)", "@numba.njit"))
B = pd.read_parquet("r884_mnq_1m.parquet").sort_values(["tag", "m"]); Z = []; sp = []; ers = []
for tag, g in B.groupby("tag"):
    m, o, h, l, c = g.m.values, g.o.values.astype(float), g.h.values.astype(float), g.l.values.astype(float), g.c.values.astype(float)
    if len(g) < 300 or m[0] != 0 or not (m == 5).any() or not (m == 385).any(): sp.append(h.max() - l.min()) if len(g) >= 300 else None; continue
    i0 = int(np.flatnonzero(m == 5)[0]); iend = int(np.flatnonzero(m == 385)[0]); body = c[i0 - 1] - o[0]
    weg = abs(c[0] - o[0]) + np.abs(np.diff(c[:i0])).sum(); er = abs(body) / weg if weg > 0 else np.nan
    rel = er / np.mean(ers[-20:]) if len(ers) >= 15 and np.isfinite(er) else np.nan
    if len(sp) >= 14 and abs(body) > 0.05 * np.mean(sp[-14:]) and np.isfinite(rel):
        A = float(np.mean(sp[-14:])); d = 1 if body > 0 else -1; e = o[i0]; R = 0.1 * A
        x, _, _, _ = walk(o, h, l, c, i0, 1, d, e, e - d * R, e + d * 10 * R, iend); Z.append(dict(tag=tag, rel=rel, R=(d * (x - e) - 1.5) / R))
    if np.isfinite(er): ers.append(er)
    sp.append(h.max() - l.min())
D = pd.DataFrame(Z).set_index("tag"); b = D.rel > 1; pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
t = (D.R[b].mean() - D.R[~b].mean()) / np.sqrt(D.R[b].var() / b.sum() + D.R[~b].var() / (~b).sum())
L = [f"r965 - echte MNQ-Trades 11/2024-11/2026: ORB {len(D)} Trades, PF {pf(D.R):.2f} | leichte Eroeffnung {D.R[b].mean():+.3f} R (n {b.sum()}, PF {pf(D.R[b]):.2f}) vs zerhackt {D.R[~b].mean():+.3f} R (n {(~b).sum()}, PF {pf(D.R[~b]):.2f}) | t {t:+.2f}",
     "  je Jahr: " + " ".join(f"{y}: {D.R[(D.index.year == y) & b].mean():+.2f}/{D.R[(D.index.year == y) & ~b].mean():+.2f}" for y in sorted(set(D.index.year)))]
print("\n".join(L)); open("r965_log.txt", "w").write("\n".join(L) + "\n")
