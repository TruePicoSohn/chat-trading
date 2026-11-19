# Laedt HistData.com 1-Minuten-Kerzen (kostenlos; Zeit = NY-Ortszeit OHNE Sommerzeit laut Doku = EST fest, in r104 als NY MIT Sommerzeit geprueft)
# Jahresdateien vor dem laufenden Jahr, laufendes Jahr monatsweise. Ergebnis: daten/histdata/<SYM>.parquet (t = Unix-Sekunden UTC, o h l c).
# Aufruf: python nacht/histdata_laden2.py VONJAHR BISJAHR SYM [SYM ...]   (SYM z. B. xauusd nsxusd spxusd eurusd xagusd)
import sys, subprocess, re, time, os, zipfile, pandas as pd, numpy as np, datetime as dt
von, bis, syms = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3:]
Z = "daten/histdata/"; os.makedirs(Z + "zip", exist_ok=True); heute = dt.date.today()

def hole(s, jahr, monat=None):
    zf = Z + f"zip/{s}_{jahr}" + ("" if monat is None else f"_{monat:02d}") + ".zip"
    if os.path.exists(zf) and os.path.getsize(zf) > 20000: return zf
    page = f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{s}/{jahr}" + ("" if monat is None else f"/{monat}")
    for _ in range(3):
        subprocess.run(["curl", "-s", "-c", Z + "ck.txt", "-o", Z + "p.html", "--max-time", "60", page])
        tk = re.search(r'id="tk" value="([^"]+)"', open(Z + "p.html", errors="ignore").read())
        if tk:
            dm = str(jahr) if monat is None else f"{jahr}{monat:02d}"
            subprocess.run(["curl", "-s", "-b", Z + "ck.txt", "-o", zf, "--max-time", "300", "-X", "POST", "https://www.histdata.com/get.php",
                            "-H", f"Referer: {page}", "-d", f"tk={tk.group(1)}&date={jahr}&datemonth={dm}&platform=ASCII&timeframe=M1&fxpair={s.upper()}"])
            if os.path.exists(zf) and os.path.getsize(zf) > 20000: return zf
        time.sleep(5)
    if os.path.exists(zf): os.remove(zf)
    return None

def lies(zf):
    with zipfile.ZipFile(zf) as z:
        x = pd.read_csv(z.open([n for n in z.namelist() if n.endswith(".csv")][0]), sep=";", header=None, names=["dt", "o", "h", "l", "c", "v"])
    lokal = pd.to_datetime(x.dt, format="%Y%m%d %H%M%S")
    t = lokal.dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC")   # wie r104 geprueft (NY mit Sommerzeit)
    ok = t.notna().to_numpy(); x, t = x[ok], t[ok]
    sek = ((t - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).to_numpy().astype(np.int64)   # KORREKTUR: einheitenunabhaengig
    return pd.DataFrame({"t": sek, "o": x.o.to_numpy(), "h": x.h.to_numpy(), "l": x.l.to_numpy(), "c": x.c.to_numpy()})

for s in syms:
    teile = []
    for j in range(von, bis + 1):
        if j < heute.year:
            zf = hole(s, j); print(s, j, "ok" if zf else "FEHLT", flush=True); teile += [lies(zf)] if zf else []
        else:
            for m in range(1, heute.month + 1):
                zf = hole(s, j, m); print(s, j, m, "ok" if zf else "FEHLT", flush=True); teile += [lies(zf)] if zf else []
        time.sleep(2)
    if teile:
        d = pd.concat(teile).drop_duplicates("t").sort_values("t").reset_index(drop=True); d.to_parquet(Z + f"{s.upper()}.parquet")
        print("fertig", s, len(d), pd.to_datetime(d.t.iloc[0], unit="s"), "..", pd.to_datetime(d.t.iloc[-1], unit="s"), flush=True)
