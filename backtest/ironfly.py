import numpy as np, pandas as pd, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import optionen as op
for kost in (0.30, 0.50):
    op.KOST = kost
    for flug, tp, ab in [(0.15, 0.25, 7), (0.10, 0.25, 7), (0.20, 0.25, 7), (0.15, 0.50, 7), (0.15, 0, 7)]:
        tr, pt = op.lauf(7, 0, flug, tp, 0, ab)
        g = tr.gewinn; e = pt.cumsum(); dd = (e.cummax() - e).max(); y = tr.t.dt.year
        print(f"Kosten {kost:.2f} $/oz | Fluegel {flug:.2f}D TP {tp:.2f}: n={len(g)} WR={np.mean(g>0):.2f} PF={g[g>0].sum()/-g[g<0].sum():.2f} "
              f"$/Mon={g.sum()/60:6.1f} DD={dd:6.0f} Risiko/Trade Ø={tr.risiko.mean():.0f} | " + " ".join(f"{j}:{g[y==j].sum():+.0f}" for j in range(2021, 2027)))
