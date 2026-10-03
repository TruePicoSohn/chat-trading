# Runde 303: MULTI-TIMEFRAME KREUZ UND QUER. 25 Zustands-Indikatoren auf HOEHERER Zeitebene (Richtung) x 25 Ausloeser auf KLEINERER Zeitebene (Einstieg).
# Jede Kombination: Ausloeser allein | nur wenn HTF zustimmt | nur wenn HTF widerspricht (Kontrolle). HTF-Wert = letzte FERTIGE HTF-Kerze (kein Blick voraus).
# MNQ: LTF 1m/5m, HTF 15m/60m/240m/1D; Einstieg nur 09:30-15:30, flat 16:00; halten 30 / 120 Min / Sitzungsende; Kosten 1,74 Pkt.
# BTC: LTF 15m/1h, HTF 4h/1D/1W; halten 1 / 3 Tage; Kosten 8 Bp. Lernen bis 2023 | Pruefen 2024-25 | Test 2026. Kontrolle zusaetzlich: Muenze.
import sys, itertools, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, talib, markt
t0 = time.time()
f = lambda a: np.nan_to_num(np.asarray(a, float))
def zustaende(x):
    o, h, l, c, v = (x[k].to_numpy(float) for k in "ohlcv"); S = {}
    sl = lambda a: np.sign(np.r_[0, np.diff(f(a))])
    S["Kurs>EMA20"] = np.sign(c - f(talib.EMA(c, 20))); S["EMA20 Steigung"] = sl(talib.EMA(c, 20)); S["Kurs>SMA50"] = np.sign(c - f(talib.SMA(c, 50)))
    S["SMA50 Steigung"] = sl(talib.SMA(c, 50)); S["Kurs>SMA200"] = np.sign(c - f(talib.SMA(c, 200))); S["MACD-Hist"] = np.sign(f(talib.MACD(c)[2]))
    S["RSI>50"] = np.sign(f(talib.RSI(c)) - 50); S["SAR"] = np.sign(c - f(talib.SAR(h, l))); S["DMI"] = np.sign(f(talib.PLUS_DI(h, l, c)) - f(talib.MINUS_DI(h, l, c)))
    S["DMI ADX>25"] = np.where(f(talib.ADX(h, l, c)) > 25, S["DMI"], 0); S["Kurs>KAMA"] = np.sign(c - f(talib.KAMA(c))); S["Kurs>HT_Trend"] = np.sign(c - f(talib.HT_TRENDLINE(c)))
    S["STOCH>50"] = np.sign(f(talib.STOCH(h, l, c)[0]) - 50); S["CCI"] = np.sign(f(talib.CCI(h, l, c))); S["AROONOSC"] = np.sign(f(talib.AROONOSC(h, l)))
    S["TRIX"] = np.sign(f(talib.TRIX(c))); S["LinReg-Steigung"] = np.sign(f(talib.LINEARREG_SLOPE(c, 14))); u, m, lo = talib.BBANDS(c, 20); S["Bollinger %B>0,5"] = np.sign(c - f(m))
    S["OBV Steigung"] = sl(talib.EMA(talib.OBV(c, v), 10)); dh, dl = pd.Series(h).rolling(20).max().to_numpy(), pd.Series(l).rolling(20).min().to_numpy(); S["Donchian-Mitte"] = np.sign(c - (dh + dl) / 2)
    S["ROC10"] = np.sign(f(talib.ROC(c, 10))); S["TEMA Steigung"] = sl(talib.TEMA(c)); S["MFI>50"] = np.sign(f(talib.MFI(h, l, c, v)) - 50)
    S["Ichimoku-TK"] = np.sign((pd.Series(h).rolling(9).max() + pd.Series(l).rolling(9).min() - pd.Series(h).rolling(26).max() - pd.Series(l).rolling(26).min()).to_numpy())
    S["Heikin-Ashi-Farbe"] = np.sign(f(talib.EMA((o + h + l + c) / 4 - (np.r_[o[0], o[:-1]] + np.r_[c[0], c[:-1]]) / 2, 3)))
    return {k: np.nan_to_num(v_).astype(np.int8) for k, v_ in S.items()}
def ausloeser(x):
    o, h, l, c, v = (x[k].to_numpy(float) for k in "ohlcv"); A = {}
    kr = lambda a, b_: np.sign(np.nan_to_num(a - b_)) - np.sign(np.nan_to_num(np.r_[np.nan, (a - b_)[:-1]]))
    ev = lambda z: np.sign(np.nan_to_num(z)).astype(np.int8)
    A["EMA9/21-Kreuz"] = ev(kr(f(talib.EMA(c, 9)), f(talib.EMA(c, 21)))); A["Kurs kreuzt EMA20"] = ev(kr(c, f(talib.EMA(c, 20)))); A["MACD-Hist kreuzt 0"] = ev(kr(f(talib.MACD(c)[2]), 0))
    r = f(talib.RSI(c)); A["RSI kreuzt 50"] = ev(kr(r, 50)); A["RSI 30/70 Rueckkehr"] = ev(np.where((r > 30) & (np.r_[50, r[:-1]] <= 30), 1, np.where((r < 70) & (np.r_[50, r[:-1]] >= 70), -1, 0)))
    k = f(talib.STOCH(h, l, c)[0]); A["STOCH 20/80 Rueckkehr"] = ev(np.where((k > 20) & (np.r_[50, k[:-1]] <= 20), 1, np.where((k < 80) & (np.r_[50, k[:-1]] >= 80), -1, 0)))
    cc = f(talib.CCI(h, l, c)); A["CCI +-100 Ausbruch"] = ev(np.where((cc > 100) & (np.r_[0, cc[:-1]] <= 100), 1, np.where((cc < -100) & (np.r_[0, cc[:-1]] >= -100), -1, 0)))
    u, m, lo = talib.BBANDS(c, 20); u, lo = f(u), f(lo); A["Bollinger-Ausbruch"] = ev(np.where((c > u) & (np.r_[0, (c - u)[:-1]] <= 0), 1, np.where((c < lo) & (np.r_[0, (c - lo)[:-1]] >= 0), -1, 0)))
    A["Bollinger-Rueckkehr"] = ev(np.where((c > lo) & (np.r_[0, (c - lo)[:-1]] <= 0), 1, np.where((c < u) & (np.r_[0, (c - u)[:-1]] >= 0), -1, 0)))
    dh, dl = pd.Series(h).rolling(20).max().shift(1).to_numpy(), pd.Series(l).rolling(20).min().shift(1).to_numpy(); A["Donchian20-Ausbruch"] = ev(np.where(c > dh, 1, np.where(c < dl, -1, 0)))
    sar = f(talib.SAR(h, l)); A["SAR-Wechsel"] = ev(kr(c, sar)); A["DMI-Kreuz"] = ev(kr(f(talib.PLUS_DI(h, l, c)), f(talib.MINUS_DI(h, l, c))))
    A["Aroon-Kreuz"] = ev(kr(f(talib.AROON(h, l)[1]), f(talib.AROON(h, l)[0]))); A["Williams %R kreuzt -50"] = ev(kr(f(talib.WILLR(h, l, c)), -50))
    A["Engulfing"] = ev(talib.CDLENGULFING(o, h, l, c)); A["Hammer/Shooting Star"] = ev(f(talib.CDLHAMMER(o, h, l, c)) - f(talib.CDLSHOOTINGSTAR(o, h, l, c)))
    A["3 Soldaten/Kraehen"] = ev(f(talib.CDL3WHITESOLDIERS(o, h, l, c)) + f(talib.CDL3BLACKCROWS(o, h, l, c)))
    ins = (np.r_[0, h[:-1]] < np.r_[0, 0, h[:-2]]) & (np.r_[0, l[:-1]] > np.r_[0, 0, l[:-2]]); A["Innenstab-Ausbruch"] = ev(np.where(ins & (c > np.r_[0, h[:-1]]), 1, np.where(ins & (c < np.r_[0, l[:-1]]), -1, 0)))
    A["KAMA-Kreuz"] = ev(kr(c, f(talib.KAMA(c)))); A["TRIX kreuzt 0"] = ev(kr(f(talib.TRIX(c)), 0)); A["CMO kreuzt 0"] = ev(kr(f(talib.CMO(c)), 0))
    A["MFI kreuzt 50"] = ev(kr(f(talib.MFI(h, l, c, v)), 50)); A["ROC kreuzt 0"] = ev(kr(f(talib.ROC(c, 10)), 0))
    e = f(talib.EMA(c, 20)); at = f(talib.ATR(h, l, c)); A["Keltner-Ausbruch"] = ev(np.where((c > e + 2 * at) & (np.r_[0, (c - e - 2 * at)[:-1]] <= 0), 1, np.where((c < e - 2 * at) & (np.r_[0, (c - e + 2 * at)[:-1]] >= 0), -1, 0)))
    s_, ls_ = talib.HT_SINE(c); A["HT-Sinus-Kreuz"] = ev(kr(f(s_), f(ls_)))
    return A
@numba.njit
def sim(idx, d, t_end, minute_t, C, kost, hold_s):
    # idx: 1m-Index des Einstiegs (Eroeffnung = Schluss der Signalkerze), hold_s: Haltedauer in Sekunden oder bis t_end (Sitzungsende)
    n = len(idx); res = np.zeros(n); ok = np.zeros(n, np.bool_); frei = -1
    for z in range(n):
        i = idx[z]
        if i <= frei: continue
        tz = minute_t[i] + hold_s
        if t_end[z] > 0 and tz > t_end[z]: tz = t_end[z]
        j = i
        while j + 1 < len(C) and minute_t[j + 1] <= tz: j += 1
        if j == i: continue
        res[z] = d[z] * (C[j] - C[i]) - kost; ok[z] = True; frei = j
    return res, ok
sek = lambda ix: np.asarray((ix - pd.Timestamp(0, tz='UTC')) // pd.Timedelta('1s'), np.int64)   # Index-Aufloesung (ms/ns) egal
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
rows = []; rng = np.random.default_rng(3)
def markt_lauf(mk, m1, LTFs, HTFs, holds, kost, fenster, einheit):
    T1 = m1.t.to_numpy(np.int64); C1 = (m1.c.to_numpy(float) if einheit == "pkt" else np.log(m1.c.to_numpy(float)) * 1e4)
    ny = pd.to_datetime(T1, unit="s", utc=True).tz_convert("America/New_York"); nm = (ny.hour * 60 + ny.minute).to_numpy(); jahr = ny.year.to_numpy()
    sess_end = np.zeros(len(T1), np.int64)
    if mk == "MNQ":
        dd = ny.strftime("%Y%m%d").to_numpy(); e = pd.Series(np.where(nm < 960, T1, -1)).groupby(dd).transform("max").to_numpy(); sess_end = np.minimum(e + 60, e + 60)
    idx1 = pd.DatetimeIndex(pd.to_datetime(T1, unit="s", utc=True))
    agg = dict(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"))
    HT = {}
    for htf in HTFs:
        xh = m1.set_index(idx1).resample(htf).agg(**agg).dropna(); st = zustaende(xh)
        ende = xh.index + pd.Timedelta(htf)                       # HTF-Wert gilt erst ab Schluss der HTF-Kerze
        pos = np.searchsorted(sek(ende), T1, side="right") - 1
        HT[htf] = {k: np.where(pos >= 0, v_[np.clip(pos, 0, None)], 0) for k, v_ in st.items()}
    for ltf in LTFs:
        xl = m1.set_index(idx1).resample(ltf).agg(**agg).dropna(); A = ausloeser(xl)
        lende = sek(xl.index + pd.Timedelta(ltf)); i1 = np.searchsorted(T1, lende)          # erste 1m-Kerze NACH Schluss der LTF-Kerze
        gueltig = i1 < len(T1)
        for an, sg in A.items():
            m_ = (sg != 0) & gueltig; ii = i1[m_]; dd_ = sg[m_].astype(np.int64)
            ok = fenster(nm[ii]); ii, dd_ = ii[ok], dd_[ok]
            if len(ii) < 50: continue
            kombis = [("allein", None, None)] + [(f"{htf} {sn}", htf, sn) for htf in HTFs for sn in HT[htf]]
            for kn, htf, sn in kombis:
                for modus in (("zustimmend", "widersprechend") if htf else ("alle",)):
                    if htf:
                        hs = HT[htf][sn][ii]; sel = (hs == dd_) if modus == "zustimmend" else (hs == -dd_)
                    else: sel = np.ones(len(ii), bool)
                    I, D = ii[sel], dd_[sel]
                    if len(I) < 40: continue
                    for hold in holds:
                        for ko in ("mit", "Muenze"):
                            D2 = D if ko == "mit" else rng.choice(np.array([-1, 1]), len(D))
                            te = sess_end[I] if (mk == "MNQ") else np.zeros(len(I), np.int64)
                            r, ok2 = sim(I, D2, te, T1, C1, kost, hold if hold > 0 else 10**9)
                            r = r[ok2]; p = np.where(jahr[I[ok2]] <= 2023, 0, np.where(jahr[I[ok2]] <= 2025, 1, 2))
                            if len(r) < 30: continue
                            z = dict(Markt=mk, LTF=ltf, Ausloeser=an, HTF_Filter=kn, Modus=modus, Halten=hold, Kontrolle=ko, N=len(r))
                            for k_, lab in enumerate("LPT"): z[f"PF_{lab}"] = round(pf(r[p == k_]), 2)
                            rows.append(z)
            print(mk, ltf, an, f"{time.time() - t0:.0f}s, Zeilen {len(rows)}", flush=True)
mnq = markt.lade("MNQ").reset_index(drop=True)
markt_lauf("MNQ", mnq, ("1min", "5min"), ("15min", "60min", "240min", "1D"), (1800, 7200, 0), 1.74, lambda m: (m >= 570) & (m < 930), "pkt")
btc = markt.lade("BTC").reset_index(drop=True)
markt_lauf("BTC", btc, ("15min", "1h"), ("4h", "1D", "1W"), (86400, 3 * 86400), 8.0, lambda m: m >= 0, "bp")
X = pd.DataFrame(rows); X["besteht"] = (X.PF_L > 1) & (X.PF_P > 1) & (X.PF_T > 1); X.to_csv("nacht/r303_mtf.csv.gz", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 300)
for mk in ("MNQ", "BTC"):
    Y = X[X.Markt == mk]; print(f"\n################ {mk}: {len(Y[Y.Kontrolle == 'mit'])} Kombinationen")
    print(Y.groupby(["Modus", "Kontrolle"]).agg(Var=("besteht", "size"), bestanden=("besteht", "mean"), PF_L=("PF_L", "median"), PF_P=("PF_P", "median"), PF_T=("PF_T", "median")).round(3).to_string())
    for (mo, ko), g in Y.groupby(["Modus", "Kontrolle"]):
        y = g.copy(); y["s"] = np.minimum(y.PF_L, y.PF_P); y = y.sort_values("s", ascending=False).head(50)
        print(f"  Auswahl-Test {mo:15s} {ko:7s}: Top-50 -> PF 2026 Median {y.PF_T.median():.2f} ({(y.PF_T > 1).mean():.0%} > 1)")
    m = Y[(Y.Kontrolle == "mit") & (Y.Modus == "zustimmend")]
    print("  Bestanden-Anteil (zustimmend) je HTF-Zeitebene:", m.assign(h=m.HTF_Filter.str.split(" ").str[0]).groupby("h").besteht.mean().round(3).to_dict())
    print("  je Ausloeser (Top 10):", m.groupby("Ausloeser").besteht.mean().sort_values(ascending=False).head(10).round(3).to_dict())
    print(m[m.besteht].assign(s=lambda q: np.minimum(q.PF_L, q.PF_P)).sort_values("s", ascending=False).head(15).drop(columns=["Markt", "Kontrolle", "s"]).to_string(index=False))
