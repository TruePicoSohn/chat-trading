# Runde 105: Nachbildbares Grundpaket (12 ORB-Zellen + Gold-Crabel) auf 2021-26 (Futures) und 2016-21 (HistData, ungesehen) als Paket mit Lucid-Simulation.
# Nicht nachgebildet: IB-VA-Bots, MNQ Gap-Fill, Oel Stretch, us1000-Bots (andere Logik) -> Paket ist ein Teil des Grundpakets.
import sys, io, contextlib, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, bib
_s = open("nacht/r34.py").read(); exec(_s[_s.index("@numba.njit"):_s.index("EXITS =")].replace("cache=True", "").replace("@numba.njit", "@__import__('numba').njit"))
src = open("nacht/r50.py").read(); konto_src = src[src.index("def konto_ev"):src.index("dyn = lambda")]
dyn = lambda anteil, lo, hi: (lambda bal, room: float(np.clip(anteil * room, lo, hi))); pol = dict(eval=dyn(0.15, 100, 400), fund=dyn(0.08, 100, 300))
def pnl(arr, risk):
    q = np.clip(np.floor(risk / (arr[:, 1] * arr[:, 2])), 1, 10); return q * arr[:, 0] * arr[:, 1] * arr[:, 2]
exec(konto_src)
PV = {k: markt.SPEC[k][1] for k in markt.SPEC}
ZELLEN = [("MGC", (1200, 30), 3, "ruhiger Vortag", 3), ("MGC", (1080, 60), 3, "Vortag unter Schnitt", 3), ("MGC", (180, 15), 3, "ruhiger Vortag", 3), ("MGC", (500, 15), 3, "ruhiger Vortag", 3),
          ("MNQ", (180, 30), 3, "Vortag unter Schnitt", 3), ("ES", (570, 5), 3, None, 3), ("ES", (570, 15), 3, "Vortag unter Schnitt", 3),
          ("MCL", (1080, 60), 3, None, 2), ("MCL", (570, 5), 3, "ruhiger Vortag", 3), ("MCL", (570, 15), 3, "ruhiger Vortag", 2)]
def paket(suf):
    TR = []
    for m0 in ("MGC", "MNQ", "ES", "MCL"):
        m = m0 + suf; tick, pv = markt.SPEC[m]; d, S0, ctx = bib.signale(m); R, B, r60, tt = bib.filter_minute(m, d, S0, ctx); d["t_close"] = d.t + 60; N = len(d); tcl = d.t.to_numpy() + 60
        arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64)); minst = 3 * (2 * tick * pv + 1.24) / pv
        sig = []
        for mm, (s0, n), tmin, vf, k in [z for z in ZELLEN if z[0] == m0]:
            a = scalp.orb(d, tick, s0, n, 1, fenster=60); j = bib.auf_minute(tcl, a.t.to_numpy()); dr = a.dir.to_numpy().astype(np.int64); st = a.stop.to_numpy()
            ok = (j < N - 1) & np.isfinite(st) & (st >= minst); j, dr, st = j[ok], dr[ok], st[ok]; mk = dr * tt[j] >= tmin
            if vf: mk &= B[vf][j]
            sig.append(pd.DataFrame({"j": j[mk], "dr": dr[mk], "st": st[mk], "k": float(k)}))
        if m0 == "MGC":
            j, dr, st = (np.asarray(x) for x in S0["Crabel Vortagesspanne"]); ok = (j < N - 1) & np.isfinite(st) & (st >= minst); j, dr, st = j[ok].astype(np.int64), dr[ok].astype(np.int64), st[ok]
            mk = (dr * tt[j] >= 3) & B["ruhiger Vortag"][j] & (d.nymin.to_numpy()[j] < 840); sig.append(pd.DataFrame({"j": j[mk], "dr": dr[mk], "st": st[mk], "k": 2.0}))
        S = pd.concat(sig).sort_values("j", kind="stable")                 # eine Position je Markt: Simulator blockiert Folgesignale
        for k in S.k.unique():
            pass
        out = np.vstack([sim(*arr, S.j.to_numpy()[i:i + 1].astype(np.int64), S.dr.to_numpy()[i:i + 1].astype(np.int64), S.st.to_numpy()[i:i + 1], S.k.to_numpy()[i], 0.0, 0.0, 0.0, 0, 0, tick, pv, 1.24) for i in range(len(S))])
        x = pd.DataFrame({"t_ein": out[:, 1], "t_aus": out[:, 2], "R": out[:, 0], "stop": S.st.to_numpy(), "dr": S.dr.to_numpy(), "m": m0}).dropna().sort_values("t_ein")
        frei = 0; keep = []
        for t0, t1 in zip(x.t_ein.to_numpy(), x.t_aus.to_numpy()): keep.append(t0 >= frei); frei = t1 if t0 >= frei else frei
        TR.append(x[np.array(keep)]); print(m, "Trades", int(np.sum(keep)), flush=True)
    return pd.concat(TR)
for suf, name, grenzen in (("", "2021-09 .. 2026-09 (Futures)", ("2024-01-01", "2025-07-01")), ("D", "2016-01 .. 2021-09 (HistData, UNGESEHEN)", ("2018-01-01", "2020-01-01"))):
    T = paket(suf); T["tag"] = pd.to_datetime(T.t_aus, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize(); T["pv"] = T.m.map(PV)
    q = np.clip(np.floor(150 / (T.stop * T.pv)), 1, 10); T["usd"] = q * T.R * T.stop * T.pv
    tage = pd.date_range(T.tag.min(), T.tag.max(), freq="B"); tu = T.groupby("tag").usd.sum().reindex(tage, fill_value=0)
    t1, t2 = (pd.Timestamp(x) for x in grenzen); P = [tu[tu.index < t1], tu[(tu.index >= t1) & (tu.index < t2)], tu[tu.index >= t2]]
    ts = lambda x: x.mean() / x.std() * np.sqrt(len(x)) if x.std() > 0 else 0
    print(f"\n== {name}: Trades {len(T)}, PF {scalp.pf(T.R.to_numpy()):.2f} | Tages-t je Drittel: {ts(P[0]):.2f} / {ts(P[1]):.2f} / {ts(P[2]):.2f} | $ (150 $/Trade) {tu.sum():,.0f}")
    for m0 in ("MGC", "MNQ", "ES", "MCL"):
        x = T[T.m == m0]; print(f"   {m0}: {len(x)} Trades, PF {scalp.pf(x.R.to_numpy()):.2f}, $ {x.usd.sum():,.0f}")
    grp = {d_: g for d_, g in T.groupby("tag")}; globals()["DAYS"] = [(d_, grp[d_][["R", "stop", "pv"]].to_numpy() if d_ in grp else np.zeros((0, 3))) for d_ in tage]
    for firma in ("Lucid",):
        ss = range(0, len(DAYS) - 300, 5); res = [konto_ev(s, pol, firma, eval_max=150, fund_tage=150) for s in ss]; st = np.array([r[0] for r in res])
        erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]
        print(f"   Lucid: bestanden {(st == 'bestanden').mean():.0%} geplatzt {(st == 'geplatzt').mean():.0%} | 1. Ausz. Tag {np.median(erste) if erste else float('nan'):.0f} | Ø je Konto {np.mean([sum(b for _, b in r[1]) for r in res]):,.0f} $", flush=True)
