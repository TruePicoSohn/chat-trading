# Runde 193: UNABHAENGIGE Nachrechnung der neuen Regel (ohne r192-Code): Box 09:15-09:30, erster 5-Min-Schluss ausserhalb der Box (09:30-15:59),
# Einstieg Eroeffnung der naechsten Minute +1 Tick, Stop fest 20/30 Pkt (-1 Tick, Luecke -> Eroeffnung), kein Ziel, raus 16:00 (Eroeffnung -1 Tick), 1 Trade/Tag.
# 1m-Kerzen MNQ 2021-10..2025 und Vergleich Trade fuer Trade mit r192.lauf.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, r192
d = markt.lade("MNQ"); d = d[(d.t >= pd.Timestamp("2021-09-27").timestamp()) & (d.t < pd.Timestamp("2026-01-01").timestamp())].reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["dt"] = ny.dt.strftime("%Y-%m-%d"); d["mi"] = ny.dt.hour * 60 + ny.dt.minute
def neu(stop):
    out = []
    for dt, g in d.groupby("dt"):
        g = g.reset_index(drop=True); box = g[(g.mi >= 555) & (g.mi < 570)]
        if len(box) < 13: continue
        H, L = box.h.max(), box.l.min()
        cand = g[(g.mi >= 574) & (g.mi < 959) & (((g.mi - 574) % 5) == 0)]          # 1m-Kerzen, die eine 5m-Kerze abschliessen (09:34, 09:39, ...)
        for k, r in cand.iterrows():
            dr = 1 if r.c > H else -1 if r.c < L else 0
            if dr == 0: continue
            if k + 1 >= len(g) or g.mi[k + 1] >= 960: break
            e = g.o[k + 1] + dr * 0.25; sl = e - dr * stop; x = None
            for m in range(k + 1, len(g)):
                if g.mi[m] >= 960: x = g.o[m] - dr * 0.25; break
                if dr == 1 and g.l[m] <= sl: x = min(g.o[m], sl) - 0.25; break
                if dr == -1 and g.h[m] >= sl: x = max(g.o[m], sl) + 0.25; break
            if x is None: x = g.c.iloc[-1] - dr * 0.25
            out.append((dt, (x - e) * dr * 2.0 - 2.48)); break
    return pd.DataFrame(out, columns=["dt", "usd"])
ex = (d.t.to_numpy(np.int64), d.o.to_numpy(float), d.h.to_numpy(float), d.l.to_numpy(float), d.c.to_numpy(float)); M = r192.minuten(*ex); M["tt"] = 0.0
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum()
for stop in (20, 30):
    A = neu(stop)
    src = open("nacht/r192.py").read().split("def lauf")[1].split("if __name__")[0].replace('sl_abst = 20.0 if stopart == "20 Pkt"', f'sl_abst = {float(stop)} if stopart == "20 Pkt"')
    g = dict(r192.__dict__); exec("def lauf" + src, g); B = g["lauf"](ex, M, ((555, 570), 5, 1, "20 Pkt", "keins", (0, 0), False))
    j = A.merge(B, on="dt", how="outer", suffixes=("_neu", "_alt"), indicator=True); both = j[j._merge == "both"]
    print(f"Stop {stop}: neu {len(A)} Trades PF {pf(A.usd.to_numpy()):.2f} Summe {A.usd.sum():+,.0f} $ | alt {len(B)} Trades PF {pf(B.usd.to_numpy()):.2f} Summe {B.usd.sum():+,.0f} $ | "
          f"gleicher Tag {len(both)}, identisches Ergebnis {(np.abs(both.usd_neu - both.usd_alt) < 0.01).mean():.0%}, nur neu {(j._merge == 'left_only').sum()}, nur alt {(j._merge == 'right_only').sum()}")
    diff = both[np.abs(both.usd_neu - both.usd_alt) >= 0.01]
    if len(diff): print(diff.head(5).to_string(index=False))
