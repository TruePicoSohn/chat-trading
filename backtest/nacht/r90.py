# Runde 90: BTC nachholen, was bei MGC gemacht wurde:
#  a) Zeit-Raster Eroeffnungsspannen: Start alle 30 min rund um die Uhr (ohne 17-18 Uhr), Laenge 5/15/30/60 min, Einstieg erster 1m-Schluss ausserhalb
#     (innerhalb 60 min), Stop andere Seite; Filter -, Trend >= 2, 60m-EMA20, VWAP-Seite; Ausstiege 1R/2R/3R/bis Schluss/BE+Trail/2R max 90.
#  b) Gebuehren 6 $ und 2,50 $ je Runde.  c) Scalping (Ziel 20/40 Ticks = 100/200 $-Punkte, Stop 1,5x, max 5/10 min) auf allen bib-Einstiegen.
# Bewertung: WF-A Auswahl 2021-23 -> 2024-26 | WF-B Auswahl 01/24-06/25 -> 07/25-09/26 + rueckwaerts; je mit Muenzwurf.
import sys, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, bib
_s = open("nacht/r34.py").read(); exec(_s[_s.index("@numba.njit"):_s.index("EXITS =")].replace("cache=True", "").replace("@numba.njit", "@__import__('numba').njit"))
m = "BTC"; tick, pv = markt.SPEC[m]; RNG = np.random.default_rng(5)
d, S0, ctx = bib.signale(m); R, B, r60, tt = bib.filter_minute(m, d, S0, ctx); N = len(d); tcl = d.t.to_numpy() + 60
arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
T24, T25, T257 = (pd.Timestamp(x, tz="UTC").timestamp() for x in ("2024-01-01", "2025-01-01", "2025-07-01")); JG = [pd.Timestamp(f"{y}-01-01", tz="UTC").timestamp() for y in (2022, 2023, 2024)]
EX = {"1R": (1, 0, 0, 0, 0, 0), "2R": (2, 0, 0, 0, 0, 0), "3R": (3, 0, 0, 0, 0, 0), "bis Schluss": (0, 0, 0, 0, 0, 0), "BE 1R + Trail 1,5R ab 2R": (0, 1, 2, 1.5, 0, 0), "2R max 90 min": (2, 0, 0, 0, 0, 90)}
rows = []
def werte(name, j, dr, st, fil, en, ex, fee, zufall, scalp_ziel=None):
    if zufall: dr = RNG.choice(np.array([-1, 1]), size=len(dr))
    if scalp_ziel is None: out = sim(*arr, j, dr, st, float(ex[0]), float(ex[1]), float(ex[2]), float(ex[3]), ex[4], ex[5], tick, pv, fee)
    else: st = np.full(len(j), 1.5 * scalp_ziel * tick); out = sim(*arr, j, dr, st, 1 / 1.5, 0.0, 0.0, 0.0, 0, ex, tick, pv, fee)
    ok = ~np.isnan(out[:, 0]); Rr = out[ok, 0]; te = out[ok, 2]
    if len(Rr) < 100: return
    P = lambda a, b: scalp.pf(Rr[(te >= a) & (te < b)]) if ((te >= a) & (te < b)).sum() >= 5 else 0.0
    rows.append(dict(einstieg=name, filter=fil, ausstieg=en, gebuehr=fee, zufall=zufall, n=len(Rr), n_alt=int((te < T24).sum()),
                     pf_alt=P(0, T24), p22=P(JG[0], JG[1]), p23=P(JG[1], JG[2]), pf_24_26=P(T24, 2e9), n_aus=int(((te >= T24) & (te < T257)).sum()),
                     pf_aus=P(T24, T257), p24=P(T24, T25), p25h1=P(T25, T257), pf_test=P(T257, 2e9)))
# a) Zeit-Raster
SIG = {}
for s0 in range(0, 1440, 30):
    if 1020 <= s0 < 1080: continue
    for n_ in (5, 15, 30, 60):
        if (s0 < 1020 and s0 + n_ > 1020) or s0 + n_ > 1440: continue   # keine Spanne ueber Pause oder Mitternacht
        try: a = scalp.orb(d, tick, s0, n_, 1, fenster=60)
        except ValueError: continue          # keine Kerzen in diesem Fenster
        if len(a) < 100: continue
        j = bib.auf_minute(tcl, a.t.to_numpy()); SIG[f"ORB {s0 // 60:02d}:{s0 % 60:02d} {n_}m"] = (j, a.dir.to_numpy().astype(int), a.stop.to_numpy())
print("Zeit-Raster Einstiege:", len(SIG), flush=True)
for fee, zufall in itertools.product((6.0, 2.5), (False, True)):
    minst = 3 * (2 * tick * pv + fee) / pv
    for sn, (j, dr, st) in SIG.items():
        j = np.asarray(j, np.int64); dr = np.asarray(dr, np.int64); st = np.asarray(st, float); o_ = np.argsort(j, kind="stable"); j, dr, st = j[o_], dr[o_], st[o_]
        ok = (j < N - 1) & np.isfinite(st) & (st >= minst); j, dr, st = j[ok], dr[ok], st[ok]
        FI = {"-": np.ones(len(j), bool), "Trend >= 2": dr * tt[j] >= 2, "60m-EMA20": R["60m-EMA20"][j] == dr, "VWAP-Seite": R["VWAP-Seite"][j] == dr}
        for (fi, fm), (en, ex) in itertools.product(FI.items(), EX.items()):
            if fm.sum() >= 100: werte(sn, j[fm], dr[fm], st[fm], fi, en, ex, fee, zufall)
    print("Raster fertig: Gebuehr", fee, "Zufall", zufall, len(rows), flush=True)
# c) Scalping auf allen bib-Einstiegen (ohne Mindeststop), Gebuehr 6 / 2,5
for fee, zufall in itertools.product((6.0, 2.5), (False, True)):
    for sn, (j, dr, st) in S0.items():
        j = np.asarray(j, np.int64); dr = np.asarray(dr, np.int64); o_ = np.argsort(j, kind="stable"); j, dr = j[o_], dr[o_]; ok = j < N - 1; j, dr = j[ok], dr[ok]
        for z, mm in itertools.product((20, 40), (5, 10)): werte("SCALP " + sn, j, dr, None, "-", f"Ziel {z} Ticks, max {mm} min", mm, fee, zufall, scalp_ziel=z)
    print("Scalping fertig: Gebuehr", fee, "Zufall", zufall, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r90.pkl"); pd.set_option("display.width", 250)
for art, grp in (("ZEIT-RASTER", e[~e.einstieg.str.startswith("SCALP")]), ("SCALPING", e[e.einstieg.str.startswith("SCALP")])):
    print(f"\n######## {art}")
    for (fee, zuf), x in grp.groupby(["gebuehr", "zufall"]):
        A = x[(x.n_alt >= 100) & (x.pf_alt >= 1.3) & (x.p22 >= 1.2) & (x.p23 >= 1.2)]
        Bx = x[(x.n_aus >= 100) & (x.pf_aus >= 1.3) & (x.p24 >= 1.2) & (x.p25h1 >= 1.2)]
        print(f"Gebuehr {fee:.2f} {'MUENZWURF' if zuf else 'echt     '} | Kombis {len(x):5d}, Median-PF gesamt-Test {x.pf_test.median():.2f} "
              f"| WF-A (2021-23 -> 2024-26): {len(A):3d} ausgewaehlt, Median-PF danach {A.pf_24_26.median():.2f} (> 1: {(A.pf_24_26 > 1).mean():.0%}) "
              f"| WF-B (24-H1/25 -> Test): {len(Bx):3d}, Test {Bx.pf_test.median():.2f} (> 1: {(Bx.pf_test > 1).mean():.0%}), rueckwaerts {Bx.pf_alt.median():.2f}")
    x = grp[(grp.gebuehr == 2.5) & ~grp.zufall]; st_ = x[(x.pf_alt >= 1.2) & (x.pf_aus >= 1.2) & (x.pf_test >= 1.2) & (x.n_alt >= 100)]
    print(f"Gebuehr 2,50 echt, in ALLEN 3 Zeitraeumen PF >= 1,2: {len(st_)}")
    print(st_.sort_values("pf_test", ascending=False).head(10)[["einstieg", "filter", "ausstieg", "n", "pf_alt", "pf_aus", "pf_test"]].round(2).to_string(index=False))
