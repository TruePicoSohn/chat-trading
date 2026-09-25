# Runde 94: SCALPING auf allen Maerkten mit denselben Einstiegen wie der grosse Misch-Masch (r91: bib, Kerzen/Chart 1m-4h, Checkliste,
# Internet-Strategien, Indikatoren, Volumenprofil, Zeit-Raster-ORB, bei BTC Footprint). Nur Einstiege auf 1m/5m (+ zeitbasierte).
# Scalping-Ausstiege: Ziel in Ticks, Stop 1x oder 1,5x Ziel, max 5 / 10 / 30 min. Filter: - und die 5 Kernfilter.
# Zeitraeume 2021-23 | 01/24-06/25 | 07/25-09/26, Muenzwurf-Kontrolle. Aufruf: python nacht/r94.py MARKT
import sys, itertools
src = open("nacht/r91.py").read(); a = src.index("S = {k_: v_ for k_, v_ in S.items() if len(v_[0]) > 0}")
src = src[:a] + "S = {k_: v_ for k_, v_ in S.items() if len(v_[0]) > 0}\n" + src[src.index("# NFP: erster Freitag"):src.index('print(m, "Einstiege"')]
exec(src)
ZT = {"MGC": (10, 20), "MNQ": (16, 32), "ES": (8, 16), "MCL": (10, 20), "BTC": (20, 40)}[m]
EXS = {f"Ziel {z} Ticks, Stop {sf:g}x, max {mm} min": (z, sf, mm) for z in ZT for sf in (1.0, 1.5) for mm in (5, 10, 30)}
KERN = ["Trend >= 2", "60m-EMA20", "ICT-Filter (NY nicht an LonExp/S&D)", "ruhiger Vortag", "kein NFP-Freitag NY"]
T24, T257 = (pd.Timestamp(x, tz="UTC").timestamp() for x in ("2024-01-01", "2025-07-01")); rows = []
def scalp_tauglich(sn):
    return sn.startswith("ORB") or not any(x in sn for x in (" 15m", " 30m", " 60m", " 4h", " 240m"))   # ORB: Laenge der Spanne, Einstieg 1m
for zufall in (False, True):
    RNG = np.random.default_rng(3)
    for sn, (j, dr, st) in S.items():
        if not scalp_tauglich(sn): continue
        j = np.asarray(j, np.int64); dr = np.asarray(dr, np.int64); o_ = np.argsort(j, kind="stable"); j, dr = j[o_], dr[o_]; ok = j < N - 1; j, dr = j[ok], dr[ok]
        if len(j) < 150: continue
        if zufall: dr = RNG.choice(np.array([-1, 1]), size=len(dr))
        FI = {"-": np.ones(len(j), bool), "Trend >= 2": dr * tt[j] >= 2, "60m-EMA20": R["60m-EMA20"][j] == dr, "ICT-Filter (NY nicht an LonExp/S&D)": B["ICT-Filter (NY nicht an LonExp/S&D)"][j],
              "ruhiger Vortag": B["ruhiger Vortag"][j], "kein NFP-Freitag NY": B["kein NFP-Freitag NY"][j]}
        for (fi, fm), (en, (z, sf, mm)) in itertools.product(FI.items(), EXS.items()):
            if fm.sum() < 150: continue
            sd = np.full(fm.sum(), sf * z * tick)
            out = sim(*arr, j[fm], dr[fm], sd, 1.0 / sf, 0.0, 0.0, 0.0, 0, mm, tick, pv, FEE)
            okk = ~np.isnan(out[:, 0]); Rr = out[okk, 0]; te = out[okk, 2]
            if len(Rr) < 150: continue
            P = lambda a_, b_: scalp.pf(Rr[(te >= a_) & (te < b_)]) if ((te >= a_) & (te < b_)).sum() >= 20 else np.nan
            usd = Rr * sd[okk] * pv
            rows.append(dict(m=m, einstieg=sn, filter=fi, ausstieg=en, zufall=zufall, n=len(Rr), wr=(Rr > 0).mean(), pf=scalp.pf(Rr),
                             pf_21_23=P(0, T24), pf_24_H125=P(T24, T257), pf_test=P(T257, 2e10), n_test=int((te >= T257).sum()), usd_je_trade=usd.mean()))
    print(m, "Zufall" if zufall else "echt", len(rows), flush=True)
pd.DataFrame(rows).to_pickle(f"nacht/r94_{m}.pkl"); print("fertig", m, len(rows))
