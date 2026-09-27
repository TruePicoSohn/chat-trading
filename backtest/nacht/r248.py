# Runde 248 (= r247 + BTC-Lektionen): hoehere Zeitrahmen 1h/4h/Tag, Halten 1/3/10 Tage statt Sitzungsende, Stop 1/2/3 x ATR der Signal-TF,
# nur Momentum-Familien + umgedrehte Fades (nach r247), Filter ohne / 4h-Trend / Tages-Trend. Perp-Funding bei Mehrtages-Haltedauer NICHT eingerechnet.
# Basis Runde 247: BTC-VERSION der Gesamt-Maschine (Binance BTCUSDT 1m 2019-2026, Preise als log x 100 -> 1 Einheit = 1 %,
# Kosten per Umgebung KOSTBP je Runde: 6 = Boerse, 12 = CFD/MT5; Lernen 2019-22 | Pruefen 2023-24 | Test 2025-26; zusaetzlich Taker-Delta-Familien, 24h-Fenster).
# Basis: Runde 244 MNQ KOMPLETT-NEUTEST ALLER FAMILIEN (ORB, Asien-Range, Vortag, Order Block, FVG/IFVG, Indikatoren, Kerzenmuster, Pivots, Volumen). Volumen-Merkmale auf 15m/30m/60m (nur abgeschlossene Kerzen),
# gehandelt ueber 1m-Pfade: Stop-Groesse aus 1m-ATR / 5m-ATR / Signal-TF-ATR ("1m-, 5m-, 30m-Trade"), Einstieg sofort / Stop-Order / Limit-Ruecksetzer.
# Sitzungen (NY-Zeit): Asien 18-02, London 02-08, NY-Vormittag 09:30-12, NY-Nachmittag 12-16, RTH 09:30-16. Ausstieg spaetestens Sitzungsende.
# Kosten 2,48 $ + 1 Tick je Seite (= 2,98 Punkte je Runde). Konservativ: Stop vor Ziel in derselben Minute.
# Kontrollen je Variante: "gegen" (Richtung umgedreht) und "Muenze" (zufaellige Richtung, gleiche Zeitpunkte).
# Zeitraeume: Lernen 2021-10..2023 | Pruefen 2024-25 | Test 2026 (ACHTUNG: 2026 ist durch fruehere Runden nicht mehr unberuehrt).
# Nicht moeglich: Delta/Aggressor-Volumen (in den 1m-Daten 2021-25 nicht vorhanden, nur Ticks 2026).
import sys, itertools, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt
from numba import prange
t0 = time.time()
import glob, zipfile, os
X = []
for f in sorted(glob.glob("daten/binance_1m/*.zip")):
    with zipfile.ZipFile(f) as z: x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 5, 9])
    x.columns = ["t", "o", "h", "l", "c", "v", "tb"]; x = x[pd.to_numeric(x.t, errors="coerce").notna()].astype(float)
    x["t"] = (np.where(x.t > 1e14, x.t // 1000, x.t) // 1000).astype(np.int64); X.append(x)
d = pd.concat(X).drop_duplicates("t").sort_values("t").reset_index(drop=True); del X
T = d.t.to_numpy(np.int64); O, H, L, C = (np.log(d[x].to_numpy(np.float64)) * 100 for x in "ohlc"); V = d.v.to_numpy(np.float64); TB = d.tb.to_numpy(np.float64); del d
ny = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York")
nymin = (ny.hour * 60 + ny.minute).to_numpy(); MP = ((nymin - 1080) % 1440).astype(np.int64)          # Minute ab 18:00
SD = (pd.to_datetime(T + 6 * 3600, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None).to_numpy().astype("datetime64[D]").astype(np.int64))
jahr = (pd.to_datetime(SD, unit="D").year).to_numpy(); PER = np.where(jahr <= 2022, 0, np.where(jahr <= 2024, 1, 2)).astype(np.int64)
KBP = int(os.environ.get('KOSTBP', '6')); TICK = 0.0125; KOST = KBP / 100.0          # Mindest-Stop 8 Ticks = 0,1 %
tr1 = np.maximum(H - L, np.maximum(np.abs(H - np.r_[C[0], C[:-1]]), np.abs(L - np.r_[C[0], C[:-1]])))
ATR1 = pd.Series(tr1).rolling(14).mean().shift(1).bfill().to_numpy()                                      # bis zur Vorminute
k5 = T // 300; b5 = pd.DataFrame({"k": k5, "h": H, "l": L, "c": C}).groupby("k").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
tr5 = np.maximum(b5.h - b5.l, np.maximum((b5.h - b5.c.shift()).abs(), (b5.l - b5.c.shift()).abs())); a5 = tr5.rolling(14).mean()
ATR5 = a5.reindex(k5 - 1).ffill().bfill().to_numpy()                                                       # letzte ABGESCHLOSSENE 5m-Kerze
# Sitzungs-VWAP (ab 18:00) mit Standardabweichung
tp = (H + L + C) / 3; g = pd.DataFrame({"sd": SD, "pv": tp * V, "v": V, "p2": tp * tp * V}).groupby("sd")
cv = g.v.cumsum().to_numpy(); VW = g.pv.cumsum().to_numpy() / np.maximum(cv, 1); VSD = np.sqrt(np.maximum(g.p2.cumsum().to_numpy() / np.maximum(cv, 1) - VW ** 2, 0))
# Vortags-RTH-Profil (POC / VAH / VAL, 70 % Wertbereich, Klassen 5 Punkte)
rth = np.ones(len(T), bool); prof = {}                                               # BTC: Vortag = ganze 24h-Sitzung
for s, q in pd.DataFrame({"sd": SD[rth], "p": np.round(C[rth] / 0.2) * 0.2, "v": V[rth]}).groupby("sd"):
    h = q.groupby("p").v.sum().sort_index(); p = h.index.to_numpy(); w = h.to_numpy(); i = int(np.argmax(w)); lo = hi = i; tot = w.sum(); acc = w[i]
    while acc < 0.7 * tot and (lo > 0 or hi < len(w) - 1):
        a = w[lo - 1] if lo > 0 else -1; b = w[hi + 1] if hi < len(w) - 1 else -1
        if b >= a: hi += 1; acc += w[hi]
        else: lo -= 1; acc += w[lo]
    prof[s] = (p[i], p[hi], p[lo])
ps = np.array(sorted(prof)); pv = np.array([prof[s] for s in ps])
print(f"Daten geladen {time.time() - t0:.0f}s, {len(T):,} Minuten, {len(ps)} RTH-Profile", flush=True)


def box(s, B):
    m = (MP >= s) & (MP < s + B); q = pd.DataFrame({"sd": SD[m], "h": H[m], "l": L[m]}).groupby("sd").agg(h=("h", "max"), l=("l", "min")); return q
BOX = {(s, B): box(s, B) for s in (0, 540, 930) for B in (15, 30)}; ASIA = box(0, 480)
q = pd.DataFrame({"sd": SD[rth], "h": H[rth], "l": L[rth], "c": C[rth], "o": O[rth]}).groupby("sd").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), o=("o", "first"))
VT = q.shift(1); VT["o_heute"] = q.o                                     # Vortag-RTH (Hoch, Tief, Schluss) je Sitzungstag + heutige RTH-Eroeffnung
k240 = T // 14400; c240 = pd.Series(C).groupby(k240).last(); e240 = c240.ewm(span=50, adjust=False).mean(); tr240 = np.sign(e240.diff())
TREND4 = tr240.reindex(k240 - 1).fillna(0).to_numpy()                   # letzte ABGESCHLOSSENE 4h-Kerze
def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()
def rsi(x, n):
    dl = np.diff(x, prepend=x[0]); up = pd.Series(np.clip(dl, 0, None)).ewm(alpha=1 / n, adjust=False).mean(); dn = pd.Series(np.clip(-dl, 0, None)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, 1e-9))).to_numpy()

def merkmale(tf):
    k = T // (tf * 60); B = pd.DataFrame({"k": k, "o": O, "h": H, "l": L, "c": C, "v": V, "tb": TB, "i": np.arange(len(T))}).groupby("k").agg(
        o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), tb=("tb", "sum"), il=("i", "last")).reset_index()
    te = (B.k.to_numpy() + 1) * tf * 60; e = np.searchsorted(T, te); e = np.minimum(e, len(T) - 1)
    ok = (T[e] - te < 180)                        # Einstieg direkt danach, gleiche Sitzung
    o, h, l, c, v = (B[x].to_numpy() for x in "ohlcv"); il = B.il.to_numpy(); TBS = B.tb.to_numpy()
    slot = MP[il]; vb = pd.Series(v).groupby(slot).transform(lambda s: s.shift(1).rolling(20, min_periods=10).mean()).to_numpy()
    rvol = v / np.where(vb > 0, vb, np.nan)
    trb = np.maximum(h - l, np.maximum(np.abs(h - np.r_[c[0], c[:-1]]), np.abs(l - np.r_[c[0], c[:-1]]))); atr = pd.Series(trb).rolling(14).mean().to_numpy()
    rng = np.maximum(h - l, TICK); body = (c - o) / rng; uw = (h - np.maximum(o, c)) / rng; lw = (np.minimum(o, c) - l) / rng
    sdb = SD[il]; pi = np.searchsorted(ps, sdb) - 1; okp = pi >= 0; POC, VAH, VAL = (np.where(okp, pv[np.clip(pi, 0, None), j], np.nan) for j in range(3))
    vw, vs = VW[il], VSD[il]; cp = np.r_[np.nan, c[:-1]]; vwp = np.r_[np.nan, vw[:-1]]
    obv = np.cumsum(np.sign(np.r_[0, np.diff(c)]) * v)
    S = {}
    for kk in (1.5, 2.0, 3.0):
        S[f"Vol-Ausbruch|r{kk}"] = np.where((rvol >= kk) & (np.abs(body) >= 0.6), np.sign(body), 0)
        S[f"Vol-Klimax-Umkehr|r{kk}"] = np.where(rvol >= kk, np.where(lw >= 0.5, 1, np.where(uw >= 0.5, -1, 0)), 0)
        S[f"Vol-Absorption|r{kk}"] = np.where((rvol >= kk) & (rng <= 0.6 * atr), -np.sign(c - np.r_[np.full(3, np.nan), c[:-3]]), 0)
    for kk in (0.0, 1.5):
        S[f"Profil-Ausbruch VAH/VAL|r{kk}"] = np.where(rvol >= kk, np.where((c > VAH) & (cp <= VAH), 1, np.where((c < VAL) & (cp >= VAL), -1, 0)), 0)
        S[f"Profil-Abpraller VAH/VAL|r{kk}"] = np.where(rvol >= kk, np.where((h > VAH) & (c < VAH), -1, np.where((l < VAL) & (c > VAL), 1, 0)), 0)
        S[f"POC-Abpraller|r{kk}"] = np.where(rvol >= kk, np.where((l <= POC) & (o > POC) & (c > POC), 1, np.where((h >= POC) & (o < POC) & (c < POC), -1, 0)), 0)
        S[f"VWAP-Band-Fade|r{kk}"] = np.where(rvol >= kk, np.where(c > vw + 2 * vs, -1, np.where(c < vw - 2 * vs, 1, 0)), 0)
    for kk in (1.0, 2.0):
        S[f"VWAP-Kreuz|r{kk}"] = np.where(rvol >= kk, np.where((c > vw) & (cp <= vwp), 1, np.where((c < vw) & (cp >= vwp), -1, 0)), 0)
    for n in (10, 20):
        hc = pd.Series(c).rolling(n).max().to_numpy(); lc = pd.Series(c).rolling(n).min().to_numpy()
        ho = pd.Series(obv).rolling(n).max().to_numpy(); lo_ = pd.Series(obv).rolling(n).min().to_numpy()
        S[f"OBV-Divergenz|n{n}"] = np.where((c >= hc) & (obv < ho), -1, np.where((c <= lc) & (obv > lo_), 1, 0))
    hh = pd.Series(h).rolling(8).max().shift(1).to_numpy(); ll = pd.Series(l).rolling(8).min().shift(1).to_numpy()
    for kk in (1.5, 2.0):
        S[f"Range-Ausbruch+Vol|r{kk}"] = np.where(rvol >= kk, np.where(c > hh, 1, np.where(c < ll, -1, 0)), 0)
    S["Ausbruch ohne Vol Fade|1"] = np.where(rvol < 0.8, np.where(c > hh, -1, np.where(c < ll, 1, 0)), 0)
    ruhig = pd.Series(rvol < 0.7).astype(float).rolling(4).sum().shift(1).to_numpy() == 4
    h4 = pd.Series(h).rolling(4).max().shift(1).to_numpy(); l4 = pd.Series(l).rolling(4).min().shift(1).to_numpy()
    S["Ruhe->Ausbruch|r1.5"] = np.where(ruhig & (rvol >= 1.5), np.where(c > h4, 1, np.where(c < l4, -1, 0)), 0)

    # ---------- Nicht-Volumen-Familien
    mpe = MP[il] + 1; sdb = SD[il]; n_ = len(c)
    for (st_, B), bx in BOX.items():
        nm = {0: "Asien", 540: "London", 930: "NY"}[st_]
        bh_ = bx.h.reindex(sdb).to_numpy(); bl_ = bx.l.reindex(sdb).to_numpy(); fenster = (mpe >= st_ + B) & (mpe < st_ + 300)
        a1 = np.zeros(n_); a2 = np.zeros(n_); gesehen = set(); gesehen2 = set()
        for j in np.flatnonzero(fenster & ~np.isnan(bh_)):
            if sdb[j] not in gesehen and (c[j] > bh_[j] or c[j] < bl_[j]): a1[j] = 1 if c[j] > bh_[j] else -1; gesehen.add(sdb[j])
            if sdb[j] not in gesehen2 and ((h[j] > bh_[j] and c[j] < bh_[j]) or (l[j] < bl_[j] and c[j] > bl_[j])): a2[j] = -1 if h[j] > bh_[j] and c[j] < bh_[j] else 1; gesehen2.add(sdb[j])
        S[f"ORB {nm}|{B}"] = a1; S[f"ORB-Fehlausbruch {nm}|{B}"] = a2
    ah = ASIA.h.reindex(sdb).to_numpy(); al = ASIA.l.reindex(sdb).to_numpy(); nach = (mpe >= 480) & (mpe < 1320)
    S["Asien-Range Ausbruch|1"] = np.where(nach & (c > ah) & (cp <= ah), 1, np.where(nach & (c < al) & (cp >= al), -1, 0))
    S["Asien-Range Sweep|1"] = np.where(nach & (h > ah) & (c < ah), -1, np.where(nach & (l < al) & (c > al), 1, 0))
    vh, vl, vc, oh = (VT[x].reindex(sdb).to_numpy() for x in ("h", "l", "c", "o_heute"))
    S["Vortag Ausbruch|1"] = np.where((c > vh) & (cp <= vh), 1, np.where((c < vl) & (cp >= vl), -1, 0))
    S["Vortag Sweep|1"] = np.where((h > vh) & (c < vh), -1, np.where((l < vl) & (c > vl), 1, 0))
    P = (vh + vl + vc) / 3; R1 = 2 * P - vl; S1 = 2 * P - vh; H4 = vc + (vh - vl) * 1.1 / 2; L4 = vc - (vh - vl) * 1.1 / 2; H3 = vc + (vh - vl) * 1.1 / 4; L3 = vc - (vh - vl) * 1.1 / 4
    S["Pivot R1/S1 Abpraller|1"] = np.where((h > R1) & (c < R1), -1, np.where((l < S1) & (c > S1), 1, 0))
    S["Pivot R1/S1 Ausbruch|1"] = np.where((c > R1) & (cp <= R1), 1, np.where((c < S1) & (cp >= S1), -1, 0))
    S["Camarilla H4/L4 Ausbruch|1"] = np.where((c > H4) & (cp <= H4), 1, np.where((c < L4) & (cp >= L4), -1, 0))
    S["Camarilla H3/L3 Fade|1"] = np.where((h > H3) & (c < H3), -1, np.where((l < L3) & (c > L3), 1, 0))
    erste = (mpe >= 930) & (mpe < 930 + tf + 1) & (mpe - tf <= 930)
    S["Gap-Fill|1"] = np.where(erste & (np.abs(oh - vc) > 0), np.sign(vc - c), 0)
    # Order Block / FVG / IFVG (Zone 20 Kerzen gueltig, Einstieg bei Rueckkehr in die Zone mit Schluss auf der richtigen Seite)
    ob = np.zeros(n_); fv = np.zeros(n_); ifv = np.zeros(n_); zb = None; zs = None; fb = None; fs = None; ib = None; is_ = None
    for j in range(3, n_):
        if zb and j - zb[2] <= 20 and l[j] <= zb[0] and c[j] > zb[1]: ob[j] = 1; zb = None
        elif zs and j - zs[2] <= 20 and h[j] >= zs[1] and c[j] < zs[0]: ob[j] = -1; zs = None
        if fb and j - fb[2] <= 20 and l[j] <= fb[0] and c[j] > fb[1]: fv[j] = 1; fb = None
        elif fs and j - fs[2] <= 20 and h[j] >= fs[1] and c[j] < fs[0]: fv[j] = -1; fs = None
        if ib and j - ib[2] <= 20 and c[j] > ib[0]: ifv[j] = 1; ib = None          # baerische Luecke nach oben durchschlossen -> long
        elif is_ and j - is_[2] <= 20 and c[j] < is_[1]: ifv[j] = -1; is_ = None
        if c[j] - o[j] >= 1.5 * atr[j - 1] and o[j - 1] > c[j - 1] and c[j] > h[j - 1]: zb = (h[j - 1], l[j - 1], j)
        if o[j] - c[j] >= 1.5 * atr[j - 1] and c[j - 1] > o[j - 1] and c[j] < l[j - 1]: zs = (h[j - 1], l[j - 1], j)
        if l[j] > h[j - 2]: fb = (l[j], h[j - 2], j); is_ = (l[j], h[j - 2], j)
        if h[j] < l[j - 2]: fs = (l[j - 2], h[j], j); ib = (l[j - 2], h[j], j)
    S["Order Block|1"] = ob; S["FVG Rueckkehr|1"] = fv; S["IFVG|1"] = ifv
    e20, e50, e9, e21 = ema(c, 20), ema(c, 50), ema(c, 9), ema(c, 21)
    S["EMA20-Ruecksetzer|1"] = np.where((e20 > e50) & (l <= e20) & (c > e20), 1, np.where((e20 < e50) & (h >= e20) & (c < e20), -1, 0))
    S["EMA 9/21 Kreuz|1"] = np.sign(np.r_[0, np.diff(np.sign(e9 - e21))]) * (np.r_[0, np.diff(np.sign(e9 - e21))] != 0)
    r14, r2 = rsi(c, 14), rsi(c, 2)
    S["RSI14 30/70 Fade|1"] = np.where(r14 < 30, 1, np.where(r14 > 70, -1, 0)); S["RSI2 10/90 Fade|1"] = np.where(r2 < 10, 1, np.where(r2 > 90, -1, 0))
    hc10 = pd.Series(c).rolling(10).max().to_numpy(); lc10 = pd.Series(c).rolling(10).min().to_numpy()
    rh10 = pd.Series(r14).rolling(10).max().to_numpy(); rl10 = pd.Series(r14).rolling(10).min().to_numpy()
    S["RSI-Divergenz|1"] = np.where((c >= hc10) & (r14 < rh10 - 5), -1, np.where((c <= lc10) & (r14 > rl10 + 5), 1, 0))
    mh = (ema(c, 12) - ema(c, 26)); mh = mh - ema(mh, 9); S["MACD-Kreuz|1"] = np.where((mh > 0) & (np.r_[0, mh[:-1]] <= 0), 1, np.where((mh < 0) & (np.r_[0, mh[:-1]] >= 0), -1, 0))
    m20 = pd.Series(c).rolling(20).mean().to_numpy(); s20 = pd.Series(c).rolling(20).std().to_numpy(); bw = s20 / m20
    S["Bollinger Fade|1"] = np.where(c > m20 + 2 * s20, -1, np.where(c < m20 - 2 * s20, 1, 0))
    sq = pd.Series(bw).rolling(50).min().shift(1).to_numpy(); sqz = pd.Series(bw <= sq * 1.05).shift(1).fillna(False).to_numpy(bool)
    S["Bollinger Squeeze-Ausbruch|1"] = np.where(sqz & (c > m20 + 2 * s20), 1, np.where(sqz & (c < m20 - 2 * s20), -1, 0))
    dh = pd.Series(h).rolling(20).max().shift(1).to_numpy(); dl_ = pd.Series(l).rolling(20).min().shift(1).to_numpy()
    S["Donchian20 Ausbruch|1"] = np.where(c > dh, 1, np.where(c < dl_, -1, 0))
    ins = (np.r_[np.nan, h[:-1]] < np.r_[np.nan, np.nan, h[:-2]]) & (np.r_[np.nan, l[:-1]] > np.r_[np.nan, np.nan, l[:-2]])
    S["Inside-Bar Ausbruch|1"] = np.where(ins & (c > np.r_[np.nan, h[:-1]]), 1, np.where(ins & (c < np.r_[np.nan, l[:-1]]), -1, 0))
    op, cp1 = np.r_[np.nan, o[:-1]], cp
    S["Engulfing|1"] = np.where((c > o) & (cp1 < op) & (c >= op) & (o <= cp1), 1, np.where((c < o) & (cp1 > op) & (c <= op) & (o >= cp1), -1, 0))
    S["Pinbar|1"] = np.where((lw >= 0.6) & (l <= pd.Series(l).rolling(10).min().to_numpy()), 1, np.where((uw >= 0.6) & (h >= pd.Series(h).rolling(10).max().to_numpy()), -1, 0))
    up3 = (c > o) & (np.r_[np.nan, c[:-1]] > np.r_[np.nan, o[:-1]]) & (np.r_[np.nan, np.nan, c[:-2]] > np.r_[np.nan, np.nan, o[:-2]]) & (c > cp) & (cp > np.r_[np.nan, np.nan, c[:-2]])
    dn3 = (c < o) & (np.r_[np.nan, c[:-1]] < np.r_[np.nan, o[:-1]]) & (np.r_[np.nan, np.nan, c[:-2]] < np.r_[np.nan, np.nan, o[:-2]]) & (c < cp) & (cp < np.r_[np.nan, np.nan, c[:-2]])
    S["3 Soldaten mitgehen|1"] = np.where(up3, 1, np.where(dn3, -1, 0)); S["3 Soldaten Fade|1"] = -S["3 Soldaten mitgehen|1"]
    hl2 = (h + l) / 2; atr_ = np.nan_to_num(atr, nan=np.nanmedian(atr)); ub = hl2 + 3 * atr_; lb = hl2 - 3 * atr_; stv = np.zeros(n_); fu = ub.copy(); fl = lb.copy(); dirn = np.ones(n_)
    for j in range(1, n_):
        fu[j] = ub[j] if (ub[j] < fu[j - 1] or c[j - 1] > fu[j - 1]) else fu[j - 1]; fl[j] = lb[j] if (lb[j] > fl[j - 1] or c[j - 1] < fl[j - 1]) else fl[j - 1]
        dirn[j] = 1 if c[j] > fu[j - 1] else (-1 if c[j] < fl[j - 1] else dirn[j - 1])
    S["Supertrend-Wechsel|1"] = np.where(np.r_[0, np.diff(dirn)] != 0, dirn, 0)
    lo14 = pd.Series(l).rolling(14).min().to_numpy(); hi14 = pd.Series(h).rolling(14).max().to_numpy(); kk_ = 100 * (c - lo14) / np.maximum(hi14 - lo14, 1e-9); dd_ = pd.Series(kk_).rolling(3).mean().to_numpy()
    S["Stochastik 20/80 Fade|1"] = np.where((kk_ > dd_) & (np.r_[0, kk_[:-1]] <= np.r_[0, dd_[:-1]]) & (kk_ < 20), 1, np.where((kk_ < dd_) & (np.r_[0, kk_[:-1]] >= np.r_[0, dd_[:-1]]) & (kk_ > 80), -1, 0))
    hc = (o + h + l + c) / 4; ho = np.zeros(n_); ho[0] = o[0]
    for j in range(1, n_): ho[j] = (ho[j - 1] + hc[j - 1]) / 2
    hd = np.sign(hc - ho); S["Heikin-Ashi Farbwechsel|1"] = np.where((hd != 0) & (np.r_[0, hd[:-1]] == -hd), hd, 0)

    # ---------- BTC: Taker-Delta (Anteil aggressiver Kaeufe am Volumen)
    dq = TBS / np.maximum(v, 1e-9)
    for kk in (1.5, 2.0):
        S[f"Delta-Ausbruch|r{kk}"] = np.where(rvol >= kk, np.where(dq > 0.6, 1, np.where(dq < 0.4, -1, 0)), 0)
        S[f"Delta-Divergenz|r{kk}"] = np.where(rvol >= kk, np.where((c > o) & (dq < 0.45), -1, np.where((c < o) & (dq > 0.55), 1, 0)), 0)
    cd = np.cumsum((2 * dq - 1) * v); cdh = pd.Series(cd).rolling(20).max().shift(1).to_numpy(); cdl = pd.Series(cd).rolling(20).min().shift(1).to_numpy()
    S["CVD-Ausbruch|1"] = np.where(cd > cdh, 1, np.where(cd < cdl, -1, 0))
    S.pop("Gap-Fill|1", None)
    # Trendfilter (4h EMA50-Steigung, abgeschlossene Kerze) als zusaetzliche Variante jeder Familie
    tr4 = TREND4[il]
    for key in list(S): S[key + " +4hTrend"] = np.where(np.nan_to_num(S[key]) == tr4, S[key], 0)
    for key in S: S[key] = np.nan_to_num(S[key]).astype(np.int64) * ok
    return S, e.astype(np.int64), h, l, (h + l) / 2, np.nan_to_num(atr, nan=1e9)

SESS = [("Asien", 0, 480), ("London", 480, 840), ("NY-Vormittag", 930, 1080), ("NY-Nachmittag", 1080, 1320), ("RTH", 930, 1320), ("24h", 0, 1440)]
EIN = ["sofort", "Stop", "Limit"]; STP = ["1m", "5m", "TF"]; ZIEL = [1.5, 3.0, 0.0]
KOMB = np.array(list(itertools.product(range(len(SESS)), range(3), range(3), range(3))), dtype=np.int64)
SS = np.array([(s[1], s[2]) for s in SESS], dtype=np.int64); ZZ = np.array(ZIEL)

@numba.njit(parallel=True)
def rechne(sig, e, bh, bl, bm, atrtf, O, H, L, C, MP, SD, PER, ATR1, ATR5, KOMB, SS, ZZ, kost, tick):
    nk = KOMB.shape[0]; out = np.zeros((nk, 3, 3)); brut = np.zeros((nk, 2))
    idx = np.flatnonzero(sig != 0); N = len(C)
    for q in prange(nk):
        s0, s1 = SS[KOMB[q, 0], 0], SS[KOMB[q, 0], 1]; em = KOMB[q, 1]; sm = KOMB[q, 2]; R = ZZ[KOMB[q, 3]]; frei = 0
        for jj in range(len(idx)):
            j = idx[jj]; i0 = e[j]; dd = sig[j]
            if i0 < frei or MP[i0] < s0 or MP[i0] >= s1: continue
            sd0 = SD[i0]
            # Einstieg
            f = -1; px = 0.0
            if em == 0: f = i0; px = O[i0]
            else:
                lvl = (bh[j] + tick if dd > 0 else bl[j] - tick) if em == 1 else bm[j]
                k = i0
                while k < N and k < i0 + 60 and SD[k] == sd0 and MP[k] < s1:
                    if em == 1:
                        if dd > 0 and H[k] >= lvl: f = k; px = max(lvl, O[k]); break
                        if dd < 0 and L[k] <= lvl: f = k; px = min(lvl, O[k]); break
                    else:
                        if dd > 0 and L[k] < lvl - tick * 0.5: f = k; px = min(lvl, O[k]); break
                        if dd < 0 and H[k] > lvl + tick * 0.5: f = k; px = max(lvl, O[k]); break
                    k += 1
            if f < 0: continue
            dist = 2 * ATR1[f] if sm == 0 else (2 * ATR5[f] if sm == 1 else atrtf[j])
            if dist > 1e8: continue
            dist = max(dist, 8 * tick); st = px - dd * dist; tp = px + dd * R * dist
            k = f; aus = np.nan
            while True:
                if (dd > 0 and L[k] <= st) or (dd < 0 and H[k] >= st): aus = st if k == f else ((min(st, O[k])) if dd > 0 else max(st, O[k])); break
                if R > 0 and (em == 0 or k > f) and ((dd > 0 and H[k] >= tp) or (dd < 0 and L[k] <= tp)): aus = tp; break
                if k + 1 >= N or SD[k + 1] != sd0 or MP[k + 1] >= s1: aus = C[k]; break
                k += 1
            g = dd * (aus - px); r = g - kost; p = PER[f]
            if r > 0: out[q, p, 0] += r
            else: out[q, p, 1] -= r
            out[q, p, 2] += 1
            if g > 0: brut[q, 0] += g
            else: brut[q, 1] -= g
            frei = k + 1
    return out, brut


kd = T // 86400; cd_ = pd.Series(C).groupby(kd).last(); ed = cd_.ewm(span=50, adjust=False).mean(); TRENDD = np.sign(ed.diff()).reindex(kd - 1).fillna(0).to_numpy()
HOLD = np.array([1440, 4320, 14400], dtype=np.int64); HN = ["1 Tag", "3 Tage", "10 Tage"]; SMULT = np.array([1.0, 2.0, 3.0]); ZZ = np.array([1.5, 3.0, 0.0])
KOMB2 = np.array(list(itertools.product(range(3), range(3), range(3), range(3))), dtype=np.int64)
MOM = ["Range-Ausbruch+Vol", "Profil-Ausbruch VAH/VAL", "Supertrend-Wechsel", "Camarilla H4/L4 Ausbruch", "Vol-Ausbruch", "Vortag Ausbruch", "Pivot R1/S1 Ausbruch",
       "FVG Rueckkehr", "ORB NY", "MACD-Kreuz", "Donchian20 Ausbruch", "Bollinger Squeeze-Ausbruch", "Delta-Ausbruch", "CVD-Ausbruch", "3 Soldaten mitgehen", "EMA 9/21 Kreuz"]
UMK = ["RSI14 30/70 Fade", "Bollinger Fade", "VWAP-Band-Fade", "RSI-Divergenz", "Profil-Abpraller VAH/VAL", "Order Block", "POC-Abpraller", "Stochastik 20/80 Fade",
       "Delta-Divergenz", "RSI2 10/90 Fade", "Vortag Sweep", "Pinbar"]
def merkmale2(tf):
    S, e, bh, bl, bm, atrtf = merkmale(tf); S2 = {}; w = np.maximum(e - 1, 0)
    for key, v in S.items():
        if key.endswith(" +4hTrend"): continue
        fam = key.split("|")[0]
        if fam in MOM: base = v; nm = key
        elif fam in UMK: base = -v; nm = fam + " UMGEDREHT|" + key.split("|")[1]
        else: continue
        S2[nm] = base; S2[nm + " +4hTrend"] = np.where(base == TREND4[w], base, 0); S2[nm + " +TagTrend"] = np.where(base == TRENDD[w], base, 0)
    return S2, e, bh, bl, bm, atrtf

@numba.njit(parallel=True)
def rechne2(sig, e, bh, bl, bm, atrtf, O, H, L, C, PER, KOMB, HOLD, SMULT, ZZ, valid, kost, tick):
    nk = KOMB.shape[0]; out = np.zeros((nk, 3, 3)); brut = np.zeros((nk, 2)); idx = np.flatnonzero(sig != 0); N = len(C)
    for q in prange(nk):
        hold = HOLD[KOMB[q, 0]]; em = KOMB[q, 1]; sm = SMULT[KOMB[q, 2]]; R = ZZ[KOMB[q, 3]]; frei = 0
        for jj in range(len(idx)):
            j = idx[jj]; i0 = e[j]; dd = sig[j]
            if i0 < frei or atrtf[j] > 1e8: continue
            f = -1; px = 0.0
            if em == 0: f = i0; px = O[i0]
            else:
                lvl = (bh[j] + tick if dd > 0 else bl[j] - tick) if em == 1 else bm[j]; k = i0
                while k < N and k < i0 + valid:
                    if em == 1:
                        if dd > 0 and H[k] >= lvl: f = k; px = max(lvl, O[k]); break
                        if dd < 0 and L[k] <= lvl: f = k; px = min(lvl, O[k]); break
                    else:
                        if dd > 0 and L[k] < lvl - tick * 0.5: f = k; px = min(lvl, O[k]); break
                        if dd < 0 and H[k] > lvl + tick * 0.5: f = k; px = max(lvl, O[k]); break
                    k += 1
            if f < 0: continue
            dist = max(sm * atrtf[j], 8 * tick); st = px - dd * dist; tp = px + dd * R * dist; k = f; aus = np.nan
            while True:
                if (dd > 0 and L[k] <= st) or (dd < 0 and H[k] >= st): aus = st if k == f else (min(st, O[k]) if dd > 0 else max(st, O[k])); break
                if R > 0 and (em == 0 or k > f) and ((dd > 0 and H[k] >= tp) or (dd < 0 and L[k] <= tp)): aus = tp; break
                if k + 1 >= N or k - f >= hold: aus = C[k]; break
                k += 1
            g = dd * (aus - px); r = g - kost; p = PER[f]
            if r > 0: out[q, p, 0] += r
            else: out[q, p, 1] -= r
            out[q, p, 2] += 1
            if g > 0: brut[q, 0] += g
            else: brut[q, 1] -= g
            frei = k + 1
    return out, brut
rows = []; rng = np.random.default_rng(11)
for tf in (60, 240, 1440):
    S, e, bh, bl, bm, atrtf = merkmale2(tf)
    for name, sig in S.items():
        for modus in ("Regel", "gegen", "Muenze"):
            s = sig if modus == "Regel" else (-sig if modus == "gegen" else np.where(sig != 0, rng.choice(np.array([-1, 1]), len(sig)), 0))
            out, brut = rechne2(s.astype(np.int64), e, bh, bl, bm, atrtf, O, H, L, C, PER, KOMB2, HOLD, SMULT, ZZ, tf, KOST, TICK)
            for q in range(len(KOMB2)):
                a = out[q]; z = dict(Familie=name.split("|")[0], Filter="4hTrend" if name.endswith("+4hTrend") else ("TagTrend" if name.endswith("+TagTrend") else "ohne"), Signal=name, TF=tf, Sitzung=HN[KOMB2[q, 0]], Einstieg=EIN[KOMB2[q, 1]],
                                     Stop=f"{SMULT[KOMB2[q, 2]]:.0f}xATR", Ziel=ZZ[KOMB2[q, 3]], Modus=modus)
                for p, lab in enumerate("LPT"):
                    z[f"N_{lab}"] = int(a[p, 2]); z[f"PF_{lab}"] = a[p, 0] / max(a[p, 1], 1e-9)
                z["N"] = int(a[:, 2].sum()); z["PF"] = a[:, 0].sum() / max(a[:, 1].sum(), 1e-9); z["Summe%"] = (a[:, 0].sum() - a[:, 1].sum())
                z["PF_brutto"] = brut[q, 0] / max(brut[q, 1], 1e-9); rows.append(z)
    print(f"TF {tf}m fertig {time.time() - t0:.0f}s", flush=True)
R = pd.DataFrame(rows); R["besteht"] = (R.PF_L > 1) & (R.PF_P > 1) & (R.PF_T > 1) & (R.N_L >= 15) & (R.N_P >= 15) & (R.N_T >= 15)
R.to_csv(f"nacht/r248_varianten_{KBP}bp.csv.gz", index=False, float_format="%.3f")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(f"\n{len(R[R.Modus == 'Regel'])} Varianten je Modus. Bestanden = PF > 1 in Lernen, Pruefen UND Test (je >= 15 Trades).")
print("\n=== GESAMT"); print(R.groupby("Modus").agg(Median_PF=("PF", "median"), Median_PF_brutto=("PF_brutto", "median"), besteht=("besteht", "mean")).round(3).to_string())
for dim in ("Familie", "Sitzung", "TF", "Filter", "Einstieg", "Stop", "Ziel"):  # Sitzung = Haltedauer
    x = R.pivot_table(index=dim, columns="Modus", values="besteht", aggfunc="mean").round(3); y = R[R.Modus == "Regel"].groupby(dim).PF.median().round(2)
    x["Median_PF_Regel"] = y; x["Vorsprung"] = (x["Regel"] - x[["gegen", "Muenze"]].max(axis=1)).round(3)
    print(f"\n=== nach {dim} (Anteil bestanden)"); print(x.sort_values("Vorsprung", ascending=False).to_string())
F = R.pivot_table(index=["Familie", "Sitzung"], columns="Modus", values="besteht", aggfunc="mean"); F["Vorsprung"] = F["Regel"] - F[["gegen", "Muenze"]].max(axis=1)
print("\n=== Familie x Sitzung: Top 20 nach Vorsprung gegen die Kontrollen"); print(F.sort_values("Vorsprung", ascending=False).head(20).round(3).to_string())
G = R[R.Modus == "Regel"].sort_values("PF_L", ascending=False)
print("\n=== Top 15 nach LERN-PF (Pruefen/Test sind die ehrlichen Spalten)")
print(G.head(15)[["Signal", "TF", "Sitzung", "Einstieg", "Stop", "Ziel", "N", "PF_L", "PF_P", "PF_T", "N_T", "Summe%"]].round(2).to_string(index=False))
B = R[(R.Modus == "Regel") & R.besteht & (R.PF_L > 1.1) & (R.PF_P > 1.1)].sort_values("PF", ascending=False)
print(f"\n=== Robuste Kandidaten (alle 3 > 1, Lernen und Pruefen > 1,1): {len(B)}")
print(B.head(40)[["Signal", "TF", "Sitzung", "Einstieg", "Stop", "Ziel", "N", "PF_L", "PF_P", "PF_T", "N_T", "Summe%", "PF_brutto"]].round(2).to_string(index=False))
print(f"\nLaufzeit {time.time() - t0:.0f}s")
