"""Strategien aus dem Video: Fibonacci, Kerzenmuster an Key Levels, Kopf-Schulter,
Ausbruch aus Seitwaerts-Phase, jeweils optional mit Top-down-Trendfilter."""
import numpy as np, pandas as pd
import lib, strat

COLS = ["t", "dir", "typ", "px", "stop", "ziel", "bis"]

def pivots(k, n=3):
    """Bestaetigte Hochs/Tiefs (n Kerzen links und rechts). Bestaetigt erst n Kerzen spaeter."""
    h, l = k["h"].to_numpy(), k["l"].to_numpy()
    ph = np.zeros(len(k), bool); pl = np.zeros(len(k), bool)
    for i in range(n, len(k) - n):
        w = slice(i - n, i + n + 1)
        if h[i] == h[w].max(): ph[i] = True
        if l[i] == l[w].min(): pl[i] = True
    return ph, pl

def trend_htf(mn, n_min, ema=50):
    """Top-down: Schluss ueber EMA auf hoeherer Zeitebene = +1, darunter = -1. Wert gilt ab Kerzenschluss."""
    k = lib.kerzen(mn, n_min)
    e = k["c"].ewm(span=ema, adjust=False).mean()
    return k["tc"].to_numpy(), np.where(k["c"] > e, 1, -1)

def trend_bei(tr_t, tr_v, t):
    i = np.searchsorted(tr_t, t, side="right") - 1
    return np.where(i >= 0, tr_v[np.clip(i, 0, None)], 0)

# ------------------------------------------------------------------ Fibonacci
def fibonacci(k, atr_k, tiefe, stopniveau, zielmodus, fenster, min_atr=2.0, n=3, gueltig=24, puf=0.3):
    """Impuls = bestaetigtes Tief -> bestaetigtes Hoch (Long). Limit bei `tiefe` (0.5/0.618),
    Stop unter `stopniveau` (0.786 oder 1.0), Ziel 0 % (altes Hoch), -27 % oder R-Vielfaches."""
    ph, pl = pivots(k, n)
    h, l, tc, nym, tag = (k[x].to_numpy() for x in ("h", "l", "tc", "nymin", "tag"))
    a = atr_k.to_numpy(); rows = []
    letzt_l = letzt_h = None
    for i in range(n, len(k)):
        j = i - n                                     # Pivot bei j ist jetzt bestaetigt
        if pl[j]: letzt_l = j
        if ph[j]: letzt_h = j
        for d in (1, -1):
            if d == 1 and ph[j] and letzt_l is not None and letzt_l < j:
                lo, hi = l[letzt_l], h[j]
            elif d == -1 and pl[j] and letzt_h is not None and letzt_h < j:
                lo, hi = l[j], h[letzt_h]
            else: continue
            rng_ = hi - lo
            if np.isnan(a[i]) or rng_ < min_atr * a[i] or tag[letzt_l if d == 1 else letzt_h] != tag[i]: continue
            if not strat.im_fenster(np.array([nym[i]]), fenster)[0]: continue
            ein = hi - tiefe * rng_ if d == 1 else lo + tiefe * rng_
            sp = (hi - stopniveau * rng_ - puf) if d == 1 else (lo + stopniveau * rng_ + puf)
            stopP = abs(ein - sp)
            if zielmodus == "0": zielP = abs((hi if d == 1 else lo) - ein)
            elif zielmodus == "-27": zielP = abs((hi + 0.27 * rng_ if d == 1 else lo - 0.27 * rng_) - ein)
            else: zielP = float(zielmodus) * stopP
            rows.append((tc[i], d, 1, ein, stopP, zielP, tc[min(i + gueltig, len(k) - 1)]))
    return pd.DataFrame(rows, columns=COLS)

# ------------------------------------------------------------------ Kerzenmuster an Key Levels
def kerzenmuster(k, LV, muster, tol, zielmodus, fenster, puffer=0.3):
    """Engulfing / Hammer (Shooting Star) / Morning (Evening) Star, nur wenn das Muster
    ein Key Level beruehrt (+- tol). Einstieg zum Schluss, Stop hinter dem Muster."""
    o, h, l, c = (k[x].to_numpy() for x in "ohlc")
    tc, nym, tag = k["tc"].to_numpy(), k["nymin"].to_numpy(), k["tag"].to_numpy()
    rows = []
    for i in range(2, len(k)):
        if tag[i] != tag[i - 2]: continue
        lv = LV.get(tag[i])
        if lv is None: continue
        body = abs(c[i] - o[i]); spanne = h[i] - l[i]
        if spanne <= 0: continue
        sig = 0
        if muster == "engulfing":
            if c[i] > o[i] and c[i - 1] < o[i - 1] and c[i] >= o[i - 1] and o[i] <= c[i - 1]: sig = 1
            if c[i] < o[i] and c[i - 1] > o[i - 1] and c[i] <= o[i - 1] and o[i] >= c[i - 1]: sig = -1
            ext_l, ext_h = min(l[i], l[i - 1]), max(h[i], h[i - 1])
        elif muster == "hammer":
            unten = min(o[i], c[i]) - l[i]; oben = h[i] - max(o[i], c[i])
            if unten >= 2 * body and oben <= 0.3 * spanne: sig = 1
            if oben >= 2 * body and unten <= 0.3 * spanne: sig = -1
            ext_l, ext_h = l[i], h[i]
        else:  # star
            klein = abs(c[i - 1] - o[i - 1]) <= 0.3 * (h[i - 1] - l[i - 1] + 1e-9)
            mitte2 = (o[i - 2] + c[i - 2]) / 2
            if klein and c[i - 2] < o[i - 2] and c[i] > o[i] and c[i] > mitte2: sig = 1
            if klein and c[i - 2] > o[i - 2] and c[i] < o[i] and c[i] < mitte2: sig = -1
            ext_l, ext_h = l[i - 2:i + 1].min(), h[i - 2:i + 1].max()
        if sig == 0: continue
        if not strat.im_fenster(np.array([nym[i]]), fenster)[0]: continue
        if sig == 1 and not ((lv >= ext_l - tol) & (lv <= c[i])).any(): continue
        if sig == -1 and not ((lv <= ext_h + tol) & (lv >= c[i])).any(): continue
        stopP = (c[i] - ext_l + puffer) if sig == 1 else (ext_h - c[i] + puffer)
        if stopP < 0.5 or stopP > 40: continue
        rows.append((tc[i], sig, 0, 0.0, stopP, strat.ziel_aus_modus(zielmodus, lv, c[i], sig, stopP), 0))
    return pd.DataFrame(rows, columns=COLS)

# ------------------------------------------------------------------ Kopf-Schulter
def kopf_schulter(k, atr_k, einstieg, zielmodus, fenster, n=3, gueltig=24, puf=0.3, min_stop=0.5, max_stop=40):
    """Bestaetigte Pivots: Schulter-Kopf-Schulter mit Nackenlinie (tiefere der beiden Zwischentiefs).
    Signal bei Schluss unter der Nackenlinie. Einstieg zum Schluss oder per Limit am Retest der Nackenlinie.
    Stop ueber der rechten Schulter. Inverse Formation spiegelbildlich."""
    ph, pl = pivots(k, n)
    h, l, c, tc, nym, tag = (k[x].to_numpy() for x in ("h", "l", "c", "tc", "nymin", "tag"))
    a = atr_k.to_numpy()
    rows = []; ph_list = []; pl_list = []; aktiv = []
    for i in range(n, len(k)):
        j = i - n
        if ph[j]: ph_list.append(j)
        if pl[j]: pl_list.append(j)
        # neue Formationen suchen
        for d in (-1, 1):
            H, Lx = (ph_list, pl_list) if d == -1 else (pl_list, ph_list)
            if len(H) < 3 or len(Lx) < 2: continue
            s1, kopf, s2 = H[-3], H[-2], H[-1]
            if s2 != j: continue
            ztief = [x for x in Lx if s1 < x < s2]
            if len(ztief) < 2: continue
            px = h if d == -1 else l
            gx = l if d == -1 else h
            if np.isnan(a[i]): continue
            groesser = (px[kopf] > max(px[s1], px[s2])) if d == -1 else (px[kopf] < min(px[s1], px[s2]))
            if not groesser or abs(px[s1] - px[s2]) > 1.0 * a[i]: continue
            neck = min(gx[x] for x in ztief) if d == -1 else max(gx[x] for x in ztief)
            aktiv.append([d, neck, px[s2], px[kopf], i])
        neu = []
        for f in aktiv:
            d, neck, schulter, kopfpx, i0 = f
            if i - i0 > 30 or tag[i] != tag[i0]: continue
            if (d == -1 and c[i] > schulter) or (d == 1 and c[i] < schulter): continue   # ungueltig
            if (d == -1 and c[i] < neck) or (d == 1 and c[i] > neck):
                if strat.im_fenster(np.array([nym[i]]), fenster)[0]:
                    sp = schulter + puf if d == -1 else schulter - puf
                    if einstieg == "schluss":
                        ein = c[i]; typ = 0; bis = 0
                    else:
                        ein = neck; typ = 1; bis = tc[min(i + gueltig, len(k) - 1)]
                    stopP = abs(sp - ein)
                    if min_stop <= stopP <= max_stop:
                        zielP = abs(kopfpx - neck) if zielmodus == "mess" else float(zielmodus) * stopP
                        rows.append((tc[i], d, typ, ein, stopP, zielP, bis))
                continue
            neu.append(f)
        aktiv = neu
    return pd.DataFrame(rows, columns=COLS)

# ------------------------------------------------------------------ Ausbruch aus Seitwaerts-Phase
def ausbruch(k, atr_k, laenge, max_breite, einstieg, zielmodus, fenster, gueltig=12, puf=0.3, min_stop=0.5, max_stop=40):
    """Box aus den KOERPERN der letzten `laenge` Kerzen, Breite <= max_breite * ATR.
    Signal: Schluss ausserhalb der Box. Einstieg zum Schluss oder Retest der Boxkante (Limit).
    Stop auf der anderen Boxseite (unter/ueber der Box)."""
    o, h, l, c = (k[x].to_numpy() for x in "ohlc")
    tc, nym, tag = k["tc"].to_numpy(), k["nymin"].to_numpy(), k["tag"].to_numpy()
    ko = np.maximum(o, c); ku = np.minimum(o, c); a = atr_k.to_numpy()
    rows = []; letzte = -999
    for i in range(laenge, len(k)):
        if tag[i] != tag[i - laenge] or np.isnan(a[i]) or i - letzte < laenge: continue
        oben = ko[i - laenge:i].max(); unten = ku[i - laenge:i].min()
        if oben - unten > max_breite * a[i]: continue
        d = 1 if c[i] > oben else -1 if c[i] < unten else 0
        if d == 0 or not strat.im_fenster(np.array([nym[i]]), fenster)[0]: continue
        letzte = i
        sp = unten - puf if d == 1 else oben + puf
        if einstieg == "schluss": ein, typ, bis = c[i], 0, 0
        else: ein, typ, bis = (oben if d == 1 else unten), 1, tc[min(i + gueltig, len(k) - 1)]
        stopP = abs(ein - sp)
        if min_stop <= stopP <= max_stop:
            rows.append((tc[i], d, typ, ein, stopP, float(zielmodus) * stopP, bis))
    return pd.DataFrame(rows, columns=COLS)

def mit_trend(a, tr_t, tr_v):
    """Nur Auftraege in Richtung des hoeheren Trends behalten."""
    if a.empty: return a
    return a[trend_bei(tr_t, tr_v, a["t"].to_numpy()) == a["dir"].to_numpy()]
