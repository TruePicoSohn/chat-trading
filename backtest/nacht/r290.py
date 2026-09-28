# Runde 290: Support/Resistance als ZIEL auf GOLD - Gold-Bot-Baustein F (ORB-Fehlausbruch 08:20-08:50 ausfaden, Trend-Score >= 3, Limit an der 5m-Kerzenmitte 60 Min,
# Stop 2 x ATR14(5m), sonst kein Ziel, raus 13:30). Zusaetzlich F ohne Trendfilter (mehr Trades, gleiche Frage).
# Levels (vor dem Einstieg bekannt): Vortag (08:20-13:30) Hoch/Tief/Schluss, Uebernacht (18:00-08:20) Hoch/Tief, 60m-Swings (Pivot 5/5), runde 10-$-Marken.
# Varianten wie r289: kein Ziel | ganz raus am 1. Level (Mindestabstand 0,5/1/2 x Stop) | halb raus | ganz raus am 2. Level. 1 Mikro je halbe Position -> 2 Mikro.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
from trend5 import trend_minute
TICK, PV = 0.1, 10.0
d = markt.lade("MGC").reset_index(drop=True); T = d.t.to_numpy(); ts = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York")
NM = (ts.hour * 60 + ts.minute).to_numpy(); TAG = d.tag.to_numpy(); O, H, L, C = (d[x].to_numpy() for x in "ohlc"); N = len(d)
TT = trend_minute("MGC").reindex(T + 60).fillna(0).to_numpy()
k5 = T // 300; B = pd.DataFrame({"k": k5, "h": H, "l": L, "c": C, "i": np.arange(N)}).groupby("k").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), il=("i", "last"))
tr5 = np.maximum(B.h - B.l, np.maximum(abs(B.h - B.c.shift()), abs(B.l - B.c.shift()))); B["atr"] = tr5.rolling(14).mean()
h60 = d.assign(k=T // 3600).groupby("k").agg(h=("h", "max"), l=("l", "min"), last=("t", "last")); ph, pl, pe = h60.h.to_numpy(), h60.l.to_numpy(), h60["last"].to_numpy()
sw = []
for j in range(5, len(h60) - 5):
    if ph[j] == ph[j - 5:j + 6].max(): sw.append((pe[j + 5] + 60, ph[j]))
    if pl[j] == pl[j - 5:j + 6].min(): sw.append((pe[j + 5] + 60, pl[j]))
sw = np.array(sorted(sw)); SWT, SWP = sw[:, 0], sw[:, 1]
st_idx = {t: i for t, i in zip(*np.unique(TAG, return_index=True))}; tage = sorted(st_idx); grenzen = dict(zip(tage, list(np.array([st_idx[t] for t in tage[1:]])) + [N]))
B5 = B.set_index("il")
trades = {"F mit Trend": [], "F ohne Filter": []}; vorher = None
for t in tages if False else tage:
    idx = np.arange(st_idx[t], grenzen[t]); nm = NM[idx]
    rth = idx[(nm >= 500) & (nm < 810)]; box = idx[(nm >= 500) & (nm < 530)]; over = idx[(nm >= 1080) | (nm < 500)]
    if len(rth) < 200 or len(box) < 20 or len(over) < 100: vorher = None; continue
    if vorher is not None:
        fH, fL = H[box].max(), L[box].min(); sig = None
        for i in rth:
            if (NM[i] + 1) % 5 == 0 and 530 <= NM[i] + 1 < 800 and i in B5.index:
                b = B5.loc[i]
                if b.h > fH and b.c < fH: sig = (i, -1, b); break
                if b.l < fL and b.c > fL: sig = (i, 1, b); break
        if sig is not None and sig[2].atr == sig[2].atr:
            i, dd, b = sig; mid = (b.h + b.l) / 2; dist = max(2 * b.atr, 8 * TICK); f = -1
            for q in range(i + 1, min(i + 61, grenzen[t])):
                if NM[q] >= 810: break
                if (dd == 1 and L[q] < mid - TICK / 2) or (dd == -1 and H[q] > mid + TICK / 2): f = q; break
            if f > 0:
                px = min(mid, O[f]) if dd == 1 else max(mid, O[f])
                k0 = np.searchsorted(SWT, T[f], side="right")
                lv = np.array([*vorher, H[over].max(), L[over].min(), *SWP[max(0, k0 - 60):k0], *[np.floor(px / 10) * 10 + 10 * q for q in range(-8, 9)]])
                z = (str(ts[f])[:10], f, dd, px, dist, lv)
                trades["F ohne Filter"].append(z)
                if np.sign(TT[i]) == dd and abs(TT[i]) >= 3: trades["F mit Trend"].append(z)
    vorher = (H[rth].max(), L[rth].min(), C[rth[-1]])
def lauf(tl, art, mind):
    out = []
    for dt, e, dd, px, dist, lv in tl:
        st = px - dd * dist; ziele = np.sort((lv - px) * dd); ziele = ziele[ziele >= mind * dist]
        z1 = np.nan
        if art in ("1. Level", "halb") and len(ziele): z1 = px + dd * ziele[0]
        if art == "2. Level" and len(ziele) > 1: z1 = px + dd * ziele[1]
        q = 2; gew = 0.0; k = e; t0 = TAG[e]; halb = False
        while True:
            if (dd == 1 and L[k] <= st) or (dd == -1 and H[k] >= st): gew += q * (dd * ((st if k == e else (min(O[k], st) if dd == 1 else max(O[k], st))) - dd * TICK - px)); break
            if z1 == z1 and k > e and not halb and ((dd == 1 and H[k] >= z1 + TICK) or (dd == -1 and L[k] <= z1 - TICK)):
                if art == "halb": gew += dd * (z1 - px); q = 1; halb = True
                else: gew += 2 * dd * (z1 - px); q = 0; break
            if k + 1 >= N or TAG[k + 1] != t0 or NM[k + 1] >= 810: gew += q * (dd * (C[k] - dd * TICK - px)); break
            k += 1
        out.append((dt, gew * PV - 2 * 2.48))
    return pd.DataFrame(out, columns=["dt", "usd"])
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
for nm_, tl in trades.items():
    print(f"\n=== {nm_}: {len(tl)} Trades (2 Mikro)\nVariante | PF 21-23 | PF 24-25 | PF 2026 | Summe | Treffer | max. Rueckgang")
    for art, mind in (("keins", 0), ("1. Level", 0.5), ("1. Level", 1), ("1. Level", 2), ("halb", 0.5), ("halb", 1), ("halb", 2), ("2. Level", 0.5), ("2. Level", 1)):
        X = lauf(tl, art, mind); v = X.usd; eq = v.cumsum()
        s = [pf(v[X.dt < "2024"].to_numpy()), pf(v[(X.dt >= "2024") & (X.dt < "2026")].to_numpy()), pf(v[X.dt >= "2026"].to_numpy())]
        print(f"  {art:9s} ab {mind:3.1f}R | {s[0]:.2f} | {s[1]:.2f} | {s[2]:.2f} | {v.sum():+8,.0f} $ | {(v > 0).mean():.0%} | {(eq - eq.cummax()).min():7,.0f} $")
