# Laedt Binance-Spot BTCUSDT 1-Sekunden-Kerzen (von der Boerse aus allen Trades gebildet: OHLC, Volumen, Kaeufer-Volumen, Anzahl Trades) monatsweise
# und speichert je Jahr kompakt als daten/hf/BTCK<JJ>_1s.parquet (Index = Unix-Sekunde; o h l c float32 ... vb = Kaeufer-Aggressor-Volumen, vs = Verkaeufer).
# Aufruf: python nacht/dl_btc_1s.py VONJAHR BISJAHR
# FEHLER BEHOBEN (20.11.): DataFrame aus Series + neuem Index richtete nach altem Index aus -> alles NaN. Jetzt .to_numpy(); 4 Monate parallel.
import sys, io, os, zipfile, urllib.request, numpy as np, pandas as pd, datetime as dt
from concurrent.futures import ThreadPoolExecutor
j0, j1 = int(sys.argv[1]), int(sys.argv[2]); os.makedirs("daten/hf", exist_ok=True)

def monat(jm):
    j, m = jm
    url = f"https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1s/BTCUSDT-1s-{j}-{m:02d}.zip"
    for versuch in range(4):
        try:
            roh = urllib.request.urlopen(url, timeout=600).read(); break
        except Exception as e:
            err = e
    else:
        print(j, m, "fehlt", err, flush=True); return None
    with zipfile.ZipFile(io.BytesIO(roh)) as z:
        x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 5, 8, 9], names=["t", "o", "h", "l", "c", "v", "n", "vb"])
    t = x.t.to_numpy(np.int64); t = np.where(t > 1e14, t // 1_000_000, t // 1000)      # ab 2025 Mikrosekunden
    f = lambda c: x[c].to_numpy(np.float32)
    d = pd.DataFrame({"o": f("o"), "h": f("h"), "l": f("l"), "c": f("c"), "vb": f("vb"), "vs": (x.v - x.vb).to_numpy(np.float32),
                      "n": x.n.to_numpy(np.int32)}, index=pd.Index(t, name="s"))
    print(j, m, len(d), "Sekunden, NaN-Anteil", round(float(np.isnan(d.c.to_numpy()).mean()), 4), flush=True)
    return d

for j in range(j0, j1 + 1):
    ziel = f"daten/hf/BTCK{j % 100:02d}_1s.parquet"
    if os.path.exists(ziel): print(ziel, "vorhanden"); continue
    mon = [(j, m) for m in range(1, 13) if dt.date(j, m, 1) < dt.date.today().replace(day=1)]
    with ThreadPoolExecutor(4) as ex:
        teile = [d for d in ex.map(monat, mon) if d is not None]
    if teile:
        D = pd.concat(teile); D = D[~D.index.duplicated()].sort_index(); D["mb"] = np.float32(0); D["ms"] = np.float32(0)
        assert D.c.notna().mean() > 0.99, "zu viele NaN"
        D.to_parquet(ziel); print(ziel, len(D), D.c.iloc[0], D.c.iloc[-1], flush=True)
