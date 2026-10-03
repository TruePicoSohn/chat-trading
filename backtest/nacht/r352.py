# Runde 352 = Runde 312 auf ALLEN HANDELSZEITEN (Nutzer: alle Indikatoren/Filter auf allen Zeiten). Basis r312: TRADINGVIEW-COMMUNITY-INDIKATOREN (nicht in TA-Lib, bisher nie getestet), kreuz und quer ueber Zeitebenen (Engine aus r303):
# Supertrend, UT Bot, HalfTrend (vereinfacht), SSL-Kanal, QQE (vereinfacht), Hull, WaveTrend, Chandelier Exit, Range Filter, Squeeze Momentum (LazyBear), McGinley,
# Schaff Trend Cycle, Ehlers Fisher, KST, TSI, Laguerre-RSI, SMI, Vortex, Elder Impulse, Alligator/Fractals, ALMA, ZLEMA, VWMA, Coppock, DPO, Klinger, Force Index,
# RVI, Connors-RSI, Effizienz-Verhaeltnis, Nadaraya-Watson (nicht nachmalend), Camarilla H3/H4. Je Indikator: Zustand (HTF-Filter) und Ausloeser (LTF).
# MNQ: LTF 5m/15m, HTF 60m/240m/1D, 09:30-15:30, flat 16:00, halten 30/120 Min/Sitzungsende, 1,74 Pkt. BTC (Binance 24/7): LTF 1h/4h, HTF 4h/1D/1W, halten 1/3 Tage, 8 Bp.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, talib, time, markt
exec(open("nacht/r303.py").read().split("def zustaende(x):")[0].split("t0 = time.time()")[0]); t0 = time.time()
src = open("nacht/r303.py").read(); exec("@numba.njit\ndef sim" + src.split("@numba.njit\ndef sim")[1].split("mnq = markt.lade")[0])
f = lambda a: np.nan_to_num(np.asarray(a, float))

@numba.njit
def _trail(c, hi_band, lo_band):
    # Supertrend-artig: Richtung kippt, wenn Schluss das gegenueberliegende Band durchbricht
    n = len(c); d = np.zeros(n); up = lo_band.copy(); dn = hi_band.copy(); dir_ = 1
    for i in range(1, n):
        if not (np.isfinite(up[i]) and np.isfinite(dn[i])): d[i] = dir_; continue
        if np.isfinite(up[i - 1]) and c[i - 1] > up[i - 1]: up[i] = max(up[i], up[i - 1])
        if np.isfinite(dn[i - 1]) and c[i - 1] < dn[i - 1]: dn[i] = min(dn[i], dn[i - 1])
        if dir_ == 1 and c[i] < up[i]: dir_ = -1
        elif dir_ == -1 and c[i] > dn[i]: dir_ = 1
        d[i] = dir_
    return d
@numba.njit
def _ut(c, atr, key):
    n = len(c); ts = np.zeros(n); d = np.zeros(n)
    for i in range(1, n):
        nl = key * atr[i]
        if c[i] > ts[i - 1] and c[i - 1] > ts[i - 1]: ts[i] = max(ts[i - 1], c[i] - nl)
        elif c[i] < ts[i - 1] and c[i - 1] < ts[i - 1]: ts[i] = min(ts[i - 1], c[i] + nl)
        elif c[i] > ts[i - 1]: ts[i] = c[i] - nl
        else: ts[i] = c[i] + nl
        d[i] = 1 if c[i] > ts[i] else -1
    return d
@numba.njit
def _rangefilter(c, rng):
    n = len(c); filt = c.copy(); d = np.zeros(n); up = 0
    for i in range(1, n):
        r = rng[i] if np.isfinite(rng[i]) else 0.0
        if c[i] > filt[i - 1]: filt[i] = max(filt[i - 1], c[i] - r)
        else: filt[i] = min(filt[i - 1], c[i] + r)
        if filt[i] > filt[i - 1]: up = 1
        elif filt[i] < filt[i - 1]: up = -1
        d[i] = up
    return d
@numba.njit
def _mcg(c, n_):
    md = c.copy()
    for i in range(1, len(c)):
        if md[i - 1] > 0: md[i] = md[i - 1] + (c[i] - md[i - 1]) / (n_ * (c[i] / md[i - 1]) ** 4)
    return md
@numba.njit
def _laguerre(c, g):
    n = len(c); L0 = np.zeros(n); L1 = np.zeros(n); L2 = np.zeros(n); L3 = np.zeros(n); out = np.full(n, 0.5)
    L0[0] = L1[0] = L2[0] = L3[0] = c[0]
    for i in range(1, n):
        L0[i] = (1 - g) * c[i] + g * L0[i - 1]; L1[i] = -g * L0[i] + L0[i - 1] + g * L1[i - 1]
        L2[i] = -g * L1[i] + L1[i - 1] + g * L2[i - 1]; L3[i] = -g * L2[i] + L2[i - 1] + g * L3[i - 1]
        cu = max(L0[i] - L1[i], 0) + max(L1[i] - L2[i], 0) + max(L2[i] - L3[i], 0); cd = max(L1[i] - L0[i], 0) + max(L2[i] - L1[i], 0) + max(L3[i] - L2[i], 0)
        out[i] = cu / (cu + cd) if cu + cd > 0 else out[i - 1]
    return out
@numba.njit
def _nw(c, h, win):
    # Nadaraya-Watson Endpunkt (nur Vergangenheit), Gauss-Gewichte
    n = len(c); out = np.full(n, np.nan); w = np.exp(-(np.arange(win) ** 2) / (2 * h * h))
    for i in range(win, n):
        s = 0.0; ws = 0.0
        for k in range(win): s += c[i - k] * w[k]; ws += w[k]
        out[i] = s / ws
    return out
def _hold(sig):
    # +1/-1-Ereignisse halten bis zum naechsten Gegen-Ereignis
    return pd.Series(np.where(sig == 0, np.nan, sig)).ffill().fillna(0).to_numpy()

def indikatoren(x):
    o, h, l, c, v = (x[k].to_numpy(float) for k in "ohlcv"); n = len(c); I = {}
    atr10 = f(talib.ATR(h, l, c, 10)); hl2 = (h + l) / 2
    I["Supertrend 10/3"] = _trail(c, hl2 + 3 * atr10, hl2 - 3 * atr10)
    I["UT Bot 1/10"] = _ut(c, atr10, 1.0)
    hh2 = pd.Series(h).rolling(2).max().to_numpy(); ll2 = pd.Series(l).rolling(2).min().to_numpy(); I["HalfTrend (vereinf.)"] = _trail(c, hh2 + atr10 / 2, ll2 - atr10 / 2)
    sh, sl = f(talib.SMA(h, 10)), f(talib.SMA(l, 10)); I["SSL-Kanal 10"] = _hold(np.where(c > sh, 1, np.where(c < sl, -1, 0)))
    rsi_ma = f(talib.EMA(talib.RSI(c, 6), 5)); I["QQE (RSI6-EMA5 vs 50)"] = np.sign(rsi_ma - 50)
    hma = f(talib.WMA(2 * talib.WMA(c, 27) - talib.WMA(c, 55), 7)); I["Hull 55"] = np.sign(np.r_[0, np.diff(hma)])
    ap = (h + l + c) / 3; esa = f(talib.EMA(ap, 10)); dd = f(talib.EMA(np.abs(ap - esa), 10)); ci = (ap - esa) / (0.015 * dd + 1e-12); wt1 = f(talib.EMA(ci, 21)); wt2 = f(talib.SMA(wt1, 4))
    I["WaveTrend"] = np.sign(wt1 - wt2); I["_wt1"] = wt1; I["_wt2"] = wt2
    atr22 = f(talib.ATR(h, l, c, 22)); I["Chandelier 22/3"] = _trail(c, pd.Series(l).rolling(22).min().to_numpy() + 3 * atr22, pd.Series(h).rolling(22).max().to_numpy() - 3 * atr22)
    smr = f(talib.EMA(talib.EMA(np.abs(np.diff(c, prepend=c[0])), 100), 199)) * 3; I["Range Filter 100/3"] = _rangefilter(c, smr)
    bb_u, bb_m, bb_l = (f(z) for z in talib.BBANDS(c, 20, 2, 2)); kc_m = f(talib.SMA(c, 20)); kr = f(talib.SMA(talib.TRANGE(h, l, c), 20))
    sq_on = (bb_l > kc_m - 1.5 * kr) & (bb_u < kc_m + 1.5 * kr)
    mid = (pd.Series(h).rolling(20).max().to_numpy() + pd.Series(l).rolling(20).min().to_numpy()) / 2; mom = f(talib.LINEARREG(c - (mid + kc_m) / 2, 20))
    I["Squeeze-Momentum"] = np.sign(mom); I["_sq_on"] = sq_on.astype(float)
    md = _mcg(c, 14.0); I["McGinley 14"] = np.sign(c - md)
    macd = f(talib.EMA(c, 23)) - f(talib.EMA(c, 50)); st1 = f(talib.STOCHF(macd, macd, macd, 10, 3)[1]); stc = f(talib.EMA(st1, 3)); I["Schaff Trend Cycle"] = np.sign(stc - 50); I["_stc"] = stc
    hh = pd.Series(hl2).rolling(9).max().to_numpy(); ll = pd.Series(hl2).rolling(9).min().to_numpy(); val = np.clip(np.nan_to_num(0.66 * ((hl2 - ll) / (hh - ll + 1e-12) - 0.5)), -0.999, 0.999)
    val = pd.Series(val).ewm(alpha=0.33).mean().clip(-0.999, 0.999).to_numpy(); fish = pd.Series(0.5 * np.log((1 + val) / (1 - val))).ewm(alpha=0.5).mean().to_numpy(); I["Ehlers Fisher"] = np.sign(fish - np.r_[0, fish[:-1]])
    rc = lambda p: f(talib.ROC(c, p)); kst = f(talib.SMA(rc(10), 10)) + 2 * f(talib.SMA(rc(15), 10)) + 3 * f(talib.SMA(rc(20), 10)) + 4 * f(talib.SMA(rc(30), 15)); I["KST"] = np.sign(kst - f(talib.SMA(kst, 9)))
    pcd = np.diff(c, prepend=c[0]); tsi = f(talib.EMA(talib.EMA(pcd, 25), 13)) / (f(talib.EMA(talib.EMA(np.abs(pcd), 25), 13)) + 1e-12); I["TSI"] = np.sign(tsi - f(talib.EMA(tsi, 13)))
    lag = _laguerre(c, 0.5); I["Laguerre-RSI"] = np.sign(lag - 0.5); I["_lag"] = lag
    hh10 = pd.Series(h).rolling(10).max().to_numpy(); ll10 = pd.Series(l).rolling(10).min().to_numpy(); rel = c - (hh10 + ll10) / 2
    smi = f(talib.EMA(talib.EMA(rel, 3), 3)) / (0.5 * f(talib.EMA(talib.EMA(hh10 - ll10, 3), 3)) + 1e-12); I["SMI"] = np.sign(smi - f(talib.EMA(smi, 3)))
    vmp = pd.Series(np.abs(h - np.r_[l[0], l[:-1]])).rolling(14).sum().to_numpy(); vmm = pd.Series(np.abs(l - np.r_[h[0], h[:-1]])).rolling(14).sum().to_numpy(); I["Vortex"] = np.sign(vmp - vmm)
    e13 = f(talib.EMA(c, 13)); mh = f(talib.MACD(c)[2]); I["Elder Impulse"] = np.where((np.diff(e13, prepend=e13[0]) > 0) & (np.diff(mh, prepend=mh[0]) > 0), 1, np.where((np.diff(e13, prepend=e13[0]) < 0) & (np.diff(mh, prepend=mh[0]) < 0), -1, 0))
    smma = lambda p, s: pd.Series(hl2).ewm(alpha=1 / p).mean().shift(s).to_numpy(); jaw, teeth, lips = smma(13, 8), smma(8, 5), smma(5, 3)
    I["Alligator"] = np.where((lips > teeth) & (teeth > jaw), 1, np.where((lips < teeth) & (teeth < jaw), -1, 0))
    def alma(p, off=0.85, sig=6):
        m = off * (p - 1); s = p / sig; w = np.exp(-((np.arange(p) - m) ** 2) / (2 * s * s)); w /= w.sum(); return np.r_[np.full(p - 1, np.nan), np.convolve(c, w[::-1], "valid")]
    I["ALMA 9/21"] = np.sign(np.nan_to_num(alma(9) - alma(21)))
    lagz = 10; zl = f(talib.EMA(c + (c - np.r_[np.full(lagz, c[0]), c[:-lagz]]), 21)); I["ZLEMA 21"] = np.sign(np.diff(zl, prepend=zl[0]))
    vwma = pd.Series(c * v).rolling(20).sum().to_numpy() / (pd.Series(v).rolling(20).sum().to_numpy() + 1e-12); I["VWMA 20"] = np.sign(np.nan_to_num(c - vwma))
    cop = f(talib.WMA(rc(14) + rc(11), 10)); I["Coppock"] = np.sign(cop)
    dpo = c - pd.Series(c).rolling(20).mean().shift(11).to_numpy(); I["DPO 20"] = np.sign(np.nan_to_num(dpo))
    tp = h + l + c; trend = np.sign(np.diff(tp, prepend=tp[0])); vf = v * trend; kvo = f(talib.EMA(vf, 34)) - f(talib.EMA(vf, 55)); I["Klinger"] = np.sign(kvo - f(talib.EMA(kvo, 13)))
    fi = f(talib.EMA(np.diff(c, prepend=c[0]) * v, 13)); I["Force Index 13"] = np.sign(fi)
    rvi = f(talib.SMA((c - o), 10)) / (f(talib.SMA(h - l, 10)) + 1e-12); I["RVI 10"] = np.sign(rvi - f(talib.SMA(rvi, 4)))
    streak = np.zeros(n)
    for i in range(1, n): streak[i] = (streak[i - 1] + 1 if streak[i - 1] >= 0 else 1) if c[i] > c[i - 1] else ((streak[i - 1] - 1 if streak[i - 1] <= 0 else -1) if c[i] < c[i - 1] else 0)
    crsi = (f(talib.RSI(c, 3)) + f(talib.RSI(streak, 2)) + pd.Series(f(talib.ROC(c, 1))).rolling(100).rank(pct=True).fillna(0.5).to_numpy() * 100) / 3; I["Connors-RSI"] = np.sign(crsi - 50); I["_crsi"] = crsi
    er = np.abs(c - np.r_[np.full(10, c[0]), c[:-10]]) / (pd.Series(np.abs(np.diff(c, prepend=c[0]))).rolling(10).sum().to_numpy() + 1e-12)
    I["Effizienz > 0,3 mit Richtung"] = np.where(er > 0.3, np.sign(c - np.r_[np.full(10, c[0]), c[:-10]]), 0)
    nw = _nw(c, 8.0, 50); I["Nadaraya-Watson"] = np.sign(np.nan_to_num(np.diff(nw, prepend=np.nan))); I["_nw"] = nw; I["_nwe"] = f(talib.SMA(np.abs(c - np.nan_to_num(nw, nan=c[0])), 50)) * 3
    return I, (o, h, l, c, v)

def zustaende(x):
    I, _ = indikatoren(x); return {k: np.nan_to_num(v_).astype(np.int8) for k, v_ in I.items() if not k.startswith("_")}

def ausloeser(x):
    I, (o, h, l, c, v) = indikatoren(x); A = {}
    flip = lambda s: np.where((s != np.r_[0, s[:-1]]) & (s != 0) & (np.r_[0, s[:-1]] != 0), s, 0).astype(np.int8)
    for k, s in I.items():
        if not k.startswith("_"): A[f"{k} Wechsel"] = flip(np.asarray(s, float))
    wt1, wt2 = I["_wt1"], I["_wt2"]; cr = np.sign(wt1 - wt2); cr = np.where(cr != np.r_[0, cr[:-1]], cr, 0)
    A["WaveTrend Kreuz in Extremzone (+-53)"] = np.where((cr > 0) & (wt1 < -53), 1, np.where((cr < 0) & (wt1 > 53), -1, 0)).astype(np.int8)
    sq = I["_sq_on"]; rel = (sq == 0) & (np.r_[1, sq[:-1]] == 1); A["Squeeze-Ausloesung"] = np.where(rel, np.sign(I["Squeeze-Momentum"]), 0).astype(np.int8)
    stc = I["_stc"]; A["STC 25/75 Rueckkehr"] = np.where((stc > 25) & (np.r_[50, stc[:-1]] <= 25), 1, np.where((stc < 75) & (np.r_[50, stc[:-1]] >= 75), -1, 0)).astype(np.int8)
    lg = I["_lag"]; A["Laguerre 0,2/0,8 Rueckkehr"] = np.where((lg > 0.2) & (np.r_[0.5, lg[:-1]] <= 0.2), 1, np.where((lg < 0.8) & (np.r_[0.5, lg[:-1]] >= 0.8), -1, 0)).astype(np.int8)
    cr_ = I["_crsi"]; A["Connors-RSI 10/90 Rueckkehr"] = np.where((cr_ > 10) & (np.r_[50, cr_[:-1]] <= 10), 1, np.where((cr_ < 90) & (np.r_[50, cr_[:-1]] >= 90), -1, 0)).astype(np.int8)
    nw, nwe = I["_nw"], I["_nwe"]; A["Nadaraya-Watson-Huelle Beruehrung -> Umkehr"] = np.where(l < nw - nwe, 1, np.where(h > nw + nwe, -1, 0)).astype(np.int8)
    fu = (h > np.r_[0, 0, h[:-2]]) & (h > np.r_[0, h[:-1]]) & (h > np.r_[h[1:], 0]) & (h > np.r_[h[2:], 0, 0]); fl = (l < np.r_[1e18, 1e18, l[:-2]]) & (l < np.r_[1e18, l[:-1]]) & (l < np.r_[l[1:], 1e18]) & (l < np.r_[l[2:], 1e18, 1e18])
    fh = pd.Series(np.where(fu, h, np.nan)).shift(2).ffill().to_numpy(); flv = pd.Series(np.where(fl, l, np.nan)).shift(2).ffill().to_numpy()   # Fraktal erst 2 Kerzen spaeter bekannt
    A["Williams-Fraktal-Ausbruch"] = np.where((c > fh) & (np.r_[0, c[:-1]] <= np.r_[0, fh[:-1]]), 1, np.where((c < flv) & (np.r_[1e18, c[:-1]] >= np.r_[1e18, flv[:-1]]), -1, 0)).astype(np.int8)
    # Camarilla aus der Vortages-Kerze (UTC-Tag bzw. Kalendertag)
    tg = x.index.normalize(); dd = x.groupby(tg).agg(h=("h", "max"), l=("l", "min"), c=("c", "last")).shift(1); dd = dd.reindex(tg)
    rg = (dd.h - dd.l).to_numpy(); pc = dd.c.to_numpy(); h3, l3, h4, l4 = pc + rg * 1.1 / 4, pc - rg * 1.1 / 4, pc + rg * 1.1 / 2, pc - rg * 1.1 / 2
    A["Camarilla H3/L3 faden"] = np.where((h > h3) & (c < h3), -1, np.where((l < l3) & (c > l3), 1, 0)).astype(np.int8)
    A["Camarilla H4/L4 Ausbruch"] = np.where((c > h4) & (np.r_[0, c[:-1]] <= np.r_[0, h4[:-1]]), 1, np.where((c < l4) & (np.r_[1e18, c[:-1]] >= np.r_[1e18, l4[:-1]]), -1, 0)).astype(np.int8)
    return A


rows = []; rng = np.random.default_rng(352)
def fw(a, b): return (lambda m: (m >= a) & (m < b)) if a < b else (lambda m: (m >= a) | (m < b))
FENSTER = {"18-20": fw(1080, 1200), "20-22": fw(1200, 1320), "22-24": fw(1320, 1440), "00-02": fw(0, 120), "02-04": fw(120, 240), "04-06": fw(240, 360), "06-08": fw(360, 480),
           "08:00-09:30": fw(480, 570), "09:30-11:30": fw(570, 690), "11:30-13:30": fw(690, 810), "13:30-15:30": fw(810, 930)}
def markt_lauf(mk, m1, LTFs, HTFs, holds, kost, fenster, einheit):
    T1 = m1.t.to_numpy(np.int64); C1 = (m1.c.to_numpy(float) if einheit == "pkt" else np.log(m1.c.to_numpy(float)) * 1e4)
    ny = pd.to_datetime(T1, unit="s", utc=True).tz_convert("America/New_York"); nm = (ny.hour * 60 + ny.minute).to_numpy(); jahr = ny.year.to_numpy()
    sess_end = np.zeros(len(T1), np.int64)
    if mk == "MNQ":
        dd = (ny + pd.Timedelta(hours=6)).strftime("%Y%m%d").to_numpy(); e = pd.Series(np.where(nm < 960, T1, -1)).groupby(dd).transform("max").to_numpy()   # Sitzung 18:00-16:00; sess_end = np.minimum(e + 60, e + 60)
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
            ii0, dd00 = ii, dd_
            for fwn, fwf in FENSTER.items():
                ok = fwf(nm[ii0]); ii, dd_ = ii0[ok], dd00[ok]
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
                                z = dict(Markt=mk, Fenster=fwn, LTF=ltf, Ausloeser=an, HTF_Filter=kn, Modus=modus, Halten=hold, Kontrolle=ko, N=len(r))
                                for k_, lab in enumerate("LPT"): z[f"PF_{lab}"] = round(pf(r[p == k_]), 2)
                                rows.append(z)
            print(mk, ltf, an, f"{time.time() - t0:.0f}s, Zeilen {len(rows)}", flush=True)

mnq = markt.lade("MNQ").reset_index(drop=True)
markt_lauf("MNQ", mnq, ("5min", "15min"), ("60min", "240min", "1D"), (1800, 7200, 0), 1.74, None, "pkt")
X = pd.DataFrame(rows); X["besteht"] = (X.PF_L > 1) & (X.PF_P > 1) & (X.PF_T > 1); X.to_csv("nacht/r352_tv_alle_zeiten.csv.gz", index=False)
pd.set_option("display.width", 300); pd.set_option("display.max_rows", 300)
t = X.pivot_table(index="Fenster", columns="Kontrolle", values="besteht", aggfunc="mean"); t["Vorsprung"] = t["mit"] - t["Muenze"]
print("\nJe Zeitfenster (NY): Anteil bestanden (PF>1 in Lernen, Pruefen, Test) Indikator vs Muenze"); print((t * 100).round(1).to_string())
t2 = X[X.Kontrolle == "mit"].groupby("Ausloeser").besteht.mean().sort_values(ascending=False); t3 = X[X.Kontrolle == "Muenze"].groupby("Ausloeser").besteht.mean()
print("\nJe Indikator (Ausloeser): bestanden mit / Muenze"); print(pd.DataFrame({"mit": t2, "Muenze": t3}).mul(100).round(1).to_string())
for fn, g in X.groupby("Fenster"):
    for ko in ("mit", "Muenze"):
        y = g[g.Kontrolle == ko].assign(s=lambda q: np.minimum(q.PF_L, q.PF_P)).sort_values("s", ascending=False).head(30)
        print(f"  Auswahl-Test {fn:12s} {ko:7s}: Top 30 -> PF 2026 Median {y.PF_T.median():.2f} ({(y.PF_T > 1).mean():.0%} > 1)")
top = X[(X.Kontrolle == "mit") & X.besteht & (X.N >= 150)].assign(s=lambda q: np.minimum(q.PF_L, q.PF_P)).sort_values("s", ascending=False).head(25)
print(top.drop(columns=["Markt", "Kontrolle", "s"]).to_string(index=False))
