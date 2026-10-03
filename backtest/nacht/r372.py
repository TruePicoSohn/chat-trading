# Runde 372: Erkenntnisse aus Renko (r367-r371) auf TICK- und MINUTEN-Charts, alle Sitzungen, durch und quer. Nur MNQ-Ticks, Lucid-Kosten.
# Charts: Tick 250/500/1000/1500/2000/3000 (Anzahl Abschluesse je Kerze), Minuten 1/2/3/5/10.
# Struktur: Zickzack auf Kerzen (Swing bestaetigt, wenn Schluss >= zz x ATR(14) vom Extrem entfernt), Trend = Bruch des letzten Swings (BOS) bis CHoCH.
# Einstieg: erster Gegenkerzen-Schluss im Trend = Ruecksetzer beginnt -> LIMIT: em 0 = 1 Tick unter Schluss | em 1 = 38,2 % / 50 % Retracement der Bewegung (Swing-Tief -> Hoch).
# Ziel z x ATR (Limit) oder 0 = Test des Hochs; Stop 1 Tick unter Swing-Tief; raus beim CHoCH. Orders erst NACH Kerzenschluss aktiv (keine Vorausschau).
# Merkmale je Trade wie r370 (Tempo = Abschluesse je 5 min, fuer alle Charts gleich) -> Filter/Modelle in r372e.
import sys, glob, os, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r370.py").read().split("\nif __name__ == ")[0].split("BOX = (")[0])
@numba.njit
def kerzen(px, ts, art, n):
    m = len(px); I = np.empty(m, np.int64); O = np.empty(m); H = np.empty(m); L = np.empty(m); C = np.empty(m); k = 0; o = px[0]; h = px[0]; l = px[0]; cnt = 0
    for i in range(m):
        p = px[i]; h = max(h, p); l = min(l, p); cnt += 1
        ende = (cnt >= n) if art == 0 else (i == m - 1 or ts[i + 1] // (n * 60000) != ts[i] // (n * 60000))
        if ende:
            I[k] = i; O[k] = o; H[k] = h; L[k] = l; C[k] = p; k += 1; cnt = 0
            if i + 1 < m: o = px[i + 1]; h = px[i + 1]; l = px[i + 1]
    return I[:k], O[:k], H[:k], L[:k], C[:k]
@numba.njit
def ksys(px, ts, I, O, H, L, C, zz, em, rr, z, richt, ft, t_ende):
    nb = len(I); out = np.empty((nb + 5, 14)); k = 0; f = ft * TK
    trend = 0; prev = 0; pos = 0; tr_e = 0; e = 0.0; stp = 0.0; tgt = 0.0; lim = np.nan; ld = 0; ref = 0.0; j = 0; atr = np.nan; atr_a = 0.0
    hoch = -1e18; tief = 1e18; sh = np.nan; sl_ = np.nan; alter = 0; npb = 0; ia = 0; i_in = 0; fa = 0.0; fn = 0.0; fb = 0.0; fr = 0.0; fe = 0.0
    ring = np.zeros(30, np.int64); nring = 0
    for i in range(len(px)):
        p = px[i]
        if pos != 0:
            ex = np.nan; a_ = 0
            if (pos == 1 and p <= stp) or (pos == -1 and p >= stp): ex = (min(p, stp) if pos == 1 else max(p, stp)) - pos * TK; a_ = 2
            elif (pos == 1 and p >= tgt + f) or (pos == -1 and p <= tgt - f): ex = tgt; a_ = 1
            elif ts[i] >= t_ende: ex = p - pos * TK; a_ = 4
            if a_ > 0:
                out[k, 0] = (ex - e) * pos; out[k, 1] = i_in; out[k, 2] = i; out[k, 3] = ia; out[k, 4] = e; out[k, 5] = ex; out[k, 6] = pos; out[k, 7] = a_
                out[k, 8] = fa; out[k, 9] = fn; out[k, 10] = fb; out[k, 11] = fr; out[k, 12] = fe; out[k, 13] = atr_a; k += 1; pos = 0
        elif not np.isnan(lim) and ts[i] < t_ende:
            if (ld == 1 and p <= lim - f) or (ld == -1 and p >= lim + f):
                tr_e = ld; pos = ld * richt; e = lim; i_in = i; lim = np.nan
                sw = (sl_ - TK) if ld == 1 else (sh + TK); dist = max((e - sw) * ld, 2 * TK); stp = e - pos * dist
                if z > 0: tgt = e + pos * max(np.round(z * atr_a / TK) * TK, 2 * TK)
                else: tgt = e + pos * max((ref - e) * ld, 2 * TK)
        if ts[i] >= t_ende: break
        while j < nb and I[j] == i:
            tr_ = H[j] - L[j]
            if j > 0: tr_ = max(tr_, max(abs(H[j] - C[j - 1]), abs(L[j] - C[j - 1])))
            atr = tr_ if np.isnan(atr) else atr + (tr_ - atr) / 14.0
            d = 1 if C[j] > O[j] else (-1 if C[j] < O[j] else 0)
            if d != 0: ring[nring % 30] = d; nring += 1
            hoch = max(hoch, H[j]); tief = min(tief, L[j])
            if j >= 14:
                if C[j] <= hoch - zz * atr and (np.isnan(sh) or hoch != sh): sh = hoch; tief = L[j]
                if C[j] >= tief + zz * atr and (np.isnan(sl_) or tief != sl_): sl_ = tief; hoch = H[j]
            alt = trend
            if not np.isnan(sh) and C[j] > sh: trend = 1
            if not np.isnan(sl_) and C[j] < sl_: trend = -1
            if trend != alt: alter = 0; npb = 0
            else: alter += 1
            if pos != 0 and trend != tr_e:
                ex = p - pos * TK
                out[k, 0] = (ex - e) * pos; out[k, 1] = i_in; out[k, 2] = i; out[k, 3] = ia; out[k, 4] = e; out[k, 5] = ex; out[k, 6] = pos; out[k, 7] = 3
                out[k, 8] = fa; out[k, 9] = fn; out[k, 10] = fb; out[k, 11] = fr; out[k, 12] = fe; out[k, 13] = atr_a; k += 1; pos = 0
            if pos == 0 and d != 0:
                if d == trend or trend == 0: lim = np.nan
                elif d == -trend and prev == trend and not np.isnan(atr) and not (np.isnan(sl_) if trend == 1 else np.isnan(sh)):
                    npb += 1; ref = hoch if trend == 1 else tief; lo_leg = sl_ if trend == 1 else sh
                    lim = (C[j] - trend * TK) if em == 0 else (ref - trend * rr * abs(ref - lo_leg))
                    if (trend == 1 and lim >= p) or (trend == -1 and lim <= p): lim = p - trend * TK
                    lim = np.round(lim / TK) * TK; ld = trend; ia = i; atr_a = atr
                    m_ = min(nring, 14); up = 0
                    for q in range(m_): up += ring[(nring - 1 - q) % 30] == 1
                    m30 = min(nring, 30); sm = 0
                    for q in range(m30): sm += ring[(nring - 1 - q) % 30]
                    fa = alter; fn = npb; fb = abs(ref - lo_leg) / atr; fr = (up / max(m_, 1) * 100.0) if trend == 1 else ((m_ - up) / max(m_, 1) * 100.0); fe = sm * trend / max(m30, 1)
            if d != 0: prev = d
            j += 1
    return out[:k]
def merkmale_k(o, px, ts, T):
    if len(o) == 0: return np.empty((0, len(MERK)))
    cd, cv, vw, mi = T["cd"], T["cv"], T["vw"], T["mi"]; box = o[:, 13]
    i_in = o[:, 1].astype(int); ia = o[:, 3].astype(int); trd = np.sign(o[:, 6])
    i60 = np.searchsorted(ts, ts[i_in] - 60000); i300 = np.searchsorted(ts, ts[i_in] - 300000); i900 = np.searchsorted(ts, ts[i_in] - 900000)
    m = mi[i_in]; vm = T["e20"].reindex(m - 1).to_numpy(); vm50 = T["e50"].reindex(m - 1).to_numpy()
    vol_schnitt = cv[i_in] / np.maximum((ts[i_in] - ts[0]) / 60000, 1)
    return np.column_stack([trd * (cd[i_in] - cd[ia]), trd * (cd[i_in] - cd[i60]), trd * (cd[i_in] - cd[i300]), trd * (cd[i_in] - cd[i900]),
                            trd * (px[i_in] - vw[i_in]) / box, trd * (px[i_in] - vm) / box, trd * (px[i_in] - vm50) / box, i_in - i300, (cv[i_in] - cv[i60]) / vol_schnitt, m,
                            o[:, 8], o[:, 9], o[:, 10], o[:, 11], o[:, 12]])
CHARTS = [("T250", 0, 250), ("T500", 0, 500), ("T1000", 0, 1000), ("T1500", 0, 1500), ("T2000", 0, 2000), ("T3000", 0, 3000), ("M1", 1, 1), ("M2", 1, 2), ("M3", 1, 3), ("M5", 1, 5), ("M10", 1, 10)]
CFG = list(itertools.product(range(len(CHARTS)), (2.0, 3.0, 4.0), ((0, 0.0), (1, 0.382), (1, 0.5)), (1.0, 1.5, 2.0, 3.0, 0.0)))
def sitzung(sn):
    reihen = []; liste = []
    for di, (tg, px, ts, sz, sg, ts0, te, vor) in enumerate(tage(sn)):
        liste.append(tg); T = tagesdaten(px, ts, sz, sg, ts0); K = {c: kerzen(px, ts, CHARTS[c][1], CHARTS[c][2]) for c in range(len(CHARTS))}
        for ci, (c, zz, (em, rr), z) in enumerate(CFG):
            I, O, H, L, C = K[c]; o = ksys(px, ts, I, O, H, L, C, zz, em, rr, z, 1, 1, te)
            if len(o): reihen.append(np.column_stack([np.full(len(o), ci), np.full(len(o), di), o[:, [0, 7, 6]], ts[o[:, 1].astype(int)], merkmale_k(o, px, ts, T), o[:, 13]]))
    np.savez_compressed(f"nacht/r370_daten/r372_{sn}.npz", A=np.concatenate(reihen), tage=np.array(liste), cfg=np.array([str(c) for c in CFG]))
    print(sn, len(liste), "Tage", flush=True)
if __name__ == "__main__":
    import multiprocessing as mp
    with mp.Pool(4) as pool: pool.map(sitzung, list(SITZ))
