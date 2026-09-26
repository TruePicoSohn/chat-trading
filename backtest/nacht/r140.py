# Runde 140: 10-Jahres-Pruefung "MNQ ORB Trend Trail" auf 1m-Kerzen 2016-2026 (2016-09/2021 HistData NAS100 "MNQD", ab 09/2021 MNQ-Futures).
# Regeln wie im Pine: Box 09:15-09:30, Signal 3m-Schluss ausserhalb, Trend >= 3, max. 1 Trade/Tag, Einstieg bis 11:30, Stop hinter der Box (max. 120),
# Trailing 20/10, flat 11:59. Jede 1m-Kerze wird als 4 Ticks nachgebildet; Kursweg in der Kerze: (a) TradingView-Regel (Eroeffnung naeher am Hoch ->
# O-H-L-C), (b) immer O-H-L-C, (c) immer O-L-H-C. Stop-Fuellung am Stop-Kurs (bei Luecke zum Eroeffnungskurs) - korrigiert. Kontrolle: Muenzwurf-Richtung. 1 MNQ, 1,24 $ je Seite, Einstieg +1 Tick, Stop -1 Tick.
import sys, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import bib, r130, r140_sim
def tage(m):
    d, S, ctx = bib.signale(m); R, B, r60, tt = bib.filter_minute(m, d, S, ctx)
    ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["tag"] = ny.dt.strftime("%Y-%m-%d"); d["m"] = ny.dt.hour * 60 + ny.dt.minute; d["tt"] = tt
    x = d[(d.m >= 554) & (d.m < 720)]; out = []
    for tag, g in x.groupby("tag"):
        mm = g.m.to_numpy(np.int64); o, h, l, c = (g[k].to_numpy(float) for k in "ohlc")
        out.append((tag, mm, o, h, l, c, g.m.to_numpy(np.int64), g.tt.to_numpy(float)))
    return out
def pfad(mm, o, h, l, c, art):
    n = len(mm); tm = np.repeat(mm * 60000, 4) + np.tile(np.array([0, 15000, 30000, 45000]), n); px = np.empty(4 * n)
    hoch_zuerst = (np.abs(o - h) < np.abs(o - l)) if art == "tv" else np.full(n, art == "OHLC")
    px[0::4] = o; px[3::4] = c; px[1::4] = np.where(hoch_zuerst, h, l); px[2::4] = np.where(hoch_zuerst, l, h); return tm, px
def lauf(TG, art, trs=20.0, tro=10.0, crv=0.0, mx=1, tmin=3, zufall=False):
    rows = []; rng = np.random.default_rng(7)
    for tag, mm, o, h, l, c, trm, trv in TG:
        tm, px = pfad(mm, o, h, l, c, art)
        tv = trv if not zufall else trv * (1 if rng.random() < 0.5 else -1)     # Muenzwurf: Trendrichtung des Tages zufaellig drehen
        for r in r140_sim.tag_sim_bar(tm, px, trm, tv, 555 * 60000, 570 * 60000, 690 * 60000, 719 * 60000, 3 * 60000, mx, tmin, crv, trs, tro, 120.0):
            rows.append((tag, (r[4] - r[3]) * r[2] * 2.0 - 2.48))
    return pd.DataFrame(rows, columns=["tag", "usd"])
if __name__ == "__main__":
    TG = tage("MNQD") + [t for t in tage("MNQ") if t[0] >= "2021-09-24"]; print("Tage", len(TG), TG[0][0], "-", TG[-1][0], flush=True)
    pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.inf
    for nm, kw in (("Trail 20/10 (Pine-Standard)", {}), ("Trail 10/5", dict(trs=10.0, tro=5.0)), ("Trail 40/20", dict(trs=40.0, tro=20.0)),
                   ("ohne Trail, bis 11:59", dict(trs=0.0, tro=0.0)), ("Ziel 3R", dict(trs=0.0, tro=0.0, crv=3.0)), ("Trail 20/10, max 3/Tag", dict(mx=3)),
                   ("Trail 20/10, OHNE Trendfilter", dict(tmin=0))):
        for art in ("tv", "OHLC", "OLHC"):
            T = lauf(TG, art, **kw); u = T.usd; j = T.tag.str[:4]; eq = T.groupby("tag").usd.sum().cumsum()
            Z = lauf(TG, art, zufall=True, **kw) if art == "tv" and kw.get("tmin", 3) else None
            print(f"{nm:30s} Kursweg {art:4s}: {len(u)} Tr Treffer {(u > 0).mean():.0%} PF {pf(u):.2f} Netto 1 MNQ {u.sum():+,.0f} $ maxDD {(eq - eq.cummax()).min():,.0f} $"
                  f" | 2016-21 PF {pf(u[j < '2021']):.2f} | 2021-26 PF {pf(u[j >= '2021']):.2f}" + (f" | Muenzwurf PF {pf(Z.usd):.2f}" if Z is not None else ""), flush=True)
            if art == "tv": print("      Jahre:", " ".join(f"{y}:{pf(u[j == y]):.2f}({(j == y).sum()})" for y in sorted(set(j))), flush=True)
