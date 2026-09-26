# Runde 113: Zeit-Raster (Start alle 30 min, Laenge 5/15/30/60) x Trend (-, >=2, >=3) x Vortag (-, ruhig, unter Schnitt) x Ziel (2R, 3R)
# auf BEIDEN Epochen (2016-21 HistData "D", 2021-26 Futures) und mit Muenzwurf-Richtung. Frage: ueberleben mehr echte Zellen beide Epochen
# (PF > 1,15 in jeder Epoche und je >= 40 Trades) als Muenzwurf-Zellen? Aufruf: python nacht/r113.py MARKT
import sys, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, bib
_s = open("nacht/r34.py").read(); exec(_s[_s.index("@numba.njit"):_s.index("EXITS =")].replace("cache=True", "").replace("@numba.njit", "@__import__('numba').njit"))
m0 = sys.argv[1]; rows = []; RNG = np.random.default_rng(13)
for suf in ("D", ""):
    m = m0 + suf; tick, pv = markt.SPEC[m]; d, S0, ctx = bib.signale(m); R, B, r60, tt = bib.filter_minute(m, d, S0, ctx); d["t_close"] = d.t + 60; N = len(d); tcl = d.t.to_numpy() + 60
    arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64)); minst = 3 * (2 * tick * pv + 1.24) / pv
    for s0 in range(0, 1440, 30):
        if 1020 <= s0 < 1080: continue
        for n in (5, 15, 30, 60):
            if (s0 < 1020 and s0 + n > 1020) or s0 + n > 1440: continue
            try: a = scalp.orb(d, tick, s0, n, 1, fenster=60)
            except ValueError: continue
            if len(a) < 50: continue
            j = bib.auf_minute(tcl, a.t.to_numpy()); dr0 = a.dir.to_numpy().astype(np.int64); st = a.stop.to_numpy()
            o_ = np.argsort(j, kind="stable"); j, dr0, st = j[o_].astype(np.int64), dr0[o_], st[o_]; ok = (j < N - 1) & np.isfinite(st) & (st >= minst); j, dr0, st = j[ok], dr0[ok], st[ok]
            for zuf in (False, True):
                dr = RNG.choice(np.array([-1, 1]), size=len(dr0)) if zuf else dr0
                for (tn, tm), (vn, vm), k in itertools.product((("-", None), ("T>=2", 2), ("T>=3", 3)), (("-", None), ("ruhig", "ruhiger Vortag"), ("unter", "Vortag unter Schnitt")), (2, 3)):
                    mk = np.ones(len(j), bool)
                    if tm: mk &= dr * tt[j] >= tm
                    if vm: mk &= B[vm][j]
                    if mk.sum() < 40: continue
                    out = sim(*arr, j[mk], dr[mk], st[mk], float(k), 0.0, 0.0, 0.0, 0, 0, tick, pv, 1.24); Rr = out[~np.isnan(out[:, 0]), 0]
                    rows.append(dict(epoche="2016-21" if suf else "2021-26", start=f"{s0 // 60:02d}:{s0 % 60:02d}", laenge=n, trend=tn, vortag=vn, ziel=k, zufall=zuf, n=len(Rr), pf=scalp.pf(Rr)))
    print(m, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle(f"nacht/r113_{m0}.pkl")
k_ = ["start", "laenge", "trend", "vortag", "ziel", "zufall"]
X = pd.merge(e[e.epoche == "2016-21"], e[e.epoche == "2021-26"], on=k_, suffixes=("_alt", "_neu"))
X["beide"] = (X.pf_alt > 1.15) & (X.pf_neu > 1.15) & (X.n_alt >= 40) & (X.n_neu >= 40)
for zuf, g in X.groupby("zufall"):
    print(f"{m0} {'MUENZWURF' if zuf else 'echt     '}: Zellen {len(g)} | beide Epochen PF > 1,15: {g.beide.sum()} ({g.beide.mean():.1%}) | Korrelation PF alt/neu {np.corrcoef(g.pf_alt.clip(0, 5), g.pf_neu.clip(0, 5))[0, 1]:.2f}")
pd.set_option("display.width", 200)
print(X[~X.zufall & X.beide].sort_values("pf_alt", ascending=False).head(15)[["start", "laenge", "trend", "vortag", "ziel", "n_alt", "pf_alt", "n_neu", "pf_neu"]].to_string(index=False, float_format=lambda v: f"{v:.2f}"))
