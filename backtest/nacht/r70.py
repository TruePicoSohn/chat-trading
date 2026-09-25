# Runde 70: Scalping auf 1m mit den neuen Erkenntnissen. Einstiege aus r34 (Eroeffnungsspannen, Donchian, VWAP-Ruecksetzer, Innenkerze 5m)
# + NEU IFVG 1m, EMA20-Ruecksetzer, Stop-Run-Fade. Filter NEU: 60m-EMA20, Vortagesschluss-Richtung, VWAP-Seite, ICT-Tagestyp (keine London-Expansion /
# Search & Destroy), Killzones (London 02-05, NY 08:30-11). Kleine Ziele / Zeitlimits. Ganzer Zeitraum, robust = PF >= 1,25 und jedes Jahr 2022-25 PF >= 1,0.
import sys, itertools, pickle, numba, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
src = open("nacht/r34.py").read(); exec(src[:src.index('if __name__')].replace("cache=True", ""))
src = open("nacht/r54.py").read(); exec(src[src.index("def signale"):src.index("rows = []")].replace("def signale", "def ifvg_sig"))
TAGE = pickle.load(open("nacht/r68_tr.pkl", "rb"))["TAGE"]
EX = {"0,5R": (0.5, 0, 0, 0, 0, 0), "1R": (1, 0, 0, 0, 0, 0), "1,5R": (1.5, 0, 0, 0, 0, 0), "2R": (2, 0, 0, 0, 0, 0), "1R + BE ab 0,5R": (1, 0.5, 0, 0, 0, 0),
      "1R max 15 min": (1, 0, 0, 0, 0, 15), "1,5R max 30 min": (1.5, 0, 0, 0, 0, 30), "2R max 60 min": (2, 0, 0, 0, 0, 60)}
def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()
rows = []; SPEICHER = {}
for m in ("MGC", "MNQ", "ES", "MCL"):
    S, arr, tt, ru, minst, tick, pv = signale(m)
    d = markt.lade(m).reset_index(drop=True); t, o, h, l, c = (d[x].to_numpy() for x in ("t", "o", "h", "l", "c")); nm = d.nymin.to_numpy(); tcl = t + 60
    # neue Signale
    s = np.array(ifvg_sig(o, h, l, c, 3, False)); S["IFVG 1m"] = (s[:, 0].astype(int), s[:, 1].astype(int), np.abs(c[s[:, 0].astype(int)] - s[:, 2]) + tick)
    e20 = ema(c, 20); e50 = ema(c, 50); pv_ = (d.h + d.l + d.c) / 3 * d.v; vw = (pv_.groupby(d.tag).cumsum() / d.v.groupby(d.tag).cumsum().replace(0, np.nan)).to_numpy()
    zeit = (nm >= 180) & (nm < 900); l5 = pd.Series(l).rolling(5).min().to_numpy(); h5 = pd.Series(h).rolling(5).max().to_numpy()
    lo = zeit & (e20 > e50) & (l <= e20) & (c > e20) & (c > o); sh = zeit & (e20 < e50) & (h >= e20) & (c < e20) & (c < o)
    j = np.flatnonzero(lo | sh); dr = np.where(lo[j], 1, -1); S["EMA20-Ruecksetzer"] = (j, dr, np.where(dr == 1, c[j] - l5[j], h5[j] - c[j]) + 2 * tick)
    for L_ in (30, 60):
        hh = pd.Series(h).rolling(L_).max().shift(1).to_numpy(); ll = pd.Series(l).rolling(L_).min().shift(1).to_numpy()
        sS = zeit & (h >= hh + tick) & (c < hh); sL = zeit & (l <= ll - tick) & (c > ll)
        j = np.flatnonzero(sS | sL); dr = np.where(sL[j], 1, -1); S[f"Stop-Run-Fade {L_}"] = (j, dr, np.where(dr == 1, c[j] - l[j], h[j] - c[j]) + 2 * tick)
    # Filter-Arrays
    k6 = d.groupby(d.t // 3600).agg(t=("t", "first"), c=("c", "last")); k6["tz"] = k6.t // 3600 * 3600 + 3600; e6 = ema(k6.c.to_numpy(), 20)
    ix = np.searchsorted(k6.tz.to_numpy(), tcl, side="right") - 1; tr60 = np.sign(k6.c.to_numpy()[ix] - e6[ix])
    cl16 = d[d.nymin == 959].drop_duplicates("tag").set_index("tag").c; vS = d.tag.map(cl16.shift()).to_numpy()
    kl = d.tag.map(TAGE[(m, 300)]).fillna("sonst").to_numpy(); ictok = ~(np.isin(kl, ["London-Expansion", "Search & Destroy"]) & (nm >= 480) & (nm < 970))
    FI = {"-": None, "60m-EMA20": "tr60", "Vortagesschluss": "vs", "VWAP-Seite": "vw", "ICT-Filter": "ict"}
    ZF = {"alle Zeiten": (0, 1440), "London 02-05": (120, 300), "NY 08:30-11:00": (510, 660)}
    for sn, (j, dr, st) in S.items():
        j = np.asarray(j, np.int64); dr = np.asarray(dr, np.int64); st = np.asarray(st, float)
        o_ = np.argsort(j, kind="stable"); j, dr, st = j[o_], dr[o_], st[o_]
        base = np.isfinite(st) & (st >= minst) & (j < len(c) - 1)
        FA = {"-": np.ones(len(j), bool), "60m-EMA20": tr60[j] == dr, "Vortagesschluss": np.sign(c[j] - vS[j]) == dr, "VWAP-Seite": np.sign(c[j] - vw[j]) == dr, "ICT-Filter": ictok[j]}
        for (tn, tmin), (dn), fn, (zn, (z0, z1)) in itertools.product((("-", -9), ("T>=2", 2), ("T>=3", 3)), ("alle", "ruhig"), FA, ZF.items()):
            mk = base & (dr * tt[j] >= tmin) & FA[fn] & (nm[j] >= z0) & (nm[j] < z1)
            if dn == "ruhig": mk &= ru[j]
            if mk.sum() < 100: continue
            for en, ex in EX.items():
                r = sim(*arr, j[mk], dr[mk], st[mk], float(ex[0]), float(ex[1]), float(ex[2]), float(ex[3]), ex[4], ex[5], tick, pv, 1.24)
                r = r[~np.isnan(r[:, 0])]
                if len(r) < 100: continue
                R = r[:, 0]; y = pd.to_datetime(r[:, 2], unit="s").year.to_numpy(); jp = [scalp.pf(R[y == a]) for a in (2022, 2023, 2024, 2025)]
                row = dict(m=m, signal=sn, trend=tn, vortag=dn, filter=fn, zeit=zn, ausstieg=en, n=len(R), mon=len(R) / 60, wr=(R > 0).mean(), pf=scalp.pf(R),
                           avgR=R.mean(), pf_min_jahr=np.nanmin(jp))
                rows.append(row)
                if row["pf"] >= 1.25 and row["pf_min_jahr"] >= 1.0:
                    SPEICHER[(m, f"Scalp {sn} | {tn} | {dn} | {fn} | {zn} | {en}")] = pd.DataFrame({"t_ein": r[:, 1], "t_aus": r[:, 2], "R": R, "stop": pd.Series(st[mk], index=t[j[mk] + 1]).groupby(level=0).first().reindex(r[:, 1]).to_numpy()})
        print(m, sn, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r70.pkl"); pickle.dump(SPEICHER, open("nacht/r70_tr.pkl", "wb"))
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 300); F = lambda v: f"{v:.2f}"
print(f"\n{len(e)} Kombis | Median-PF gesamt {e.pf.median():.2f}")
print("\n== Median-PF je Signal"); print(e.groupby("signal").pf.median().sort_values(ascending=False).to_string(float_format=F))
print("\n== Median-PF je Filter"); print(e.groupby("filter").pf.median().sort_values(ascending=False).to_string(float_format=F))
print("\n== Median-PF je Zeitfenster"); print(e.groupby("zeit").pf.median().sort_values(ascending=False).to_string(float_format=F))
print("\n== Median-PF je Ausstieg"); print(e.groupby("ausstieg").pf.median().sort_values(ascending=False).to_string(float_format=F))
r = e[(e.pf >= 1.25) & (e.pf_min_jahr >= 1.0)].sort_values("avgR", ascending=False)
print(f"\n== robust (PF >= 1,25, jedes Jahr 2022-25 PF >= 1,0, >= 100 Trades): {len(r)}")
print(r.sort_values("n", ascending=False).groupby(["m", "signal"]).head(3).head(50).to_string(index=False, float_format=F))
