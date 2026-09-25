# Ausstiegs-Varianten fuer Runde 92d: Trailing Stop mit offenem TP und Volumenprofil-Level-Leiter.
import numpy as np, pandas as pd, markt, neu87
DATA = {}
def sim_trail(m_, i0, dr, fill, sd, k, akt, abst, grenze_t):
    """Vor Aktivierung: Original (Stop, TP k). Aktivierung, sobald Kerzen-Extrem akt x sd Gewinn erreicht (akt=0: sofort):
    TP entfaellt, Stop = bestes Extrem - abst x sd (nur nachziehen, gilt ab naechster Kerze)."""
    tick, pv = markt.SPEC[m_]; t, o, h, l, c, nm = DATA[m_]
    stop = fill - dr * sd; ziel = fill + dr * k * sd if k > 0 else None; aktiv = akt == 0; best = fill; m = i0
    while m < len(t):
        if t[m] >= grenze_t or (nm[m] >= 970 and nm[m] < 1080 and m > i0): return o[m] - dr * tick, t[m]
        if (dr == 1 and l[m] <= stop) or (dr == -1 and h[m] >= stop): return (min(o[m], stop) - tick) if dr == 1 else (max(o[m], stop) + tick), t[m]
        if not aktiv and ziel is not None and akt * sd > abs(ziel - fill) and ((dr == 1 and h[m] >= ziel + tick) or (dr == -1 and l[m] <= ziel - tick)):
            return ziel, t[m]
        ex = h[m] if dr == 1 else l[m]; best = max(best, ex) if dr == 1 else min(best, ex)
        if not aktiv and (best - fill) * dr >= akt * sd: aktiv = True
        if not aktiv and ziel is not None and ((dr == 1 and h[m] >= ziel + tick) or (dr == -1 and l[m] <= ziel - tick)): return ziel, t[m]
        if aktiv:
            ns = best - dr * abst * sd; stop = max(stop, ns) if dr == 1 else min(stop, ns)
        m += 1
    return c[-1], t[-1]
def sim_leiter(m_, i0, dr, fill, sd, ziele, modus, grenze_t):
    """ziele: Abstaende der Profil-Level in Handelsrichtung (aufsteigend, >= 1R). 'fest': TP = erstes Level.
    'leiter': bei Level-Treffer Stop auf max(+1R, Level - 0,25R), TP -> naechstes Level; nach letztem Level Trailing 1R.
    'leiter_level': Stop genau auf das erreichte Level (mind. +1R)."""
    tick, pv = markt.SPEC[m_]; t, o, h, l, c, nm = DATA[m_]
    stop = fill - dr * sd; q = 0; ziel = fill + dr * ziele[0]; best = fill; trail = False; m = i0
    while m < len(t):
        if t[m] >= grenze_t or (nm[m] >= 970 and nm[m] < 1080 and m > i0): return o[m] - dr * tick, t[m]
        if (dr == 1 and l[m] <= stop) or (dr == -1 and h[m] >= stop): return (min(o[m], stop) - tick) if dr == 1 else (max(o[m], stop) + tick), t[m]
        ex = h[m] if dr == 1 else l[m]; best = max(best, ex) if dr == 1 else min(best, ex)
        if not trail and ((dr == 1 and h[m] >= ziel + tick) or (dr == -1 and l[m] <= ziel - tick)):
            if modus == "fest": return ziel, t[m]
            puf = 0.25 * sd if modus == "leiter" else 0.0
            ns = fill + dr * max((ziel - fill) * dr - puf, sd); stop = max(stop, ns) if dr == 1 else min(stop, ns); q += 1
            if q < len(ziele): ziel = fill + dr * ziele[q]
            else: trail = True
        if trail:
            ns = best - dr * sd; stop = max(stop, ns) if dr == 1 else min(stop, ns)
        m += 1
    return c[-1], t[-1]
VPBIN = {"MGC": 1.0, "MNQ": 5.0, "ES": 2.5, "MCL": 0.05}; LEVEL = {}
def lade_level():
    for m_ in VPBIN:
        d_ = markt.lade(m_).reset_index(drop=True); P = neu87.profil(d_, VPBIN[m_]); tg = d_[d_.nymin < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")).shift()
        LEVEL[m_] = (d_.t.to_numpy(np.int64), d_.tag.to_numpy(), pd.concat([P, tg], axis=1))
def ziele_fuer(m_, t_ein, dr, fill, sd):
    tt, tags, Lt = LEVEL[m_]; i = np.searchsorted(tt, t_ein); tg_ = tags[min(i, len(tags) - 1)]
    if tg_ not in Lt.index: return None
    lv = Lt.loc[tg_, ["vah", "poc", "val", "H", "L"]].to_numpy(dtype=float); dist = (lv - fill) * dr
    dist = np.sort(dist[np.isfinite(dist) & (dist >= sd)]); return dist if len(dist) else None
