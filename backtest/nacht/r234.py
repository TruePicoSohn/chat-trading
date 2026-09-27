# Runde 234: dieselbe neue Indikator-Bibliothek (r233) auf BITCOIN (Binance BTCUSDT 1m, 2019-01..2026-09), 5/15/60m, Stop 1/2 ATR, Ziel 1R/2R/16:00 NY,
# Sitzungen (NY-Zeit) RTH/London/24h, mit/gegen/Muenzwurf. Ergebnis in Basispunkten, Kosten 6 Bp je Runde (Taker 2x0,04 % + Schlupf, Naeherung).
# Lernen 2019-2022 | Pruefen 2023-2024 | Test 2025-2026. Zusaetzlich PF an News-Tagen (FOMC/NFP/CPI) vs. ohne News.
import sys, glob, zipfile; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, itertools, time
src = open("nacht/r233.py").read()
exec("ema = lambda" + src.split("ema = lambda", 1)[1].split("def pivots")[0])
exec("def kerzen" + src.split("def kerzen", 1)[1].split("ema = lambda")[0])
D = []
for f in sorted(glob.glob("daten/binance_1m/*.zip")):
    with zipfile.ZipFile(f) as z: x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 5])
    x.columns = ["t", "o", "h", "l", "c", "v"]; x = x[pd.to_numeric(x.t, errors="coerce").notna()].astype(float)
    x["t"] = (np.where(x.t > 1e14, x.t // 1000, x.t) // 1000).astype(np.int64); D.append(x)
d = pd.concat(D).drop_duplicates("t").sort_values("t").reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["mi"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy()
O, H, L, C = (d[c].to_numpy(np.float64) for c in "ohlc"); MI = d.mi.to_numpy(np.int64); DT = d.dt.to_numpy(); TS = d.t.to_numpy(np.int64)
PER = np.where(DT < "2023-01-01", 0, np.where(DT < "2025-01-01", 1, 2))
FOMC = set("2021-11-03 2021-12-15 2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14 2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13 2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10 2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16".split())
CPI = set("2025-01-15 2025-02-12 2025-03-12 2025-04-10 2025-05-13 2025-06-11 2025-07-15 2025-08-12 2025-09-11 2025-10-24 2025-12-18 2026-01-13 2026-02-13 2026-03-11 2026-04-10 2026-05-12 2026-06-10 2026-07-14 2026-08-12 2026-09-11".split())
nfp = {str(x.date()) for x in pd.date_range("2019-01-01", "2026-12-31", freq="WOM-1FRI")}        # NFP ~ 1. Freitag (Naeherung vor 2025)
NEWS = FOMC | CPI | nfp; NEWSDAY = np.array([x in NEWS for x in DT])
@numba.njit
def aus_bp(O, H, L, MI, i, dr, sl, tp):
    e = O[i]
    if dr * (e - sl) <= 0: return np.nan
    for j in range(i, len(O)):
        if MI[j] >= 960 and (j == i or MI[j - 1] < 960): return (O[j] - e) * dr / e * 1e4 - 6.0
        if (dr == 1 and L[j] <= sl) or (dr == -1 and H[j] >= sl): return ((min(O[j], sl) if dr == 1 else max(O[j], sl)) - e) * dr / e * 1e4 - 6.0
        if tp > 0 and j > i and ((dr == 1 and H[j] >= tp) or (dr == -1 and L[j] <= tp)): return (tp - e) * dr / e * 1e4 - 6.0
    return np.nan
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
rows = []; rng = np.random.default_rng(4); t0 = time.time()
for tf in (5, 15, 60):
    K = kerzen(d, tf); S, A = signale(K, None)
    iex = np.searchsorted(TS, K.t_end.to_numpy()); kmi = K.mi.to_numpy()
    for sn, sig in S.items():
        idx = np.flatnonzero(sig != 0); idx = idx[iex[idx] < len(O) - 1]
        for sitz in ("RTH", "London", "24h"):
            m = kmi[idx]; ok = (m >= 570) & (m < 930) if sitz == "RTH" else (m >= 120) & (m < 570) if sitz == "London" else np.ones(len(m), bool)
            jj = idx[ok]
            if len(jj) < 80: continue
            if len(jj) > 20000: jj = np.sort(rng.choice(jj, 20000, replace=False))
            coin = rng.random(len(jj)) < 0.5
            for sm, zn in itertools.product((1.0, 2.0), ("1R", "2R", "16:00")):
                res = {"mit": [], "gegen": [], "zufall": []}; per = []; nw = []
                for q, j in enumerate(jj):
                    i = iex[j]; dr = int(sig[j]); e = O[i]; dist = sm * A[j]
                    if not (dist > 0): continue
                    zr = {"1R": 1, "2R": 2}.get(zn, 0)
                    a = aus_bp(O, H, L, MI, i, dr, e - dr * dist, e + dr * zr * dist if zr else 0.0); b = aus_bp(O, H, L, MI, i, -dr, e + dr * dist, e - dr * zr * dist if zr else 0.0)
                    if a != a or b != b: continue
                    res["mit"].append(a); res["gegen"].append(b); res["zufall"].append(a if coin[q] else b); per.append(PER[i]); nw.append(NEWSDAY[i])
                per = np.array(per); nw = np.array(nw, bool)
                for rn, v_ in res.items():
                    v_ = np.array(v_); r = dict(Indikator=sn, TF=f"{tf}m", Sitzung=sitz, Stop=f"{sm:g} ATR", Ziel=zn, Richtung=rn)
                    for p_, nm in enumerate(("19-22", "23-24", "25-26")): w = v_[per == p_]; r[f"N {nm}"] = len(w); r[f"PF {nm}"] = round(pf(w), 2) if len(w) else np.nan
                    r["PF News"] = round(pf(v_[nw]), 2) if nw.any() else np.nan; r["PF ohne News"] = round(pf(v_[~nw]), 2); r["Bp/Trade"] = round(v_.mean(), 1) if len(v_) else np.nan
                    rows.append(r)
    print(f"tf {tf} fertig {time.time() - t0:.0f}s", flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r234_btc_indikatoren.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200)
R["ok"] = (R["N 19-22"] >= 80) & (R["PF 19-22"] >= 1.15) & (R["N 23-24"] >= 40) & (R["PF 23-24"] >= 1.1) & (R["N 25-26"] >= 30) & (R["PF 25-26"] >= 1.05)
for rn in ("mit", "gegen", "zufall"): X = R[R.Richtung == rn]; print(f"{rn:7s}: {len(X)} | bestehen alle drei: {X.ok.sum()} | Median-PF {X['PF 19-22'].median():.2f}/{X['PF 23-24'].median():.2f}/{X['PF 25-26'].median():.2f}")
F = R.groupby(["Indikator", "Richtung"]).ok.mean().unstack(); F["Vorsprung mit"] = F["mit"] - F["zufall"]; F["Vorsprung gegen"] = F["gegen"] - F["zufall"]
print(F.sort_values("Vorsprung mit", ascending=False).round(3).head(12).to_string())
X = R[R.ok & (R.Richtung != "zufall")]; X = X.assign(m=X[["PF 19-22", "PF 23-24", "PF 25-26"]].min(axis=1))
print("\nBestehen alle drei (echt):"); print(X.sort_values("m", ascending=False).head(25).drop(columns="ok").to_string(index=False))
print("\nNews-Vergleich (alle echten Varianten, Median-PF): News-Tage", round(R[R.Richtung == "mit"]["PF News"].median(), 2), "| ohne News", round(R[R.Richtung == "mit"]["PF ohne News"].median(), 2))
