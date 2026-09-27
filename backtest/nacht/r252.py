# Runde 252: PRUEFUNG 1 - UNABHAENGIGE ZWEIT-UMSETZUNG des Sitzungsplans (L, P, C, B, W, N, I) exakt nach der Logik des Pine-Skripts
# pine/mnq-sitzungsplan-50k.pine, streng kausal (jede Groesse nur aus abgeschlossenen Kerzen), ohne Code aus r216/r219/r222/r240.
# Danach Trade-fuer-Trade-Vergleich mit dem bisherigen Backtest (r240). Jede Abweichung = Fehler im alten Backtest ODER Abweichung im Pine-Skript.
# Zusaetzlich: Vergleich Trend-Score Pine-Logik (4h-Kerzen ab 18:00-Sitzung) vs. Backtest (4h-Kerzen nach UTC).
import sys, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
t0 = time.time(); TICK = 0.25; PV = 2.0; FEE = 2.48
d = markt.lade("MNQ").reset_index(drop=True)
import os
if os.environ.get("CUT"): d = d.iloc[:int(os.environ["CUT"])].reset_index(drop=True)          # Abschneide-Test
T = d.t.to_numpy(np.int64); O, H, L, C = (d[x].to_numpy(np.float64) for x in "ohlc"); N = len(T)
ny = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York"); NM = (ny.hour * 60 + ny.minute).to_numpy()
DT = ny.strftime("%Y-%m-%d").to_numpy(); SES = d.tag.to_numpy()                     # Sitzung (18:00-Wechsel)
SM = NM + 1                                                                        # Schlussminute der 1m-Kerze
ema = lambda x, n: pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()
sma = lambda x, n: pd.Series(x).rolling(n).mean().to_numpy()

# ---------------- Trend-Score wie im Pine-Skript
def donch(c, n):
    hi = pd.Series(c).rolling(n).max().shift(1).to_numpy(); lo = pd.Series(c).rolling(n).min().shift(1).to_numpy(); out = np.zeros(len(c)); cur = 0.0
    for i in range(len(c)):
        if not np.isnan(lo[i]):
            if c[i] <= lo[i]: cur = -1.0
            elif c[i] >= hi[i]: cur = 1.0
        out[i] = cur
    return out
k60 = T // 3600; g = pd.DataFrame({"k": k60, "c": C}).groupby("k").c.last(); c60 = g.to_numpy(); kk60 = g.index.to_numpy()
s50 = sma(c60, 50); golden = np.sign(s50 - sma(c60, 200)); zwei = np.sign(sma(c60, 10) - s50); kan = donch(c60, 50)
mL = ema(c60, 12) - ema(c60, 26); ms = np.sign(mL - ema(mL, 9))
st = np.sign(c60 - s50) + ms + donch(c60, 20) + np.sign(c60 / np.r_[np.full(16, np.nan), c60[:-16]] - 1) + np.sign(ema(c60, 5) - ema(c60, 13))
ens = np.where(st >= 4, 1.0, np.where(st <= -4, -1.0, 0.0))
V60 = np.nan_to_num(np.vstack([golden, zwei, kan, ms, ens]))
pos60 = np.searchsorted(kk60, k60) - 1                                              # Kerze H-1 fuer jede Minute in Stunde H
P60 = np.where(pos60[:, None] >= 0, V60.T[np.maximum(pos60, 0)], 0.0)
k240 = SES * 6 + ((NM - 1080) % 1440) // 240                                       # TradingView: 4h ab 18:00-Sitzung
g4 = pd.DataFrame({"k": k240, "c": C}).groupby("k").c.last(); c4 = g4.to_numpy(); v4 = np.nan_to_num(np.sign(c4 - sma(c4, 50)))
pos4 = np.searchsorted(g4.index.to_numpy(), k240) - 1; tr4 = np.where(pos4 >= 0, v4[np.maximum(pos4, 0)], 0.0)
TREND = P60[:, 0] + P60[:, 1] + P60[:, 2] + P60[:, 3] + np.where(P60[:, 4] == tr4, P60[:, 4], 0.0)
from trend5 import trend_minute
TR_ALT = trend_minute("MNQ").reindex(T + 60).fillna(0).to_numpy()
st3n, st3a = np.abs(TREND) >= 3, np.abs(TR_ALT) >= 3
print(f"Trend-Score: Minuten mit gleichem Wert {np.mean(TREND == TR_ALT):.1%} | |Trend|>=3 gleich {np.mean(st3n == st3a):.1%} | Vorzeichen gleich (wo beide >=3) {np.mean(np.sign(TREND[st3n & st3a]) == np.sign(TR_ALT[st3n & st3a])):.1%}", flush=True)

# ---------------- Kerzenmuster "Three White Soldiers / Black Crows"
def soldaten(o, h, l, c):
    sh = lambda x, n=1: np.r_[np.full(n, np.nan), x[:-n]]
    o1, h1, l1, c1, o2, h2, l2, c2 = sh(o), sh(h), sh(l), sh(c), sh(o, 2), sh(h, 2), sh(l, 2), sh(c, 2)
    r0, r1, r2 = np.maximum(h - l, TICK), np.maximum(h1 - l1, TICK), np.maximum(h2 - l2, TICK)
    gross = (np.abs(c - o) >= 0.5 * r0) & (np.abs(c1 - o1) >= 0.5 * r1) & (np.abs(c2 - o2) >= 0.5 * r2)
    g3 = gross & (c > o) & (c1 > o1) & (c2 > o2) & (c > c1) & (c1 > c2) & (o >= o1) & (o <= c1)
    r3 = gross & (c < o) & (c1 < o1) & (c2 < o2) & (c < c1) & (c1 < c2) & (o <= o1) & (o >= c1)
    dd = np.where(g3, 1, np.where(r3, -1, 0))
    dist = np.where(dd > 0, c - np.fmin(np.fmin(l, l1), l2) + TICK, np.fmax(np.fmax(h, h1), h2) - c + TICK)
    return dd, dist
mW, sW = soldaten(O, H, L, C)
e15 = T // 900; g15 = pd.DataFrame({"k": e15, "c": C}).groupby("k").c.last(); em15 = ema(g15.to_numpy(), 20); side15v = np.sign(g15.to_numpy() - em15)
p15 = np.where((T + 60) % 900 == 0, np.searchsorted(g15.index.to_numpy(), e15), np.searchsorted(g15.index.to_numpy(), e15) - 1)
SEITE15 = np.where(p15 >= 0, side15v[np.maximum(p15, 0)], 0)
k3 = T // 180; B3 = pd.DataFrame({"k": k3, "o": O, "h": H, "l": L, "c": C, "i": np.arange(N)}).groupby("k").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), il=("i", "last"))
m3, s3 = soldaten(*(B3[x].to_numpy() for x in "ohlc")); il3 = B3.il.to_numpy(); ende3 = ((T[il3] + 60) % 180 == 0)
# ruhiger Vortag (Sitzung ohne 16:10-18:00)
msk = NM < 970
tg = pd.DataFrame({"s": SES[msk], "h": H[msk], "l": L[msk]}).groupby("s").agg(h=("h", "max"), l=("l", "min")); rr = tg.h - tg.l
ruhig_s = ((rr <= rr.rolling(7).min()) | ((tg.h < tg.h.shift()) & (tg.l > tg.l.shift()))).shift().fillna(False)
RUHIG = pd.Series(SES).map(ruhig_s).fillna(False).to_numpy(bool)

# ---------------- Signale je Sitzung (Pine-Logik)
import kalender
NEWS = {str(x) for x in kalender.NEWS}
sig = {k: [] for k in "LPCBWNI"}                                                   # (Index Signal-Kerze, Richtung, Stop-Preis, Ziel-Preis oder nan, Trail-Abstand oder nan)
st_ = np.flatnonzero(np.r_[True, SES[1:] != SES[:-1]]); en_ = np.r_[st_[1:], N]
for a, b in zip(st_, en_):
    nm = NM[a:b]; sm = SM[a:b]; idx = np.arange(a, b)
    def box(m0, m1):
        w = (nm >= m0) & (nm < m1)
        return (H[a:b][w].max(), L[a:b][w].min()) if w.any() else (np.nan, np.nan)
    lH, lL = box(180, 195); pH, pL = box(555, 570); bH, bL = box(570, 585); cH, cL = box(600, 630)
    gesp = (sm >= 960) & (sm < 1080)
    fuenf = ((T[a:b] + 60) // 60) % 5 == 0
    for nmK, (bh, bl), cond, need_tr, stopart, ziel, news in (
            ("L", (lH, lL), fuenf & (sm >= 200) & (sm <= 255), True, "30", np.nan, False),
            ("P", (pH, pL), fuenf & (sm >= 575) & (sm <= 955) & ~gesp, False, "30", np.nan, False),
            ("B", (bH, bL), (nm >= 585) & (nm < 645) & ~gesp, True, "box", 3.0, True),
            ("C", (cH, cL), (nm >= 630) & (nm < 750) & ~gesp, True, "box", 2.0, True)):
        if np.isnan(bh): continue
        for j in np.flatnonzero(cond):
            i = idx[j]; dd = 1 if C[i] > bh else (-1 if C[i] < bl else 0)
            if dd == 0: continue
            if stopart == "30":
                if (not need_tr) or abs(TREND[i]) >= 3: sig[nmK].append((i, dd, C[i] - dd * 30.0, np.nan, np.nan))
            else:
                dist = (C[i] - bl if dd > 0 else bh - C[i]) + 2 * TICK
                if not (news and DT[i] in NEWS) and abs(TREND[i]) >= 3 and 4 <= dist <= 150:
                    slp = (bl - 2 * TICK) if dd > 0 else (bh + 2 * TICK)
                    sig[nmK].append((i, dd, slp if nmK == "C" else C[i] - dd * dist, C[i] + dd * ziel * (abs(C[i] - slp) if nmK == "C" else dist), np.nan))
            break
    # W: 1m-Muster, Schluss 08:00-09:29, 15m-EMA20-Seite = Musterrichtung, gegen das Muster, erstes je Sitzung
    for j in np.flatnonzero((sm >= 480) & (sm < 570)):
        i = idx[j]
        if mW[i] != 0 and SEITE15[i] == mW[i]: sig["W"].append((i, -mW[i], C[i] + mW[i] * sW[i], np.nan, np.nan)); break
    # N: 3m-Muster, Schluss 12:00-15:44, ruhiger Vortag, mit dem Muster, Trail 1R/1R
    if RUHIG[a]:
        for q in np.flatnonzero((il3 >= a) & (il3 < b) & ende3):
            i = il3[q]
            if not (720 <= SM[i] < 945) or SM[i] >= 960: continue
            if m3[q] != 0: sig["N"].append((i, m3[q], C[i] - m3[q] * s3[q], np.nan, s3[q])); break
# I: Tages-IFVG (Tageskerze = Sitzung), Zustandsautomat wie im Pine-Skript
sH = pd.Series(H).groupby(SES).max(); sL = pd.Series(L).groupby(SES).min(); sesl = sH.index.to_numpy(); first = {s: a for s, a in zip(SES[st_], st_)}
zonen = []
for q in range(2, len(sesl)):
    s_new_i = np.searchsorted(sesl, sesl[q]) + 1
    if s_new_i >= len(sesl): break
    a = first[sesl[s_new_i]]; h0, l0, h2, l2 = sH.iloc[q], sL.iloc[q], sH.iloc[q - 2], sL.iloc[q - 2]
    if l0 > h2 and l0 - h2 >= 1: zonen.append([h2, l0, 1, a])
    if h0 < l2 and l2 - h0 >= 1: zonen.append([h0, l2, -1, a])
for lo, hi, dr, a in zonen:
    j = a; e = min(a + 43201, N); brk = -1
    while j < e:
        if (dr == 1 and C[j] < lo) or (dr == -1 and C[j] > hi): brk = j; break
        j += 1
    if brk < 0: continue
    dr = -dr; j = brk + 1; e = min(j + 43201, N); tap = -1
    while j < e:
        if (dr == 1 and L[j] <= hi) or (dr == -1 and H[j] >= lo): tap = j; break
        j += 1
    if tap < 0 or not (570 <= NM[tap] < 930): continue
    ext = L[tap] if dr == 1 else H[tap]; inv = np.nan
    for k in range(tap, min(tap + 60, N)):
        ext = min(ext, L[k]) if dr == 1 else max(ext, H[k])
        if (dr == 1 and C[k] < lo - 0.5 * (hi - lo) - 5) or (dr == -1 and C[k] > hi + 0.5 * (hi - lo) + 5): break
        if k >= tap + 2 and ((dr == 1 and H[k] < L[k - 2]) or (dr == -1 and L[k] > H[k - 2])): inv = L[k - 2] if dr == 1 else H[k - 2]
        if not np.isnan(inv) and ((dr == 1 and C[k] > inv) or (dr == -1 and C[k] < inv)):
            sl = ext - dr * 0.5
            if 4 <= abs(C[k] - sl) <= 200 and not (960 <= SM[k] < 1080): sig["I"].append((k, dr, sl, np.nan, np.nan))
            break
print("Signale:", {k: len(v) for k, v in sig.items()}, f"({time.time() - t0:.0f}s)", flush=True)

if os.environ.get("CUT"): pd.to_pickle(sig, f"nacht/r252_cut_{os.environ['CUT']}.pkl"); sys.exit(0)
# ---------------- Ausfuehrung je Trade (TradingView-Logik: Einstieg naechste Eroeffnung + 1 Tick, Stop +1 Tick, Limit ohne Schlupf, flat 16:00)
def ausf(i, dd, sl, tp, trail):
    j = i + 1
    if j >= N or SES[j] != SES[i]: return None
    e = O[j] + dd * TICK; best = e; akt = False; s0 = SES[i]
    while j < N:
        if SES[j] != s0 or NM[j] >= 960 and NM[j] < 1080: x = O[j] - dd * TICK; break
        if (dd > 0 and L[j] <= sl) or (dd < 0 and H[j] >= sl): x = (min(O[j], sl) if dd > 0 else max(O[j], sl)) - dd * TICK; break
        if not np.isnan(tp) and ((dd > 0 and H[j] >= tp) or (dd < 0 and L[j] <= tp)): x = tp; break
        if not np.isnan(trail):
            ex = H[j] if dd > 0 else L[j]
            if not akt and (ex - e) * dd >= trail: akt = True
            if akt:
                best = max(best, ex) if dd > 0 else min(best, ex); ns = best - dd * trail
                if (ns - sl) * dd > 0: sl = ns
        j += 1
    return (DT[i + 1], int(NM[i + 1]), dd, ((x - e) * dd * PV - FEE))
NEU = {k: [ausf(*s) for s in v] for k, v in sig.items()}
NEU = {k: [x for x in v if x] for k, v in NEU.items()}

# ---------------- Alter Backtest (r240) je Baustein
exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])
ALT = {"L": trades("L", SL, 1, 0, 0, "L"), "P": trades("P", SP, 1, 0, 0, "P"), "C": [x for x in trades("C", SC, 1, 0, 0, "C") if x[1] not in NW],
       "B": [x for x in gen_B(1) if x[1] not in NW], "I": gen_I(1), "W": EXA["W"], "N": EXA["N3"]}
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
print("\nBaustein | alt: N PF Summe | neu (Pine-Logik): N PF Summe | gleiche Tage | davon gleiche Richtung + Minute | nur alt | nur neu")
for k in "LPCBWNI":
    a = {(x[1]): (x[2], x[4], x[5]) for x in ALT[k]}; n_ = {(x[0]): (x[1], x[2], x[3]) for x in NEU[k]}
    ua = np.array([v[2] for v in a.values()]); un = np.array([v[2] for v in n_.values()])
    both = set(a) & set(n_); same = sum(1 for dt in both if a[dt][0] == n_[dt][0] and a[dt][1] == n_[dt][1])
    print(f"  {k} | {len(a):4d} {pf(ua):.2f} {ua.sum():+8,.0f} | {len(n_):4d} {pf(un):.2f} {un.sum():+8,.0f} | {len(both):4d} | {same:4d} ({same / max(len(both), 1):.0%}) | {len(set(a) - set(n_)):3d} | {len(set(n_) - set(a)):3d}")
    bsp = sorted((set(a) ^ set(n_)) | {dt for dt in both if a[dt][:2] != n_[dt][:2]})[:4]
    for dt in bsp: print(f"      Beispiel {dt}: alt {a.get(dt)} | neu {n_.get(dt)}")
pd.to_pickle({"NEU": NEU, "ALT": ALT}, "nacht/r252_trades.pkl")
print(f"\nLaufzeit {time.time() - t0:.0f}s")
