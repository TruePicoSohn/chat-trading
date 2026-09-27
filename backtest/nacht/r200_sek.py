# Sekunden-OHLC MNQ 2026, 00:00-16:15 NY (London + Vormittag + Nachmittag) aus echten Ticks -> r200_sek.npz (nicht im Repo)
import numpy as np, pandas as pd, os, glob
out = {}
for f in sorted(glob.glob("daten/ticks_MNQ/trades/2026-*.parquet")):
    dt = os.path.basename(f)[:10]
    fs = [f"daten/ticks_MNQ/{o}/{dt}.parquet" for o in ("trades_london", "trades", "trades_nachmittag")]
    if not all(os.path.exists(x) for x in fs): continue
    d = pd.concat([pd.read_parquet(x, columns=["price", "size", "t"]) for x in fs]).sort_values("t", kind="stable")
    ny = pd.to_datetime(d.t, unit="ms", utc=True).dt.tz_convert("America/New_York")
    if (ny.dt.strftime("%Y-%m-%d") != dt).any(): d = d[(ny.dt.strftime("%Y-%m-%d") == dt).to_numpy()]; ny = ny[ny.dt.strftime("%Y-%m-%d") == dt]
    s = (ny.dt.hour * 3600 + ny.dt.minute * 60 + ny.dt.second).to_numpy(np.int32)
    p = d.price.to_numpy(np.float64); v = d["size"].to_numpy(np.int64)
    idx = np.flatnonzero(np.r_[True, s[1:] != s[:-1]])
    out[dt] = np.stack([s[idx].astype(np.float64), p[idx], np.maximum.reduceat(p, idx), np.minimum.reduceat(p, idx),
                        p[np.r_[idx[1:] - 1, len(p) - 1]], np.add.reduceat(v, idx).astype(np.float64)]).astype(np.float32 if False else np.float64)
np.savez_compressed("nacht/r200_sek.npz", **out); print(len(out), "Tage")
