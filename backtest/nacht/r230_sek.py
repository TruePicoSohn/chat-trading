# Sekunden-Raster RTH 09:30-16:00 aus echten MNQ-Ticks 2026 mit Kaeufer-/Verkaeufer-Volumen (Aggressor-Seite) -> r230_sek.npz (nicht im Repo)
import numpy as np, pandas as pd, glob, os
ROLL = {"2026-03-15", "2026-03-16", "2026-03-17", "2026-03-18", "2026-06-15", "2026-06-16", "2026-09-14", "2026-09-15", "2026-09-16"}
out = {}
for f in sorted(glob.glob("daten/ticks_MNQ/trades/2026-*.parquet")):
    dt = os.path.basename(f)[:10]; f2 = f"daten/ticks_MNQ/trades_nachmittag/{dt}.parquet"
    if dt in ROLL or not os.path.exists(f2): continue
    x = pd.concat([pd.read_parquet(f, columns=["price", "size", "side", "t"]), pd.read_parquet(f2, columns=["price", "size", "side", "t"])]).sort_values("t", kind="stable")
    t0 = pd.Timestamp(dt, tz="America/New_York").value // 10 ** 6
    s = ((x.t.to_numpy(np.int64) - t0) // 1000).astype(np.int64); w = (s >= 34200) & (s < 57600)
    s = s[w] - 34200; p = x.price.to_numpy()[w]; q = x["size"].to_numpy()[w].astype(np.float64); sd = x.side.to_numpy()[w]
    n = 23400; c = np.full(n, np.nan); h = np.full(n, np.nan); l = np.full(n, np.nan); o = np.full(n, np.nan)
    idx = np.flatnonzero(np.r_[True, s[1:] != s[:-1]]); ss = s[idx]
    o[ss] = p[idx]; c[ss] = p[np.r_[idx[1:] - 1, len(p) - 1]]; h[ss] = np.maximum.reduceat(p, idx); l[ss] = np.minimum.reduceat(p, idx)
    vb = np.zeros(n); vs = np.zeros(n); np.add.at(vb, s[sd == "B"], q[sd == "B"]); np.add.at(vs, s[sd == "A"], q[sd == "A"])
    cf = pd.Series(c).ffill().bfill().to_numpy(); o = np.where(np.isnan(o), cf, o); h = np.where(np.isnan(h), cf, h); l = np.where(np.isnan(l), cf, l)
    out[dt] = np.stack([o, h, l, cf, vb, vs]); print(dt, len(p), flush=True)
np.savez_compressed("nacht/r230_sek.npz", **out); print(len(out), "Tage")
