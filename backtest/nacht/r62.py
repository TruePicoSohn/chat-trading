# Runde 62: Trades bis zum Tagesschluss laufen lassen - alle Einstiege (Eroeffnungsspannen, Crabel, Stretch, NEU Open-Drive, IFVG 15m)
# x Filter (Trend, Vortag, NEU 60m-EMA20 / VWAP / Vortagesschluss) x Ausstiege (3R wie bisher, bis Schluss, BE+bis Schluss, 5R+BE, Trailing).
# Robust = PF 2021-24 >= 1,2 UND PF 2025/26 >= 1,2. Trades der robusten Kombis werden gespeichert (fuer Pakete).
import sys, itertools, pickle, numba, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
from trend5 import trend_minute
src = open("nacht/r34.py").read(); exec(src[src.index("@numba.njit"):src.index("EXITS =")].replace("cache=True", ""))
src = open("nacht/r54.py").read(); exec(src[src.index("def signale"):src.index("rows = []")].replace("def signale", "def ifvg_sig"))
T25 = pd.Timestamp("2025-01-01", tz="UTC").timestamp()
RTH = {"MGC": (500, 810), "MCL": (540, 870), "ES": (570, 960), "MNQ": (570, 960)}
EX = {"3R (bisher)": (3, 0, 0, 0, 0, 0), "2R": (2, 0, 0, 0, 0, 0), "bis Schluss": (0, 0, 0, 0, 0, 0), "BE ab 1R, bis Schluss": (0, 1, 0, 0, 0, 0),
      "5R + BE ab 1R": (5, 1, 0, 0, 0, 0), "BE 1R + Kerzen-Trail 15 ab 2R": (0, 1, 2, 0, 15, 0), "BE 1R + Kerzen-Trail 30 ab 2R": (0, 1, 2, 0, 30, 0),
      "Trail 2R Abstand ab 2R": (0, 0, 2, 2, 0, 0), "BE 1R + Trail 1,5R ab 2R": (0, 1, 2, 1.5, 0, 0)}
def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()
rows = []; SPEICHER = {}
for m in ("MGC", "MNQ", "ES", "MCL"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); d["t_close"] = d.t + 60
    t, o, h, l, c = (d[x].to_numpy() for x in ("t", "o", "h", "l", "c")); nm = d.nymin.to_numpy(np.int64); tcl = d.t_close.to_numpy()
    tt = trend_minute(m).reindex(tcl).fillna(0).to_numpy()
    tg = d[d.nymin < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")); r = tg.H - tg.L; ins = (tg.H < tg.H.shift()) & (tg.L > tg.L.shift())
    DF = {"ruhig": (r == r.rolling(7).min()) | ins, "unter Schnitt": (r < r.rolling(10).mean()) | ins, "NR4": (r == r.rolling(4).min()) | ins}
    DF = {k: d.tag.map(v.shift().fillna(False).astype(bool)).fillna(False).to_numpy().astype(bool) for k, v in DF.items()}
    atrd = d.tag.map(r.rolling(14).mean().shift()).to_numpy()
    vor = tg.shift(); vH = d.tag.map(vor.H).to_numpy(); vL = d.tag.map(vor.L).to_numpy()
    cl16 = d[d.nymin == 959].drop_duplicates("tag").set_index("tag").c; vS = d.tag.map(cl16.shift()).to_numpy()
    k6 = d.groupby(d.t // 3600).agg(t=("t", "first"), c=("c", "last")); k6["tz"] = k6.t // 3600 * 3600 + 3600; e20 = ema(k6.c.to_numpy(), 20)
    ix = np.searchsorted(k6.tz.to_numpy(), tcl, side="right") - 1; tr60 = np.sign(k6.c.to_numpy()[ix] - e20[ix])
    pv_ = (d.h + d.l + d.c) / 3 * d.v; vw = (pv_.groupby(d.tag).cumsum() / d.v.groupby(d.tag).cumsum().replace(0, np.nan)).to_numpy()
    minst = 3 * (2 * tick * pv + 1.24) / pv
    S = {}
    for nmx, (s0, n) in {"ORB Asien 18:00 60m": (1080, 60), "ORB Asien 20:00 30m": (1200, 30), "ORB London 03:00 15m": (180, 15), "ORB London 03:00 30m": (180, 30),
                         "ORB COMEX 08:20 15m": (500, 15), "ORB NYSE 09:30 5m": (570, 5), "ORB NYSE 09:30 15m": (570, 15), "ORB US 10:00 15m": (600, 15)}.items():
        a = scalp.orb(d, tick, s0, n, 1, fenster=60); S[nmx] = (np.searchsorted(tcl, a.t.to_numpy()), a.dir.to_numpy().astype(np.int64), a.stop.to_numpy())
    x = d[(d.nymin < 840) & ((d.c > vH) | (d.c < vL))].groupby("tag").head(1); j = x.index.to_numpy(); dr = np.where(c[j] > vH[j], 1, -1)
    S["Crabel Vortagesspanne"] = (j, dr, np.where(dr == 1, c[j] - vL[j], vH[j] - c[j]) + 2 * tick)
    s0, s1 = RTH[m]; rth = d[(d.nymin >= s0) & (d.nymin < s1)]; g = rth.groupby("tag").agg(O=("o", "first"), H=("h", "max"), L=("l", "min"))
    strc = np.minimum(g.H - g.O, g.O - g.L).rolling(10).mean().shift(); O = d.tag.map(g.O).to_numpy(); SS = d.tag.map(strc).to_numpy()
    x = d[(d.nymin >= s0) & (d.nymin < s1 - 60) & ((d.c > O + SS) | (d.c < O - SS))].groupby("tag").head(1); j = x.index.to_numpy(); dr = np.where(c[j] > O[j], 1, -1)
    S["Stretch"] = (j, dr, np.abs(c[j] - O[j]) + 2 * tick)
    for zt in (600, 630, 660):      # NEU Open-Drive: zur Uhrzeit in Tagesrichtung (ab Handelsbeginn), Bewegung >= 0,25 Tages-ATR, Stop an der Eroeffnung
        x = d[(d.nymin == zt - 1)]; x = x.drop_duplicates("tag"); j = x.index.to_numpy(); mv = c[j] - O[j]
        ok = np.abs(mv) >= 0.25 * atrd[j]; j = j[ok]; dr = np.sign(mv[ok]).astype(np.int64)
        S[f"NEU Open-Drive {zt // 60}:{zt % 60:02d}"] = (j, dr, np.abs(c[j] - O[j]) + 2 * tick)
    k15 = d.groupby(d.t // 900).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(drop=True)
    s = np.array(ifvg_sig(*(k15[x].to_numpy() for x in "ohlc"), 3, False)); jk = s[:, 0].astype(int)
    j = np.searchsorted(tcl, k15.t.to_numpy()[jk] + 900) ; ok = j < len(tcl); j = j[ok]; dr = s[ok, 1].astype(np.int64)
    S["IFVG 15m"] = (j, dr, np.abs(k15.c.to_numpy()[jk][ok] - s[ok, 2]) + tick)
    for sn, (j, dr, st) in S.items():
        o_ = np.argsort(j, kind="stable"); j, dr, st = j[o_], dr[o_], st[o_]
        tv = dr * tt[j]
        FI = {"-": np.ones(len(j), bool), "60m-EMA20": tr60[j] == dr, "VWAP": np.sign(c[j] - vw[j]) == dr, "Vortagesschluss": np.sign(c[j] - vS[j]) == dr}
        for (tn, tmin), dn, fn, (en, ex) in itertools.product((("-", -9), ("T>=2", 2), ("T>=3", 3)), ("alle", "ruhig", "unter Schnitt", "NR4"), FI, EX.items()):
            mk = (st >= minst) & (tv >= tmin) & FI[fn]
            if dn != "alle": mk &= DF[dn][j]
            if mk.sum() < 40: continue
            out = sim(t, o, h, l, c, nm, j[mk], dr[mk], st[mk], *ex, tick, pv, 1.24)
            ok = ~np.isnan(out[:, 0]); R = out[ok, 0]; ta = out[ok, 2]
            if len(R) < 40: continue
            A = R[ta < T25]; B = R[ta >= T25]
            key = (m, sn, tn, dn, fn, en)
            rows.append(dict(m=m, strategie=sn, trend=tn, vortag=dn, filter=fn, ausstieg=en, n=len(R), mon=len(R) / 60, wr=(R > 0).mean(), pf=scalp.pf(R), avgR=R.mean(),
                             pf_21_24=scalp.pf(A), pf_25_26=scalp.pf(B), n_25_26=len(B), jahre_plus=sum(R[(ta >= pd.Timestamp(f"{y}-01-01", tz="UTC").timestamp()) & (ta < pd.Timestamp(f"{y + 1}-01-01", tz="UTC").timestamp())].sum() > 0 for y in range(2022, 2027))))
            if scalp.pf(A) >= 1.2 and scalp.pf(B) >= 1.2 and len(B) >= 10:
                SPEICHER[key] = pd.DataFrame({"t_ein": out[ok, 1], "t_aus": ta, "R": R, "stop": st[mk][ok]})
        print(m, sn, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r62.pkl"); pickle.dump(SPEICHER, open("nacht/r62_tr.pkl", "wb"))
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 300); F = lambda v: f"{v:.2f}"
print(f"\n{len(e)} Kombis")
print("\n== Welcher Ausstieg ist im Schnitt am besten? (Median-PF aller Kombis mit >= 60 Trades)")
print(e[e.n >= 60].groupby("ausstieg")[["pf", "pf_21_24", "pf_25_26", "avgR"]].median().sort_values("pf", ascending=False).to_string(float_format=F))
print("\n== Anteil robuster Kombis je Ausstieg (beide Zeitraeume PF >= 1,2)")
print(e[e.n >= 60].assign(rob=(e.pf_21_24 >= 1.2) & (e.pf_25_26 >= 1.2)).groupby("ausstieg").rob.mean().sort_values(ascending=False).to_string(float_format=F))
R_ = e[(e.pf_21_24 >= 1.3) & (e.pf_25_26 >= 1.3) & (e.n >= 60) & (e.jahre_plus >= 4)]
print(f"\n== Robust (PF 2021-24 >= 1,3 UND 2025/26 >= 1,3, >= 60 Trades, >= 4 von 5 Jahren plus): {len(R_)} - bester Ausstieg je Markt+Strategie")
print(R_.sort_values("avgR", ascending=False).groupby(["m", "strategie"]).head(2).head(60).to_string(index=False, float_format=F))
