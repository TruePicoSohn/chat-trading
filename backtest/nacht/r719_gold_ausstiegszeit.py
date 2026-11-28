# r719: Gold-Nacht ALT+NEU - was kostet ein frueherer Zeitausstieg (Prop-Firmen mit Flat-Zeit vor 16:25 NY)? Beschreibend, 2009-03..2026-11.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read())
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("pf_ = lambda"):s50.rindex('if __name__ == "__main__":')])
Z = {"16:25 (Standard)": 59100, "16:05": 57900, "15:55": 57300, "15:00": 54000, "13:30": 48600}
T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, [20 * 3600, 30000] + sorted(Z.values()) + [60900]); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
a, k20, e, atrv = T.a.values, T.k72000.values, T.k30000.values, T.ATRv.values; jahr = JAHR_TAG[T.d.values]
for nm, sec in Z.items():
    x = T[f"k{sec}"].values
    ok = (k20 >= a) & (e > k20) & (x > e) & np.isfinite(atrv) & (atrv > 0); r = np.where(ok, MC[np.maximum(e - 1, 0)] - MO[np.maximum(k20, 0)], 0.0); q = np.abs(r) / np.where(ok, atrv, np.inf)
    i = np.flatnonzero(ok & (q > 0.5)); sd = np.sign(r[i]).astype(np.int64); g = handel(e[i].astype(np.int64), x[i].astype(np.int64), sd, 0.5 * atrv[i], MO, MH, ML)
    w = np.where(q[i] > 0.75, 2.0, 1.0); n = (g - 0.42) * w; usd = 10 * n; j = jahr[i]
    eq = np.cumsum(usd); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
    print(f"Ausstieg {nm:17s}: Trades {len(i)}, PF {pf_(n):.2f}, Summe {usd.sum():8.0f} $ (je 1 MGC-Einheit), Rueckgang {dd:6.0f} $, ab 2021 PF {pf_(n[j >= 2021]):.2f}")
