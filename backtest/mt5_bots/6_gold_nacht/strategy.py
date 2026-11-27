"""
GOLD-NACHT-FORTSETZUNG (GNF) - reine Regel-Logik (ohne MT5), damit sie testbar ist.

Zeiten in New York; MT5-Kerzenzeiten sind Serverzeit -> NY = Server - SERVER_MINUS_NY_H.
Handelstag: Sitzung ab 18:00 NY gehoert zum Folgetag (wie an der COMEX).
  ATR20  = Wilder-ATR(20) der Handelstage 18:00-16:55 NY (Hoch/Tief/Schluss), nur fertige Tage VOR heute;
           ein Tag zaehlt, wenn es eine Kerze ab 16:55 gibt (verkuerzte Sitzungen zaehlen nicht).
  Nacht  = Schluss der M1-Kerze 08:19 minus Eroeffnung der ersten M1-Kerze ab 20:00 (Vorabend).
  Signal = |Nacht| > SCHWELLE_ATR x ATR20 an einem Werktag, kein Feiertag, mind. MIN_TAGE fertige Tage.
"""
from __future__ import annotations
import numpy as np
import pandas as pd


def hhmm(s: str) -> int:
    h, m = s.split(":"); return int(h) * 60 + int(m)


def ts_min(m):
    """Minuten seit Sitzungsbeginn 18:00 NY (0..1439)."""
    return (np.asarray(m) - 1080) % 1440


def ny_zeiten(server_sekunden, server_minus_ny_h: int) -> pd.DatetimeIndex:
    return pd.to_datetime(np.asarray(server_sekunden, dtype="int64") - server_minus_ny_h * 3600, unit="s")


def handelstag(ny: pd.Timestamp) -> pd.Timestamp:
    return (ny + pd.Timedelta(hours=6)).normalize()


def tages_atr(m5: pd.DataFrame, heute: pd.Timestamp, cfg) -> tuple[float, int]:
    """m5: Spalten time (Server-Sekunden), high, low, close - nur fertige Kerzen. Rueckgabe (ATR, Anzahl fertiger Tage vor heute)."""
    ny = ny_zeiten(m5["time"].to_numpy(), cfg.SERVER_MINUS_NY_H)
    tag = (ny + pd.Timedelta(hours=6)).normalize(); ts = ts_min(ny.hour * 60 + ny.minute)
    ende = ts_min(hhmm(cfg.TAG_ENDE))
    d = pd.DataFrame({"tag": tag, "vor": ts < ende, "h": m5["high"].to_numpy(float), "l": m5["low"].to_numpy(float), "c": m5["close"].to_numpy(float)})
    d = d[d.tag < heute]
    komplett = d.groupby("tag").vor.apply(lambda v: v.any() and (~v).any())
    v = d[d.vor & d.tag.isin(komplett[komplett].index)]
    if v.empty:
        return 0.0, 0
    g = v.groupby("tag").agg(H=("h", "max"), L=("l", "min"), C=("c", "last"))
    atr = 0.0; vc = None
    for n, (H, L, C) in enumerate(g[["H", "L", "C"]].itertuples(index=False)):
        tr = (H - L) if vc is None else max(H - L, abs(H - vc), abs(L - vc))
        atr = tr if n == 0 else atr + (tr - atr) / cfg.ATR_TAGE
        vc = C
    return float(atr), len(g)


def nacht_bewegung(m1: pd.DataFrame, heute: pd.Timestamp, cfg) -> tuple[float, float] | None:
    """m1: Spalten time, open, close - nur fertige Kerzen. Rueckgabe (Eroeffnung 20:00, Schluss 08:19) oder None."""
    ny = ny_zeiten(m1["time"].to_numpy(), cfg.SERVER_MINUS_NY_H)
    tag = (ny + pd.Timedelta(hours=6)).normalize(); m = ny.hour * 60 + ny.minute; ts = ts_min(m)
    heute_m = np.asarray(tag == heute)
    nacht = np.flatnonzero(heute_m & (ts >= ts_min(hhmm(cfg.NACHT_BEGINN))) & (ts < ts_min(hhmm(cfg.EINSTIEG))))
    sig = np.flatnonzero(heute_m & (np.asarray(m) == hhmm(cfg.EINSTIEG) - 1))
    if not len(nacht) or not len(sig):
        return None
    return float(m1["open"].to_numpy(float)[nacht[0]]), float(m1["close"].to_numpy(float)[sig[0]])


def signal(m1: pd.DataFrame, m5: pd.DataFrame, heute: pd.Timestamp, cfg) -> dict:
    """Entscheidung fuer den Handelstag 'heute'. Rueckgabe dict mit 'richtung' (+1/-1/0) und 'grund'."""
    if heute.weekday() >= 5:
        return {"richtung": 0, "grund": "Wochenende"}
    if heute.strftime("%Y-%m-%d") in cfg.FEIERTAGE:
        return {"richtung": 0, "grund": "Feiertag"}
    atr, n = tages_atr(m5, heute, cfg)
    if n < cfg.MIN_TAGE or atr <= 0:
        return {"richtung": 0, "grund": f"zu wenig Verlauf ({n} fertige Tage, noetig {cfg.MIN_TAGE})"}
    nb = nacht_bewegung(m1, heute, cfg)
    if nb is None:
        return {"richtung": 0, "grund": "Kerze 20:00 oder 08:19 fehlt"}
    r = nb[1] - nb[0]; schwelle = cfg.SCHWELLE_ATR * atr
    out = {"atr": atr, "tage": n, "nacht": r, "schwelle": schwelle, "stop_abst": cfg.STOP_ATR * atr}
    if abs(r) <= schwelle:
        return {**out, "richtung": 0, "grund": f"Nacht {r:+.2f} nicht groesser als {schwelle:.2f}"}
    return {**out, "richtung": 1 if r > 0 else -1, "grund": f"Nacht {r:+.2f} > {schwelle:.2f} (ATR {atr:.2f})"}
