# Runde 299: BTC - alles, was noch nicht getestet war. Binance BTCUSDT 1m (09/2021-09/2026), CME-BTC (BTCK) fuer Gap-Test, ETHUSDT fuer Paar-Test.
# Kosten 6 Bp je Runde (Boerse/MBT; Variante 12 Bp CFD), Perp-Funding bei Mehrtages-Halten nicht eingerechnet. Lernen bis 2023 | Pruefen 2024-25 | Test 2026.
# A Stunde des Tages (UTC): in "Lernen" positive Stunden long / negative short -> in Pruefen/Test gehalten. B Wochentag (gleiches Prinzip).
# C Funding-Extrem (Tagesmittel, z-Score 90 T): z > +2 -> Short, z < -1,5 -> Long, halten 1/3/7 Tage. D Open-Interest-Regime: Preis+OI steigen -> Long, Preis faellt+OI steigt -> Short (naechster Tag).
# E Long/Short-Verhaeltnis der Konten (Masse) extrem: oberste 10 % -> Short, unterste 10 % -> Long, 1/3 Tage. F CME-Wochenend-Luecke schliessen (Fr-Schluss -> So-Eroeffnung), Ziel Fr-Schluss,
# Stop = Lueckengroesse, max 5 Tage. G ETH/BTC-Verhaeltnis z-Score 20 T: |z| > 2 -> Rueckkehr handeln (Paar, 2 Beine), 5 Tage. H Tages-Rueckkehr: Tag < -2/-3 Sigma -> Long 1/3 Tage;
# RSI(2) < 10 -> Long bis RSI(2) > 70 (max 5 T). I Zeitreihen-Momentum: Vorzeichen der N-Tage-Rendite (20/50/100/200), long/short bzw. long/flach, taeglich.
# Kontrollen: "gegen" (Richtung umgedreht) und Kaufen-und-Halten je Zeitraum.
import sys, glob, zipfile; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
per = lambda s: np.where(s < "2024", 0, np.where(s < "2026", 1, 2))
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
OUT = []
def bericht(test, var, dts, bp, kost=6.0):
    bp = np.asarray(bp, float) - kost; dts = np.asarray(dts)
    if len(bp) < 10: return
    p = per(dts); z = dict(Test=test, Variante=var, Kosten=kost, N=len(bp))
    for k, lab in enumerate("LPT"): w = bp[p == k]; z[f"PF_{lab}"] = round(pf(w), 2); z[f"%_{lab}"] = round(w.sum() / 100, 1)
    z["besteht"] = z["PF_L"] > 1 and z["PF_P"] > 1 and z["PF_T"] > 1; OUT.append(z)
def beide(test, var, dts, bp, kost_rt=1.0):        # mit 6 Bp und 12 Bp (kost_rt = Anzahl Runden je Trade)
    bericht(test, var, dts, bp, 6.0 * kost_rt); bericht(test, var + " [12 Bp]", dts, bp, 12.0 * kost_rt)
d = markt.lade("BTC").reset_index(drop=True); d["ts"] = pd.to_datetime(d.t, unit="s", utc=True)
Hh = d.set_index("ts").c.resample("1h").last().dropna(); hr = np.log(Hh).diff().dropna() * 1e4
D = d.set_index("ts").resample("1D").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).dropna()
dr = np.log(D.c).diff() * 1e4; Ddt = D.index.strftime("%Y-%m-%d").to_numpy()
bh = {lab: round(dr[per(Ddt) == k].sum() / 100, 1) for k, lab in enumerate("LPT")}; print("Kaufen und Halten (% log):", bh)
# ---- A Stunde
hd = hr.index.strftime("%Y-%m-%d").to_numpy(); hp = per(hd); hh = hr.index.hour.to_numpy()
m = pd.Series(hr.values[hp == 0]).groupby(hh[hp == 0]).mean(); sgn = np.sign(m).reindex(range(24)).fillna(0).to_numpy()
sel = sgn[hh] != 0; beide("A Stunde (UTC)", "Lern-Vorzeichen je Stunde", hd[sel], (sgn[hh] * hr.values)[sel])
top = m.abs().sort_values(ascending=False).index[:4]; s2 = np.isin(hh, top); beide("A Stunde (UTC)", f"nur 4 staerkste Stunden {sorted(top.tolist())}", hd[s2], (sgn[hh] * hr.values)[s2])
# ---- B Wochentag
wd = D.index.dayofweek.to_numpy(); m = pd.Series(dr.values[per(Ddt) == 0]).groupby(wd[per(Ddt) == 0]).mean(); sg = np.sign(m).reindex(range(7)).fillna(0).to_numpy()
ok = ~np.isnan(dr.values); beide("B Wochentag", f"Lern-Vorzeichen {dict(zip(range(7), sg.astype(int)))}", Ddt[ok], (sg[wd] * dr.values)[ok])
# ---- C Funding
F = []
for f in sorted(glob.glob("daten/binance_funding/*.zip")):
    with zipfile.ZipFile(f) as z: F.append(pd.read_csv(z.open(z.namelist()[0])))
F = pd.concat(F); F["ts"] = pd.to_datetime(F.calc_time, unit="ms", utc=True); fd = F.set_index("ts").last_funding_rate.resample("1D").mean().reindex(D.index)
fz = (fd - fd.rolling(90, min_periods=60).mean()) / fd.rolling(90, min_periods=60).std()
def halte(sig, n, test, var):
    dts, bp = [], []; s = sig.to_numpy(); c = D.c.to_numpy(); i = 0
    while i < len(s) - n - 1:
        if s[i] != 0 and not np.isnan(s[i]): dts.append(Ddt[i + 1]); bp.append(s[i] * np.log(c[i + n] / c[i]) * 1e4); i += n
        else: i += 1
    beide(test, var, dts, bp); beide(test, var + " | gegen", dts, -np.array(bp))
for n in (1, 3, 7): halte(pd.Series(np.where(fz > 2, -1, np.where(fz < -1.5, 1, 0)), index=D.index).where(fz.notna()), n, "C Funding-Extrem", f"halten {n} T")
halte(pd.Series(np.where(fd < 0, 1, 0), index=D.index).where(fd.notna()), 3, "C Funding-Extrem", "Funding negativ -> Long 3 T")
# ---- D/E Metrics
M = []
for f in sorted(glob.glob("daten/binance_metrics/*.zip")):
    try:
        with zipfile.ZipFile(f) as z: M.append(pd.read_csv(z.open(z.namelist()[0]), usecols=["create_time", "sum_open_interest", "count_long_short_ratio"]))
    except Exception: pass
M = pd.concat(M); M["ts"] = pd.to_datetime(M.create_time, utc=True); Md = M.set_index("ts").resample("1D").last().reindex(D.index)
oi = np.log(Md.sum_open_interest).diff(); pr = np.log(D.c).diff()
halte(pd.Series(np.where((pr > 0) & (oi > 0), 1, np.where((pr < 0) & (oi > 0), -1, 0)), index=D.index).where(oi.notna()), 1, "D Open-Interest-Regime", "Preis/OI -> naechster Tag")
q = Md.count_long_short_ratio; qh = q.rolling(180, min_periods=90).quantile(0.9); ql = q.rolling(180, min_periods=90).quantile(0.1)
for n in (1, 3): halte(pd.Series(np.where(q > qh, -1, np.where(q < ql, 1, 0)), index=D.index).where(qh.notna()), n, "E Long/Short-Verhaeltnis", f"Masse extrem -> dagegen, {n} T")
# ---- F CME-Luecke
k = markt.lade("BTCK").reset_index(drop=True); k["ts"] = pd.to_datetime(k.t, unit="s", utc=True); kt = k.ts.to_numpy(); KO, KH, KL, KC = (k[x].to_numpy() for x in "ohlc")
lu = np.flatnonzero(np.diff(k.t.to_numpy()) > 36 * 3600) + 1; dts, bp, bp2 = [], [], []
for i in lu:
    fr, so = KC[i - 1], KO[i]; g = so - fr
    if abs(g) / fr < 0.002: continue
    dd = -np.sign(g); st = so + np.sign(g) * abs(g); aus = None
    for j in range(i, min(i + 5 * 1440, len(KC))):
        if (dd == 1 and KL[j] <= st) or (dd == -1 and KH[j] >= st): aus = st; break
        if (dd == 1 and KH[j] >= fr) or (dd == -1 and KL[j] <= fr): aus = fr; break
    aus = KC[min(i + 5 * 1440, len(KC) - 1)] if aus is None else aus
    dts.append(str(k.ts.iloc[i])[:10]); bp.append(dd * np.log(aus / so) * 1e4)
beide("F CME-Wochenendluecke", "Luecke >= 0,2 % schliessen", dts, bp); beide("F CME-Wochenendluecke", "Luecke >= 0,2 % | gegen", dts, -np.array(bp))
# ---- G ETH/BTC
E = []
for f in sorted(glob.glob("daten/binance_1m_ETHUSDT/*.zip")):
    with zipfile.ZipFile(f) as z: e = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 4])
    e.columns = ["t", "c"]; e = e[pd.to_numeric(e.t, errors="coerce").notna()]; e["t"] = e.t.astype("int64"); e["t"] = np.where(e.t > 1e15, e.t // 1000, e.t); E.append(e)
E = pd.concat(E); E["ts"] = pd.to_datetime(E.t, unit="ms", utc=True); Ed = E.set_index("ts").c.astype(float).resample("1D").last().reindex(D.index)
ratio = np.log(Ed / D.c); z = (ratio - ratio.rolling(20).mean()) / ratio.rolling(20).std()
dts, bp = [], []; i = 21; rv = ratio.to_numpy(); zv = z.to_numpy()
while i < len(rv) - 6:
    if abs(zv[i]) > 2: dts.append(Ddt[i + 1]); bp.append(-np.sign(zv[i]) * (rv[i + 5] - rv[i]) * 1e4); i += 5
    else: i += 1
beide("G ETH/BTC-Paar", "|z| > 2 -> Rueckkehr, 5 T", dts, bp, 2); beide("G ETH/BTC-Paar", "|z| > 2 -> Fortsetzung (gegen), 5 T", dts, -np.array(bp), 2)
# ---- H Tages-Rueckkehr
sd = dr.rolling(60).std().shift(1)
for kk in (2, 3):
    for n in (1, 3): halte(pd.Series(np.where(dr < -kk * sd, 1, 0), index=D.index).where(sd.notna()), n, "H Absturz kaufen", f"Tag < -{kk} Sigma, {n} T")
up = dr.clip(lower=0).ewm(alpha=0.5).mean(); dn = (-dr.clip(upper=0)).ewm(alpha=0.5).mean(); rsi = 100 - 100 / (1 + up / dn)
dts, bp = [], []; i = 5; rs = rsi.to_numpy(); c = D.c.to_numpy()
while i < len(rs) - 6:
    if rs[i] < 10:
        j = i + 1
        while j < min(i + 6, len(rs) - 1) and rs[j] <= 70: j += 1
        dts.append(Ddt[i + 1]); bp.append(np.log(c[j] / c[i]) * 1e4); i = j
    else: i += 1
beide("H Absturz kaufen", "RSI(2) < 10 bis > 70 (max 5 T)", dts, bp)
# ---- I Zeitreihen-Momentum
for N_ in (20, 50, 100, 200):
    s = np.sign(np.log(D.c).diff(N_)).shift(1)
    for art in ("long/short", "long/flach"):
        pos = s if art == "long/short" else s.clip(lower=0)
        wechsel = pos.diff().abs().fillna(0); r_ = (pos * dr - wechsel / (2 if art == "long/short" else 1) * 6).dropna()
        dts_ = r_.index.strftime("%Y-%m-%d").to_numpy(); z = dict(Test="I Zeitreihen-Momentum", Variante=f"{N_} Tage {art}", Kosten=6.0, N=int(wechsel.sum()))
        for k_, lab in enumerate("LPT"): w = r_.values[per(dts_) == k_]; z[f"PF_{lab}"] = round(pf(w), 2); z[f"%_{lab}"] = round(w.sum() / 100, 1)
        z["besteht"] = z["PF_L"] > 1 and z["PF_P"] > 1 and z["PF_T"] > 1; OUT.append(z)
R = pd.DataFrame(OUT); R.to_csv("nacht/r299_btc_alles.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); pd.set_option("display.max_colwidth", 60)
print(R.to_string(index=False))
