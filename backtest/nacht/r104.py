# Runde 104: ECHTER Out-of-Sample-Test der Grundpaket-Regel auf HistData-CFD-Minutendaten 2016-01 .. 2021-09-23 (vor dem Futures-Datenzeitraum).
# 1) Umwandeln: CME-Handelszeiten (So 18:00 - Fr 17:00 NY, Pause 17-18), auf Futures-Tick runden, Handelstag ab 18:00, Markt "MGCD" usw.
# 2) Familie wie r103 (5 Sitzungen x Trend x Vortag x 2R/3R) + die konkreten Grundpaket-Zellen.
import sys, os, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import lib, markt
Z = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/histdata/"
fertig = []
for m in ("MGC", "MNQ", "ES", "MCL"):
    q = Z + f"{m}.parquet"
    if not os.path.exists(q): continue
    d = pd.read_parquet(q).drop_duplicates("t").sort_values("t"); tick = markt.SPEC[m][0]
    d = d[d.t < pd.Timestamp("2021-09-24", tz="UTC").timestamp()]           # nur VOR dem Futures-Datenzeitraum
    ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); wd = ny.dt.dayofweek; hr = ny.dt.hour
    ok = ~((wd == 5) | ((wd == 6) & (hr < 18)) | ((wd == 4) & (hr >= 17)) | (hr == 17)); d = d[ok.to_numpy()].copy()
    for x in "ohlc": d[x] = np.round(d[x] / tick) * tick
    d["v"] = np.maximum(np.round(d.v * 1000), 1).astype("int64"); d["sym"] = m + "D"
    nyd = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["tag"] = (nyd.dt.tz_localize(None) + pd.Timedelta(hours=6)).values.astype("datetime64[D]").astype("int64")
    d[["t", "o", "h", "l", "c", "v", "sym", "tag"]].reset_index(drop=True).to_parquet(lib.HIER + f"m1_{m}D.parquet"); fertig.append(m + "D")
    print(m + "D", len(d), pd.to_datetime(d.t.min(), unit="s"), "->", pd.to_datetime(d.t.max(), unit="s"), flush=True)
print("umgewandelt:", fertig)
