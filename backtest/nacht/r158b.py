# Runde 158b: Kapitulation Long, 60 Min halten, ohne Stop - je Jahr, Binance und CME MBT, Z 3.5/4.0, Volumen-Filter aus/1,5x. Schlimmster Trade.
import sys; sys.path.insert(0, "nacht"); sys.path.insert(0, ".")
import numpy as np, pandas as pd, r158
B = r158.binance(); zb, vb, sb = r158.merkmale(B); M = r158.mbt(); zm, vm, sm = r158.merkmale(M)
for Z, V in ((3.5, 0.0), (3.5, 1.5), (4.0, 0.0), (4.0, 1.5)):
    print(f"== Z {Z} V {V} H 60 ohne Stop")
    for nm, d, z, v, s, jj in (("Binance", B, zb, vb, sb, range(2019, 2027)), ("CME MBT", M, zm, vm, sm, (2025, 2026))):
        r = r158.auswerten(d, z, v, s, Z, V, 60, 0, 1, jj); u = r["alle"]; u = u[np.isfinite(u)]
        print(f"  {nm:8s}: " + " | ".join(f"{y}: {len(r[y])} Ø {np.nanmean(r[y]):+.0f}" for y in jj if len(r[y])) + f" || Ø {u.mean():+.1f} Bp, Treffer {(u > 0).mean():.0%}, PF {r158.pf(u):.2f}, schlimmster {u.min():.0f} Bp, bester {u.max():.0f} Bp")
