# Runde 500: Gold-Kern-Regeln (3 Familien, unveraendert) auf Maerkten, auf denen sie nie ausgewaehlt wurden: Platin, EUR, BTC (echte Ticks, 2R).
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from r485_portfolio import trades
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
FAM = [("MSS Asien", "ict", dict(art="MSS", kz="Asien", trend=True, tf=15, rr=2.0)),
       ("AsienRange NY", "ind", dict(name="AsienRange", kz="NY", trend=True, adx=True, tf=15, rr=2.0)),
       ("Vortag London", "ind", dict(name="Vortag", kz="LondonOpen", trend=False, adx=True, tf=15, rr=2.0))]
for a in ("XPT", "EUR", "BTC"):
    s0, c1, hi, lo, *_ = raster(a); teile = []
    for nm, art, P in FAM:
        try: t = trades(a, art, P, s0, c1, hi, lo); t["fam"] = nm; teile.append(t)
        except Exception as e: print(a, nm, "Fehler", e)
    D = pd.concat(teile); print(f"{a}: {len(D)} Trades, PF {pf(D.R.to_numpy()):.2f}, {D.R.sum():+.1f} R | " + " | ".join(f"{f} {len(g)} PF {pf(g.R.to_numpy()):.2f}" for f, g in D.groupby("fam")), flush=True)
    del c1, hi, lo
