# r731: Binance Spot 1d-Kerzen (data.binance.vision, Monatsdateien) fuer ~35 Coins 2019-01..2026-10 laden (4 Threads, kostenlos). Ziel: /home/user/btc/binance/spot_1d/
import os, io, zipfile, urllib.request, concurrent.futures as cf
import pandas as pd
ZIEL = "/home/user/btc/binance/spot_1d"
SYM = ["BTC", "ETH", "BNB", "XRP", "ADA", "DOGE", "LTC", "LINK", "BCH", "TRX", "ETC", "XLM", "EOS", "XMR", "ATOM", "VET", "NEO", "IOTA", "ZEC", "DASH",
       "XTZ", "ALGO", "MATIC", "ONT", "QTUM", "ZIL", "BAT", "WAVES", "ICX", "OMG", "SOL", "DOT", "AVAX", "LUNA", "FTT", "UNI", "FIL", "NEAR", "AAVE", "SHIB"]
MON = [f"{j}-{m:02d}" for j in range(2019, 2027) for m in range(1, 13) if f"{j}-{m:02d}" <= "2026-10"]
def hol(arg):
    s, mo = arg; url = f"https://data.binance.vision/data/spot/monthly/klines/{s}USDT/1d/{s}USDT-1d-{mo}.zip"
    try:
        with urllib.request.urlopen(url, timeout=30) as r: data = r.read()
        with zipfile.ZipFile(io.BytesIO(data)) as zf: df = pd.read_csv(zf.open(zf.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 7])
        df["sym"] = s; return df
    except Exception: return None
jobs = [(s, mo) for s in SYM for mo in MON]
with cf.ThreadPoolExecutor(4) as ex: teile = [d for d in ex.map(hol, jobs) if d is not None]
K = pd.concat(teile); K.columns = ["t", "o", "h", "l", "c", "quote_vol", "sym"]
K["t"] = pd.to_numeric(K.t); K["t"] = K.t.where(K.t < 10**14, K.t // 1000)          # ab 2025 Mikrosekunden
K["datum"] = pd.to_datetime(K.t, unit="ms").dt.normalize(); K = K.drop_duplicates(["sym", "datum"]).sort_values(["sym", "datum"])
K.to_parquet(f"{ZIEL}/spot_1d.parquet", index=False)
print(K.groupby("sym").datum.agg(["min", "max", "count"]).to_string())
