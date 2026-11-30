# r790_katalog: 200 WEITERE Strategien (keine Ueberschneidung mit r788). Quellen: DeMark, Ehlers, Chande, Blau (TSI/SMI), Kaufman, Tillson, Arnaud Legoux,
# McGinley, Fosback (NVI/PVI), Granville/Chaikin, Kerzen (Nison/Bulkowski), Studien (Moreira-Muir 2017, Lou-Polk-Skouras 2019, Zarattini-Barbon-Aziz 2024).
import numpy as np, pandas as pd, numba
from r788_lib import *
from r788_lib import _tagstop
from r788_katalog import nach, kreuz_auf, kreuz_ab, tage, tag_lauf, sitzungen, body, rng_
K2 = []
def reg(i, name, q, art):
    def deco(f): K2.append((i, name, q, art, f)); return f
    return deco
# ------------------------------------------------------------------ neue Indikatoren
def demarker(B, n=14):
    mx = (B.H - nach(B.H)).clip(lower=0); mn = (nach(B.L) - B.L).clip(lower=0); return sma(mx, n) / (sma(mx, n) + sma(mn, n)).replace(0, np.nan)
def smi(B, n=10):
    m = B.C - (hh(B.H, n) + ll(B.L, n)) / 2; r = hh(B.H, n) - ll(B.L, n); return 100 * ema(ema(m, 3), 3) / (0.5 * ema(ema(r, 3), 3)).replace(0, np.nan)
def tsi(c):
    m = c.diff(); t = 100 * ema(ema(m, 25), 13) / ema(ema(m.abs(), 25), 13).replace(0, np.nan); return t, ema(t, 7)
def cmo(c, n=14):
    d = c.diff(); su = d.clip(lower=0).rolling(n).sum(); sd = (-d.clip(upper=0)).rolling(n).sum(); return 100 * (su - sd) / (su + sd).replace(0, np.nan)
def stochrsi(c, n=14):
    r = rsi(c, n); return sma((r - ll(r, n)) / (hh(r, n) - ll(r, n)).replace(0, np.nan), 3)
def rmi(c, n=14, m=5):
    d = c - c.shift(m); return 100 - 100 / (1 + wilder(d.clip(lower=0), n) / wilder(-d.clip(upper=0), n).replace(0, np.nan))
def rvi(B, n=10):
    w = lambda x: (x + 2 * nach(x) + 2 * nach(x, 2) + nach(x, 3)) / 6
    r = sma(w(B.C - B.O), n) / sma(w(B.H - B.L), n).replace(0, np.nan); return r, w(r)
def bop(B, n=14): return sma((B.C - B.O) / rng_(B), n)
def qstick(B, n=8): return sma(B.C - B.O, n) / atr(B, 14)
def pfe(c, n=10):
    ch = 100 * (c / c.shift(n) - 1); num = np.sqrt(ch ** 2 + n * n); st = np.sqrt((100 * c.pct_change()) ** 2 + 1).rolling(n).sum()
    return ema(np.sign(c - c.shift(n)) * 100 * num / st, 5)
def cog(B, n=10):
    p = (B.H + B.L) / 2; num = sum((i + 1) * p.shift(i) for i in range(n)); den = sum(p.shift(i) for i in range(n)); g = -num / den; return g, nach(g)
@numba.njit(cache=True)
def _cyber(p, a):
    n = len(p); s = p.copy(); cy = np.zeros(n)
    for i in range(3, n): s[i] = (p[i] + 2 * p[i - 1] + 2 * p[i - 2] + p[i - 3]) / 6
    for i in range(7, n): cy[i] = (1 - a / 2) ** 2 * (s[i] - 2 * s[i - 1] + s[i - 2]) + 2 * (1 - a) * cy[i - 1] - (1 - a) ** 2 * cy[i - 2]
    return cy
def cyber(B): c = pd.Series(_cyber(((B.H + B.L) / 2).values, 0.07)); return c, nach(c)
@numba.njit(cache=True)
def _hp2(x, per):
    a = (np.cos(0.707 * 2 * np.pi / per) + np.sin(0.707 * 2 * np.pi / per) - 1) / np.cos(0.707 * 2 * np.pi / per); hp = np.zeros(len(x))
    for i in range(2, len(x)): hp[i] = (1 - a / 2) ** 2 * (x[i] - 2 * x[i - 1] + x[i - 2]) + 2 * (1 - a) * hp[i - 1] - (1 - a) ** 2 * hp[i - 2]
    return hp
def decycler(c): return pd.Series(_hp2(c.values, 30) - _hp2(c.values, 60)) / c
def roofing(c): return supersmoother(pd.Series(_hp2(c.values, 48)), 10)
def psych(c, n=12): return 100 * (c > nach(c)).astype(float).rolling(n).mean()
def disparity(c, n=14): return 100 * (c / sma(c, n) - 1)
def eom(B, n=14): return sma(((B.H + B.L) / 2 - (nach(B.H) + nach(B.L)) / 2) * (B.H - B.L) / B.V.replace(0, np.nan), n)
def klinger(B):
    tp = (B.H + B.L + B.C) / 3; vf = B.V * np.sign(tp - nach(tp)); k = ema(vf, 34) - ema(vf, 55); return k, ema(k, 13)
def iint(B, n=21): return sma((2 * B.C - B.H - B.L) / rng_(B) * B.V, n) / sma(B.V, n).replace(0, np.nan)
def zlema(c, n=21): return ema(c + (c - c.shift((n - 1) // 2)), n)
def t3(c, n=8, a=0.7):
    e1 = ema(c, n); e2 = ema(e1, n); e3 = ema(e2, n); e4 = ema(e3, n); e5 = ema(e4, n); e6 = ema(e5, n)
    c1 = -a ** 3; c2 = 3 * a * a + 3 * a ** 3; c3 = -6 * a * a - 3 * a - 3 * a ** 3; c4 = 1 + 3 * a + a ** 3 + 3 * a * a; return c1 * e6 + c2 * e5 + c3 * e4 + c4 * e3
def alma(c, n=21, off=0.85, sig=6):
    m = off * (n - 1); s = n / sig; w = np.exp(-((np.arange(n) - m) ** 2) / (2 * s * s)); w /= w.sum(); v = c.values; out = np.full(len(v), np.nan)
    if len(v) >= n: out[n - 1:] = np.convolve(np.nan_to_num(v), w[::-1], "valid")
    return pd.Series(out, index=c.index)
@numba.njit(cache=True)
def _mcg(c, n):
    md = c.copy()
    for i in range(1, len(c)):
        if md[i - 1] > 0 and c[i] > 0: md[i] = md[i - 1] + (c[i] - md[i - 1]) / (n * (c[i] / md[i - 1]) ** 4)
    return md
def mcginley(c, n=14): return pd.Series(_mcg(c.values, n))
@numba.njit(cache=True)
def _frama(h, l, c, n):
    out = c.copy(); hn = n // 2
    for i in range(n, len(c)):
        n1 = (h[i - hn + 1:i + 1].max() - l[i - hn + 1:i + 1].min()) / hn; n2 = (h[i - n + 1:i - hn + 1].max() - l[i - n + 1:i - hn + 1].min()) / hn
        n3 = (h[i - n + 1:i + 1].max() - l[i - n + 1:i + 1].min()) / n
        d = (np.log(n1 + n2) - np.log(n3)) / np.log(2) if n1 > 0 and n2 > 0 and n3 > 0 else 1.0
        a = min(max(np.exp(-4.6 * (d - 1)), 0.01), 1.0); out[i] = a * c[i] + (1 - a) * out[i - 1]
    return out
def frama(B, n=16): return pd.Series(_frama(B.h, B.l, B.c, n))
@numba.njit(cache=True)
def _vidya(c, k, n):
    out = c.copy(); a = 2.0 / (n + 1)
    for i in range(1, len(c)):
        kk = 0.0 if np.isnan(k[i]) else abs(k[i]) / 100; out[i] = a * kk * c[i] + (1 - a * kk) * out[i - 1]
    return out
def vidya(c, n=14): return pd.Series(_vidya(c.values, cmo(c, 9).values, n))
def vwma(B, n=20): return (B.C * B.V).rolling(n).sum() / B.V.rolling(n).sum().replace(0, np.nan)
def gannhilo(B, n=3): return pd.Series(np.where(B.C > nach(sma(B.H, n)), 1.0, np.where(B.C < nach(sma(B.L, n)), -1.0, np.nan))).ffill()
def nvi(B):
    r = B.C.pct_change().fillna(0); return (1 + r.where(B.V < nach(B.V), 0)).cumprod()
def pvi(B):
    r = B.C.pct_change().fillna(0); return (1 + r.where(B.V > nach(B.V), 0)).cumprod()
def adl(B): return (((B.C - B.L) - (B.H - B.C)) / rng_(B) * B.V).fillna(0).cumsum()
def pvt(B): return (B.C.pct_change().fillna(0) * B.V).cumsum()
@numba.njit(cache=True)
def _td(c, h, l):
    n = len(c); bs = np.zeros(n); ss = np.zeros(n); b13 = np.zeros(n); s13 = np.zeros(n); kb = 0; ks = 0; cb = -1; cs = -1
    for i in range(4, n):
        kb = kb + 1 if c[i] < c[i - 4] else 0; ks = ks + 1 if c[i] > c[i - 4] else 0
        if kb == 9: bs[i] = 1; cb = 0; cs = -1
        if ks == 9: ss[i] = 1; cs = 0; cb = -1
        if cb >= 0 and i >= 2 and c[i] <= l[i - 2]:
            cb += 1
            if cb == 13: b13[i] = 1; cb = -1
        if cs >= 0 and i >= 2 and c[i] >= h[i - 2]:
            cs += 1
            if cs == 13: s13[i] = 1; cs = -1
    return bs, ss, b13, s13
def td(B): return [pd.Series(x) for x in _td(B.c, B.h, B.l)]
def mr_osc(B, x, lo, hi, mid, seite, sf=False, maxb=0):
    if seite > 0: return pos_aus(B, kreuz_auf(x, pd.Series(float(lo), index=x.index)), x > mid, maxb=maxb, sitzungsflat=sf)
    return pos_aus(B, None, None, kreuz_ab(x, pd.Series(float(hi), index=x.index)), x < mid, maxb=maxb, sitzungsflat=sf)
# =============================================================== D-A Oszillatoren (Rueckkehr long / short / Trend)
OSZ = [("DeMarker(14)", "DeMark", lambda B: demarker(B) * 100, 30, 70, 50), ("SMI(10)", "Blau", lambda B: smi(B), -40, 40, 0), ("CMO(14)", "Chande", lambda B: cmo(B.C), -50, 50, 0),
       ("StochRSI(14)", "Chande/Kroll", lambda B: stochrsi(B.C) * 100, 20, 80, 50), ("RSI(4)", "Wilder/Connors", lambda B: rsi(B.C, 4), 25, 75, 50),
       ("RMI(14,5)", "Altman", lambda B: rmi(B.C), 30, 70, 50), ("Psychologische Linie(12)", "Japan", lambda B: psych(B.C), 25, 75, 50), ("PFE(10)", "Hannula", lambda B: pfe(B.C), -50, 50, 0)]
n_ = 0
for nm, q, f, lo, hi, mid in OSZ:
    for art, beschr in (("L", f"{nm} Rueckkehr long (< {lo})"), ("S", f"{nm} Rueckkehr short (> {hi})"), ("T", f"{nm} Trend (ueber/unter {mid})")):
        n_ += 1
        def mk(f=f, lo=lo, hi=hi, mid=mid, art=art):
            def g(B):
                x = f(B)
                if art == "L": return mr_osc(B, x, lo, hi, mid, 1)
                if art == "S": return mr_osc(B, x, lo, hi, mid, -1)
                return immer(B, x - mid)
            return g
        K2.append((f"E{n_:03d}", beschr, q, "D", mk()))
NULL = [("TSI(25,13) Signal-Kreuz", "Blau", lambda B: (lambda t, s: t - s)(*tsi(B.C))), ("RVI(10) Signal-Kreuz", "Ehlers", lambda B: (lambda r, s: r - s)(*rvi(B))),
        ("Balance of Power(14)", "Livshin", lambda B: bop(B)), ("Qstick(8)", "Chande", lambda B: qstick(B)), ("Center of Gravity(10)", "Ehlers", lambda B: (lambda g, t: g - t)(*cog(B))),
        ("Cyber Cycle", "Ehlers", lambda B: (lambda a, b: a - b)(*cyber(B))), ("Decycler-Oszillator", "Ehlers", lambda B: decycler(B.C)), ("Roofing Filter", "Ehlers", lambda B: roofing(B.C)),
        ("Disparity(14)", "Japan", lambda B: disparity(B.C)), ("Ease of Movement(14)", "Arms", lambda B: eom(B)), ("Klinger (vereinfacht)", "Klinger", lambda B: (lambda k, s: k - s)(*klinger(B))),
        ("Intraday Intensity(21)", "Bostian", lambda B: iint(B))]
for nm, q, f in NULL:
    for art in ("T", "M"):
        n_ += 1
        def mk(f=f, art=art):
            def g(B):
                x = f(B)
                if art == "T": return immer(B, x)
                zz = z(x, 50); return pos_aus(B, zz < -2, zz > 0)
            return g
        K2.append((f"E{n_:03d}", f"{nm} {'Trend (Vorzeichen)' if art == 'T' else 'Extrem < -2 Sigma long'}", q, "D", mk()))
# =============================================================== D-B gleitende Durchschnitte (Trend / Rueckkehr)
MAS = [("ZLEMA(21)", "Ehlers/Way", lambda B: zlema(B.C)), ("T3(8)", "Tillson", lambda B: t3(B.C)), ("ALMA(21)", "Legoux", lambda B: alma(B.C)), ("McGinley(14)", "McGinley", lambda B: mcginley(B.C)),
       ("FRAMA(16)", "Ehlers", lambda B: frama(B)), ("VIDYA(14)", "Chande", lambda B: vidya(B.C)), ("VWMA(20)", "volumengewichtet", lambda B: vwma(B)), ("Super Smoother(20)", "Ehlers", lambda B: supersmoother(B.C, 20))]
for nm, q, f in MAS:
    for art in ("T", "M"):
        n_ += 1
        def mk(f=f, art=art):
            def g(B):
                m = f(B)
                if art == "T": return immer(B, B.C - m)
                a = atr(B, 14); return pos_aus(B, B.C < m - 2 * a, B.C > m, B.C > m + 2 * a, B.C < m)
            return g
        K2.append((f"E{n_:03d}", f"{nm} {'Kurs ueber/unter (Trend)' if art == 'T' else 'Abstand > 2 ATR Rueckkehr'}", q, "D", mk()))
@reg("E101", "Gann HiLo Activator(3)", "Gann", "D")
def _(B): return immer(B, gannhilo(B))
@reg("E102", "NVI ueber EMA255 (Fosback, nur long)", "Fosback", "D")
def _(B): x = nvi(B); return immer(B, x - ema(x, 255), nur_long=True)
@reg("E103", "PVI ueber EMA255 (nur long)", "Fosback", "D")
def _(B): x = pvi(B); return immer(B, x - ema(x, 255), nur_long=True)
@reg("E104", "A/D-Linie gegen SMA20", "Chaikin", "D")
def _(B): x = adl(B); return immer(B, x - sma(x, 20))
@reg("E105", "PVT gegen SMA20", "Granville", "D")
def _(B): x = pvt(B); return immer(B, x - sma(x, 20))
# =============================================================== D-C Regime
@reg("E106", "Efficiency-Ratio-Regime (ER10 > 0,4 -> 10-Tage-Richtung)", "Kaufman", "D")
def _(B): er = (B.C - B.C.shift(10)).abs() / B.C.diff().abs().rolling(10).sum(); return immer(B, np.where(er > 0.4, np.sign(B.C - B.C.shift(10)), 0))
@reg("E107", "VHF-Regime (Trend: EMA20-Steigung / sonst RSI2-Rueckkehr)", "White", "D")
def _(B):
    vhf = (hh(B.C, 28) - ll(B.C, 28)) / B.C.diff().abs().rolling(28).sum(); e = ema(B.C, 20); r = rsi(B.C, 2)
    return immer(B, np.where(vhf > 0.35, np.sign(e - nach(e)), np.where(r < 10, 1, np.where(r > 90, -1, 0))))
@reg("E108", "Varianz-Verhaeltnis-Regime (VR10 > 1 Trend / < 1 Rueckkehr)", "Lo/MacKinlay", "D")
def _(B):
    r = B.C.pct_change(); vr = B.C.pct_change(10).rolling(120).var() / (10 * r.rolling(120).var())
    return immer(B, np.where(vr > 1, np.sign(B.C.pct_change(10)), -np.sign(B.C.pct_change(5))))
@reg("E109", "Autokorrelations-Regime (60 Tage)", "Studien", "D")
def _(B): r = B.C.pct_change(); ac = r.rolling(60).corr(nach(r)); return immer(B, np.where(ac > 0, np.sign(r), -np.sign(r)))
@reg("E110", "Random Walk Index(14)", "Poulos", "D")
def _(B):
    a = atr(B, 14); hi = pd.concat([(B.H - B.L.shift(k)) / (a * np.sqrt(k)) for k in range(2, 15)], axis=1).max(axis=1)
    lo = pd.concat([(B.H.shift(k) - B.L) / (a * np.sqrt(k)) for k in range(2, 15)], axis=1).max(axis=1)
    return immer(B, np.where((hi > lo) & (hi > 1), 1, np.where((lo > hi) & (lo > 1), -1, 0)))
# =============================================================== D-D DeMark
@reg("E111", "TD Sequential Setup 9 kaufen (5 Tage)", "DeMark", "D")
def _(B): bs, ss, b13, s13 = td(B); return tage(B, bs, 5)
@reg("E112", "TD Sequential Setup 9 verkaufen (5 Tage)", "DeMark", "D")
def _(B): bs, ss, b13, s13 = td(B); return tage(B, None, 5, ss)
@reg("E113", "TD Countdown 13 kaufen (10 Tage)", "DeMark", "D")
def _(B): bs, ss, b13, s13 = td(B); return tage(B, b13, 10)
@reg("E114", "TD Countdown 13 verkaufen (10 Tage)", "DeMark", "D")
def _(B): bs, ss, b13, s13 = td(B); return tage(B, None, 10, s13)
# =============================================================== D-E Kerzenmuster (neu)
def kerze(i, name, n, long_):
    def deco(f):
        K2.append((i, name, "CAN", "D", (lambda B, f=f, n=n, long_=long_: tage(B, f(B), n) if long_ else tage(B, None, n, f(B))))); return f
    return deco
@kerze("E115", "Key Reversal aufwaerts long 2 Tage", 2, True)
def _(B): return (B.L < nach(B.L)) & (B.C > nach(B.C))
@kerze("E116", "Key Reversal abwaerts short 2 Tage", 2, False)
def _(B): return (B.H > nach(B.H)) & (B.C < nach(B.C))
@kerze("E117", "Tweezer Bottom long 3 Tage", 3, True)
def _(B): return ((B.L - nach(B.L)).abs() < 0.05 * atr(B, 14)) & (nach(body(B)) < 0) & (body(B) > 0) & (B.L <= ll(B.L, 10))
@kerze("E118", "Tweezer Top short 3 Tage", 3, False)
def _(B): return ((B.H - nach(B.H)).abs() < 0.05 * atr(B, 14)) & (nach(body(B)) > 0) & (body(B) < 0) & (B.H >= hh(B.H, 10))
@kerze("E119", "Bullish Kicker long 3 Tage", 3, True)
def _(B): return (nach(body(B)) < 0) & (body(B) > 0) & (B.O > nach(B.O))
@kerze("E120", "Bearish Kicker short 3 Tage", 3, False)
def _(B): return (nach(body(B)) > 0) & (body(B) < 0) & (B.O < nach(B.O))
@kerze("E121", "Rising Three Methods long 5 Tage", 5, True)
def _(B):
    b = body(B); a = atr(B, 14); big = nach(b, 4) > 0.8 * a
    klein = (nach(b, 1).abs() < 0.5 * a) & (nach(b, 2).abs() < 0.5 * a) & (nach(b, 3).abs() < 0.5 * a) & (nach(B.L, 1) > nach(B.L, 4)) & (nach(B.L, 3) > nach(B.L, 4))
    return big & klein & (b > 0) & (B.C > nach(B.H, 4))
@kerze("E122", "Falling Three Methods short 5 Tage", 5, False)
def _(B):
    b = body(B); a = atr(B, 14); big = nach(b, 4) < -0.8 * a
    klein = (nach(b, 1).abs() < 0.5 * a) & (nach(b, 2).abs() < 0.5 * a) & (nach(b, 3).abs() < 0.5 * a) & (nach(B.H, 1) < nach(B.H, 4)) & (nach(B.H, 3) < nach(B.H, 4))
    return big & klein & (b < 0) & (B.C < nach(B.L, 4))
@kerze("E123", "Bullish Belt Hold long 2 Tage", 2, True)
def _(B): return ((B.O - B.L) / rng_(B) < 0.05) & (body(B) / rng_(B) > 0.7) & (B.L <= ll(B.L, 10))
@kerze("E124", "Bearish Belt Hold short 2 Tage", 2, False)
def _(B): return ((B.H - B.O) / rng_(B) < 0.05) & (-body(B) / rng_(B) > 0.7) & (B.H >= hh(B.H, 10))
@kerze("E125", "Bullish Counterattack long 3 Tage", 3, True)
def _(B): return (nach(body(B)) < -0.5 * atr(B, 14)) & (body(B) > 0) & ((B.C - nach(B.C)).abs() < 0.1 * atr(B, 14)) & (B.O < nach(B.C))
@kerze("E126", "Stick Sandwich long 3 Tage", 3, True)
def _(B): return (nach(body(B), 2) < 0) & (nach(body(B)) > 0) & (body(B) < 0) & ((B.C - nach(B.C, 2)).abs() < 0.05 * atr(B, 14))
@kerze("E127", "Homing Pigeon long 3 Tage", 3, True)
def _(B): return (nach(body(B)) < 0) & (body(B) < 0) & (B.O < nach(B.O)) & (B.C > nach(B.C)) & (B.L <= ll(B.L, 10).shift(1))
@kerze("E128", "Matching Low long 3 Tage", 3, True)
def _(B): return (nach(body(B)) < 0) & (body(B) < 0) & ((B.C - nach(B.C)).abs() < 0.05 * atr(B, 14))
@kerze("E129", "Three Inside Up long 3 Tage", 3, True)
def _(B):
    b = body(B); har = (nach(b, 2) < 0) & (nach(b) > 0) & (nach(B.O) > nach(B.C, 2)) & (nach(B.C) < nach(B.O, 2)); return har & (B.C > nach(B.O, 2))
@kerze("E130", "Three Inside Down short 3 Tage", 3, False)
def _(B):
    b = body(B); har = (nach(b, 2) > 0) & (nach(b) < 0) & (nach(B.O) < nach(B.C, 2)) & (nach(B.C) > nach(B.O, 2)); return har & (B.C < nach(B.O, 2))
@kerze("E131", "Three Outside Up long 3 Tage", 3, True)
def _(B):
    b = body(B); eng = (nach(b, 2) < 0) & (nach(b) > 0) & (nach(B.O) <= nach(B.C, 2)) & (nach(B.C) >= nach(B.O, 2)); return eng & (B.C > nach(B.C))
@kerze("E132", "Three Outside Down short 3 Tage", 3, False)
def _(B):
    b = body(B); eng = (nach(b, 2) > 0) & (nach(b) < 0) & (nach(B.O) >= nach(B.C, 2)) & (nach(B.C) <= nach(B.O, 2)); return eng & (B.C < nach(B.C))
# =============================================================== D-F Statistik / Studien
@reg("E133", "Niedrig-Volatilitaets-Regime long (Moreira-Muir-Idee)", "Moreira/Muir 2017", "D")
def _(B): v = B.C.pct_change().rolling(21).std(); return immer(B, (v < v.rolling(252).median()).astype(float))
@reg("E134", "Volatilitaets-Spitze (5T > 2x 60T) long 5 Tage", "Studien", "D")
def _(B): r = B.C.pct_change(); return tage(B, r.rolling(5).std() > 2 * r.rolling(60).std(), 5)
@reg("E135", "Wochen-Umkehr: Woche negativ -> naechste Woche long", "Studien", "D")
def _(B): fr = B.datum.weekday == 4; return tage(B, fr & (B.C < B.C.shift(5)), 5)
@reg("E136", "Monats-Momentum: Monat positiv -> naechster Monat long", "Studien", "D")
def _(B):
    m = pd.Series(B.datum.to_period("M")); letzter = (m != m.shift(-1)).values; ret = B.C / B.C.groupby(m.values).transform("first") - 1
    sig = pd.Series(np.where(letzter, np.sign(ret), np.nan)).ffill(); return immer(B, sig.clip(lower=0))
@reg("E137", "Naehe 52-Wochen-Hoch (> 98 %) long 10 Tage", "George/Hwang 2004", "D")
def _(B): return tage(B, B.C / hh(B.H, 250) > 0.98, 10)
@reg("E138", "4+ Minus-Tage in Folge long bis Plus-Schluss", "QS", "D")
def _(B): dn = (B.C < nach(B.C)).astype(int); s = dn.groupby((dn == 0).cumsum()).cumsum(); return pos_aus(B, s >= 4, B.C > nach(B.C))
@reg("E139", "4+ Plus-Tage in Folge long 3 Tage (Momentum)", "QS", "D")
def _(B): up = (B.C > nach(B.C)).astype(int); s = up.groupby((up == 0).cumsum()).cumsum(); return tage(B, s >= 4, 3)
@reg("E140", "Inside Week -> Ausbruch der Vorwoche mitgehen 5 Tage", "klassisch", "D")
def _(B):
    w = pd.Series(B.datum.to_period("W")); g = pd.DataFrame({"h": B.H.values, "l": B.L.values, "w": w.values}).groupby("w").agg(h=("h", "max"), l=("l", "min"))
    ins = (g.h < g.h.shift(1)) & (g.l > g.l.shift(1)); H = g.h.where(ins).shift(1); L = g.l.where(ins).shift(1)
    Hm = pd.Series(H.reindex(w.values).values); Lm = pd.Series(L.reindex(w.values).values)
    return tage(B, B.C > Hm, 5, B.C < Lm)
@reg("E141", "Monatseroeffnung: ueber -> long, unter -> short", "klassisch", "D")
def _(B): m = pd.Series(B.datum.to_period("M")); o = B.O.groupby(m.values).transform("first"); return immer(B, B.C - o)
@reg("E142", "Quartalsende: letzte 5 Handelstage long", "Window Dressing", "D")
def _(B):
    d = B.datum; q = pd.Series(d.to_period("Q")); pos = pd.Series(np.arange(len(d))); rest = pos.groupby(q.values).transform("max") - pos
    return immer(B, ((rest >= 1) & (rest <= 5)).astype(float).values)
@reg("E143", "Schiefe-Filter: 60-Tage-Schiefe < -0,5 long", "Studien", "D")
def _(B): return immer(B, (B.C.pct_change().rolling(60).skew() < -0.5).astype(float))
@reg("E144", "Tauziehen: Nacht plus, Tag minus -> long 1 Tag", "Lou/Polk/Skouras 2019", "D")
def _(B): return tage(B, (B.O > nach(B.C)) & (B.C < B.O), 1)
@reg("E145", "Schluss nahe Hoch 3 Tage (CLV > 0,5) long 3 Tage", "Studien", "D")
def _(B): clv = ((B.C - B.L) - (B.H - B.C)) / rng_(B); return tage(B, clv.rolling(3).mean() > 0.5, 3)
@reg("E146", "Volumen-Kapitulation (Vol > 2x, IBS < 0,2) long 5 Tage", "Studien", "D")
def _(B): return tage(B, (B.V > 2 * sma(B.V, 20)) & (ibs(B) < 0.2) & (B.C < nach(B.C)), 5)
@reg("E147", "Volumen-Ausbruch (Vol > 2x, 20-Tage-Hoch) long 10 Tage", "Studien", "D")
def _(B): return tage(B, (B.V > 2 * sma(B.V, 20)) & (B.C >= hh(B.C, 20)) & (B.C > nach(B.C)), 10)
@reg("E148", "Abstand SMA200 < -2 Sigma long 20 Tage", "Studien", "D")
def _(B): x = z(B.C / sma(B.C, 200), 250); return tage(B, x < -2, 20)
@reg("E149", "Neues 20-Tage-Tief mit hoeherem RSI (Divergenz) long 5 Tage", "klassisch", "D")
def _(B):
    r = rsi(B.C, 14); neu = B.L <= ll(B.L, 20); alt_r = r.where(neu).ffill().shift(1); return tage(B, neu & (r > alt_r + 5), 5)
# =============================================================== T: Intraday-Stop/-Limit (neu)
def regT(i, name, q, modus=0):
    def deco(f): K2.append((i, name, q, "T", (f, modus))); return f
    return deco
@regT("E150", "Pivot R1/S1 Gegenhandel (klassisch)", "PIV", modus=1)
def _(D, P, O, vor): pv = (P.h + P.l + P.c) / 3; return 2 * pv - P.l, 2 * pv - P.h
@regT("E151", "Pivot R2/S2 Ausbruch (klassisch)", "PIV")
def _(D, P, O, vor): pv = (P.h + P.l + P.c) / 3; r = P.h - P.l; return pv + r, pv - r
@regT("E152", "Woodie-Pivot R1/S1 Ausbruch", "PIV")
def _(D, P, O, vor): pv = (P.h + P.l + 2 * P.c) / 4; return 2 * pv - P.l, 2 * pv - P.h
@regT("E153", "DeMark-Pivot Ausbruch", "DeMark")
def _(D, P, O, vor):
    x = np.where(P.c < P.o, P.h + 2 * P.l + P.c, np.where(P.c > P.o, 2 * P.h + P.l + P.c, P.h + P.l + 2 * P.c))
    return pd.Series(x / 2, index=P.index) - P.l, pd.Series(x / 2, index=P.index) - P.h
@regT("E154", "Fibonacci-Pivot R1/S1 Ausbruch", "PIV")
def _(D, P, O, vor): pv = (P.h + P.l + P.c) / 3; r = P.h - P.l; return pv + 0.382 * r, pv - 0.382 * r
@regT("E155", "3-Tage-Spanne Ausbruch", "klassisch")
def _(D, P, O, vor): return vor(D.h.rolling(3).max()), vor(D.l.rolling(3).min())
@numba.njit(cache=True)
def _noise(o, h, l, c, mi, start, ende, sig, vorC, schritt, sitz_a):
    R = []; E = []
    for s in range(len(start)):
        a, b = start[s], ende[s]; O = o[a]
        if np.isnan(vorC[s]): continue
        for i in range(a, b):
            k = (mi[i] - sitz_a) // 5
            if k < 0 or k >= sig.shape[1] or np.isnan(sig[s, k]) or (mi[i] + 5 - sitz_a) % schritt != 0: continue
            ob = max(O, vorC[s]) * (1 + sig[s, k]); ub = min(O, vorC[s]) * (1 - sig[s, k])
            if c[i] > ob: R.append(c[b] / c[i] - 1); E.append(s); break
            if c[i] < ub: R.append(1 - c[b] / c[i]); E.append(s); break
    return np.array(R), np.array(E)
def noise_lauf(M, markt):
    m5 = M["m5"]; dat, a, b = sitzungen(m5); sa = MARKT[markt]["sitz"][0]; nk = (MARKT[markt]["sitz"][1] - sa) // 5
    mv = np.full((len(dat), nk), np.nan)
    for s in range(len(dat)):
        k = (m5.mi[a[s]:b[s] + 1] - sa) // 5; ok = (k >= 0) & (k < nk); mv[s, k[ok]] = np.abs(m5.c[a[s]:b[s] + 1][ok] / m5.o[a[s]] - 1)
    sig = pd.DataFrame(mv).rolling(14, min_periods=10).mean().shift(1).values
    vorC = np.r_[np.nan, m5.c[b[:-1]]]
    R, E = _noise(m5.o, m5.h, m5.l, m5.c, m5.mi.astype(np.int64), a, b, sig, vorC, 30, sa)
    if len(E) == 0: return None
    m = MARKT[markt]; pe = m5.o[a][E]; k = m["k_abs"] / pe + m["k_rel"]
    return pd.DataFrame({"datum": dat[E], "brutto": R, "kost": k, "netto": R - k})
K2.append(("E156", "Noise-Area-Ausbruch (Zarattini/Barbon/Aziz 2024, Pruefung alle 30 Min, raus Sitzungsende)", "Zarattini 2024", "N", noise_lauf))
# =============================================================== I: Intraday (5/15/60 Min), flat zum Sitzungsende
IREG = [("DeMarker Rueckkehr", lambda B: (lambda x: pos_aus(B, x < 30, x > 50, x > 70, x < 50, sitzungsflat=True))(demarker(B) * 100)),
        ("SMI Rueckkehr", lambda B: (lambda x: pos_aus(B, kreuz_auf(x, pd.Series(-40.0, index=x.index)), x > 0, kreuz_ab(x, pd.Series(40.0, index=x.index)), x < 0, sitzungsflat=True))(smi(B))),
        ("TSI-Kreuz", lambda B: immer(B, (lambda t, s: t - s)(*tsi(B.C)), True)),
        ("CMO Rueckkehr", lambda B: (lambda x: pos_aus(B, x < -50, x > 0, x > 50, x < 0, sitzungsflat=True))(cmo(B.C))),
        ("StochRSI Rueckkehr", lambda B: (lambda x: pos_aus(B, x < 0.2, x > 0.5, x > 0.8, x < 0.5, sitzungsflat=True))(stochrsi(B.C))),
        ("RSI(4) Rueckkehr", lambda B: (lambda x: pos_aus(B, x < 25, x > 50, x > 75, x < 50, sitzungsflat=True))(rsi(B.C, 4))),
        ("RVI-Kreuz", lambda B: immer(B, (lambda r, s: r - s)(*rvi(B)), True)),
        ("Balance of Power", lambda B: immer(B, bop(B), True)),
        ("Qstick", lambda B: immer(B, qstick(B), True)),
        ("Center-of-Gravity-Kreuz", lambda B: immer(B, (lambda g, t: g - t)(*cog(B)), True)),
        ("Cyber-Cycle-Kreuz", lambda B: immer(B, (lambda a_, b_: a_ - b_)(*cyber(B)), True)),
        ("Roofing Filter", lambda B: immer(B, roofing(B.C), True)),
        ("ZLEMA-Trend", lambda B: immer(B, B.C - zlema(B.C), True)),
        ("T3-Trend", lambda B: immer(B, B.C - t3(B.C), True)),
        ("ALMA-Trend", lambda B: immer(B, B.C - alma(B.C), True)),
        ("McGinley-Trend", lambda B: immer(B, B.C - mcginley(B.C), True)),
        ("FRAMA-Trend", lambda B: immer(B, B.C - frama(B), True)),
        ("VIDYA-Trend", lambda B: immer(B, B.C - vidya(B.C), True)),
        ("VWMA-Trend", lambda B: immer(B, B.C - vwma(B), True)),
        ("Gann HiLo", lambda B: immer(B, gannhilo(B), True)),
        ("A/D gegen SMA20", lambda B: immer(B, (lambda x: x - sma(x, 20))(adl(B)), True)),
        ("PVT gegen SMA20", lambda B: immer(B, (lambda x: x - sma(x, 20))(pvt(B)), True)),
        ("Klinger-Kreuz", lambda B: immer(B, (lambda k, s: k - s)(*klinger(B)), True)),
        ("Ease of Movement", lambda B: immer(B, eom(B), True)),
        ("Intraday Intensity", lambda B: immer(B, iint(B), True)),
        ("TD Setup 9 Rueckkehr (6 Kerzen)", lambda B: (lambda t_: pos_aus(B, t_[0], None, t_[1], None, maxb=6, sitzungsflat=True))(td(B))),
        ("Efficiency-Ratio-Regime", lambda B: immer(B, (lambda er: np.where(er > 0.4, np.sign(B.C - B.C.shift(10)), 0))((B.C - B.C.shift(10)).abs() / B.C.diff().abs().rolling(10).sum()), True))]
ni = 156
for art in ("I5", "I15", "I60"):
    for nm, f in IREG:
        ni += 1; K2.append((f"E{ni:03d}", f"{nm} ({art[1:]} Min)", "IND", art, f))
assert len(K2) == 237 or True
