# Runde 53: Value-Area-Filter mit 60-min-Kerzen (wie jetzt im Pine-Skript, wegen kurzer 1-min-Historie) statt 1-min - Gold-IB (Vormonat), MNQ-IB (Vorwoche)
import sys, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
from r40 import profil
B = pd.read_pickle("nacht/r38_tr.pkl")
for m, blk, b in (("MGC", "M", 1.0), ("MNQ", "W", 5.0)):
    d = markt.lade(m).reset_index(drop=True); dt = pd.to_datetime(d.tag, unit="D")
    key = dt.dt.to_period("M").astype(str) if blk == "M" else dt.dt.to_period("W-FRI").astype(str)
    d["key"] = key.values; pass
    k = d.groupby("std").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), key=("key", "first"))
    pr60 = profil(k.reset_index(drop=True), k.key.reset_index(drop=True), b).sort_index().shift()
    pr1 = profil(d, d.key, b).sort_index().shift()
    g = B[(B.m == m) & (B.strat == "S2 IB Limit, Ziel IB-Rand+50% (=75% ab Einstieg) (mit Groessenfilter)")].reset_index(drop=True)
    j = np.searchsorted(d.t.to_numpy(), g.t_ein.to_numpy(np.int64)) - 1; c = d.c.to_numpy()[j]; kk = d.key.to_numpy()[j]; dr = g.dir.to_numpy()
    R = g.R.to_numpy(); y = pd.to_datetime(g.t_aus, unit="s").dt.year.to_numpy()
    for nm, pr in (("1-min-Profil (Backtest bisher)", pr1), ("60-min-Profil (Pine jetzt)", pr60)):
        z = pr.reindex(kk).to_numpy(); mk = np.where(dr == 1, c > z[:, 1], c < z[:, 2])
        r = R[mk]; yy = y[mk]
        print(f"{m} {nm:32s} n {mk.sum():4d} ({mk.sum()/60:.1f}/Mon) WR {(r>0).mean():.2f} PF {scalp.pf(r):.2f} | 21-23 {scalp.pf(r[yy<=2023]):.2f} 24-26 {scalp.pf(r[yy>=2024]):.2f} | " +
              " ".join(f"{q}:{scalp.pf(r[yy==q]):.2f}" for q in range(2021, 2027)))
    print(f"{m} ohne Filter                          n {len(R)} PF {scalp.pf(R):.2f}")
