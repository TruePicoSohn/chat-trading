# r788_lib: Daten, Indikatoren und Motoren fuer den 200-Strategien-Test (MNQ/NQ, Gold, BTC).
import numpy as np, pandas as pd, numba
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
MARKT = {  # sitz = Intraday-Hauptsitzung (Minuten Ortszeit), kosten je Runde, halt = Haltekosten je Kalendertag
    "MNQ": dict(datei="r788_NQ_5m.parquet", tz="America/New_York", sitz=(570, 960), k_abs=0.75, k_rel=0.0, halt=0.0001, lern=(2010, 2017), pruef=(2018, 2026)),
    "GOLD": dict(datei="r788_GOLD_5m.parquet", tz="America/New_York", sitz=(500, 1020), k_abs=0.25, k_rel=0.0, halt=0.0001, lern=(2013, 2019), pruef=(2020, 2026)),
    "BTC": dict(datei="r788_BTC_5m.parquet", tz="UTC", sitz=(0, 1440), k_abs=0.0, k_rel=0.0008, halt=0.0005, lern=(2017, 2021), pruef=(2022, 2026))}

class Bars:
    def __init__(s, df, sid, last, datum):
        s.df = df.reset_index(drop=True); s.o, s.h, s.l, s.c, s.v = [s.df[k].values.astype(np.float64) for k in "ohlcv"]
        s.sid = np.asarray(sid); s.last = np.asarray(last, bool); s.datum = pd.DatetimeIndex(datum)
        s.O, s.H, s.L, s.C, s.V = [pd.Series(x) for x in (s.o, s.h, s.l, s.c, s.v)]

def lade(markt):
    m = MARKT[markt]; d = pd.read_parquet(SP + m["datei"]).sort_values("t").reset_index(drop=True)
    z = pd.to_datetime(d.t.values, unit="s", utc=True).tz_convert(m["tz"]); mi = (z.hour * 60 + z.minute).values
    lokal = z.tz_localize(None); datum = lokal.normalize()
    voll = d.copy(); voll["mi"] = mi; voll["datum"] = datum; voll["wt"] = z.weekday.values; voll["utc_mi"] = (pd.to_datetime(d.t.values, unit="s").hour * 60 + pd.to_datetime(d.t.values, unit="s").minute).values
    # Tageskerzen
    if markt == "MNQ": tm = (mi >= 570) & (mi < 960); tdat = datum
    elif markt == "GOLD": tm = (mi < 1020) | (mi >= 1080); tdat = datum + pd.to_timedelta((mi >= 1080).astype(int), unit="D")
    else: tm = np.ones(len(d), bool); tdat = datum
    T = d[tm].copy(); T["datum"] = np.asarray(tdat)[tm]
    g = T.groupby("datum"); D = pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last(), "v": g.v.sum(), "n": g.o.size()})
    D = D[D.n >= (0.5 * D.n.median())].drop(columns="n")
    tag = Bars(D, np.arange(len(D)), np.zeros(len(D), bool), D.index)
    # Intraday-Sitzung 5 Min
    a, b = m["sitz"]; sm = (mi >= a) & (mi < b); S = voll[sm].reset_index(drop=True)
    sid = S.datum.values; last = np.r_[sid[1:] != sid[:-1], True]
    m5 = Bars(S[["o", "h", "l", "c", "v"]], sid, last, S.datum.values); m5.mi = S.mi.values
    def agg(k):
        grp = (((S.datum - pd.Timestamp("1970-01-01")) // pd.Timedelta(days=1)) * 10000 + (S.mi - a) // k).values
        G = S.assign(g=grp).groupby("g", sort=True)
        A = pd.DataFrame({"o": G.o.first(), "h": G.h.max(), "l": G.l.min(), "c": G.c.last(), "v": G.v.sum(), "datum": G.datum.first()})
        s_ = A.datum.values; return Bars(A[["o", "h", "l", "c", "v"]], s_, np.r_[s_[1:] != s_[:-1], True], A.datum.values)
    return dict(tag=tag, m5=m5, m15=agg(15), m60=agg(60), voll=voll, m=m)

# ------------------------------------------------------------------ Indikatoren (pandas)
def sma(x, n): return x.rolling(n, min_periods=n).mean()
def ema(x, n): return x.ewm(span=n, adjust=False, min_periods=n).mean()
def wilder(x, n): return x.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
def rsi(c, n):
    d = c.diff(); return 100 - 100 / (1 + wilder(d.clip(lower=0), n) / wilder(-d.clip(upper=0), n).replace(0, np.nan))
def tr(B): pc = B.C.shift(1); return pd.concat([B.H - B.L, (B.H - pc).abs(), (B.L - pc).abs()], axis=1).max(axis=1)
def atr(B, n): return wilder(tr(B), n)
def hh(x, n): return x.rolling(n, min_periods=n).max()
def ll(x, n): return x.rolling(n, min_periods=n).min()
def ibs(B): return ((B.C - B.L) / (B.H - B.L).replace(0, np.nan))
def wma(x, n):
    w = np.arange(1, n + 1, dtype=float); v = x.values; out = np.full(len(v), np.nan)
    if len(v) >= n: out[n - 1:] = np.convolve(np.nan_to_num(v), w[::-1], "valid") / w.sum()
    return pd.Series(out, index=x.index)
def hull(x, n): return wma(2 * wma(x, n // 2) - wma(x, n), int(np.sqrt(n)))
def stoch(B, n=14, k=3):
    K = 100 * (B.C - ll(B.L, n)) / (hh(B.H, n) - ll(B.L, n)).replace(0, np.nan); Ks = sma(K, k); return Ks, sma(Ks, 3)
def willr(B, n): return -100 * (hh(B.H, n) - B.C) / (hh(B.H, n) - ll(B.L, n)).replace(0, np.nan)
def cci(B, n=20):
    tp = (B.H + B.L + B.C) / 3; return (tp - sma(tp, n)) / (0.015 * tp.rolling(n).std() * 0.7979)   # Mittlere Abweichung ~ 0,798 x Std
def mfi(B, n=14):
    tp = (B.H + B.L + B.C) / 3; f = tp * B.V; up = f.where(tp > tp.shift(1), 0); dn = f.where(tp < tp.shift(1), 0)
    return 100 - 100 / (1 + up.rolling(n).sum() / dn.rolling(n).sum().replace(0, np.nan))
def z(x, n): return (x - sma(x, n)) / x.rolling(n).std()
def bb(c, n=20, k=2): m = sma(c, n); s = c.rolling(n).std(); return m - k * s, m, m + k * s
def kelt(B, n=20, k=1.5): m = ema(B.C, n); a = atr(B, n); return m - k * a, m, m + k * a
def macd(c, a=12, b=26, s=9): m = ema(c, a) - ema(c, b); return m, ema(m, s)
def trix(c, n=15): e = ema(ema(ema(c, n), n), n); t = e.pct_change() * 1e4; return t, ema(t, 9)
def kst(c):
    r = lambda n: c.pct_change(n) * 100
    k = sma(r(10), 10) + 2 * sma(r(15), 10) + 3 * sma(r(20), 10) + 4 * sma(r(30), 15); return k, sma(k, 9)
def aroon(B, n=25):
    up = B.H.rolling(n + 1).apply(np.argmax, raw=True) / n * 100; dn = B.L.rolling(n + 1).apply(np.argmin, raw=True) / n * 100; return up, dn
def vortex(B, n=14):
    vp = (B.H - B.L.shift(1)).abs(); vm = (B.L - B.H.shift(1)).abs(); t = tr(B).rolling(n).sum(); return vp.rolling(n).sum() / t, vm.rolling(n).sum() / t
def dmi(B, n=14):
    up = B.H.diff(); dn = -B.L.diff(); pdm = up.where((up > dn) & (up > 0), 0.0); ndm = dn.where((dn > up) & (dn > 0), 0.0)
    a = atr(B, n); pdi = 100 * wilder(pdm, n) / a; ndi = 100 * wilder(ndm, n) / a; dx = 100 * (pdi - ndi).abs() / (pdi + ndi).replace(0, np.nan)
    return pdi, ndi, wilder(dx, n)
def ultimate(B):
    pc = B.C.shift(1); bp = B.C - pd.concat([B.L, pc], axis=1).min(axis=1); t = pd.concat([B.H, pc], axis=1).max(axis=1) - pd.concat([B.L, pc], axis=1).min(axis=1)
    a = lambda n: bp.rolling(n).sum() / t.rolling(n).sum(); return 100 * (4 * a(7) + 2 * a(14) + a(28)) / 7
def cmf(B, n=20):
    mfm = ((B.C - B.L) - (B.H - B.C)) / (B.H - B.L).replace(0, np.nan); return (mfm * B.V).rolling(n).sum() / B.V.rolling(n).sum()
def obv(B): return (np.sign(B.C.diff()).fillna(0) * B.V).cumsum()
def force(B, n=13): return ema(B.C.diff() * B.V, n)
def ao(B): mp = (B.H + B.L) / 2; return sma(mp, 5) - sma(mp, 34)
def smma(x, n): return x.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
def linslope(c, n=20):
    x = np.arange(n) - (n - 1) / 2; return c.rolling(n).apply(lambda y: np.dot(x, y) / np.dot(x, x), raw=True)
def crsi(c):
    st = np.zeros(len(c)); v = c.values
    for i in range(1, len(v)):
        st[i] = (st[i - 1] + 1 if st[i - 1] > 0 else 1) if v[i] > v[i - 1] else ((st[i - 1] - 1 if st[i - 1] < 0 else -1) if v[i] < v[i - 1] else 0)
    pr = c.pct_change().rolling(100).apply(lambda y: (y[:-1] < y[-1]).mean() * 100, raw=True)
    return (rsi(c, 3) + rsi(pd.Series(st, index=c.index), 2) + pr) / 3
@numba.njit(cache=True)
def _psar(h, l, af0, afm):
    n = len(h); out = np.zeros(n); up = True; sar = l[0]; ep = h[0]; af = af0
    for i in range(1, n):
        sar = sar + af * (ep - sar)
        if up:
            sar = min(sar, l[i - 1], l[i - 2] if i > 1 else l[i - 1])
            if l[i] < sar: up = False; sar = ep; ep = l[i]; af = af0
            elif h[i] > ep: ep = h[i]; af = min(af + af0, afm)
        else:
            sar = max(sar, h[i - 1], h[i - 2] if i > 1 else h[i - 1])
            if h[i] > sar: up = True; sar = ep; ep = h[i]; af = af0
            elif l[i] < ep: ep = l[i]; af = min(af + af0, afm)
        out[i] = 1.0 if up else -1.0
    return out
def psar(B): return pd.Series(_psar(B.h, B.l, 0.02, 0.2))
@numba.njit(cache=True)
def _supert(h, l, c, a, m):
    n = len(c); d = np.zeros(n); ub = 0.0; lb = 0.0; t = 1
    for i in range(n):
        if np.isnan(a[i]): continue
        mid = (h[i] + l[i]) / 2; bu = mid + m * a[i]; bl = mid - m * a[i]
        ub = bu if (bu < ub or c[i - 1] > ub) else ub; lb = bl if (bl > lb or c[i - 1] < lb) else lb
        if c[i] > ub: t = 1
        elif c[i] < lb: t = -1
        d[i] = t
    return d
def supertrend(B, n=10, m=3): return pd.Series(_supert(B.h, B.l, B.c, atr(B, n).values, m))
@numba.njit(cache=True)
def _kama(c, n, f, s):
    out = np.full(len(c), np.nan); fs = 2 / (f + 1); ss = 2 / (s + 1)
    if len(c) <= n: return out
    out[n] = c[n]
    for i in range(n + 1, len(c)):
        ch = abs(c[i] - c[i - n]); vol = 0.0
        for j in range(i - n + 1, i + 1): vol += abs(c[j] - c[j - 1])
        er = ch / vol if vol > 0 else 0.0; sc = (er * (fs - ss) + ss) ** 2; out[i] = out[i - 1] + sc * (c[i] - out[i - 1])
    return out
def kama(c): return pd.Series(_kama(c.values, 10, 2, 30))
@numba.njit(cache=True)
def _ha(o, h, l, c):
    n = len(c); hc = (o + h + l + c) / 4; ho = np.zeros(n); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, n): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    return ho, hc
def heikin(B): ho, hc = _ha(B.o, B.h, B.l, B.c); return pd.Series(np.sign(hc - ho))
@numba.njit(cache=True)
def _fisher(mid, hhv, llv):
    n = len(mid); v = 0.0; f = np.zeros(n); fp = 0.0
    for i in range(n):
        if np.isnan(hhv[i]) or hhv[i] == llv[i]: f[i] = fp; continue
        v = 0.66 * ((mid[i] - llv[i]) / (hhv[i] - llv[i]) - 0.5) + 0.67 * v; v = max(min(v, 0.999), -0.999)
        f[i] = 0.5 * np.log((1 + v) / (1 - v)) + 0.5 * fp; fp = f[i]
    return f
def fisher(B, n=10): mid = ((B.H + B.L) / 2); return pd.Series(_fisher(mid.values, hh(mid, n).values, ll(mid, n).values))
@numba.njit(cache=True)
def _lag(c, g):
    n = len(c); L0 = L1 = L2 = L3 = c[0]; out = np.zeros(n)
    for i in range(n):
        a0, a1, a2 = L0, L1, L2
        L0 = (1 - g) * c[i] + g * L0; L1 = -g * L0 + a0 + g * L1; L2 = -g * L1 + a1 + g * L2; L3 = -g * L2 + a2 + g * L3
        cu = max(L0 - L1, 0) + max(L1 - L2, 0) + max(L2 - L3, 0); cd = max(L1 - L0, 0) + max(L2 - L1, 0) + max(L3 - L2, 0)
        out[i] = cu / (cu + cd) if cu + cd > 0 else 0.5
    return out
def laguerre(c, g=0.5): return pd.Series(_lag(c.values, g))
@numba.njit(cache=True)
def _ssm(c, n):
    a = np.exp(-1.414 * np.pi / n); b = 2 * a * np.cos(1.414 * np.pi / n); c2 = b; c3 = -a * a; c1 = 1 - c2 - c3; f = c.copy()
    for i in range(2, len(c)): f[i] = c1 * (c[i] + c[i - 1]) / 2 + c2 * f[i - 1] + c3 * f[i - 2]
    return f
def supersmoother(c, n=10): return pd.Series(_ssm(c.values, n))
@numba.njit(cache=True)
def _itrend(p, a):
    n = len(p); it = p.copy()
    for i in range(6, n):
        it[i] = (a - a * a / 4) * p[i] + 0.5 * a * a * p[i - 1] - (a - 0.75 * a * a) * p[i - 2] + 2 * (1 - a) * it[i - 1] - (1 - a) ** 2 * it[i - 2]
    return it
def itrend(B): p = ((B.H + B.L) / 2); it = pd.Series(_itrend(p.values, 0.07)); return it, 2 * it - it.shift(2)

# ------------------------------------------------------------------ Motoren
@numba.njit(cache=True)
def zustand(le, lx, se, sx, maxb, flat):
    n = len(le); pos = np.zeros(n); p = 0; k = 0
    for i in range(n):
        if p == 1 and (lx[i] or (maxb > 0 and k >= maxb)): p = 0
        elif p == -1 and (sx[i] or (maxb > 0 and k >= maxb)): p = 0
        if p == 0 and not flat[i]:
            if le[i]: p = 1; k = 0
            elif se[i]: p = -1; k = 0
        if flat[i]: p = 0
        if p != 0: k += 1
        pos[i] = p
    return pos
def B_(x): return np.nan_to_num(np.asarray(x, dtype=float), nan=0.0) != 0
def pos_aus(B, le, lx=None, se=None, sx=None, maxb=0, sitzungsflat=False):
    n = len(B.c); f = lambda x: np.zeros(n, bool) if x is None else B_(x)
    flat = B.last if sitzungsflat else np.zeros(n, bool)
    return zustand(f(le), f(lx), f(se), f(sx), int(maxb), flat)
def immer(B, richtung, sitzungsflat=False, nur_long=False):     # Richtung +1/-1/0 je Bar (Zielposition)
    r = np.nan_to_num(np.asarray(richtung, dtype=float)); r = np.sign(r)
    if nur_long: r = np.where(r > 0, 1.0, 0.0)
    if sitzungsflat: r = np.where(B.last, 0.0, r)
    return r
@numba.njit(cache=True)
def _trades(pos, c):
    n = len(pos); E = []; X = []; Dd = []; p = 0.0; e = 0
    for i in range(n):
        q = pos[i]
        if q != p:
            if p != 0: E.append(e); X.append(i); Dd.append(p)
            if q != 0: e = i
            p = q
    return np.array(E), np.array(X), np.array(Dd)
def trades(B, pos, markt):
    m = MARKT[markt]; E, X, Dd = _trades(np.asarray(pos, float), B.c)
    if len(E) == 0: return None
    pe, px = B.c[E], B.c[X]; br = Dd * (px / pe - 1)
    tage = (B.datum[X] - B.datum[E]).days.values.astype(float)
    k = (m["k_abs"] / pe + m["k_rel"]) + m["halt"] * tage
    return pd.DataFrame({"datum": B.datum[E], "brutto": br, "kost": k, "netto": br - k})
@numba.njit(cache=True)
def _tagstop(o, h, l, c, start, ende, up, dn, modus, arm_up, arm_dn):
    # modus 0: Stop-Einstieg (Kauf ueber up, Verkauf unter dn); 1: Limit-Gegenhandel (Verkauf bei up, Kauf bei dn)
    # arm_up/arm_dn: Long-Stop erst scharf, wenn Kurs vorher unter arm_up war (NaN = sofort); Short analog ueber arm_dn
    R = []; E = []
    for s in range(len(start)):
        a, b = start[s], ende[s]; U, Dn = up[s], dn[s]; scharf_l = np.isnan(arm_up[s]); scharf_s = np.isnan(arm_dn[s])
        for i in range(a, b + 1):
            dr = 0; pe = 0.0
            if modus == 0:
                hu = scharf_l and (not np.isnan(U)) and h[i] >= U; hd = scharf_s and (not np.isnan(Dn)) and l[i] <= Dn
                if hu and hd:
                    if abs(o[i] - U) <= abs(o[i] - Dn): hd = False
                    else: hu = False
                if hu: dr = 1; pe = max(U, o[i])
                elif hd: dr = -1; pe = min(Dn, o[i])
            else:
                hu = (not np.isnan(U)) and h[i] >= U; hd = (not np.isnan(Dn)) and l[i] <= Dn
                if hu and not hd: dr = -1; pe = max(U, o[i])
                elif hd and not hu: dr = 1; pe = min(Dn, o[i])
            if dr != 0:
                R.append(dr * (c[b] / pe - 1)); E.append(s); break
            if not scharf_l and l[i] < arm_up[s]: scharf_l = True
            if not scharf_s and h[i] > arm_dn[s]: scharf_s = True
    return np.array(R), np.array(E)
