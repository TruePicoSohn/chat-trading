# r855: BTC-Bot verbessern + Kapitulations-Kauf, FTMO-Kosten 0,09 % je Runde. Vorab r855_vorab.json (Commit 52c6ec7). Aufruf: cd backtest/nacht && python3 r855_btc.py
import glob, zipfile, numpy as np, pandas as pd, numba
s9 = open("r849_ausstiege.py").read(); exec(s9[s9.index("@numba.njit(cache=True)"):s9.index("RASTER =")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); KOST = 0.0009
T = []
for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
    if int(f[-11:-7]) < 2018: continue
    z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4]); d.columns = ["t", "o", "h", "l", "c"]
    d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T.append(d)
K = pd.concat(T).drop_duplicates("t").sort_values("t").reset_index(drop=True)
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
o, h, l, c = (K[k].to_numpy() for k in "ohlc"); mm = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64)
td = (ny + pd.Timedelta(hours=6)).normalize(); D = pd.DataFrame({"h": h, "l": l, "c": c}, index=td).groupby(level=0).agg(H=("h", "max"), L=("l", "min"), C=("c", "last"))
tr = np.maximum(D.H - D.L, np.maximum((D.H - D.C.shift()).abs(), (D.L - D.C.shift()).abs())).to_numpy(); atr = np.full(len(tr), np.nan)
for i in range(20, len(tr)): atr[i] = np.nanmean(tr[i - 19:i + 1]) if np.isnan(atr[i - 1]) else atr[i - 1] + (tr[i] - atr[i - 1]) / 20.0
ATR = pd.Series(atr, index=D.index).shift(1)                                 # bis gestern
datum = ny.normalize(); grenzen = np.r_[0, np.flatnonzero(np.diff(datum.asi8)) + 1, len(ny)]
RES = []
for a, b in zip(grenzen[:-1], grenzen[1:]):
    d0 = datum[a]
    if d0.day_of_week >= 5 or d0 < pd.Timestamp("2019-01-01") or d0 not in ATR.index or not np.isfinite(ATR[d0]): continue
    m = mm[a:b]; A = ATR[d0]
    i830, i11, i16, i20 = (a + int(np.searchsorted(m, x)) for x in (510, 660, 960, 1200))
    if i11 >= b or i16 >= b or mm[i830] > 515 or mm[i11] > 665 or mm[i16] > 965: continue
    mv = c[i11 - 1] - o[i830]; thr = A * np.sqrt(2.5 / 23)
    if abs(mv) <= 1.0 * thr: continue
    d = 1 if mv > 0 else -1; e = o[i11]; seg = slice(i11, b); ms, os_, hs, ls, cs = mm[seg], o[seg], h[seg], l[seg], c[seg]
    z = {"tag": d0, "k": abs(mv) / thr}
    R0 = 0.5 * A
    z["T1|Basis"] = (aus(ms, os_, hs, ls, cs, 0, e, d, R0, 0.0, 0, 0, 0, 960, 0) - KOST * e) / R0
    for s_ in (0.15, 0.25, 0.35):
        for tg in (3.0, 5.0, 0.0): z[f"T1|{s_}/{tg}"] = (aus(ms, os_, hs, ls, cs, 0, e, d, s_ * A, tg, 0, 0, 0, 960, 0) - KOST * e) / (s_ * A)
    if i20 < b and mm[i20] <= 1205: z["T1|L20"] = (aus(ms, os_, hs, ls, cs, 0, e, d, R0, 0.0, 0, 0, 0, 1200 if d == 1 else 960, 0) - KOST * e) / R0
    if abs(mv) > 1.5 * thr:
        z["T2|Basis"] = (aus(ms, os_, hs, ls, cs, 0, e, d, 1e9, 0.0, 0, 0, 0, 960, 0) - KOST * e) / R0
        z["T2|Stop"] = (aus(ms, os_, hs, ls, cs, 0, e, d, R0, 0.0, 0, 0, 0, 960, 0) - KOST * e) / R0
    RES.append(z)
R = pd.DataFrame(RES).set_index("tag"); L = R.index.year <= 2022; P = ~L
q(f"r855 - BTC US-Vormittag (FTMO-Kosten 0,09 %), {len(R)} Signaltage 2019-2026, Ergebnis in R (Risiko je Trade gleich)")
def entscheide(nm, basis, kand, daten=R):
    tab = {k: (pf(daten[k][L].dropna()), pf(daten[k][P].dropna()), daten[k][L].sum(), daten[k][P].sum(), daten[k].notna().sum()) for k in [basis] + kand}
    for k, (a1, a2, s1, s2, n) in tab.items(): q(f"    {k:12s} n {n:4d} | PF Lernen {a1:.2f} ({s1:+6.1f}) | Pruefen {a2:.2f} ({s2:+6.1f})")
    w = max(kand, key=lambda k: tab[k][0]); ok = tab[w][1] > tab[basis][1] and tab[w][3] > tab[basis][3]
    q(f"  -> {nm}: Lern-Bester {w} | Pruefen PF {tab[w][1]:.2f} vs {tab[basis][1]:.2f}, Summe {tab[w][3]:+.1f} vs {tab[basis][3]:+.1f} -> {'UEBERNEHMEN' if ok else 'Basis bleibt'}\n"); return w, ok
q("  E Teil-1-Ausstieg:"); e_w = entscheide("E", "T1|Basis", [k for k in R.columns if k.startswith("T1|") and k != "T1|Basis"])
for kk in (1.25, 1.5): R[f"T1|k{kk}"] = R["T1|Basis"].where(R.k > kk)
q("  K Teil-1-Schwelle (Trades unter der Schwelle fallen weg -> Summe ueber alle Tage):")
R2 = R.copy(); R2[["T1|Basis", "T1|k1.25", "T1|k1.5"]] = R2[["T1|Basis", "T1|k1.25", "T1|k1.5"]].fillna(0.0)
k_w = entscheide("K", "T1|Basis", ["T1|k1.25", "T1|k1.5"], R2)
q("  T2 Teil-2-Stop:"); t2_w = entscheide("T2", "T2|Basis", ["T2|Stop"])
# ---------------- Kapitulations-Kauf
lc = np.log(c); lr = np.r_[np.nan, np.diff(lc)]; t = K.t.to_numpy(); lr[np.r_[False, np.diff(t) != 60]] = np.nan
sig = pd.Series(lr).rolling(43200, min_periods=30000).std().shift(1).to_numpy(); zz = np.full(len(t), np.nan)
ok_ = (t[60:] - t[:-60]) == 3600; zz[60:][ok_] = (lc[60:][ok_] - lc[:-60][ok_]) / (np.sqrt(60) * sig[60:][ok_])
KA = {"K1": [], "K2": []}; frei = -1; jahr = ny.year.values
for i in np.flatnonzero(zz <= -4):
    if i + 61 >= len(t) or i + 1 <= frei or t[i + 1] != t[i] + 60 or jahr[i] < 2019: continue
    je, jx = i + 1, i + 61
    if t[jx] - t[je] != 3600: continue
    e = o[je]; KA["K1"].append((ny[je], (o[jx] - e) / e - KOST))
    sl = e * 0.97; lo_i = np.flatnonzero(l[je:jx] <= sl)
    r2 = ((min(sl, o[je + lo_i[0]]) - e) / e if len(lo_i) else (o[jx] - e) / e) - KOST; KA["K2"].append((ny[je], r2)); frei = jx
q("  NEU Kapitulations-Kauf (z <= -4, 60 Min), % vom Kurs:")
for nm, v in KA.items():
    x = pd.Series(dict(v)); j = x.index.year; Lx, Px = j <= 2022, j >= 2023; x2 = x - KOST
    okk = min(pf(x[Lx]), pf(x[Px])) > 1.15 and min(Lx.sum(), Px.sum()) >= 30 and pf(x2[Px]) > 1.0
    q(f"    {nm} ({'ohne Stop' if nm == 'K1' else 'Notfall-Stop 3 %'}): Trades {len(x)} | PF Lernen {pf(x[Lx]):.2f} (n {Lx.sum()}) Pruefen {pf(x[Px]):.2f} (n {Px.sum()}) | doppelte Kosten {pf(x2[Px]):.2f} | "
      f"Summe {100 * x.sum():+.1f} % | {'BESTANDEN' if okk else 'nicht bestanden'}")
R.to_parquet("r855_R.parquet"); open("r855_log.txt", "w").write("\n".join(LOG) + "\n")
