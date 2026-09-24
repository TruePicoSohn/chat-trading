# Laedt jede Tagesdatei, behaelt den Hauptkontrakt (meistes Volumen) und
# speichert die Ticks kompakt als npz. Rohdatei wird danach geloescht.
import json, os, subprocess, sys, io
import numpy as np, pandas as pd, zstandard
from concurrent.futures import ThreadPoolExecutor
KEY = os.environ["DBK"]
files = [f for f in json.load(open("files.json")) if f["filename"].endswith(".trades.csv.zst")]
def job(f):
    name = f["filename"]; tag = name.split("-")[2].split(".")[0]
    out = f"ticks/{tag}.npz"
    if os.path.exists(out): return tag, "schon da"
    raw = f"raw/{name}"
    for versuch in range(4):
        r = subprocess.run(["curl", "-sS", "-L", "-u", KEY + ":", "-o", raw, f["urls"]["https"]], capture_output=True)
        if r.returncode == 0 and os.path.getsize(raw) == f["size"]: break
    else:
        return tag, "download fehlgeschlagen"
    with open(raw, "rb") as fh:
        df = pd.read_csv(io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(fh)),
                         usecols=["ts_event", "side", "price", "size", "symbol"])
    os.remove(raw)
    df = df[~df["symbol"].str.contains("-")]            # Spreads raus
    if df.empty: return tag, "leer"
    front = df.groupby("symbol")["size"].sum().idxmax()
    d = df[df["symbol"] == front]
    ts = pd.to_datetime(d["ts_event"]).astype("int64").to_numpy()
    side = np.where(d["side"].to_numpy() == "B", 1, np.where(d["side"].to_numpy() == "A", -1, 0)).astype(np.int8)
    np.savez_compressed(out, ts=ts, price=d["price"].to_numpy(np.float64), size=d["size"].to_numpy(np.int32),
                        side=side, symbol=np.array(front))
    return tag, f"{front} {len(d)} Trades"
with ThreadPoolExecutor(4) as ex:
    for tag, msg in ex.map(job, files):
        print(tag, msg, flush=True)
print("FERTIG", flush=True)
