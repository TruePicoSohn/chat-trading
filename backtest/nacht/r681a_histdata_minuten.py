# r681a: HistData-Ticks (kostenlos, Bid/Ask) monatsweise laden -> 1-Min-Kerzen (Mitte) mit korrigierter Zeit (lesen.histdata_echt_utc, Lektion 203)
# -> daten/hd_<sym>_1m.parquet (t = UTC-Sekunde, o h l c, n Ticks, sp Median-Spread). Zip wird nach der Umwandlung geloescht (Speicherplatz).
# Aufruf: python3 nacht/r681a_histdata_minuten.py SYM VON_JJJJMM BIS_JJJJMM [TEIL]  (TEIL z. B. _b -> eigene Datei, fuer parallele Abschnitte)
import sys, os, re, time, zipfile, subprocess, io
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/btc"); from lesen import histdata_echt_utc
sym, von, bis = sys.argv[1].lower(), int(sys.argv[2]), int(sys.argv[3]); teil = sys.argv[4] if len(sys.argv) > 4 else ""
Z = f"daten/hd_tmp_{sym}{teil}/"; os.makedirs(Z, exist_ok=True)
ziel = f"daten/hd_{sym}{teil}_1m.parquet"; teile = [pd.read_parquet(ziel)] if os.path.exists(ziel) else []
_mz = pd.to_datetime(teile[0].t, unit="s").dt.strftime("%Y%m").astype(int).value_counts() if teile else pd.Series(dtype=int)
fertig = set(_mz[_mz > 10000].index)                                  # nur Monate mit genug Minuten (Monatsdateien reichen ein paar Stunden in den Folgemonat)


def lade(j, m):
    zf = Z + f"{sym}_{j}_{m:02d}.zip"; page = f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/tick-data-quotes/{sym}/{j}/{m}"
    for versuch in range(4):
        subprocess.run(["curl", "-s", "-c", Z + "ck.txt", "-b", Z + "ck.txt", "-o", Z + "p.html", "--max-time", "60", page])
        tk = re.search(r'id="tk" value="([^"]+)"', open(Z + "p.html", errors="ignore").read())
        if tk:
            subprocess.run(["curl", "-s", "-b", Z + "ck.txt", "-o", zf, "--max-time", "900", "-X", "POST", "https://www.histdata.com/get.php", "-H", f"Referer: {page}",
                            "-H", "Origin: https://www.histdata.com", "-d", f"tk={tk.group(1)}&date={j}&datemonth={j}{m:02d}&platform=ASCII&timeframe=T&fxpair={sym.upper()}"])
            if os.path.exists(zf) and os.path.getsize(zf) > 100_000: return zf
        time.sleep(10 * (versuch + 1))
    return None


j, m = von // 100, von % 100
while j * 100 + m <= bis:
    if j * 100 + m not in fertig:
        zf = lade(j, m)
        if zf is None: print(sym, j, m, "FEHLT", flush=True)
        else:
            z = zipfile.ZipFile(zf); f = [n for n in z.namelist() if n.lower().endswith(".csv")][0]
            d = pd.read_csv(z.open(f), header=None, usecols=[0, 1, 2], names=["ts", "bid", "ask"], dtype={"ts": str})
            lab = pd.to_datetime(d.ts.str[:15], format="%Y%m%d %H%M%S")                   # Etikett (Sekunden genuegen fuer 1-Min-Kerzen)
            t_ms = ((lab - pd.Timestamp("1970-01-01")) // pd.Timedelta("1ms")).to_numpy() + 5 * 3600 * 1000      # wie gespeichert: Etikett + 5 h
            t = histdata_echt_utc(t_ms) // 1000; mid = (d.bid.to_numpy() + d.ask.to_numpy()) / 2; sp = d.ask.to_numpy() - d.bid.to_numpy()
            k = pd.DataFrame({"mi": t // 60 * 60, "p": mid, "sp": sp}).groupby("mi")
            K = pd.DataFrame({"t": k.p.first().index.values, "o": k.p.first().values, "h": k.p.max().values, "l": k.p.min().values, "c": k.p.last().values,
                              "n": k.p.size().values, "sp": k.sp.median().values})
            teile.append(K); os.remove(zf); print(sym, j, m, f"ok {len(d):,} Ticks -> {len(K):,} Minuten", flush=True)
            if len(teile) % 6 == 0: pd.concat(teile).sort_values("t").drop_duplicates("t").to_parquet(ziel, index=False)
        time.sleep(3)
    m += 1
    if m == 13: j, m = j + 1, 1
A = pd.concat(teile).sort_values("t").drop_duplicates("t").reset_index(drop=True); A.to_parquet(ziel, index=False)
print("FERTIG", sym, len(A), pd.to_datetime(A.t.min(), unit="s"), "..", pd.to_datetime(A.t.max(), unit="s"), flush=True)
