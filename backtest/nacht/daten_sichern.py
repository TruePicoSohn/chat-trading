# Packt Tick-Tagesdateien verlustfrei klein (Ganzzahlen + Differenzen + zstd) fuer die dauerhafte Ablage im Repo TruePicoSohn/BTC.
# Jede Datei wird nach dem Packen wieder entpackt und mit dem Original verglichen; bei Abweichung Abbruch.
# Aufruf: python nacht/daten_sichern.py QUELLORDNER ZIELORDNER
# Entpacken: lesen.py im Daten-Repo (gleiche Logik wie entpacke() hier).
import sys, os, glob, json, numpy as np, pandas as pd, pyarrow as pa, pyarrow.parquet as pq

def skala(x, max_dez=8):
    """Kleinste Zehnerpotenz, mit der alle Werte (bis auf float32-Rauschen) ganzzahlig werden."""
    x = np.asarray(x, dtype=np.float64)
    for d in range(max_dez + 1):
        s = 10 ** d; r = np.round(x * s)
        if np.all(np.abs(r - x * s) <= np.maximum(1e-6, np.abs(x * s) * 2e-7)): return d
    raise ValueError("keine passende Skala")

def packe(df):
    if "price" in df:   # Binance aggTrades: t, price, size, side
        dp, dq = skala(df.price), skala(df["size"])
        t = df.t.to_numpy(np.int64); p = np.round(df.price.to_numpy(np.float64) * 10 ** dp).astype(np.int64)
        q = np.round(df["size"].to_numpy(np.float64) * 10 ** dq).astype(np.int64)
        cols = {"dt": np.diff(t, prepend=t[:1]), "dp": np.diff(p, prepend=p[:1]), "q": q, "kauf": (df.side.to_numpy() == "B").astype(np.int8)}
        meta = {"art": "binance", "t0": int(t[0]), "p0": int(p[0]), "dez_p": dp, "dez_q": dq}
    elif "bv" not in df:   # HistData-Ticks: t (ms UTC), bid, ask (ohne Volumen)
        dp = max(skala(df.bid), skala(df.ask)); t = df.t.to_numpy(np.int64)
        b = np.round(df.bid.to_numpy(np.float64) * 10 ** dp).astype(np.int64); a = np.round(df.ask.to_numpy(np.float64) * 10 ** dp).astype(np.int64)
        cols = {"dt": np.diff(t, prepend=t[:1]), "db": np.diff(b, prepend=b[:1]), "spr": a - b}
        meta = {"art": "histdata", "t0": int(t[0]), "b0": int(b[0]), "dez_p": dp}
    else:               # Dukascopy: t, bid, ask, bv, av
        dp = max(skala(df.bid), skala(df.ask)); dv = max(skala(df.bv, 6), skala(df.av, 6))
        t = df.t.to_numpy(np.int64); b = np.round(df.bid.to_numpy(np.float64) * 10 ** dp).astype(np.int64)
        a = np.round(df.ask.to_numpy(np.float64) * 10 ** dp).astype(np.int64)
        cols = {"dt": np.diff(t, prepend=t[:1]), "db": np.diff(b, prepend=b[:1]), "spr": a - b,
                "bv": np.round(df.bv.to_numpy(np.float64) * 10 ** dv).astype(np.int64), "av": np.round(df.av.to_numpy(np.float64) * 10 ** dv).astype(np.int64)}
        meta = {"art": "dukascopy", "t0": int(t[0]), "b0": int(b[0]), "dez_p": dp, "dez_v": dv}
    for k in cols:   # kleinster passender Ganzzahltyp
        v = cols[k]; cols[k] = v.astype(np.int32) if len(v) == 0 or (v.min() >= -2**31 and v.max() < 2**31) else v
    tab = pa.table(cols).replace_schema_metadata({"pack": json.dumps(meta)})
    return tab

def entpacke(tab):
    meta = json.loads(tab.schema.metadata[b"pack"]); c = {k: tab.column(k).to_numpy().astype(np.int64) for k in tab.column_names}
    t = np.cumsum(c["dt"]); t[:] += meta["t0"] - (t[0] if len(t) else 0)
    if meta["art"] == "binance":
        p = np.cumsum(c["dp"]); p += meta["p0"] - (p[0] if len(p) else 0)
        return pd.DataFrame({"price": p / 10 ** meta["dez_p"], "size": c["q"] / 10 ** meta["dez_q"], "side": np.where(c["kauf"] == 1, "B", "A"), "t": t})
    b = np.cumsum(c["db"]); b += meta["b0"] - (b[0] if len(b) else 0)
    if meta["art"] == "histdata": return pd.DataFrame({"t": t, "bid": b / 10 ** meta["dez_p"], "ask": (b + c["spr"]) / 10 ** meta["dez_p"]})
    return pd.DataFrame({"t": t, "bid": b / 10 ** meta["dez_p"], "ask": (b + c["spr"]) / 10 ** meta["dez_p"],
                         "bv": c["bv"] / 10 ** meta["dez_v"], "av": c["av"] / 10 ** meta["dez_v"]})

def gleich(a, b):
    if len(a) != len(b): return False
    for k in a.columns:
        x, y = a[k].to_numpy(), b[k].to_numpy()
        if x.dtype.kind in "OUS" or y.dtype.kind in "OUS":
            if not np.array_equal(x.astype(str), y.astype(str)): return False
        elif not np.allclose(x.astype(np.float64), y.astype(np.float64), rtol=2e-7, atol=1e-9): return False
    return True

if __name__ == "__main__":
    quelle, ziel = sys.argv[1], sys.argv[2]; os.makedirs(ziel, exist_ok=True); n = alt = neu = 0
    for f in sorted(glob.glob(quelle + "/*.parquet")):
        out = os.path.join(ziel, os.path.basename(f))
        if os.path.exists(out): continue
        df = pd.read_parquet(f)
        if len(df) == 0: continue
        tab = packe(df); pq.write_table(tab, out, compression="zstd", compression_level=19)
        if not gleich(df.reset_index(drop=True), entpacke(pq.read_table(out))[df.columns]):
            os.remove(out); sys.exit(f"ABWEICHUNG in {f} - abgebrochen")
        n += 1; alt += os.path.getsize(f); neu += os.path.getsize(out)
    print(f"{quelle}: {n} Dateien gepackt und geprueft, {alt / 1e6:,.0f} MB -> {neu / 1e6:,.0f} MB", flush=True)
