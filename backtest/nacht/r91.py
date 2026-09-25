# Runde 91: ALLES auf allen Maerkten (MGC, MNQ, ES, MCL, BTC): r88-Umfang + Zeit-Raster-ORB (Start alle 30 min, 5-60 min),
# Volumenprofil mit marktgerechter Preisstufe, Footprint nur BTC (Futures-Delta nur MGC ab 09/2025). Auswahl A (2021-23) UND B (01/24-06/25).
# Runde 88: wie r87 + Footprint-Naeherung (Binance-Taker-Delta: Divergenz, Absorption, Ungleichgewicht, Ausbruch+Delta, CVD-Filter).
# Runde 87: BTC Misch-Masch ALLES: + Internet-Strategien (neu87) + Indikatoren (Supertrend, Ichimoku, MFI, CCI, Keltner, Fibonacci, ADX, OBV), Zeiteinheiten 1m-4h.
# Runde 85: BTC (Binance BTCUSDT 1m auf CME-MBT-Zeiten, Tick 5 $, 0,1 BTC, Gebuehr 6 $ je Runde), sonst wie r84.
# Runde 84: wie r83 + neue Einstiege/Filter aus der Day-Trading-Checkliste (neu84.py).
# Runde 83: wie r82, aber Auswahl NUR mit neuen Daten: 01/2024-06/2025 (je Halbjahr-Block 2024 und H1-2025 PF >= 1,2, gesamt >= 1,3, >= 100 Trades).
# Test 07/2025-09/2026 (ungesehen), zusaetzlich rueckwaerts 2021-2023.
# Runde 82: MISCH-MASCH ALLES. Einstiege = bib (~34) + Chartformationen (korrigiert, 5/15/60m) + Kerzenformationen (5/15/60m).
# Filter: alle Einzel-Filter inkl. "kein NFP", Paare Kernfilter x alle, Konfluenz mit JEDEM anderen Einstieg (auch Chart/Kerze), Konfluenz x Kernfilter.
# Nur Walk-Forward: Auswahl mit 2021-2023 (>= 150 Trades, PF >= 1,3, 2022 und 2023 je >= 1,2). ZUFALL=1: Muenzwurf-Kontrolle.
# Aufruf: python nacht/r82.py MARKT
import sys, os, itertools, pickle, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, bib, kerzen, chart, neu84, neu87
_s = open("nacht/r34.py").read(); exec(_s[_s.index("@numba.njit"):_s.index("EXITS =")].replace("cache=True", "").replace("@numba.njit", "@__import__('numba').njit"))
m = sys.argv[1]; ZUFALL = os.environ.get("ZUFALL") == "1"; RNG = np.random.default_rng(7)
tick, pv = markt.SPEC[m]; FEE = 6.0 if m == "BTC" else 1.24; minst = 3 * (2 * tick * pv + FEE) / pv
d, S, ctx = bib.signale(m); R, B, r60, tt = bib.filter_minute(m, d, S, ctx); N = len(d); tcl = d.t.to_numpy() + 60
TFS = (1, 5, 15, 30, 60, 240)
for tfm in TFS:
    k = d.assign(tz=d.t + 60) if tfm == 1 else bib.kerzen(d, tfm); zz = (k.nymin.to_numpy() >= 180) & (k.nymin.to_numpy() < 900); tz = k.tz.to_numpy(); kc = k.c.to_numpy()
    for pn, (L_, S_, stl, sts) in kerzen.muster(*(k[x].to_numpy() for x in "ohlc"), tick).items():
        L_ = L_ & zz; S_ = S_ & zz; jj = np.flatnonzero(L_ | S_); dr_ = np.where(L_[jj], 1, -1)
        st_ = np.where(dr_ == 1, kc[jj] - stl[jj], sts[jj] - kc[jj]) + tick; jm = bib.auf_minute(tcl, tz[jj]); ok = jm < N
        S[f"Kerze {pn} {tfm}m"] = (jm[ok], dr_[ok], st_[ok])
    for fn, lst in chart.formationen(*(k[x].to_numpy() for x in "ohlc"), tick).items():
        a = np.array(lst); jj = a[:, 0].astype(int); ok = zz[jj]; a = a[ok]; jj = jj[ok]
        jm = bib.auf_minute(tcl, tz[jj]); ok = jm < N
        S[f"Chart {fn} {tfm}m"] = (jm[ok], a[ok, 1].astype(int), a[ok, 2])
S.update(neu84.einstiege(d, tick, TFS)); _B, _R = neu84.filter_(d); B.update(_B); R.update(_R)
S.update(neu87.einstiege(d)); S.update(neu87.indikatoren(d, tick, TFS)); B.update(neu87.filter_(d)); _B, _R = neu87.indikator_filter(d); B.update(_B); R.update(_R)
VPBIN = {"MGC": 1.0, "MNQ": 5.0, "ES": 2.5, "MCL": 0.05, "BTC": 25.0}[m]
_S, _R, _B = neu87.volumenprofil(d, tick, VPBIN); S.update(_S); R.update(_R); B.update(_B)
if m == "BTC": _S, _R = neu87.footprint(d, tick, TFS); S.update(_S); R.update(_R)
for s0 in range(0, 1440, 30):      # Zeit-Raster Eroeffnungsspannen
    if 1020 <= s0 < 1080: continue
    for n_ in (5, 15, 30, 60):
        if (s0 < 1020 and s0 + n_ > 1020) or s0 + n_ > 1440: continue
        try: a = scalp.orb(d, tick, s0, n_, 1, fenster=60)
        except ValueError: continue
        if len(a) >= 100: S[f"ORB-Raster {s0 // 60:02d}:{s0 % 60:02d} {n_}m"] = (bib.auf_minute(tcl, a.t.to_numpy()), a.dir.to_numpy().astype(int), a.stop.to_numpy())
S = {k_: v_ for k_, v_ in S.items() if len(v_[0]) > 0}; K = {k_: bib.konfluenz({k_: v_}, N)[k_].astype(np.int8) for k_, v_ in S.items()}
# NFP: erster Freitag im Monat ab 08:00 NY
ny = pd.to_datetime(d.t.to_numpy(), unit="s", utc=True).tz_convert("America/New_York"); nm = d.nymin.to_numpy()
B["kein NFP-Freitag NY"] = ~((ny.dayofweek == 4) & (ny.day <= 7) & (nm >= 480) & (nm < 1080))
arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
print(m, "Einstiege", len(S), "| Richtungsfilter", len(R), "| Filter", len(B), "| Zufall" if ZUFALL else "", flush=True)
T24, T25, T257 = (pd.Timestamp(x, tz="UTC").timestamp() for x in ("2024-01-01", "2025-01-01", "2025-07-01"))
JG = np.array([pd.Timestamp(f"{y}-01-01", tz="UTC").timestamp() for y in range(2021, 2028)])
EX = {"1R": (1, 0, 0, 0, 0, 0), "2R": (2, 0, 0, 0, 0, 0), "3R": (3, 0, 0, 0, 0, 0), "bis Schluss": (0, 0, 0, 0, 0, 0),
      "BE 1R + Trail 1,5R ab 2R": (0, 1, 2, 1.5, 0, 0), "2R max 90 min": (2, 0, 0, 0, 0, 90), "Zeit 60 min": (0, 0, 0, 0, 0, 60), "Zeit 120 min": (0, 0, 0, 0, 0, 120)}
KERN = ["Trend >= 2", "60m-EMA20", "ICT-Filter (NY nicht an LonExp/S&D)", "ruhiger Vortag", "kein NFP-Freitag NY"]
rows = []; SPEICHER = {}; SPEICHER_A = {}
for sn, (j, dr, st) in S.items():
    j = np.asarray(j, np.int64); dr = np.asarray(dr, np.int64); st = np.asarray(st, float)
    o_ = np.argsort(j, kind="stable"); j, dr, st = j[o_], dr[o_], st[o_]
    ok0 = (j < N - 1) & np.isfinite(st) & (st >= minst); j, dr, st = j[ok0], dr[ok0], st[ok0]
    if ZUFALL: dr = RNG.choice(np.array([-1, 1]), size=len(dr))
    if len(j) < 100: continue
    F = {"Trend >= 2": dr * tt[j] >= 2, "Trend >= 3": dr * tt[j] >= 3, "RSI60 nicht ueberdehnt": np.where(dr == 1, r60[j] < 70, r60[j] > 30)}
    for k_, v_ in R.items():
        if not k_.startswith("Trend"): F[k_.replace(" (Wert)", "")] = v_[j] == dr
    for k_, v_ in B.items(): F[k_] = v_[j]
    KF = {f"Konfluenz {k2}": K[k2][j] == dr for k2 in K if k2 != sn}
    kombis = [("-",)] + [(a,) for a in F] + [(a, b_) for a in KERN for b_ in F if b_ != a and (b_ not in KERN or KERN.index(b_) > KERN.index(a))] \
             + [(k,) for k in KF] + [(k, b_) for k in KF for b_ in KERN]
    FF = {**F, **KF}
    for kb in kombis:
        mk = np.ones(len(j), bool)
        for f in kb:
            if f != "-": mk &= FF[f]
        if mk.sum() < 100: continue
        for en, ex in EX.items():
            out = sim(*arr, j[mk], dr[mk], st[mk], float(ex[0]), float(ex[1]), float(ex[2]), float(ex[3]), ex[4], ex[5], tick, pv, FEE)
            ok = ~np.isnan(out[:, 0]); Rr = out[ok, 0]
            if len(Rr) < 100: continue
            te = out[ok, 2]; A = (te >= T24) & (te < T257); A1 = (te >= T24) & (te < T25); A2 = (te >= T25) & (te < T257); Z = te >= T257; V = te < T24
            RA = Rr[A]; p1 = scalp.pf(Rr[A1]) if A1.sum() >= 5 else 0; p2 = scalp.pf(Rr[A2]) if A2.sum() >= 5 else 0
            Y22 = (te >= JG[1]) & (te < JG[2]); Y23 = (te >= JG[2]) & (te < JG[3]); p22 = scalp.pf(Rr[Y22]) if Y22.sum() >= 5 else 0; p23 = scalp.pf(Rr[Y23]) if Y23.sum() >= 5 else 0
            name = " + ".join(kb)
            rows.append(dict(m=m, einstieg=sn, filter=name, ausstieg=en, n=len(Rr), n_aus=len(RA), pf_aus=scalp.pf(RA), p24=p1, p25h1=p2,
                             n_test=int(Z.sum()), pf_test=scalp.pf(Rr[Z]), R_test=Rr[Z].sum(), n_alt=int(V.sum()), pf_alt=scalp.pf(Rr[V]), p22=p22, p23=p23, pf_24_26=scalp.pf(Rr[~V])))
            selB = len(RA) >= 100 and scalp.pf(RA) >= 1.3 and min(p1, p2) >= 1.2; selA = V.sum() >= 100 and scalp.pf(Rr[V]) >= 1.3 and min(p22, p23) >= 1.2
            if selA or selB:
                stp = pd.Series(st[mk], index=d.t.to_numpy()[j[mk] + 1]).groupby(level=0).first().reindex(out[ok, 1]).to_numpy()
                df_ = pd.DataFrame({"t_ein": out[ok, 1], "t_aus": out[ok, 2], "R": Rr, "stop": stp}); key = (m, f"day: {sn} | {name} | {en}")
                if selB: SPEICHER[key] = df_
                if selA: SPEICHER_A[key] = df_
    print(m, sn, len(rows), "ausgewaehlt B", len(SPEICHER), "A", len(SPEICHER_A), flush=True)
sfx = "_zufall" if ZUFALL else ""
pd.DataFrame(rows).to_pickle(f"nacht/r91_{m}{sfx}.pkl"); pickle.dump(SPEICHER, open(f"nacht/r91_{m}{sfx}_tr.pkl", "wb")); pickle.dump(SPEICHER_A, open(f"nacht/r91_{m}{sfx}_trA.pkl", "wb"))
print("fertig", m, len(rows), "Kombis, ausgewaehlt B", len(SPEICHER), "A", len(SPEICHER_A))
