#!/usr/bin/env python3
# r799 (beschreibend, Nutzerfrage 30.11.2026 "frueher war doch besser mit schnellerer Auszahlung"): Plan C aus r797
# (bis 4 Konten, Nachkauf aus Auszahlungen) mit verschiedenen Auszahlungs-Schwellen. Annahmen wie r797 (14 Tage Mindestabstand).
import pandas as pd, numpy as np
from r797_ftmo_flotte import flotte
LOG = []
def q(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
if __name__ == "__main__":
    _LOG = LOG; exec(open("r789_nasdaq_kombi.py").read().split('p("r789 -')[0]); LOG = _LOG
    REG = ["D01", "D06", "D12", "D14", "D18", "D28", "D32", "D35", "D118"]
    idx = pd.DatetimeIndex(sorted(set(V2.index) | set(dat[dat >= "2021-01-04"])))
    v2 = V2.reindex(idx).fillna(0); v2 = v2[(v2.index >= "2021-01-04") & (v2.index <= "2026-11-23")]
    r9 = pd.concat([ibs_tage(s, 0.10)[0] for s in REG], axis=1).fillna(0).sum(axis=1).reindex(v2.index).fillna(0)
    reihe = v2 + r9; x = reihe.values; dt = reihe.index
    q("r799 - Plan C (max. 4 Konten) mit verschiedenen Auszahlungs-Schwellen, r794-Reihe 2021-26, 47 Starts je 24 Monate")
    q(f"   {'Schwelle':>9s} | 1. Auszahlung Median | 12 Monate netto Median | 24 Monate netto Median (schlechtester) | Konten verloren")
    for ab in (1, 500, 1000, 2000, 3000, 5000, 10000):
        E = []
        for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS"):
            i0 = int(dt.searchsorted(s)); ev = []
            r24 = flotte(x, dt, i0, int(dt.searchsorted(s + pd.DateOffset(months=24))), ab, 4, log=ev)
            r12 = flotte(x, dt, i0, int(dt.searchsorted(s + pd.DateOffset(months=12))), ab, 4)
            a = [d for d, nr, w, b in ev if w.startswith("Auszahlung")]
            E.append(dict(t1=(a[0] - dt[i0]).days if a else np.nan, n12=r12["netto"], n24=r24["netto"], v=r24["verl"]))
        E = pd.DataFrame(E)
        q(f"   {ab:9,d} | {E.t1.median():5.0f} Tage            | {E.n12.median():+10,.0f}             | {E.n24.median():+10,.0f} ({E.n24.min():+9,.0f})            | {E.v.mean():.1f}")
    open("r799_log.txt", "w").write("\n".join(LOG) + "\n")
