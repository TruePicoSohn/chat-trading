# Runde 200b: dieselben Setups (r200) auf 5 Jahren MNQ-1m-Kerzen (10/2021-2025) - Ausfuehrung auf Minuten (Stop zuerst, konservativ).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, itertools, markt
from r200 import kerzen, ausf, macro_baer, sb_baer, gesp, MACROS, SBW, hm, T
d = markt.lade("MNQ"); d = d[(d.t >= pd.Timestamp("2021-10-01").timestamp()) & (d.t < pd.Timestamp("2026-01-01").timestamp())].reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy()
d["s"] = (ny.dt.hour * 3600 + ny.dt.minute * 60).to_numpy(np.float64)
d = d[d.s < hm(1615)]
Sd = {dt: np.stack([g.s.to_numpy(), g.o.to_numpy(), g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy()]) for dt, g in d.groupby("dt") if len(g) > 600}
TAGE = sorted(Sd); print(len(TAGE), "Tage", TAGE[0], "..", TAGE[-1])
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
def zeig(name, tr):
    u = np.array([x[1] for x in tr]); j = np.array([x[0][:4] for x in tr])
    print(f"{name:62s} N {len(u):5d} Treffer {(u > 0).mean():.0%} PF {pf(u):.2f} Summe {u.sum():+9,.0f} $ | je Jahr PF " + " ".join(f"{y}:{pf(u[j == y]):.2f}" for y in sorted(set(j))))
for tf, LB in ((1, 60), (3, 60), (1, 120), (3, 120)):
    sig = []
    for dt in TAGE:
        K = kerzen(Sd[dt], tf)
        for a, b in MACROS:
            for dr, KK in ((-1, K), (1, gesp(K))):
                for typ, t0, sh, sz in macro_baer(*KK, hm(a), hm(b), tf, 0, LB):
                    sig.append((dt, dr, typ, t0, -sh if dr > 0 else sh))
    for typen, zR in itertools.product(("IFVG", "Breaker", "beide"), (1.0, 2.0, 3.0)):
        tr = [(dt, r[0]) for dt, dr, typ, t0, sh in sig if typen in ("beide", typ) for r in [ausf(Sd[dt], t0, dr, sh, zR=zR)] if r]
        zeig(f"Macro tf{tf} LB{LB} {typen} Stop-hoch 1:{zR:g}", tr)
for tf in (1, 3, 5):
    sig = []
    for dt in TAGE:
        K = kerzen(Sd[dt], tf)
        for a, b in SBW[1:]:          # 03-04 nicht in allen Kerzendaten sauber -> nur NY-Fenster
            for dr, KK in ((-1, K), (1, gesp(K))):
                f = -1 if dr > 0 else 1
                for t0, kante, ce, stp, liq in sb_baer(*KK, hm(a), hm(b), tf):
                    sig.append((dt, a, b, dr, t0, f * kante, f * ce, f * stp, f * liq))
    for eart, zR in itertools.product(("Kante", "Mitte"), (1.0, 2.0, 3.0)):
        tr = [(dt, r[0]) for dt, a, b, dr, t0, k_, c_, stp, liq in sig
              for r in [ausf(Sd[dt], t0, dr, stp, zR=zR, limit=k_ if eart == "Kante" else c_, t_cancel=hm(b))] if r]
        zeig(f"SilverBullet 10-11/14-15 tf{tf} Limit-{eart} 1:{zR:g}", tr)
