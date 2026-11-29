# r755: Massive-Daten laden (nacheinander, mit Pausen). Key NUR aus der Umgebungsvariable MASSIVE_KEY - wird nie gespeichert oder ausgegeben.
# Ablage: /home/user/btc/massive/{aktien,krypto,gold,news}/*.parquet (Datenrepo). Aufruf: MASSIVE_KEY=... python3 nacht/r755_massive_dl.py
import os, sys, json, time, urllib.request, urllib.error, urllib.parse
import pandas as pd
K = os.environ["MASSIVE_KEY"]; H = "https://api.massive.com"; ZIEL = "/home/user/btc/massive"
VON, BIS = "2024-11-29", "2026-11-28"
def hol(url):
    for versuch in range(12):
        u = url + ("&" if "?" in url else "?") + "apiKey=" + K
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-client"}), timeout=60) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(20); continue
            if e.code >= 500: time.sleep(10); continue
            print("  HTTP", e.code, e.read()[:150].decode(errors="ignore"), flush=True); return None
        except Exception as e:
            print("  Fehler", type(e).__name__, flush=True); time.sleep(10)
    return None
def aggs(tk, ordner):
    pfad = f"{ZIEL}/{ordner}/{tk.replace(':', '_')}_1m.parquet"
    if os.path.exists(pfad): print("schon da:", pfad, flush=True); return
    url = f"{H}/v2/aggs/ticker/{urllib.parse.quote(tk)}/range/1/minute/{VON}/{BIS}?adjusted=true&sort=asc&limit=50000"; teile = []; n = 0
    while url:
        j = hol(url); time.sleep(1.2)
        if not j: break
        r = j.get("results") or []; teile += r; n += 1
        url = j.get("next_url")
        if url and "apiKey=" in url: url = url.split("&apiKey=")[0].split("?apiKey=")[0]
    if teile:
        d = pd.DataFrame(teile); d["zeit"] = pd.to_datetime(d.t, unit="ms", utc=True); d.to_parquet(pfad, index=False)
        print(f"{tk}: {len(d)} Minuten ({d.zeit.min()} .. {d.zeit.max()}), {n} Abrufe -> {pfad}", flush=True)
def news(tk):
    pfad = f"{ZIEL}/news/{tk}_news.parquet"
    if os.path.exists(pfad): print("schon da:", pfad, flush=True); return
    url = f"{H}/v2/reference/news?ticker={tk}&published_utc.gte=2020-12-01&published_utc.lte={BIS}&order=asc&sort=published_utc&limit=1000"; z = []; n = 0
    while url:
        j = hol(url); time.sleep(1.2)
        if not j: break
        for a in j.get("results") or []:
            ins = a.get("insights") or []
            s = [i.get("sentiment") for i in ins if i.get("ticker") == tk]
            z.append(dict(id=a.get("id"), zeit=a.get("published_utc"), titel=a.get("title"), quelle=(a.get("publisher") or {}).get("name"),
                          tickers=",".join(a.get("tickers") or []), n_tickers=len(a.get("tickers") or []), stimmung=s[0] if s else None))
        n += 1; url = j.get("next_url")
        if url and "apiKey=" in url: url = url.split("&apiKey=")[0].split("?apiKey=")[0]
    if z:
        d = pd.DataFrame(z); d["zeit"] = pd.to_datetime(d.zeit, utc=True); d.to_parquet(pfad, index=False)
        print(f"News {tk}: {len(d)} Artikel ({d.zeit.min()} .. {d.zeit.max()}), mit Stimmung {d.stimmung.notna().mean():.0%}, {n} Abrufe", flush=True)
for o in ("aktien", "krypto", "gold", "news"): os.makedirs(f"{ZIEL}/{o}", exist_ok=True)
for tk in ["QQQ", "NVDA", "MSFT", "AAPL", "AMZN", "META", "GOOGL", "AVGO", "TSLA", "COST", "NFLX", "AMD"]: aggs(tk, "aktien")
for tk in ["X:BTCUSD", "X:ETHUSD"]: aggs(tk, "krypto")
aggs("C:XAUUSD", "gold")
for tk in ["NVDA", "MSFT", "AAPL", "AMZN", "META", "GOOGL", "AVGO", "TSLA"]: news(tk)
print("FERTIG", flush=True)
