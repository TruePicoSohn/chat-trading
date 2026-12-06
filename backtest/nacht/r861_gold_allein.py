# r861: Nur Gold-EA (Gold-Nacht ALT+NEU, MT5-Test des Nutzers 2021-2026 mit FTMO-Kosten, r836) auf FTMO Swing 100K: Tage bis zur 1. Auszahlung.
# Groessen 1x (0,625 % + 0,625 %), 2x, 3x. Offene Nacht-Verluste der Gold-Longs (cGold) in der Tagesgrenze. Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r861_gold_allein.py
import numpy as np, pandas as pd
from r797_ftmo_flotte import flotte
B = pd.read_parquet("r836_bots.parquet"); dt = B.index; LOG = []
STARTS = [int(dt.searchsorted(s)) for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS")]
for f in (1, 2, 3):
    y = B.GOLD * f; cr = B.cGold * f; M = y.groupby(y.index.to_period("M")).sum()
    LOG.append(f"Gold {f}x ({0.625 * f:.3f} % + {0.625 * f:.3f} %): {M.mean():+,.0f} $/Monat, Monate im Plus {(M > 0).mean():.0%}, schlimmster Tag inkl. offen {(y + cr).min():+,.0f}")
    for pu in (2500, 5000, 10000):
        p1, p2, a1, nn, vv = [], [], [], [], []
        for i0 in STARTS:
            ev = []; r = flotte(y.values, dt, i0, min(int(dt.searchsorted(dt[i0] + pd.DateOffset(months=24))), len(dt)), 2000, 1, log=ev, puffer=pu, carry=cr.values)
            t_ = lambda w: next(((d - dt[i0]).days for d, _, ww, _ in ev if ww.startswith(w)), np.nan)
            p1.append(t_("Phase 1")); p2.append(t_("Phase 2")); a1.append(t_("Auszahlung")); nn.append(r["netto"] + r["offen"]); vv.append(r["verl"])
        a1 = np.array(a1); ohne = np.isnan(a1).mean()
        LOG.append(f"   Puffer {pu:6,d}: Phase 1 {np.nanmedian(p1):4.0f} T | Phase 2 {np.nanmedian(p2):4.0f} T | 1. Auszahlung Median {np.nanmedian(a1):4.0f} T (75 % bis {np.nanpercentile(a1, 75):.0f} T, "
                   f"ohne Auszahlung in 24 M: {ohne:.0%}) | netto 24 M Median {np.median(nn):+,.0f} $ | verloren {np.mean(vv):.2f}x")
print("\n".join(LOG)); open("r861_log.txt", "w").write("\n".join(LOG) + "\n")
