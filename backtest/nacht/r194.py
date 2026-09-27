# Runde 194: ChatGPT ORB Pro auf GOLD (MGC, 1m-Kerzen 2021-10..2026-09). Regel wie r193 (erster 5m-Schluss ausserhalb der Box, Stop fest, kein Ziel, flat 16:00, 1 Trade/Tag).
# Boxen: 09:15-09:30 (wie MNQ), 08:20-08:35 (COMEX-Eroeffnung), 09:30-09:45. Stop in $ je Unze: 2/3/4/5/6/8 (MNQ 30 Pkt ~ 10 % der Tagesspanne; Gold-Tagesspanne ~30-60 $).
# Kosten: 2,48 $ + 1 Tick (0,10 = 1 $) je Seite, 10 $/Pkt. Zum Vergleich dieselbe Pruefung fuer MNQ (Stop 30) und ES.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
def daten(m):
    d = markt.lade(m); d = d[d.t >= pd.Timestamp("2021-09-27").timestamp()].reset_index(drop=True)
    ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["dt"] = ny.dt.strftime("%Y-%m-%d"); d["mi"] = ny.dt.hour * 60 + ny.dt.minute; return d
def regel(d, box, stop, tick, pv):
    a, b = box; out = []
    for dt, g in d.groupby("dt"):
        g = g.reset_index(drop=True); bx = g[(g.mi >= a) & (g.mi < b)]
        if len(bx) < (b - a) - 2: continue
        H, L = bx.h.max(), bx.l.min(); cand = g[(g.mi >= b + 4) & (g.mi < 959) & (((g.mi - (b + 4)) % 5) == 0)]
        for k, r in cand.iterrows():
            dr = 1 if r.c > H else -1 if r.c < L else 0
            if dr == 0: continue
            if k + 1 >= len(g) or g.mi[k + 1] >= 960: break
            e = g.o[k + 1] + dr * tick; sl = e - dr * stop; x = None
            for m in range(k + 1, len(g)):
                if g.mi[m] >= 960: x = g.o[m] - dr * tick; break
                if dr == 1 and g.l[m] <= sl: x = min(g.o[m], sl) - tick; break
                if dr == -1 and g.h[m] >= sl: x = max(g.o[m], sl) + tick; break
            if x is None: x = g.c.iloc[-1] - dr * tick
            out.append((dt, (x - e) * dr * pv - 2.48)); break
    return pd.DataFrame(out, columns=["dt", "usd"])
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
def zeile(T, name):
    y = T.dt.str[:4]; eq = T.usd.cumsum(); mo = T.groupby(T.dt.str[:7]).usd.sum()
    return f"{name:34s}: {len(T)} Tr, Treffer {(T.usd > 0).mean():.0%}, PF {pf(T.usd.to_numpy()):.2f}, Summe {T.usd.sum():+,.0f} $, maxDD {(eq - eq.cummax()).min():,.0f} $, Monate+ {(mo > 0).mean():.0%} | " + " ".join(f"{a}:{pf(T[y == a].usd.to_numpy()):.2f}" for a in sorted(y.unique()))
G = daten("MGC"); print("== GOLD (MGC), je 1 Kontrakt:")
for box, bn in (((555, 570), "Box 09:15"), ((500, 515), "Box 08:20 (COMEX)"), ((570, 585), "Box 09:30")):
    for stop in (2, 3, 4, 5, 6, 8): print(zeile(regel(G, box, stop, 0.1, 10.0), f"{bn}, Stop {stop} $"), flush=True)
print("\n== Vergleich MNQ / ES mit Box 09:15:")
print(zeile(regel(daten("MNQ"), (555, 570), 30, 0.25, 2.0), "MNQ Box 09:15, Stop 30 Pkt"))
print(zeile(regel(daten("ES"), (555, 570), 7.5, 0.25, 5.0), "ES (MES) Box 09:15, Stop 7,5 Pkt"))
