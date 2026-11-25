# r567: Volumen-Strategien mit der GEPRUEFTEN Maschine (ict_lib v2) auf ECHTEM MNQ 2019-2026 (Databento, angepasst), Gegenrichtung als Kontrolle.
# Vorbefund r250 (alte Maschine, 2021-26, ~20.000 Varianten): Volumenprofil ohne Kante (Lektion 19). Hier kompakter Neutest + neue Volumen-Ideen.
# Profil = Vortages-RTH (09:30-16:00 NY), Volumen jeder 1-Min-Kerze gleichmaessig ueber ihre Preisspanne verteilt, Klassenbreite ~0,02 % des Kurses,
# Value Area 70 % (Standard: ab POC jeweils 2 Klassen oben/unten vergleichen). ATR = 14-Tage-Mittel der RTH-Spanne (nur Vortage).
#   VA1 80-%-Regel: Eroeffnung ausserhalb VA, dann 1 bzw. 2 aufeinanderfolgende 30-Min-Schluesse in der VA (bis 13:00) -> Markt Richtung Gegenkante; Ziel Gegenkante oder 2R
#   VA2 Abpraller an VAH/VAL (Eroeffnung in der VA): Limit an der Kante (erste Beruehrung bis 15:00), Stop 0,1/0,2 ATR hinter der Kante, Ziel POC oder 2R
#   VA3 Ausbruch mit Akzeptanz: erster 30-Min-Schluss ausserhalb der VA (10:00-13:00) -> Markt, Stop 0,1 ATR innerhalb der Kante, Ziel 1R/2R/15:55
#   VA4 Fehlausbruch: Kurs > VAH + 0,1 ATR, dann 5-Min-Schluss zurueck in der VA (bis 13:00) -> Markt Richtung POC, Stop ueber dem Ausbruchs-Hoch, Ziel POC oder 2R
#   VA5 nackter POC als Magnet: um 09:35 naechster unberuehrter POC der letzten 10 Tage innerhalb 1 ATR -> Markt dorthin, Ziel POC, Stop halbe Distanz
#   RV1 ORB 15/30 Min nur bei hohem relativem Volumen (Volumen der Spanne / Mittel 20 Vortage > 1,2 bzw. 1,5) -> Ausbruch per Schluss bis 11:30, Stop Gegenseite; Vergleich ohne Filter
#   RV2 Volumen-Klimax (5 Min, 10:00-15:00): Volumen > Mittel + 3 Sigma (letzte 100 Kerzen) und Spanne > 1,5x Mittel -> GEGEN die Kerze, Stop hinter ihrem Extrem, Ziel 1R/2R
# VORAB FESTGELEGTE AUSSERTEST-REGEL: jede Variante mit N >= 100 und PF >= 1,10 in 2019-22 UND 2023-26 ("mit") wird automatisch auf NQ 2010-2018 (Kosten kursproportional)
# geprueft; bestanden, wenn dort PF >= 1,10.
import sys, os, itertools, time; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
import ict_lib as I
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)

def vorbereiten(pfad):
    D = I.lade_daten(pfad); RAWD = pd.read_parquet(pfad, columns=["v", "c"]); V = RAWD.v.to_numpy(np.float64)
    D["CROH"] = RAWD.c.to_numpy(np.float64)          # Rohkurs (Fehler v1: Klassenbreite/Kostenfaktor aus rueckwaerts angepasstem Kurs, NQ 2010 ~3x zu hoch)
    O, H, L, C, MI, TAG, WT = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "WT"))
    rth = (MI >= 570) & (MI < 960) & (WT < 5)
    idx = np.flatnonzero(rth); tg = TAG[idx]; u, st = np.unique(tg, return_index=True); en = np.r_[st[1:], len(idx)]
    tage = []
    for t_, a, b in zip(u, st, en):
        ii = idx[a:b]
        if len(ii) < 300: continue
        tage.append((int(t_), ii))
    prof = []                                                      # je Tag: VAL, VAH, POC, Spanne
    for t_, ii in tage:
        px = D["CROH"][ii].mean(); bw = max(0.25, round(px * 0.0002 / 0.25) * 0.25)
        lo = np.floor(L[ii] / bw).astype(np.int64); hi = np.floor(H[ii] / bw).astype(np.int64); base = lo.min()
        vol = np.zeros(hi.max() - base + 1)
        nb = hi - lo + 1
        for a_, n_, v_ in zip(lo - base, nb, V[ii]): vol[a_:a_ + n_] += v_ / n_
        p = int(np.argmax(vol)); lo_i = hi_i = p; acc = vol[p]; tot = vol.sum()
        while acc < 0.7 * tot and (lo_i > 0 or hi_i < len(vol) - 1):
            up = vol[hi_i + 1:hi_i + 3].sum() if hi_i < len(vol) - 1 else -1; dn = vol[max(0, lo_i - 2):lo_i].sum() if lo_i > 0 else -1
            if up >= dn: k = min(2, len(vol) - 1 - hi_i); acc += vol[hi_i + 1:hi_i + 1 + k].sum(); hi_i += k
            else: k = min(2, lo_i); acc += vol[lo_i - k:lo_i].sum(); lo_i -= k
        prof.append(((base + lo_i) * bw, (base + hi_i + 1) * bw, (base + p + 0.5) * bw, H[ii].max() - L[ii].min(), V[ii[:30]].sum(), V[ii[:15]].sum()))
    return D, V, tage, np.array(prof)

def setups(D, V, tage, prof, art, p1, p2, p3):
    O, H, L, C, MI = D["O"], D["H"], D["L"], D["C"], D["MI"]
    P, Dd, T, E, S, RR, A = [], [], [], [], [], [], []
    def add(i, d, typ, e, s, rr, gueltig=1):
        P.append(i); Dd.append(d); T.append(typ); E.append(e); S.append(s); RR.append(rr); A.append(i + gueltig)
    atr = pd.Series(prof[:, 3]).rolling(14).mean().shift(1).to_numpy()            # nur Vortage
    rvm = {n: pd.Series(prof[:, 4] if n == 30 else prof[:, 5]).rolling(20).mean().shift(1).to_numpy() for n in (15, 30)}   # einmal statt je Tag
    for k in range(15, len(tage)):
        t_, ii = tage[k]; VAL, VAH, POC = prof[k - 1, 0], prof[k - 1, 1], prof[k - 1, 2]; a = atr[k]
        if not np.isfinite(a) or VAH <= VAL: continue
        mi = MI[ii]; o0 = O[ii[0]]
        def bis(hhmm): return ii[mi < hhmm]
        if art == "VA1" and (o0 < VAL or o0 > VAH):
            d = 1 if o0 < VAL else -1; zaehl = 0
            for e30 in ii[(mi % 30 == 29) & (mi < 780)]:
                zaehl = zaehl + 1 if VAL < C[e30] < VAH else 0
                if zaehl >= p1:
                    ext = L[ii[0]:e30 + 1].min() if d == 1 else H[ii[0]:e30 + 1].max(); s = ext - d * 0.5; ref = C[e30]
                    zi = VAH if d == 1 else VAL; rr = (zi - ref) * d / max((ref - s) * d, 1e-9) if p2 == "Kante" else 2.0
                    if rr > 0.2: add(e30 + 1, d, 1, 0.0, s, rr)
                    break
        elif art == "VA2" and VAL < o0 < VAH:
            # Fehler v0: zwei gleichzeitige Limits wuerden in Listen- statt Beruehrungsreihenfolge abgearbeitet -> zuerst beruehrte Kante (1 Tick durch) bestimmen
            for j in ii[(mi >= 571) & (mi < 900)]:
                ob, un = H[j] >= VAH + 0.25, L[j] <= VAL - 0.25
                if ob and un: break                                   # beide in derselben Minute -> unklar, auslassen
                if ob or un:
                    d, lvl = (-1, VAH) if ob else (1, VAL)
                    s = lvl - d * p1 * a; rr = (POC - lvl) * d / (p1 * a) if p2 == "POC" else 2.0
                    if rr > 0.2: add(j, d, 0, lvl, s, rr, gueltig=1)   # Limit lag schon; Fuellung in dieser Minute (sim prueft 1 Tick durch)
                    break
        elif art == "VA3":
            for e30 in ii[(mi % 30 == 29) & (mi >= 599) & (mi < 780)]:
                if C[e30] > VAH or C[e30] < VAL:
                    d = 1 if C[e30] > VAH else -1; s = (VAH - 0.1 * a) if d == 1 else (VAL + 0.1 * a); add(e30 + 1, d, 1, 0.0, s, p1); break
        elif art == "VA4":
            raus = 0; ext = 0.0
            for j in ii[mi < 780]:
                if raus == 0 and H[j] > VAH + 0.1 * a: raus = -1; ext = H[j]
                elif raus == 0 and L[j] < VAL - 0.1 * a: raus = 1; ext = L[j]
                elif raus != 0:
                    ext = max(ext, H[j]) if raus == -1 else min(ext, L[j])
                    if MI[j] % 5 == 4 and VAL < C[j] < VAH:
                        s = ext - raus * 0.5; rr = (POC - C[j]) * raus / max((C[j] - s) * raus, 1e-9) if p1 == "POC" else 2.0
                        if rr > 0.2: add(j + 1, raus, 1, 0.0, s, rr)
                        break
        elif art == "VA5":
            j = ii[mi == 574]
            if len(j) == 0: continue
            j = j[0]; px = C[j]; best = None
            heute5 = ii[mi < 575]
            for q in range(max(0, k - 10), k):                      # inkl. gestern (Fehler v0: gestern fehlte)
                poc_q = prof[q, 2]
                beruehrt = any(L[tage[r][1]].min() <= poc_q <= H[tage[r][1]].max() for r in range(q + 1, k)) or (L[heute5].min() <= poc_q <= H[heute5].max())
                if not beruehrt and abs(poc_q - px) <= a and (best is None or abs(poc_q - px) < abs(best - px)): best = poc_q
            if best is not None and abs(best - px) > 4:
                d = 1 if best > px else -1; dist = abs(best - px); add(j + 1, d, 1, 0.0, px - d * 0.5 * dist, 2.0)
        elif art == "RV1":
            n_or = p1; rv_mittel = rvm[n_or]
            rv = (V[ii[:n_or]].sum()) / rv_mittel[k] if np.isfinite(rv_mittel[k]) and rv_mittel[k] > 0 else np.nan
            if p2 > 0 and not (rv > p2): continue
            orh, orl = H[ii[:n_or]].max(), L[ii[:n_or]].min()
            for j in ii[n_or:]:
                if MI[j] >= 690: break
                if C[j] > orh: add(j + 1, 1, 1, 0.0, orl - 0.5, p3); break
                if C[j] < orl: add(j + 1, -1, 1, 0.0, orh + 0.5, p3); break
    if art == "RV2":
        o5, h5, l5, c5, i05, i15 = I.tf_kerzen(D, 5); v5 = np.add.reduceat(V, i05); rg = h5 - l5; mi5 = MI[i15]
        r5 = np.flatnonzero((MI[i05] >= 570) & (mi5 < 960) & (D["WT"][i15] < 5))          # Statistik NUR ueber RTH-Kerzen (Fehler v0: Nacht gemischt)
        mv = np.full(len(v5), np.nan); sv = mv.copy(); mr = mv.copy()
        mv[r5] = pd.Series(v5[r5]).rolling(100).mean().shift(1).to_numpy(); sv[r5] = pd.Series(v5[r5]).rolling(100).std().shift(1).to_numpy()
        mr[r5] = pd.Series(rg[r5]).rolling(100).mean().shift(1).to_numpy()
        for b in np.flatnonzero((v5 > mv + 3 * sv) & (rg > 1.5 * mr) & (mi5 >= 600) & (mi5 < 900) & (D["WT"][i15] < 5)):
            d = -1 if c5[b] > o5[b] else 1; s = (h5[b] + 0.5) if d == -1 else (l5[b] - 0.5); add(i15[b] + 1, d, 1, 0.0, s, p1)
    if not P: return None
    P = np.array(P, np.int64); o_ = np.argsort(P, kind="stable")
    return tuple(np.array(x)[o_].astype(t) for x, t in ((P, np.int64), (Dd, np.int64), (T, np.int64), (E, float), (S, float), (RR, float), (A, np.int64)))

GRID = [("VA1", 1, "Kante", None), ("VA1", 2, "Kante", None), ("VA1", 1, "2R", None), ("VA1", 2, "2R", None),
        ("VA2", 0.1, "POC", None), ("VA2", 0.2, "POC", None), ("VA2", 0.1, "2R", None), ("VA2", 0.2, "2R", None),
        ("VA3", 1.0, None, None), ("VA3", 2.0, None, None), ("VA3", 0.0, None, None),
        ("VA4", "POC", None, None), ("VA4", "2R", None, None), ("VA5", None, None, None)]
GRID += [("RV1", n, f, rr) for n, f, rr in itertools.product((15, 30), (0.0, 1.2, 1.5), (1.0, 2.0, 0.0))]
GRID += [("RV2", rr, None, None) for rr in (1.0, 2.0)]

def lauf(D, su, kost=1.74, rmin=4.0, rmax=150.0):
    out, fi, ex = I.sim(*su, D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], kost, 955, rmin, rmax); return out, fi

if __name__ == "__main__":
    t0 = time.time()
    D, V, tage, prof = vorbereiten("daten/mnq_1m_db.parquet"); JAHR = D["JAHR"]
    print(f"MNQ: {len(tage)} RTH-Tage, Profile berechnet ({time.time() - t0:.0f}s). Beispiel letzter Tag VAL/VAH/POC:", prof[-1, :3].round(2))
    zeilen = []
    for gi, g in enumerate(GRID):
        su = setups(D, V, tage, prof, *g)
        if su is None: continue
        out, fi = lauf(D, su); ok = fi >= 0; jj = JAHR[fi[ok]]
        for v, vn in ((0, "mit"), (1, "gegen")):
            x = out[ok, v]; m = ~np.isnan(x); x, j_ = x[m], jj[m]
            if len(x) < 30: continue
            zeilen.append({"g": gi, "Setup": g[0], "P1": g[1], "P2": g[2], "P3": g[3], "Richtung": vn, "N": len(x), "N/J": round(len(x) / 7.5), "Pkt/Trade": round(x.mean(), 2),
                           "PF": round(pf(x), 2), "PF 19-22": round(pf(x[j_ <= 2022]), 2), "PF 23-26": round(pf(x[j_ >= 2023]), 2),
                           "Jahre+": int(sum(x[j_ == y].sum() > 0 for y in range(2019, 2027)))})
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r567_volumen_mnq.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
    print(R.to_string(index=False))
    for vn in ("mit", "gegen"):
        X = R[R.Richtung == vn]; b = (X.N >= 100) & (X["PF 19-22"] >= 1.1) & (X["PF 23-26"] >= 1.1)
        print(f"{vn:6s}: {len(X)} Varianten, beide Haelften >= 1,1: {b.sum()}, Median-PF {X.PF.median():.2f}")
    kand = R[(R.Richtung == "mit") & (R.N >= 100) & (R["PF 19-22"] >= 1.1) & (R["PF 23-26"] >= 1.1)]
    print(f"\n=== Vorab festgelegter Aussertest NQ 2010-2018 (Kosten kursproportional) fuer {len(kand)} Kandidaten ===")
    if len(kand):
        Dn, Vn, tn, pn = vorbereiten("daten/nq_1m_db.parquet"); Jn = Dn["JAHR"]
        kurs = pd.Series(Dn["CROH"]).groupby(Jn).median()
        for _, r in kand.iterrows():
            g = GRID[int(r.g)]                                       # Fehler v0: Zuordnung ueber str(None) vs. NaN schlug fehl
            su = setups(Dn, Vn, tn, pn, *g); res = []
            for y in range(2010, 2019):
                m = Jn[np.minimum(su[0], len(Jn) - 1)] == y
                if m.sum() == 0: continue
                f = kurs[y] / 20000.0; out, fi = lauf(Dn, tuple(x[m] for x in su), 1.74 * f, 4.0 * f, 150.0 * f)
                x = out[fi >= 0, 0]; x = x[~np.isnan(x)] / f; res.append((y, x))
            x = np.concatenate([a for _, a in res])
            print(f"  {g}: NQ 2010-18 N {len(x)} PF {pf(x):.2f} Jahre+ {sum(a.sum() > 0 for _, a in res)}/{len(res)} -> {'BESTANDEN' if pf(x) >= 1.1 else 'nicht bestanden'} | "
                  + " ".join(f"{y % 100}:{pf(a):.2f}" for y, a in res))
    print(f"Laufzeit {time.time() - t0:.0f}s")
