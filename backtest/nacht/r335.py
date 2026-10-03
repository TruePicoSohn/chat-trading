# Runde 335 = Runde 301 NEU auf echten Binance-24/7-Daten (r301 lief auf CME-Zeiten ohne Samstag). Sonst unveraendert.
# Runde 301: BTC INDIKATOR-BIBLIOTHEK (neu fuer BTC) x FILTER x ZEITRAHMEN. Binance BTCUSDT 09/2021-09/2026.
# Regeln erzeugen einen Positions-Zustand (+1/-1/0), gehandelt zum naechsten Bar. Modi: Long/Short (Vantage: 8 Bp je Runde + Swap Long 0,019 %/Tag)
# und Nur-Long (Binance Spot: 20 Bp je Runde). Zeitrahmen 1h / 4h / 1D. Filter: keiner | ADX>25 | Choppiness<50 | Volatilitaet ueber Jahresmedian | Tages-SMA200-Richtung.
# Kontrollen: "gegen" (Long/Short gespiegelt) und Muenze (zufaellige Position mit gleicher Wechselhaeufigkeit). Lernen bis 2023 | Pruefen 2024-25 | Test 2026.
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt
b = pd.read_parquet("daten/btc_binance_1m_247.parquet"); b["ts"] = pd.to_datetime(b.t, unit="s", utc=True); b = b.set_index("ts")   # r335: ECHTE 24/7-Daten
DAY = b.c.resample("1D").last().dropna(); SMA200 = DAY.rolling(200).mean()
@numba.njit
def supertrend(h, l, c, atr, m):
    n = len(c); d = np.ones(n); up = np.zeros(n); dn = np.zeros(n)
    for i in range(1, n):
        mid = (h[i] + l[i]) / 2; ub = mid + m * atr[i]; lb = mid - m * atr[i]
        up[i] = ub if (ub < up[i - 1] or c[i - 1] > up[i - 1]) else up[i - 1]
        dn[i] = lb if (lb > dn[i - 1] or c[i - 1] < dn[i - 1]) else dn[i - 1]
        d[i] = 1 if c[i] > up[i - 1] else (-1 if c[i] < dn[i - 1] else d[i - 1])
    return d
@numba.njit
def psar(h, l, af0, afm):
    n = len(h); d = np.ones(n); sar = l[0]; ep = h[0]; af = af0; tr = 1
    for i in range(1, n):
        sar = sar + af * (ep - sar)
        if tr == 1:
            if l[i] < sar: tr = -1; sar = ep; ep = l[i]; af = af0
            elif h[i] > ep: ep = h[i]; af = min(af + af0, afm)
        else:
            if h[i] > sar: tr = 1; sar = ep; ep = h[i]; af = af0
            elif l[i] < ep: ep = l[i]; af = min(af + af0, afm)
        d[i] = tr
    return d
@numba.njit
def kama(c, n, f, s):
    out = np.copy(c); fs = 2 / (f + 1); ss = 2 / (s + 1)
    for i in range(n, len(c)):
        ch = abs(c[i] - c[i - n]); vol = 0.0
        for j in range(i - n + 1, i + 1): vol += abs(c[j] - c[j - 1])
        er = ch / vol if vol > 0 else 0; sc = (er * (fs - ss) + ss) ** 2; out[i] = out[i - 1] + sc * (c[i] - out[i - 1])
    return out
@numba.njit
def _zustand(ein_l, ein_s, aus_l, aus_s):          # Einstieg/Ausstieg-Bedingungen -> gehaltener Zustand
    n = len(ein_l); p = np.zeros(n); cur = 0
    for i in range(n):
        if cur == 1 and aus_l[i]: cur = 0
        if cur == -1 and aus_s[i]: cur = 0
        if ein_l[i]: cur = 1
        elif ein_s[i]: cur = -1
        p[i] = cur
    return p
def zustand(a, b_, c_, d_):
    f = lambda z: np.nan_to_num(np.asarray(z, dtype=float)).astype(np.bool_)
    return _zustand(f(a), f(b_), f(c_), f(d_))
def regeln(x):
    o, h, l, c, v, bu, se = (x[k].to_numpy(float) for k in ("o", "h", "l", "c", "v", "buy", "sell")); S = pd.Series(c)
    tr = np.maximum(h - l, np.maximum(abs(h - np.r_[c[0], c[:-1]]), abs(l - np.r_[c[0], c[:-1]]))); atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    ema = lambda a, n: pd.Series(a).ewm(span=n, adjust=False).mean().to_numpy(); sma = lambda a, n: pd.Series(a).rolling(n).mean().to_numpy()
    wma = lambda a, n: pd.Series(a).rolling(n).apply(lambda w: np.dot(w, np.arange(1, n + 1)) / (n * (n + 1) / 2), raw=True).to_numpy()
    R = {}
    R["Supertrend 10/3"] = supertrend(h, l, c, atr, 3.0)
    tk = (pd.Series(h).rolling(9).max() + pd.Series(l).rolling(9).min()).to_numpy() / 2; kj = (pd.Series(h).rolling(26).max() + pd.Series(l).rolling(26).min()).to_numpy() / 2
    sa = pd.Series((tk + kj) / 2).shift(26).to_numpy(); sb = ((pd.Series(h).rolling(52).max() + pd.Series(l).rolling(52).min()) / 2).shift(26).to_numpy()
    R["Ichimoku Wolke+TK"] = np.where((c > np.fmax(sa, sb)) & (tk > kj), 1, np.where((c < np.fmin(sa, sb)) & (tk < kj), -1, 0))
    for n in (21, 55):
        hma = wma(2 * wma(c, n // 2) - wma(c, n), int(np.sqrt(n))); R[f"HMA {n} Steigung"] = np.sign(np.r_[0, np.diff(hma)])
    R["KAMA 10/2/30"] = np.sign(c - kama(c, 10, 2, 30))
    R["Parabolic SAR"] = psar(h, l, 0.02, 0.2)
    up_, dn_ = np.r_[0, np.diff(h)], -np.r_[0, np.diff(l)]; pdm = np.where((up_ > dn_) & (up_ > 0), up_, 0); mdm = np.where((dn_ > up_) & (dn_ > 0), dn_, 0)
    pdi = 100 * pd.Series(pdm).ewm(alpha=1 / 14).mean().to_numpy() / atr; mdi = 100 * pd.Series(mdm).ewm(alpha=1 / 14).mean().to_numpy() / atr
    adx = pd.Series(100 * abs(pdi - mdi) / (pdi + mdi + 1e-9)).ewm(alpha=1 / 14).mean().to_numpy()
    R["DMI (+DI/-DI, ADX>20)"] = np.where((pdi > mdi) & (adx > 20), 1, np.where((mdi > pdi) & (adx > 20), -1, 0))
    au = 100 * pd.Series(h).rolling(26).apply(np.argmax, raw=True).to_numpy() / 25; ad = 100 * pd.Series(l).rolling(26).apply(np.argmin, raw=True).to_numpy() / 25
    R["Aroon 25"] = zustand((au > 70) & (ad < 30), (ad > 70) & (au < 30), au < 50, ad < 50)
    vp = pd.Series(abs(h - np.r_[l[0], l[:-1]])).rolling(14).sum().to_numpy(); vm = pd.Series(abs(l - np.r_[h[0], h[:-1]])).rolling(14).sum().to_numpy(); ts = pd.Series(tr).rolling(14).sum().to_numpy()
    R["Vortex 14"] = np.sign(vp / ts - vm / ts)
    tp = (h + l + c) / 3; md = pd.Series(tp).rolling(20).apply(lambda w: np.mean(abs(w - w.mean())), raw=True).to_numpy(); cci = (tp - sma(tp, 20)) / (0.015 * md + 1e-9)
    R["CCI 20 Momentum"] = zustand(cci > 100, cci < -100, cci < 0, cci > 0)
    mid = sma(c, 20); sd = pd.Series(c).rolling(20).std().to_numpy(); bw = 4 * sd / mid; q = pd.Series(bw).rolling(120).quantile(0.2).shift(1).to_numpy(); sq = np.r_[False, (bw <= q)[:-1]]
    R["Bollinger-Squeeze-Ausbruch"] = zustand(sq & (c > mid + 2 * sd), sq & (c < mid - 2 * sd), c < mid, c > mid)
    e20 = ema(c, 20); R["Keltner-Ausbruch 2 ATR"] = zustand(c > e20 + 2 * atr, c < e20 - 2 * atr, c < e20, c > e20)
    hh, ll = pd.Series(h).rolling(10).max().to_numpy(), pd.Series(l).rolling(10).min().to_numpy(); val = np.clip(2 * ((h + l) / 2 - ll) / (hh - ll + 1e-9) - 1, -0.999, 0.999)
    fz = pd.Series(0.5 * np.log((1 + val) / (1 - val))).ewm(span=3).mean().to_numpy(); R["Fisher 10"] = np.sign(fz - np.r_[0, fz[:-1]])
    d_ = S.diff(); rs = d_.clip(lower=0).ewm(alpha=1 / 14).mean() / (-d_.clip(upper=0)).ewm(alpha=1 / 14).mean(); rsi = (100 - 100 / (1 + rs)).to_numpy()
    st = pd.Series(rsi); k_ = ((st - st.rolling(14).min()) / (st.rolling(14).max() - st.rolling(14).min() + 1e-9)).rolling(3).mean().to_numpy()
    R["StochRSI Rueckkehr"] = zustand(k_ < 0.1, k_ > 0.9, k_ > 0.8, k_ < 0.2)
    rs2 = d_.clip(lower=0).ewm(alpha=0.5).mean() / (-d_.clip(upper=0)).ewm(alpha=0.5).mean(); r2 = (100 - 100 / (1 + rs2)).to_numpy()
    R["RSI(2) Rueckkehr"] = zustand(r2 < 10, r2 > 90, r2 > 70, r2 < 30)
    obv = np.cumsum(np.sign(np.r_[0, np.diff(c)]) * v); R["OBV ueber EMA20"] = np.sign(obv - ema(obv, 20))
    tbr = ema(bu / (bu + se + 1e-9), 20); R["Taker-Kaufanteil EMA20 > 50 %"] = np.sign(tbr - 0.5)
    hac = (o + h + l + c) / 4; hao = np.copy(o)
    for i in range(1, len(o)): hao[i] = (hao[i - 1] + hac[i - 1]) / 2
    col = np.sign(hac - hao); R["Heikin-Ashi 2 gleiche"] = zustand((col == 1) & (np.r_[0, col[:-1]] == 1), (col == -1) & (np.r_[0, col[:-1]] == -1), col == -1, col == 1)
    ce_l = pd.Series(h).rolling(22).max().to_numpy() - 3 * atr; ce_s = pd.Series(l).rolling(22).min().to_numpy() + 3 * atr
    R["Chandelier 22/3"] = zustand(c > ce_s, c < ce_l, c < ce_l, c > ce_s)
    wr = -100 * (pd.Series(h).rolling(14).max().to_numpy() - c) / (pd.Series(h).rolling(14).max().to_numpy() - pd.Series(l).rolling(14).min().to_numpy() + 1e-9)
    R["Williams %R Momentum"] = zustand(wr > -20, wr < -80, wr < -50, wr > -50)
    mfi_r = pd.Series(np.where(np.r_[0, np.diff(tp)] > 0, tp * v, 0)).rolling(14).sum() / pd.Series(np.where(np.r_[0, np.diff(tp)] < 0, tp * v, 0)).rolling(14).sum()
    mfi = (100 - 100 / (1 + mfi_r)).to_numpy(); R["MFI 14 Rueckkehr"] = zustand(mfi < 20, mfi > 80, mfi > 50, mfi < 50)
    chop = 100 * np.log10(pd.Series(tr).rolling(14).sum().to_numpy() / (pd.Series(h).rolling(14).max() - pd.Series(l).rolling(14).min()).to_numpy()) / np.log10(14)
    rv = pd.Series(np.log(c)).diff().rolling(20).std(); rvm = rv.rolling(len(c) // 5 if len(c) > 1000 else 250, min_periods=100).median()
    F = {"kein": np.ones(len(c)), "ADX>25": (adx > 25).astype(float), "Chop<50": (chop < 50).astype(float), "Vol hoch": (rv > rvm).to_numpy().astype(float)}
    return R, F
rows = []; rng = np.random.default_rng(1)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
for tf, bars_tag in (("1h", 24), ("4h", 6), ("1D", 1)):
    x = b.resample(tf).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), buy=("buy", "sum"), sell=("sell", "sum")).dropna()
    R, F = regeln(x); ret = np.log(x.c).diff().fillna(0).to_numpy() * 1e4; per = np.where(x.index.year <= 2023, 0, np.where(x.index.year <= 2025, 1, 2))
    trend = np.sign(x.c.to_numpy() - SMA200.reindex(x.index, method="ffill").to_numpy()); F["SMA200-Richtung"] = None
    for (rn, pos0), fn in itertools.product(R.items(), F):
        pos_raw = np.nan_to_num(np.asarray(pos0, float))
        if fn == "SMA200-Richtung": pos_raw = np.where(np.sign(pos_raw) == trend, pos_raw, 0)
        else: pos_raw = pos_raw * F[fn]
        for modus in ("L/S Vantage", "Long Binance"):
            p = pos_raw if modus.startswith("L/S") else np.clip(pos_raw, 0, None)
            kost = 8 if modus.startswith("L/S") else 20; swap = 1.9 / bars_tag if modus.startswith("L/S") else 0
            ctrl = [("mit", p)]
            if modus.startswith("L/S"): ctrl.append(("gegen", -p))
            wechsel = np.abs(np.diff(np.r_[0, p])).sum(); mz = np.zeros(len(p)); ch = rng.random(len(p)) < wechsel / max(len(p), 1); cur = 0
            for i in range(len(p)):
                if ch[i]: cur = rng.choice([-1, 1, 0]) if modus.startswith("L/S") else rng.choice([0, 1])
                mz[i] = cur
            ctrl.append(("Muenze", mz))
            for mn, pp in ctrl:
                ps = np.r_[0, pp[:-1]]; r = ps * ret - np.abs(np.diff(np.r_[0, pp])) * kost / 2 * 2 / 2 - np.where(ps > 0, swap, 0)
                r = ps * ret - np.abs(np.diff(np.r_[0, ps])) * kost / 2 - np.where(ps > 0, swap, 0)
                z = dict(TF=tf, Regel=rn, Filter=fn, Modus=modus, Kontrolle=mn, Wechsel_Jahr=round(np.abs(np.diff(ps)).sum() / 2 / 5, 1), Zeit_im_Markt=round((ps != 0).mean(), 2))
                for k, lab in enumerate("LPT"):
                    w = r[per == k]; z[f"PF_{lab}"] = round(pf(w[w != 0]), 2); z[f"%_{lab}"] = round(w.sum() / 100, 1)
                rows.append(z)
    print(tf, "fertig", flush=True)
X = pd.DataFrame(rows); X["besteht"] = (X.PF_L > 1) & (X.PF_P > 1) & (X.PF_T > 1); X.to_csv("nacht/r335_btc_indikatoren_247.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
for modus in ("L/S Vantage", "Long Binance"):
    Y = X[X.Modus == modus]; print(f"\n######## {modus}")
    print(Y.groupby("Kontrolle").agg(Var=("besteht", "size"), bestanden=("besteht", "mean"), PF_L=("PF_L", "median"), PF_P=("PF_P", "median"), PF_T=("PF_T", "median")).round(2).to_string())
    for ko in Y.Kontrolle.unique():
        y = Y[Y.Kontrolle == ko].copy(); y["s"] = np.minimum(y.PF_L, y.PF_P); y = y.sort_values("s", ascending=False).head(20)
        print(f"  Auswahl-Test {ko}: Top-20 -> PF 2026 Median {y.PF_T.median():.2f} ({(y.PF_T > 1).mean():.0%} > 1)")
    m = Y[Y.Kontrolle == "mit"]
    print("  Bestanden-Anteil je Regel (alle TF/Filter):"); print(m.groupby("Regel").besteht.mean().sort_values(ascending=False).round(2).head(12).to_string())
    print("  Bestanden-Anteil je Filter:", m.groupby("Filter").besteht.mean().round(2).to_dict(), "| je TF:", m.groupby("TF").besteht.mean().round(2).to_dict())
    print(m[m.besteht].sort_values("PF_T", ascending=False).head(15).drop(columns=["Modus", "Kontrolle"]).to_string(index=False))
