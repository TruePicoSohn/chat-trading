# Laedt Binance-Spot BTCUSDT aggTrades (oeffentlich, ohne Schluessel) je Tag -> parquet (price, size, side B/A, t ms). Zips werden geloescht.
import sys, os, io, zipfile, urllib.request, pandas as pd, datetime as dt
start, ende = sys.argv[1], sys.argv[2]; ziel = "daten/ticks_BTCUSDT"
d = dt.date.fromisoformat(start)
while d <= dt.date.fromisoformat(ende):
    f = f"{ziel}/{d}.parquet"
    if not os.path.exists(f):
        url = f"https://data.binance.vision/data/spot/daily/aggTrades/BTCUSDT/BTCUSDT-aggTrades-{d}.zip"
        for versuch in range(4):
            try:
                raw = urllib.request.urlopen(url, timeout=120).read(); break
            except Exception as e: print(d, "Fehler", e, flush=True); raw = None
        if raw:
            z = zipfile.ZipFile(io.BytesIO(raw)); x = pd.read_csv(z.open(z.namelist()[0]), header=None)
            t = x[5].astype("int64"); t = t // 1000 if t.iloc[0] > 1e14 else t          # Mikrosekunden -> ms
            pd.DataFrame({"price": x[1].astype(float), "size": x[2].astype("float32"), "side": x[6].map({True: "A", False: "B", "True": "A", "False": "B"}).astype(str), "t": t}).to_parquet(f)
            print(d, len(x), flush=True)
    d += dt.timedelta(days=1)
