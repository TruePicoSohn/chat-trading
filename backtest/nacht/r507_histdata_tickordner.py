# Runde 507a: HistData-TICKS (Bid/Ask) -> Monats-Parquet wie Binance-Tickordner (Spalten t = ms UTC, price = Mitte), fuer r468 (Nutzer-Bots).
# Aufruf: python nacht/r507_histdata_tickordner.py SYM ZIELORDNER   z. B. xauusd daten/ticks_XAUUSD_hd
import sys, glob, os, zipfile, numpy as np, pandas as pd
sym, ziel = sys.argv[1], sys.argv[2]; os.makedirs(ziel, exist_ok=True)
for zf in sorted(glob.glob(f"daten/histdata_ticks/zip/{sym}_*.zip")):
    out = f"{ziel}/{os.path.basename(zf)[:-4]}.parquet"
    if os.path.exists(out): continue
    with zipfile.ZipFile(zf) as z:
        x = pd.read_csv(z.open([n for n in z.namelist() if n.endswith(".csv")][0]), header=None, names=["dt", "bid", "ask", "v"], dtype={"dt": str})
    t = pd.to_datetime(x.dt, format="%Y%m%d %H%M%S%f").dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
    ok = t.notna().to_numpy(); x, t = x[ok], t[ok]
    ms = ((t.dt.tz_convert("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(milliseconds=1)).to_numpy().astype(np.int64)
    pd.DataFrame({"t": ms, "price": ((x.bid + x.ask) / 2).to_numpy()}).to_parquet(out)
    print(os.path.basename(out), len(ms), f"Spread Median {np.median(x.ask - x.bid):.5f}", flush=True)
