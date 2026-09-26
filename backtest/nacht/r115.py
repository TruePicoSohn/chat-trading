# Runde 115: ZWEI-EPOCHEN-MISCHUNG. Einstiege: bib, Kerzen/Chart (5/15/60/240m), Checkliste (neu84), Internet (neu87), Indikatoren (neu87 + neue neu115),
# ORB-Raster (Start alle 30 min, 5-60 min). Filter: keiner, jeder Einzel-Filter, Kernfilter-Paare. Ausstiege: 1R/2R/3R/bis Schluss/BE+Trail/2R max 90.
# Ohne volumenabhaengige Bausteine (VP, MFI, OBV, VWAP, Volumen-Spitze), da HistData kein Volumen hat.
# Aufruf: python nacht/r115.py MARKT EPOCHE[alt|neu] [zufall]   (alt = 2016-21 HistData "D", neu = 2021-26 Futures)
import sys, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, bib, kerzen, chart, neu84, neu87, neu115
_s = open("nacht/r34.py").read(); exec(_s[_s.index("@numba.njit"):_s.index("EXITS =")].replace("cache=True", "").replace("@numba.njit", "@__import__('numba').njit"))
m0, ep = sys.argv[1], sys.argv[2]; ZUF = len(sys.argv) > 3; m = m0 + ("D" if ep == "alt" else ""); RNG = np.random.default_rng(17)
tick, pv = markt.SPEC[m]; minst = 3 * (2 * tick * pv + 1.24) / pv
d, S, ctx = bib.signale(m); R, B, r60, tt = bib.filter_minute(m, d, S, ctx); N = len(d); tcl = d.t.to_numpy() + 60; d["t_close"] = d.t + 60
TFS = (5, 15, 60, 240)
for tfm in TFS:
    k = bib.kerzen(d, tfm); zz = (k.nymin.to_numpy() >= 180) & (k.nymin.to_numpy() < 900); tz = k.tz.to_numpy(); kc = k.c.to_numpy()
    for pn, (L_, S_, stl, sts) in kerzen.muster(*(k[x].to_numpy() for x in "ohlc"), tick).items():
        L_ = L_ & zz; S_ = S_ & zz; jj = np.flatnonzero(L_ | S_); dr_ = np.where(L_[jj], 1, -1)
        st_ = np.where(dr_ == 1, kc[jj] - stl[jj], sts[jj] - kc[jj]) + tick; jm = bib.auf_minute(tcl, tz[jj]); ok = jm < N; S[f"Kerze {pn} {tfm}m"] = (jm[ok], dr_[ok], st_[ok])
    for fn, lst in chart.formationen(*(k[x].to_numpy() for x in "ohlc"), tick).items():
        a = np.array(lst); jj = a[:, 0].astype(int); ok = zz[jj]; a = a[ok]; jj = jj[ok]; jm = bib.auf_minute(tcl, tz[jj]); ok = jm < N
        S[f"Chart {fn} {tfm}m"] = (jm[ok], a[ok, 1].astype(int), a[ok, 2])
S.update(neu84.einstiege(d, tick, (5, 15))); _B, _R = neu84.filter_(d); B.update(_B); R.update(_R)
S.update(neu87.einstiege(d)); S.update(neu87.indikatoren(d, tick, TFS)); B.update(neu87.filter_(d)); _B, _R = neu87.indikator_filter(d); B.update(_B); R.update(_R)
S.update(neu115.indikatoren2(d, tick, TFS))
for s0 in range(0, 1440, 30):
    if 1020 <= s0 < 1080: continue
    for n_ in (5, 15, 30, 60):
        if (s0 < 1020 and s0 + n_ > 1020) or s0 + n_ > 1440: continue
        try: a = scalp.orb(d, tick, s0, n_, 1, fenster=60)
        except ValueError: continue
        if len(a) >= 50: S[f"ORB-Raster {s0 // 60:02d}:{s0 % 60:02d} {n_}m"] = (bib.auf_minute(tcl, a.t.to_numpy()), a.dir.to_numpy().astype(int), a.stop.to_numpy())
VOL = ("VP ", "MFI", "Volumen", "OBV", "VWAP")
S = {k_: v_ for k_, v_ in S.items() if len(v_[0]) > 0 and not any(x in k_ for x in VOL)}
R = {k_: v_ for k_, v_ in R.items() if not any(x in k_ for x in VOL)}; B = {k_: v_ for k_, v_ in B.items() if not any(x in k_ for x in VOL)}
ny = pd.to_datetime(d.t.to_numpy(), unit="s", utc=True).tz_convert("America/New_York"); nm = d.nymin.to_numpy()
B["kein NFP-Freitag NY"] = ~((ny.dayofweek == 4) & (ny.day <= 7) & (nm >= 480) & (nm < 1080))
arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
print(m, ep, "Einstiege", len(S), "| Richtungsfilter", len(R), "| Filter", len(B), "| Zufall" if ZUF else "", flush=True)
T_MITTE = pd.Timestamp("2019-01-01" if ep == "alt" else "2024-04-01", tz="UTC").timestamp()
EX = {"1R": (1, 0, 0, 0, 0, 0), "2R": (2, 0, 0, 0, 0, 0), "3R": (3, 0, 0, 0, 0, 0), "bis Schluss": (0, 0, 0, 0, 0, 0), "BE 1R + Trail 1,5R ab 2R": (0, 1, 2, 1.5, 0, 0), "2R max 90 min": (2, 0, 0, 0, 0, 90)}
KERN = ["Trend >= 2", "Trend >= 3", "ruhiger Vortag", "Vortag unter Schnitt", "60m-EMA20"]
rows = []
for sn, (j, dr, st) in S.items():
    j = np.asarray(j, np.int64); dr = np.asarray(dr, np.int64); st = np.asarray(st, float); o_ = np.argsort(j, kind="stable"); j, dr, st = j[o_], dr[o_], st[o_]
    ok = (j < N - 1) & np.isfinite(st) & (st >= minst); j, dr, st = j[ok], dr[ok], st[ok]
    if ZUF: dr = RNG.choice(np.array([-1, 1]), size=len(dr))
    if len(j) < 40: continue
    F = {"Trend >= 2": dr * tt[j] >= 2, "Trend >= 3": dr * tt[j] >= 3}
    for k_, v_ in R.items():
        if not k_.startswith("Trend"): F[k_.replace(" (Wert)", "")] = v_[j] == dr
    for k_, v_ in B.items(): F[k_] = v_[j]
    kombis = [("-",)] + [(a,) for a in F] + list(itertools.combinations([x for x in KERN if x in F], 2))
    for kb in kombis:
        mk = np.ones(len(j), bool)
        for f in kb:
            if f != "-": mk &= F[f]
        if mk.sum() < 40: continue
        for en, ex in EX.items():
            out = sim(*arr, j[mk], dr[mk], st[mk], float(ex[0]), float(ex[1]), float(ex[2]), float(ex[3]), ex[4], ex[5], tick, pv, 1.24)
            okk = ~np.isnan(out[:, 0]); Rr = out[okk, 0]; te = out[okk, 2]
            if len(Rr) < 40: continue
            h1 = te < T_MITTE
            rows.append((sn, " + ".join(kb), en, len(Rr), scalp.pf(Rr), scalp.pf(Rr[h1]) if h1.sum() >= 10 else np.nan, scalp.pf(Rr[~h1]) if (~h1).sum() >= 10 else np.nan, Rr.mean()))
    print(m, sn, len(rows), flush=True)
e = pd.DataFrame(rows, columns=["einstieg", "filter", "ausstieg", "n", "pf", "pf_h1", "pf_h2", "r_mittel"]); e["m"] = m0; e["epoche"] = ep; e["zufall"] = ZUF
e.to_pickle(f"nacht/r115_{m0}_{ep}{'_zufall' if ZUF else ''}.pkl"); print("fertig", m, ep, len(e))
