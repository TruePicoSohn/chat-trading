# r626: BTC-Tickanalyse (Nutzer: "analysiere die BTC-Ticks und finde eine Strategie wie MNQ oder besser"). Binance BTCUSDT Spot, jeder Trade, 2026-03-01..11-17.
# Schritt 1: Sekunden-Raster (Preis, Kaeufer-/Verkaeufer-Volumen, Trades, grosse Trades >= 1 BTC). Schritt 2: Vorhersagekraft einfacher Signale (nur Vergangenheit)
# fuer 10 s .. 60 min: oberes vs. unteres Zehntel, mittlere Folgerendite in Basispunkten (Bp), getrennt Block A (Maerz-Juni) und Block B (Juli-Nov).
# Massstab: Vantage-Kosten ~12 $ je BTC und Rundturn = ~1,5-2 Bp. Ein Signal ist nur interessant, wenn die Spanne oben-unten in BEIDEN Bloecken gleich gerichtet
# und deutlich > 2 Bp ist (eine Seite muss allein > Kosten bringen).
import sys, glob, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "/home/user/btc")
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from lesen import lies
OUT = "daten/btc_1s_ticks_2026.parquet"

def tag_zu_sekunden(pfad):
    d = lies(pfad); s = (d.t.values // 1000).astype(np.int64); kauf = (d.side.values == "B"); q = d["size"].values; p = d.price.values; gross = q >= 1.0
    df = pd.DataFrame({"s": s, "p": p, "qb": np.where(kauf, q, 0.0), "qa": np.where(~kauf, q, 0.0), "gb": np.where(kauf & gross, q, 0.0), "ga": np.where(~kauf & gross, q, 0.0)})
    g = df.groupby("s"); a = g.agg(c=("p", "last"), h=("p", "max"), l=("p", "min"), qb=("qb", "sum"), qa=("qa", "sum"), gb=("gb", "sum"), ga=("ga", "sum")); a["n"] = g.size()
    return a.astype({"c": "float64", "h": "float64", "l": "float64", "qb": "float32", "qa": "float32", "gb": "float32", "ga": "float32", "n": "int32"})

def baue():
    fs = sorted(glob.glob("/home/user/btc/binance/BTCUSDT_spot_ticks/*.parquet"))
    with ProcessPoolExecutor(4) as ex: teile = list(ex.map(tag_zu_sekunden, fs))
    A = pd.concat(teile); A = A[~A.index.duplicated()].sort_index()
    voll = np.arange(A.index.min(), A.index.max() + 1); A = A.reindex(voll)
    A["c"] = A.c.ffill(); A["h"] = A.h.fillna(A.c); A["l"] = A.l.fillna(A.c)
    for k in ("qb", "qa", "gb", "ga", "n"): A[k] = A[k].fillna(0)
    A.index.name = "s"; A.to_parquet(OUT); return A

if __name__ == "__main__":
    try: A = pd.read_parquet(OUT)
    except Exception: A = baue()
    s = A.index.values; c = A.c.values; lc = np.log(c); qb = A.qb.values.astype(float); qa = A.qa.values.astype(float); n = A.n.values.astype(float)
    gb = A.gb.values.astype(float); ga = A.ga.values.astype(float); T = len(c)
    print(f"Sekunden {T:,}, {pd.to_datetime(s[0], unit='s')} .. {pd.to_datetime(s[-1], unit='s')}, Trades {int(n.sum()):,}, Volumen {qb.sum() + qa.sum():,.0f} BTC (Kaeufer {100 * qb.sum() / (qb.sum() + qa.sum()):.1f} %)")
    cs = lambda x: np.r_[0.0, np.cumsum(x)]; Cqb, Cqa, Cn, Cgb, Cga = cs(qb), cs(qa), cs(n), cs(gb), cs(ga)
    def fen(C, w): x = np.full(T, np.nan); x[w - 1:] = C[w:] - C[:-w]; return x                    # Summe der letzten w Sekunden inkl. jetzt
    sig = {}
    for w in (10, 60, 300):
        B, Aa = fen(Cqb, w), fen(Cqa, w); sig[f"Druck {w}s (Kaeufer-Verkaeufer)/Summe"] = (B - Aa) / np.maximum(B + Aa, 1e-9)
    for w in (10, 60, 300, 900, 3600):
        x = np.full(T, np.nan); x[w:] = (lc[w:] - lc[:-w]) * 1e4; sig[f"Bewegung letzte {w}s (Bp)"] = x
    n60 = fen(Cn, 60); n3600 = fen(Cn, 3600) / 60.0; sig["Intensitaet 60s / Mittel 1h"] = n60 / np.maximum(n3600, 1e-9)
    sig["grosse Trades >=1 BTC netto 60s"] = fen(Cgb, 60) - fen(Cga, 60); sig["grosse Trades >=1 BTC netto 300s"] = fen(Cgb, 300) - fen(Cga, 300)
    rng = pd.Series(np.log(A.h.values / A.l.values)); sig["Spanne 60s / Spanne 1h (Volatilitaetssprung)"] = (rng.rolling(60).sum() / (rng.rolling(3600).sum() / 60)).values
    tage = (s // 86400); blockB = s >= int(pd.Timestamp("2026-07-01").timestamp())
    z = []
    for h, schritt in ((10, 10), (60, 30), (300, 60), (900, 120), (3600, 300)):
        fw = np.full(T, np.nan); fw[:-h] = (lc[h:] - lc[:-h]) * 1e4
        idx = np.arange(3600, T - h, schritt)
        for nm, x in sig.items():
            xs = x[idx]; f = fw[idx]; ok = np.isfinite(xs) & np.isfinite(f)
            for blk, maske in (("A Maerz-Juni", ~blockB[idx]), ("B Juli-Nov", blockB[idx])):
                m = ok & maske
                if m.sum() < 1000: continue
                lo, hi = np.nanquantile(xs[m], [0.1, 0.9]); top = f[m & (xs >= hi)]; bot = f[m & (xs <= lo)]
                dtop = pd.Series(f[m & (xs >= hi)]).groupby(tage[idx][m & (xs >= hi)]).mean(); dbot = pd.Series(f[m & (xs <= lo)]).groupby(tage[idx][m & (xs <= lo)]).mean()
                dd = (dtop - dbot).dropna(); tt = dd.mean() / (dd.std() / np.sqrt(len(dd))) if len(dd) > 5 else np.nan
                z.append({"Horizont": f"{h}s", "Signal": nm, "Block": blk, "oberes Zehntel Bp": round(top.mean(), 2), "unteres Zehntel Bp": round(bot.mean(), 2),
                          "Spanne Bp": round(top.mean() - bot.mean(), 2), "t (Tage)": round(tt, 1)})
    R = pd.DataFrame(z); R.to_csv("nacht/r626_btc_tick_signale.csv", index=False)
    W = R.pivot_table(index=["Horizont", "Signal"], columns="Block", values=["Spanne Bp", "oberes Zehntel Bp", "unteres Zehntel Bp", "t (Tage)"])
    W["gleich gerichtet"] = np.sign(W[("Spanne Bp", "A Maerz-Juni")]) == np.sign(W[("Spanne Bp", "B Juli-Nov")])
    W["beste Seite > 2 Bp in beiden"] = W["gleich gerichtet"] & (np.minimum(W[("Spanne Bp", "A Maerz-Juni")].abs(), W[("Spanne Bp", "B Juli-Nov")].abs()) / 2 > 2)
    pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200); print(W.round(2).to_string())
    # Tageszeit: mittlere absolute 5-Min-Bewegung und Drift je UTC-Stunde
    h5 = np.full(T, np.nan); h5[:-300] = (lc[300:] - lc[:-300]) * 1e4; ix = np.arange(0, T - 300, 300); stunde = (s[ix] % 86400) // 3600
    Z = pd.DataFrame({"Stunde UTC": stunde, "abs": np.abs(h5[ix]), "drift": h5[ix], "B": blockB[ix]})
    print("\nTageszeit (UTC): mittlere |5-Min-Bewegung| Bp und Drift Bp je 5 Min, Block A / B")
    print(Z.groupby(["Stunde UTC", "B"]).agg(abs=("abs", "mean"), drift=("drift", "mean")).unstack().round(2).to_string())
