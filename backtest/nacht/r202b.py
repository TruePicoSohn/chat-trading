# Runde 202b: Sind 1m-Kerzen ein gueltiger Ersatz fuer Ticks? Gleiche Tage 2026, gleiche Regeln: Ausfuehrung Sekunden vs. 1m-Kerzen (aus denselben Ticks).
# Plus: wie oft hat eine zufaellige 9-Monats-Strecke 2021-2025 einen PF so hoch wie 2026 (bei einer Strategie, die ueber 5 J. verliert)?
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from r200 import kerzen, ROLL
from r202 import lauf, txt, pf
import r202
Z = np.load("nacht/r200_sek.npz"); T26 = [d for d in sorted(Z.files) if d not in ROLL]; S26 = {d: Z[d] for d in T26}
M26 = {d: np.stack([x.astype(float) for x in kerzen(S26[d], 1)]) for d in T26}
for z in ("0.5", "1", "2"):
    print(f"PO3 Ziel {z}R | Sekunden (Ticks) {txt(lauf(S26, T26, zart=z), False)}")
    print(f"            | 1m-Kerzen gleiche Tage {txt(lauf(M26, T26, zart=z), False)}")
# Rollierende 9-Monats-Fenster 2021-2025 (Kerzen): wie oft sieht die (ueber 5 J. verlierende) Strategie so gut aus wie 2026?
import markt
from r200 import hm
d = markt.lade("MNQ"); d = d[(d.t >= pd.Timestamp("2021-10-01").timestamp()) & (d.t < pd.Timestamp("2026-01-01").timestamp())].reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy()
d["s"] = (ny.dt.hour * 3600 + ny.dt.minute * 60).to_numpy(np.float64); d = d[d.s < hm(1615)]
B = {dt: np.stack([g.s.to_numpy(), g.o.to_numpy(), g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy()]) for dt, g in d.groupby("dt") if len(g) > 600}
u = lauf(B, sorted(B), zart="2"); df = pd.DataFrame(u, columns=["dt", "usd", "g"]); df["dt"] = pd.to_datetime(df.dt)
starts = pd.date_range("2021-10-01", "2025-03-31", freq="7D"); pfs = []
for s0 in starts:
    v = df[(df.dt >= s0) & (df.dt < s0 + pd.DateOffset(months=9))].usd.to_numpy()
    if len(v) > 20: pfs.append(pf(v))
pfs = np.array(pfs)
print(f"\nPO3 Ziel 2R, 5J gesamt PF {pf(df.usd.to_numpy()):.2f}: rollierende 9-Monats-Fenster n={len(pfs)} | PF>1: {(pfs > 1).mean():.0%} | PF>=1,35 (wie 2026): {(pfs >= 1.35).mean():.0%} | bestes {pfs.max():.2f} schlechtestes {pfs.min():.2f}")
