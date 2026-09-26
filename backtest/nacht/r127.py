# Runde 127: Gewinn-/Verlust-Serien (Tage) fuer den GPT-ORB auf MNQ ab 2025, 3m-Chart, 8 MNQ (wie r125).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, bib
g = {}; exec(compile(open("nacht/r122.py").read().split("if __name__")[0], "r122", "exec"), g); lauf = g["lauf"]
def agg(d, tf):
    q = d.t // (tf * 60); return d.groupby(q).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(drop=True)
def serien(pos):
    r = []; c = 0
    for p in pos:
        if p: c += 1
        elif c: r.append(c); c = 0
    if c: r.append(c)
    return r
d, S, ctx = bib.signale("MNQ"); d = d[d.t >= pd.Timestamp("2025-01-01", tz="America/New_York").timestamp()].reset_index(drop=True); d3 = agg(d, 3)
P = dict(K=8, tp=20.0, sl=20.0, akt=1.5, off=1.0)
for orb, han, bn in (((555, 570), (570, 960), "Box 09:15"), ((570, 585), (585, 960), "Box 09:30")):
    for ej in (True, False):
        for vn, T in (("TradingView 3m", lauf(d3, orb=orb, handel=han, ein_je_tag=ej, **P)), ("Ausstieg 1m", lauf(d, orb=orb, handel=han, ein_je_tag=ej, sig_tf=3, **P)),
                      ("1m unguenstig", lauf(d, orb=orb, handel=han, ein_je_tag=ej, sig_tf=3, pfad="schlecht", **P)), ("ohne Trailing", lauf(d3, orb=orb, handel=han, ein_je_tag=ej, trail=False, **P))):
            t = T.groupby("tag").usd.sum(); pos = (t > 0).to_numpy(); rp = serien(pos); rn = serien(~pos)
            print(f"MNQ {bn} {'1/Tag  ' if ej else 'mehrere'} {vn:15s}: {len(t)} Tage, im Plus {pos.mean():.0%} | Plus-Serie Ø {np.mean(rp):.1f} laengste {max(rp)} | Minus-Serie Ø {np.mean(rn):.1f} laengste {max(rn)}"
                  f" | Ø Plustag {t[t > 0].mean():,.0f} $ Ø Minustag {t[t < 0].mean():,.0f} $ (8 MNQ)", flush=True)
