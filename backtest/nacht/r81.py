# Runde 81: Chartformationen (chart.py) auf 5m / 15m / 60m, alle 4 Maerkte. Ausstiege: Measured Move (Musterhoehe), 2R, bis Schluss.
# Filter: keiner / Trend >= 2 / 60m-EMA20 / ruhiger Vortag / ICT-Filter. Walk-Forward: Auswahl nur 2021-2023 (PF >= 1,3, 2022 und 2023 je >= 1,2, >= 60 Trades),
# Bewertung 2024-09/2026. Kontrolle: dieselbe Suche mit Muenzwurf-Richtung.
import sys, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, bib, chart
_s = open("nacht/r34.py").read(); exec(_s[_s.index("@numba.njit"):_s.index("EXITS =")].replace("cache=True", "").replace("@numba.njit", "@__import__('numba').njit"))
JG = np.array([pd.Timestamp(f"{y}-01-01", tz="UTC").timestamp() for y in range(2021, 2028)])
rows = []; RNG = np.random.default_rng(11)
for m in ("MGC", "MNQ", "ES", "MCL"):
    tick, pv = markt.SPEC[m]; minst = 3 * (2 * tick * pv + 1.24) / pv
    d, S0, ctx = bib.signale(m); R, B, r60, tt = bib.filter_minute(m, d, S0, ctx); N = len(d); tcl = d.t.to_numpy() + 60
    arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    for tfm in (5, 15, 60):
        k = bib.kerzen(d, tfm); zz = (k.nymin.to_numpy() >= 180) & (k.nymin.to_numpy() < 900)
        F = chart.formationen(*(k[x].to_numpy() for x in "ohlc"), tick)
        for fn, lst in F.items():
            a = np.array(lst); jj = a[:, 0].astype(int); ok = zz[jj]; a = a[ok]; jj = jj[ok]
            if len(a) < 60: continue
            jm = bib.auf_minute(tcl, k.tz.to_numpy()[jj]); ok = jm < N - 1; a = a[ok]; jm = jm[ok]
            o_ = np.argsort(jm, kind="stable"); jm = jm[o_]; a = a[o_]
            FI = {"-": np.ones(len(jm), bool), "Trend >= 2": a[:, 1] * tt[jm] >= 2, "60m-EMA20": R["60m-EMA20"][jm] == a[:, 1],
                  "ruhiger Vortag": B["ruhiger Vortag"][jm], "ICT-Filter": B["ICT-Filter (NY nicht an LonExp/S&D)"][jm]}
            for zufall in (False, True):
                dr = RNG.choice(np.array([-1, 1]), size=len(a)) if zufall else a[:, 1].astype(np.int64)
                for (fi, fm), en in itertools.product(FI.items(), ("Measured Move", "2R", "bis Schluss")):
                    mk = fm & (a[:, 2] >= minst)
                    if mk.sum() < 60: continue
                    st = a[mk, 2]; k_ = {"2R": 2.0, "bis Schluss": 0.0}.get(en, None)
                    if k_ is None:   # Measured Move: Ziel-Abstand / Stop-Abstand je Trade -> sim braucht k fest; Naeherung: je Trade einzeln nicht moeglich -> mittleres Verhaeltnis in 3 Gruppen
                        ratio = np.clip(a[mk, 3] / st, 0.5, 6.0); out = np.full((mk.sum(), 3), np.nan)
                        for lo_, hi_ in ((0.5, 1.25), (1.25, 2.5), (2.5, 6.01)):
                            g = (ratio >= lo_) & (ratio < hi_)
                            if g.sum(): out[g] = sim(*arr, jm[mk][g], dr[mk][g], st[g], float(np.median(ratio[g])), 0.0, 0.0, 0.0, 0, 0, tick, pv, 1.24)
                        # Hinweis: Gruppen einzeln simuliert -> Blockieren nur innerhalb der Gruppe (kleine Ueberschaetzung)
                    else:
                        out = sim(*arr, jm[mk], dr[mk], st, k_, 0.0, 0.0, 0.0, 0, 0, tick, pv, 1.24)
                    okk = ~np.isnan(out[:, 0]); Rr = out[okk, 0]
                    if len(Rr) < 60: continue
                    y = np.searchsorted(JG, out[okk, 2], side="right") + 2020
                    Rt = Rr[y <= 2023]; Ro = Rr[y >= 2024]
                    p22 = scalp.pf(Rt[y[y <= 2023] == 2022]) if (y == 2022).sum() >= 5 else 0; p23 = scalp.pf(Rt[y[y <= 2023] == 2023]) if (y == 2023).sum() >= 5 else 0
                    rows.append(dict(m=m, tf=tfm, formation=fn, filter=fi, ausstieg=en, zufall=zufall, n=len(Rr), wr=(Rr > 0).mean(), pf=scalp.pf(Rr),
                                     n_train=len(Rt), pf_train=scalp.pf(Rt), p22=p22, p23=p23, n_test=len(Ro), pf_test=scalp.pf(Ro), R_test=Ro.sum()))
        print(m, tfm, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r81.pkl")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); F_ = lambda v: f"{v:.2f}"
ech = e[~e.zufall]; zuf = e[e.zufall]
print(f"\n{len(ech)} echte Kombis | Median-PF {ech.pf.median():.2f} | Muenzwurf Median-PF {zuf.pf.median():.2f}")
print("\n== je Formation (ohne Filter, Measured Move): PF gesamt | Trades")
print(ech[(ech["filter"] == "-") & (ech.ausstieg == "Measured Move")].groupby("formation").agg(pf=("pf", "median"), n=("n", "sum"), wr=("wr", "median")).sort_values("pf", ascending=False).to_string(float_format=F_))
sel = lambda x: x[(x.n_train >= 60) & (x.pf_train >= 1.3) & (x.p22 >= 1.2) & (x.p23 >= 1.2)]
se, sz = sel(ech), sel(zuf)
print(f"\n== WALK-FORWARD: auf 2021-23 ausgewaehlt: echt {len(se)} | Muenzwurf {len(sz)}")
print(f"   2024-26 (ungesehen): echt Median-PF {se.pf_test.median():.2f}, Anteil PF > 1: {(se.pf_test > 1).mean():.0%} | Muenzwurf Median-PF {sz.pf_test.median():.2f}, Anteil > 1: {(sz.pf_test > 1).mean():.0%}")
print(se.sort_values("pf_train", ascending=False).head(25)[["m", "tf", "formation", "filter", "ausstieg", "n_train", "pf_train", "n_test", "pf_test"]].to_string(index=False, float_format=F_))
