"""
Gold-Kern (Forschung Nacht 19./20.11.2026, Runden r481-r497) als Strategie-Modul fuer das MT5-Geruest von David-V2 (bot.py unveraendert).
NUR FUER DEMO-VORWAERTSTEST: im Tick-Jahr parametergemittelt PF ~1,2, im ehrlichen Walk-Forward nur PF ~1,06 -> Vorteil unsicher.

Drei marktbasierte Familien auf M15-Kerzen XAUUSD (Uhrzeiten New York; MT5-Serverzeit = NY + 7 h, SERVER_MINUS_NY_H anpassen falls anders):
  1) MSS Asien + Trend: Market Structure Shift (LuxAlgo-Logik: Pivot 5/1, Schlusskurs bricht letztes Swing-Hoch/-Tief) zwischen 20:00 und 24:00 NY,
     nur in Richtung EMA200; Stop = letztes Swing-Tief/-Hoch, mindestens 0,5 ATR(10), hoechstens 6 ATR.
  2) Asien-Range-Ausbruch in NY + Trend + ADX>20: Schluss ueber/unter Hoch/Tief von 20:00-24:00 NY (laufender Handelstag ab 18:00) zwischen 07:00 und 11:30 NY;
     Stop 1,5 ATR(14).
  3) Vortageshoch/-tief-Ausbruch London-Eroeffnung + ADX>20: Schluss ueber Vortageshoch / unter Vortagestief zwischen 02:00 und 05:00 NY; Stop 1,5 ATR(14).
Schnittstelle wie David-V2: check_signal(df) -> None | {"dir": "long"|"short", "rsi": float, "stop_dist": float}; market_status(df); rsi_overbought().
"""
from __future__ import annotations
import numpy as np
import pandas as pd

SERVER_MINUS_NY_H = 7          # MT5-Serverzeit (z. B. Vantage GMT+2/+3) minus New York
MIN_BARS = 260

def _zickzack_mss(h, l, c, links=5):
    n = len(c); mss = np.zeros(n, int); sh = np.full(n, np.nan); sl = np.full(n, np.nan)
    zd = [0] * 50; zy = [np.nan] * 50; richtung = 0
    for i in range(links + 2, n):
        j = i - 1
        ph = all(h[k] < h[j] for k in range(j - links, j + 2) if k != j)
        pl = all(l[k] > l[j] for k in range(j - links, j + 2) if k != j)
        if ph:
            if zd[0] < 1: zd.insert(0, 1); zy.insert(0, h[j]); zd.pop(); zy.pop()
            elif h[j] > zy[0]: zy[0] = h[j]
        if pl:
            if zd[0] > -1: zd.insert(0, -1); zy.insert(0, l[j]); zd.pop(); zy.pop()
            elif l[j] < zy[0]: zy[0] = l[j]
        iH = 2 if zd[2] == 1 else 1; iL = 2 if zd[2] == -1 else 1
        if zd[iH] == 1: sh[i] = zy[iH]
        if zd[iL] == -1: sl[i] = zy[iL]
        if zd[iH] == 1 and c[i] > zy[iH] and richtung < 1: richtung = 1; mss[i] = 1
        elif zd[iL] == -1 and c[i] < zy[iL] and richtung > -1: richtung = -1; mss[i] = -1
    return mss, sh, sl

def _rahmen(df):
    o, h, l, c = (df[x].to_numpy(float) for x in ("open", "high", "low", "close")); S = pd.Series
    tr = np.maximum(h, np.roll(c, 1)) - np.minimum(l, np.roll(c, 1)); tr[0] = h[0] - l[0]
    atr10 = S(tr).rolling(10).mean().to_numpy(); atr14 = S(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    ema200 = S(c).ewm(span=200, adjust=False).mean().to_numpy()
    up_m = S(h).diff(); dn_m = -S(l).diff(); pdm = np.where((up_m > dn_m) & (up_m > 0), up_m, 0.0); mdm = np.where((dn_m > up_m) & (dn_m > 0), dn_m, 0.0)
    trs = S(tr).ewm(alpha=1 / 14, adjust=False).mean() + 1e-12
    pdi = 100 * S(pdm).ewm(alpha=1 / 14, adjust=False).mean() / trs; mdi = 100 * S(mdm).ewm(alpha=1 / 14, adjust=False).mean() / trs
    adx = (100 * (pdi - mdi).abs() / (pdi + mdi + 1e-12)).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    ny = (pd.DatetimeIndex(df.index).tz_localize(None) - pd.Timedelta(hours=SERVER_MINUS_NY_H))
    mi = (ny.hour * 60 + ny.minute).to_numpy(); tag = (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").to_numpy()
    return o, h, l, c, atr10, atr14, ema200, adx, mi, tag

def check_signal(df: pd.DataFrame) -> dict | None:
    if df is None or len(df) < MIN_BARS: return None
    o, h, l, c, atr10, atr14, ema200, adx, mi, tag = _rahmen(df); i = len(c) - 1
    if not (np.isfinite(atr10[i]) and np.isfinite(atr14[i])): return None
    up = c[i] > ema200[i]
    # 1) MSS Asien + Trend
    if mi[i] >= 1200:
        mss, sh, sl = _zickzack_mss(h, l, c, 5)
        d = mss[i]
        if d != 0 and ((d == 1) == up):
            swing = sl[i] if d == 1 else sh[i]
            if np.isfinite(swing):
                stop = min(swing, c[i] - 0.5 * atr10[i]) if d == 1 else max(swing, c[i] + 0.5 * atr10[i])
                dist = abs(c[i] - stop)
                if 0 < dist <= 6 * atr10[i]: return {"dir": "long" if d == 1 else "short", "rsi": float(adx[i]), "stop_dist": float(dist), "familie": "MSS Asien"}
    if adx[i] <= 20: return None
    heute = tag == tag[i]
    # 2) Asien-Range (20:00-24:00 NY des laufenden Handelstages) Ausbruch zwischen 07:00 und 11:30 NY, mit Trend
    if 420 <= mi[i] < 690:
        m = heute & (mi >= 1200)
        if m[:i].any():
            ah, al = h[:i][m[:i]].max(), l[:i][m[:i]].min()
            if c[i] > ah >= c[i - 1] and up: return {"dir": "long", "rsi": float(adx[i]), "stop_dist": float(1.5 * atr14[i]), "familie": "AsienRange NY"}
            if c[i] < al <= c[i - 1] and not up: return {"dir": "short", "rsi": float(adx[i]), "stop_dist": float(1.5 * atr14[i]), "familie": "AsienRange NY"}
    # 3) Vortageshoch/-tief Ausbruch 02:00-05:00 NY
    if 120 <= mi[i] < 300:
        vor = sorted(set(tag[tag < tag[i]]))
        if vor:
            vm = tag == vor[-1]; vh, vl = h[vm].max(), l[vm].min()
            if c[i] > vh >= c[i - 1]: return {"dir": "long", "rsi": float(adx[i]), "stop_dist": float(1.5 * atr14[i]), "familie": "Vortag London"}
            if c[i] < vl <= c[i - 1]: return {"dir": "short", "rsi": float(adx[i]), "stop_dist": float(1.5 * atr14[i]), "familie": "Vortag London"}
    return None

def market_status(df: pd.DataFrame) -> dict | None:
    if df is None or len(df) < MIN_BARS: return None
    o, h, l, c, atr10, atr14, ema200, adx, mi, tag = _rahmen(df); i = len(c) - 1
    trend = "up" if c[i] > ema200[i] else "down"
    return {"trend": trend, "ready": False, "rsi": float(adx[i]), "to_signal": 0.0, "richtung": "long" if trend == "up" else "short"}

def rsi_overbought() -> float:
    return 65.0
