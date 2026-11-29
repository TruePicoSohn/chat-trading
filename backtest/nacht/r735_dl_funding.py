# r735: Binance USDT-M Funding-Raten (Monatsdateien, kostenlos) fuer die r731-Coins 2019-09..2026-10 -> /home/user/btc/binance/funding/funding.parquet
import io, zipfile, urllib.request, concurrent.futures as cf
import pandas as pd
SYM = ["BTC", "ETH", "BNB", "XRP", "ADA", "DOGE", "LTC", "LINK", "BCH", "TRX", "ETC", "XLM", "EOS", "XMR", "ATOM", "VET", "NEO", "IOTA", "ZEC", "DASH",
       "XTZ", "ALGO", "MATIC", "ONT", "QTUM", "ZIL", "BAT", "WAVES", "ICX", "OMG", "SOL", "DOT", "AVAX", "LUNA", "FTT", "UNI", "FIL", "NEAR", "AAVE", "SHIB"]
NAME = {"SHIB": "1000SHIB"}
MON = [f"{j}-{m:02d}" for j in range(2019, 2027) for m in range(1, 13) if "2019-09" <= f"{j}-{m:02d}" <= "2026-10"]
def hol(arg):
    s, mo = arg; f = NAME.get(s, s); url = f"https://data.binance.vision/data/futures/um/monthly/fundingRate/{f}USDT/{f}USDT-fundingRate-{mo}.zip"
    try:
        with urllib.request.urlopen(url, timeout=30) as r: data = r.read()
        with zipfile.ZipFile(io.BytesIO(data)) as zf: df = pd.read_csv(zf.open(zf.namelist()[0]))
        df["sym"] = s; return df
    except Exception: return None
with cf.ThreadPoolExecutor(4) as ex: teile = [d for d in ex.map(hol, [(s, m) for s in SYM for m in MON]) if d is not None]
F = pd.concat(teile); F["zeit"] = pd.to_datetime(F.calc_time, unit="ms"); F = F[["sym", "zeit", "funding_interval_hours", "last_funding_rate"]].sort_values(["sym", "zeit"])
F.to_parquet("/home/user/btc/binance/funding/funding.parquet", index=False)
print(F.groupby("sym").zeit.agg(["min", "max", "count"]).to_string())
