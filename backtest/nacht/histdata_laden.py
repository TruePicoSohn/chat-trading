# Laedt HistData.com 1-Minuten-Jahresdateien (ASCII M1, Zeit = New-York-Ortszeit MIT Sommerzeit trotz Doku, kein Volumen) fuer Gold, S&P 500, Nasdaq 100, WTI 2016-2021.
import subprocess, re, time, os, zipfile, io, pandas as pd, numpy as np
Z = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/histdata/"; os.makedirs(Z, exist_ok=True)
SYM = {"MGC": "xauusd", "ES": "spxusd", "MNQ": "nsxusd", "MCL": "wtiusd"}
for m, s in SYM.items():
    teile = []
    for y in range(2016, 2022):
        zf = Z + f"{s}_{y}.zip"
        if not os.path.exists(zf) or os.path.getsize(zf) < 100000:
            page = f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{s}/{y}"
            subprocess.run(["curl", "-s", "-c", Z + "ck.txt", "-o", Z + "p.html", "--max-time", "60", page])
            tk = re.search(r'id="tk" value="([^"]+)"', open(Z + "p.html", errors="ignore").read())
            if not tk: print(m, y, "kein Schluessel"); continue
            subprocess.run(["curl", "-s", "-b", Z + "ck.txt", "-o", zf, "--max-time", "300", "-X", "POST", "https://www.histdata.com/get.php", "-H", f"Referer: {page}",
                            "-d", f"tk={tk.group(1)}&date={y}&datemonth={y}&platform=ASCII&timeframe=M1&fxpair={s.upper()}"])
            time.sleep(3)
        try:
            with zipfile.ZipFile(zf) as z:
                x = pd.read_csv(z.open([n for n in z.namelist() if n.endswith(".csv")][0]), sep=";", header=None, names=["dt", "o", "h", "l", "c", "v"])
        except Exception as e: print(m, y, "Fehler", e); continue
        t = pd.to_datetime(x.dt, format="%Y%m%d %H%M%S").dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC").dt.tz_localize(None)   # Zeiten sind NY-Ortszeit MIT Sommerzeit (geprueft)
        x = x[t.notna().to_numpy()]; t = t.dropna()
        teile.append(pd.DataFrame({"t": ((t - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1)).to_numpy().astype("int64"), "o": x.o, "h": x.h, "l": x.l, "c": x.c, "v": 1.0}))
        print(m, y, len(x), flush=True)
    if teile: pd.concat(teile).drop_duplicates("t").sort_values("t").to_parquet(Z + f"{m}.parquet"); print("fertig", m, flush=True)
