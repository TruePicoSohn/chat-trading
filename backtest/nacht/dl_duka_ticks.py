# Laedt Dukascopy-Ticks (Bid/Ask-Kurse mit Volumen, kostenlos, ohne Schluessel) je Stunde und speichert je UTC-Tag eine parquet-Datei.
# Ersatz fuer Futures-Ticks: USATECHIDXUSD = Nasdaq-100-CFD (statt MNQ), XAUUSD = Gold (statt MGC), XAGUSD = Silber (statt SI).
# Achtung: Das sind Kurs-Ticks (Quotes) eines Brokers, keine Boersen-Trades; kein Handelsvolumen je Trade, keine Aggressor-Seite.
# Server begrenzt die Abfragen (HTTP 429) -> langsam mit anpassbarer Pause. Fertige Tage werden uebersprungen (fortsetzbar).
# Aufruf: python nacht/dl_duka_ticks.py START ENDE SYM [SYM ...]
import sys, os, time, lzma, subprocess, numpy as np, pandas as pd
start, ende, syms = sys.argv[1], sys.argv[2], sys.argv[3:]
SKAL = {"USATECHIDXUSD": 1000.0, "XAUUSD": 1000.0, "XAGUSD": 1000.0, "USA500IDXUSD": 1000.0, "LIGHTCMDUSD": 1000.0}
TMP = "daten/duka_tmp.bi5"; pause = 1.0
REC = np.dtype([("ms", ">i4"), ("ask", ">i4"), ("bid", ">i4"), ("av", ">f4"), ("bv", ">f4")])

def hole(url):
    global pause
    while True:
        r = subprocess.run(["curl", "-s", "--max-time", "60", "-A", "Mozilla/5.0", "-w", "%{http_code}", "-o", TMP, url], capture_output=True, text=True)
        code = r.stdout.strip(); time.sleep(pause)
        if code == "200": pause = max(0.5, pause * 0.95); return open(TMP, "rb").read()
        if code == "404": return b""
        pause = min(pause * 1.3 + 1, 20); print("Code", code, "-> Pause", round(pause, 1), "s", url[-40:], flush=True)

for sym in syms:
    ziel = f"daten/duka_ticks_{sym}"; os.makedirs(ziel, exist_ok=True); sk = SKAL.get(sym, 1000.0)
    for tag in pd.date_range(start, ende):
        f = f"{ziel}/{tag.date()}.parquet"
        if tag.weekday() == 5 or os.path.exists(f): continue
        teile = []
        for h in range(24):
            raw = hole(f"https://datafeed.dukascopy.com/datafeed/{sym}/{tag.year}/{tag.month - 1:02d}/{tag.day:02d}/{h:02d}h_ticks.bi5")
            if not raw: continue
            try: a = np.frombuffer(lzma.decompress(raw), dtype=REC)
            except Exception: continue
            t0 = int(pd.Timestamp(tag, tz="UTC").timestamp() * 1000) + h * 3600000
            teile.append(pd.DataFrame({"t": t0 + a["ms"].astype(np.int64), "bid": a["bid"] / sk, "ask": a["ask"] / sk,
                                       "bv": a["bv"].astype("float32"), "av": a["av"].astype("float32")}))
        df = pd.concat(teile, ignore_index=True) if teile else pd.DataFrame({"t": [], "bid": [], "ask": [], "bv": [], "av": []})
        df.to_parquet(f); print(sym, tag.date(), len(df), "Ticks", flush=True)
