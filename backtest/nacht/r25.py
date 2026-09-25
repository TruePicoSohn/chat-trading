# Runde 25: breite Scalp-Suche Gold: Eroeffnungsspannen (Asien/London/COMEX/NYSE) x Laenge x Ziel x Tagesfilter x Trend
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht"); import numpy as np, pandas as pd, itertools, markt, lib, scalp
from trend5 import trend_minute
GR = pd.Timestamp("2024-01-01").value // 10**9
d, tick, pv = scalp.vorbereiten("MGC")
SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
tg = d[d.nymin < 970].groupby("tag").agg(Hh=("h", "max"), Ll=("l", "min")); rng = tg.Hh - tg.Ll
eng = ((rng == rng.rolling(7).min()) | ((tg.Hh < tg.Hh.shift()) & (tg.Ll > tg.Ll.shift()))).shift().fillna(False)
trm = trend_minute("MGC"); tagOf = pd.Series(d.tag.to_numpy(), index=d.t_close.to_numpy())
rows = []
for (st, nm), n, k in itertools.product(((20*60, "Asien 20:00"), (180, "London 03:00"), (500, "COMEX 08:20"), (570, "NYSE 09:30"), (600, "10:00")), (5, 10, 15, 30), (1, 2, 3)):
    a = scalp.min_stop(scalp.orb(d, tick, st, n, k, fenster=60).dropna(), tick, pv, 3)
    tt = trm.reindex(a.t.to_numpy()).to_numpy(); e_ = pd.Series(tagOf.reindex(a.t.to_numpy()).to_numpy()).map(eng).fillna(False).to_numpy().astype(bool)
    for tf, lab in itertools.product((3, 5), ("ruhig", "alle")):
        aa = a[(a.dir.to_numpy() * tt >= tf) & (e_ if lab == "ruhig" else True)]
        tr = lib.backtest(SA, aa, tick=tick, pv=pv, fee=1.24)
        if len(tr) < 30: continue
        y = tr.t_ein < GR
        rows.append(dict(session=nm, min=n, ziel=k, trend=tf, tage=lab, n=len(tr), wr=(tr.R > 0).mean(), pf=scalp.pf(tr.R), avgR=tr.R.mean(), IS=scalp.pf(tr.R[y]), OOS=scalp.pf(tr.R[~y])))
e = pd.DataFrame(rows); e.to_pickle("nacht/r25.pkl"); pd.set_option("display.width", 200); pd.set_option("display.max_rows", 80)
print("Median-PF je Session/Tage:", e.groupby(["session", "tage"]).pf.median().round(2).to_dict())
print(e[(e.IS > 1.2) & (e.OOS > 1.2)].sort_values("avgR", ascending=False).head(25).round(2).to_string(index=False))
