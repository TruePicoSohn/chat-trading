# Laedt HistData <SYMBOL> (Aufruf: python nacht/hd_laden.py spxusd) 1-Minute (ASCII M1, Zeit = NY-Ortszeit, kein Volumen) 2010-2026 nur in den Scratchpad (nicht ins Repo) -> SPX_1m.parquet (t, o, h, l, c, v=1).
import sys, subprocess, re, time, os, zipfile, pandas as pd, numpy as np
Z = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/histdata/"; os.makedirs(Z, exist_ok=True); s = sys.argv[1].lower()
def holen(y, mo=None):
    zf = Z + f"{s}_{y}{'' if mo is None else f'_{mo:02d}'}.zip"
    if not os.path.exists(zf) or os.path.getsize(zf) < 50000:
        page = f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{s}/{y}" + ("" if mo is None else f"/{mo}")
        subprocess.run(["curl", "-s", "-c", Z + "ck.txt", "-o", Z + "p.html", "--max-time", "60", page])
        tk = re.search(r'id="tk" value="([^"]+)"', open(Z + "p.html", errors="ignore").read())
        if not tk: print(y, mo, "kein Schluessel", flush=True); return None
        dm = f"{y}" if mo is None else f"{y}{mo:02d}"
        subprocess.run(["curl", "-s", "-b", Z + "ck.txt", "-o", zf, "--max-time", "300", "-X", "POST", "https://www.histdata.com/get.php", "-H", f"Referer: {page}",
                        "-d", f"tk={tk.group(1)}&date={y}&datemonth={dm}&platform=ASCII&timeframe=M1&fxpair={s.upper()}"]); time.sleep(2)
    try:
        with zipfile.ZipFile(zf) as z: x = pd.read_csv(z.open([n for n in z.namelist() if n.endswith(".csv")][0]), sep=";", header=None, names=["dt", "o", "h", "l", "c", "v"])
    except Exception as e: print(y, mo, "Fehler", e, flush=True); return None
    t = pd.to_datetime(x.dt, format="%Y%m%d %H%M%S").dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC").dt.tz_localize(None)
    x = x[t.notna().to_numpy()]; t = t.dropna(); print(y, mo, len(x), flush=True)
    return pd.DataFrame({"t": ((t - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1)).to_numpy().astype("int64"), "o": x.o.to_numpy(), "h": x.h.to_numpy(), "l": x.l.to_numpy(), "c": x.c.to_numpy(), "v": 1.0})
teile = [holen(y) for y in range(2009, 2026)] + [holen(2026, m) for m in range(1, 12)]
pd.concat([p for p in teile if p is not None]).drop_duplicates("t").sort_values("t").reset_index(drop=True).to_parquet(Z + f"{s.upper()}_1m.parquet"); print("fertig")
