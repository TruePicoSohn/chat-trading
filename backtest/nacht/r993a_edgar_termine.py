# r993a: Quartalszahlen-Termine (8-K Punkt 2.02) aus SEC-EDGAR -> daten/earnings_8k_202.csv. Aufruf: cd backtest && python3 nacht/r993a_edgar_termine.py
import json, time, urllib.request, pandas as pd
UA = {"User-Agent": "chat-trading-research-script"}
CIK = {"AAPL": [320193], "MSFT": [789019], "AMZN": [1018724], "GOOGL": [1652044, 1288776], "META": [1326801], "NVDA": [1045810],
       "TSLA": [1318605], "NFLX": [1065280], "AVGO": [1730168, 1649338, 1441634], "INTC": [50863]}
def hole(url):
    time.sleep(0.25); return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read())
Z = []
for tk, ciks in CIK.items():
    for cik in ciks:
        j = hole(f"https://data.sec.gov/submissions/CIK{cik:010d}.json"); teile = [j["filings"]["recent"]]
        for f in j["filings"].get("files", []): teile.append(hole(f"https://data.sec.gov/submissions/{f['name']}"))
        for t in teile:
            for form, items, acc in zip(t["form"], t["items"], t["acceptanceDateTime"]):
                if form == "8-K" and "2.02" in str(items): Z.append(dict(ticker=tk, cik=cik, annahme=acc))
        print(tk, cik, sum(1 for z in Z if z["cik"] == cik), flush=True)
Z = pd.DataFrame(Z); Z["annahme_utc"] = pd.to_datetime(Z.annahme, utc=True); Z = Z[Z.annahme_utc >= "2009-01-01"].sort_values("annahme_utc")
Z.drop(columns="annahme").to_csv("daten/earnings_8k_202.csv", index=False); print(len(Z), "Termine")
