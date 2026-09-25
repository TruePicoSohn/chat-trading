# Runde 103: Ist die Grundpaket-Regel (Sitzungs-ORB + Trendfilter + Vortag-Filter + 2R/3R) als FAMILIE positiv oder nur in den ausgewaehlten Zellen?
# Raster ohne Auswahl: 4 Sitzungen (Asien 18:00 60m, Asien 20:00 30m, London 03:00 15m/30m, US-Eroeffnung 15m) x Trend (-, >=2, >=3)
# x Vortag (-, ruhig = NR7, unter Schnitt) x Ziel (2R, 3R) auf MGC/MNQ/ES/MCL. Zeitraeume 2021-23 | 01/24-06/25 | 07/25-09/26.
# Aufruf: python nacht/r103.py [Maerkte...]  (z. B. MGCD fuer Dukascopy-Daten 2016-2021)
import sys, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, bib
_s = open("nacht/r34.py").read(); exec(_s[_s.index("@numba.njit"):_s.index("EXITS =")].replace("cache=True", "").replace("@numba.njit", "@__import__('numba').njit"))
MAERKTE = sys.argv[1:] or ["MGC", "MNQ", "ES", "MCL"]
GRENZEN = {"": ("2024-01-01", "2025-07-01"), "D": ("2018-01-01", "2020-01-01")}     # HistData: 2016-17 | 2018-19 | 2020-21 (bis 09)
US = {"MGC": (500, 15), "MCL": (540, 15), "ES": (570, 15), "MNQ": (570, 15)}; rows = []
for m in MAERKTE:
    basis = m.rstrip("D") if m.endswith("D") and m != "D" else m; suf = "D" if m != basis else ""
    T1, T2 = (pd.Timestamp(x, tz="UTC").timestamp() for x in GRENZEN[suf])
    tick, pv = markt.SPEC[m]; d, S0, ctx = bib.signale(m); R, B, r60, tt = bib.filter_minute(m, d, S0, ctx); d["t_close"] = d.t + 60; N = len(d); tcl = d.t.to_numpy() + 60
    arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    minst = 3 * (2 * tick * pv + 1.24) / pv
    for sn, (s0, n) in {"Asien 18:00 60m": (1080, 60), "Asien 20:00 30m": (1200, 30), "London 03:00 15m": (180, 15), "London 03:00 30m": (180, 30), "US-Eroeffnung 15m": US[basis], "US-Eroeffnung 5m": (US[basis][0], 5), **({"NYSE 09:30 15m": (570, 15), "NYSE 09:30 5m": (570, 5)} if basis == "MCL" else {})}.items():
        a = scalp.orb(d, tick, s0, n, 1, fenster=60); j = bib.auf_minute(tcl, a.t.to_numpy()); dr = a.dir.to_numpy().astype(np.int64); st = a.stop.to_numpy()
        o_ = np.argsort(j, kind="stable"); j, dr, st = j[o_].astype(np.int64), dr[o_], st[o_]; ok = (j < N - 1) & np.isfinite(st) & (st >= minst); j, dr, st = j[ok], dr[ok], st[ok]
        for (tn, tm), (vn, vm), k in itertools.product((("-", None), ("Trend >= 2", 2), ("Trend >= 3", 3)), (("-", None), ("ruhig", "ruhiger Vortag"), ("unter Schnitt", "Vortag unter Schnitt")), (2, 3)):
            mk = np.ones(len(j), bool)
            if tm: mk &= dr * tt[j] >= tm
            if vm: mk &= B[vm][j]
            if mk.sum() < 20: continue
            out = sim(*arr, j[mk], dr[mk], st[mk], float(k), 0.0, 0.0, 0.0, 0, 0, tick, pv, 1.24); okk = ~np.isnan(out[:, 0]); Rr = out[okk, 0]; te = out[okk, 2]
            P = [(te < T1), (te >= T1) & (te < T2), (te >= T2)]; pf = [scalp.pf(Rr[p]) if p.sum() >= 5 else np.nan for p in P]
            rows.append(dict(m=m, sitzung=sn, trend=tn, vortag=vn, ziel=f"{k}R", n=len(Rr), pf=scalp.pf(Rr), pf1=pf[0], pf2=pf[1], pf3=pf[2], R_summe=Rr.sum()))
    print(m, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle(f"nacht/r103_{'_'.join(MAERKTE)}.pkl"); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400)
F = lambda v: f"{v:.2f}"
print("\n== Familie: Median-PF und Anteil PF > 1 je Trendfilter (alle Sitzungen, Vortag-Filter, Ziele)")
print(e.groupby(["m", "trend"]).agg(n=("pf", "size"), median_pf=("pf", "median"), anteil_ueber_1=("pf", lambda x: (x > 1).mean()),
                                     p1=("pf1", "median"), p2=("pf2", "median"), p3=("pf3", "median")).to_string(float_format=F))
print("\n== Familie je Trend x Vortag (alle Maerkte)"); print(e.groupby(["trend", "vortag"]).agg(median_pf=("pf", "median"), anteil_ueber_1=("pf", lambda x: (x > 1).mean()), p1=("pf1", "median"), p2=("pf2", "median"), p3=("pf3", "median")).to_string(float_format=F))
