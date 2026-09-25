# Runde 77: KERZENFORMATIONEN (PDF Trading.de) auf 1m/5m/15m/60m, sonst wie Runde 75 (Filter, Paare, Konfluenz mit allen bisherigen Einstiegen, Ausstiege).
# Runde 75/76: ALLES MIT ALLEM - jeder Einstieg (bib.signale, ~35 Sorten) x Filter (einzeln, als Paar, Konfluenz mit anderem Einstieg) x Ausstieg.
# Aufruf: python nacht/r75.py MARKT day|scalp   (day = Daytrading, Ausstiege 1R/2R/3R/bis Schluss/BE+Trail/2R max 90 min;
#                                               scalp = Scalping, Ziel wenige Ticks, Stop 1,5 x Ziel, max 5 / 10 min)
# Rueckwaerts angepasste Daten. Robust = PF >= 1,3 (Scalping 1,2) und JEDES Jahr 2022-2025 PF >= 1,0 (>= 5 Trades), >= 100 Trades.
import sys, itertools, pickle, numba, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
import bib, kerzen
_s = open("nacht/r34.py").read(); exec(_s[_s.index("@numba.njit"):_s.index("EXITS =")].replace("cache=True", ""))
m, modus = sys.argv[1], sys.argv[2]
import os; ZUFALL = os.environ.get("ZUFALL") == "1"; RNG = np.random.default_rng(7)   # Kontrolltest: Richtung per Muenzwurf
tick, pv = markt.SPEC[m]; minst = 3 * (2 * tick * pv + 1.24) / pv
d, S0, ctx = bib.signale(m); R, B, r60, tt = bib.filter_minute(m, d, S0, ctx); N = len(d); K = bib.konfluenz(S0, N)
tcl = d.t.to_numpy() + 60; S = {}
for tfm in ((1, 5) if modus == "scalp" else (5, 15, 60)):
    k = d if tfm == 1 else bib.kerzen(d, tfm)
    M = kerzen.muster(*(k[x_].to_numpy() for x_ in "ohlc"), tick)
    zz = (k.nymin.to_numpy() >= 180) & (k.nymin.to_numpy() < 900)
    for pn, (L_, S_, stl, sts) in M.items():
        L_ = L_ & zz; S_ = S_ & zz; jj = np.flatnonzero(L_ | S_); dr_ = np.where(L_[jj], 1, -1)
        cc = k.c.to_numpy()[jj]; st_ = np.where(dr_ == 1, cc - stl[jj], sts[jj] - cc) + tick
        jm = jj if tfm == 1 else bib.auf_minute(tcl, k.tz.to_numpy()[jj]); ok_ = jm < N
        S[f"{pn} {tfm}m"] = (jm[ok_], dr_[ok_], st_[ok_])
arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
print(m, modus, "Einstiege", len(S), "| Richtungsfilter", len(R), "| Filter", len(B), flush=True)
JG = np.array([pd.Timestamp(f"{y}-01-01", tz="UTC").timestamp() for y in range(2021, 2028)])
if modus == "day":
    EX = {"1R": (1, 0, 0, 0, 0, 0), "2R": (2, 0, 0, 0, 0, 0), "3R": (3, 0, 0, 0, 0, 0), "bis Schluss": (0, 0, 0, 0, 0, 0),
          "BE 1R + Trail 1,5R ab 2R": (0, 1, 2, 1.5, 0, 0), "2R max 90 min": (2, 0, 0, 0, 0, 90)}
    PFMIN = 1.3
else:
    zt = {"MGC": (10, 20), "MNQ": (16, 32), "ES": (8, 12), "MCL": (10, 20)}[m]
    EX = {f"Ziel {z} Ticks, Stop {1.5 * z:g}, max {mm} min": ("scalp", z, mm) for z in zt for mm in (5, 10)}
    PFMIN = 1.2
rows = []; SPEICHER = {}
KERN = ["Trend >= 2", "60m-EMA20", "ICT-Filter (NY nicht an LonExp/S&D)", "ruhiger Vortag"]
for sn, (j, dr, st) in S.items():
    j = np.asarray(j, np.int64); dr = np.asarray(dr, np.int64); st = np.asarray(st, float)
    o_ = np.argsort(j, kind="stable"); j, dr, st = j[o_], dr[o_], st[o_]
    ok0 = (j < N - 1) & np.isfinite(st) & (st >= minst) if modus == "day" else (j < N - 1)
    j, dr, st = j[ok0], dr[ok0], st[ok0]
    if ZUFALL: dr = RNG.choice(np.array([-1, 1]), size=len(dr))
    if len(j) < 100: continue
    F = {"Trend >= 2": dr * tt[j] >= 2, "Trend >= 3": dr * tt[j] >= 3, "RSI60 nicht ueberdehnt": np.where(dr == 1, r60[j] < 70, r60[j] > 30)}
    for k_, v_ in R.items():
        if not k_.startswith("Trend"): F[k_.replace("m-EMA", "m-EMA").replace(" (Wert)", "")] = v_[j] == dr
    for k_, v_ in B.items(): F[k_] = v_[j]
    einzeln = list(F)
    KF = {f"Konfluenz {k2}": K[k2][j] == dr for k2 in K}
    kombis = [("-",)] + [(a,) for a in einzeln] + list(itertools.combinations(einzeln, 2)) + [(k,) for k in KF] + [(k, b_) for k in KF for b_ in KERN if b_ in F]
    FF = {**F, **KF}
    for kb in kombis:
        mk = np.ones(len(j), bool)
        for f in kb:
            if f != "-": mk &= FF[f]
        if mk.sum() < 100: continue
        for en, ex in EX.items():
            if modus == "day":
                out = sim(*arr, j[mk], dr[mk], st[mk], float(ex[0]), float(ex[1]), float(ex[2]), float(ex[3]), ex[4], ex[5], tick, pv, 1.24); sd_ = st[mk]
            else:
                z = ex[1] * tick; sd_ = np.full(mk.sum(), 1.5 * z)
                out = sim(*arr, j[mk], dr[mk], sd_, 1 / 1.5, 0.0, 0.0, 0.0, 0, ex[2], tick, pv, 1.24)
            ok = ~np.isnan(out[:, 0]); Rr = out[ok, 0]
            if len(Rr) < 100: continue
            y = np.searchsorted(JG, out[ok, 2], side="right") + 2020
            jp = []; jn = []
            for yy in (2022, 2023, 2024, 2025):
                rr = Rr[y == yy]; jn.append(len(rr)); jp.append(scalp.pf(rr) if len(rr) else np.nan)
            pf = scalp.pf(Rr); pmin = np.nanmin(jp) if min(jn) >= 5 else 0.0
            name = " + ".join(kb)
            rows.append(dict(m=m, modus=modus, einstieg=sn, filter=name, n_filter=0 if kb == ("-",) else len(kb), ausstieg=en, n=len(Rr), mon=len(Rr) / 60, wr=(Rr > 0).mean(),
                             pf=pf, avgR=Rr.mean(), pf_min_jahr=pmin, halte_min=np.median((out[ok, 2] - out[ok, 1]) / 60)))
            if pf >= PFMIN and pmin >= 1.0:
                stp = pd.Series(sd_, index=d.t.to_numpy()[j[mk] + 1]).groupby(level=0).first().reindex(out[ok, 1]).to_numpy()
                SPEICHER[(m, f"{modus}: {sn} | {name} | {en}")] = pd.DataFrame({"t_ein": out[ok, 1], "t_aus": out[ok, 2], "R": Rr, "stop": stp})
    print(m, modus, sn, len(rows), "robust bisher", len(SPEICHER), flush=True)
e = pd.DataFrame(rows); e.to_pickle(f"nacht/r77_{m}_{modus}{'_zufall' if ZUFALL else ''}.pkl"); pickle.dump(SPEICHER, open(f"nacht/r77_{m}_{modus}{'_zufall' if ZUFALL else ''}_tr.pkl", "wb"))
print("fertig", m, modus, len(e), "Kombis, robust", len(SPEICHER))
