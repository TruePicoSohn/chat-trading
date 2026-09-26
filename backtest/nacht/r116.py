# Runde 116: (a) Denkfehler-Pruefung: gleiche ORB-Bots auf HistData-CFD 2021 ("X") und Futures im Ueberlappungszeitraum 2021-09-24..2021-12-31
# Trade fuer Trade vergleichen (Richtung gleich? R-Korrelation? PF). (b) Nutzer-Strat: ORB 09:15-09:30 NY, Ausbruch per Kerzenschluss, beide Epochen + Muenzwurf.
import sys, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, bib
_s = open("nacht/r34.py").read(); exec(_s[_s.index("@numba.njit"):_s.index("EXITS =")].replace("cache=True", "").replace("@numba.njit", "@__import__('numba').njit"))
def lauf(m, s0, n, fenster, tmin, vf, k, zuf=False, von=None, bis=None, rng=np.random.default_rng(3)):
    tick, pv = markt.SPEC[m]; d, S0, ctx = bib.signale(m); R, B, r60, tt = bib.filter_minute(m, d, S0, ctx); d["t_close"] = d.t + 60; N = len(d); tcl = d.t.to_numpy() + 60
    arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64)); minst = 3 * (2 * tick * pv + 1.24) / pv
    a = scalp.orb(d, tick, s0, n, 1, fenster=fenster); j = bib.auf_minute(tcl, a.t.to_numpy()); dr = a.dir.to_numpy().astype(np.int64); st = a.stop.to_numpy()
    o_ = np.argsort(j, kind="stable"); j, dr, st = j[o_].astype(np.int64), dr[o_], st[o_]
    ok = (j < N - 1) & np.isfinite(st) & (st >= minst)
    if von: ok &= (d.t.to_numpy()[np.minimum(j, N - 1)] >= pd.Timestamp(von, tz="UTC").timestamp()) & (d.t.to_numpy()[np.minimum(j, N - 1)] < pd.Timestamp(bis, tz="UTC").timestamp())
    j, dr, st = j[ok], dr[ok], st[ok]
    if zuf: dr = rng.choice(np.array([-1, 1]), size=len(dr))
    mk = (dr * tt[j] >= tmin) if tmin else np.ones(len(j), bool)
    if vf: mk &= B[vf][j]
    out = sim(*arr, j[mk], dr[mk], st[mk], float(k), 0.0, 0.0, 0.0, 0, 0, tick, pv, 1.24); okk = ~np.isnan(out[:, 0])
    tag = pd.to_datetime(out[okk, 1], unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d")
    return pd.DataFrame({"tag": tag, "R": out[okk, 0], "dir": dr[mk][okk], "stop": st[mk][okk]})
if sys.argv[1] == "ueberlapp":
    print("== (a) Ueberlappung 2021-09-24..2021-12-31: HistData-CFD gegen Futures, gleiche Bots")
    for m0, s0, n, tmin, vf, k in (("MNQ", 570, 15, 3, "Vortag unter Schnitt", 3), ("MNQ", 570, 15, 0, None, 2), ("MGC", 480, 30, 3, "ruhiger Vortag", 2), ("ES", 570, 15, 0, None, 2), ("MGC", 570, 15, 0, None, 2), ("MCL", 540, 15, 0, None, 2)):
        a = lauf(m0 + "X", s0, n, 60, tmin, vf, k, von="2021-09-24", bis="2022-01-01"); b = lauf(m0, s0, n, 60, tmin, vf, k, von="2021-09-24", bis="2022-01-01")
        x = a.merge(b, on="tag", suffixes=("_cfd", "_fut"))
        print(f"{m0} {s0 // 60:02d}:{s0 % 60:02d} {n}m T>={tmin} {vf or '-'} {k}R | Trades CFD {len(a)} Fut {len(b)} gemeinsam {len(x)} | Richtung gleich {np.mean(x.dir_cfd == x.dir_fut):.0%}"
              f" | R-Korr {np.corrcoef(x.R_cfd, x.R_fut)[0, 1]:.2f} | Stop CFD/Fut {x.stop_cfd.median():.2f}/{x.stop_fut.median():.2f} | PF CFD {scalp.pf(a.R.to_numpy()):.2f} Fut {scalp.pf(b.R.to_numpy()):.2f}", flush=True)
else:
    print("== (b) ORB 09:15-09:30 (15m-Range), Ausbruch per 1m-Schluss, Fenster 60 bzw. 390 min")
    for m0 in ("MNQ", "ES", "MGC", "MCL"):
        for fen in (60, 390):
            for tmin, tn in ((0, "-"), (2, "T>=2"), (3, "T>=3")):
                for k in (1, 2, 3, 0):
                    z = []
                    for suf in ("D", ""):
                        e = lauf(m0 + suf, 555, 15, fen, tmin, None, k); c = lauf(m0 + suf, 555, 15, fen, tmin, None, k, zuf=True)
                        z.append(f"{len(e):4d} PF {scalp.pf(e.R.to_numpy()):.2f} (Muenze {scalp.pf(c.R.to_numpy()):.2f})")
                    print(f"{m0:3s} Fenster {fen:3d} {tn:4s} {k if k else 'Schl'}R | 2016-21: {z[0]} | 2021-26: {z[1]}", flush=True)
