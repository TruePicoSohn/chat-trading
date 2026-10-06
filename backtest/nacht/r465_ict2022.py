# Runde 465 (Nutzer: ICT 2022 Mentorship Lernbuch): ICT-2022-KERNMODELL mechanisch auf 5 Jahren echter MNQ-1-Min (2021-09..2026-09).
#   Kapitel 25: Liquidity Run -> Displacement + MSS -> FVG in Premium/Discount -> gegenueberliegende Liquiditaet; Zeit = Killzones (Kap. 7/21/30).
#   1) Liquiditaet (SSL fuer Long / BSL fuer Short): Vortagestief/-hoch | Nachttief/-hoch (18:00-09:29) | 60-Min-Tief/-Hoch vor der Killzone. Sweep = Kurs 1 Tick darunter/darueber.
#   2) binnen W Min nach dem Sweep: MSS = 1-Min-Schluss ueber dem hoechsten Hoch seit dem Sweep-Beginn-Swing (letztes 3-Kerzen-Swinghoch vor dem Sweep),
#      mit Displacement (Kerzenkoerper >= d x ATR14) UND bullischem FVG (Tief[0] > Hoch[2]) in den letzten 3 Kerzen.
#   3) Einstieg Limit am FVG-Rand (oberer Rand) oder FVG-Mitte (CE), gueltig 30 Min; nur im Discount: Einstieg unter 50 % der Range Sweep-Tief..MSS-Hoch.
#   4) Stop = Sweep-Extrem - 1 Tick; Ziel = 2R | 3R | gegenueberliegende Liquiditaet (Nacht-/Vortageshoch); Ausstieg spaetestens 15:55 (NY-Killzones) bzw. Killzone-Ende+3h.
#   Killzones NY: London 02:00-05:00, NY AM 08:30-11:00, NY PM 13:30-15:00. Kosten 0,5 Pkt, Limit 1 Tick durch, Stop +1 Tick. Lernen 2/3 / Test 1/3.
#   FIX: FVG muss NACH der Sweep-Kerze liegen (vorher Endlosschleife, wenn FVG-Kerze <= Sweep-Kerze).
#   Kontrolle: identisch, aber OHNE Sweep-Bedingung (MSS+FVG irgendwo in der Killzone) -> zeigt, ob der Liquiditaets-Teil etwas bringt.
import sys, itertools; _s = open("nacht/r448_genetik_5jahre.py").read(); exec(_s[:_s.rindex('\nif __name__')])
@numba.njit
def ict(O, H, L, C, tag, tod, atr, refL, refH, opL, opH, kz0, kz1, W, dmin, ein, ziel, ohne_sweep, richt):
    n = len(O); res = np.empty(n); rt = np.empty(n, np.int64); q = 0
    i = 2
    while i < n - 2:
        if tod[i] < kz0 or tod[i] >= kz1 or atr[i] <= 0: i += 1; continue
        d = richt
        # Sweep?
        if ohne_sweep == 0:
            if d == 1 and not (L[i] <= refL[i] - TK): i += 1; continue
            if d == -1 and not (H[i] >= refH[i] + TK): i += 1; continue
        ext = L[i] if d == 1 else H[i]
        # Struktur-Level: letztes 3-Kerzen-Swing vor i (bis 30 Kerzen zurueck)
        lev = np.nan
        for j in range(i - 2, max(i - 30, 2), -1):
            if tag[j] != tag[i]: break
            if d == 1 and H[j] > H[j - 1] and H[j] > H[j + 1]: lev = H[j]; break
            if d == -1 and L[j] < L[j - 1] and L[j] < L[j + 1]: lev = L[j]; break
        if np.isnan(lev): i += 1; continue
        gef = -1
        for j in range(i + 1, min(i + W, n - 2)):
            if tag[j] != tag[i]: break
            ext = min(ext, L[j]) if d == 1 else max(ext, H[j])
            if (d == 1 and C[j] > lev) or (d == -1 and C[j] < lev):
                if abs(C[j] - O[j]) >= dmin * atr[j]:
                    for k in range(j, max(j - 3, i), -1):
                        if (d == 1 and L[k] > H[k - 2]) or (d == -1 and H[k] < L[k - 2]):
                            gef = k; break
                break
        if gef < 0: i += 1; continue
        fo = L[gef] if d == 1 else H[gef]; fu = H[gef - 2] if d == 1 else L[gef - 2]          # FVG-Raender: fo = naher Rand (Einstieg zuerst), fu = ferner Rand
        lim = fo if ein == 0 else (fo + fu) / 2
        hoch = -1e18
        for k in range(i, gef + 1): hoch = max(hoch, H[k]) if d == 1 else max(hoch, -L[k])
        top = hoch if d == 1 else -hoch
        mitte = (ext + top) / 2
        if (d == 1 and lim > mitte) or (d == -1 and lim < mitte): i = max(gef, i) + 1; continue       # nur Discount/Premium
        st = ext - d * TK; r = (lim - st) * d
        if r <= 2 * TK: i = max(gef, i) + 1; continue
        zi = lim + d * ziel * r if ziel > 0 else (opH[gef] if d == 1 else opL[gef])
        if (zi - lim) * d <= r * 0.5: i = max(gef, i) + 1; continue
        pos = 0; e = 0.0; j = gef + 1; ende = -1
        while j < n - 1 and tag[j] == tag[i] and j <= gef + 30:
            if (d == 1 and L[j] <= lim - TK) or (d == -1 and H[j] >= lim + TK):
                pos = d; e = min(O[j], lim) if d == 1 else max(O[j], lim)
                if (d == 1 and L[j] <= st) or (d == -1 and H[j] >= st): res[q] = (st - d * TK - e) * d - 0.5; rt[q] = tag[j]; q += 1; pos = 0; ende = j
                break
            j += 1
        if pos != 0:
            k = j + 1
            while k < n - 1:
                if (d == 1 and L[k] <= st) or (d == -1 and H[k] >= st):
                    x = (min(O[k], st) if d == 1 else max(O[k], st)) - d * TK; res[q] = (x - e) * d - 0.5; rt[q] = tag[k]; q += 1; break
                if (d == 1 and H[k] >= zi + TK) or (d == -1 and L[k] <= zi - TK):
                    res[q] = (zi - e) * d - 0.5; rt[q] = tag[k]; q += 1; break
                if tod[k] >= 955 or tag[k + 1] != tag[k]:
                    res[q] = (C[k] - d * TK - e) * d - 0.5; rt[q] = tag[k]; q += 1; break
                k += 1
            ende = k
        # max. 1 Setup je Killzone und Richtung
        while i < n - 1 and tag[i + 1] == tag[gef] and tod[i] < kz1: i += 1
        i += 1
    return res[:q] * 2.0, rt[:q]
if __name__ == "__main__":
    pd.set_option("display.width", 250); B, t, DATEN = lade5(); tag = B["tag"]; tod = B["tod"]; O, H, L, C = B["O"], B["H"], B["L"], B["C"]
    tr_ = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); atr = np.nan_to_num(rolling_tag(tr_, 14, "mean", tag))
    nacht = tod < 570
    nH = pd.Series(np.where(nacht, H, np.nan)).groupby(tag).cummax().to_numpy(); nL = pd.Series(np.where(nacht, L, np.nan)).groupby(tag).cummin().to_numpy()
    nH = pd.Series(nH).groupby(tag).ffill().to_numpy(); nL = pd.Series(nL).groupby(tag).ffill().to_numpy()
    dh = pd.Series(H).groupby(tag).max(); dl = pd.Series(L).groupby(tag).min(); vH = dh.shift(1).reindex(tag).to_numpy(); vL = dl.shift(1).reindex(tag).to_numpy()
    h60 = rolling_tag(H, 60, "max", tag); l60 = rolling_tag(L, 60, "min", tag); h60 = np.r_[np.nan, h60[:-1]]; l60 = np.r_[np.nan, l60[:-1]]
    REF = {"Vortag": (vL, vH), "Nacht": (nL, nH), "60-Min": (l60, h60)}
    KZ = {"London 02-05": (120, 300), "NY AM 08:30-11": (510, 660), "NY PM 13:30-15": (810, 900)}
    tage = np.unique(tag); gL = tage[int(len(tage) * 2 / 3)]; rows = []
    for (rn, (rL, rH)), (kn, (k0, k1)), W, dmin, ein, ziel, ohne in itertools.product(REF.items(), KZ.items(), (10, 30), (0.0, 1.0), (0, 1), (2.0, 3.0, 0.0), (0, 1)):
        if ohne == 1 and rn != "Vortag": continue
        vs = []; ts = []
        for d in (1, -1):
            v, r_ = ict(O, H, L, C, tag, tod, atr, np.nan_to_num(rL, nan=-1e9), np.nan_to_num(rH, nan=1e9), np.nan_to_num(nL, nan=-1e9), np.nan_to_num(nH, nan=1e9), k0, k1, W, dmin, ein, ziel, ohne, d)
            vs.append(v); ts.append(r_)
        v = np.concatenate(vs); r_ = np.concatenate(ts)
        if len(v) < 40: continue
        jj = np.array([DATEN[q][2:6] for q in r_])
        rows.append(("OHNE Sweep (Kontrolle)" if ohne else rn, kn, W, dmin, "FVG-Rand" if ein == 0 else "FVG-Mitte", f"{ziel:g}R" if ziel else "Gegen-Liquiditaet", len(v), len(v) / len(tage), (v > 0).mean(), pf(v[r_ < gL]), pf(v[r_ >= gL]), pf(v), v.mean(),
                     min(pf(v[jj == y]) for y in set(jj) if (jj == y).sum() >= 8)))
    R = pd.DataFrame(rows, columns=["Liquiditaet", "Killzone", "MSS_binnen", "Displacement_ATR", "Einstieg", "Ziel", "Trades", "je_Tag", "WR", "PF_Lernen", "PF_Test", "PF_ges", "USD_je_Trade", "schlechtestes_Jahr"])
    R.to_csv("nacht/r465_ict.csv", index=False)
    print(f"{len(R)} Varianten | Lernen bis {DATEN[gL][2:12]}")
    print(R.groupby(["Liquiditaet", "Killzone"])[["PF_Lernen", "PF_Test", "je_Tag"]].median().round(2).to_string())
    f = R[(R.PF_Lernen >= 1.2) & (R.Liquiditaet != "OHNE Sweep (Kontrolle)")]
    print(f"\nLernen PF >= 1,2: {len(f)} | davon Test > 1: {(f.PF_Test > 1).mean() if len(f) else 0:.0%}, Test >= 1,2: {(f.PF_Test >= 1.2).sum()}")
    print(R.sort_values("PF_Lernen", ascending=False).head(15).round(2).to_string(index=False))
