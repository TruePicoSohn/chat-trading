# Tick-Basis (Nutzer 25.11.: "da du ueber 200 Tage Tickdaten hast, benutze erst mal die, bis ich sage, dass wir OHLCV benutzen").
# Baut aus den echten MNQ-Trades (Databento, Frontkontrakt je Tag) 1-Minuten-Kerzen MIT Orderflow: o, h, l, c, v, Kaeufer-Volumen (Aggressor B), Grossauftraege >= 10 (vbg/vag),
# Verkaeufer-Volumen (Aggressor A), Anzahl Trades, Kontrakt. Ergebnis: daten/tick_1m.parquet (lokal, gitignored).
# Kontrollrechnung: Vergleich mit den Databento-1-Min-Kerzen (roh) derselben Minuten.
import sys, glob, os, time; sys.path.insert(0, "/home/user/btc")
import numpy as np, pandas as pd
from lesen import lies
TICKDIR = "/home/user/btc/databento/MNQ_trades"; ZIEL = "daten/tick_1m.parquet"

def tick_dateien():
    return {os.path.basename(f)[:10]: f for f in sorted(glob.glob(f"{TICKDIR}/*/*.parquet"))}

def minuten_aus_ticks(d):
    t = d.t.to_numpy(np.int64); p = d.price.to_numpy(np.float64); q = d["size"].to_numpy(np.float64); s = d.side.to_numpy()
    m = t // 60_000_000_000; st = np.flatnonzero(np.r_[True, m[1:] != m[:-1]]); en = np.r_[st[1:], len(m)] - 1
    vb = np.where(s == "B", q, 0.0); va = np.where(s == "A", q, 0.0); gross = q >= 10                 # Grossauftraege: >= 10 Kontrakte je Trade
    return pd.DataFrame({"t": m[st] * 60, "o": p[st], "h": np.maximum.reduceat(p, st), "l": np.minimum.reduceat(p, st), "c": p[en],
                         "v": np.add.reduceat(q, st), "vb": np.add.reduceat(vb, st), "va": np.add.reduceat(va, st), "n": np.diff(np.r_[st, len(m)]),
                         "vbg": np.add.reduceat(np.where(gross, vb, 0.0), st), "vag": np.add.reduceat(np.where(gross, va, 0.0), st),
                         "inst": d.inst.to_numpy(np.int64)[st]})

if __name__ == "__main__":
    t0 = time.time(); T = []
    for k, (tag, f) in enumerate(tick_dateien().items()):
        T.append(minuten_aus_ticks(lies(f)))
        if k % 50 == 0: print(f"  {k} Tage ({time.time() - t0:.0f}s)", flush=True)
    K = pd.concat(T).sort_values("t").drop_duplicates("t", keep="last").reset_index(drop=True); K.to_parquet(ZIEL)
    print(f"{len(K)} Minuten aus {len(T)} Tick-Tagen -> {ZIEL} ({time.time() - t0:.0f}s)")
    # Kontrolle gegen Databento-Minuten (roh)
    M = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "o", "h", "l", "c", "v", "inst"]); X = K.merge(M, on="t", suffixes=("", "_db"))
    gleich_k = X.inst == X.inst_db; Y = X[gleich_k]
    for c in "ohlc": print(f"  {c}: identisch {100 * np.isclose(Y[c], Y[c + '_db']).mean():.2f} %", end="")
    print(f"\n  Volumen identisch {100 * np.isclose(Y.v, Y.v_db).mean():.2f} % | gemeinsame Minuten {len(X)} (gleicher Kontrakt {gleich_k.mean() * 100:.1f} %) | "
          f"nur in Ticks {len(K) - len(X)} | Orderflow-Anteil mit Seite {100 * (K.vb + K.va).sum() / K.v.sum():.1f} %")
