# Runde 210: "Wiedereroeffnungs-Fade" (Bibliothek r207: ORB-Raster 16:00 15m, GEGEN, Ziel 1R) auf ECHTEN TICKS 2026.
# Box = Hoch/Tief 16:00-16:15 (Nachboerse). Schliesst die erste Minute nach 18:00 ausserhalb der Box -> Gegenrichtung zur Eroeffnung 18:01 (+1 Tick),
# Stop-Abstand = Abstand Signal-Schluss zur anderen Box-Seite (+1 Tick) wie r147, Ziel 1R (1 Tick durch), sonst raus 02:00.
import numpy as np, pandas as pd, os, glob
T = 0.25
def tk(pfad, t0, von, bis):
    if not os.path.exists(pfad): return None
    x = pd.read_parquet(pfad, columns=["price", "t"]); s = (x.t.to_numpy(np.int64) - t0) / 1000.0
    w = (s >= von) & (s < bis); return s[w], x.price.to_numpy(np.float64)[w]
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
out = []
tage = sorted(os.path.basename(f)[:10] for f in glob.glob("daten/ticks_MNQ/trades_asien/2026-*.parquet"))
for D in tage:
    t0 = pd.Timestamp(D, tz="America/New_York").value // 10 ** 6
    a = tk(f"daten/ticks_MNQ/trades_nachmittag/{D}.parquet", t0, 16 * 3600, 16 * 3600 + 900)
    e_ = tk(f"daten/ticks_MNQ/trades_asien/{D}.parquet", t0, 18 * 3600, 24 * 3600)
    if a is None or e_ is None or len(a[0]) < 20 or len(e_[0]) < 20: continue
    bH, bL = a[1].max(), a[1].min()
    nx = pd.Timestamp(D) + pd.offsets.BDay(1); nD = nx.strftime("%Y-%m-%d")
    lo = tk(f"daten/ticks_MNQ/trades_london/{nD}.parquet", t0, 24 * 3600, 26 * 3600)
    s = np.r_[e_[0], lo[0]] if lo is not None else e_[0]; p = np.r_[e_[1], lo[1]] if lo is not None else e_[1]
    vor = s < 18 * 3600 + 60
    if not vor.any(): continue
    cl = p[vor][-1]; sig = 1 if cl > bH else -1 if cl < bL else 0
    if sig == 0: continue
    dist = (cl - bL if sig == 1 else bH - cl) + T; dr = -sig
    i = np.searchsorted(s, 18 * 3600 + 60)
    if i >= len(s): continue
    e = p[i] + dr * T; sl = e - dr * dist; tp = e + dr * dist; x = None
    for k in range(i, len(s)):
        if (dr == 1 and p[k] <= sl) or (dr == -1 and p[k] >= sl): x = p[k] - dr * T; g = "Stop"; break
        if k > i and ((dr == 1 and p[k] >= tp + T) or (dr == -1 and p[k] <= tp - T)): x = tp; g = "Ziel"; break
    if x is None: x = p[-1] - dr * T; g = "02:00"
    out.append(dict(tag=D, box=f"{bL}-{bH}", signal_schluss=cl, richtung="Long" if dr > 0 else "Short", einstieg=e, abstand=round(dist, 2),
                    erster_tick_1801=p[i], ticks_erste_minute=int(vor.sum()), ausstieg=x, grund=g, usd=round((x - e) * dr * 2 - 2.48, 2)))
R = pd.DataFrame(out); R.to_csv("nacht/r210_trades.csv", index=False); pd.set_option("display.width", 250)
v = R.usd.to_numpy()
print(f"Wiedereroeffnungs-Fade 2026 auf echten Ticks: N {len(v)} Treffer {(v > 0).mean():.0%} PF {pf(v):.2f} Summe {v.sum():+,.0f} $ (1 Kontrakt) | Ausstieg: {R.grund.value_counts().to_dict()}")
print(f"Stop-Abstand Median {R.abstand.median():.1f} Pkt | Trades in der ersten Minute (18:00-18:01) Median {R.ticks_erste_minute.median():.0f}")
print(R.head(15).to_string(index=False))
