#!/usr/bin/env python3
# r787a: Devisen-Tagesschluesse 17:00 NY 2000-2026. 2000-2012 aus HistData M1 (Zip nur voruebergehend, danach geloescht), 2013-26 aus ftmo-1.
# Ausgabe: backtest/daten/fx_tage_2000_2026.csv (Datum, je Paar Schlusskurs). Aufruf aus chat-trading/.
import os, re, sys, time, glob, zipfile, subprocess
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/btc"); from lesen import histdata_echt_utc
Z = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/hdm1c/"; os.makedirs(Z, exist_ok=True)
PAARE = ["EURUSD", "GBPUSD", "AUDUSD", "NZDUSD", "USDJPY", "USDCHF", "USDCAD"]
def m1_jahr(s, y):
    zf = Z + f"{s}_{y}.zip"; page = f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{s.lower()}/{y}"
    for v in range(4):
        subprocess.run(["curl", "-s", "-c", Z + "ck.txt", "-b", Z + "ck.txt", "-o", Z + "p.html", "--max-time", "60", page])
        tk = re.search(r'id="tk" value="([^"]+)"', open(Z + "p.html", errors="ignore").read())
        if tk:
            subprocess.run(["curl", "-s", "-b", Z + "ck.txt", "-o", zf, "--max-time", "300", "-X", "POST", "https://www.histdata.com/get.php", "-H", f"Referer: {page}",
                            "-H", "Origin: https://www.histdata.com", "-d", f"tk={tk.group(1)}&date={y}&datemonth={y}&platform=ASCII&timeframe=M1&fxpair={s}"])
            if os.path.exists(zf) and os.path.getsize(zf) > 20000: break
        time.sleep(8 * (v + 1))
    try:
        with zipfile.ZipFile(zf) as z:
            x = pd.read_csv(z.open([n for n in z.namelist() if n.lower().endswith(".csv")][0]), sep=";", header=None, names=["dt", "o", "h", "l", "c", "v"], dtype={"dt": str})
    except Exception as e:
        print(s, y, "FEHLT", type(e).__name__, flush=True); return None
    finally:
        if os.path.exists(zf): os.remove(zf)
    lab = pd.to_datetime(x.dt, format="%Y%m%d %H%M%S")
    t = histdata_echt_utc(((lab - pd.Timestamp("1970-01-01")) // pd.Timedelta("1ms")).to_numpy() + 5 * 3600 * 1000) // 1000
    time.sleep(2); return t.astype(np.int64), x.c.values.astype(float)
def schluss(t, c, tage):
    zs = ((pd.DatetimeIndex([pd.Timestamp(d.date()).replace(hour=17) for d in tage]).tz_localize("America/New_York") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values
    i = np.searchsorted(t + 60, zs, "right") - 1; i2 = np.maximum(i, 0)
    return np.where((i >= 0) & (zs - (t[i2] + 60) <= 1800), c[i2], np.nan)
TAGE = pd.bdate_range("2000-01-03", "2026-10-30"); OUT = {}
for s in PAARE:
    teile = []
    for y in range(2000, 2013):
        r = m1_jahr(s, y)
        if r is not None: teile.append(r); print(s, y, len(r[0]), flush=True)
    fs = sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{s}_1m/*.parquet")) or sorted(glob.glob(f"/home/user/btc/histdata/{s}_1m/*.parquet"))
    d = pd.concat([pd.read_parquet(f, columns=["t", "c"]) for f in fs]); teile.append((d.t.values.astype(np.int64), d.c.values.astype(float)))
    t = np.concatenate([a for a, b in teile]); c = np.concatenate([b for a, b in teile]); o = np.argsort(t, kind="stable"); t, c = t[o], c[o]
    OUT[s] = schluss(t, c, TAGE); print("FERTIG", s, int(np.isfinite(OUT[s]).sum()), "Tage", flush=True)
pd.DataFrame(OUT, index=TAGE).rename_axis("datum").to_csv("backtest/daten/fx_tage_2000_2026.csv")
print("GESPEICHERT")
