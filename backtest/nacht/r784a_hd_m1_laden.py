#!/usr/bin/env python3
# r784a: HistData 1-Minuten-Kerzen (ASCII M1, kostenlos) fuer weitere FTMO-Maerkte laden, Zeit wie bei den Ticks korrigiert
# (Etikett + 5 h -> lesen.histdata_echt_utc, Lektion 203). Ziel: /home/user/ftmo-1/histdata_m1/<SYM>_1m (eigener Ordner, nie die Tick-Minuten in histdata/ ueberschreiben)/<SYM>_1m_<Jahr>.parquet (Datenrepo, nicht chat-trading).
# Aufruf: python3 nacht/r784a_hd_m1_laden.py SYM [SYM ...]
import sys, os, re, time, zipfile, subprocess
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/btc"); from lesen import histdata_echt_utc
Z = os.environ.get("HDM1_TMP", "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/hdm1/"); os.makedirs(Z, exist_ok=True)
def holen(s, y, mo=None):
    zf = Z + f"{s}_{y}{'' if mo is None else f'_{mo:02d}'}.zip"
    if not (os.path.exists(zf) and os.path.getsize(zf) > 20000):
        page = f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{s}/{y}" + ("" if mo is None else f"/{mo}")
        for versuch in range(4):
            subprocess.run(["curl", "-s", "-c", Z + "ck.txt", "-b", Z + "ck.txt", "-o", Z + "p.html", "--max-time", "60", page])
            tk = re.search(r'id="tk" value="([^"]+)"', open(Z + "p.html", errors="ignore").read())
            if tk:
                dm = f"{y}" if mo is None else f"{y}{mo:02d}"
                subprocess.run(["curl", "-s", "-b", Z + "ck.txt", "-o", zf, "--max-time", "300", "-X", "POST", "https://www.histdata.com/get.php",
                                "-H", f"Referer: {page}", "-H", "Origin: https://www.histdata.com",
                                "-d", f"tk={tk.group(1)}&date={y}&datemonth={dm}&platform=ASCII&timeframe=M1&fxpair={s.upper()}"])
                if os.path.exists(zf) and os.path.getsize(zf) > 20000: break
            time.sleep(8 * (versuch + 1))
    try:
        with zipfile.ZipFile(zf) as z:
            x = pd.read_csv(z.open([n for n in z.namelist() if n.lower().endswith(".csv")][0]), sep=";", header=None, names=["dt", "o", "h", "l", "c", "v"], dtype={"dt": str})
    except Exception as e:
        print(s, y, mo, "FEHLT", type(e).__name__, flush=True); return None
    lab = pd.to_datetime(x.dt, format="%Y%m%d %H%M%S")
    t = histdata_echt_utc(((lab - pd.Timestamp("1970-01-01")) // pd.Timedelta("1ms")).to_numpy() + 5 * 3600 * 1000) // 1000
    time.sleep(2)
    return pd.DataFrame({"t": t.astype(np.int64), "o": x.o.values, "h": x.h.values, "l": x.l.values, "c": x.c.values})
for s in [a.lower() for a in sys.argv[1:]]:
    ziel = f"/home/user/ftmo-1/histdata_m1/{s.upper()}_1m/"; os.makedirs(ziel, exist_ok=True); n = 0
    for y in range(2013, 2027):
        if os.path.exists(ziel + f"{s.upper()}_1m_{y}.parquet") and y < 2026: continue
        teile = [holen(s, y)] if y < 2026 else [holen(s, 2026, m) for m in range(1, 12)]
        teile = [q for q in teile if q is not None and len(q)]
        if not teile: continue
        d = pd.concat(teile).drop_duplicates("t").sort_values("t").reset_index(drop=True); d.to_parquet(ziel + f"{s.upper()}_1m_{y}.parquet"); n += len(d)
        print(s, y, len(d), flush=True)
    print("FERTIG", s, n, flush=True)
