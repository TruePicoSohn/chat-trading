# ict_lib (v2, 25.11.2026; Testprogramm nacht/test_ict_lib.py fand in v2 selbst noch: Fuellkerzen-Pfad fuer 'gegen' ueberschrieben -> behoben): gemeinsame Bausteine fuer r563b/r564b - nach Fehler-Audit der v1 (r563/r564).
# Behobene Logikfehler der v1:
#  1. Limit-Fuellung schon bei exakter Beruehrung -> jetzt erst bei 1 Tick (0,25) DURCH den Limitkurs ("perfekte Beruehrung" war bevorzugt).
#  2. Fuellminute: Stop der Gegenprobe zaehlte auch, wenn das Extrem VOR der Fuellung lag; Ziel in der Fuellminute nie geprueft; danach immer "Stop zuerst".
#     -> jetzt fester Kerzenpfad Eroeffnung -> naeheres Extrem -> anderes Extrem -> Schluss, fuer "mit" und "gegen" identisch, ab dem Fuellpunkt.
#  3. Modell A nutzte auch bereits gebrochene FVG -> jetzt nur aktive (LuxAlgo-Regel: Docht durch die Gegenkante = gebrochen).
#  4. Mehrere OB/Breaker in derselben Kerze ueberschrieben sich -> jetzt Ereignislisten.
#  5. Fehlende Nachmittagsminuten -> Ausstieg erst am naechsten Tag (Uebernacht) -> jetzt Ausstieg am letzten Schluss desselben Tages.
#  6. Kurs ueber den Stop hinweg gefuellt (Luecke) -> v1 verwarf den Trade; jetzt wie real: Fuellung + sofortiger Stop zum Eroeffnungskurs.
import numpy as np, pandas as pd, numba

TICK = 0.25

def lade_daten(pfad="daten/mnq_1m_db.parquet", angepasst=True):
    """Standard: echte MNQ-Minuten (Databento, Hauptkontrakt, an Wechseln rueckwaerts angepasst). Alt: daten/nq_1m_hd.parquet (CFD-Ersatz)."""
    K = pd.read_parquet(pfad)
    if "t" in K.columns:
        if angepasst and "c_adj" in K.columns:
            K = K.assign(o=K.o_adj, h=K.h_adj, l=K.l_adj, c=K.c_adj)
        K = K.set_index(pd.to_datetime(K.t, unit="s")); K.index.name = "zeit_utc"
    utc = K.index.tz_localize("UTC"); ny = utc.tz_convert("America/New_York"); ldn = utc.tz_convert("Europe/London")
    D = {"O": K.o.to_numpy(np.float64), "H": K.h.to_numpy(np.float64), "L": K.l.to_numpy(np.float64), "C": K.c.to_numpy(np.float64)}
    D["MI"] = (ny.hour * 60 + ny.minute).to_numpy(np.int64); D["MIL"] = (ldn.hour * 60 + ldn.minute).to_numpy(np.int64)
    nyl = ny.tz_localize(None)
    D["TAG"] = ((nyl.normalize() - pd.Timestamp("2000-01-01")) // pd.Timedelta("1D")).to_numpy(np.int64)
    D["WT"] = ny.day_of_week.to_numpy(np.int64); D["JAHR"] = ny.year.to_numpy(np.int64)
    D["LM"] = ((nyl - pd.Timestamp("2000-01-01")) // pd.Timedelta("1min")).to_numpy(np.int64)
    return D

def tf_kerzen(D, tf):
    key = D["LM"] // tf; idx = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); end = np.r_[idx[1:], len(key)] - 1
    return (D["O"][idx], np.maximum.reduceat(D["H"], idx), np.minimum.reduceat(D["L"], idx), D["C"][end], idx, end)

# ------------------------------------------------------------------ LuxAlgo ICT Concepts (Standardwerte)
@numba.njit
def lux(o, h, l, c, LEN=5, SW=10, PB=0.36):
    n = len(c)
    mss = np.zeros(n, np.int64); zz_lo = np.full(n, np.nan); zz_hi = np.full(n, np.nan)
    fu_t = np.full(n, np.nan); fu_b = np.full(n, np.nan); fd_t = np.full(n, np.nan); fd_b = np.full(n, np.nan)        # FVG neu/aktualisiert in Kerze i
    au_t = np.full(n, np.nan); au_b = np.full(n, np.nan); au_k = np.full(n, -1, np.int64)                                # juengste AKTIVE bull. FVG am Kerzenende
    ad_t = np.full(n, np.nan); ad_b = np.full(n, np.nan); ad_k = np.full(n, -1, np.int64)
    ifu_t = np.full(n, np.nan); ifu_b = np.full(n, np.nan); ifd_t = np.full(n, np.nan); ifd_b = np.full(n, np.nan)
    ev_k = []; ev_art = []; ev_t = []; ev_b = []      # art: 1 bull. OB neu, -1 bear. OB neu, 2 bullischer Breaker (bear. OB nach oben gebrochen), -2 bearischer Breaker
    ZS = 50; zd = np.zeros(ZS, np.int64); zy = np.full(ZS, np.nan)
    mdir = 0
    body = np.abs(c - o); mx = np.maximum(c, o); mn = np.minimum(c, o)
    upB = np.zeros(n, np.bool_); dnB = np.zeros(n, np.bool_); impU = np.zeros(n, np.bool_); impD = np.zeros(n, np.bool_)
    uT = np.full(2, np.nan); uB = np.full(2, np.nan); uA = np.zeros(2, np.bool_); uI = np.zeros(2, np.bool_); uK = np.full(2, -1, np.int64)
    dT = np.full(2, np.nan); dB = np.full(2, np.nan); dA = np.zeros(2, np.bool_); dI = np.zeros(2, np.bool_); dK = np.full(2, -1, np.int64)
    os_ = 0; topy = np.nan; topx = -1; topc = True; btmy = np.nan; btmx = -1; btmc = True
    OBN = 200; blT = np.full(OBN, np.nan); blB = np.full(OBN, np.nan); blK = np.zeros(OBN, np.bool_); nbl = 0
    brT = np.full(OBN, np.nan); brB = np.full(OBN, np.nan); brK = np.zeros(OBN, np.bool_); nbr = 0
    for i in range(n):
        if i >= LEN - 1:
            mb = 0.0
            for k in range(i - LEN + 1, i + 1): mb += body[k]
            mb /= LEN
            lb = (h[i] - mx[i] < body[i] * PB) and (mn[i] - l[i] < body[i] * PB)
            upB[i] = body[i] > mb and lb and c[i] > o[i]; dnB[i] = body[i] > mb and lb and c[i] < o[i]
        if i >= LEN + 1:                                 # ta.pivothigh/low(LEN, 1): Pivot bei i-1, bestaetigt bei i
            p = i - 1; ph = True; pl = True
            for k in range(p - LEN, p):
                if h[k] >= h[p]: ph = False
                if l[k] <= l[p]: pl = False
            if h[i] >= h[p]: ph = False
            if l[i] <= l[p]: pl = False
            if ph:
                if zd[0] < 1:
                    for k in range(ZS - 1, 0, -1): zd[k] = zd[k - 1]; zy[k] = zy[k - 1]
                    zd[0] = 1; zy[0] = h[p]
                elif h[p] > zy[0]: zy[0] = h[p]
            if pl:
                if zd[0] > -1:
                    for k in range(ZS - 1, 0, -1): zd[k] = zd[k - 1]; zy[k] = zy[k - 1]
                    zd[0] = -1; zy[0] = l[p]
                elif l[p] < zy[0]: zy[0] = l[p]
        iH = 2 if zd[2] == 1 else 1; iL = 2 if zd[2] == -1 else 1
        if c[i] > zy[iH] and zd[iH] == 1 and mdir < 1: mdir = 1; mss[i] = 1
        elif c[i] < zy[iL] and zd[iL] == -1 and mdir > -1: mdir = -1; mss[i] = -1
        for k in range(ZS):
            if zd[k] == -1 and zy[k] == zy[k]: zz_lo[i] = zy[k]; break
        for k in range(ZS):
            if zd[k] == 1 and zy[k] == zy[k]: zz_hi[i] = zy[k]; break
        if i >= 2:
            impU[i] = upB[i - 1] and l[i] > h[i - 2]; impD[i] = dnB[i - 1] and h[i] < l[i - 2]
            if impU[i]:
                if impU[i - 1]: uT[0] = l[i]; uB[0] = h[i - 2]; uK[0] = i
                else:
                    uT[1] = uT[0]; uB[1] = uB[0]; uA[1] = uA[0]; uI[1] = uI[0]; uK[1] = uK[0]
                    uT[0] = l[i]; uB[0] = h[i - 2]; uA[0] = True; uI[0] = True; uK[0] = i
                fu_t[i] = uT[0]; fu_b[i] = uB[0]
            if impD[i]:
                if impD[i - 1]: dT[0] = l[i - 2]; dB[0] = h[i]; dK[0] = i
                else:
                    dT[1] = dT[0]; dB[1] = dB[0]; dA[1] = dA[0]; dI[1] = dI[0]; dK[1] = dK[0]
                    dT[0] = l[i - 2]; dB[0] = h[i]; dA[0] = True; dI[0] = True; dK[0] = i
                fd_t[i] = dT[0]; fd_b[i] = dB[0]
        for k in range(2):
            if uI[k] and c[i] < uB[k]: ifd_t[i] = uT[k]; ifd_b[i] = uB[k]; uI[k] = False
            if uA[k] and l[i] < uB[k]: uA[k] = False
            if dI[k] and c[i] > dT[k]: ifu_t[i] = dT[k]; ifu_b[i] = dB[k]; dI[k] = False
            if dA[k] and h[i] > dT[k]: dA[k] = False
        for k in range(2):
            if uA[k]: au_t[i] = uT[k]; au_b[i] = uB[k]; au_k[i] = uK[k]; break
        for k in range(2):
            if dA[k]: ad_t[i] = dT[k]; ad_b[i] = dB[k]; ad_k[i] = dK[k]; break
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
            topc = True; mi_ = mn[i - 1]; ma_ = mx[i - 1]
            for k in range(1, i - topx):
                if mn[i - k] < mi_: mi_ = mn[i - k]; ma_ = mx[i - k]
            if nbl == OBN:
                for q in range(OBN - 1): blT[q] = blT[q + 1]; blB[q] = blB[q + 1]; blK[q] = blK[q + 1]
                nbl -= 1
            blT[nbl] = ma_; blB[nbl] = mi_; blK[nbl] = False; nbl += 1
            ev_k.append(i); ev_art.append(1); ev_t.append(ma_); ev_b.append(mi_)
        k = nbl - 1
        while k >= 0:
            if not blK[k]:
                if mn[i] < blB[k]: blK[k] = True; ev_k.append(i); ev_art.append(-2); ev_t.append(blT[k]); ev_b.append(blB[k])
            elif c[i] > blT[k]:
                for q in range(k, nbl - 1): blT[q] = blT[q + 1]; blB[q] = blB[q + 1]; blK[q] = blK[q + 1]
                nbl -= 1
            k -= 1
        if (not btmc) and btmx >= 0 and c[i] < btmy:
            btmc = True; ma_ = mx[i - 1]; mi_ = mn[i - 1]
            for k in range(1, i - btmx):
                if mx[i - k] > ma_: ma_ = mx[i - k]; mi_ = mn[i - k]
            if nbr == OBN:
                for q in range(OBN - 1): brT[q] = brT[q + 1]; brB[q] = brB[q + 1]; brK[q] = brK[q + 1]
                nbr -= 1
            brT[nbr] = ma_; brB[nbr] = mi_; brK[nbr] = False; nbr += 1
            ev_k.append(i); ev_art.append(-1); ev_t.append(ma_); ev_b.append(mi_)
        k = nbr - 1
        while k >= 0:
            if not brK[k]:
                if mx[i] > brT[k]: brK[k] = True; ev_k.append(i); ev_art.append(2); ev_t.append(brT[k]); ev_b.append(brB[k])
            elif c[i] < brB[k]:
                for q in range(k, nbr - 1): brT[q] = brT[q + 1]; brB[q] = brB[q + 1]; brK[q] = brK[q + 1]
                nbr -= 1
            k -= 1
    ev_k.append(-1); ev_art.append(0); ev_t.append(0.0); ev_b.append(0.0)          # Platzhalter (Typisierung), wird unten entfernt
    return (mss, zz_lo, zz_hi, fu_t, fu_b, fd_t, fd_b, au_t, au_b, au_k, ad_t, ad_b, ad_k, ifu_t, ifu_b, ifd_t, ifd_b,
            np.array(ev_k)[:-1], np.array(ev_art)[:-1], np.array(ev_t)[:-1], np.array(ev_b)[:-1])

# ------------------------------------------------------------------ Ausfuehrung (v2)
@numba.njit
def _pfad(o, h, l, c):
    """Kerzenpfad: Eroeffnung -> naeheres Extrem -> anderes Extrem -> Schluss (bei Gleichstand zuerst das Tief)."""
    if o - l <= h - o: return o, l, h, c
    return o, h, l, c

@numba.njit
def _laufen(pts, a, dd, s_, tp):
    """Laeuft die Pfadpunkte pts[a:] ab (pts[a-1] ist der Startpunkt). Rueckgabe (code, preis): 1 Stop, 2 Ziel, 0 nichts.
       Jeder Abschnitt ist monoton -> pro Abschnitt kann nur Stop ODER Ziel erreicht werden."""
    for q in range(a, len(pts)):
        p0 = pts[q - 1]; p1 = pts[q]
        if dd == 1:
            if p1 < p0 and p1 <= s_: return 1, s_
            if p1 > p0 and tp != 0.0 and p1 >= tp: return 2, tp
        else:
            if p1 > p0 and p1 >= s_: return 1, s_
            if p1 < p0 and tp != 0.0 and p1 <= tp: return 2, tp
    return 0, 0.0

@numba.njit
def sim(pl, dr, typ, ent, stp, rr, ablauf, O, H, L, C, MI, TAG, kost, ende_mi=955, rmin=4.0, rmax=150.0, max_tag=3):
    """Setups (sortiert nach Platzierung pl). typ 0 = Limit am Kurs ent (Fuellung erst 1 Tick durch), 1 = Markt zur Eroeffnung von pl.
       Ergebnis je Setup: Punkte 'mit' und 'gegen' (gleicher Fuellpunkt, Gegenrichtung, gleicher Abstand/Ziel), Fuellindex, Ausstiegsindex (mit)."""
    ns = len(pl); n = len(O); out = np.full((ns, 2), np.nan); fill_i = np.full(ns, -1); exit_i = np.full(ns, -1)
    frei_ab = 0; tag_akt = -1; tag_n = 0
    pts = np.zeros(5); fp = np.zeros(4)               # fp = Pfad der Fuellkerze ab Fuellpunkt (fuer mit UND gegen), pts = spaetere Kerzen
    for s in range(ns):
        i0 = pl[s]
        if i0 >= n or i0 < frei_ab: continue
        if TAG[i0] != tag_akt: tag_akt = TAG[i0]; tag_n = 0
        if tag_n >= max_tag or MI[i0] >= ende_mi: continue
        d = dr[s]; sl = stp[s]
        j = -1; e = 0.0; a_start = 1                        # a_start: ab welchem Pfadpunkt nach der Fuellung weitergelaufen wird
        if typ[s] == 1:
            j = i0; e = O[i0]
            pts[0], pts[1], pts[2], pts[3] = _pfad(O[j], H[j], L[j], C[j]); a_start = 1
        else:
            lim = ent[s]
            for k in range(i0, min(ablauf[s], n)):
                if TAG[k] != TAG[i0] or MI[k] >= ende_mi: break
                if d == 1 and O[k] <= lim - TICK:          # eroeffnet schon durch das Limit -> Fuellung zur Eroeffnung
                    j = k; e = O[k]; pts[0], pts[1], pts[2], pts[3] = _pfad(O[k], H[k], L[k], C[k]); a_start = 1; break
                if d == -1 and O[k] >= lim + TICK:
                    j = k; e = O[k]; pts[0], pts[1], pts[2], pts[3] = _pfad(O[k], H[k], L[k], C[k]); a_start = 1; break
                p0, p1, p2, p3 = _pfad(O[k], H[k], L[k], C[k])
                pp = (p0, p1, p2, p3); got = False
                for q in range(1, 4):
                    a_ = pp[q - 1]; b_ = pp[q]
                    if (d == 1 and b_ < a_ and b_ <= lim - TICK and a_ > lim - TICK) or (d == -1 and b_ > a_ and b_ >= lim + TICK and a_ < lim + TICK):
                        j = k; e = lim
                        # Pfad ab Fuellpunkt: [lim, pp[q], pp[q+1], ...]
                        pts[0] = lim
                        m = 1
                        for r_ in range(q, 4): pts[m] = pp[r_]; m += 1
                        for r_ in range(m, 4): pts[r_] = pp[3]
                        a_start = 1; got = True; break
                if got: break
        if j < 0: continue
        R = (e - sl) * d
        if R > rmax: continue
        if R < rmin and R > 0: continue
        fill_i[s] = j; tag_n += 1
        for r_ in range(4): fp[r_] = pts[r_]
        for v in range(2):
            dd = d if v == 0 else -d
            s_ = e - dd * R
            tp = e + dd * rr[s] * R if rr[s] > 0 else 0.0
            res = np.nan; ex_i = j
            if R <= 0:                                     # ueber den Stop hinweg gefuellt -> sofort raus zum Fuellkurs (mit und gegen)
                res = -kost
            else:
                code, px = _laufen(fp, a_start, dd, s_, tp)
                if code != 0:
                    res = (px - e) * dd - kost
                else:
                    letzte = j
                    for k in range(j + 1, n):
                        if TAG[k] != TAG[j]: res = (C[letzte] - e) * dd - kost; ex_i = letzte; break
                        if MI[k] >= ende_mi: res = (O[k] - e) * dd - kost; ex_i = k; break
                        # Luecke zur Eroeffnung
                        if dd == 1 and O[k] <= s_: res = (O[k] - e) * dd - kost; ex_i = k; break
                        if dd == -1 and O[k] >= s_: res = (O[k] - e) * dd - kost; ex_i = k; break
                        if tp != 0.0 and ((dd == 1 and O[k] >= tp) or (dd == -1 and O[k] <= tp)): res = (tp - e) * dd - kost; ex_i = k; break
                        q0, q1, q2, q3 = _pfad(O[k], H[k], L[k], C[k]); pts[0], pts[1], pts[2], pts[3] = q0, q1, q2, q3
                        code, px = _laufen(pts[:4], 1, dd, s_, tp)
                        if code != 0: res = (px - e) * dd - kost; ex_i = k; break
                        letzte = k
            out[s, v] = res
            if v == 0: frei_ab = ex_i + 1; exit_i[s] = ex_i
    return out, fill_i, exit_i

# ------------------------------------------------------------------ Malaysian SnR (aus r564, unveraendert bis auf ATR-Zeile)
def htf_kerzen(D, tfmin):
    O, H, L, C, LM = D['O'], D['H'], D['L'], D['C'], D['LM']
    key = ((LM - 18 * 60) // tfmin) if tfmin >= 240 else LM // tfmin
    idx = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); end = np.r_[idx[1:], len(key)] - 1
    o, c = O[idx], C[end]; h = np.maximum.reduceat(H, idx); l = np.minimum.reduceat(L, idx)
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(np.maximum(h - l, np.abs(h - pc)), np.abs(l - pc))   # v1: 3-Arg-np.maximum = out-Parameter (Warnung)
    atr = pd.Series(tr).rolling(14).mean().to_numpy()
    return o, h, l, c, idx, end, atr

@numba.njit
def msnr(o, h, l, c, end, atr, H1, L1, C1, maxalter):
    """Verfolgt A/V-Level einer HTF auf 1-Min-Kerzen. Rueckgabe:
       ereignis-Listen (1-Min-Index, Level, Rolle +1 Unterst./-1 Widerst., Art 0 = erste Beruehrung fresh / 1 = Beruehrung nach Flip, HTF-ATR),
       je 1-Min-Kerze: naechste fresh Unterstuetzung unter / Widerstand ueber dem Kurs (NaN = keine), Storyline (+1/-1/0), ATR."""
    n1 = len(C1); nh = len(c); NMAX = 400
    lv = np.full(NMAX, np.nan); ro = np.zeros(NMAX, np.int64); fr = np.zeros(NMAX, np.bool_); fl = np.zeros(NMAX, np.bool_); geb = np.zeros(NMAX, np.int64); nl = 0
    ev_i = []; ev_lv = []; ev_ro = []; ev_art = []; ev_atr = []
    sup = np.full(n1, np.nan); res = np.full(n1, np.nan); story = np.zeros(n1, np.int64); atr1 = np.full(n1, np.nan)
    st = 0
    for b in range(1, nh):
        # (1) Level aus Kerze b-1 (Farbe) + b (Gegenfarbe) wird mit Schluss von b bestaetigt -> gilt ab end[b]+1
        neu_lv = np.nan; neu_ro = 0
        if c[b - 1] > o[b - 1] and c[b] < o[b]: neu_lv = c[b - 1]; neu_ro = -1
        elif c[b - 1] < o[b - 1] and c[b] > o[b]: neu_lv = c[b - 1]; neu_ro = 1
        if neu_lv == neu_lv:
            if nl == NMAX:
                for q in range(NMAX - 1): lv[q] = lv[q + 1]; ro[q] = ro[q + 1]; fr[q] = fr[q + 1]; fl[q] = fl[q + 1]; geb[q] = geb[q + 1]
                nl -= 1
            lv[nl] = neu_lv; ro[nl] = neu_ro; fr[nl] = True; fl[nl] = False; geb[nl] = b; nl += 1
        # (2) 1-Min-Kerzen der NAECHSTEN HTF-Kerze b+1: Docht-Beruehrungen, danach HTF-Schluss -> Flips
        if b + 1 >= nh: break
        a1 = end[b] + 1; e1 = end[b + 1]
        for j in range(a1, e1 + 1):
            bs = np.nan; br = np.nan; px = C1[j]
            for q in range(nl):
                if not fr[q]: continue
                if ro[q] == -1 and H1[j] >= lv[q]:
                    ev_i.append(j); ev_lv.append(lv[q]); ev_ro.append(-1); ev_art.append(1 if fl[q] else 0); ev_atr.append(atr[b]); fr[q] = False
                elif ro[q] == 1 and L1[j] <= lv[q]:
                    ev_i.append(j); ev_lv.append(lv[q]); ev_ro.append(1); ev_art.append(1 if fl[q] else 0); ev_atr.append(atr[b]); fr[q] = False
                if fr[q]:
                    if ro[q] == 1 and lv[q] <= px and (bs != bs or lv[q] > bs): bs = lv[q]
                    if ro[q] == -1 and lv[q] >= px and (br != br or lv[q] < br): br = lv[q]
            sup[j] = bs; res[j] = br; story[j] = st; atr1[j] = atr[b]
        # HTF-Schluss b+1: Koerper durch Level -> Flip (fresh), alte Level verwerfen
        cb = c[b + 1]; w = 0
        for q in range(nl):
            if b + 1 - geb[q] > maxalter: continue
            if ro[q] == -1 and cb > lv[q]: ro[q] = 1; fr[q] = True; fl[q] = True; st = 1
            elif ro[q] == 1 and cb < lv[q]: ro[q] = -1; fr[q] = True; fl[q] = True; st = -1
            lv[w] = lv[q]; ro[w] = ro[q]; fr[w] = fr[q]; fl[w] = fl[q]; geb[w] = geb[q]; w += 1
        nl = w
    return (np.array(ev_i), np.array(ev_lv), np.array(ev_ro), np.array(ev_art), np.array(ev_atr), sup, res, story, atr1)

