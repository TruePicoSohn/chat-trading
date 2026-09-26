# Runde 159: Kapitulations-Kauf (feste Regel aus r158: 60-Min-Absturz <= -Z Sigma, 60 Min halten) UNVERAENDERT auf ETH und SOL (Binance 1m),
# die bei der Entwicklung nie angesehen wurden. Dazu Notfall-Stop k x 60-Min-Sigma (k = 0/aus, 3, 4, 6) auf BTC, ETH, SOL und CME MBT.
import sys, glob, zipfile; sys.path.insert(0, "nacht"); sys.path.insert(0, ".")
import numpy as np, pandas as pd, r158
def lade(sym):
    D = []
    for f in sorted(glob.glob(f"daten/binance_1m_{sym}/*.zip") or glob.glob("daten/binance_1m/*.zip")):
        with zipfile.ZipFile(f) as z: x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 5])
        x.columns = ["t", "o", "h", "l", "c", "v"]; x = x[pd.to_numeric(x.t, errors="coerce").notna()].astype(float)
        x["t"] = np.where(x.t > 1e14, x.t // 1000, x.t) // 60000; D.append(x)
    d = pd.concat(D).drop_duplicates("t").set_index("t").sort_index(); d.index = d.index.astype(np.int64)
    d = d.reindex(np.arange(d.index.min(), d.index.max() + 1)); d["c"] = d.c.ffill()
    for k in "ohl": d[k] = d[k].fillna(d.c)
    return d.fillna({"v": 0})
M = r158.mbt()
for Z in (3.5, 4.0):
    print(f"\n######## Z {Z}, 60 Min halten, Volumen-Filter aus")
    for nm in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "CME MBT"):
        d = M if nm == "CME MBT" else lade(nm); z, v, s = r158.merkmale(d)
        jj = (2025, 2026) if nm == "CME MBT" else range(2019, 2027)
        for k in (0, 3, 4, 6):
            r = r158.auswerten(d, z, v, s, Z, 0.0, 60, k, 1, jj); u = r["alle"]; u = u[np.isfinite(u)]
            yrs = " ".join(f"{y}:{np.nanmean(r[y]):+.0f}" for y in jj if len(r[y]))
            print(f"  {nm:8s} Stop {'aus' if k == 0 else f'{k} Sigma':8s}: n={len(u):4d} Ø {u.mean():+6.1f} Bp Treffer {(u > 0).mean():.0%} PF {r158.pf(u):.2f} schlimmster {u.min():6.0f} | Jahre Ø Bp: {yrs}")
        if nm != "CME MBT":
            rr = r158.auswerten(d, z, v, s, Z, 0.0, 60, 0, 1, jj, rnd=True, seed=3)["alle"]; rr = rr[np.isfinite(rr)]
            print(f"  {nm:8s} Zufall gleiche Anzahl: Ø {rr.mean():+.1f} Bp PF {r158.pf(rr):.2f}")
