# Runde 124: GPT-ORB auf dem 3-Minuten-Chart, 2026: MNQ (8 Kontrakte, TP/SL 20, Trail ab 1,5 / 1,0) und Gold MGC (3 Kontrakte,
# TP/SL 3,0, Trail ab 0,6 / 0,4). A = TradingView auf 3m-Kerzen (was der Strategietester zeigt), B = gleiche 3m-Signale, Ausstiege auf 1m.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, bib
src = open("nacht/r122.py").read().split("if __name__")[0]
G = {"MNQ": {}, "MGC": {}}
exec(compile(src, "r122", "exec"), G["MNQ"]); exec(compile(src.replace("tick, pv = 0.25, 2.0", "tick, pv = 0.1, 10.0"), "r122g", "exec"), G["MGC"])
P = {"MNQ": dict(K=8, tp=20.0, sl=20.0, akt=1.5, off=1.0), "MGC": dict(K=3, tp=3.0, sl=3.0, akt=0.6, off=0.4)}
def agg(d, tf):
    g = d.t // (tf * 60); return d.groupby(g).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(drop=True)
def zeig(T, nm):
    u = T.usd.to_numpy(); w = T.pkt[T.usd > 0]; eq = u.cumsum(); dd = (eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()
    mo = T.assign(m=T.tag.str[:7]).groupby("m").usd.sum()
    print(f"{nm:62s}: {len(T):6d} Tr ({len(T) / max(1, T.tag.nunique()):5.1f}/Tag) Treffer {np.mean(u > 0):.0%} ØGew {w.mean():5.2f} Pkt Netto {u.sum():+11,.0f} $ PF {u[u > 0].sum() / -u[u < 0].sum():.2f} maxDD {dd:,.0f} $ | Monate im Plus {int((mo > 0).sum())}/{len(mo)}", flush=True)
for m in ("MNQ", "MGC"):
    d, S, ctx = bib.signale(m); d = d[d.t >= pd.Timestamp("2026-01-01", tz="America/New_York").timestamp()].reset_index(drop=True); d3 = agg(d, 3); f = G[m]["lauf"]
    for orb, han, bn in (((555, 570), (570, 960), "Box 09:15-09:30"), ((570, 585), (585, 960), "Box 09:30-09:45")):
        for ej in (False, True):
            z = f"{m} 3m {bn} {'mehrere/Tag' if ej is False else '1 Trade/Tag'}"
            zeig(f(d3, orb=orb, handel=han, ein_je_tag=ej, **P[m]), z + " | TradingView 3m")
            zeig(f(d, orb=orb, handel=han, ein_je_tag=ej, sig_tf=3, **P[m]), z + " | Ausstieg auf 1m")
            zeig(f(d3, orb=orb, handel=han, ein_je_tag=ej, trail=False, **P[m]), z + " | OHNE Trailing")
