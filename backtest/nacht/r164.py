# Runde 164: Orderflow-Signatur der Kapitulation. Bei jedem Ereignis (60-Min-Absturz <= -3,5 Sigma, 60 Min Long) wird gemessen:
#   Verkaufsdruck = Anteil aggressiver Verkaeufe (Taker-Sell) im 60-Min-Fenster, Volumen-Vielfaches, Absturz in den LETZTEN 5 Min (noch fallend vs. schon gedreht).
# Frage: Welche Kapitulationen drehen besser? Schwellen = Median aus 2019-2022 (Lernen), Pruefung 2023-2026, auf BTC, ETH, SOL (Binance 1m mit Taker-Volumen).
import sys, glob, zipfile; sys.path.insert(0, "nacht"); sys.path.insert(0, ".")
import numpy as np, pandas as pd, r158
def lade(sym):
    D = []
    for f in sorted(glob.glob(f"daten/binance_1m_{sym}/*.zip") or glob.glob("daten/binance_1m/*.zip")):
        with zipfile.ZipFile(f) as z: x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 5, 9])
        x.columns = ["t", "o", "h", "l", "c", "v", "vb"]; x = x[pd.to_numeric(x.t, errors="coerce").notna()].astype(float)
        x["t"] = np.where(x.t > 1e14, x.t // 1000, x.t) // 60000; D.append(x)
    d = pd.concat(D).drop_duplicates("t").set_index("t").sort_index(); d.index = d.index.astype(np.int64)
    d = d.reindex(np.arange(d.index.min(), d.index.max() + 1)); d["c"] = d.c.ffill()
    for k in "ohl": d[k] = d[k].fillna(d.c)
    return d.fillna({"v": 0, "vb": 0})
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
rows = []
for sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
    d = lade(sym); z, vr, s = r158.merkmale(d); lc = np.log(d.c.to_numpy()); o = np.log(d.o.to_numpy())
    sell = 1 - d.vb.rolling(60).sum() / d.v.rolling(60).sum().replace(0, np.nan); r5 = (pd.Series(lc).diff(5) * 1e4).to_numpy() / np.maximum(s, 1e-9) * np.sqrt(60 / 5)
    ev = np.flatnonzero((z <= -3.5) & np.isfinite(s)); last = -10**9
    for i in ev:
        if i - last < 60 or i + 61 >= len(d): continue
        last = i; ret = (lc[i + 60] - o[i + 1]) * 1e4 - 5
        rows.append((sym, pd.Timestamp(int(d.index[i]) * 60, unit="s").year, ret, sell.iloc[i], vr[i], r5[i], z[i]))
E = pd.DataFrame(rows, columns=["markt", "jahr", "bp", "verkaufsanteil", "volumen_x", "r5_sigma", "z"]); E.to_pickle("nacht/r164.pkl")
lern = E.jahr <= 2022
print(f"Ereignisse: {len(E)} | Ø {E.bp.mean():+.1f} Bp")
for f_ in ("verkaufsanteil", "volumen_x", "r5_sigma", "z"):
    med = E[lern][f_].median()
    print(f"\n== {f_} (Median Lernzeit {med:.3f}):")
    for nm, sel in (("ueber Median", E[f_] > med), ("unter Median", E[f_] <= med)):
        line = []
        for mk in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
            for per, pm in (("19-22", lern), ("23-26", ~lern)):
                u = E[sel & pm & (E.markt == mk)].bp; line.append(f"{mk[:3]} {per}: {u.mean():+5.1f} (n={len(u)})")
        print(f"  {nm:13s}: " + " | ".join(line))
