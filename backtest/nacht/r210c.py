# Runde 210c: Wiedereroeffnungs-Fade EXAKT wie r210 (Ticks) auf 1m-Kerzen 10/2021-09/2026 nachgebaut:
# Box 16:00-16:15 von Tag D, Schluss der Minute 18:00 von Tag D ausserhalb -> Gegenrichtung ab 18:01, Stop = Abstand Schluss->andere Boxseite +1 Tick, Ziel 1R, raus 02:00.
# Nur Mo-Do-Abende und Tage mit Handel am Folgetag (keine Wochen-Eroeffnung am Sonntag). Pruefung: 2026 Kerzen vs. Ticks gleiche Tage.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
T, PV, FEE = 0.25, 2.0, 2.48
d = markt.lade("MNQ").reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy(); d["mi"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy()
t = d.t.to_numpy(); O, H, L, C = (d[c].to_numpy() for c in "ohlc")
first = {}
for i, (a, m) in enumerate(zip(d.dt.to_numpy(), d.mi.to_numpy())):
    if (a, m) not in first: first[(a, m)] = i
rows = []
for D in sorted(set(d.dt)):
    if D < "2021-10-01" or pd.Timestamp(D).dayofweek > 4: continue
    ib = [first.get((D, m)) for m in range(960, 975)]; ib = [x for x in ib if x is not None]
    i18 = first.get((D, 1080))
    if len(ib) < 10 or i18 is None: continue
    bH, bL = H[ib].max(), L[ib].min(); cl = C[i18]
    sig = 1 if cl > bH else -1 if cl < bL else 0
    if sig == 0: continue
    dist = (cl - bL if sig == 1 else bH - cl) + T; dr = -sig; i = i18 + 1
    if i >= len(t) or t[i] - t[i18] > 120: continue
    e = O[i] + dr * T; sl = e - dr * dist; tp = e + dr * dist; ende = t[i18] + 8 * 3600; x = None
    for j in range(i, len(t)):
        if t[j] >= ende: x = O[j] - dr * T; g = "02:00"; break
        if (dr == 1 and L[j] <= sl) or (dr == -1 and H[j] >= sl): x = (min(O[j], sl) if dr == 1 else max(O[j], sl)) - dr * T; g = "Stop"; break
        if j > i and ((dr == 1 and H[j] >= tp + T) or (dr == -1 and L[j] <= tp - T)): x = tp; g = "Ziel"; break
    rows.append(dict(datum=D, richt="Long" if dr > 0 else "Short", abstand=dist, usd=(x - e) * dr * PV - FEE, grund=g))
K = pd.DataFrame(rows); pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
Tk = pd.read_csv("nacht/r210_trades.csv").rename(columns={"tag": "datum"})
M = K[K.datum >= "2026-01-01"].merge(Tk[["datum", "richtung", "usd"]], on="datum", how="outer", suffixes=("_k", "_t"), indicator=True); b_ = M[M._merge == "both"]
print(f"2026: Kerzen {len(K[K.datum >= '2026-01-01'])} Trades | Ticks {len(Tk)} | gemeinsame Tage {len(b_)} | gleiche Richtung {(b_.richt == b_.richtung).mean():.0%} | "
      f"PF gemeinsam Kerzen {pf(b_.usd_k.to_numpy()):.2f} / Ticks {pf(b_.usd_t.to_numpy()):.2f}")
print("Je Jahr (Kerzen, exakte Tick-Regel):")
for y, g in K.groupby(K.datum.str[:4]):
    v = g.usd.to_numpy(); print(f"  {y}: N {len(v):3d} Treffer {(v > 0).mean():.0%} PF {pf(v):.2f} Summe {v.sum():+7,.0f} $")
v = K.usd.to_numpy(); print(f"  gesamt: N {len(v)} PF {pf(v):.2f} Summe {v.sum():+,.0f} $")
