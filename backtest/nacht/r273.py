# Runde 273 (KORRIGIERT: bei Limit-Fuellung zaehlt das Ziel erst ab der naechsten Minute): IMPULS-SCALPING MNQ - schnelle Impulskerze (1m) -> sofort mit (oder Fade = Kontrolle) kurz scalpen. 1m-Kerzen 10/2021-09/2026.
# Impuls: Koerper >= k x ATR14(1m) (k 1,5 / 2 / 3); Volumen je Punkt Spanne "duenn" (< Median der letzten 100 Impulse), "dick" oder alle; optional Schluss im aeussersten Fuenftel.
# Einstieg naechste Minute (Eroeffnung + 1 Tick) oder Limit an der Kerzenmitte (5 Min gueltig). Ziel 8/16/32 Ticks, Stop 8/16/32 Ticks, Zeitstopp 1/3/10 Min.
# Konservativ: Stop vor Ziel in derselben Minute; Ziel nur bei Durchhandeln. Fenster RTH 09:30-15:55 oder 24h. Filter keiner / Trend-Score>=3 in Richtung.
# Kosten A: 2,48 $ je Runde + 1 Tick je Seite (Plan-Standard) | Kosten B: 0 (brutto). Kontrollen: gegen (Fade), Muenze. Lernen 21-23 | Pruefen 24-25 | Test 2026.
import sys, itertools, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt
from numba import prange
t0 = time.time(); TICK = 0.25
d = markt.lade("MNQ").reset_index(drop=True); T = d.t.to_numpy(np.int64); O, H, L, C, V = (d[x].to_numpy(np.float64) for x in "ohlcv"); N = len(T)
ny = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York"); NM = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64)
SES = d.tag.to_numpy().astype(np.int64); J = ny.year.to_numpy(); PER = np.where(J <= 2023, 0, np.where(J <= 2025, 1, 2)).astype(np.int64)
tr = np.maximum(H - L, np.maximum(np.abs(H - np.r_[C[0], C[:-1]]), np.abs(L - np.r_[C[0], C[:-1]]))); ATR = pd.Series(tr).rolling(14).mean().shift(1).to_numpy()
from trend5 import trend_minute
TT = trend_minute("MNQ").reindex(T + 60).fillna(0).to_numpy()
body = C - O; rg = np.maximum(H - L, TICK); dichte = V / rg
@numba.njit(parallel=True)
def sim(sig, dr, lim, O, H, L, C, SES, NM, PER, ZIEL, STOP, ZEIT, flips, kost, tick):
    nk = len(ZIEL) * len(STOP) * len(ZEIT) * flips.shape[0]; out = np.zeros((nk, 3, 3)); n = len(C)
    for q in prange(nk):
        fi = q // (len(ZIEL) * len(STOP) * len(ZEIT)); r_ = q % (len(ZIEL) * len(STOP) * len(ZEIT))
        zt = ZIEL[r_ // (len(STOP) * len(ZEIT))] * tick; sp = STOP[(r_ // len(ZEIT)) % len(STOP)] * tick; tm = ZEIT[r_ % len(ZEIT)]; frei = 0
        for z in range(len(sig)):
            i = sig[z] + 1
            if i >= n - 12 or i < frei or SES[i] != SES[i - 1]: continue
            dd = dr[z] * flips[fi, z]; f = -1; px = 0.0
            if lim[z] != lim[z]: f = i; px = O[i] + dd * tick
            else:
                for k in range(i, i + 5):
                    if (dd > 0 and L[k] < lim[z] - tick / 2) or (dd < 0 and H[k] > lim[z] + tick / 2): f = k; px = min(lim[z], O[k]) if dd > 0 else max(lim[z], O[k]); break
            if f < 0: continue
            st = px - dd * sp; tp = px + dd * zt; aus = np.nan; k = f
            while True:
                if (dd > 0 and L[k] <= st) or (dd < 0 and H[k] >= st): aus = (min(O[k], st) if dd > 0 else max(O[k], st)) - dd * tick if k > f else st - dd * tick; break
                if (k > f or lim[z] != lim[z]) and ((dd > 0 and H[k] >= tp + tick) or (dd < 0 and L[k] <= tp - tick)): aus = tp; break      # Limit-Fuellung: Ziel erst ab der naechsten Minute (Hoch kann vor der Fuellung liegen)
                if k - f + 1 >= tm or k + 1 >= n or SES[k + 1] != SES[f]: aus = C[k] - dd * tick; break
                k += 1
            r = dd * (aus - px) * 2.0 - kost; p = PER[f]
            if r > 0: out[q, p, 0] += r
            else: out[q, p, 1] -= r
            out[q, p, 2] += 1
            frei = k + 1
    return out
ZIEL = np.array([8, 16, 32], np.int64); STOP = np.array([8, 16, 32], np.int64); ZEIT = np.array([1, 3, 10], np.int64)
rng = np.random.default_rng(12); rows = []
for kk, vol, ext, fen, filt, ein in itertools.product((1.5, 2.0, 3.0), ("duenn", "dick", "alle"), (False, True), ("RTH", "24h"), ("keiner", "Trend"), ("sofort", "Limit Mitte")):
    m = np.abs(body) >= kk * ATR
    if ext: m &= np.where(body > 0, C >= H - 0.2 * rg, C <= L + 0.2 * rg)
    if fen == "RTH": m &= (NM >= 570) & (NM < 955)
    idx = np.flatnonzero(m)
    if vol != "alle":
        ref = pd.Series(dichte[idx]).shift(1).rolling(100, min_periods=30).median().to_numpy()
        idx = idx[(dichte[idx] < ref) if vol == "duenn" else (dichte[idx] >= ref)]
    dr = np.sign(body[idx]).astype(np.int64)
    if filt == "Trend": k_ = (np.sign(TT[idx]) == dr) & (np.abs(TT[idx]) >= 3); idx, dr = idx[k_], dr[k_]
    if len(idx) < 200: continue
    lim = (H[idx] + L[idx]) / 2 if ein == "Limit Mitte" else np.full(len(idx), np.nan)
    flips = np.vstack([np.ones(len(idx), np.int64), -np.ones(len(idx), np.int64), rng.choice(np.array([-1, 1]), len(idx))])
    for kost_n, kost in (("A", 2.48 + 0.0), ("B brutto", 0.0)):
        out = sim(idx.astype(np.int64), dr, lim, O, H, L, C, SES, NM, PER, ZIEL, STOP, ZEIT, flips, kost, TICK)
        for q in range(out.shape[0]):
            fi = q // 27; r_ = q % 27; a = out[q]
            z = dict(Impuls_k=kk, Volumen=vol, Schluss_am_Extrem=ext, Fenster=fen, Filter=filt, Einstieg=ein, Kosten=kost_n,
                     Ziel_Ticks=int(ZIEL[r_ // 9]), Stop_Ticks=int(STOP[(r_ // 3) % 3]), Zeit_Min=int(ZEIT[r_ % 3]), Modus=["mit", "Fade", "Muenze"][fi], Signale_je_Tag=round(len(idx) / 1250, 1))
            for p_, lab in enumerate("LPT"): z[f"N_{lab}"] = int(a[p_, 2]); z[f"PF_{lab}"] = a[p_, 0] / max(a[p_, 1], 1e-9)
            z["N"] = int(a[:, 2].sum()); z["PF"] = a[:, 0].sum() / max(a[:, 1].sum(), 1e-9); z["Summe$"] = a[:, 0].sum() - a[:, 1].sum(); rows.append(z)
print(f"fertig {time.time() - t0:.0f}s", flush=True)
R = pd.DataFrame(rows); R["besteht"] = (R.PF_L > 1) & (R.PF_P > 1) & (R.PF_T > 1) & (R.N_L >= 100) & (R.N_P >= 60) & (R.N_T >= 30)
R.to_csv("nacht/r273_impuls_scalp.csv.gz", index=False, float_format="%.3f")
pd.set_option("display.width", 250)
for kn in ("A", "B brutto"):
    X = R[R.Kosten == kn]; print(f"\n##### Kosten {kn}: {len(X[X.Modus == 'mit'])} Varianten je Modus")
    print(X.groupby("Modus").agg(bestanden=("besteht", "mean"), Median_PF=("PF", "median"), bester_PF=("PF", "max")).round(3).to_string())
    for dim in ("Impuls_k", "Volumen", "Einstieg", "Zeit_Min", "Ziel_Ticks", "Filter"):
        print(f"  Median-PF nach {dim}:", X[X.Modus == "mit"].groupby(dim).PF.median().round(3).to_dict(), "| Fade:", X[X.Modus == "Fade"].groupby(dim).PF.median().round(3).to_dict())
    for mod in ("mit", "Fade", "Muenze"):
        y = X[(X.Modus == mod) & (X.N_T >= 30)].copy(); y["s"] = np.minimum(y.PF_L, y.PF_P); y = y.sort_values("s", ascending=False).head(20)
        print(f"  Auswahl-Test {mod}: Top-20 nach Lernen+Pruefen -> PF 2026 Median {y.PF_T.median():.2f} ({(y.PF_T > 1).mean():.0%} > 1)")
Y = R[(R.Kosten == "A") & (R.Modus == "mit") & R.besteht].sort_values("PF", ascending=False)
print(f"\nBestehen mit Kosten (mit): {len(Y)}"); print(Y.head(12)[["Impuls_k", "Volumen", "Schluss_am_Extrem", "Fenster", "Filter", "Einstieg", "Ziel_Ticks", "Stop_Ticks", "Zeit_Min", "N", "PF_L", "PF_P", "PF_T", "Signale_je_Tag"]].round(2).to_string(index=False))
