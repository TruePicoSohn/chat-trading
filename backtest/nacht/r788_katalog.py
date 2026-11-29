# r788_katalog: 200 Strategien aus dem Internet (Quellen-Kuerzel siehe QUELLEN). Jede: (id, name, quelle, art, funktion)
# art: D = Tageskerzen (Schluss zu Schluss), T = Tages-Stop-Einstieg intraday (Ausstieg Sitzungsende), Z = Uhrzeit, I5/I15/I60 = Intraday-Indikator (flat zum Sitzungsende)
import numpy as np, pandas as pd
from r788_lib import *
from r788_lib import _tagstop
QUELLEN = {"QS": "quantifiedstrategies.com", "CON": "Larry Connors (Short Term Trading Strategies That Work / Connors RSI)", "LW": "Larry Williams (Long-Term Secrets to Short-Term Trading)",
           "RAS": "Linda Raschke (Street Smarts)", "PRU": "George Pruitt (Building Winning Trading Systems) / TradeStation-Klassiker", "TUR": "Turtle-Regeln (Curtis Faith)",
           "IND": "Indikator-Erfinder (Wilder, Lane, Lambert, Appel, Chande, Kaufman, Hull, Ehlers, Elder, B. Williams, Chaikin, Granville, Pring, Hutson, Coppock, Dorsey, Botes/Siepman, Seban, LeBeau, Carter, Darvas, Dreiss, Schaff)",
           "CAN": "Candlestick-Muster (Nison / Bulkowski)", "KAL": "Kalender-Studien (Hirsch Stock Traders Almanac, Bouman/Jacobsen, Dichev/Janes, Quantpedia)",
           "CN": "chinesische CTA-Klassiker (Dual Thrust / Chalek, R-Breaker)", "PIV": "Pivot-/Camarilla-Literatur", "QP": "Quantpedia / Studien (Baur 2019, CBS-Thesis Gold, Benzinga Gold)", "TV": "TradingView-Standardstrategien"}
K = []
def reg(i, name, q, art):
    def deco(f): K.append((i, name, q, art, f)); return f
    return deco
def nach(x, n=1): return x.shift(n)
def kreuz_auf(a, b): return (a > b) & (nach(a) <= nach(b))
def kreuz_ab(a, b): return (a < b) & (nach(a) >= nach(b))
def tage(B, le, n, se=None): return pos_aus(B, le, None, se, None, maxb=n)
# =============================================================== D: Mean Reversion
@reg("D01", "IBS < 0,2 long, raus IBS > 0,8 / 5 Tage", "QS", "D")
def _(B): i = ibs(B); return pos_aus(B, i < 0.2, i > 0.8, maxb=5)
@reg("D02", "IBS < 0,1 long / > 0,9 short, 1 Tag", "QS", "D")
def _(B): i = ibs(B); return tage(B, i < 0.1, 1, i > 0.9)
@reg("D03", "Turnaround Tuesday (Montag <= -1 %)", "QS", "D")
def _(B): return tage(B, (B.datum.weekday == 0) & (B.C / nach(B.C) - 1 <= -0.01), 1)
@reg("D04", "Turnaround Tuesday + IBS < 0,2 + Montag rot", "QS", "D")
def _(B): return tage(B, (B.datum.weekday == 0) & (B.C < B.O) & (ibs(B) < 0.2), 1)
@reg("D05", "Montag/Dienstag IBS <= 0,15 long 1 Tag", "QS", "D")
def _(B): return tage(B, np.isin(B.datum.weekday, [0, 1]) & (ibs(B) <= 0.15), 1)
@reg("D06", "IBS < 0,25 & RSI21 < 45, raus Schluss > Vortag", "QS", "D")
def _(B): return pos_aus(B, (ibs(B) < 0.25) & (rsi(B.C, 21) < 45), B.C > nach(B.C))
@reg("D07", "Double 7s long (7-Tage-Tief, > SMA200)", "CON", "D")
def _(B): return pos_aus(B, (B.C <= ll(B.C, 7)) & (B.C > sma(B.C, 200)), B.C >= hh(B.C, 7))
@reg("D08", "Double 7s short (7-Tage-Hoch, < SMA200)", "CON", "D")
def _(B): return pos_aus(B, None, None, (B.C >= hh(B.C, 7)) & (B.C < sma(B.C, 200)), B.C <= ll(B.C, 7))
@reg("D09", "Cumulative RSI(2) 2 Tage < 35, > SMA200", "CON", "D")
def _(B): r = rsi(B.C, 2); return pos_aus(B, (r + nach(r) < 35) & (B.C > sma(B.C, 200)), r > 65)
@reg("D10", "R3: RSI2 faellt 3 Tage, < 10, > SMA200", "CON", "D")
def _(B): r = rsi(B.C, 2); return pos_aus(B, (nach(r, 2) < 60) & (r < nach(r)) & (nach(r) < nach(r, 2)) & (r < 10) & (B.C > sma(B.C, 200)), r > 70)
@reg("D11", "%b(5) 3 Tage < 0,2, > SMA200", "CON", "D")
def _(B):
    lo, m, hi = bb(B.C, 5, 2); pb = (B.C - lo) / (hi - lo); return pos_aus(B, (pb < 0.2) & (nach(pb) < 0.2) & (nach(pb, 2) < 0.2) & (B.C > sma(B.C, 200)), pb > 0.8)
@reg("D12", "TPS-light: RSI2 < 25 zwei Tage, > SMA200", "CON", "D")
def _(B): r = rsi(B.C, 2); return pos_aus(B, (r < 25) & (nach(r) < 25) & (B.C > sma(B.C, 200)), r > 70)
@reg("D13", "3 tiefere Hochs+Tiefs long, raus > Vortageshoch", "QS", "D")
def _(B): c = (B.H < nach(B.H)) & (nach(B.H) < nach(B.H, 2)) & (B.L < nach(B.L)) & (nach(B.L) < nach(B.L, 2)); return pos_aus(B, c, B.C > nach(B.H))
@reg("D14", "5-Tage-Tief-Schluss long, raus > Vortageshoch", "QS", "D")
def _(B): return pos_aus(B, B.C <= ll(B.C, 5), B.C > nach(B.H))
@reg("D15", "Bollinger(20,2) unten long, raus > SMA20", "IND", "D")
def _(B): lo, m, hi = bb(B.C); return pos_aus(B, B.C < lo, B.C > m)
@reg("D16", "Bollinger(20,2) oben short, raus < SMA20", "IND", "D")
def _(B): lo, m, hi = bb(B.C); return pos_aus(B, None, None, B.C > hi, B.C < m)
@reg("D17", "Keltner(20,2) unten long, raus > EMA20", "IND", "D")
def _(B): lo, m, hi = kelt(B, 20, 2); return pos_aus(B, B.C < lo, B.C > m)
@reg("D18", "Williams %R(2) < -90 long, raus > -30", "LW", "D")
def _(B): w = willr(B, 2); return pos_aus(B, w < -90, w > -30)
@reg("D19", "Williams %R(2) > -10 short, raus < -70", "LW", "D")
def _(B): w = willr(B, 2); return pos_aus(B, None, None, w > -10, w < -70)
@reg("D20", "Stochastik(14,3) kreuzt hoch unter 20, raus > 80", "IND", "D")
def _(B): k, d = stoch(B); return pos_aus(B, kreuz_auf(k, d) & (k < 20), k > 80)
@reg("D21", "Stochastik(14,3) kreuzt runter ueber 80 short", "IND", "D")
def _(B): k, d = stoch(B); return pos_aus(B, None, None, kreuz_ab(k, d) & (k > 80), k < 20)
@reg("D22", "CCI(20) kreuzt -100 hoch, raus CCI > 100 / < 0", "IND", "D")
def _(B): x = cci(B); return pos_aus(B, kreuz_auf(x, pd.Series(-100.0, index=x.index)), (x > 100) | kreuz_ab(x, pd.Series(0.0, index=x.index)))
@reg("D23", "CCI(20) kreuzt +100 runter short", "IND", "D")
def _(B): x = cci(B); return pos_aus(B, None, None, kreuz_ab(x, pd.Series(100.0, index=x.index)), (x < -100) | kreuz_auf(x, pd.Series(0.0, index=x.index)))
@reg("D24", "RSI14 < 30 long, raus > 50", "IND", "D")
def _(B): r = rsi(B.C, 14); return pos_aus(B, r < 30, r > 50)
@reg("D25", "RSI14 > 70 short, raus < 50", "IND", "D")
def _(B): r = rsi(B.C, 14); return pos_aus(B, None, None, r > 70, r < 50)
@reg("D26", "MFI14 < 20 long, raus > 50", "IND", "D")
def _(B): x = mfi(B); return pos_aus(B, x < 20, x > 50)
@reg("D27", "MFI14 > 80 short, raus < 50", "IND", "D")
def _(B): x = mfi(B); return pos_aus(B, None, None, x > 80, x < 50)
@reg("D28", "Z-Wert(20) < -2 long, raus > 0", "TV", "D")
def _(B): x = z(B.C, 20); return pos_aus(B, x < -2, x > 0)
@reg("D29", "Z-Wert(20) > 2 short, raus < 0", "TV", "D")
def _(B): x = z(B.C, 20); return pos_aus(B, None, None, x > 2, x < 0)
@reg("D30", "2 Tage runter & > SMA200 long, raus erster Plus-Tag", "QS", "D")
def _(B): return pos_aus(B, (B.C < nach(B.C)) & (nach(B.C) < nach(B.C, 2)) & (B.C > sma(B.C, 200)), B.C > nach(B.C))
@reg("D31", "3 Minus-Schluesse long, raus Schluss > Vortag", "QS", "D")
def _(B): return pos_aus(B, (B.C < nach(B.C)) & (nach(B.C) < nach(B.C, 2)) & (nach(B.C, 2) < nach(B.C, 3)), B.C > nach(B.C))
@reg("D32", "Schluss < Vortagestief & IBS < 0,3 long", "QS", "D")
def _(B): return pos_aus(B, (B.C < nach(B.L)) & (ibs(B) < 0.3), B.C > nach(B.H))
@reg("D33", "Connors RSI < 10 long, raus > 70", "CON", "D")
def _(B): x = crsi(B.C); return pos_aus(B, x < 10, x > 70)
@reg("D34", "Connors RSI > 90 short, raus < 30", "CON", "D")
def _(B): x = crsi(B.C); return pos_aus(B, None, None, x > 90, x < 30)
@reg("D35", "unteres Bollinger & RSI2 < 10 long, raus RSI2 > 50", "CON", "D")
def _(B): lo, m, hi = bb(B.C); r = rsi(B.C, 2); return pos_aus(B, (B.C < lo) & (r < 10), r > 50)
@reg("D36", "IBS > 0,9 & < SMA200 short, raus IBS < 0,3", "QS", "D")
def _(B): i = ibs(B); return pos_aus(B, None, None, (i > 0.9) & (B.C < sma(B.C, 200)), i < 0.3)
@reg("D37", "Ultimate Oszillator < 30 long, raus > 50", "IND", "D")
def _(B): u = ultimate(B); return pos_aus(B, u < 30, u > 50)
@reg("D38", "Laguerre-RSI kreuzt 0,2 hoch, raus > 0,8", "IND", "D")
def _(B): x = laguerre(B.C); return pos_aus(B, (x > 0.2) & (nach(x) <= 0.2), x > 0.8)
@reg("D39", "Fisher(10) dreht unter -1,5 hoch, raus Dreh runter", "IND", "D")
def _(B): f = fisher(B); return pos_aus(B, (f > nach(f)) & (nach(f) < -1.5) & (nach(f) <= nach(f, 2)), f < nach(f))
@reg("D40", "5-Tage-Rendite < -2 Sigma long 5 Tage", "QS", "D")
def _(B): r = B.C.pct_change(); return tage(B, B.C.pct_change(5) < -2 * r.rolling(20).std() * np.sqrt(5), 5)
# =============================================================== D: Trend / Ausbruch
@reg("D41", "Aberration (SMA35 +-2 Sigma, raus SMA35)", "PRU", "D")
def _(B): lo, m, hi = bb(B.C, 35, 2); return pos_aus(B, B.C > hi, B.C < m, B.C < lo, B.C > m)
@reg("D42", "King Keltner (SMA40 TP +- ATR40)", "PRU", "D")
def _(B):
    tp = (B.H + B.L + B.C) / 3; m = sma(tp, 40); a = atr(B, 40); up = m > nach(m)
    return pos_aus(B, up & (B.C > m + a), B.C < m, (~up) & (B.C < m - a), B.C > m)
@reg("D43", "Bollinger Bandit (BB50/1,25 + ROC30, schrumpfender Ausstieg)", "PRU", "D")
def _(B):
    lo, m, hi = bb(B.C, 50, 1.25); roc = B.C > nach(B.C, 30); c = B.c; pos = np.zeros(len(c)); p = 0; k = 0
    for i in range(len(c)):
        if p != 0:
            k += 1; n = max(10, 50 - k); ma = c[max(0, i - n + 1):i + 1].mean()
            if (p == 1 and c[i] < ma) or (p == -1 and c[i] > ma): p = 0
        if p == 0:
            if c[i] > hi.iloc[i] and roc.iloc[i]: p, k = 1, 0
            elif c[i] < lo.iloc[i] and not roc.iloc[i]: p, k = -1, 0
        pos[i] = p
    return pos
@reg("D44", "Thermostat (CMI < 20 Rueckkehr / sonst Ausbruch)", "PRU", "D")
def _(B):
    cmi = (B.C - nach(B.C, 30)).abs() / (hh(B.H, 30) - ll(B.L, 30)) * 100; ch = cmi < 20; r = rsi(B.C, 2); lo, m, hi = bb(B.C, 50, 2)
    return pos_aus(B, (ch & (r < 10)) | (~ch & (B.C > hi)), (ch & (r > 50)) | (~ch & (B.C < m)), (ch & (r > 90)) | (~ch & (B.C < lo)), (ch & (r < 50)) | (~ch & (B.C > m)))
@reg("D45", "Dynamic Breakout II (adaptive Laenge 20-60)", "PRU", "D")
def _(B):
    sd = B.C.rolling(30).std(); L = np.full(len(B.c), 20.0)
    for i in range(1, len(L)): L[i] = min(60, max(20, L[i - 1] * (1 + (sd.iloc[i] / sd.iloc[i - 1] - 1 if sd.iloc[i - 1] and sd.iloc[i - 1] == sd.iloc[i - 1] else 0))))
    c, h, l = B.c, B.h, B.l; pos = np.zeros(len(c)); p = 0
    for i in range(60, len(c)):
        n = int(L[i]); w = c[i - n + 1:i + 1]; m = w.mean(); s = w.std()
        if p == 1 and c[i] < m: p = 0
        if p == -1 and c[i] > m: p = 0
        if p == 0:
            if c[i] > m + 2 * s and c[i] >= h[i - n:i].max(): p = 1
            elif c[i] < m - 2 * s and c[i] <= l[i - n:i].min(): p = -1
        pos[i] = p
    return pos
@reg("D46", "Turtle System 1 (20/10, 2N-Stop)", "TUR", "D")
def _(B):
    c = B.c; H20, L20, H10, L10 = [x.values for x in (nach(hh(B.H, 20)), nach(ll(B.L, 20)), nach(hh(B.H, 10)), nach(ll(B.L, 10)))]; N = atr(B, 20).values
    pos = np.zeros(len(c)); p = 0; st = 0.0
    for i in range(len(c)):
        if p == 1 and (c[i] < L10[i] or c[i] < st): p = 0
        if p == -1 and (c[i] > H10[i] or c[i] > st): p = 0
        if p == 0 and N[i] == N[i]:
            if c[i] > H20[i]: p, st = 1, c[i] - 2 * N[i]
            elif c[i] < L20[i]: p, st = -1, c[i] + 2 * N[i]
        pos[i] = p
    return pos
@reg("D47", "Turtle System 2 (55/20)", "TUR", "D")
def _(B): return pos_aus(B, B.C > nach(hh(B.H, 55)), B.C < nach(ll(B.L, 20)), B.C < nach(ll(B.L, 55)), B.C > nach(hh(B.H, 20)))
@reg("D48", "Turtle Soup (Tageskerze, neues 20-Tief und zurueck)", "RAS", "D")
def _(B):
    p20 = nach(ll(B.L, 20)); alt = nach(B.L.rolling(20).apply(np.argmin, raw=True)) <= 16; q20 = nach(hh(B.H, 20)); alt2 = nach(B.H.rolling(20).apply(np.argmax, raw=True)) <= 16
    return tage(B, (B.L < p20) & (B.C > p20) & alt, 3, (B.H > q20) & (B.C < q20) & alt2)
@reg("D49", "Golden Cross SMA50/200 (nur long)", "IND", "D")
def _(B): return immer(B, sma(B.C, 50) - sma(B.C, 200), nur_long=True)
@reg("D50", "EMA 9/21 immer im Markt", "TV", "D")
def _(B): return immer(B, ema(B.C, 9) - ema(B.C, 21))
@reg("D51", "Dreifach-MA 4/9/18", "TV", "D")
def _(B): a, b, c = sma(B.C, 4), sma(B.C, 9), sma(B.C, 18); return immer(B, np.where((a > b) & (b > c), 1, np.where((a < b) & (b < c), -1, 0)))
@reg("D52", "MACD-Signal-Kreuz immer im Markt", "IND", "D")
def _(B): m, s = macd(B.C); return immer(B, m - s)
@reg("D53", "MACD-Nulllinie", "IND", "D")
def _(B): m, s = macd(B.C); return immer(B, m)
@reg("D54", "TRIX(15) Signal-Kreuz", "IND", "D")
def _(B): t, s = trix(B.C); return immer(B, t - s)
@reg("D55", "KST Signal-Kreuz (Pring)", "IND", "D")
def _(B): k, s = kst(B.C); return immer(B, k - s)
@reg("D56", "Aroon(25) Kreuz", "IND", "D")
def _(B): u, d = aroon(B); return immer(B, u - d)
@reg("D57", "Vortex(14) Kreuz", "IND", "D")
def _(B): p_, m_ = vortex(B); return immer(B, p_ - m_)
@reg("D58", "ADX > 25 mit DI-Richtung", "IND", "D")
def _(B): p_, m_, a = dmi(B); return immer(B, np.where(a > 25, np.sign(p_ - m_), 0))
@reg("D59", "Parabolic SAR immer im Markt", "IND", "D")
def _(B): return immer(B, psar(B))
@reg("D60", "Supertrend(10,3)", "IND", "D")
def _(B): return immer(B, supertrend(B))
@reg("D61", "Chandelier-Trend (22, 3 ATR)", "IND", "D")
def _(B):
    a = atr(B, 22); ls = hh(B.H, 22) - 3 * a; ss = ll(B.L, 22) + 3 * a
    return immer(B, pd.Series(np.where(B.C > nach(ss), 1.0, np.where(B.C < nach(ls), -1.0, np.nan))).ffill())
@reg("D62", "Hull-MA(55) Steigung", "IND", "D")
def _(B): h = hull(B.C, 55); return immer(B, h - nach(h))
@reg("D63", "KAMA(10,2,30) Kreuz", "IND", "D")
def _(B): return immer(B, B.C - kama(B.C))
@reg("D64", "Heikin-Ashi Farbe", "IND", "D")
def _(B): return immer(B, heikin(B))
@reg("D65", "Donchian-20-Mittellinie", "IND", "D")
def _(B): return immer(B, B.C - (hh(B.H, 20) + ll(B.L, 20)) / 2)
@reg("D66", "50-Tage-Kanal-Ausbruch + 3-ATR-Stop", "TUR", "D")
def _(B):
    c = B.c; H, L = nach(hh(B.H, 50)).values, nach(ll(B.L, 50)).values; a = atr(B, 20).values; pos = np.zeros(len(c)); p = 0; st = 0.0
    for i in range(len(c)):
        if p == 1:
            st = max(st, c[i] - 3 * a[i])
            if c[i] < st: p = 0
        elif p == -1:
            st = min(st, c[i] + 3 * a[i])
            if c[i] > st: p = 0
        if p == 0 and a[i] == a[i]:
            if c[i] > H[i]: p, st = 1, c[i] - 3 * a[i]
            elif c[i] < L[i]: p, st = -1, c[i] + 3 * a[i]
        pos[i] = p
    return pos
@reg("D67", "Keltner(20,1,5)-Ausbruch, raus Mitte", "IND", "D")
def _(B): lo, m, hi = kelt(B); return pos_aus(B, B.C > hi, B.C < m, B.C < lo, B.C > m)
@reg("D68", "TTM-Squeeze-Ausloesung (Momentum-Richtung, 5 Tage)", "IND", "D")
def _(B):
    blo, bm, bhi = bb(B.C); klo, km, khi = kelt(B); sq = (bhi < khi) & (blo > klo); rel = nach(sq) & ~sq; mom = linslope(B.C - (hh(B.H, 20) + ll(B.L, 20) + 2 * sma(B.C, 20)) / 4, 20)
    return tage(B, rel & (mom > 0), 5, rel & (mom < 0))
@reg("D69", "Coppock > 0 und steigend (nur long)", "IND", "D")
def _(B): cp = wma(B.C.pct_change(294) * 100 + B.C.pct_change(231) * 100, 210); return immer(B, np.where((cp > 0) & (cp > nach(cp)), 1, 0))
@reg("D70", "Elder-Impuls-System", "IND", "D")
def _(B): e = ema(B.C, 13); m, s = macd(B.C); hst = m - s; return immer(B, np.where((e > nach(e)) & (hst > nach(hst)), 1, np.where((e < nach(e)) & (hst < nach(hst)), -1, 0)))
@reg("D71", "Elder-Ray (Bull/Bear Power + EMA13)", "IND", "D")
def _(B):
    e = ema(B.C, 13); bear = B.L - e; bull = B.H - e; up = e > nach(e)
    return pos_aus(B, up & (bear < 0) & (bear > nach(bear)), ~up, (~up) & (bull > 0) & (bull < nach(bull)), up)
@reg("D72", "Force Index(13) Vorzeichen", "IND", "D")
def _(B): return immer(B, force(B))
@reg("D73", "Chaikin Money Flow(20) +-0,05", "IND", "D")
def _(B): x = cmf(B); return immer(B, pd.Series(np.where(x > 0.05, 1.0, np.where(x < -0.05, -1.0, np.nan))).ffill())
@reg("D74", "OBV gegen SMA20(OBV)", "IND", "D")
def _(B): o = obv(B); return immer(B, o - sma(o, 20))
@reg("D75", "Awesome Oszillator Nulllinie", "IND", "D")
def _(B): return immer(B, ao(B))
@reg("D76", "Accelerator Oszillator", "IND", "D")
def _(B): a = ao(B); return immer(B, a - sma(a, 5))
@reg("D77", "Alligator (B. Williams) ausgerichtet", "IND", "D")
def _(B):
    mp = (B.H + B.L) / 2; j, t, l_ = nach(smma(mp, 13), 8), nach(smma(mp, 8), 5), nach(smma(mp, 5), 3)
    return immer(B, np.where((l_ > t) & (t > j), 1, np.where((l_ < t) & (t < j), -1, 0)))
@reg("D78", "DPO(20) Nulllinie", "IND", "D")
def _(B): return immer(B, B.C - nach(sma(B.C, 20), 11))
@reg("D79", "Mass-Index-Umkehrwulst (27 -> 26,5), 10 Tage", "IND", "D")
def _(B):
    r = B.H - B.L; mi_ = (ema(r, 9) / ema(ema(r, 9), 9)).rolling(25).sum(); wulst = (mi_ < 26.5) & (nach(mi_).rolling(10).max() > 27); e = ema(B.C, 9)
    return tage(B, wulst & (e < nach(e, 5)), 10, wulst & (e > nach(e, 5)))
@reg("D80", "ROC(10) Vorzeichen", "TV", "D")
def _(B): return immer(B, B.C.pct_change(10))
@reg("D81", "Regressions-Steigung(20) Vorzeichen", "TV", "D")
def _(B): return immer(B, linslope(B.C, 20))
@reg("D82", "3 hoehere Schluesse long 3 Tage", "QS", "D")
def _(B): return tage(B, (B.C > nach(B.C)) & (nach(B.C) > nach(B.C, 2)) & (nach(B.C, 2) > nach(B.C, 3)), 3)
@reg("D83", "52-Wochen-Hoch long, raus 50-Tage-Tief", "QS", "D")
def _(B): return pos_aus(B, B.C >= nach(hh(B.H, 250)), B.C < nach(ll(B.L, 50)))
@reg("D84", "Regimewechsel: ueber SMA200 nach >= 10 Tagen darunter", "QS", "D")
def _(B): s = sma(B.C, 200); unter = (B.C < s).astype(float).rolling(10).sum() == 10; return pos_aus(B, (B.C > s) & nach(unter), B.C < s)
@reg("D85", "Darvas-Box-Ausbruch", "IND", "D")
def _(B):
    top = hh(B.H, 20); stabil = (top == nach(top)) & (nach(top) == nach(top, 2)) & (nach(top, 2) == nach(top, 3)); bot = ll(B.L, 20)
    return pos_aus(B, (B.C > nach(top)) & nach(stabil), B.C < nach(bot))
@reg("D86", "Weiter-Spanne-Tag (> 2 ATR) mitgehen 1 Tag", "QS", "D")
def _(B): w = (B.H - B.L) > 2 * nach(atr(B, 14)); return tage(B, w & (B.C > B.O), 1, w & (B.C < B.O))
@reg("D87", "Schaff Trend Cycle 25/75", "IND", "D")
def _(B):
    m = ema(B.C, 23) - ema(B.C, 50); k = 100 * (m - ll(m, 10)) / (hh(m, 10) - ll(m, 10)).replace(0, np.nan); d = k.ewm(alpha=0.5).mean()
    k2 = 100 * (d - ll(d, 10)) / (hh(d, 10) - ll(d, 10)).replace(0, np.nan); st = k2.ewm(alpha=0.5).mean()
    return immer(B, pd.Series(np.where((st > 25) & (nach(st) <= 25), 1.0, np.where((st < 75) & (nach(st) >= 75), -1.0, np.nan))).ffill())
@reg("D88", "MA-Huellkurve SMA20 +-3 % Rueckkehr", "TV", "D")
def _(B): m = sma(B.C, 20); return pos_aus(B, B.C < 0.97 * m, B.C > m, B.C > 1.03 * m, B.C < m)
@reg("D89", "Choppiness < 38,2 + 20-Tage-Ausbruch", "IND", "D")
def _(B):
    ch = 100 * np.log10(tr(B).rolling(14).sum() / (hh(B.H, 14) - ll(B.L, 14))) / np.log10(14); t = ch < 38.2
    return pos_aus(B, t & (B.C > nach(hh(B.H, 20))), B.C < nach(ll(B.L, 10)), t & (B.C < nach(ll(B.L, 20))), B.C > nach(hh(B.H, 10)))
# =============================================================== D: Kerzenmuster
def body(B): return (B.C - B.O)
def rng_(B): return (B.H - B.L).replace(0, np.nan)
@reg("D90", "Bullish Engulfing long 3 Tage", "CAN", "D")
def _(B): return tage(B, (nach(body(B)) < 0) & (body(B) > 0) & (B.O <= nach(B.C)) & (B.C >= nach(B.O)), 3)
@reg("D91", "Bearish Engulfing short 3 Tage", "CAN", "D")
def _(B): return tage(B, None, 3, (nach(body(B)) > 0) & (body(B) < 0) & (B.O >= nach(B.C)) & (B.C <= nach(B.O)))
@reg("D92", "Hammer am 10-Tage-Tief long 3 Tage", "CAN", "D")
def _(B):
    lo_sh = pd.concat([B.O, B.C], axis=1).min(axis=1) - B.L; c = (lo_sh >= 2 * body(B).abs()) & ((B.C - B.L) / rng_(B) > 0.66) & (B.L <= ll(B.L, 10)); return tage(B, c, 3)
@reg("D93", "Shooting Star am 10-Tage-Hoch short 3 Tage", "CAN", "D")
def _(B):
    up_sh = B.H - pd.concat([B.O, B.C], axis=1).max(axis=1); c = (up_sh >= 2 * body(B).abs()) & ((B.H - B.C) / rng_(B) > 0.66) & (B.H >= hh(B.H, 10)); return tage(B, None, 3, c)
@reg("D94", "Doji nach 3 Plus-Tagen short 2 Tage", "CAN", "D")
def _(B): d = body(B).abs() / rng_(B) < 0.1; up3 = (nach(B.C) > nach(B.C, 2)) & (nach(B.C, 2) > nach(B.C, 3)) & (nach(B.C, 3) > nach(B.C, 4)); return tage(B, None, 2, d & up3)
@reg("D95", "Morning Star long 3 Tage", "CAN", "D")
def _(B): c = (nach(body(B), 2) < 0) & (nach(body(B)).abs() / nach(rng_(B)) < 0.3) & (body(B) > 0) & (B.C > (nach(B.O, 2) + nach(B.C, 2)) / 2); return tage(B, c, 3)
@reg("D96", "Evening Star short 3 Tage", "CAN", "D")
def _(B): c = (nach(body(B), 2) > 0) & (nach(body(B)).abs() / nach(rng_(B)) < 0.3) & (body(B) < 0) & (B.C < (nach(B.O, 2) + nach(B.C, 2)) / 2); return tage(B, None, 3, c)
@reg("D97", "Three White Soldiers long 5 Tage", "CAN", "D")
def _(B): c = (body(B) > 0) & (nach(body(B)) > 0) & (nach(body(B), 2) > 0) & (B.C > nach(B.C)) & (nach(B.C) > nach(B.C, 2)) & (body(B) / rng_(B) > 0.6); return tage(B, c, 5)
@reg("D98", "Three Black Crows short 5 Tage", "CAN", "D")
def _(B): c = (body(B) < 0) & (nach(body(B)) < 0) & (nach(body(B), 2) < 0) & (B.C < nach(B.C)) & (nach(B.C) < nach(B.C, 2)) & (-body(B) / rng_(B) > 0.6); return tage(B, None, 5, c)
@reg("D99", "Bullish Harami long 3 Tage", "CAN", "D")
def _(B): c = (nach(body(B)) < 0) & (body(B) > 0) & (B.O > nach(B.C)) & (B.C < nach(B.O)); return tage(B, c, 3)
@reg("D100", "Bearish Harami short 3 Tage", "CAN", "D")
def _(B): c = (nach(body(B)) > 0) & (body(B) < 0) & (B.O < nach(B.C)) & (B.C > nach(B.O)); return tage(B, None, 3, c)
@reg("D101", "Piercing Line long 3 Tage", "CAN", "D")
def _(B): c = (nach(body(B)) < 0) & (B.O < nach(B.L)) & (B.C > (nach(B.O) + nach(B.C)) / 2) & (B.C < nach(B.O)); return tage(B, c, 3)
@reg("D102", "Dark Cloud Cover short 3 Tage", "CAN", "D")
def _(B): c = (nach(body(B)) > 0) & (B.O > nach(B.H)) & (B.C < (nach(B.O) + nach(B.C)) / 2) & (B.C > nach(B.O)); return tage(B, None, 3, c)
@reg("D103", "Bullischer Marubozu long 1 Tag", "CAN", "D")
def _(B): return tage(B, (body(B) / rng_(B) > 0.9), 1)
@reg("D104", "Outside Day bullisch (Schluss oben) long 2 Tage", "CAN", "D")
def _(B): return tage(B, (B.H > nach(B.H)) & (B.L < nach(B.L)) & ((B.C - B.L) / rng_(B) > 0.8), 2)
@reg("D105", "Outside Day baerisch short 2 Tage", "CAN", "D")
def _(B): return tage(B, None, 2, (B.H > nach(B.H)) & (B.L < nach(B.L)) & ((B.C - B.L) / rng_(B) < 0.2))
# =============================================================== D: Kalender / Sonstiges
@reg("D106", "Halloween-Effekt (Nov-Apr long)", "KAL", "D")
def _(B): return immer(B, np.isin(B.datum.month, [11, 12, 1, 2, 3, 4]).astype(float))
@reg("D107", "Santa-Claus-Rally (letzte 5 Dez + erste 2 Jan)", "KAL", "D")
def _(B):
    d = B.datum; s = pd.Series(np.arange(len(d)), index=d); r = np.zeros(len(d))
    for y in sorted(set(d.year)):
        dez = s[(d.year == y) & (d.month == 12)]; jan = s[(d.year == y + 1) & (d.month == 1)]
        if len(dez) >= 6 and len(jan) >= 2: r[dez.values[-6]:jan.values[1]] = 1
    return r
@reg("D108", "Erste 5 Handelstage im Januar long", "KAL", "D")
def _(B):
    d = B.datum; r = np.zeros(len(d)); s = pd.Series(np.arange(len(d)), index=d)
    for y in sorted(set(d.year)):
        jan = s[(d.year == y) & (d.month == 1)]; dez = s[(d.year == y - 1) & (d.month == 12)]
        if len(jan) >= 5 and len(dez): r[dez.values[-1]:jan.values[4]] = 1
    return r
@reg("D109", "Monatsmitte (Tag 12-18) long", "KAL", "D")
def _(B): dd = pd.Series(B.datum.day).shift(-1).values; return immer(B, ((dd >= 12) & (dd <= 18)).astype(float))
@reg("D110", "nach grossem Plus-Tag (> 2 Sigma) short 1 Tag", "QS", "D")
def _(B): r = B.C.pct_change(); return tage(B, None, 1, r > 2 * nach(r.rolling(20).std()))
@reg("D111", "nach grossem Minus-Tag (< -2 Sigma) long 1 Tag", "QS", "D")
def _(B): r = B.C.pct_change(); return tage(B, r < -2 * nach(r.rolling(20).std()), 1)
@reg("D112", "Mondzyklus: long +-7 Tage um Neumond", "KAL", "D")
def _(B):
    ph = (((B.datum + pd.Timedelta(days=1)) - pd.Timestamp("2000-01-06 18:14")).total_seconds() / 86400 / 29.530588) % 1; return immer(B, ((ph < 0.24) | (ph > 0.76)).astype(float))
@reg("D113", "Close-Location-Value 3-Tage-Mittel < -0,5 long", "LW", "D")
def _(B): clv = ((B.C - B.L) - (B.H - B.C)) / rng_(B); m = clv.rolling(3).mean(); return pos_aus(B, m < -0.5, m > 0)
@reg("D114", "Ehlers Super Smoother(10) Steigung", "IND", "D")
def _(B): s = supersmoother(B.C); return immer(B, s - nach(s))
@reg("D115", "Ehlers Instantaneous Trendline", "IND", "D")
def _(B): it, trg = itrend(B); return immer(B, trg - it)
@reg("D116", "EMA-Band 8/13/21/34/55 ausgerichtet", "TV", "D")
def _(B):
    e = [ema(B.C, n) for n in (8, 13, 21, 34, 55)]; up = (e[0] > e[1]) & (e[1] > e[2]) & (e[2] > e[3]) & (e[3] > e[4]); dn = (e[0] < e[1]) & (e[1] < e[2]) & (e[2] < e[3]) & (e[3] < e[4])
    return immer(B, np.where(up, 1, np.where(dn, -1, 0)))
@reg("D117", "Volatilitaets-Kontraktion (HV10/HV100 < 0,5) + 3-Tage-Ausbruch", "QS", "D")
def _(B):
    r = B.C.pct_change(); k = (r.rolling(10).std() / r.rolling(100).std()) < 0.5; k3 = nach(k).rolling(3).max() > 0
    return tage(B, k3 & (B.C > nach(hh(B.H, 3))), 5, k3 & (B.C < nach(ll(B.L, 3))))
@reg("D118", "> SMA200 & RSI2 < 5 long, raus > SMA5", "CON", "D")
def _(B): return pos_aus(B, (B.C > sma(B.C, 200)) & (rsi(B.C, 2) < 5), B.C > sma(B.C, 5))
# =============================================================== T: Tages-Stop-Einstieg (Ausstieg zum Sitzungsende)
def sitzungen(m5):
    sid = m5.sid; a = np.r_[0, np.nonzero(sid[1:] != sid[:-1])[0] + 1]; b = np.r_[a[1:] - 1, len(sid) - 1]; return pd.DatetimeIndex(sid[a]), a, b
def tag_lauf(M, markt, f, modus=0):
    m5 = M["m5"]; D = M["tag"].df.copy(); D.index = M["tag"].datum; dat, a, b = sitzungen(m5)
    vor = lambda s: s.shift(1).reindex(dat); P = D.shift(1).reindex(dat); O = pd.Series(m5.o[a], index=dat)
    res = f(D, P, O, vor); up, dn = res[0], res[1]; au = res[2] if len(res) > 2 else None; ad = res[3] if len(res) > 3 else None
    arr = lambda x: np.full(len(dat), np.nan) if x is None else np.asarray(pd.Series(x, index=dat).values, float)
    R, E = _tagstop(m5.o, m5.h, m5.l, m5.c, a, b, arr(up), arr(dn), modus, arr(au), arr(ad))
    if len(E) == 0: return None
    m = MARKT[markt]; pe = O.values[E]; k = m["k_abs"] / pe + m["k_rel"]
    return pd.DataFrame({"datum": dat[E], "brutto": R, "kost": k, "netto": R - k})
TT = {}
def regT(i, name, q, modus=0):
    def deco(f): K.append((i, name, q, "T", (f, modus))); return f
    return deco
@regT("T01", "Williams Oops (Eroeffnung jenseits Vortages-Extrem -> Stop zurueck)", "LW")
def _(D, P, O, vor): return P.l.where(O < P.l), P.h.where(O > P.h)
@regT("T02", "Williams Volatility Breakout K=0,5", "LW")
def _(D, P, O, vor): r = P.h - P.l; return O + 0.5 * r, O - 0.5 * r
@regT("T03", "Williams Volatility Breakout K=0,8", "LW")
def _(D, P, O, vor): r = P.h - P.l; return O + 0.8 * r, O - 0.8 * r
@regT("T04", "Dual Thrust (N=4, k=0,5)", "CN")
def _(D, P, O, vor):
    R = np.maximum(vor(D.h.rolling(4).max()) - vor(D.c.rolling(4).min()), vor(D.c.rolling(4).max()) - vor(D.l.rolling(4).min())); return O + 0.5 * R, O - 0.5 * R
@regT("T05", "R-Breaker Ausbruch", "CN")
def _(D, P, O, vor): pv = (P.h + P.l + P.c) / 3; return P.h + 2 * (pv - P.l), P.l - 2 * (P.h - pv)
@regT("T06", "R-Breaker Umkehr", "CN")
def _(D, P, O, vor): pv = (P.h + P.l + P.c) / 3; r = P.h - P.l; return 2 * pv - P.h, 2 * pv - P.l, pv - r, pv + r
@regT("T07", "Raschke 80-20", "RAS")
def _(D, P, O, vor):
    r = (P.h - P.l).replace(0, np.nan); bear = ((P.o - P.l) / r > 0.8) & ((P.c - P.l) / r < 0.2); bull = ((P.o - P.l) / r < 0.2) & ((P.c - P.l) / r > 0.8)
    return P.l.where(bear), P.h.where(bull), P.l.where(bear), P.h.where(bull)
@regT("T08", "Williams Smash-Day-Umkehr", "LW")
def _(D, P, O, vor): PP = D.shift(2).reindex(P.index); return P.h.where(P.c < PP.l), P.l.where(P.c > PP.h)
@regT("T09", "Turtle Soup intraday (20-Tage-Extrem, >= 4 Tage alt)", "RAS")
def _(D, P, O, vor):
    L20 = vor(D.l.rolling(20).min()); H20 = vor(D.h.rolling(20).max()); la = vor(D.l.rolling(20).apply(np.argmin, raw=True)) <= 16; ha = vor(D.h.rolling(20).apply(np.argmax, raw=True)) <= 16
    return L20.where(la), H20.where(ha), L20.where(la), H20.where(ha)
@regT("T10", "Inside-Day-Ausbruch", "QS")
def _(D, P, O, vor): PP = D.shift(2).reindex(P.index); ins = (P.h < PP.h) & (P.l > PP.l); return P.h.where(ins), P.l.where(ins)
@regT("T11", "Camarilla H3/L3 Gegenhandel", "PIV", modus=1)
def _(D, P, O, vor): r = P.h - P.l; return P.c + 1.1 * r / 4, P.c - 1.1 * r / 4
@regT("T12", "Camarilla H4/L4 Ausbruch", "PIV")
def _(D, P, O, vor): r = P.h - P.l; return P.c + 1.1 * r / 2, P.c - 1.1 * r / 2
# =============================================================== Z: Uhrzeit (ganze Kursreihe)
def regZ(i, name, q):
    def deco(f): K.append((i, name, q, "Z", f)); return f
    return deco
@regZ("Z01", "Gold 'Hut-Form': long Asien-Stunden 23-07 UTC", "QP")
def _(V): u = pd.Series(V.utc_mi.values).shift(-1); return np.where((u >= 1380) | (u < 420), 1.0, 0.0)
@regZ("Z02", "Gold 'Hut-Form': short 07-23 UTC", "QP")
def _(V): u = pd.Series(V.utc_mi.values).shift(-1); return np.where((u >= 420) & (u < 1380), -1.0, 0.0)
@regZ("Z03", "Gold 60-Min-Neigung: 10:00 long / 14:00 short (NY)", "QP")
def _(V): m = pd.Series(V.mi.values).shift(-1); return np.where((m >= 600) & (m < 660), 1.0, np.where((m >= 840) & (m < 900), -1.0, 0.0))
@regZ("Z04", "Wochenend-Effekt: Sa+So long (nur BTC)", "QP")
def _(V):
    w = pd.Series(pd.to_datetime(V.t.values, unit="s").weekday).shift(-1); return np.where(w.isin([5, 6]), 1.0, 0.0)
# =============================================================== I: Intraday-Indikatoren (flat zum Sitzungsende)
def r_ema(B): return immer(B, ema(B.C, 9) - ema(B.C, 21), True)
def r_macd(B): m, s = macd(B.C); return immer(B, m - s, True)
def r_rsi(B): r = rsi(B.C, 14); return pos_aus(B, r < 30, r > 50, r > 70, r < 50, sitzungsflat=True)
def r_sto(B): k, d = stoch(B); return pos_aus(B, kreuz_auf(k, d) & (k < 20), k > 80, kreuz_ab(k, d) & (k > 80), k < 20, sitzungsflat=True)
def r_bbr(B): lo, m, hi = bb(B.C); return pos_aus(B, B.C < lo, B.C > m, B.C > hi, B.C < m, sitzungsflat=True)
def r_bba(B): lo, m, hi = bb(B.C); return pos_aus(B, B.C > hi, B.C < m, B.C < lo, B.C > m, sitzungsflat=True)
def r_kel(B): lo, m, hi = kelt(B); return pos_aus(B, B.C > hi, B.C < m, B.C < lo, B.C > m, sitzungsflat=True)
def r_sup(B): return immer(B, supertrend(B), True)
def r_sar(B): return immer(B, psar(B), True)
def r_ha(B): return immer(B, heikin(B), True)
def r_cci(B): x = cci(B); n0 = pd.Series(0.0, index=x.index); return pos_aus(B, kreuz_auf(x, n0 - 100), x > 0, kreuz_ab(x, n0 + 100), x < 0, sitzungsflat=True)
def r_wr(B): w = willr(B, 14); return pos_aus(B, w < -80, w > -50, w > -20, w < -50, sitzungsflat=True)
def r_don(B): return pos_aus(B, B.C > nach(hh(B.H, 20)), B.C < nach(ll(B.L, 10)), B.C < nach(ll(B.L, 20)), B.C > nach(hh(B.H, 10)), sitzungsflat=True)
def r_ins(B): ins = (B.H < nach(B.H)) & (B.L > nach(B.L)); return pos_aus(B, nach(ins) & (B.C > nach(B.H, 2)), None, nach(ins) & (B.C < nach(B.L, 2)), None, maxb=6, sitzungsflat=True)
def r_eng(B):
    bo = B.C - B.O; up = (nach(bo) < 0) & (bo > 0) & (B.O <= nach(B.C)) & (B.C >= nach(B.O)); dn = (nach(bo) > 0) & (bo < 0) & (B.O >= nach(B.C)) & (B.C <= nach(B.O))
    return pos_aus(B, up, None, dn, None, maxb=6, sitzungsflat=True)
def r_fra(B):
    fu = (nach(B.H, 2) > nach(B.H, 3)) & (nach(B.H, 2) > nach(B.H, 4)) & (nach(B.H, 2) > nach(B.H, 1)) & (nach(B.H, 2) > B.H)
    fd = (nach(B.L, 2) < nach(B.L, 3)) & (nach(B.L, 2) < nach(B.L, 4)) & (nach(B.L, 2) < nach(B.L, 1)) & (nach(B.L, 2) < B.L)
    U = nach(B.H, 2).where(fu).ffill(); Dn = nach(B.L, 2).where(fd).ffill()
    return immer(B, pd.Series(np.where(B.C > nach(U), 1.0, np.where(B.C < nach(Dn), -1.0, np.nan))).ffill(), True)
def r_hul(B): h = hull(B.C, 21); return immer(B, h - nach(h), True)
def r_kam(B): return immer(B, B.C - kama(B.C), True)
def r_fis(B):
    f = fisher(B); return pos_aus(B, (f > nach(f)) & (nach(f) < -1.5) & (nach(f) <= nach(f, 2)), f < nach(f), (f < nach(f)) & (nach(f) > 1.5) & (nach(f) >= nach(f, 2)), f > nach(f), sitzungsflat=True)
def r_lag(B): x = laguerre(B.C); return pos_aus(B, (x > 0.2) & (nach(x) <= 0.2), x > 0.8, (x < 0.8) & (nach(x) >= 0.8), x < 0.2, sitzungsflat=True)
def r_ttm(B):
    blo, bm, bhi = bb(B.C); klo, km, khi = kelt(B); sq = (bhi < khi) & (blo > klo); rel = nach(sq) & ~sq; mom = linslope(B.C - (hh(B.H, 20) + ll(B.L, 20) + 2 * sma(B.C, 20)) / 4, 20)
    return pos_aus(B, rel & (mom > 0), None, rel & (mom < 0), None, maxb=6, sitzungsflat=True)
def r_zw(B): x = z(B.C, 20); return pos_aus(B, x < -2, x > 0, x > 2, x < 0, sitzungsflat=True)
def r_aro(B): u, d = aroon(B); return immer(B, u - d, True)
def r_vor(B): p_, m_ = vortex(B); return immer(B, p_ - m_, True)
def r_adx(B): p_, m_, a = dmi(B); return immer(B, np.where(a > 25, np.sign(p_ - m_), 0), True)
def r_eld(B): e = ema(B.C, 13); m, s = macd(B.C); h_ = m - s; return immer(B, np.where((e > nach(e)) & (h_ > nach(h_)), 1, np.where((e < nach(e)) & (h_ < nach(h_)), -1, 0)), True)
def r_tri(B): t, s = trix(B.C); return immer(B, t - s, True)
def r_all(B):
    mp = (B.H + B.L) / 2; j, t, l_ = nach(smma(mp, 13), 8), nach(smma(mp, 8), 5), nach(smma(mp, 5), 3); return immer(B, np.where((l_ > t) & (t > j), 1, np.where((l_ < t) & (t < j), -1, 0)), True)
def r_ao(B): return immer(B, ao(B), True)
def r_ult(B): u = ultimate(B); return pos_aus(B, u < 30, u > 50, u > 70, u < 50, sitzungsflat=True)
def r_mfi(B): x = mfi(B); return pos_aus(B, x < 20, x > 50, x > 80, x < 50, sitzungsflat=True)
def r_cmf(B): x = cmf(B); return immer(B, pd.Series(np.where(x > 0.05, 1.0, np.where(x < -0.05, -1.0, np.nan))).ffill(), True)
def r_obv(B): o = obv(B); return immer(B, o - sma(o, 20), True)
def r_for(B): return immer(B, force(B), True)
def r_cha(B): a = atr(B, 22); ls = hh(B.H, 22) - 3 * a; ss = ll(B.L, 22) + 3 * a; return immer(B, pd.Series(np.where(B.C > nach(ss), 1.0, np.where(B.C < nach(ls), -1.0, np.nan))).ffill(), True)
def r_lin(B): return immer(B, linslope(B.C, 20), True)
NAMEN = {r_ema: "EMA 9/21 Kreuz", r_macd: "MACD-Kreuz", r_rsi: "RSI14 30/70 Rueckkehr", r_sto: "Stochastik 20/80 Rueckkehr", r_bbr: "Bollinger-Rueckkehr", r_bba: "Bollinger-Ausbruch",
         r_kel: "Keltner-Ausbruch", r_sup: "Supertrend(10,3)", r_sar: "Parabolic SAR", r_ha: "Heikin-Ashi-Farbe", r_cci: "CCI +-100 Rueckkehr", r_wr: "Williams %R(14) Rueckkehr",
         r_don: "Donchian-20-Ausbruch", r_ins: "Inside-Bar-Ausbruch", r_eng: "Engulfing folgen", r_fra: "Fraktal-Ausbruch (B. Williams)", r_hul: "Hull-MA(21) Steigung", r_kam: "KAMA-Kreuz",
         r_fis: "Fisher-Dreh", r_lag: "Laguerre-RSI 0,2/0,8", r_ttm: "TTM-Squeeze-Ausloesung", r_zw: "Z-Wert +-2 Rueckkehr", r_aro: "Aroon-Kreuz", r_vor: "Vortex-Kreuz", r_adx: "ADX > 25 DI-Richtung",
         r_eld: "Elder-Impuls", r_tri: "TRIX-Kreuz", r_all: "Alligator", r_ao: "Awesome Oszillator", r_ult: "Ultimate Oszillator Rueckkehr", r_mfi: "MFI 20/80 Rueckkehr", r_cmf: "Chaikin Money Flow",
         r_obv: "OBV gegen SMA20", r_for: "Force Index", r_cha: "Chandelier-Trend", r_lin: "Regressions-Steigung"}
I5 = [r_ema, r_macd, r_rsi, r_sto, r_bbr, r_bba, r_kel, r_sup, r_sar, r_ha, r_cci, r_wr, r_don, r_ins, r_eng, r_fra, r_hul, r_kam, r_fis, r_lag, r_ttm, r_zw]
I15 = [r_ema, r_macd, r_rsi, r_sto, r_bbr, r_kel, r_sup, r_sar, r_aro, r_vor, r_adx, r_eld, r_tri, r_all, r_ao, r_ult, r_mfi, r_cmf, r_obv, r_for, r_cha, r_lin]
I60 = [r_ema, r_macd, r_rsi, r_sto, r_bbr, r_don, r_sup, r_sar, r_ha, r_cci, r_aro, r_kam, r_hul, r_fis, r_lag, r_ttm, r_eld, r_vor, r_tri, r_zw, r_ult, r_mfi]
n_ = 0
for art, liste in (("I5", I5), ("I15", I15), ("I60", I60)):
    for f in liste:
        n_ += 1; K.append((f"I{n_:02d}", f"{NAMEN[f]} ({art[1:]} Min)", "TV", art, f))
assert len(K) == 200, len(K)
