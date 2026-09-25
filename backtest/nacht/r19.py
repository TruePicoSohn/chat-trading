# Runde 19: Scalping (1m) nur an Tagen nach ruhigem Vortag, in Trendrichtung - Gold und Oel, Vergleich mit anderen Tagen
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht"); import numpy as np, pandas as pd, itertools, markt, lib, scalp
from trend5 import trend_minute
GR = pd.Timestamp("2024-01-01").value // 10**9
rows = []
for m in ("MGC", "MCL"):
    d, tick, pv = scalp.vorbereiten(m)
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    tg = d[d.nymin < 16*60+10].groupby("tag").agg(H=("h", "max"), L=("l", "min")); rng = tg.H - tg.L
    eng = ((rng == rng.rolling(7).min()) | ((tg.H < tg.H.shift()) & (tg.L > tg.L.shift()))).shift().fillna(False)
    trm = trend_minute(m); tagOf = pd.Series(d.tag.to_numpy(), index=d.t_close.to_numpy())
    K = {}
    for k in (1, 1.5, 2):
        K[f"Pullback EMA20 k{k}"] = scalp.pullback(d, tick, k, 3*60, 12*60)
        K[f"Impuls folgen k{k}"] = scalp.impuls(d, tick, 3, 2, k, 1, 3*60, 12*60)
    for (st, nm), n, k in itertools.product(((8*60+20, "COMEX"), (3*60, "London"), (9*60+30, "NYSE")), (5, 15), (1, 1.5, 2)):
        K[f"ORB {nm} {n}m k{k}"] = scalp.orb(d, tick, st, n, k, fenster=60)
    for name, a in K.items():
        a = scalp.min_stop(a.dropna(), tick, pv, 3)
        tt = trm.reindex(a.t.to_numpy()).to_numpy(); tg_ = tagOf.reindex(a.t.to_numpy()).to_numpy()
        e_ = pd.Series(tg_).map(eng).fillna(False).to_numpy().astype(bool)
        for lab, msk in (("ruhiger Vortag + Trend", e_ & (a.dir.to_numpy() * tt >= 3)), ("andere Tage + Trend", ~e_ & (a.dir.to_numpy() * tt >= 3))):
            aa = a[msk]
            if name.startswith(("Pullback", "Impuls")): aa = aa.assign(tag=tg_[msk]).groupby("tag").head(3).drop(columns="tag")   # max. 3 je Tag
            tr = lib.backtest(SA, aa, tick=tick, pv=pv, fee=1.24)
            if len(tr) < 30: continue
            y = tr.t_ein < GR; dauer = ((tr.t_aus - tr.t_ein) / 60).median()
            rows.append(dict(markt=m, strategie=name, tage=lab, n=len(tr), wr=(tr.R > 0).mean(), pf=scalp.pf(tr.R), IS=scalp.pf(tr.R[y]), OOS=scalp.pf(tr.R[~y]), haltedauer_min=dauer))
    print(m, "fertig", flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r19.pkl"); pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200)
print("Median-PF:", e.groupby(["markt", "tage"]).pf.median().round(2).to_dict())
print(e[(e.IS > 1.1) & (e.OOS > 1.1)].sort_values("pf", ascending=False).head(20).round(2).to_string(index=False))
