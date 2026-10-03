# Runde 302a: 100+ NEUE INDIKATOR-STRATEGIEN (TA-Lib) fuer MNQ (intraday 5m/15m, RTH, flat 16:00, Lucid-tauglich) und BTC (4h / 1D, Long/Short Vantage).
# Je Indikator Momentum- und/oder Rueckkehr-Regel + 61 Kerzenmuster. Einstieg naechste Kerze, Ausstieg nach N Kerzen (MNQ 6/12 bzw. Sitzungsende; BTC 6/12 Kerzen),
# nicht ueberlappend. Kosten: MNQ 2,48 $ + 1 Tick je Seite (1,74 Pkt je Runde), BTC 8 Bp. Kontrollen gegen / Muenze. Lernen bis 2023 | Pruefen 2024-25 | Test 2026.
import sys, itertools, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, talib, markt
t0 = time.time()
def regeln(o, h, l, c, v):
    R = {}; f = lambda a: np.nan_to_num(np.asarray(a, float))
    def osz(name, x, lo, hi, mitte):                     # Oszillator: Rueckkehr (unter lo kaufen) und Momentum (ueber hi kaufen)
        x = f(x); kr = lambda a, b_: (a > b_) & (np.r_[a[0], a[:-1]] <= np.r_[b_[0] if np.ndim(b_) else b_, (b_[:-1] if np.ndim(b_) else b_)])
        R[f"{name} Rueckkehr"] = np.where(x < lo, 1, np.where(x > hi, -1, 0)); R[f"{name} Momentum"] = np.where(x > hi, 1, np.where(x < lo, -1, 0))
        R[f"{name} Mittellinie"] = np.sign(x - mitte)
    osz("RSI14", talib.RSI(c, 14), 30, 70, 50); osz("RSI7", talib.RSI(c, 7), 20, 80, 50)
    k, d = talib.STOCH(h, l, c); osz("STOCH", k, 20, 80, 50); fk, fd = talib.STOCHF(h, l, c); osz("STOCHF", fk, 20, 80, 50)
    sk, sd = talib.STOCHRSI(c); osz("STOCHRSI", sk, 20, 80, 50); osz("WILLR", talib.WILLR(h, l, c), -80, -20, -50)
    osz("CCI", talib.CCI(h, l, c), -100, 100, 0); osz("CMO", talib.CMO(c), -50, 50, 0); osz("MFI", talib.MFI(h, l, c, v), 20, 80, 50)
    osz("ULTOSC", talib.ULTOSC(h, l, c), 30, 70, 50); osz("ROC10", talib.ROC(c, 10), -1, 1, 0); osz("BOP", talib.SMA(talib.BOP(o, h, l, c), 14), -0.2, 0.2, 0)
    osz("AROONOSC", talib.AROONOSC(h, l), -50, 50, 0)
    for nm, x in (("MACD", talib.MACD(c)[2]), ("PPO", talib.PPO(c)), ("APO", talib.APO(c)), ("TRIX", talib.TRIX(c)), ("MOM10", talib.MOM(c, 10)),
                  ("LINREG-Steigung", talib.LINEARREG_SLOPE(c, 14)), ("ADOSC", talib.ADOSC(h, l, c, v)), ("HT_DCPHASE-Sinus", talib.HT_SINE(c)[0] - talib.HT_SINE(c)[1])):
        R[f"{nm} Vorzeichen"] = np.sign(f(x))
    for nm, ma in (("EMA20", talib.EMA(c, 20)), ("SMA50", talib.SMA(c, 50)), ("KAMA", talib.KAMA(c)), ("T3", talib.T3(c)), ("TEMA", talib.TEMA(c)), ("DEMA", talib.DEMA(c)),
                   ("TRIMA", talib.TRIMA(c)), ("WMA20", talib.WMA(c, 20)), ("MAMA", talib.MAMA(c)[0]), ("HT_TRENDLINE", talib.HT_TRENDLINE(c)), ("TSF", talib.TSF(c)), ("MIDPOINT", talib.MIDPOINT(c))):
        R[f"Kurs ueber {nm}"] = np.sign(c - f(ma)); R[f"{nm} Steigung"] = np.sign(np.r_[0, np.diff(f(ma))])
    R["SAR"] = np.sign(c - f(talib.SAR(h, l))); R["SAREXT"] = np.sign(c - np.abs(f(talib.SAREXT(h, l))))
    up, mid, lo_ = talib.BBANDS(c, 20); R["Bollinger Rueckkehr"] = np.where(c < f(lo_), 1, np.where(c > f(up), -1, 0)); R["Bollinger Ausbruch"] = -R["Bollinger Rueckkehr"]
    pdi, mdi, adx = talib.PLUS_DI(h, l, c), talib.MINUS_DI(h, l, c), talib.ADX(h, l, c); R["DMI"] = np.sign(f(pdi) - f(mdi)); R["DMI ADX>25"] = np.where(f(adx) > 25, R["DMI"], 0)
    R["OBV Steigung"] = np.sign(np.r_[0, np.diff(f(talib.EMA(talib.OBV(c, v), 10)))]); R["AD Steigung"] = np.sign(np.r_[0, np.diff(f(talib.EMA(talib.AD(h, l, c, v), 10)))])
    R["HT_TRENDMODE x Steigung"] = f(talib.HT_TRENDMODE(c)) * np.sign(np.r_[0, np.diff(f(talib.HT_TRENDLINE(c)))])
    for fn in talib.get_function_groups()["Pattern Recognition"]:
        R[f"Kerze {fn[3:]}"] = np.sign(f(getattr(talib, fn)(o, h, l, c)))
    return R
@numba.njit
def sim(sig, ret_fwd_c, sess, N, kost, flip):   # Einstieg am Bar i+1 (Eroeffnung ~ Schluss i), N Bars halten oder Sitzungsende
    n = len(sig); out = []; i = 0
    while i < n - 1:
        s = sig[i]
        if s != 0:
            j = i; k = 0
            while k < N and j + 1 < n and sess[j + 1] == sess[i]: j += 1; k += 1
            if j > i: out.append((i, flip * s * (ret_fwd_c[j] - ret_fwd_c[i]) - kost)); i = j; continue
        i += 1
    return out
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
rows = []; rng = np.random.default_rng(2)
def lauf(markt_name, tf, x, sess, Ns, kost, einheit):
    o, h, l, c, v = (x[k].to_numpy(float) for k in "ohlcv"); R = regeln(o, h, l, c, v)
    cc = c.copy() if einheit == "pkt" else np.log(c) * 1e4
    per = np.where(x.index.year <= 2023, 0, np.where(x.index.year <= 2025, 1, 2))
    for (rn, sg), N in itertools.product(R.items(), Ns):
        sg = np.nan_to_num(sg).astype(np.int64); sgs = np.r_[0, sg[:-1]] if False else sg
        if (sg != 0).sum() < 30: continue
        flips = {"mit": 1, "gegen": -1}
        for mn in ("mit", "gegen", "Muenze"):
            s2 = sg.copy()
            if mn == "Muenze": s2 = np.where(sg != 0, rng.choice(np.array([-1, 1]), len(sg)), 0)
            res = sim(s2, cc, sess, N, kost, flips.get(mn, 1))
            if len(res) < 30: continue
            idx = np.array([a for a, _ in res]); r = np.array([b_ for _, b_ in res]); p = per[idx]
            z = dict(Markt=markt_name, TF=tf, Regel=rn, Halten=N, Kontrolle=mn, N=len(r), je_Tag=round(len(r) / 1250, 2))
            for k_, lab in enumerate("LPT"): z[f"PF_{lab}"] = round(pf(r[p == k_]), 2)
            rows.append(z)
# MNQ intraday (nur RTH-Kerzen, Sitzung = Tag)
d = markt.lade("MNQ").reset_index(drop=True); ts = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d.index = ts
nm = ts.dt.hour * 60 + ts.dt.minute; d = d[(nm.values >= 570) & (nm.values < 960)]
for tf in ("5min", "15min"):
    x = d.resample(tf).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum")).dropna()
    x = x[(x.index.hour * 60 + x.index.minute < 945)]                     # letzte Signale vor 15:45
    sess = x.index.strftime("%Y%m%d").astype(int).to_numpy()
    lauf("MNQ", tf, x, sess, (6, 12, 999), 1.74, "pkt"); print("MNQ", tf, f"{time.time() - t0:.0f}s", flush=True)
# BTC
b = markt.lade("BTC").reset_index(drop=True); b.index = pd.to_datetime(b.t, unit="s", utc=True)
for tf in ("4h", "1D"):
    x = b.resample(tf).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum")).dropna()
    lauf("BTC", tf, x, np.zeros(len(x), np.int64), (6, 12), 8.0, "bp"); print("BTC", tf, f"{time.time() - t0:.0f}s", flush=True)
X = pd.DataFrame(rows); X["besteht"] = (X.PF_L > 1) & (X.PF_P > 1) & (X.PF_T > 1); X.to_csv("nacht/r302a_strategien.csv.gz", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
print(f"\nRegeln je Markt: {X[X.Kontrolle == 'mit'].groupby('Markt').Regel.nunique().to_dict()}")
for mk in ("MNQ", "BTC"):
    Y = X[X.Markt == mk]; print(f"\n######## {mk}")
    print(Y.groupby("Kontrolle").agg(Var=("besteht", "size"), bestanden=("besteht", "mean"), PF_L=("PF_L", "median"), PF_P=("PF_P", "median"), PF_T=("PF_T", "median")).round(3).to_string())
    for ko in ("mit", "gegen", "Muenze"):
        y = Y[Y.Kontrolle == ko].copy(); y["s"] = np.minimum(y.PF_L, y.PF_P); y = y.sort_values("s", ascending=False).head(30)
        print(f"  Auswahl-Test {ko}: Top-30 -> PF 2026 Median {y.PF_T.median():.2f} ({(y.PF_T > 1).mean():.0%} > 1)")
    m = Y[(Y.Kontrolle == "mit") & Y.besteht].sort_values("PF_T", ascending=False)
    print(f"  Bestanden (mit): {len(m)}"); print(m.head(20).drop(columns=["Markt", "Kontrolle"]).to_string(index=False))
