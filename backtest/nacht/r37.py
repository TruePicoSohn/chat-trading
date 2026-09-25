# Runde 37: Kandidaten aus Runde 35/36 ueber alle Jahre + Prop-Simulation "Gold ruhig + MNQ (Trend>=2 + Gap, Mitziehen)"
import sys, io, contextlib, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
from trend5 import trend_minute
from r34 import sim
def orb_tr(m, s0, n, ex, regel):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); d["t_close"] = d.t + 60
    tt = trend_minute(m).reindex(d.t_close.to_numpy()).fillna(0).to_numpy()
    tg = d[d.nymin < 970].groupby("tag").agg(C=("c", "last"), H=("h", "max"), L=("l", "min")); atr = (tg.H - tg.L).rolling(14).mean().shift(); vC = tg.C.shift()
    tagO = d.groupby("tag").o.first()
    a = scalp.orb(d, tick, s0, n, 1, fenster=60); j = np.searchsorted(d.t_close.to_numpy(), a.t.to_numpy())
    dr = a.dir.to_numpy().astype(np.int64); st = a.stop.to_numpy(); ok = st >= 3 * (2 * tick * pv + 1.24) / pv; j, dr, st = j[ok], dr[ok], st[ok]
    tag = d.tag.to_numpy()[j]; sO = d[(d.nymin >= s0) & (d.nymin < s0 + n)].groupby("tag").o.first().reindex(tag).to_numpy(); A = atr.reindex(tag).to_numpy()
    F = dict(trend=dr * tt[j], gap=dr * (sO - vC.reindex(tag).to_numpy()) / A, nacht=dr * (sO - tagO.reindex(tag).to_numpy()) / A,
             minute=d.nymin.to_numpy()[j] - (s0 + n))
    mk = regel(F); j, dr, st = j[mk].astype(np.int64), dr[mk], st[mk]
    arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    r = sim(*arr, j, dr, st, *map(float, ex[:4]), ex[4], ex[5], tick, pv, 1.24); k = ~np.isnan(r[:, 0])
    return pd.DataFrame({"t_ein": r[k, 1], "t_aus": r[k, 2], "R": r[k, 0], "stop": st[k], "dir": dr[k]})
TRAIL = (5, 1, 2, 1, 0, 0); R3 = (3, 0, 0, 0, 0, 0); R3BE = (3, 1, 0, 0, 0, 0)
K = {"MNQ NYSE5 T>=3 trail": ("MNQ", 570, 5, TRAIL, lambda F: F["trend"] >= 3),
     "MNQ NYSE5 T>=2+Gap trail": ("MNQ", 570, 5, TRAIL, lambda F: (F["trend"] >= 2) & (F["gap"] > 0)),
     "MNQ NYSE5 T>=3 oder (T>=2+Gap) trail": ("MNQ", 570, 5, TRAIL, lambda F: (F["trend"] >= 3) | ((F["trend"] >= 2) & (F["gap"] > 0))),
     "MGC 10:00 15m Gap+Min>=3 3R": ("MGC", 600, 15, R3, lambda F: (F["gap"] > 0) & (F["minute"] >= 3)),
     "MGC 10:00 15m Gap+Min>=3 3R+BE1": ("MGC", 600, 15, R3BE, lambda F: (F["gap"] > 0) & (F["minute"] >= 3)),
     "MNQ Asien20 30m Nacht>=0 trail": ("MNQ", 1200, 30, TRAIL, lambda F: F["nacht"] >= -0.008),
     "MES NYSE5 T>=3 3R+BE1": ("ES", 570, 5, R3BE, lambda F: F["trend"] >= 3)}
TR = {}
for nm, (m, s0, n, ex, rg) in K.items():
    x = orb_tr(m, s0, n, ex, rg); TR[nm] = (m, x); y = pd.to_datetime(x.t_aus, unit="s").dt.year.to_numpy()
    print(f"{nm:38s} n {len(x):4d} ({len(x)/60:.1f}/Mon) WR {(x.R>0).mean():.2f} PF {scalp.pf(x.R.to_numpy()):.2f} | " + " ".join(f"{a}:{scalp.pf(x.R.to_numpy()[y==a]):.2f}" for a in range(2021, 2027)), flush=True)
# ---- Prop
src = open("nacht/r32.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index("\nV = {")])
PV["MNQ"] = 2.0
def pk(teile, rg):
    t = []
    for m, listen, fak in teile:
        t.append(usd(einzeln(listen), m, rg * fak))
    return tage(pd.concat(t))
def mq(nm): return TR[nm][1].assign(p=0)
P = {"Gold ruhig + Oel": [("MGC", G_ALT, 1), ("MCL", OEL, 0.5)],
     "Gold ruhig + MNQ T>=3": [("MGC", G_ALT, 1), ("MNQ", [mq("MNQ NYSE5 T>=3 trail")], 0.5)],
     "Gold ruhig + MNQ T>=2+Gap": [("MGC", G_ALT, 1), ("MNQ", [mq("MNQ NYSE5 T>=2+Gap trail")], 0.5)],
     "Gold ruhig + MNQ T>=3 oder T>=2+Gap": [("MGC", G_ALT, 1), ("MNQ", [mq("MNQ NYSE5 T>=3 oder (T>=2+Gap) trail")], 0.5)],
     "Gold ruhig + MES T>=3": [("MGC", G_ALT, 1), ("ES", [mq("MES NYSE5 T>=3 3R+BE1")], 0.5)]}
rows = []
for (nm, teile), rg, firma in itertools.product(P.items(), (500, 750), ("Lucid", "MFFU")):
    tv = pk(teile, rg); s = sim_hyb(tv, tv, firma); n_tr = sum(len(einzeln(l)) for _, l, _ in teile)
    rows.append(dict(paket=nm, risiko=rg, firma=firma, tr_mon=n_tr / 60, usd_mon=tv.sum() / 60, **{k: s[k] for k in ("bestanden", "geplatzt", "tage", "erste_ausz_ab_start", "funded_platzt", "je_konto")}))
pd.set_option("display.width", 250); print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
