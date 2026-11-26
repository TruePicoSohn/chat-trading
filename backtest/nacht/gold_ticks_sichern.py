# Packt die HistData-XAUUSD-Ticks (Monats-Zips, Bid/Ask, EST ohne Sommerzeit) verlustfrei in UTC-Tagesdateien fuer das Daten-Repo TruePicoSohn/BTC
# (histdata/XAUUSD_ticks/JJJJ/JJJJ-MM-TT.parquet, Format "histdata" aus daten_sichern.py: t ms UTC, bid, ask). Jede Datei wird nach dem Schreiben
# wieder gelesen und mit dem Original verglichen (Abbruch bei Abweichung). Rohdaten unveraendert: keine Filter, keine Sortierung.
# Aufruf: python nacht/gold_ticks_sichern.py ZIPORDNER ZIELORDNER
import sys, os, glob, zipfile, numpy as np, pandas as pd, pyarrow.parquet as pq
sys.path.insert(0, "nacht"); from daten_sichern import packe, entpacke, gleich

def lies_zip(zf):
    with zipfile.ZipFile(zf) as z:
        n = [x for x in z.namelist() if x.endswith(".csv")][0]
        df = pd.read_csv(z.open(n), header=None, names=["dt", "bid", "ask", "v"], dtype={"dt": "S18"}, engine="c")
    d = np.frombuffer(df.dt.values.astype("S18").tobytes(), dtype=np.uint8).reshape(-1, 18).astype(np.int64) - 48
    num = lambda a, b: sum(d[:, k] * 10 ** (b - 1 - k) for k in range(a, b))
    uk, inv = np.unique(num(0, 8), return_inverse=True)
    tage = pd.to_datetime(uk.astype(str), format="%Y%m%d").values.astype("datetime64[D]").astype(np.int64)
    sek = num(9, 11) * 3600 + (d[:, 11] * 10 + d[:, 12]) * 60 + d[:, 13] * 10 + d[:, 14]
    t = (tage[inv] * 86400 + sek) * 1000 + d[:, 15] * 100 + d[:, 16] * 10 + d[:, 17] + 5 * 3600 * 1000   # EST -> UTC
    return pd.DataFrame({"t": t, "bid": df.bid.to_numpy(np.float64), "ask": df.ask.to_numpy(np.float64)})

if __name__ == "__main__":
    # Aufruf: QUELLE ZIEL [AB_DATUM JJJJ-MM-TT] [AB_ZIP JJJJ_MM]. Tage werden nach Zeitstempel (UTC-Tag) zugeordnet, innerhalb des Tages bleibt die Rohreihenfolge
    # (HistData hat ab 09/2026 kleine Ruecksprunge <= 1 s, auch ueber Mitternacht -> fruehere Fassung brach ab). Tage < AB_DATUM werden nicht geschrieben.
    quelle, ziel = sys.argv[1], sys.argv[2]; ab = int(pd.Timestamp(sys.argv[3]).value // 10**6 // 86400000) if len(sys.argv) > 3 else -1
    von = sys.argv[4] if len(sys.argv) > 4 else ""; rest = None; n = gross = 0
    def schreibe(D):
        global n, gross
        tag = pd.to_datetime(D.t.iloc[0] // 86400000, unit="D"); ordner = os.path.join(ziel, f"{tag.year}"); os.makedirs(ordner, exist_ok=True)
        out = os.path.join(ordner, f"{tag:%Y-%m-%d}.parquet"); D = D.reset_index(drop=True)
        if os.path.exists(out): sys.exit(f"Tag doppelt: {out}")
        pq.write_table(packe(D), out, compression="zstd", compression_level=19)
        if not gleich(D, entpacke(pq.read_table(out))[D.columns]): os.remove(out); sys.exit(f"ABWEICHUNG {out}")
        n += 1; gross += os.path.getsize(out)
    for zf in sorted(glob.glob(os.path.join(quelle, "xauusd_*.zip"))):
        if os.path.basename(zf)[7:14] < von: continue
        D = lies_zip(zf)
        if rest is not None: D = pd.concat([rest, D], ignore_index=True)
        tag = D.t.to_numpy() // 86400000; letzter = tag.max()
        o = np.argsort(tag, kind="stable"); D = D.iloc[o].reset_index(drop=True); tag = tag[o]
        if rest is not None: assert tag[0] >= rest_tag, f"Tick eines schon geschriebenen Tages in {zf}"
        grenzen = np.flatnonzero(np.r_[True, tag[1:] != tag[:-1]]); enden = np.r_[grenzen[1:], len(D)]
        for g0, g1 in zip(grenzen[:-1], enden[:-1]):
            if tag[g0] >= ab: schreibe(D.iloc[g0:g1])
        rest = D.iloc[grenzen[-1]:]; rest_tag = letzter
        print(os.path.basename(zf), f"{n} Tage, {gross / 1e6:,.0f} MB", flush=True)
    if rest is not None and len(rest) and rest_tag >= ab: schreibe(rest)
    print(f"FERTIG: {n} Tagesdateien, {gross / 1e6:,.0f} MB", flush=True)
