# Databento-Minutenkerzen (ohlcv-1m) -> je Jahr parquet im Datenrepo (databento/<NAME>_1m/<NAME>_1m_<JJJJ>.parquet, nur Einzelkontrakte, keine Spreads)
# und lokal daten/<name>_1m_db.parquet = Hauptkontrakt je Handelstag (18:00-17:00 NY) nach Volumen.
# Aufruf: python3 nacht/db_minuten.py DBN_DATEI NAME   (kein Schluessel noetig - liest die heruntergeladene Datei)
import sys, os, numpy as np, pandas as pd, databento as db
src, name = sys.argv[1], sys.argv[2]; repo = "/home/user/btc"
df = db.DBNStore.from_file(src).to_df(map_symbols=True).reset_index()
df = df[["ts_event", "open", "high", "low", "close", "volume", "symbol", "instrument_id"]]
df = df[~df.symbol.astype(str).str.contains("-| ", regex=True)].copy()
df["t"] = (df.ts_event - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta("1s")
df = df.rename(columns={"open": "o", "high": "h", "low": "l", "close": "c", "volume": "v", "symbol": "sym", "instrument_id": "inst"}).drop(columns="ts_event")
if df.sym.nunique() == 1: df["sym"] = df.inst.astype(str)        # continuous (v.0): Kontrakt ueber instrument_id erkennen
print(name, len(df), "Zeilen, Kontrakte", df.sym.nunique(), pd.to_datetime(df.t.min(), unit="s"), "..", pd.to_datetime(df.t.max(), unit="s"))
jahr = pd.to_datetime(df.t, unit="s").dt.year
os.makedirs(f"{repo}/databento/{name}_1m", exist_ok=True)
for j, g in df.groupby(jahr):
    p = f"{repo}/databento/{name}_1m/{name}_1m_{j}.parquet"; g.reset_index(drop=True).to_parquet(p, compression="zstd", compression_level=19)
    print(" ", j, len(g), f"{os.path.getsize(p) / 1e6:.1f} MB")
ny = pd.to_datetime(df.t, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
df["tag"] = (ny + pd.Timedelta(hours=6)).dt.normalize()          # Handelstag beginnt 18:00 NY
front = df.groupby(["tag", "sym"]).v.sum().reset_index().sort_values("v").groupby("tag").tail(1)[["tag", "sym"]]
F = df.merge(front, on=["tag", "sym"]).sort_values("t").drop_duplicates("t").drop(columns="tag").reset_index(drop=True)
F.to_parquet(f"daten/{name.lower()}_1m_db.parquet"); print("Hauptkontrakt-Reihe:", len(F), "Minuten, Kontraktwechsel", int((F.sym != F.sym.shift()).sum() - 1))

# ---- Rueckwaerts-Anpassung an Kontraktwechseln (Panama): Differenz neuer minus alter Kontrakt in DERSELBEN Minute (letzte Minute des alten)
alle = df.set_index(["sym", "t"]).c
w = np.flatnonzero(F.sym.to_numpy()[1:] != F.sym.to_numpy()[:-1]) + 1
adj = np.zeros(len(F)); log = []
for i in w:
    alt, neu, tp = F.sym[i - 1], F.sym[i], F.t[i - 1]
    kand = alle.loc[neu] if neu in alle.index.get_level_values(0) else None
    diff = None
    if kand is not None:
        vor = kand[(kand.index <= tp) & (kand.index > tp - 3600)]
        if len(vor): diff = vor.iloc[-1] - F.c[i - 1] if vor.index[-1] == tp else vor.iloc[-1] - alle.loc[alt].asof(vor.index[-1]) if hasattr(alle.loc[alt], "asof") else None
    if diff is None: diff = F.o[i] - F.c[i - 1]
    adj[:i] += diff; log.append((pd.to_datetime(F.t[i], unit="s").date(), alt, neu, round(float(diff), 2)))
for k in ("o", "h", "l", "c"): F[k + "_adj"] = F[k] + adj
F.to_parquet(f"daten/{name.lower()}_1m_db.parquet")
print("Kontraktwechsel (Datum, alt, neu, Differenz Pkt):", log[:6], "...", log[-3:])
