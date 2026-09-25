# Runde 102: Paket OHNE jede Auswahl (keine Datenschau): Eroeffnungsspannen-Ausbruch zu den festen Sitzungseroeffnungen je Markt.
# Sitzungen (fest vorgegeben, nicht gesucht): Asien 18:00 (60m), Asien 20:00 (30m), London 03:00 (30m), US-Markt-Eroeffnung
# (MGC COMEX 08:20 15m, MCL NYMEX 09:00 15m, MES/MNQ NYSE 09:30 15m). Einstieg erster 1m-Schluss ausserhalb (60 min), Stop andere Seite,
# Ausstieg einheitlich 2R bzw. 3R (beide gezeigt), kein Filter. Zeitraeume 2021-23 | 01/24-06/25 | 07/25-09/26 + Paket/Lucid.
import sys, io, contextlib, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r78.py").read(); src = src[:src.index("ECHT = gierig")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import markt, scalp, bib
_s = open("nacht/r34.py").read(); exec(_s[_s.index("@numba.njit"):_s.index("EXITS =")].replace("cache=True", "").replace("@numba.njit", "@__import__('numba').njit"))
T24, T257 = (pd.Timestamp(x, tz="UTC").timestamp() for x in ("2024-01-01", "2025-07-01")); G24 = np.searchsorted(pd.DatetimeIndex(tage_idx), pd.Timestamp("2024-01-01"))
US = {"MGC": (500, 15), "MCL": (540, 15), "ES": (570, 15), "MNQ": (570, 15)}
PAK = {2: {}, 3: {}}
for m in ("MGC", "MNQ", "ES", "MCL"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); d["t_close"] = d.t + 60; N = len(d); tcl = d.t.to_numpy() + 60
    arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    for sn, (s0, n) in {"Asien 18:00 60m": (1080, 60), "Asien 20:00 30m": (1200, 30), "London 03:00 30m": (180, 30), "US-Eroeffnung": US[m]}.items():
        a = scalp.orb(d, tick, s0, n, 1, fenster=60); j = bib.auf_minute(tcl, a.t.to_numpy()); dr = a.dir.to_numpy().astype(np.int64); st = a.stop.to_numpy()
        o_ = np.argsort(j, kind="stable"); j, dr, st = j[o_].astype(np.int64), dr[o_], st[o_]; ok = (j < N - 1) & np.isfinite(st) & (st > 0); j, dr, st = j[ok], dr[ok], st[ok]
        for k in (2, 3):
            out = sim(*arr, j, dr, st, float(k), 0.0, 0.0, 0.0, 0, 0, tick, pv, 1.24); okk = ~np.isnan(out[:, 0]); R = out[okk, 0]; te = out[okk, 2]
            P = [scalp.pf(R[p]) for p in ((te < T24), (te >= T24) & (te < T257), (te >= T257))]
            print(f"{m:4s} {sn:18s} {k}R | n {len(R):4d} | PF {scalp.pf(R):.2f} | 21-23 {P[0]:.2f} | 24-H1/25 {P[1]:.2f} | Test {P[2]:.2f}", flush=True)
            PAK[k].setdefault(m, []).append(pd.DataFrame({"t_ein": out[okk, 1], "t_aus": te, "R": R, "stop": st[okk]}))
pol = POL["dynamisch 15 % / 8 %"]
for k, SEL in PAK.items():
    tot = sum(tage_usd(blocke(v), m_) for m_, v in SEL.items())
    TR = pd.concat([blocke(v).assign(m=m_) for m_, v in SEL.items()]); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {d_: g for d_, g in TR.groupby("tag")}
    print(f"\nPaket Sitzungs-ORB ohne Auswahl, {k}R: 2021-23 t {tstat(tot[:G24]):.2f} ({tot[:G24].sum():,.0f} $) | 2024-26 t {tstat(tot[G24:]):.2f} ({tot[G24:].sum():,.0f} $)")
    for per, sl in (("2021-26", slice(None)), ("ab 2024", slice(G24, None))):
        globals()["DAYS"] = [(d_, grp[d_][["R", "stop", "pv"]].to_numpy() if d_ in grp else np.zeros((0, 3))) for d_ in tage_idx][sl]
        ss = range(0, len(DAYS) - 300, 5); res = [konto_ev(s, pol, "Lucid", eval_max=150, fund_tage=150) for s in ss]; stt = np.array([r[0] for r in res])
        erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]
        print(f"   Lucid {per}: bestanden {(stt == 'bestanden').mean():.0%} geplatzt {(stt == 'geplatzt').mean():.0%} | 1. Ausz. Tag {np.median(erste) if erste else float('nan'):.0f} | Ø je Konto {np.mean([sum(b for _, b in r[1]) for r in res]):,.0f} $", flush=True)
