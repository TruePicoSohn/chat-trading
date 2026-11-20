# Laedt die Binance-USDT-M-Funding-Historie BTCUSDT (alle 8 h) monatsweise -> daten/btc_funding.csv (klein, wird committet)
import io, zipfile, urllib.request, pandas as pd, datetime as dt
teile = []
for j in range(2019, 2027):
    for m in range(1, 13):
        if dt.date(j, m, 1) >= dt.date.today().replace(day=1): break
        url = f"https://data.binance.vision/data/futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-{j}-{m:02d}.zip"
        try: roh = urllib.request.urlopen(url, timeout=120).read()
        except Exception as e: continue
        with zipfile.ZipFile(io.BytesIO(roh)) as z:
            x = pd.read_csv(z.open(z.namelist()[0]))
        teile.append(x)
D = pd.concat(teile); print(D.columns.tolist(), len(D))
D.columns = ["t", "intervall_h", "rate"][:len(D.columns)] if len(D.columns) == 3 else D.columns
D["zeit"] = pd.to_datetime(D.iloc[:, 0], unit="ms"); D = D.sort_values("zeit")
D[["zeit", "rate"]].to_csv("daten/btc_funding.csv", index=False)
print(D.zeit.iloc[0], D.zeit.iloc[-1], "Mittel je 8h", D.rate.mean(), "p.a.", D.rate.mean() * 3 * 365)
