# r984: Gold-M5-Angebots-/Nachfragezonen mit/ohne Nachkaufen (Reel DhBMVRdy8Gz). Vorab nacht/r984_vorab.json (Commit bedc027).
# Aufruf: cd backtest && python3 nacht/r984_gold_zonen.py
import glob, numpy as np, pandas as pd, numba
from scipy.stats import ttest_rel
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/histdata/XAUUSD_1m/XAUUSD_1m_20*.parquet"))]).drop_duplicates("t").sort_values("t")
K = K[K.t >= pd.Timestamp("2012-11-01").value // 10**9].reset_index(drop=True)
t, o, h, l, c = (K[x].to_numpy().astype(np.float64) for x in ("t", "o", "h", "l", "c")); t = t.astype(np.int64)
# M5-Kerzen
b5 = t // 300; st = np.flatnonzero(np.r_[True, b5[1:] != b5[:-1]]); en = np.r_[st[1:], len(t)]
O5, C5 = o[st], c[en - 1]; H5 = np.maximum.reduceat(h, st); L5 = np.minimum.reduceat(l, st)
rng5 = pd.Series(H5 - L5).rolling(14).mean().shift(1).to_numpy()          # ATR14 der VORHERIGEN M5-Kerzen
KOST = 0.35

@numba.njit(cache=True)
def handel(o, h, l, c, t, k0, kmax, d, lv, stop, ziel, kost):
    """Limits lv[0..] (in Reihenfolge nah -> fern), gleicher Stop/Ziel. Gibt (Ergebnis in R, gefuellte Teile, Einstiegsminute) zurueck."""
    n = len(lv); gef = np.zeros(n, np.bool_); ein = np.zeros(n); ngef = 0; kein = -1
    for k in range(k0, kmax):
        if k > k0 and t[k] - t[k - 1] > 3600:                               # Datenluecke (Wochenende): vorher raus
            if ngef == 0: return np.nan, 0, -1
            x = c[k - 1]; break
        nah, fern = (h[k], l[k]) if h[k] - o[k] < o[k] - l[k] else (l[k], h[k])
        pts = (o[k], nah, fern, c[k]); prev = o[k]; x = np.nan
        for s in range(4):
            p = pts[s]
            if s == 0:                                                       # Eroeffnung: Luecke durch Limits/Stop
                for j in range(n):
                    if not gef[j] and d * (p - lv[j]) <= 0: gef[j] = True; ein[j] = p; ngef += 1; kein = k if kein < 0 else kein
                if ngef > 0 and d * (p - stop) <= 0: x = p; break
                if ngef > 0 and d * (p - ziel) >= 0: x = p; break
                prev = p; continue
            if d * (p - prev) < 0:                                           # Bewegung gegen die Richtung: Limits, dann Stop
                for j in range(n):
                    if not gef[j] and d * (p - lv[j]) <= 0: gef[j] = True; ein[j] = lv[j]; ngef += 1; kein = k if kein < 0 else kein
                if ngef > 0 and d * (p - stop) <= 0: x = stop; break
            else:
                if ngef > 0 and d * (p - ziel) >= 0: x = ziel; break
            prev = p
        if not np.isnan(x): break
        if ngef > 0 and k >= kein + 1440: x = c[k]; break                   # 24 h nach dem ersten Einstieg
        if ngef == 0 and k >= kmax - 1: return np.nan, 0, -1
    else:
        if ngef == 0: return np.nan, 0, -1
        x = c[kmax - 1]
    pnl = 0.0; risk = 0.0
    for j in range(n):
        if gef[j]: pnl += d * (x - ein[j]) - kost; risk += d * (ein[j] - stop)
    return (pnl / risk if risk > 0 else np.nan), ngef, kein

Z = []
for i in range(17, len(O5) - 1):
    A = rng5[i]
    if not A > 0 or abs(C5[i] - O5[i]) < 1.5 * A: continue
    d = 1 if C5[i] > O5[i] else -1
    js = [j for j in (i - 1, i - 2, i - 3) if (C5[j] - O5[j]) * d < 0]
    if not js: continue
    j = js[0]; hz = H5[j] - L5[j]
    if hz < 0.1 * A or hz > 1.5 * A: continue
    nah, fern = (H5[j], L5[j]) if d == 1 else (L5[j], H5[j])
    if d * (C5[i] - nah) <= 0: continue
    stop = fern - d * 0.25 * A; R1 = d * (nah - stop); k0 = en[i]; kmax = min(k0 + 1440 * 2, len(t))
    # Zone gueltig 24 h: Einstieg nur, wenn die erste Beruehrung innerhalb von 24 h kommt
    jz = np.searchsorted(t, t[k0] + 86400); lim_end = min(jz, len(t))
    r1, n1, k1 = handel(o, h, l, c, t, k0, lim_end + 1440, d, np.array([nah]), stop, nah + d * 2 * R1, KOST)
    if n1 == 0 or k1 >= lim_end: continue
    r3, n3, _ = handel(o, h, l, c, t, k0, lim_end + 1440, d, np.array([nah, (nah + fern) / 2, fern]), stop, nah + d * 2 * R1, KOST)
    # Spiegel: Gegenrichtung ab dem Einstieg (gleiches R, Ziel 2R)
    # (Korrektur vor Auswertung: Spiegel erst zur Eroeffnung der NAECHSTEN Minute, sonst Fuellung vor der Zonenberuehrung = Blick in die Zukunft)
    if k1 + 1 >= len(t): continue
    e = o[k1 + 1]
    rm, nm, _ = handel(o, h, l, c, t, k1 + 1, lim_end + 1440, -d, np.array([e]), e + d * R1, e - d * 2 * R1, KOST)
    Z.append(dict(jahr=pd.Timestamp(int(t[k0]), unit="s").year, d=d, r1=r1, r3=r3, n3=n3, rm=rm))
Z = pd.DataFrame(Z).dropna(subset=["r1"])
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
q(f"r984 - Gold M5-Zonen (HistData 1-Min), Kosten {KOST} $/oz je Teil | Zonen-Trades {len(Z)}")
ok = {"H1": True, "H2": True}; P = None
for zn, (j0, j1) in (("Entwicklung 2013-19", (2013, 2019)), ("Pruefung 2020-26", (2020, 2026))):
    X = Z[(Z.jahr >= j0) & (Z.jahr <= j1)]; Xm = X.dropna(subset=["rm"])
    q(f"\n{zn}: n {len(X)} ({len(X) / (j1 - j0 + 1):.0f}/Jahr)")
    q(f"  H1 einzeln, Ziel 2R:      PF {pf(X.r1.values):.2f} | {X.r1.mean():+.3f} R/Trade | Treffer {(X.r1 > 0).mean():.0%}")
    q(f"  H2 Nachkaufen 3 Teile:    PF {pf(X.r3.values):.2f} | {X.r3.mean():+.3f} R (Gesamtrisiko) | Teile gefuellt im Schnitt {X.n3.mean():.2f}")
    q(f"  Kontrolle gespiegelt (H1): PF {pf(Xm.rm.values):.2f} | {Xm.rm.mean():+.3f} R | echt - gespiegelt {(Xm.r1 - Xm.rm).mean():+.3f} R")
    ok["H1"] &= pf(X.r1.values) > 1.1; ok["H2"] &= pf(X.r3.values) > 1.1
    if j0 == 2020: P = ttest_rel(Xm.r1, Xm.rm, alternative="greater").pvalue
q(f"\nH1: {'BESTANDEN' if ok['H1'] and P < 0.025 else 'nicht bestanden'} (PF > 1,1 beide Zeitraeume: {ok['H1']}, echt > gespiegelt p {P:.3f}) | H2: {'BESTANDEN' if ok['H2'] else 'nicht bestanden'}")
open("nacht/r984_log.txt", "w").write("\n".join(LOG) + "\n")
