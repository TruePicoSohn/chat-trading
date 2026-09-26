# Runde 114: Index-Paket (MNQ + MES) mit echter Kreuzprobe: Zellen aus r113 NUR auf Epoche A auswaehlen (PF >= 1,3, >= 40 Trades,
# max. 1 Zelle je Startzeit, beste 5 MNQ + 3 MES nach PF), dann als Paket (1 Position je Markt) auf Epoche B mit Lucid simulieren.
# Beide Richtungen: A = 2016-21 -> B = 2021-26 und A = 2021-26 -> B = 2016-21.
import sys, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r105.py").read(); exec(src[:src.index("ZELLEN = [")])
VF = {"-": None, "ruhig": "ruhiger Vortag", "unter": "Vortag unter Schnitt"}; TM = {"-": 0, "T>=2": 2, "T>=3": 3}
def bot(m, s0, n, tmin, vf, k):
    tick, pv = markt.SPEC[m]; d, S0, ctx = bib.signale(m); R, B, r60, tt = bib.filter_minute(m, d, S0, ctx); d["t_close"] = d.t + 60; N = len(d); tcl = d.t.to_numpy() + 60
    arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64)); minst = 3 * (2 * tick * pv + 1.24) / pv
    a = scalp.orb(d, tick, s0, n, 1, fenster=60); j = bib.auf_minute(tcl, a.t.to_numpy()); dr = a.dir.to_numpy().astype(np.int64); st = a.stop.to_numpy()
    ok = (j < N - 1) & np.isfinite(st) & (st >= minst); j, dr, st = j[ok].astype(np.int64), dr[ok], st[ok]
    mk = (dr * tt[j] >= tmin) if tmin else np.ones(len(j), bool)
    if vf: mk &= B[vf][j]
    out = sim(*arr, j[mk], dr[mk], st[mk], float(k), 0.0, 0.0, 0.0, 0, 0, tick, pv, 1.24); okk = ~np.isnan(out[:, 0])
    return pd.DataFrame({"t_ein": out[okk, 1], "t_aus": out[okk, 2], "R": out[okk, 0], "stop": st[mk][okk], "pv": pv})
for epA, epB, sufB in (("2016-21", "2021-26", ""), ("2021-26", "2016-21", "D")):
    teile = []; wahl = []
    for m0, anz in (("MNQ", 5), ("ES", 3)):
        e = pd.read_pickle(f"nacht/r113_{m0}.pkl"); e = e[(e.epoche == epA) & ~e.zufall & (e.n >= 40) & (e.pf >= 1.3)].sort_values("pf", ascending=False)
        e = e.drop_duplicates("start").head(anz)
        for r in e.itertuples():
            s0 = int(r.start[:2]) * 60 + int(r.start[3:]); wahl.append(f"{m0} {r.start} {r.laenge}m {r.trend} {r.vortag} {r.ziel}R (PF {r.pf:.2f})")
            teile.append(bot(m0 + sufB, s0, int(r.laenge), TM[r.trend], VF[r.vortag], r.ziel).assign(m=m0))
    T = pd.concat(teile); bl = []
    for m0, g in T.groupby("m"):
        g = g.sort_values("t_ein"); frei = 0; keep = []
        for t0, t1 in zip(g.t_ein.to_numpy(), g.t_aus.to_numpy()): keep.append(t0 >= frei); frei = t1 if t0 >= frei else frei
        bl.append(g[np.array(keep)])
    T = pd.concat(bl); y = pd.to_datetime(T.t_aus, unit="s").dt.year.to_numpy()
    print(f"\n== Auswahl auf {epA}, Test auf {epB}: " + "; ".join(wahl))
    print(f"   Paket auf {epB}: {len(T)} Trades, PF {scalp.pf(T.R.to_numpy()):.2f} | Jahre: " + " ".join(f"{yy}:{scalp.pf(T.R.to_numpy()[y == yy]):.2f}" for yy in sorted(set(y))))
    T["tag"] = pd.to_datetime(T.t_aus, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    tage = pd.date_range(T.tag.min(), T.tag.max(), freq="B"); grp = {d_: g for d_, g in T.groupby("tag")}
    DAYS = [(d_, grp[d_][["R", "stop", "pv"]].to_numpy() if d_ in grp else np.zeros((0, 3))) for d_ in tage]; globals()["DAYS"] = DAYS
    ss = range(0, len(DAYS) - 300, 5); res = [konto_ev(s, pol, "Lucid", eval_max=200, fund_tage=150) for s in ss]; st = np.array([r[0] for r in res])
    erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]
    print(f"   Lucid {epB}: bestanden {(st == 'bestanden').mean():.0%} geplatzt {(st == 'geplatzt').mean():.0%} Zeit {(st == 'Zeit').mean():.0%} | 1. Ausz. Tag {np.median(erste) if erste else float('nan'):.0f} | Ø je Konto {np.mean([sum(b for _, b in r[1]) for r in res]):,.0f} $", flush=True)
