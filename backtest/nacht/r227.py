# Runde 227: "4H-Kerzen ohne unteren Docht werden fast immer wieder angelaufen" (Instagram).
# Teil A: Wie oft wird das Tief (Long-Kerze ohne unteren Docht, Eroeffnung = Tief) innerhalb von 4h / 12h / 24h / 5 Tagen erreicht?
#         Kontrolle: bei ALLEN 4H-Kerzen ein Level im GLEICHEN Abstand unter dem Schluss (sonst unfairer Vergleich). Spiegelbildlich ohne oberen Docht.
# Teil B: Strategie: nach Schluss der dochtlosen Kerze auf 5m auf MSS in Richtung des Levels warten (Schluss unter Tief der letzten 5 Kerzen,
#         nachdem ein neues Hoch nach Kerzenschluss gemacht wurde), Einstieg naechste Minute, Stop ueber Hoch seit Kerzenschluss, Ziel = dochtloses Tief,
#         Ausstieg spaetestens nach 24h. Kontrolle: gleiche Regel bei Kerzen MIT Docht (Ziel gleicher Abstand) und Gegenrichtung.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt
d = markt.lade("MNQ").reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); loc = ny.dt.tz_localize(None)
d["lm"] = ((loc - pd.Timestamp("2000-01-01")).dt.total_seconds() // 60).astype(np.int64).to_numpy(); d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy()
d = d[d.dt >= "2021-10-01"].reset_index(drop=True)
O, H, L, C = (d[c].to_numpy(np.float64) for c in "ohlc"); LM = d.lm.to_numpy(np.int64); T_ = d.t.to_numpy(np.int64); DT = d.dt.to_numpy()
PER = np.where(DT < "2024-01-01", 0, np.where(DT < "2026-01-01", 1, 2))
key = (LM - 18 * 60) // 240; st = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); en = np.r_[st[1:], len(key)]
ko, kh, kl, kc = O[st], np.maximum.reduceat(H, st), np.minimum.reduceat(L, st), C[en - 1]
ok = (en - st) >= 180                                           # nur vollstaendige 4H-Kerzen
@numba.njit
def erreicht(H, L, T_, s, lvl, seite, sekunden):
    for j in range(s, len(H)):
        if T_[j] - T_[s] > sekunden: return 0
        if (seite == -1 and L[j] <= lvl) or (seite == 1 and H[j] >= lvl): return 1
    return 0
rows = []
for k in range(len(st)):
    if not ok[k] or en[k] >= len(O): continue
    sp = kh[k] - kl[k]
    if sp < 10: continue
    bull = kc[k] > ko[k]; bear = kc[k] < ko[k]
    unten_docht = (min(ko[k], kc[k]) - kl[k]); oben_docht = (kh[k] - max(ko[k], kc[k]))
    for seite, lvl, dochtlos in ((-1, kl[k], bull and unten_docht <= 0.25), (1, kh[k], bear and oben_docht <= 0.25)):
        if not (bull if seite == -1 else bear): continue
        abst = abs(kc[k] - lvl)
        r = dict(k=k, seite=seite, dochtlos=dochtlos, abst=abst, per=PER[en[k]])
        for nm, sek in (("4h", 4 * 3600), ("12h", 12 * 3600), ("24h", 24 * 3600), ("5T", 5 * 86400)): r[nm] = erreicht(H, L, T_, en[k], kc[k] + seite * abst, seite, sek)
        rows.append(r)
A = pd.DataFrame(rows)
print("Teil A - Anteil, in dem das Kerzen-Ende (Tief bei Long-Kerze / Hoch bei Short-Kerze) wieder erreicht wird:")
A["abst_klasse"] = pd.qcut(A.abst, 4, labels=["Abstand klein", "mittel", "gross", "sehr gross"])
g = A.groupby(["abst_klasse", "dochtlos"])[["4h", "12h", "24h", "5T"]].mean().unstack("dochtlos").round(2)
print(g.to_string()); print(f"\nAnzahl dochtlose Kerzen: {int(A.dochtlos.sum())} von {len(A)} | gesamt ohne Abstands-Einteilung:")
print(A.groupby("dochtlos")[["4h", "12h", "24h", "5T"]].mean().round(2).to_string())
# Teil B
@numba.njit
def strat(O, H, L, C, T_, s, seite, ziel, fuenf_st, fuenf_en, fh, fl, fc, kstart):
    """seite -1: Ziel liegt unten (Short). MSS auf 5m nach Kerzenschluss, max 4h warten; Ausstieg Ziel/Stop/24h."""
    hi = -1e18 if seite == -1 else 1e18; ein = -1
    for q in range(kstart, len(fuenf_st)):
        if T_[fuenf_st[q]] - T_[s] > 4 * 3600: break
        hi = max(hi, fh[q]) if seite == -1 else min(hi, fl[q])
        if q >= kstart + 5:
            ref = 1e18 if seite == -1 else -1e18
            for w in range(q - 5, q): ref = min(ref, fl[w]) if seite == -1 else max(ref, fh[w])
            if (seite == -1 and fc[q] < ref) or (seite == 1 and fc[q] > ref): ein = fuenf_en[q]; break
    if ein < 0 or ein >= len(O): return np.nan, np.nan
    e = O[ein] + seite * 0.25; sl = hi + 0.5 if seite == -1 else hi - 0.5; dist = abs(e - sl)
    if dist < 4 or dist > 200 or (seite == -1 and ziel >= e) or (seite == 1 and ziel <= e): return np.nan, np.nan
    res = np.zeros(2)
    for rr in range(2):
        dr = seite if rr == 0 else -seite; tp = ziel if rr == 0 else e + dr * abs(e - ziel); s2 = sl if rr == 0 else e - dr * dist
        x = np.nan
        for j in range(ein, len(O)):
            if T_[j] - T_[ein] > 24 * 3600: x = O[j] - dr * 0.25; break
            if (dr == 1 and L[j] <= s2) or (dr == -1 and H[j] >= s2): x = (min(O[j], s2) if dr == 1 else max(O[j], s2)) - dr * 0.25; break
            if j > ein and ((dr == 1 and H[j] >= tp + 0.25) or (dr == -1 and L[j] <= tp - 0.25)): x = tp; break
        res[rr] = (x - e) * dr * 2.0 - 2.48
    return res[0], res[1]
k5 = T_ // 300; f_st = np.flatnonzero(np.r_[True, k5[1:] != k5[:-1]]); f_en = np.r_[f_st[1:], len(k5)]
fh, fl, fc = np.maximum.reduceat(H, f_st), np.minimum.reduceat(L, f_st), C[f_en - 1]
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
out = []
for r in A.itertuples():
    k = r.k; s = en[k]; ziel = kc[k] + r.seite * r.abst; ks = np.searchsorted(f_st, s)
    a, b = strat(O, H, L, C, T_, s, r.seite, ziel, f_st, f_en, fh, fl, fc, ks)
    if a == a: out.append((r.dochtlos, r.per, a, b))
B = pd.DataFrame(out, columns=["dochtlos", "per", "mit", "gegen"])
print("\nTeil B - Strategie (5m-MSS, Ziel = Kerzen-Ende, Stop ueber Extrem seit Schluss, max 24h), je 1 Kontrakt:")
for dl, g_ in B.groupby("dochtlos"):
    s_ = "OHNE Docht (Reel)" if dl else "MIT Docht (Kontrolle)"
    for rn in ("mit", "gegen"):
        print(f"  {s_:22s} {rn:5s}: " + " | ".join(f"{nm} N {int((g_.per == p_).sum())} PF {pf(g_[g_.per == p_][rn].to_numpy()):.2f}" for p_, nm in enumerate(("21-23", "24-25", "2026"))) +
              f" | Treffer {(g_[rn] > 0).mean():.0%} Summe {g_[rn].sum():+,.0f} $")
A.to_csv("nacht/r227_dochtlos.csv", index=False)
