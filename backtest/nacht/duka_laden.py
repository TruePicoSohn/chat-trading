# Laedt Dukascopy-1m-Kerzen (BID) je Tag, langsam (Server-Limit), mit Tages-Zwischenspeicher. Aufruf: python nacht/duka_laden.py MGC MNQ [von] [bis]
# Format je Datei: 1440 x (Sekunde, Open, Close, Low, High [x 1/1000], Volumen float). Monat im Pfad 0-basiert.
import sys, time, lzma, subprocess, numpy as np, pandas as pd, os
Z = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/duka/"; os.makedirs(Z + "tage", exist_ok=True)
INS = {"MGC": "XAUUSD", "ES": "USA500IDXUSD", "MNQ": "USATECHIDXUSD", "MCL": "LIGHTCMDUSD"}
args = sys.argv[1:]; daten = [a for a in args if a[:2] == "20"]; von = daten[0] if daten else "2019-01-01"; bis = daten[1] if len(daten) > 1 else "2021-09-23"
for m in [a for a in args if a in INS]:
    sym = INS[m]; teile = []; pause = 5.0
    for tag in pd.date_range(von, bis):
        if tag.weekday() == 5: continue
        cf = Z + f"tage/{sym}_{tag.date()}.bi5"
        if not os.path.exists(cf):
            url = f"https://datafeed.dukascopy.com/datafeed/{sym}/{tag.year}/{tag.month - 1:02d}/{tag.day:02d}/BID_candles_min_1.bi5"
            while True:
                r = subprocess.run(["curl", "-s", "--max-time", "40", "-w", "%{http_code}", "-o", Z + "tmp.bi5", url], capture_output=True, text=True); code = r.stdout.strip()
                if code == "200": os.replace(Z + "tmp.bi5", cf); pause = max(4.0, pause * 0.9); break
                if code == "404": open(cf, "wb").close(); break
                pause = min(pause * 2, 600); print(m, tag.date(), "Code", code, "-> warte", int(pause), "s", flush=True); time.sleep(pause)
            time.sleep(pause)
        raw = open(cf, "rb").read()
        if not raw: continue
        try: b = lzma.decompress(raw)
        except Exception: continue
        a = np.frombuffer(b, dtype=np.dtype([("s", ">i4"), ("o", ">i4"), ("c", ">i4"), ("l", ">i4"), ("h", ">i4"), ("v", ">f4")])); a = a[a["v"] > 0]
        if len(a) == 0: continue
        t0 = int(pd.Timestamp(tag, tz="UTC").timestamp())
        teile.append(pd.DataFrame({"t": t0 + a["s"].astype(np.int64), "o": a["o"] / 1000, "h": a["h"] / 1000, "l": a["l"] / 1000, "c": a["c"] / 1000, "v": a["v"].astype(float)}))
        if tag.day == 1: print(m, tag.date(), len(teile), "Tage geladen", flush=True)
    pd.concat(teile).sort_values("t").reset_index(drop=True).to_parquet(Z + f"{m}.parquet"); print("fertig", m, len(teile), flush=True)
