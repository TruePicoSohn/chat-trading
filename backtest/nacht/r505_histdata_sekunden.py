# Runde 505a: 1-Sekunden-Balken aus HistData-TICKS (Bid/Ask) fuer Gold 2023-2025 (Zeitraum VOR den Binance-Daten -> nie benutzt).
# Preis = Mitte (Bid+Ask)/2, Handelszeiten wie r469 ("metall"), zusaetzlich Median-Spread je Sekunde. Zeitstempel: NY-Ortszeit (Pruefung: Tagespause 17-18 Uhr auch im Sommer).
# Aufruf: python nacht/r505_histdata_sekunden.py SYM NAME [TZ]   z. B. xauusd XAUH  -> daten/hf/XAUH_1s.parquet
import sys, glob, zipfile, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r469_hf_sekunden import session_ok
sym, name = sys.argv[1], sys.argv[2]; tz = sys.argv[3] if len(sys.argv) > 3 else "America/New_York"; teile = []; spreads = []
for zf in sorted(glob.glob(f"daten/histdata_ticks/zip/{sym}_*.zip")):
    with zipfile.ZipFile(zf) as z:
        x = pd.read_csv(z.open([n for n in z.namelist() if n.endswith(".csv")][0]), header=None, names=["dt", "bid", "ask", "v"], dtype={"dt": str})
    lokal = pd.to_datetime(x.dt, format="%Y%m%d %H%M%S%f")
    t = lokal.dt.tz_localize(tz, ambiguous="NaT", nonexistent="NaT") if tz != "EST" else lokal.dt.tz_localize("Etc/GMT+5")
    ok = t.notna().to_numpy(); x, t = x[ok], t[ok]
    ms = ((t.dt.tz_convert("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(milliseconds=1)).to_numpy().astype(np.int64)
    s_ok = session_ok(ms, "metall"); x = x[s_ok]; ms = ms[s_ok]
    p = ((x.bid + x.ask) / 2).to_numpy(); sp = (x.ask - x.bid).to_numpy(); s = ms // 1000
    d = pd.DataFrame({"s": s, "p": p, "sp": sp}); g = d.groupby("s", sort=True)
    teile.append(pd.DataFrame({"o": g.p.first(), "h": g.p.max(), "l": g.p.min(), "c": g.p.last(), "sp": g.sp.median().astype("float32"), "n": g.p.size().astype("int32")}))
    spreads.append((zf.split("/")[-1], np.median(sp), np.quantile(sp, 0.9), len(x)))
    print(zf.split("/")[-1], f"{len(x):,} Ticks, Spread Median {np.median(sp):.3f} / 90 % {np.quantile(sp, 0.9):.3f}", flush=True)
k = pd.concat(teile); k = k[~k.index.duplicated()]; k.index.name = "s"
for col in ("vb", "vs", "mb", "ms"): k[col] = np.float32(0)
k.to_parquet(f"daten/hf/{name}_1s.parquet")
print(name, len(k), "Sekunden", pd.to_datetime(k.index[0], unit="s"), "..", pd.to_datetime(k.index[-1], unit="s"), flush=True)
