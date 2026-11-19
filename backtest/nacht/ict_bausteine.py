# ICT-Bausteine nach "ICT Concepts [LuxAlgo]" (CC BY-NC-SA 4.0, nur private Forschung), auf Kerzen aus echten Ticks.
# Alle Signale nur mit Daten bis einschliesslich der jeweiligen Kerze (kein Vorgriff); Pivots werden erst nach ihrer Bestaetigung genutzt.
import numpy as np, pandas as pd, numba

def kerzen(asset, tf_min):
    """Kerzen aus den 1-s-Balken (r469, CFD-Handelszeiten). Index = Kerzenbeginn (Unix-Sekunden)."""
    k = pd.read_parquet(f"daten/hf/{asset}_1s.parquet"); g = (k.index.to_numpy() // (tf_min * 60)) * (tf_min * 60)
    a = k.groupby(g, sort=True).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), vb=("vb", "sum"), vs=("vs", "sum"))
    a.index.name = "t"; return a

@numba.njit(cache=True)
def zickzack_mss(h, l, c, links):
    """LuxAlgo draw(): Pivot-Hoch/Tief (links, rechts=1), Zickzack, MSS/BOS beim Schlusskurs-Bruch. Rueckgabe je Kerze:
    mss (+1/-1/0), bos (+1/-1/0), letztes bestaetigtes Swing-Hoch/Tief (Preis)."""
    n = len(c); mss = np.zeros(n, np.int8); bos = np.zeros(n, np.int8); sh = np.full(n, np.nan); sl = np.full(n, np.nan)
    zd = np.zeros(50, np.int64); zy = np.full(50, np.nan); richtung = 0; letzte_bos_h = np.nan; letzte_bos_l = np.nan
    for i in range(links + 2, n):
        j = i - 1                                   # Pivot-Kandidat (rechts = 1 Kerze)
        ph = True; pl = True
        for k in range(j - links, j + 2):
            if k == j: continue
            if h[k] >= h[j]: ph = False
            if l[k] <= l[j]: pl = False
        if ph:
            if zd[0] < 1:
                for q in range(49, 0, -1): zd[q] = zd[q - 1]; zy[q] = zy[q - 1]
                zd[0] = 1; zy[0] = h[j]
            elif h[j] > zy[0]: zy[0] = h[j]
        if pl:
            if zd[0] > -1:
                for q in range(49, 0, -1): zd[q] = zd[q - 1]; zy[q] = zy[q - 1]
                zd[0] = -1; zy[0] = l[j]
            elif l[j] < zy[0]: zy[0] = l[j]
        iH = 2 if zd[2] == 1 else 1; iL = 2 if zd[2] == -1 else 1
        if zd[iH] == 1: sh[i] = zy[iH]
        if zd[iL] == -1: sl[i] = zy[iL]
        if zd[iH] == 1 and c[i] > zy[iH] and richtung < 1:
            richtung = 1; mss[i] = 1; letzte_bos_h = zy[iH]
        elif zd[iL] == -1 and c[i] < zy[iL] and richtung > -1:
            richtung = -1; mss[i] = -1; letzte_bos_l = zy[iL]
        elif richtung == 1 and zd[iH] == 1 and c[i] > zy[iH] and zy[iH] != letzte_bos_h:
            bos[i] = 1; letzte_bos_h = zy[iH]
        elif richtung == -1 and zd[iL] == -1 and c[i] < zy[iL] and zy[iL] != letzte_bos_l:
            bos[i] = -1; letzte_bos_l = zy[iL]
    return mss, bos, sh, sl

def bausteine(k, links=5):
    o, h, l, c = (k[x].to_numpy(np.float64) for x in "ohlc"); n = len(c)
    mss, bos, sh, sl = zickzack_mss(h, l, c, links)
    body = np.abs(c - o); mx = np.maximum(c, o); mn = np.minimum(c, o)
    mean_body = pd.Series(body).rolling(links).mean().to_numpy()
    lbody = ((h - mx) < body * 0.36) & ((mn - l) < body * 0.36)
    disp_up = (body > mean_body) & lbody & (c > o); disp_dn = (body > mean_body) & lbody & (c < o)
    # FVG (LuxAlgo: mittlere Kerze = Displacement): bullisch low > high[2], baerisch high < low[2]
    fvg_up = np.zeros(n, bool); fvg_dn = np.zeros(n, bool); fvg_up[2:] = disp_up[1:-1] & (l[2:] > h[:-2]); fvg_dn[2:] = disp_dn[1:-1] & (h[2:] < l[:-2])
    fvg_up_top = np.where(fvg_up, l, np.nan); fvg_up_btm = np.full(n, np.nan); fvg_up_btm[2:] = np.where(fvg_up[2:], h[:-2], np.nan)
    fvg_dn_btm = np.where(fvg_dn, h, np.nan); fvg_dn_top = np.full(n, np.nan); fvg_dn_top[2:] = np.where(fvg_dn[2:], l[:-2], np.nan)
    # Volume Imbalance (Luecke zwischen Kerzenkoerpern)
    vi_up = np.zeros(n, bool); vi_dn = np.zeros(n, bool)
    vi_up[1:] = (o[1:] > c[:-1]) & (h[:-1] > l[1:]) & (c[1:] > c[:-1]) & (o[1:] > o[:-1]) & (h[:-1] < mn[1:])
    vi_dn[1:] = (o[1:] < c[:-1]) & (l[:-1] < h[1:]) & (c[1:] < c[:-1]) & (o[1:] < o[:-1]) & (l[:-1] > mx[1:])
    atr = pd.Series(np.maximum(h, np.roll(c, 1)) - np.minimum(l, np.roll(c, 1))).rolling(10).mean().to_numpy()
    # Liquiditaets-Sweep: Kerze sticht ueber das letzte Swing-Hoch (+ Rand atr/2,5) und schliesst darunter (Buyside genommen) bzw. umgekehrt
    sweep_hoch = (h > sh) & (c < sh); sweep_tief = (l < sl) & (c > sl)
    ema200 = pd.Series(c).ewm(span=200, adjust=False).mean().to_numpy()
    ny = pd.to_datetime(k.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York"); mi = (ny.hour * 60 + ny.minute).to_numpy()
    kz = {"NY": (mi >= 420) & (mi < 540), "LondonOpen": (mi >= 120) & (mi < 300), "LondonClose": (mi >= 600) & (mi < 720), "Asien": (mi >= 1200)}
    return dict(o=o, h=h, l=l, c=c, mss=mss, bos=bos, sh=sh, sl=sl, disp_up=disp_up, disp_dn=disp_dn, fvg_up=fvg_up, fvg_dn=fvg_dn,
                fvg_up_top=fvg_up_top, fvg_up_btm=fvg_up_btm, fvg_dn_top=fvg_dn_top, fvg_dn_btm=fvg_dn_btm, vi_up=vi_up, vi_dn=vi_dn,
                atr=atr, sweep_hoch=sweep_hoch, sweep_tief=sweep_tief, ema200=ema200, kz=kz, mi=mi, t=k.index.to_numpy())
