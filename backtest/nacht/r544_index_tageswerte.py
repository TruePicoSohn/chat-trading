# Runde 544a: Tages-Eroeffnung/-Schluss der Kassasitzung aus HistData-TICKS fuer weitere Indizes (CFD-Kurse, Bid/Ask-Mitte), Zips danach loeschen.
# DAX (grxeur) 09:00-17:30 Frankfurt, FTSE (ukxgbp) 08:00-16:30 London, Nikkei (jpxjpy) 09:00-15:00 Tokio. Zeitstempel HistData = New-York-Ortszeit.
# Aufruf: python nacht/r544_index_tageswerte.py SYM VONJAHR BISJAHR  -> daten/index_tage_<SYM>.csv (Datum, o, c, h, l)
import sys, os, glob, zipfile, subprocess, numpy as np, pandas as pd
sym, j0, j1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
TZ = {"grxeur": ("Europe/Berlin", 540, 1050), "ukxgbp": ("Europe/London", 480, 990), "jpxjpy": ("Asia/Tokyo", 540, 900)}[sym]
ziel = f"daten/index_tage_{sym}.csv"; alt = pd.read_csv(ziel, index_col=0) if os.path.exists(ziel) else None; teile = [alt] if alt is not None else []
for j in range(j0, j1 + 1):
    bis = f"{j}12" if j < 2026 else "202610"
    subprocess.run([sys.executable, "nacht/dl_histdata_ticks.py", sym, f"{j}01", bis], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for zf in sorted(glob.glob(f"daten/histdata_ticks/zip/{sym}_{j}_*.zip")):
        with zipfile.ZipFile(zf) as z:
            x = pd.read_csv(z.open([n for n in z.namelist() if n.endswith(".csv")][0]), header=None, names=["dt", "bid", "ask", "v"], dtype={"dt": str})
        t = pd.to_datetime(x.dt, format="%Y%m%d %H%M%S%f").dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
        ok = t.notna().to_numpy(); x, t = x[ok], t[ok].dt.tz_convert(TZ[0]); p = ((x.bid + x.ask) / 2).to_numpy()
        mi = (t.dt.hour * 60 + t.dt.minute).to_numpy(); m = (mi >= TZ[1]) & (mi < TZ[2])
        df = pd.DataFrame({"d": t.dt.strftime("%Y-%m-%d").to_numpy()[m], "p": p[m]})
        if len(df): teile.append(df.groupby("d").p.agg(o="first", c="last", h="max", l="min"))
        os.remove(zf)
    print(sym, j, "fertig", flush=True)
D = pd.concat(teile); D = D[~D.index.duplicated(keep="last")].sort_index(); D.to_csv(ziel); print(sym, len(D), "Tage", D.index[0], "..", D.index[-1])
