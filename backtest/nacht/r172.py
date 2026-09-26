# Runde 172: Verhalten an wichtigen Kursmarken (MNQ, echte Ticks 2026, 09:45-11:30). Marken: Vortageshoch/-tief, Nachthoch/-tief (18:00-09:30),
# Box 09:30-09:45 Hoch/Tief. Ereignis = erste Beruehrung am Tag (1m-Hoch/Tief erreicht die Marke). Gemessen in der Beruehrungsminute + 2 Min danach:
# Delta-Anteil in Richtung der Marke (Druck gegen die Marke), grosse Orders, Sweeps, und ob der Schluss die Marke durchbrochen hat.
# Ergebnis: Rendite 30 Min danach in Richtung "Durchbruch" (positiv = Marke bricht weiter, negativ = Abpraller). Jan-Mai vs Jun-Sep.
# Preis-Version (nur Kerzen: Schluss der Beruehrungsminute jenseits der Marke oder zurueck) zusaetzlich auf 5 J. MNQ-Kerzen.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
M = pd.read_pickle("nacht/r162_M.pkl")
d = markt.lade("MNQ"); ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
d = d.assign(dt=ny.dt.strftime("%Y-%m-%d"), mi=ny.dt.hour * 60 + ny.dt.minute, sess=(ny + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d"))
rth = d[(d.mi >= 570) & (d.mi < 960)]; pdH = rth.groupby("dt").h.max().shift(); pdL = rth.groupby("dt").l.min().shift()
on = d[(d.mi >= 1080) | (d.mi < 570)].groupby("sess").agg(onH=("h", "max"), onL=("l", "min"))
def marken(dt, g):
    b = g[(g.mi >= 570) & (g.mi < 585)]; out = {}
    if len(b): out["Box-Hoch"] = (b.h.max(), 1); out["Box-Tief"] = (b.l.min(), -1)
    if dt in pdH.index and np.isfinite(pdH[dt]): out["Vortageshoch"] = (pdH[dt], 1); out["Vortagestief"] = (pdL[dt], -1)
    if dt in on.index: out["Nachthoch"] = (on.onH[dt], 1); out["Nachttief"] = (on.onL[dt], -1)
    return out
def ereignisse(src, tick_cols):
    rows = []
    for dt, g in src.groupby("dt"):
        g = g.sort_values("mi").reset_index(drop=True)
        for nm, (lv, sd) in marken(dt, g).items():
            w = g[(g.mi >= 585) & (g.mi < 690)]
            hit = w[(w.h >= lv)] if sd == 1 else w[(w.l <= lv)]
            if not len(hit): continue
            i = hit.index[0]
            if i == 0 or (g.h[i - 1] >= lv if sd == 1 else g.l[i - 1] <= lv): continue       # schon vorher jenseits -> keine frische Beruehrung
            if i + 33 >= len(g): continue
            seg = g.loc[i:i + 2]; brk = (g.c[i] - lv) * sd > 0
            fut = (np.log(g.c[i + 32]) - np.log(g.c[i + 2])) * 1e4 * sd
            r = dict(dt=dt, marke=nm, durch=brk, fut=fut)
            if tick_cols:
                v = seg.v.sum(); r["druck"] = seg.d.sum() * sd / max(v, 1); r["gross"] = seg.big.sum() * sd / max(v, 1); r["sweeps"] = seg.sweep.sum() * sd
            rows.append(r)
    return pd.DataFrame(rows)
MM = M.rename(columns={"tag": "dt"}); E = ereignisse(MM, True); E["lern"] = E.dt < "2026-06-01"
print(f"== Ticks 2026: {len(E)} erste Beruehrungen. Rendite 30 Min danach in Richtung Durchbruch (Bp, Kosten nicht abgezogen, ca. 0,7 Bp):")
for f in ("druck", "gross", "sweeps"):
    for per, pm in (("Jan-Mai", E.lern), ("Jun-Sep", ~E.lern)):
        x = E[pm]; med = E[E.lern][f].median(); hi = x[x[f] > med].fut; lo = x[x[f] <= med].fut
        print(f"  {f:7s} {per}: stark (>{med:.2f}) Ø {hi.mean():+5.1f} (n={len(hi)}) | schwach Ø {lo.mean():+5.1f} (n={len(lo)})")
for per, pm in (("Jan-Mai", E.lern), ("Jun-Sep", ~E.lern)):
    x = E[pm]; print(f"  Schluss jenseits der Marke {per}: Ø {x[x.durch].fut.mean():+.1f} (n={x.durch.sum()}) | zurueck Ø {x[~x.durch].fut.mean():+.1f} (n={(~x.durch).sum()})")
print("\n== je Marke (Ticks 2026, beide Zeitraeume zusammen): Ø Rendite in Durchbruchsrichtung nach Druck stark/schwach")
for nm, x in E.groupby("marke"):
    med = E[E.lern].druck.median(); print(f"  {nm:13s}: stark {x[x.druck > med].fut.mean():+5.1f} (n={int((x.druck > med).sum())}) | schwach {x[x.druck <= med].fut.mean():+5.1f} (n={int((x.druck <= med).sum())})")
print("\n== Preis-Version auf 5 Jahren MNQ-Kerzen (2021-10 bis 2025): Schluss der Beruehrungsminute jenseits vs. zurueck -> 30 Min danach")
P = ereignisse(d[(d.dt >= "2021-10-01") & (d.dt < "2026-01-01") & (d.mi >= 555) & (d.mi < 720)][["dt", "mi", "o", "h", "l", "c"]], False)
for y, x in P.groupby(P.dt.str[:4]):
    print(f"  {y}: jenseits Ø {x[x.durch].fut.mean():+5.1f} (n={x.durch.sum()}) | zurueck Ø {x[~x.durch].fut.mean():+5.1f} (n={(~x.durch).sum()})")
for nm, x in P.groupby("marke"):
    print(f"  {nm:13s}: jenseits Ø {x[x.durch].fut.mean():+5.1f} (n={x.durch.sum()}) | zurueck Ø {x[~x.durch].fut.mean():+5.1f} (n={(~x.durch).sum()})")
E.to_pickle("nacht/r172_E.pkl")
