# Runde 228: "Akkumulation -> Volumenprofil (POC) -> Manipulation (Sweep) -> Durchbruch POC -> Ruecktest POC -> Einstieg" (Instagram).
# Akkumulation: letzte N Kerzen (tf) mit Spanne <= f x Tages-ATR und Netto-Bewegung <= 50 % der Spanne. POC aus 1m-Kerzen der Range (HL-Verteilung).
# Manipulation: innerhalb 12 Kerzen Handel unter Range-Tief (Long) - Extrem merken. Dann Schluss ueber POC (innerhalb 12 Kerzen),
# dann Ruecktest: Tief <= POC und Schluss > POC (bullische Reaktion) innerhalb 12 Kerzen -> Einstieg naechste Minute.
# Stop unter Manipulations-Tief, Ziel Range-Hoch / 2R / 16:00. Spiegelbildlich Short.
# Kontrollen: Level = Range-MITTE statt POC (bringt das Profil etwas?), OHNE Sweep (bringt die Manipulation etwas?), Gegenrichtung.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt, itertools
from r225_vp import profil
d = markt.lade("MNQ").reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["mi"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy()
d = d[d.dt >= "2021-09-01"].reset_index(drop=True)
O, H, L, C, V = (d[c].to_numpy(np.float64) for c in "ohlcv"); MI = d.mi.to_numpy(np.int64); DT = d.dt.to_numpy(); TS = d.t.to_numpy(np.int64)
PER = np.where(DT < "2024-01-01", 0, np.where(DT < "2026-01-01", 1, 2))
rth = (MI >= 570) & (MI < 960); dd = pd.DataFrame({"dt": DT[rth], "h": H[rth], "l": L[rth]}).groupby("dt").agg(h=("h", "max"), l=("l", "min"))
ATRd = (dd.h - dd.l).rolling(14, min_periods=5).mean().shift(); ATR = pd.Series(DT).map(ATRd).to_numpy(np.float64)
@numba.njit
def aus(O, H, L, MI, i, dr, sl, tp):
    e = O[i] + dr * 0.25
    if dr * (e - sl) <= 0: return np.nan
    for j in range(i, len(O)):
        if MI[j] >= 960 and (j == i or MI[j - 1] < 960): return ((O[j] - dr * 0.25) - e) * dr * 2.0 - 2.48
        if (dr == 1 and L[j] <= sl) or (dr == -1 and H[j] >= sl): return ((min(O[j], sl) if dr == 1 else max(O[j], sl)) - dr * 0.25 - e) * dr * 2.0 - 2.48
        if tp > 0 and j > i and ((dr == 1 and H[j] >= tp + 0.25) or (dr == -1 and L[j] <= tp - 0.25)): return (tp - e) * dr * 2.0 - 2.48
    return np.nan
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
rows = []
for tf, N, f, fen in itertools.product((1, 5, 15), (12, 24), (0.15, 0.3), ("RTH", "24h")):
    k_ = TS // (tf * 60); st = np.flatnonzero(np.r_[True, k_[1:] != k_[:-1]]); en = np.r_[st[1:], len(k_)]
    kh, kl, kc, ko = np.maximum.reduceat(H, st), np.minimum.reduceat(L, st), C[en - 1], O[st]; kmi = MI[st]
    res = {}; k = N; letzte = -10 ** 9
    while k < len(st) - 40:
        a = k - N; RH = kh[a:k].max(); RL = kl[a:k].min(); sp = RH - RL; atr = ATR[st[k]]
        if not (atr == atr) or sp > f * atr or sp < 8 or abs(kc[k - 1] - ko[a]) > 0.5 * sp or k - letzte < N or (fen == "RTH" and not (570 <= kmi[k] < 900)):
            k += 1; continue
        poc = profil(H[st[a]:en[k - 1]], L[st[a]:en[k - 1]], V[st[a]:en[k - 1]], 1.0)[0]; mid = (RH + RL) / 2
        for seite in (1, -1):                                     # 1 = Sweep unten -> Long
            for levn, lev in (("POC", poc), ("Range-Mitte", mid)):
                for mitsweep in (True, False):
                    q = k; ext = 1e18 if seite == 1 else -1e18; sw = not mitsweep
                    phase = 0 if mitsweep else 1; ein = -1
                    while q < min(k + 36, len(st) - 1):
                        ext = min(ext, kl[q]) if seite == 1 else max(ext, kh[q])
                        if phase == 0:
                            if (seite == 1 and kl[q] < RL) or (seite == -1 and kh[q] > RH): phase = 1
                        elif phase == 1:
                            if (seite == 1 and kc[q] > lev) or (seite == -1 and kc[q] < lev): phase = 2
                        elif phase == 2:
                            if (seite == 1 and kl[q] <= lev and kc[q] > lev) or (seite == -1 and kh[q] >= lev and kc[q] < lev): ein = en[q]; break
                            if (seite == 1 and kc[q] < lev - 0.5 * sp) or (seite == -1 and kc[q] > lev + 0.5 * sp): break
                        q += 1
                    if ein < 0 or ein >= len(O) or MI[ein] >= 955: continue
                    e = O[ein] + seite * 0.25; sl = ext - seite * 0.5; dist = abs(e - sl)
                    if not (3 <= dist <= 150): continue
                    for zn in ("Range-Ende", "2R", "16:00"):
                        tp = (RH if seite == 1 else RL) if zn == "Range-Ende" else (e + seite * 2 * dist if zn == "2R" else 0.0)
                        if zn == "Range-Ende" and seite * (tp - e) <= 1: continue
                        m_ = aus(O, H, L, MI, ein, seite, sl, tp)
                        g_ = aus(O, H, L, MI, ein, -seite, e + seite * dist, (e - seite * abs(tp - e)) if tp > 0 else 0.0)
                        if m_ == m_ and g_ == g_:
                            res.setdefault((levn, mitsweep, zn), []).append((PER[ein], m_, g_))
        letzte = k; k += N
    for (levn, ms, zn), v in res.items():
        a_ = np.array(v)
        for ri, rn in ((1, "mit"), (2, "gegen")):
            r = dict(TF=f"{tf}m", N=N, Spanne=f"{f} ATR", Fenster=fen, Level=levn, Sweep="ja" if ms else "nein", Ziel=zn, Richtung=rn)
            for p_, nm in enumerate(("21-23", "24-25", "2026")): w = a_[a_[:, 0] == p_, ri]; r[f"N {nm}"] = len(w); r[f"PF {nm}"] = round(pf(w), 2) if len(w) else np.nan
            rows.append(r)
R = pd.DataFrame(rows); R.to_csv("nacht/r228_akk_poc.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
M = R[R["N 21-23"] >= 30]
print("Median-PF (mind. 30 Lern-Trades) je Level x Sweep x Richtung:")
print(M.groupby(["Level", "Sweep", "Richtung"])[["N 21-23", "PF 21-23", "PF 24-25", "PF 2026"]].median().round(2).to_string())
X = M[(M.Richtung == "mit") & (M.Level == "POC") & (M.Sweep == "ja")]
print(f"\nReel-Regel (POC, mit Sweep) - {len(X)} Varianten, davon alle drei Zeitraeume PF > 1,1: {((X['PF 21-23'] > 1.1) & (X['PF 24-25'] > 1.1) & (X['PF 2026'] > 1.1)).sum()}")
print(X.sort_values("PF 21-23", ascending=False).head(12).to_string(index=False))
