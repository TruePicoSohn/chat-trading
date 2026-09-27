# Runde 283: "ICT 10AM First FVG Daily Strategy" - exakter Nachbau + ehrlicher Test. 1 Setup je NY-Kalendertag.
# 10:00-Kerze markiert (sonst kein Setup). Erste 3-Kerzen-FVG, deren mittlere Kerze >= 10:00 und < 16:00. Short-FVG: high < low[2] -> Limit-Sell an high (untere FVG-Kante),
# Stop high[1], Ziel = Sitzungstief seit 10:00 (bis vor der Fuellkerze). Long gespiegelt. Order erst, wenn Geometrie passt (Stop/Ziel auf richtiger Seite). 16:00 Abbruch/Schluss.
# Fuellung A "wie TradingView": Beruehrung reicht, Kosten 0 (Original-Einstellung). B "ehrlich": Limit nur bei Durchhandeln (1 Tick), Ziel ebenso, 2,48 $ je Runde + 1 Tick bei Stop/Schluss.
# Konservativ in der Fuellkerze: Stop zaehlt, Ziel erst ab naechster Kerze. Kontrolle "gegen": gleiche Fuellung, Richtung umgedreht, Stop/Ziel getauscht.
# Varianten: Startstunde 9/10/11/13, Zeitebene 1m (Original) und 5m. MNQ + MGC, 1 Mikro. Lernen 21-23 | Pruefen 24-25 | Test 2026.
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
PV = {"MNQ": (2.0, 0.25), "MGC": (10.0, 0.1)}
def tage(b):
    ny = b.ts.dt.tz_convert("America/New_York"); b = b.assign(nm=(ny.dt.hour * 60 + ny.dt.minute).to_numpy(), dt=ny.dt.strftime("%Y-%m-%d").to_numpy(), wd=ny.dt.dayofweek.to_numpy())
    return [g for _, g in b[(b.wd < 5)].groupby("dt", sort=True)]
def lauf(G, start, pv, tick, ehrlich, flip, tf):
    res = []
    for g in G:
        nm = g.nm.to_numpy(); O, H, L, C = (g[x].to_numpy() for x in "ohlc"); n = len(g)
        s = np.flatnonzero(nm == start * 60)
        if not len(s): continue
        s = s[0]; hi = H[s]; lo = L[s]; f = -1; ende = 16 * 60
        if g.wd.iloc[0] == 4: ende = min(ende, 15 * 60 + 45)
        for i in range(s, n):
            if nm[i] >= ende: break
            if i > s: hi = max(hi, H[i]); lo = min(lo, L[i])
            if i >= 2 and start * 60 <= nm[i - 1] < ende:
                if H[i] < L[i - 2]: f = i; d = -1; ent = H[i]; st = H[i - 1]; break
                if L[i] > H[i - 2]: f = i; d = 1; ent = L[i]; st = L[i - 1]; break
        if f < 0: continue
        aktiv = -1; tp = np.nan; fill = -1
        for j in range(f, n):
            if nm[j] >= ende: break
            if j > f and aktiv >= 0 and j > aktiv:
                t = ent - d * tick if ehrlich else ent
                if (d == -1 and H[j] >= (ent + tick if ehrlich else ent)) or (d == 1 and L[j] <= (ent - tick if ehrlich else ent)):
                    fill = j; break
            if j > f: hi = max(hi, H[j]); lo = min(lo, L[j])
            ziel = lo if d == -1 else hi
            if (d == -1 and st > ent and ziel < ent) or (d == 1 and st < ent and ziel > ent):
                tp = ziel
                if aktiv < 0: aktiv = j
        if fill < 0: continue
        dd = d * flip; sp, zp = (st, tp) if flip == 1 else (tp, st)
        aus = np.nan; k = fill
        while True:
            if (dd == 1 and L[k] <= sp) or (dd == -1 and H[k] >= sp): aus = sp - dd * tick * ehrlich if k == fill else (min(O[k], sp) if dd == 1 else max(O[k], sp)) - dd * tick * ehrlich; break
            if k > fill and ((dd == 1 and H[k] >= zp + tick * ehrlich) or (dd == -1 and L[k] <= zp - tick * ehrlich)): aus = zp; break
            if k + 1 >= n or nm[k + 1] >= ende: aus = C[k] - dd * tick * ehrlich; break
            k += 1
        r = dd * (aus - ent) * pv - 2.48 * ehrlich
        res.append((g.dt.iloc[0], r, abs(tp - ent) / max(abs(st - ent), tick)))
    return pd.DataFrame(res, columns=["dt", "usd", "rr"])
rows = []
for m, (pv, tick) in PV.items():
    d = markt.lade(m).reset_index(drop=True); d["ts"] = pd.to_datetime(d.t, unit="s", utc=True)
    for tf in ("1min", "5min"):
        b = d if tf == "1min" else d.set_index("ts").resample(tf, label="left", closed="left").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).dropna().reset_index()
        G = tage(b[["ts", "o", "h", "l", "c"]])
        for start, (fn, ehr), (mod, fl) in itertools.product((9, 10, 11, 13), (("wie TV (0 Kosten, Beruehrung)", 0), ("ehrlich (Kosten, Durchhandeln)", 1)), (("mit", 1), ("gegen", -1))):
            X = lauf(G, start, pv, tick, ehr, fl, tf)
            if not len(X): continue
            z = dict(Markt=m, TF=tf, Start=start, Fuellung=fn, Modus=mod, Trades=len(X), Treffer=round((X.usd > 0).mean(), 2), RR_Median=round(X.rr.median(), 2))
            for lab, msk in (("L", X.dt < "2024"), ("P", (X.dt >= "2024") & (X.dt < "2026")), ("T", X.dt >= "2026")):
                v = X.usd[msk]; z[f"PF_{lab}"] = round(v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9), 2); z[f"${lab}"] = round(v.sum())
            rows.append(z)
        print(m, tf, "fertig", flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r283_ict_10am_fvg.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 300)
print(R.to_string(index=False))
