# Runde 173: "Erste Beruehrung einer Marke" als Handelsregel (aus r172), Regeln vorher festgelegt:
#  F = Fehlausbruch-Fade: Beruehrungsminute schliesst JENSEITS der Marke -> nach 2 Min GEGEN den Ausbruch, 30 Min halten.
#  R = Abpraller-Folge: Beruehrungsminute schliesst ZURUECK -> nach 2 Min IN Ausbruchsrichtung, 30 Min halten.
# Marken: Box 09:30-09:45, Nacht-Hoch/Tief, Vortages-Hoch/Tief; 09:45-11:30. MNQ und ES, 2021-10 bis 2026-09, Kosten Gebuehr + 2 Ticks. Keine Parameter-Suche.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
for m, tick, pv in (("MNQ", 0.25, 2.0), ("ES", 0.25, 5.0)):
    d = markt.lade(m); ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    d = d.assign(dt=ny.dt.strftime("%Y-%m-%d"), mi=ny.dt.hour * 60 + ny.dt.minute, sess=(ny + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d"))
    rth = d[(d.mi >= 570) & (d.mi < 960)]; pdH = rth.groupby("dt").h.max().shift(); pdL = rth.groupby("dt").l.min().shift()
    on = d[(d.mi >= 1080) | (d.mi < 570)].groupby("sess").agg(onH=("h", "max"), onL=("l", "min"))
    rows = []
    for dt, g in d[(d.dt >= "2021-10-01") & (d.mi >= 555) & (d.mi < 720)].groupby("dt"):
        g = g.sort_values("mi").reset_index(drop=True); b = g[(g.mi >= 570) & (g.mi < 585)]
        if not len(b): continue
        mk = {"Box-Hoch": (b.h.max(), 1), "Box-Tief": (b.l.min(), -1)}
        if np.isfinite(pdH.get(dt, np.nan)): mk.update({"Vortageshoch": (pdH[dt], 1), "Vortagestief": (pdL[dt], -1)})
        if dt in on.index: mk.update({"Nachthoch": (on.onH[dt], 1), "Nachttief": (on.onL[dt], -1)})
        for nm, (lv, sd) in mk.items():
            w = g[(g.mi >= 585) & (g.mi < 690)]; hit = w[w.h >= lv] if sd == 1 else w[w.l <= lv]
            if not len(hit): continue
            i = hit.index[0]
            if (g.h[i - 1] >= lv if sd == 1 else g.l[i - 1] <= lv) or i + 33 >= len(g): continue
            jen = (g.c[i] - lv) * sd > 0; dr = -sd if jen else sd
            e = g.o[i + 3] + dr * tick; x = g.c[i + 32] - dr * tick
            rows.append((dt, nm, "F" if jen else "R", (x - e) * dr * pv - 2.48))
    T = pd.DataFrame(rows, columns=["dt", "marke", "typ", "usd"]); y = T.dt.str[:4]
    for typ in ("F", "R"):
        x = T[T.typ == typ]; yy = x.dt.str[:4]
        print(f"{m} {'Fehlausbruch-Fade' if typ == 'F' else 'Abpraller-Folge  '}: {len(x)} Tr PF {pf(x.usd):.2f} Ø {x.usd.mean():+.1f} $ | " + " ".join(f"{a}:{pf(x[yy == a].usd):.2f}" for a in sorted(yy.unique())))
    x = T; yy = x.dt.str[:4]; print(f"{m} beide zusammen     : {len(x)} Tr PF {pf(x.usd):.2f} Ø {x.usd.mean():+.1f} $ | " + " ".join(f"{a}:{pf(x[yy == a].usd):.2f}" for a in sorted(yy.unique())))
    print("   je Marke:", " | ".join(f"{a}: PF {pf(g_.usd):.2f} ({len(g_)})" for a, g_ in T.groupby("marke")))
