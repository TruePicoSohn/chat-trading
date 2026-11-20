"""
BTC-Bot — reine Signal-Logik (ohne MT5), identisch zum Backtest r556 (Binance-1s-Daten 2019-01..2026-10).

Drei Bausteine, jeder als Anteil des Kontos (1.0 = Positionswert gleich Kontostand):
  T  Tages-Trend NUR LONG: Mittel aus 8 Regeln (Kurs > SMA20/50/100, Donchian 10/5, 20/10, 20/20, 55/20, Ichimoku über Wolke + Tenkan>Kijun),
     mal Volatilitäts-Ziel  w = min(2, 0.5 / Jahresvola(30 Tage)).  Entscheid nach jedem UTC-Tagesschluss, gilt für den nächsten Tag.
  W  CME-Wochenende mitgehen: Richtung = Kurs So 18:00 New York minus Kurs Fr 17:00 New York; Einstieg So 18:00 NY,
     Stop = Freitagskurs, Ziel = 2R, spätestens nach 5 Tagen schließen.
  U  Long jeden Tag 21:00-23:00 UTC (Quantpedia-Saisonalität, Außertest 2023-26 bestanden).
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

NY = ZoneInfo("America/New_York")


def tageskerzen_utc(h1: pd.DataFrame, jetzt_utc: datetime | None = None) -> pd.DataFrame:
    """H1-Kerzen (Index = UTC-Zeit, Spalten open/high/low/close) -> abgeschlossene UTC-Tageskerzen (der laufende Tag wird verworfen)."""
    d = h1.resample("1D", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    heute = pd.Timestamp(jetzt_utc or datetime.now(timezone.utc)).tz_convert("UTC").floor("D")   # UTC, nicht die Ortszeit des PCs
    if h1.index.tz is None:
        heute = heute.tz_localize(None)
    return d[d.index < heute]   # nur fertige Tage


def trend_reihe(d1: pd.DataFrame) -> pd.Series:
    """Ziel-Anteil T je Tag (berechnet mit dem Schluss dieses Tages, gilt für den FOLGETAG)."""
    c, h, l = d1["close"], d1["high"], d1["low"]
    sig = [(c > c.rolling(n).mean()).astype(float) for n in (20, 50, 100)]
    cv = c.to_numpy()
    for ne, na in [(10, 5), (20, 10), (20, 20), (55, 20)]:
        hi, lo = c.rolling(ne).max().to_numpy(), c.rolling(na).min().to_numpy()
        p = np.zeros(len(c))
        for i in range(1, len(c)):
            p[i] = 1.0 if cv[i] >= hi[i] else (0.0 if cv[i] <= lo[i] else p[i - 1])
        sig.append(pd.Series(p, index=c.index))
    ten = (h.rolling(9).max() + l.rolling(9).min()) / 2
    kij = (h.rolling(26).max() + l.rolling(26).min()) / 2
    sa = ((ten + kij) / 2).shift(26)
    sb = ((h.rolling(52).max() + l.rolling(52).min()) / 2).shift(26)
    sig.append(((c > np.maximum(sa, sb)) & (ten > kij)).astype(float))
    ens = pd.concat(sig, axis=1).mean(axis=1)
    rv = c.pct_change().rolling(30).std() * np.sqrt(365)
    w = (0.5 / rv).clip(upper=2.0)
    return (ens * w).fillna(0.0)


def trend_ziel(d1: pd.DataFrame) -> float:
    """Ziel-Anteil T für HEUTE (aus dem letzten abgeschlossenen Tag). Braucht >= 130 Tage Historie."""
    if len(d1) < 130:
        return 0.0
    return float(trend_reihe(d1).iloc[-1])


def u_aktiv(jetzt_utc: datetime) -> bool:
    return 21 <= jetzt_utc.hour < 23


def wochenend_zeiten(jetzt_utc: datetime) -> tuple[datetime, datetime]:
    """(Freitag 17:00 NY, Sonntag 18:00 NY) des aktuellen/letzten Wochenendes, als UTC."""
    ny = jetzt_utc.astimezone(NY)
    tage_seit_so = (ny.weekday() - 6) % 7
    so = (ny - timedelta(days=tage_seit_so)).replace(hour=18, minute=0, second=0, microsecond=0)
    if so > ny:
        so -= timedelta(days=7)
    fr = (so - timedelta(days=2)).replace(hour=17)
    return fr.astimezone(timezone.utc), so.astimezone(timezone.utc)


def wochenend_signal(kurs_fr: float, kurs_so: float, ziel_r: float = 2.0) -> dict | None:
    """Richtung/Stop/Ziel für den Sonntags-Einstieg. None, wenn keine Bewegung."""
    s = np.sign(kurs_so - kurs_fr)
    if s == 0:
        return None
    r = abs(kurs_so - kurs_fr)
    return {"richtung": int(s), "stop": kurs_fr, "ziel": kurs_so + s * ziel_r * r, "R": r}
