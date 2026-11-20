# Runde 522: Gegenprobe der P-Idee ("Box vor der Eroeffnung, erster 5-min-Schluss ausserhalb, bis Handelsschluss halten") auf GOLD, 14 Jahre Ticks
# (HistData 2013-2026 inkl. 2016-20, 1-s-Ausfuehrung, Kosten 0,35 $). Boxen: 08:05-08:20 (vor COMEX-Eroeffnung), 09:15-09:30 (vor US-Aktien), 02:45-03:00 (London).
# Stop 0,10/0,15/0,25 Tages-ATR, kein Ziel, flat 16:50 NY; Einstieg bis 12:00 bzw. 15:55. In R gemessen. Kontrolle Zufallsrichtung.
import sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from ict_bausteine import kerzen
from r481_ict_grid import ausfuehren, flat_zeit
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
rng = np.random.default_rng(522); zeilen = []
QU = [f"XAUH{j}" for j in (13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26)]
for asset in QU:
    jahr = 2000 + int(asset[-2:]); s0, c1, hi, lo, *_ = raster(asset); k = kerzen(asset, 1)
    T = k.index.to_numpy(np.int64); H, L, C = (k[x].to_numpy(np.float64) for x in "hlc")
    ny = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York"); NM = (ny.hour * 60 + ny.minute).to_numpy()
    DT = (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").to_numpy()
    tg = pd.DataFrame({"d": DT, "h": H, "l": L}).groupby("d").agg(H=("h", "max"), L=("l", "min")); atr = (tg.H - tg.L).rolling(14).mean().shift(1)
    fuenf = ((T + 60) // 60) % 5 == 0; grp = pd.DataFrame({"i": np.arange(len(T)), "d": DT, "nm": NM}).groupby("d")
    for (b0, b1), ende, sm in itertools.product(((485, 500), (555, 570), (165, 180)), (720, 955), (0.10, 0.15, 0.25)):
        S = []
        for d_, g in grp:
            ii = g.i.to_numpy(); nm = g.nm.to_numpy(); w = ii[(nm >= b0) & (nm < b1)]
            if len(w) < 8 or d_ not in atr.index or not np.isfinite(atr[d_]): continue
            bh, bl = H[w].max(), L[w].min(); kand = ii[fuenf[ii] & (nm + 1 >= b1 + 5) & (nm + 1 <= ende)]
            for j in kand:
                dd = 1 if C[j] > bh else (-1 if C[j] < bl else 0)
                if dd: S.append((T[j] + 60, dd, C[j], C[j] - dd * sm * atr[d_])); break
        if len(S) < 20: continue
        S = np.array(S); sec = S[:, 0].astype(np.int64); fl = flat_zeit(sec); d = S[:, 1].astype(np.int64)
        R, _ = ausfuehren(s0, c1, hi, lo, sec, d, np.zeros(len(S), np.int64), S[:, 2], S[:, 3], np.full(len(S), 99.0), sec, fl, 0.35)
        dz = rng.choice([-1, 1], len(S)).astype(np.int64); Rz, _ = ausfuehren(s0, c1, hi, lo, sec, dz, np.zeros(len(S), np.int64), S[:, 2], S[:, 2] - dz * np.abs(S[:, 2] - S[:, 3]), np.full(len(S), 99.0), sec, fl, 0.35)
        r, rz = R[np.isfinite(R)], Rz[np.isfinite(Rz)]
        zeilen.append(dict(jahr=jahr, box=f"{b0}-{b1}", ende=ende, stop=sm, n=len(r), R=r.sum(), pf=pf(r), Rz=rz.sum()))
    print(asset, "fertig", flush=True); del c1, hi, lo
Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r522_box_gold.csv", index=False)
for b, g in Z.groupby("box"):
    P = g.pivot_table(index=["ende", "stop"], columns="jahr", values="pf"); S = g.pivot_table(index=["ende", "stop"], columns="jahr", values="R"); Sz = g.pivot_table(index=["ende", "stop"], columns="jahr", values="Rz")
    print(f"\nBox {b}: {len(P)} Varianten | Median-PF je Jahr: " + " ".join(f"{j}:{P[j].median():.2f}" for j in P.columns))
    print(f"   Jahre plus je Variante Median {(P > 1).sum(axis=1).median():.0f}/{P.shape[1]} | Gewinn 14 J.: {(S.sum(axis=1) > 0).mean():.0%} (Zufall {(Sz.sum(axis=1) > 0).mean():.0%}) | Median {S.sum(axis=1).median():+.1f} R (Zufall {Sz.sum(axis=1).median():+.1f} R)")
