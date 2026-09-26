# Runde 111: "10-Jahres-Paket" aus den Bausteinen, die 2016-21 (HistData) UND 2021-26 (Futures) gehalten haben:
# MNQ London 03:00 30m, MNQ NYSE 15m, MNQ NYSE 5m (je Trend>=3, Vortag unter Schnitt, 3R), MES NYSE 15m (Trend>=3, unter Schnitt, 3R),
# Gold London 03:00 15m (Trend>=3, ruhiger Vortag, 3R). ACHTUNG: Auswahl kennt alle 10 Jahre -> kein ungesehener Zeitraum mehr.
import sys, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r105.py").read(); exec(src[:src.index("ZELLEN = [")])
def bot(m, s0, n, tmin, vf, k):
    tick, pv = markt.SPEC[m]; d, S0, ctx = bib.signale(m); R, B, r60, tt = bib.filter_minute(m, d, S0, ctx); d["t_close"] = d.t + 60; N = len(d); tcl = d.t.to_numpy() + 60
    arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64)); minst = 3 * (2 * tick * pv + 1.24) / pv
    a = scalp.orb(d, tick, s0, n, 1, fenster=60); j = bib.auf_minute(tcl, a.t.to_numpy()); dr = a.dir.to_numpy().astype(np.int64); st = a.stop.to_numpy()
    ok = (j < N - 1) & np.isfinite(st) & (st >= minst); j, dr, st = j[ok].astype(np.int64), dr[ok], st[ok]; mk = (dr * tt[j] >= tmin) & (B[vf][j] if vf else True)
    out = sim(*arr, j[mk], dr[mk], st[mk], float(k), 0.0, 0.0, 0.0, 0, 0, tick, pv, 1.24); okk = ~np.isnan(out[:, 0])
    return pd.DataFrame({"t_ein": out[okk, 1], "t_aus": out[okk, 2], "R": out[okk, 0], "stop": st[mk][okk], "pv": pv})
PAKET = [("MNQ", 180, 30, "Vortag unter Schnitt"), ("MNQ", 570, 15, "Vortag unter Schnitt"), ("MNQ", 570, 5, "Vortag unter Schnitt"), ("ES", 570, 15, "Vortag unter Schnitt"), ("MGC", 180, 15, "ruhiger Vortag")]
alle = []
for suf in ("D", ""):
    for m0, s0, n, vf in PAKET: alle.append(bot(m0 + suf, s0, n, 3, vf, 3).assign(m=m0))
T = pd.concat(alle); bl = []
for m0, g in T.groupby("m"):
    g = g.sort_values("t_ein"); frei = 0; keep = []
    for t0, t1 in zip(g.t_ein.to_numpy(), g.t_aus.to_numpy()): keep.append(t0 >= frei); frei = t1 if t0 >= frei else frei
    bl.append(g[np.array(keep)])
T = pd.concat(bl); y = pd.to_datetime(T.t_aus, unit="s").dt.year.to_numpy()
print(f"10-Jahres-Paket (5 Bots): {len(T)} Trades, PF {scalp.pf(T.R.to_numpy()):.2f} | Jahre: " + " ".join(f"{yy}:{scalp.pf(T.R.to_numpy()[y == yy]):.2f}" for yy in sorted(set(y))))
T["tag"] = pd.to_datetime(T.t_aus, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
tage = pd.date_range(T.tag.min(), T.tag.max(), freq="B"); grp = {d_: g for d_, g in T.groupby("tag")}
ALLE_TAGE = [(d_, grp[d_][["R", "stop", "pv"]].to_numpy() if d_ in grp else np.zeros((0, 3))) for d_ in tage]
k = int(np.searchsorted(tage, pd.Timestamp("2021-09-24")))
for von, bis, nm_ in ((0, len(ALLE_TAGE), "2016-2026"), (0, k, "2016-2021"), (k, len(ALLE_TAGE), "2021-2026")):
    DAYS = ALLE_TAGE[von:bis]; globals()["DAYS"] = DAYS
    ss = range(0, len(DAYS) - 300, 5); res = [konto_ev(s, pol, "Lucid", eval_max=200, fund_tage=150) for s in ss]; st = np.array([r[0] for r in res])
    erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]
    print(f"   Lucid {nm_}: bestanden {(st == 'bestanden').mean():.0%} geplatzt {(st == 'geplatzt').mean():.0%} Zeit {(st == 'Zeit').mean():.0%} | 1. Ausz. Tag {np.median(erste) if erste else float('nan'):.0f} | Ø je Konto {np.mean([sum(b for _, b in r[1]) for r in res]):,.0f} $", flush=True)
