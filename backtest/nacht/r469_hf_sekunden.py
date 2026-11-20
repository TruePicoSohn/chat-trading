# Runde 469 (Hochfrequenz 10 s - 5 min): 1-Sekunden-Balken aus Binance-Ticks, nur CFD-Handelszeiten (wie r468).
# Je Sekunde: Eroeffnung/Hoch/Tief/Schluss, Kauf-/Verkaufsvolumen (Aggressor), Anzahl Trades, groesster Kauf/Verkauf.
# Aufruf: python nacht/r469_hf_sekunden.py ASSET  -> daten/hf/<ASSET>_1s.parquet
import sys, glob, os, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
ASSETS = {"XAU": ("daten/ticks_XAUUSDT_um", "metall"), "XAG": ("daten/ticks_XAGUSDT_um", "metall"), "XPT": ("daten/ticks_XPTUSDT_um", "metall"),
          "EUR": ("daten/ticks_EURUSDT_spot", "fx"), "BTC": ("daten/ticks_BTCUSDT", "krypto"),
          "OILB": ("daten/ticks_CLUSDT_um", "metall")}   # Binance WTI-Perpetual (ab 04/2026), CFD-Handelszeiten wie Metalle

def session_ok(t, art):
    if art == "krypto": return np.ones(len(t), bool)
    ny = pd.to_datetime(t, unit="ms", utc=True).tz_convert("America/New_York")
    wd = ny.day_of_week.to_numpy(); mi = (ny.hour * 60 + ny.minute).to_numpy()
    if art == "metall":
        return ~((wd == 5) | ((wd == 4) & (mi >= 1020)) | ((wd == 6) & (mi < 1080)) | ((mi >= 1020) & (mi < 1080)))
    return ~((wd == 5) | ((wd == 4) & (mi >= 1020)) | ((wd == 6) & (mi < 1020)))

if __name__ == "__main__":
    a = sys.argv[1]; ordner, art = ASSETS[a]; os.makedirs("daten/hf", exist_ok=True); teile = []
    for f in sorted(glob.glob(ordner + "/*.parquet")):
        d = pd.read_parquet(f); t = d.t.to_numpy(np.int64); ok = session_ok(t, art)
        if not ok.any(): continue
        d = d[ok]; s = d.t.to_numpy(np.int64) // 1000; kauf = (d.side.to_numpy() == "B"); q = d["size"].to_numpy(np.float64); p = d.price.to_numpy(np.float64)
        x = pd.DataFrame({"s": s, "p": p, "qb": np.where(kauf, q, 0.0), "qs": np.where(kauf, 0.0, q)})
        g = x.groupby("s", sort=True)
        teile.append(pd.DataFrame({"o": g.p.first(), "h": g.p.max(), "l": g.p.min(), "c": g.p.last(), "vb": g.qb.sum(), "vs": g.qs.sum(),
                                   "n": g.p.size(), "mb": g.qb.max(), "ms": g.qs.max()}).astype({"vb": "float32", "vs": "float32", "mb": "float32", "ms": "float32", "n": "int32"}))
    k = pd.concat(teile); k = k[~k.index.duplicated()]; k.index.name = "s"; k.to_parquet(f"daten/hf/{a}_1s.parquet")
    print(a, len(k), "Sekunden mit Handel", pd.to_datetime(k.index[0], unit="s"), "..", pd.to_datetime(k.index[-1], unit="s"), flush=True)
