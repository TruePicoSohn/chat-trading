# r633: Gold XAUUSD - 5-Sekunden-Raster aus ALLEN Ticks (HistData Bid/Ask, Datenrepo histdata/XAUUSD_ticks, 2021-01..2026-11) + Marktbild.
# Raster: je 5 s mit mindestens einem Tick: Bid o/h/l/c, Ask o/h/l/c, Anzahl Ticks; Zeit = Beginn des 5-s-Fensters (UTC, Sekunden).
# Marktbild (nur beschreibend, keine Strategie-Auswahl): je NY-Stunde Volatilitaet, Spread, Drift je Jahr; Wochentag; Sitzungs-Renditen (Asien/London/NY/Abend);
# Fortsetzung vs. Umkehr nach grossen 15/60-Min-Bewegungen; Asien-Range und London-Eroeffnung. Entwicklung 2021-23 / Test 2024-26 getrennt ausgewiesen.
import sys, os, glob, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "/home/user/btc")
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from lesen import lies
CACHE = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/gold5s.npz"

def tag5(f):
    d = lies(f); t = d.t.to_numpy() // 1000; b = d.bid.to_numpy(); a = d.ask.to_numpy()
    o = np.argsort(t, kind="stable"); t, b, a = t[o], b[o], a[o]; k = t // 5 * 5
    u, st = np.unique(k, return_index=True); en = np.r_[st[1:], len(k)] - 1
    return np.c_[u, b[st], np.maximum.reduceat(b, st), np.minimum.reduceat(b, st), b[en], a[st], np.maximum.reduceat(a, st), np.minimum.reduceat(a, st), a[en], np.diff(np.r_[st, len(k)])]

def baue():
    fs = sorted(glob.glob("/home/user/btc/histdata/XAUUSD_ticks/*/*.parquet"))
    with ProcessPoolExecutor(4) as ex: teile = list(ex.map(tag5, fs, chunksize=8))
    X = np.concatenate(teile); X = X[np.argsort(X[:, 0], kind="stable")]
    np.savez(CACHE, t=X[:, 0].astype(np.int64), q=X[:, 1:9].astype(np.float32), n=X[:, 9].astype(np.int32))

def lade():
    if not os.path.exists(CACHE): baue()
    Z = np.load(CACHE); return Z["t"], Z["q"], Z["n"]

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 200)
    t, q, n = lade(); print(f"5-s-Raster: {len(t):,} Zeilen, {pd.to_datetime(t[0], unit='s')} .. {pd.to_datetime(t[-1], unit='s')}, Ticks {n.sum():,}", flush=True)
    mid = (q[:, 3] + q[:, 7]) / 2; spr = q[:, 7] - q[:, 3]
    # 1-Min-Mitte (Schluss) aus dem Raster
    m = t // 60; u, st = np.unique(m, return_index=True); en = np.r_[st[1:], len(m)] - 1
    M = pd.DataFrame({"c": mid[en], "spr": spr[en]}, index=pd.to_datetime(u * 60, unit="s", utc=True))
    M["ny"] = M.index.tz_convert("America/New_York"); M["h"] = M.ny.dt.hour; M["j"] = M.ny.dt.year; M["wt"] = M.ny.dt.weekday
    M["r"] = np.log(M.c).diff() * 1e4; M.loc[M.index.to_series().diff() > pd.Timedelta("10min"), "r"] = np.nan
    M["blk"] = np.where(M.j <= 2023, "E 21-23", "T 24-26")
    print("\nJe NY-Stunde: mittlere |1-Min-Rendite| Bp, Spread $, Summe Drift Bp je Stunde und Tag (Mittel), getrennt Entwicklung/Test")
    G = M.groupby(["h", "blk"]).agg(vol=("r", lambda x: x.abs().mean()), spr=("spr", "median"), drift=("r", "mean"), n=("r", "count"))
    G["drift_h"] = G.drift * 60; print(G[["vol", "spr", "drift_h"]].unstack().round(2).to_string())
    # Sitzungen (NY-Zeit): Asien 18-02, London 02-08, NY-Vormittag 08-12, NY-Nachmittag 12-17
    def sitz(h): return np.select([(h >= 18) | (h < 2), (h >= 2) & (h < 8), (h >= 8) & (h < 12), (h >= 12) & (h < 17)], ["Asien 18-02", "London 02-08", "NY 08-12", "NY 12-17"], "Pause")
    M["sitz"] = sitz(M.h)
    print("\nSitzungs-Drift: Summe Bp je Jahr (log), alle Minuten")
    print(M.groupby(["j", "sitz"]).r.sum().unstack().round(0).to_string())
    print("\nWochentag (NY-Datum, 18-Uhr-Tag): Summe Bp je Jahr")
    M["handelstag"] = (M.ny + pd.Timedelta(hours=6)).dt.weekday
    print(M.groupby(["j", "handelstag"]).r.sum().unstack().round(0).to_string())
    # Fortsetzung/Umkehr nach grossen Bewegungen: 15- und 60-Min-Rendite, z gegen 30-Tage-Std; Folgerendite 15/60 Min
    c = M.c.to_numpy(); lc = np.log(c); idx = (u * 60).astype(np.int64); z = []   # Sekunden direkt (asi8 haengt von der Aufloesung ab - Pandas-Falle)
    for w in (15, 60):
        rv = pd.Series(M.r.to_numpy()).rolling(43200, min_periods=20000).std().shift(1).to_numpy() * np.sqrt(w)
        past = np.full(len(c), np.nan); ok = np.r_[np.zeros(w, bool), (idx[w:] - idx[:-w]) == 60 * w]; past[ok] = (lc[w:][ok[w:]] - lc[:-w][ok[w:]]) * 1e4
        zz = past / rv
        for hf in (15, 60):
            fut = np.full(len(c), np.nan); ok2 = np.r_[(idx[hf:] - idx[:-hf]) == 60 * hf, np.zeros(hf, bool)]; fut[ok2] = (lc[hf:][ok2[:-hf]] - lc[:-hf][ok2[:-hf]]) * 1e4
            for blk in ("E 21-23", "T 24-26"):
                bm = (M.blk == blk).to_numpy()
                for nm, cond in (("z>=3", zz >= 3), ("z<=-3", zz <= -3), ("z>=2", zz >= 2), ("z<=-2", zz <= -2)):
                    k = bm & cond & np.isfinite(fut)
                    z.append(dict(Bewegung=f"{w} Min", Folge=f"{hf} Min", Block=blk, Fall=nm, N=int(k.sum()), Folge_Bp=round(np.nanmean(fut[k]), 2) if k.any() else np.nan,
                                  Spread_Bp=round(np.nanmean(M.spr.to_numpy()[k] / c[k] * 1e4), 2) if k.any() else np.nan))
    Z = pd.DataFrame(z); print("\nNach grossen Bewegungen (z gegen 30-Tage-Std): mittlere Folgerendite Bp (positiv = steigt danach)")
    print(Z.pivot_table(index=["Bewegung", "Fall", "Folge"], columns="Block", values=["N", "Folge_Bp", "Spread_Bp"]).round(2).to_string())
    M[["c", "spr", "r", "h", "j", "wt", "sitz"]].to_parquet("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/gold1m.parquet")
