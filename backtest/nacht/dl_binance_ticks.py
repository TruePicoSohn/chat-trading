# Laedt Binance aggTrades (oeffentlich, ohne Schluessel) je Tag -> parquet (price, size, side B/A, t ms). Zips werden nicht gespeichert.
# Aufruf: python nacht/dl_binance_ticks.py START ENDE [SYMBOL] [spot|um]
#   ohne SYMBOL: BTCUSDT Spot (wie bisher, Ordner daten/ticks_BTCUSDT)
#   z. B. XAUUSDT um (Gold-Perpetual ab 12/2025), XAGUSDT um (Silber-Perpetual ab 01/2026), PAXGUSDT spot
import sys, os, io, zipfile, urllib.request, urllib.error, pandas as pd, datetime as dt
start, ende = sys.argv[1], sys.argv[2]
sym = sys.argv[3] if len(sys.argv) > 3 else "BTCUSDT"; markt = sys.argv[4] if len(sys.argv) > 4 else "spot"
ziel = "daten/ticks_BTCUSDT" if (sym, markt) == ("BTCUSDT", "spot") else f"daten/ticks_{sym}_{markt}"; os.makedirs(ziel, exist_ok=True)
pfad = "spot" if markt == "spot" else "futures/um"
d = dt.date.fromisoformat(start)
while d <= dt.date.fromisoformat(ende):
    f = f"{ziel}/{d}.parquet"
    if not os.path.exists(f):
        url = f"https://data.binance.vision/data/{pfad}/daily/aggTrades/{sym}/{sym}-aggTrades-{d}.zip"
        raw = None
        for versuch in range(4):
            try:
                raw = urllib.request.urlopen(url, timeout=120).read(); break
            except urllib.error.HTTPError as e:
                if e.code == 404: print(d, "nicht vorhanden", flush=True); break
                print(d, "Fehler", e, flush=True)
            except Exception as e: print(d, "Fehler", e, flush=True)
        if raw:
            z = zipfile.ZipFile(io.BytesIO(raw)); x = pd.read_csv(z.open(z.namelist()[0]), header=None)
            if not str(x.iloc[0, 0]).lstrip("-").isdigit(): x = x.iloc[1:].reset_index(drop=True)   # Futures-Dateien haben eine Kopfzeile
            if markt == "spot":   # agg_id, price, qty, first, last, time, is_buyer_maker, best_match
                p, q, t, m = x[1], x[2], x[5], x[6]
            else:                 # agg_id, price, qty, first, last, transact_time, is_buyer_maker
                p, q, t, m = x[1], x[2], x[5], x[6]
            t = t.astype("int64"); t = t // 1000 if t.iloc[0] > 1e14 else t          # Mikrosekunden -> ms
            pd.DataFrame({"price": p.astype(float), "size": q.astype("float32"),
                          "side": m.astype(str).str.lower().map({"true": "A", "false": "B"}).astype(str), "t": t}).to_parquet(f)
            print(d, len(x), flush=True)
    d += dt.timedelta(days=1)
