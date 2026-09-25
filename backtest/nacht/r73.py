# Runde 73: ECHTES Scalping (getrennt vom Daytrading): Haltedauer max. 3 / 5 / 10 min, Ziel wenige Ticks, Stop = Ziel oder 1,5 x Ziel.
# Einstiege auf 1m wie r70 (Eroeffnungsspannen, Donchian, VWAP-/EMA20-Ruecksetzer, Innenkerze 5m, IFVG 1m, Stop-Run-Fade).
# Kosten: 1,24 $ je Runde + 1 Tick Schlupf bei Einstieg und Stop. Nur 1-min-Kerzen: liegen Stop und Ziel in derselben Minute, zaehlt der Stop (vorsichtig).
import sys, itertools, pickle, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
src = open("nacht/r34.py").read(); exec(src[:src.index('if __name__')].replace("cache=True", ""))
src = open("nacht/r54.py").read(); exec(src[src.index("def signale"):src.index("rows = []")].replace("def signale", "def ifvg_sig"))
ZT = {"MGC": (5, 10, 20), "MNQ": (8, 16, 32), "ES": (4, 8, 12), "MCL": (5, 10, 20)}
def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()
rows = []; SPEICHER = {}
for m in ("MGC", "MNQ", "ES", "MCL"):
    S, arr, tt, ru, minst, tick, pv = signale(m)
    d = markt.lade(m).reset_index(drop=True); t, o, h, l, c = (d[x].to_numpy() for x in ("t", "o", "h", "l", "c")); nm = d.nymin.to_numpy(); tcl = t + 60
    s = np.array(ifvg_sig(o, h, l, c, 3, False)); S["IFVG 1m"] = (s[:, 0].astype(int), s[:, 1].astype(int), None)
    e20 = ema(c, 20); e50 = ema(c, 50); zeit = (nm >= 180) & (nm < 900)
    lo = zeit & (e20 > e50) & (l <= e20) & (c > e20) & (c > o); sh = zeit & (e20 < e50) & (h >= e20) & (c < e20) & (c < o)
    j = np.flatnonzero(lo | sh); S["EMA20-Ruecksetzer"] = (j, np.where(lo[j], 1, -1), None)
    hh = pd.Series(h).rolling(30).max().shift(1).to_numpy(); ll = pd.Series(l).rolling(30).min().shift(1).to_numpy()
    sS = zeit & (h >= hh + tick) & (c < hh); sL = zeit & (l <= ll - tick) & (c > ll); j = np.flatnonzero(sS | sL); S["Stop-Run-Fade 30"] = (j, np.where(sL[j], 1, -1), None)
    k6 = d.groupby(d.t // 3600).agg(t=("t", "first"), c=("c", "last")); k6["tz"] = k6.t // 3600 * 3600 + 3600; e6 = ema(k6.c.to_numpy(), 20)
    ix = np.searchsorted(k6.tz.to_numpy(), tcl, side="right") - 1; tr60 = np.sign(k6.c.to_numpy()[ix] - e6[ix])
    ZF = {"alle Zeiten": (0, 1440), "London 03-05": (180, 300), "NY 09:30-11:30": (570, 690)}
    for sn, (j, dr, _) in S.items():
        j = np.asarray(j, np.int64); dr = np.asarray(dr, np.int64); o_ = np.argsort(j, kind="stable"); j, dr = j[o_], dr[o_]
        ok = j < len(c) - 1; j, dr = j[ok], dr[ok]
        for (fn, fa), (zn, (z0, z1)) in itertools.product((("-", np.ones(len(j), bool)), ("Trend >= 2", dr * tt[j] >= 2), ("60m-EMA20", tr60[j] == dr)), ZF.items()):
            mk = fa & (nm[j] >= z0) & (nm[j] < z1)
            if mk.sum() < 200: continue
            for zt, sf, hold in itertools.product(ZT[m], (1.0, 1.5), (3, 5, 10)):
                sd = np.full(mk.sum(), sf * zt * tick)
                r = sim(*arr, j[mk], dr[mk], sd, float(1 / sf), 0.0, 0.0, 0.0, 0, hold, tick, pv, 1.24)
                r = r[~np.isnan(r[:, 0])]
                if len(r) < 200: continue
                R = r[:, 0]; y = pd.to_datetime(r[:, 2], unit="s").year.to_numpy(); jp = [scalp.pf(R[y == a]) for a in (2022, 2023, 2024, 2025)]
                usd = R * sd[0] * pv
                name = f"{sn} | {fn} | {zn} | Ziel {zt} Ticks | Stop {sf * zt:g} Ticks | max {hold} min"
                rows.append(dict(m=m, signal=sn, filter=fn, zeit=zn, ziel_ticks=zt, stop_ticks=sf * zt, max_min=hold, n=len(R), je_tag=len(R) / 1250, wr=(R > 0).mean(), pf=scalp.pf(R),
                                 usd_je_trade_1kt=usd.mean(), pf_min_jahr=np.nanmin(jp), haltedauer_min=np.median((r[:, 2] - r[:, 1]) / 60)))
                if rows[-1]["pf"] >= 1.2 and rows[-1]["pf_min_jahr"] >= 1.0:
                    SPEICHER[(m, "Scalp " + name)] = pd.DataFrame({"t_ein": r[:, 1], "t_aus": r[:, 2], "R": R, "stop": sd[: len(R)]})
        print(m, sn, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r73.pkl"); pickle.dump(SPEICHER, open("nacht/r73_tr.pkl", "wb"))
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200); F = lambda v: f"{v:.2f}"
print(f"\n{len(e)} Kombis | Median-PF {e.pf.median():.2f} | Anteil PF > 1: {(e.pf > 1).mean():.1%}")
for col in ("signal", "ziel_ticks", "stop_ticks", "max_min", "filter", "zeit"):
    print(f"\n== Median-PF je {col}"); print(e.groupby(["m", col]).pf.median().unstack(0).to_string(float_format=F))
r = e[(e.pf >= 1.2) & (e.pf_min_jahr >= 1.0)].sort_values("pf", ascending=False)
print(f"\n== robust (PF >= 1,2, jedes Jahr 2022-25 >= 1,0, >= 200 Trades): {len(r)}"); print(r.head(40).to_string(index=False, float_format=F))
