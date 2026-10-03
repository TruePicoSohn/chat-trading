# Runde 308 (Nacht-Zyklus 5): ICT / SMART-MONEY-KONZEPTE (bisher NICHT getestet): Silver Bullet (3 Fenster), Judas Swing, Power of Three, Midnight Open, 08:30-Open,
# NDOG/NWOG, CBDR- und Asien-Standardabweichungen, SMT-Divergenz (MNQ vs. ES / BTC vs. ETH), OTE 62-79 %, Premium/Discount, MSS mit Displacement nach Liquiditaets-Sweep,
# Breaker, Kill-Zone-Ausbruch, IPDA 20/40/60, First Presented FVG, Opening Range Gap (CE), ICT-Makrozeiten. Alle Zeiten New York. MNQ und BTC (BTC im NY-Raster, flat 16:00).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")

def tny(h, m=0): return ((h * 60 + m) - 1080) % 1440

def setups(X):
    O, H, L, C = X["O"], X["H"], X["L"], X["C"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]
    a = D.atr.to_numpy(); ph, pl, pc = (D[k].shift(1).to_numpy() for k in "hlc"); T = {}; ar = np.arange(S)
    sgn = lambda x: np.sign(np.nan_to_num(x)).astype(int)
    def erst2(u, d_):
        ent = np.where((u >= 0) & ((d_ < 0) | (u <= d_)), u, d_); return ent, np.where(ent < 0, 0, np.where((u >= 0) & (ent == u), 1, -1))
    def zurueck(lt, lh, lo, hi):
        u1 = erste(L < lt[:, None], lo, hi); d1 = erste(H > lh[:, None], lo, hi)
        u2 = erste((C > lt[:, None]) & (j > np.where(u1 < 0, M, u1)[:, None]), lo, hi); d2 = erste((C < lh[:, None]) & (j > np.where(d1 < 0, M, d1)[:, None]), lo, hi)
        return erst2(u2, d2)
    mo = O[:, tny(0)]; o830 = O[:, tny(8, 30)]
    # ---------------- FVG-Helfer (k-Minuten-Kerzen): erste FVG im Fenster, Einstieg sofort oder beim Ruecklauf in die Luecke
    def fvg(k, lo, hi, modus, bias=None, frist=30):
        nb = (hi - lo) // k
        if nb < 3: return -np.ones(S, int), np.zeros(S, int)
        st = np.arange(0, nb * k, k); bH = np.maximum.reduceat(H[:, lo:lo + nb * k], st, axis=1); bL = np.minimum.reduceat(L[:, lo:lo + nb * k], st, axis=1)
        bull = bL[:, 2:] > bH[:, :-2]; bear = bH[:, 2:] < bL[:, :-2]
        if bias is not None: bull &= (bias > 0)[:, None]; bear &= (bias < 0)[:, None]
        any_ = bull | bear; has = any_.any(1); f = np.argmax(any_, 1); dr = np.where(~has, 0, np.where(bull[ar, f], 1, -1))
        ende_bar = lo + (f + 3) * k - 1                                       # Schlussminute der dritten Kerze
        if modus == "sofort": return np.where(has, ende_bar, -1), dr
        top = np.where(dr > 0, bH[ar, f], bL[ar, f])                          # Grenze der Luecke, an der der Ruecklauf beginnt
        tr = erste(np.where((dr > 0)[:, None], L <= top[:, None], H >= top[:, None]) & (j > ende_bar[:, None]), 0, M)
        ok = has & (tr >= 0) & (tr <= np.minimum(ende_bar + frist, e - 5)); return np.where(ok, tr, -1), np.where(ok, dr, 0)
    # ---------------- 1 Silver Bullet: 3 Fenster x 1m/5m x Bias (keiner / Midnight-Open / Vortag) x Einstieg sofort/Ruecklauf
    for (h0, h1, nm) in ((3, 4, "03-04"), (10, 11, "10-11"), (14, 15, "14-15")):
        lo, hi = tny(h0), tny(h1)
        for k in (1, 5):
            for bn, bias in (("ohne Bias", None), ("Bias Midnight-Open", sgn(C[:, lo - 1] - mo)), ("Bias Vortag", sgn(pc - D.o.shift(1).to_numpy()))):
                for md in ("sofort", "Ruecklauf"):
                    T[f"Silver Bullet {nm} FVG {k}m {bn} {md}"] = fvg(k, lo, hi, md, bias)
    # ---------------- 2 Judas Swing: nach Midnight-Open zuerst X ATR in eine Richtung, dann Schluss zurueck durch das Midnight-Open -> Gegenrichtung
    for (lo, hi, nm) in ((tny(0), tny(5), "London 00-05"), (r0, r0 + 60, "NY 09:30-10:30")):
        ref = mo if nm.startswith("London") else O[:, r0]
        for x in (0.1, 0.2, 0.3):
            up = erste(H > (ref + x * a)[:, None], lo, hi); dn = erste(L < (ref - x * a)[:, None], lo, hi)
            s_ = erste((C < ref[:, None]) & (j > np.where(up < 0, M, up)[:, None]), lo, hi + 60); l_ = erste((C > ref[:, None]) & (j > np.where(dn < 0, M, dn)[:, None]), lo, hi + 60)
            s_ = np.where((up >= 0) & ((dn < 0) | (up < dn)), s_, -1); l_ = np.where((dn >= 0) & ((up < 0) | (dn < up)), l_, -1)
            T[f"Judas Swing {nm} {x} ATR"] = erst2(l_, s_)
    # ---------------- 3 Power of Three: Bias (Vortag / SMA20), Kurs um 09:30 auf der "falschen" Seite des Midnight-Open -> Einstieg in Bias-Richtung
    for bn, bias in (("Vortag", sgn(pc - D.o.shift(1).to_numpy())), ("SMA20", sgn(pc - D.c.rolling(20).mean().shift(1).to_numpy()))):
        man = sgn(C[:, r0 - 1] - mo) == -bias
        T[f"Power of Three ({bn}-Bias) 09:30"] = (np.where(man & (bias != 0), r0, -1), np.where(man, bias, 0))
        cr = erste((np.sign(C - mo[:, None]) == bias[:, None]) & (bias != 0)[:, None], r0, r0 + 120)
        T[f"Power of Three ({bn}-Bias) Rueckkehr ueber Midnight-Open"] = (np.where(man, cr, -1), np.where(man & (cr >= 0), bias, 0))
    # ---------------- 4/5 Midnight-Open und 08:30-Open als Magnet / als Ausbruch
    for ref, nm in ((mo, "Midnight-Open"), (o830, "08:30-Open")):
        dd = (C[:, r0 - 1] - ref) / a
        for x in (0.2, 0.4):
            T[f"{nm} Magnet (>{x} ATR entfernt)"] = (np.where(abs(dd) > x, r0, -1), np.where(abs(dd) > x, -sgn(dd), 0))
        T[f"{nm} Seite um 09:30 mitgehen"] = (np.where(dd != 0, r0, -1), sgn(dd))
    # ---------------- 6 NDOG / NWOG (Luecke Schluss Vortag 15:59 -> Eroeffnung 18:00): schliessen / mitgehen
    ndog = O[:, 0] - np.r_[np.nan, C[:-1, e - 1]]; wd = X["datum"].dayofweek.to_numpy()
    for nm, m in (("NDOG", np.ones(S, bool)), ("NWOG (Montag)", wd == 0)):
        big = m & (abs(ndog) > 0.05 * a)
        T[f"{nm} schliessen ab 18:00"] = (np.where(big, 1, -1), np.where(big, -sgn(ndog), 0)); T[f"{nm} mitgehen ab 18:00"] = (np.where(big, 1, -1), np.where(big, sgn(ndog), 0))
        T[f"{nm} schliessen ab 09:30"] = (np.where(big, r0, -1), np.where(big, sgn(np.r_[np.nan, C[:-1, e - 1]] - C[:, r0 - 1]), 0))
    # ---------------- 7 CBDR (Vortag 14:00-16:00 + 18:00-20:00) und 8 Asien-Spanne (19:00-24:00): Standardabweichungen
    cbh = np.maximum(np.r_[np.nan, H[:-1, tny(14):e].max(1)], H[:, 0:tny(20)].max(1)); cbl = np.minimum(np.r_[np.nan, L[:-1, tny(14):e].min(1)], L[:, 0:tny(20)].min(1)); cbr = cbh - cbl
    ash, asl = H[:, tny(19):tny(0)].max(1), L[:, tny(19):tny(0)].min(1); asr = ash - asl
    for nm, hh, ll, rr in (("CBDR", cbh, cbl, cbr), ("Asien 19-24", ash, asl, asr)):
        for sd in (1, 2, 3):
            T[f"{nm} {sd} SD faden (ab 02:00)"] = zurueck(ll - sd * rr, hh + sd * rr, tny(2), e - 30)
        T[f"{nm} Ausbruch mitgehen (ab 02:00)"] = erst2(erste(C > hh[:, None], tny(2), e - 30), erste(C < ll[:, None], tny(2), e - 30))
    # ---------------- 9 SMT-Divergenz mit Partner (ES fuer MNQ, ETH fuer BTC)
    pq = "ES" if X["mk"] == "MNQ" else "ETH"; Xq = matrizen(pq, "ny"); A, _ = ausrichten(X, Xq); Hq, Lq = A["H"], A["L"]
    for nm, lo_, hi_ in (("Uebernacht-Extrem", 0, r0), ("Vortages-Extrem", None, None), ("erste Stunde", r0, r0 + 60)):
        if lo_ is None:
            lv_h, lv_l = ph, pl; qa = pd.Series(np.nanmax(Hq[:, r0:e], 1)).shift(1).to_numpy(); qb = pd.Series(np.nanmin(Lq[:, r0:e], 1)).shift(1).to_numpy(); s0 = r0
        else:
            lv_h, lv_l = H[:, lo_:hi_].max(1), L[:, lo_:hi_].min(1); qa, qb = np.nanmax(Hq[:, lo_:hi_], 1), np.nanmin(Lq[:, lo_:hi_], 1); s0 = hi_
        rqH = np.fmax.accumulate(np.where(j >= s0, Hq, -np.inf), 1); rqL = np.fmin.accumulate(np.where(j >= s0, Lq, np.inf), 1)
        l_ = erste((L < lv_l[:, None]) & (rqL > qb[:, None]), s0, e - 30); s_ = erste((H > lv_h[:, None]) & (rqH < qa[:, None]), s0, e - 30)
        T[f"SMT {X['mk']}/{pq} am {nm}"] = erst2(l_, s_)
        T[f"SMT {X['mk']}/{pq} am {nm} (gegen)"] = (lambda en_, dr_: (en_, -dr_))(*erst2(l_, s_))
    # ---------------- 10 OTE: Impuls ab 09:30 (erste 30 Min > 0,3 ATR), Ruecklauf in 62-79 % -> Einstieg bei 70,5 %
    for mins in (15, 30, 60):
        hi_, lo_ = H[:, r0:r0 + mins].max(1), L[:, r0:r0 + mins].min(1); up = C[:, r0 + mins - 1] - O[:, r0] > 0; imp = (hi_ - lo_) > 0.3 * a
        lvl = np.where(up, hi_ - 0.705 * (hi_ - lo_), lo_ + 0.705 * (hi_ - lo_))
        tl = erste(np.where(up[:, None], L <= lvl[:, None], H >= lvl[:, None]), r0 + mins, e - 60)
        T[f"OTE 70,5 % nach Impuls {mins} Min"] = (np.where(imp, tl, -1), np.where(imp & (tl >= 0), np.where(up, 1, -1), 0))
    # ---------------- 11 Premium/Discount im Vortagesbereich mit Bias
    eq = (ph + pl) / 2; bias = sgn(pc - D.c.rolling(20).mean().shift(1).to_numpy()); pz = sgn(C[:, r0 - 1] - eq)
    T["Discount + bullischer Bias / Premium + baerischer Bias"] = (np.where(pz == -bias, r0, -1), np.where(pz == -bias, bias, 0))
    T["Premium/Discount ohne Bias -> Gleichgewicht anlaufen"] = (np.where(pz != 0, r0, -1), -pz)
    # ---------------- 12 MSS mit Displacement nach Liquiditaets-Sweep
    rg5 = pd.DataFrame(H - L).rolling(20, min_periods=10).mean().shift(1).to_numpy() if False else None
    for lvn, (lh, ll) in (("Uebernacht", (H[:, 0:r0].max(1), L[:, 0:r0].min(1))), ("Vortag", (ph, pl))):
        for k in (1, 5):
            sw_h = erste(H > lh[:, None], r0, e - 60); sw_l = erste(L < ll[:, None], r0, e - 60)
            body = np.abs(C - O); avgb = pd.DataFrame(body).T.rolling(30, min_periods=10).mean().shift(1).T.to_numpy()
            disp_dn = (C - O < -2.5 * avgb * (1 if k == 1 else 2)); disp_up = (C - O > 2.5 * avgb * (1 if k == 1 else 2))
            s_ = erste(disp_dn & (j > np.where(sw_h < 0, M, sw_h)[:, None]), r0, e - 30); l_ = erste(disp_up & (j > np.where(sw_l < 0, M, sw_l)[:, None]), r0, e - 30)
            T[f"MSS mit Displacement nach Sweep {lvn} (Staerke {k})"] = erst2(l_, s_)
    # ---------------- 13 Breaker: Level gebrochen, zurueck getestet -> mit
    for lvn, (lh, ll) in (("Uebernacht", (H[:, 0:r0].max(1), L[:, 0:r0].min(1))), ("Vortag", (ph, pl))):
        bu = erste(C > lh[:, None], r0, e - 60); bd = erste(C < ll[:, None], r0, e - 60)
        rtu = erste((L <= lh[:, None]) & (j > np.where(bu < 0, M, bu)[:, None]), r0, e - 30); rtd = erste((H >= ll[:, None]) & (j > np.where(bd < 0, M, bd)[:, None]), r0, e - 30)
        T[f"Breaker-Retest {lvn}"] = erst2(np.where(bu >= 0, rtu, -1), np.where(bd >= 0, rtd, -1))
    # ---------------- 14 Kill-Zone-Ausbruch
    for (h0, h1, nm) in ((2, 5, "London 02-05"), (7, 10, "NY 07-10")):
        kh, kl = H[:, tny(h0):tny(h1)].max(1), L[:, tny(h0):tny(h1)].min(1)
        T[f"Kill-Zone {nm} Ausbruch"] = erst2(erste(C > kh[:, None], tny(h1), e - 30), erste(C < kl[:, None], tny(h1), e - 30))
        T[f"Kill-Zone {nm} Fehlausbruch"] = zurueck(kl, kh, tny(h1), e - 30)
    # ---------------- 15 IPDA 20/40/60: Lage im Bereich -> Ziel gegenueberliegende Seite
    for n_ in (20, 40, 60):
        hh, ll = D.h.rolling(n_).max().shift(1).to_numpy(), D.l.rolling(n_).min().shift(1).to_numpy(); posr = (C[:, r0 - 1] - ll) / (hh - ll)
        T[f"IPDA {n_} Tage: Extremzone (<20 %/>80 %) faden"] = (np.where((posr < 0.2) | (posr > 0.8), r0, -1), np.where(posr < 0.2, 1, np.where(posr > 0.8, -1, 0)))
        T[f"IPDA {n_} Tage: Extremzone mitgehen"] = (np.where((posr < 0.2) | (posr > 0.8), r0, -1), np.where(posr < 0.2, -1, np.where(posr > 0.8, 1, 0)))
    # ---------------- 16 Vortages-Kerzen-Bias + FVG in Bias-Richtung
    vb = np.where(pc > np.r_[np.nan, ph[:-1]], 1, np.where(pc < np.r_[np.nan, pl[:-1]], -1, 0))
    T["Tagesbias (Schluss ueber/unter Vorvortag) + erste FVG 5m"] = fvg(5, r0, e - 60, "Ruecklauf", vb, 60)
    # ---------------- 17 First Presented FVG nach 09:30
    T["First Presented FVG 1m (09:30-10:00) mit"] = fvg(1, r0, r0 + 30, "Ruecklauf", None, 60)
    en_, dr_ = fvg(1, r0, r0 + 30, "Ruecklauf", None, 60); T["First Presented FVG 1m gegen"] = (en_, -dr_)
    # ---------------- 18 Opening Range Gap (16:00 Vortag -> 09:30): zum CE (50 %) bzw. mitgehen
    org = O[:, r0] - pc
    T["Opening Range Gap -> CE (Fuellung)"] = (np.where(abs(org) > 0.1 * a, r0, -1), np.where(abs(org) > 0.1 * a, -sgn(org), 0))
    T["Opening Range Gap mitgehen"] = (np.where(abs(org) > 0.1 * a, r0, -1), np.where(abs(org) > 0.1 * a, sgn(org), 0))
    # ---------------- 19 ICT-Makrozeiten: Richtung der Makro-Bewegung mitgehen/faden
    for (h0, m0, h1, m1) in ((9, 50, 10, 10), (10, 50, 11, 10), (13, 10, 13, 40), (15, 15, 15, 45)):
        lo, hi = tny(h0, m0), tny(h1, m1); mv = C[:, hi - 1] - O[:, lo]
        if hi >= e - 5: continue
        T[f"Makro {h0:02d}:{m0:02d}-{h1:02d}:{m1:02d} mitgehen"] = (np.where(mv != 0, hi, -1), sgn(mv)); T[f"Makro {h0:02d}:{m0:02d}-{h1:02d}:{m1:02d} faden"] = (np.where(mv != 0, hi, -1), -sgn(mv))
    return T

if __name__ == "__main__":
    import rahmen304
    alt = rahmen304.matrizen
    rahmen304.matrizen = lambda mk, raster=None: alt(mk, raster or "ny")     # ICT ist an New-York-Zeiten gebunden -> BTC auch im NY-Raster
    lauf("r308", ("MNQ", "BTC"), setups, seed=308)
