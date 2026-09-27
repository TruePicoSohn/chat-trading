# Runde 239: "Verbesserte Hoss-Strategie" (Tim Flossbach, YouTube) auf Binance BTCUSDT 1m 2019-2026.
# Long only: 1m-Schluss unter unterem VWAP-Band (Tages-VWAP UTC, Band = VWAP - k x vol.-gew. Std), RSI14 < Schwelle,
# Long/Short-Ratio (Konten, Binance-Perp) niedrig, Funding-Rate unter 90-Tage-Durchschnitt. Limit-Kauf zum Signal-Schluss (Fuellung wenn
# Tief der naechsten 5 Min <= Limit), TP +0,6 % (Limit), Notfall-SL -3,5 %, nach 6 h raus. Eine Position gleichzeitig.
# Gebuehr: Maker 0,027 % (Einstieg, TP), Taker 0,05 % (SL, Zeitausstieg) - Variante "alles 0,06 %".
# KONTROLLE: zufaellige Long-Einstiege (gleiche Anzahl, gleiche Ausstiege) -> zeigt, was der BTC-Anstieg allein bringt.
import sys, glob, zipfile; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, itertools
D = []
for f in sorted(glob.glob("daten/binance_1m/*.zip")):
    with zipfile.ZipFile(f) as z: x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 5])
    x.columns = ["t", "o", "h", "l", "c", "v"]; x = x[pd.to_numeric(x.t, errors="coerce").notna()].astype(float)
    x["t"] = (np.where(x.t > 1e14, x.t // 1000, x.t) // 1000).astype(np.int64); D.append(x)
d = pd.concat(D).drop_duplicates("t").sort_values("t").reset_index(drop=True)
O, H, L, C, V = (d[c].to_numpy(np.float64) for c in "ohlcv"); T = d.t.to_numpy(np.int64)
tag = T // 86400
tp = (H + L + C) / 3; g = pd.DataFrame({"tag": tag, "pv": tp * V, "v": V, "p2v": tp * tp * V}).groupby("tag")
cv = g.v.cumsum().to_numpy(); vw = g.pv.cumsum().to_numpy() / np.maximum(cv, 1e-9); var = np.maximum(g.p2v.cumsum().to_numpy() / np.maximum(cv, 1e-9) - vw ** 2, 0); sd = np.sqrt(var)
dl = np.diff(C, prepend=C[0]); up = pd.Series(np.clip(dl, 0, None)).ewm(alpha=1 / 14, adjust=False).mean(); dn = pd.Series(np.clip(-dl, 0, None)).ewm(alpha=1 / 14, adjust=False).mean()
RSI = (100 - 100 / (1 + up / dn.replace(0, 1e-9))).to_numpy()
# Funding
F = []
for f in sorted(glob.glob("daten/binance_funding/*.zip")):
    with zipfile.ZipFile(f) as z: F.append(pd.read_csv(z.open(z.namelist()[0])))
F = pd.concat(F); F["t"] = F.calc_time // 1000; F = F.sort_values("t"); F["m90"] = F.last_funding_rate.rolling(270, min_periods=90).mean()
F["q33"] = F.last_funding_rate.rolling(270, min_periods=90).quantile(0.33)
fi = np.searchsorted(F.t.to_numpy(), T, side="right") - 1; ok_f = fi >= 0
FR = np.where(ok_f, F.last_funding_rate.to_numpy()[np.clip(fi, 0, None)], np.nan); FM = np.where(ok_f, F.m90.to_numpy()[np.clip(fi, 0, None)], np.nan); FQ = np.where(ok_f, F.q33.to_numpy()[np.clip(fi, 0, None)], np.nan)
# Long/Short-Ratio (Konten)
M = []
for f in sorted(glob.glob("daten/binance_metrics/*.zip")):
    try:
        with zipfile.ZipFile(f) as z: M.append(pd.read_csv(z.open(z.namelist()[0]), usecols=["create_time", "count_long_short_ratio"]))
    except Exception: pass
M = pd.concat(M); M["t"] = pd.to_datetime(M.create_time).astype("datetime64[s]").astype("int64"); M = M.sort_values("t").dropna()
M["q20"] = M.count_long_short_ratio.rolling(8640, min_periods=2000).quantile(0.2); M["q50"] = M.count_long_short_ratio.rolling(8640, min_periods=2000).median()
mi = np.searchsorted(M.t.to_numpy(), T, side="right") - 1; okm = (mi >= 0) & (T - M.t.to_numpy()[np.clip(mi, 0, None)] < 3600)
LSR = np.where(okm, M.count_long_short_ratio.to_numpy()[np.clip(mi, 0, None)], np.nan); LQ20 = np.where(okm, M.q20.to_numpy()[np.clip(mi, 0, None)], np.nan); LQ50 = np.where(okm, M.q50.to_numpy()[np.clip(mi, 0, None)], np.nan)
JAHR = (T // 31557600 + 1970)
@numba.njit
def lauf(O, H, L, C, sig, tp, sl, halt, fm, ft):
    out = []; n = len(C); i = 0
    while i < n - halt - 10:
        if not sig[i]: i += 1; continue
        lim = C[i]; fill = -1
        for j in range(i + 1, i + 6):
            if L[j] <= lim: fill = j; break
        if fill < 0: i += 1; continue
        e = min(lim, O[fill]); ziel = e * (1 + tp); stop = e * (1 - sl); x = 0.0; fee = fm
        for j in range(fill, fill + halt):
            if L[j] <= stop: x = min(O[j], stop); fee += ft; break
            if j > fill and H[j] >= ziel: x = ziel; fee += fm; break
        else:
            x = C[fill + halt]; fee += ft; j = fill + halt
        out.append((i, (x / e - 1) - fee)); i = j + 1
    return out
PER = lambda idx: np.where(JAHR[idx] <= 2022, 0, np.where(JAHR[idx] <= 2024, 1, 2))
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-12)
rows = []; rng = np.random.default_rng(9)
for k, rth, lsr, fnd, gebuehr in itertools.product((1.0, 2.0, 3.0), (30, 25), ("aus", "unter Median", "unteres 20 %"), ("aus", "unter 90T-Mittel", "unteres Drittel"), ("Maker 0,027/Taker 0,05", "alles 0,06")):
    sig = (C < vw - k * sd) & (RSI < rth)
    if lsr == "unter Median": sig &= LSR < LQ50
    elif lsr == "unteres 20 %": sig &= LSR < LQ20
    if fnd == "unter 90T-Mittel": sig &= FR < FM
    elif fnd == "unteres Drittel": sig &= FR <= FQ
    fm, ft = (0.00027, 0.0005) if gebuehr.startswith("Maker") else (0.0006, 0.0006)
    res = lauf(O, H, L, C, sig, 0.006, 0.035, 360, fm, ft)
    if len(res) < 30: continue
    a = np.array(res); idx = a[:, 0].astype(int); r = a[:, 1]; p_ = PER(idx)
    # Kontrolle: gleiche Anzahl zufaelliger Zeitpunkte je Zeitraum (wo auch Filter-Daten vorliegen, falls genutzt)
    pool = np.flatnonzero((~np.isnan(LSR) if lsr != "aus" else np.ones(len(C), bool)) & (~np.isnan(FR) if fnd != "aus" else np.ones(len(C), bool)))
    rz = np.zeros(len(C), bool); rz[rng.choice(pool[:-500], min(len(r) * 3, len(pool) - 500), replace=False)] = True
    az = np.array(lauf(O, H, L, C, rz, 0.006, 0.035, 360, fm, ft)); pz = PER(az[:, 0].astype(int)) if len(az) else np.array([])
    row = dict(VWAP_Band=k, RSI_unter=rth, LSR=lsr, Funding=fnd, Gebuehr=gebuehr, Trades=len(r), Treffer=round((r > 0).mean(), 3), Schnitt_pct=round(r.mean() * 100, 3),
               Wachstum_pct=round((np.prod(1 + r) - 1) * 100), Zufall_Schnitt_pct=round(az[:, 1].mean() * 100, 3) if len(az) else np.nan)
    for q, nm in enumerate(("19-22", "23-24", "25-26")):
        w = r[p_ == q]; wz = az[pz == q, 1] if len(az) else np.array([])
        row[f"N {nm}"] = len(w); row[f"PF {nm}"] = round(pf(w), 2) if len(w) else np.nan; row[f"Zufall PF {nm}"] = round(pf(wz), 2) if len(wz) else np.nan
    rows.append(row)
R = pd.DataFrame(rows); R.to_csv("nacht/r239_hoss.csv", index=False)
pd.set_option("display.width", 280); pd.set_option("display.max_rows", 200)
print("Video-naechste Einstellung (Band 2, RSI < 30, alle Filter):")
print(R[(R.VWAP_Band == 2.0) & (R.RSI_unter == 30)].to_string(index=False))
print("\nBeste 15 nach Wachstum (Maker-Gebuehr):"); print(R[R.Gebuehr.str.startswith("Maker")].sort_values("Wachstum_pct", ascending=False).head(15).to_string(index=False))
