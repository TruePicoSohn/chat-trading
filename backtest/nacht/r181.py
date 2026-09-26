# Runde 181: UNABHAENGIGER PRUEFLAUF. B, C und M neu programmiert direkt aus den 1m-Rohdaten (nur Datenlader und Trend-Score werden geteilt),
# dann Trade fuer Trade mit den bisherigen Ergebnissen (r167: Einstiegsminute, Richtung, Einstiegs- und Ausstiegskurs) verglichen.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, bib
TICK, PV, FEE = 0.25, 2.0, 2.48
d = markt.lade("MNQ").reset_index(drop=True)
tt = bib.trend_minute("MNQ").reindex(d.t + 60).fillna(0).to_numpy()
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
d["dt"] = ny.dt.strftime("%Y-%m-%d"); d["mi"] = ny.dt.hour * 60 + ny.dt.minute; d["tt"] = tt
rth = d[(d.mi >= 570) & (d.mi < 960)]
day = rth.groupby("dt").agg(H=("h", "max"), L=("l", "min")); atr = (day.H - day.L).rolling(14).mean().shift()
def handel(g, i, dr, dist, crv, ende_mi):
    # g: Minuten des Tages (Index 0..), Einstieg Eroeffnung der Minute i
    e = g.o.iat[i] + dr * TICK; sl = e - dr * dist; tp = e + dr * crv * dist if crv else None
    for k in range(i, len(g)):
        if g.mi.iat[k] >= ende_mi: return e, g.o.iat[k] - dr * TICK, k
        if dr == 1 and g.l.iat[k] <= sl: return e, min(g.o.iat[k], sl) - TICK, k
        if dr == -1 and g.h.iat[k] >= sl: return e, max(g.o.iat[k], sl) + TICK, k
        if tp is not None and ((dr == 1 and g.h.iat[k] >= tp + TICK) or (dr == -1 and g.l.iat[k] <= tp - TICK)): return e, tp, k
    return e, g.c.iat[-1] - dr * TICK, len(g) - 1
rows = []
for dt, g in d[(d.dt >= "2021-09-27")].groupby("dt"):
    g = g[(g.mi >= 570) & (g.mi < 1000)].reset_index()
    if len(g) < 300: continue
    for key, a, b, fen, crv in (("B", 570, 585, 60, 3.0), ("C", 600, 630, 120, 2.0)):
        box = g[(g.mi >= a) & (g.mi < b)]
        if len(box) < (b - a) - 1: continue
        bH, bL = box.h.max(), box.l.min()
        for k in range(len(g)):
            if g.mi.iat[k] < b or g.mi.iat[k] >= b + fen: continue
            dr = 1 if g.c.iat[k] > bH else -1 if g.c.iat[k] < bL else 0
            if dr == 0: continue
            if abs(g.tt.iat[k]) >= 3:
                dist = (g.c.iat[k] - bL if dr == 1 else bH - g.c.iat[k]) + 2 * TICK
                if 4 <= dist <= 150 and k + 1 < len(g) and g.mi.iat[k] < 945:
                    e, x, kx = handel(g, k + 1, dr, dist, crv, 970); rows.append((key, dt, int(g["index"].iat[k + 1]), dr, e, x, (x - e) * dr * PV - FEE))
            break                                                                    # nur der erste Ausbruch zaehlt
    # M: letzter Handelstag des Monats + erste 2
rt = pd.Series(sorted(rth.dt.unique())); mon = rt.str[:7]; pos = rt.groupby(mon).cumcount(); rev = rt.groupby(mon).cumcount(ascending=False)
mt = set(rt[(rev == 0) | (pos < 2)])
for dt, g in d[(d.dt >= "2021-09-27") & d.dt.isin(mt)].groupby("dt"):
    g = g[(g.mi >= 570) & (g.mi < 1000)].reset_index(); i = np.flatnonzero(g.mi.to_numpy() == 575)
    if not len(i) or not np.isfinite(atr.get(dt, np.nan)): continue
    e, x, kx = handel(g, i[0], 1, 0.5 * atr[dt], None, 959)
    if g.mi.iat[kx] >= 959 and x == g.o.iat[kx] - TICK: x = g.c.iat[kx - 1] - TICK                         # Ausstieg Schluss 15:58 wie Original (raus zum Schluss vor 15:59)
    rows.append(("M", dt, int(g["index"].iat[i[0]]), 1, e, x, (x - e) * PV - FEE))
N = pd.DataFrame(rows, columns=["strat", "dt", "i", "dr", "e", "x", "usd"])
# Vergleich mit r167 (dieselben Minuten-Indizes? r167 nutzt r147-Kerzen: Zuordnung ueber Zeitstempel)
S, F, b = pd.read_pickle("nacht/r147_MNQ.pkl"); tb = b["t"]
import importlib.util
src = open("nacht/r167.py").read().split("# A: ORB 09:15")[0].replace("@numba.njit(cache=True)", "@numba.njit")
g_ = {}; exec(compile(src, "r167", "exec"), g_); TR = g_["TR"]
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum()
for key in ("B", "C", "M"):
    a = N[N.strat == key].copy(); a["ts"] = d.t.to_numpy()[a.i.to_numpy()]
    o = pd.DataFrame(TR[key], columns=["i", "m", "dr", "e", "x"]); o["ts"] = tb[o.i.astype(int)]; o["usd"] = (o.x - o.e) * o.dr * PV - FEE
    o = o[o.ts >= a.ts.min() - 86400]
    j = a.merge(o, on="ts", how="outer", suffixes=("_neu", "_alt"), indicator=True)
    both = j[j._merge == "both"]; same = (np.abs(both.usd_neu - both.usd_alt) < 0.01).mean()
    print(f"{key}: neu {len(a)} Trades PF {pf(a.usd):.2f} Summe {a.usd.sum():+,.0f} $ | alt {len(o)} Trades PF {pf(o.usd):.2f} Summe {o.usd.sum():+,.0f} $ | "
          f"gleiche Einstiegsminute {len(both)} | davon identisches Ergebnis {same:.0%} | nur neu {int((j._merge == 'left_only').sum())} | nur alt {int((j._merge == 'right_only').sum())}")
    diff = both[np.abs(both.usd_neu - both.usd_alt) >= 0.01]
    if len(diff): print("   Beispiele Abweichung:\n", diff[["dt", "dr_neu", "e_neu", "e_alt", "x_neu", "x_alt", "usd_neu", "usd_alt"]].head(5).to_string(index=False))
    lo_ = j[j._merge != "both"]
    if len(lo_): print("   Beispiele nur in einer Liste:", lo_[["ts", "_merge"]].head(5).assign(zeit=lambda z: pd.to_datetime(z.ts, unit="s", utc=True).dt.tz_convert("America/New_York")).drop(columns="ts").to_dict("records"))
N.to_pickle("nacht/r181.pkl")
