# r563: LuxAlgo "ICT Concepts" (Vorlage: pine/fremd/ict_concepts_luxalgo.pine) in Python nachgebaut, Standardwerte wie vom Nutzer genannt
#       (Present, MS-Laenge 5, VI 2, OB-Swing 10, 1/1 OB, Liq-Margin 4, 2 Liq, FVG, 2 FVG, NWOG 3, NDOG 1, Fib NONE,
#        Killzones NY 07-09 NY, London Open 07-10 London, London Close 15-17 London, Asien 10-14 Tokio).
# Der Indikator zeichnet nur - Einstiegsregeln (Standard-ICT-Modelle aus SEINEN Bausteinen) sind hier festgelegt:
#   A MSS + FVG-Retest   B IFVG (FVG mit Schluss durchbrochen -> Retest)   C ORB-Ausbruch + erstes FVG   D ORB rein
#   E Order-Block-Retest   F Breaker-Retest (gebrochener OB)
# Daten: Nasdaq-100 1-Min 2020-01..2026-10 (HistData, Ersatz fuer MNQ; r562: fuer enge 1-Min-Stops NICHT genau genug -> nur Familien-Aussagen).
# Ausfuehrung immer auf 1-Min-Kerzen ab der Minute NACH dem Signal-Kerzenschluss (kein Vorgriff). Limit: Fuellung bei Beruehrung, Stop in der
# Fuellminute zuerst (konservativ). Raus spaetestens 15:55 NY. Kosten 1,74 Pkt je Trade (MNQ 2,48 $ + 2 Ticks), 2 $/Pkt.
# Kontrolle "gegen": gleicher Fuellzeitpunkt, Gegenrichtung, gleicher Abstand/Ziel. Auswahl-Test: bestes je Modell 2020-23 -> 2024-26.
import numpy as np, pandas as pd, numba, itertools, time, sys
t0 = time.time()
K = pd.read_parquet("daten/nq_1m_hd.parquet")
utc = K.index.tz_localize("UTC"); ny = utc.tz_convert("America/New_York"); ldn = utc.tz_convert("Europe/London")
O, H, L, C = (K[c].to_numpy(np.float64) for c in "ohlc")
MI = (ny.hour * 60 + ny.minute).to_numpy(np.int64)                   # NY-Minute des Tages
MIL = (ldn.hour * 60 + ldn.minute).to_numpy(np.int64)                # London-Minute
TAG = ((ny.tz_localize(None).normalize() - pd.Timestamp("2000-01-01")) // pd.Timedelta("1D")).to_numpy(np.int64)
WT = ny.day_of_week.to_numpy(np.int64); JAHR = ny.year.to_numpy(np.int64)
LM = ((ny.tz_localize(None) - pd.Timestamp("2000-01-01")) // pd.Timedelta("1min")).to_numpy(np.int64)
KOST = 1.74

def tf_kerzen(tf):
    key = LM // tf; idx = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); end = np.r_[idx[1:], len(key)] - 1
    return (O[idx], np.maximum.reduceat(H, idx), np.minimum.reduceat(L, idx), C[end], idx, end)

@numba.njit(cache=True)
def lux(o, h, l, c, LEN=5, SW=10, PB=0.36):
    """LuxAlgo-Objekte je Kerze (nur Daten bis Kerzenschluss):
       mss[n] +1/-1 (MSS), bos[n] +1/-1, zz_lo[n]/zz_hi[n] letzter Zickzack-Tief/Hoch,
       fvg: neue/aktualisierte FVG je Kerze (fu_top, fu_btm bullisch; fd_top, fd_btm bearisch; NaN = keine),
       2 juengste FVG je Richtung mit aktiv-Status -> bu_top/bu_btm/bu_act (je 2), bd_*,
       OB: neuer bullischer OB (ob_bl_top/btm), bearischer (ob_br_top/btm); Breaker-Ereignisse brk_bl (bullischer OB gebrochen -> bearischer Breaker),
       brk_br (bearischer OB gebrochen -> bullischer Breaker) mit Zone."""
    n = len(c)
    mss = np.zeros(n, np.int64); bos = np.zeros(n, np.int64)
    zz_lo = np.full(n, np.nan); zz_hi = np.full(n, np.nan)
    fu_top = np.full(n, np.nan); fu_btm = np.full(n, np.nan); fd_top = np.full(n, np.nan); fd_btm = np.full(n, np.nan)
    ifu_top = np.full(n, np.nan); ifu_btm = np.full(n, np.nan); ifd_top = np.full(n, np.nan); ifd_btm = np.full(n, np.nan)   # IFVG-Ereignis (Schluss durch)
    ob_bl_top = np.full(n, np.nan); ob_bl_btm = np.full(n, np.nan); ob_br_top = np.full(n, np.nan); ob_br_btm = np.full(n, np.nan)
    bk_bull_top = np.full(n, np.nan); bk_bull_btm = np.full(n, np.nan); bk_bear_top = np.full(n, np.nan); bk_bear_btm = np.full(n, np.nan)
    # Zickzack
    ZS = 50; zd = np.zeros(ZS, np.int64); zx = np.zeros(ZS, np.int64); zy = np.full(ZS, np.nan)
    mdir = 0; last_bos_bl = np.nan; last_bos_br = np.nan; last_mss_bl = np.nan; last_mss_br = np.nan
    # Kerzen
    body = np.abs(c - o); mx = np.maximum(c, o); mn = np.minimum(c, o)
    upB = np.zeros(n, np.bool_); dnB = np.zeros(n, np.bool_); impU = np.zeros(n, np.bool_); impD = np.zeros(n, np.bool_)
    # FVG-Speicher (2 je Richtung, Index 0 = juengste) - wie bFVG_UP/bFVG_DN mit visBxs = 2
    uT = np.full(2, np.nan); uB = np.full(2, np.nan); uA = np.zeros(2, np.bool_); uI = np.zeros(2, np.bool_)
    dT = np.full(2, np.nan); dB = np.full(2, np.nan); dA = np.zeros(2, np.bool_); dI = np.zeros(2, np.bool_)
    # Swings / OB
    os_ = 0; topy = np.nan; topx = -1; topc = True; btmy = np.nan; btmx = -1; btmc = True
    OBN = 200; blT = np.full(OBN, np.nan); blB = np.full(OBN, np.nan); blK = np.zeros(OBN, np.bool_); nbl = 0
    brT = np.full(OBN, np.nan); brB = np.full(OBN, np.nan); brK = np.zeros(OBN, np.bool_); nbr = 0
    for i in range(n):
        # --- Kerzen (meanBody = SMA(body, LEN) inkl. aktueller Kerze)
        if i >= LEN - 1:
            mb = 0.0
            for k in range(i - LEN + 1, i + 1): mb += body[k]
            mb /= LEN
            lb = (h[i] - mx[i] < body[i] * PB) and (mn[i] - l[i] < body[i] * PB)
            upB[i] = body[i] > mb and lb and c[i] > o[i]
            dnB[i] = body[i] > mb and lb and c[i] < o[i]
        # --- Zickzack: ta.pivothigh(hi, LEN, 1) -> Pivot bei i-1, bestaetigt bei i
        if i >= LEN + 1:
            p = i - 1; ph = True; pl = True
            for k in range(p - LEN, p):
                if h[k] >= h[p]: ph = False
                if l[k] <= l[p]: pl = False
            if h[i] >= h[p]: ph = False
            if l[i] <= l[p]: pl = False
            if ph:
                if zd[0] < 1:
                    for k in range(ZS - 1, 0, -1): zd[k] = zd[k - 1]; zx[k] = zx[k - 1]; zy[k] = zy[k - 1]
                    zd[0] = 1; zx[0] = p; zy[0] = h[p]
                elif h[p] > zy[0]:
                    zx[0] = p; zy[0] = h[p]
            if pl:
                if zd[0] > -1:
                    for k in range(ZS - 1, 0, -1): zd[k] = zd[k - 1]; zx[k] = zx[k - 1]; zy[k] = zy[k - 1]
                    zd[0] = -1; zx[0] = p; zy[0] = l[p]
                elif l[p] < zy[0]:
                    zx[0] = p; zy[0] = l[p]
        # --- MSS / BOS
        iH = 2 if zd[2] == 1 else 1; iL = 2 if zd[2] == -1 else 1
        if c[i] > zy[iH] and zd[iH] == 1 and mdir < 1:
            mdir = 1; mss[i] = 1; last_mss_bl = zy[iH]
        elif c[i] < zy[iL] and zd[iL] == -1 and mdir > -1:
            mdir = -1; mss[i] = -1; last_mss_br = zy[iL]
        elif mdir == 1 and c[i] > zy[iH]:
            if zy[iH] != last_bos_bl and zy[iH] != last_mss_bl: bos[i] = 1; last_bos_bl = zy[iH]
        elif mdir == -1 and c[i] < zy[iL]:
            if zy[iL] != last_bos_br and zy[iL] != last_mss_br: bos[i] = -1; last_bos_br = zy[iL]
        for k in range(ZS):
            if zd[k] == -1 and zy[k] == zy[k]: zz_lo[i] = zy[k]; break
        for k in range(ZS):
            if zd[k] == 1 and zy[k] == zy[k]: zz_hi[i] = zy[k]; break
        # --- FVG (Modus 'FVG': mittlere Kerze = Displacement, Luecke)
        if i >= 2:
            impU[i] = upB[i - 1] and l[i] > h[i - 2]
            impD[i] = dnB[i - 1] and h[i] < l[i - 2]
            if impU[i]:
                if impU[i - 1]: uT[0] = l[i]; uB[0] = h[i - 2]
                else:
                    uT[1] = uT[0]; uB[1] = uB[0]; uA[1] = uA[0]; uI[1] = uI[0]; uT[0] = l[i]; uB[0] = h[i - 2]; uA[0] = True; uI[0] = True
                fu_top[i] = uT[0]; fu_btm[i] = uB[0]
            if impD[i]:
                if impD[i - 1]: dT[0] = l[i - 2]; dB[0] = h[i]
                else:
                    dT[1] = dT[0]; dB[1] = dB[0]; dA[1] = dA[0]; dI[1] = dI[0]; dT[0] = l[i - 2]; dB[0] = h[i]; dA[0] = True; dI[0] = True
                fd_top[i] = dT[0]; fd_btm[i] = dB[0]
        # Bruch (LuxAlgo: Docht durch die Gegenkante -> inaktiv); IFVG-Ereignis zusaetzlich bei SCHLUSS durch die Gegenkante
        for k in range(2):
            if uI[k] and c[i] < uB[k]: ifd_top[i] = uT[k]; ifd_btm[i] = uB[k]; uI[k] = False   # bullische FVG mit Schluss unterschritten -> bearische IFVG
            if uA[k] and l[i] < uB[k]: uA[k] = False                                              # LuxAlgo-Bruch (Docht)
            if dI[k] and c[i] > dT[k]: ifu_top[i] = dT[k]; ifu_btm[i] = dB[k]; dI[k] = False   # bearische FVG mit Schluss ueberschritten -> bullische IFVG
            if dA[k] and h[i] > dT[k]: dA[k] = False
        # --- Swings (Laenge SW) und Order Blocks (useBody = true)
        if i >= SW:
            up = h[i - SW + 1]; lo = l[i - SW + 1]
            for k in range(i - SW + 1, i + 1):
                if h[k] > up: up = h[k]
                if l[k] < lo: lo = l[k]
            prev = os_
            if h[i - SW] > up: os_ = 0
            elif l[i - SW] < lo: os_ = 1
            if os_ == 0 and prev != 0: topy = h[i - SW]; topx = i - SW; topc = False
            if os_ == 1 and prev != 1: btmy = l[i - SW]; btmx = i - SW; btmc = False
        if (not topc) and topx >= 0 and c[i] > topy:
            topc = True
            mi_ = mn[i - 1]; ma_ = mx[i - 1]
            for k in range(1, i - topx):
                if mn[i - k] < mi_: mi_ = mn[i - k]; ma_ = mx[i - k]
            if nbl == OBN:
                for q in range(OBN - 1): blT[q] = blT[q + 1]; blB[q] = blB[q + 1]; blK[q] = blK[q + 1]
                nbl -= 1
            blT[nbl] = ma_; blB[nbl] = mi_; blK[nbl] = False; nbl += 1
            ob_bl_top[i] = ma_; ob_bl_btm[i] = mi_
        for k in range(nbl - 1, -1, -1):
            if not blK[k]:
                if mn[i] < blB[k]: blK[k] = True; bk_bear_top[i] = blT[k]; bk_bear_btm[i] = blB[k]     # bullischer OB gebrochen -> bearischer Breaker
            elif c[i] > blT[k]:
                for q in range(k, nbl - 1): blT[q] = blT[q + 1]; blB[q] = blB[q + 1]; blK[q] = blK[q + 1]
                nbl -= 1
        if (not btmc) and btmx >= 0 and c[i] < btmy:
            btmc = True
            ma_ = mx[i - 1]; mi_ = mn[i - 1]
            for k in range(1, i - btmx):
                if mx[i - k] > ma_: ma_ = mx[i - k]; mi_ = mn[i - k]
            if nbr == OBN:
                for q in range(OBN - 1): brT[q] = brT[q + 1]; brB[q] = brB[q + 1]; brK[q] = brK[q + 1]
                nbr -= 1
            brT[nbr] = ma_; brB[nbr] = mi_; brK[nbr] = False; nbr += 1
            ob_br_top[i] = ma_; ob_br_btm[i] = mi_
        for k in range(nbr - 1, -1, -1):
            if not brK[k]:
                if mx[i] > brT[k]: brK[k] = True; bk_bull_top[i] = brT[k]; bk_bull_btm[i] = brB[k]
            elif c[i] < brB[k]:
                for q in range(k, nbr - 1): brT[q] = brT[q + 1]; brB[q] = brB[q + 1]; brK[q] = brK[q + 1]
                nbr -= 1
    return (mss, bos, zz_lo, zz_hi, fu_top, fu_btm, fd_top, fd_btm, ifu_top, ifu_btm, ifd_top, ifd_btm,
            ob_bl_top, ob_bl_btm, ob_br_top, ob_br_btm, bk_bull_top, bk_bull_btm, bk_bear_top, bk_bear_btm)

@numba.njit(cache=True)
def sim(pl, dr, typ, ent, stp, rr, ablauf, O, H, L, MI, TAG, kost):
    """Setups der Reihe nach (pl = 1-Min-Index der Platzierung). Je Setup Ergebnis 'mit' und 'gegen' (Pkt) oder NaN.
       Eine Position gleichzeitig, max. 3 Trades je Tag. Raus spaetestens 15:55 NY bzw. Tageswechsel."""
    ns = len(pl); n = len(O); out = np.full((ns, 2), np.nan); fill_i = np.full(ns, -1)
    frei_ab = 0; tag_akt = -1; tag_n = 0
    for s in range(ns):
        i0 = pl[s]
        if i0 >= n or i0 < frei_ab: continue
        if TAG[i0] != tag_akt: tag_akt = TAG[i0]; tag_n = 0
        if tag_n >= 3 or MI[i0] >= 955: continue
        d = dr[s]; e = ent[s]; sl = stp[s]
        j = -1
        if typ[s] == 1:
            j = i0; e = O[i0]
        else:
            for k in range(i0, min(ablauf[s], n)):
                if TAG[k] != TAG[i0] or MI[k] >= 955: break
                if (d == 1 and L[k] <= e) or (d == -1 and H[k] >= e):
                    j = k
                    if (d == 1 and O[k] < e) or (d == -1 and O[k] > e): e = O[k]
                    break
        if j < 0: continue
        R = (e - sl) * d
        if R < 4.0 or R > 150.0: continue
        fill_i[s] = j; tag_n += 1
        for v in range(2):
            dd = d if v == 0 else -d
            s_ = e - dd * R; tp = e + dd * rr[s] * R if rr[s] > 0 else 0.0
            res = np.nan; ex_i = j
            if (dd == 1 and L[j] <= s_) or (dd == -1 and H[j] >= s_):
                res = (s_ - e) * dd - kost
            else:
                for k in range(j + 1, n):
                    if TAG[k] != TAG[j] or MI[k] >= 955: res = (O[k] - e) * dd - kost; ex_i = k; break
                    if (dd == 1 and L[k] <= s_) or (dd == -1 and H[k] >= s_):
                        px = min(O[k], s_) if dd == 1 else max(O[k], s_); res = (px - e) * dd - kost; ex_i = k; break
                    if tp != 0.0 and ((dd == 1 and H[k] >= tp) or (dd == -1 and L[k] <= tp)):
                        res = (tp - e) * dd - kost; ex_i = k; break
            out[s, v] = res
            if v == 0: frei_ab = ex_i + 1
    return out, fill_i

SITZ = {"NY-KZ 07-09": lambda mi, mil: (mi >= 420) & (mi < 540), "London-KZ 07-10 LDN": lambda mi, mil: (mil >= 420) & (mil < 600),
        "NY 09:30-12": lambda mi, mil: (mi >= 570) & (mi < 720), "alle 02-15 NY": lambda mi, mil: (mi >= 120) & (mi < 900)}

def setups(modell, tf, sitz, stopart, rr, extra):
    o, h, l, c, i0, i1 = TF[tf]; X = OBJ[tf]
    (mss, bos, zz_lo, zz_hi, fu_t, fu_b, fd_t, fd_b, ifu_t, ifu_b, ifd_t, ifd_b, oblt, oblb, obrt, obrb, bkut, bkub, bkdt, bkdb) = X
    mi_b = MI[i1]; mil_b = MIL[i1]; wt = WT[i1]
    ok_s = SITZ[sitz](mi_b, mil_b) & (wt < 5) if sitz else np.ones(len(c), bool)
    P, D, T, E, S, RR, A = [], [], [], [], [], [], []
    gueltig = 30 * tf                                      # Limit-Gueltigkeit in Minuten
    def add(k, d, typ, e, s):
        if i1[k] + 1 >= len(O): return
        P.append(i1[k] + 1); D.append(d); T.append(typ); E.append(e); S.append(s); RR.append(rr); A.append(i1[k] + 1 + gueltig)
    if modell == "A":                                       # MSS -> juengstes FVG in MSS-Richtung (gebildet bis 10 Kerzen vor MSS, danach max. 30 Kerzen warten)
        arm = 0; arm_bis = -1; arm_ab = -1
        for k in range(len(c)):
            if mss[k] != 0: arm = mss[k]; arm_ab = k - 10; arm_bis = k + 30
            if arm != 0 and k <= arm_bis and ok_s[k]:
                if arm == 1:
                    for q in range(k, max(arm_ab, k - 40) - 1, -1):
                        if fu_t[q] == fu_t[q]:
                            s = (fu_b[q] if stopart == "fvg" else zz_lo[k]) - 0.5; add(k, 1, 0, fu_t[q], s); arm = 0; break
                else:
                    for q in range(k, max(arm_ab, k - 40) - 1, -1):
                        if fd_t[q] == fd_t[q]:
                            s = (fd_t[q] if stopart == "fvg" else zz_hi[k]) + 0.5; add(k, -1, 0, fd_b[q], s); arm = 0; break
    elif modell == "B":                                     # IFVG: Schluss durch die FVG -> Retest der Kante (Limit) oder sofort (Markt), Stop hinter der Zone / Swing
        for k in np.flatnonzero(np.isfinite(ifu_t) & ok_s):
            add(k, 1, 0 if extra == "retest" else 1, ifu_t[k], (ifu_b[k] if stopart == "fvg" else zz_lo[k]) - 0.5)
        for k in np.flatnonzero(np.isfinite(ifd_t) & ok_s):
            add(k, -1, 0 if extra == "retest" else 1, ifd_b[k], (ifd_t[k] if stopart == "fvg" else zz_hi[k]) + 0.5)
    elif modell in ("C", "D"):                              # ORB 09:30 + n Minuten, Ausbruch per Schluss bis 11:30, dann (C) erstes FVG in Richtung
        n_or = extra; orb = ORB[n_or]; tagk = TAG[i1]
        tg, st0 = np.unique(tagk, return_index=True); st1 = np.r_[st0[1:], len(tagk)]
        for td, a_, b_ in zip(tg, st0, st1):
            if td not in orb: continue
            ks = np.arange(a_, b_); orh, orl = orb[td]; mid = (orh + orl) / 2
            d = 0; kb = -1
            for k in ks:
                if MI[i0[k]] < 570 + n_or: continue
                if mi_b[k] >= 690: break
                if c[k] > orh: d = 1; kb = k; break
                if c[k] < orl: d = -1; kb = k; break
            if d == 0: continue
            if modell == "D":
                add(kb, d, 1, 0.0, (orl if stopart == "gegen" else mid) - 0.5 if d == 1 else (orh if stopart == "gegen" else mid) + 0.5)
                continue
            for k in ks[ks >= kb]:
                if mi_b[k] >= 720: break
                if d == 1 and fu_t[k] == fu_t[k]:
                    add(k, 1, 0, fu_t[k], (fu_b[k] if stopart == "fvg" else mid) - 0.5); break
                if d == -1 and fd_t[k] == fd_t[k]:
                    add(k, -1, 0, fd_b[k], (fd_t[k] if stopart == "fvg" else mid) + 0.5); break
    elif modell == "E":                                     # neuer OB (entsteht beim Bruch des Swings) -> Limit an der OB-Kante, Stop hinter OB
        for k in np.flatnonzero(np.isfinite(oblt) & ok_s): add(k, 1, 0, oblt[k], (oblb[k] if stopart == "fvg" else zz_lo[k]) - 0.5)
        for k in np.flatnonzero(np.isfinite(obrt) & ok_s): add(k, -1, 0, obrb[k], (obrt[k] if stopart == "fvg" else zz_hi[k]) + 0.5)
    elif modell == "F":                                     # Breaker: bearischer OB nach oben gebrochen -> Retest der OB-Oberkante long (und umgekehrt)
        for k in np.flatnonzero(np.isfinite(bkut) & ok_s): add(k, 1, 0, bkut[k], (bkub[k] if stopart == "fvg" else zz_lo[k]) - 0.5)
        for k in np.flatnonzero(np.isfinite(bkdt) & ok_s): add(k, -1, 0, bkdb[k], (bkdt[k] if stopart == "fvg" else zz_hi[k]) + 0.5)
    if not P: return None
    a = np.array(P); o_ = np.argsort(a, kind="stable")
    f = lambda x, t: np.array(x, dtype=t)[o_]
    return f(P, np.int64), f(D, np.int64), f(T, np.int64), f(E, np.float64), f(S, np.float64), f(RR, np.float64), f(A, np.int64)

TF = {tf: tf_kerzen(tf) for tf in (1, 5)}
ORB = {}
_rth = (MI >= 570) & (MI < 600) & (WT < 5)
for n_or in (5, 15, 30):
    m = (MI >= 570) & (MI < 570 + n_or) & (WT < 5)
    g = pd.DataFrame({"t": TAG[m], "h": H[m], "l": L[m]}).groupby("t").agg(h=("h", "max"), l=("l", "min"), n=("h", "size"))
    g = g[g.n >= 0.8 * n_or]; ORB[n_or] = {int(t): (r.h, r.l) for t, r in zip(g.index, g.itertuples())}
OBJ = {tf: lux(*TF[tf][:4]) for tf in (1, 5)}
print(f"LuxAlgo-Objekte berechnet ({time.time() - t0:.0f}s): 1m MSS {np.abs(OBJ[1][0]).sum()}, FVG bull {np.isfinite(OBJ[1][4]).sum()}, OB {np.isfinite(OBJ[1][12]).sum()} | "
      f"5m MSS {np.abs(OBJ[5][0]).sum()}, FVG bull {np.isfinite(OBJ[5][4]).sum()}", flush=True)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
GRID = []
for tf, sz, st, rr in itertools.product((1, 5), SITZ, ("fvg", "swing"), (1.0, 2.0, 3.0)):
    GRID.append(("A", tf, sz, st, rr, None)); GRID.append(("E", tf, sz, st, rr, None)); GRID.append(("F", tf, sz, st, rr, None))
    for ex in ("retest", "markt"): GRID.append(("B", tf, sz, st, rr, ex))
for tf, n_or, st, rr in itertools.product((1, 5), (5, 15, 30), ("fvg", "mitte"), (1.0, 2.0, 3.0)):
    GRID.append(("C", tf, None, st, rr, n_or))
for n_or, st, rr in itertools.product((5, 15, 30), ("gegen", "mitte"), (1.0, 2.0, 3.0, 0.0)):
    GRID.append(("D", 1, None, st, rr, n_or))
zeilen = []
for (m, tf, sz, st, rr, ex) in GRID:
    su = setups(m, tf, sz, st, rr, ex)
    if su is None: continue
    out, fi = sim(*su, O, H, L, MI, TAG, KOST)
    ok = fi >= 0; jj = JAHR[fi[ok]]
    for v, vn in ((0, "mit"), (1, "gegen")):
        x = out[ok, v]; m_ = ~np.isnan(x); x, j_ = x[m_], jj[m_]
        if len(x) < 40: continue
        r = {"Modell": m, "TF": f"{tf}m", "Sitzung": sz or f"ORB {ex}m", "Stop": st, "Ziel": f"{rr:g}R" if rr else "15:55", "Einstieg": ex if m == "B" else "", "Richtung": vn,
             "N": len(x), "N/J": round(len(x) / 6.8), "Pkt/Trade": round(x.mean(), 2), "PF": round(pf(x), 2),
             "PF 20-23": round(pf(x[j_ <= 2023]), 2), "PF 24-26": round(pf(x[j_ >= 2024]), 2), "$ 24-26": round(2 * x[j_ >= 2024].sum()),
             "Jahre+": int(sum(x[j_ == y].sum() > 0 for y in range(2020, 2027)))}
        zeilen.append(r)
R = pd.DataFrame(zeilen); R.to_csv("nacht/r563_luxalgo_ict.csv", index=False)
print(f"{len(GRID)} Varianten in {time.time() - t0:.0f}s")
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200)
for vn in ("mit", "gegen"):
    X = R[R.Richtung == vn]; b = (X["PF 20-23"] >= 1.1) & (X["PF 24-26"] >= 1.1) & (X.N >= 100)
    print(f"{vn:6s}: {len(X)} Varianten | beide Haelften PF >= 1,1 (N >= 100): {b.sum()} ({100 * b.mean():.1f} %) | Median-PF {X.PF.median():.2f}")
print("\nMedian-PF je Modell (mit | gegen):")
g = R.groupby(["Modell", "Richtung"]).PF.median().unstack(); print(g.round(2).to_string())
print("\nAuswahl-Test je Modell: bestes nach PF 2020-23 (N >= 100) -> 2024-26")
for m in sorted(R.Modell.unique()):
    for vn in ("mit", "gegen"):
        X = R[(R.Modell == m) & (R.Richtung == vn) & (R.N >= 100)]
        if X.empty: continue
        b = X.sort_values("PF 20-23", ascending=False).iloc[0]
        print(f"  {m} {vn:5s}: {b.TF} {b.Sitzung} Stop {b.Stop} Ziel {b.Ziel} {b.Einstieg} | PF 20-23 {b['PF 20-23']:.2f} -> 24-26 {b['PF 24-26']:.2f} ({b['$ 24-26']:+,} $), N/J {b['N/J']}")
print("\nBeste 25 (mit, beide Haelften):")
X = R[(R.Richtung == "mit") & (R.N >= 100)].assign(minPF=lambda d: d[["PF 20-23", "PF 24-26"]].min(axis=1)).sort_values("minPF", ascending=False)
print(X.head(25).drop(columns=["Richtung"]).to_string(index=False))
