# r574: ~100 regelbasierte Intraday-Strategien (ueber Einzel-Indikatoren hinaus), 16-Jahre-Protokoll, gepruefte Maschine (ict_lib v2), Gegenrichtung als Kontrolle.
# Zeitraeume: NQ 2010-2018 (Kosten/R kursproportional zum Rohkurs) | MNQ 2019-2022 | MNQ 2023-2026. Einstieg Markt zur naechsten Minute nach dem Signal (nur Daten bis dahin),
# raus spaetestens 15:55. Stop: Tages-Regeln 0,25 x Tages-ATR (14 Tage RTH-Spanne, nur Vortage); Kerzen-Regeln 1 x ATR14 der Zeitebene. Ziel 2R oder 15:55.
# VORAB FESTGELEGT: bestanden = PF >= 1,10 in allen drei Zeitraeumen und N >= 100 je Zeitraum; Kalibrierung ueber "gegen".
import sys, itertools, time, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, talib as ta
import ict_lib as I
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
def kreuz_auf(x, lvl): return (x > lvl) & (np.r_[np.nan, x[:-1]] <= lvl)
def kreuz_ab(x, lvl): return (x < lvl) & (np.r_[np.nan, x[:-1]] >= lvl)

def vorbereiten(pfad):
    D = I.lade_daten(pfad); R = pd.read_parquet(pfad, columns=["v", "c"]); D["V"] = R.v.to_numpy(np.float64); D["CROH"] = R.c.to_numpy(np.float64)
    O, H, L, C, MI, TAG, WT = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "WT"))
    idx = np.flatnonzero((MI >= 570) & (MI < 960) & (WT < 5)); u, st = np.unique(TAG[idx], return_index=True); en = np.r_[st[1:], len(idx)]
    tage = [(int(t_), idx[a:b]) for t_, a, b in zip(u, st, en) if b - a >= 300]
    T = pd.DataFrame({"tag": [t for t, _ in tage], "o": [O[ii[0]] for _, ii in tage], "h": [H[ii].max() for _, ii in tage], "l": [L[ii].min() for _, ii in tage],
                      "c": [C[ii[-1]] for _, ii in tage], "c_roh": [D["CROH"][ii[-1]] for _, ii in tage], "wt": [WT[ii[0]] for _, ii in tage]})
    T["atr"] = (T.h - T.l).rolling(14).mean().shift(1)
    datum = pd.Timestamp("2000-01-01") + pd.to_timedelta(T.tag, unit="D"); T["monat"] = datum.dt.month.to_numpy()
    T["erster_im_monat"] = T.monat != T.monat.shift(1)
    # Fix (test_neu T9b): letzter Handelstag aus dem NYSE-Kalender (vorab bekannt), NICHT aus der naechsten Datenzeile (= Zukunftswissen aus den Daten)
    import holidays; hol = holidays.financial_holidays("NYSE", years=range(2009, 2028))
    def _letzter(x):
        d = x + pd.Timedelta(days=1)
        while d.month == x.month:
            if d.weekday() < 5 and d.date() not in hol: return False
            d += pd.Timedelta(days=1)
        return True
    T["letzter_im_monat"] = [_letzter(x) for x in datum]
    on_h, on_l = [], []
    for k in range(len(tage)):
        if k == 0: on_h.append(np.nan); on_l.append(np.nan); continue
        nacht = np.arange(tage[k - 1][1][-1] + 1, tage[k][1][0])
        on_h.append(H[nacht].max() if len(nacht) > 30 else np.nan); on_l.append(L[nacht].min() if len(nacht) > 30 else np.nan)
    T["on_h"], T["on_l"] = on_h, on_l
    TF = {}
    for tf in (5, 15, 60):
        o, h, l, c, i0, i1 = I.tf_kerzen(D, tf); v = np.add.reduceat(D["V"], i0)
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(np.maximum(h - l, np.abs(h - pc)), np.abs(l - pc)); atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
        TF[tf] = dict(o=o, h=h, l=l, c=c, v=v, i0=i0, i1=i1, atr=atr, mi=MI[i1], tag=TAG[i1], wt=WT[i1])
    return D, tage, T, TF

def strategien(D, tage, T, TF):
    """Liefert {Name: (P, d, Stopabstand)} - P = 1-Min-Index des Markt-Einstiegs."""
    O, H, L, C, MI = D["O"], D["H"], D["L"], D["C"], D["MI"]; S = {}
    def add(name, P, d, sd):
        S.setdefault(name, ([], [], [])); S[name][0].append(P); S[name][1].append(d); S[name][2].append(sd)
    def minute(ii, hhmm):
        j = ii[MI[ii] == hhmm]; return int(j[0]) if len(j) else None
    rg = (T.h - T.l).to_numpy()
    for k in range(15, len(tage)):
        t_, ii = tage[k]; r = T.iloc[k]; a = r.atr; pr = T.iloc[k - 1]
        if not np.isfinite(a) or a <= 0: continue
        sd = 0.25 * a; o0 = r.o
        # A Eroeffnungsimpuls: Bewegung der ersten N Min > k ATR -> folgen
        for N in (5, 15, 30):
            j = minute(ii, 570 + N - 1)
            if j is None: continue
            mv = C[j] - o0
            for kk in (0.15, 0.3, 0.5):
                if abs(mv) > kk * a: add(f"A Eroeffnungsimpuls {N}m >{kk}ATR", j + 1, int(np.sign(mv)), sd)
        # B Gap-Fade (Richtung Vortagesschluss) um 09:35; C Gap + erste 15 Min bestaetigen -> folgen
        gap = o0 - pr.c; j5 = minute(ii, 574); j15 = minute(ii, 584)
        for kk in (0.1, 0.25, 0.5, 0.75):
            if j5 is not None and abs(gap) > kk * a: add(f"B Gap-Fade >{kk}ATR", j5 + 1, int(-np.sign(gap)), sd)
        for kk in (0.1, 0.25):
            if j15 is not None and abs(gap) > kk * a and np.sign(C[j15] - o0) == np.sign(gap): add(f"C Gap+15m-Bestaetigung >{kk}ATR", j15 + 1, int(np.sign(gap)), sd)
        # D Uhrzeit-Momentum: Richtung (Kurs - Eroeffnung), wenn > x ATR
        for hhmm, lbl in ((600, "10:00"), (630, "10:30"), (660, "11:00"), (720, "12:00"), (780, "13:00"), (840, "14:00"), (900, "15:00")):
            j = minute(ii, hhmm - 1)
            if j is None: continue
            mv = C[j] - o0
            for kk in (0.2, 0.4):
                if abs(mv) > kk * a: add(f"D Momentum {lbl} >{kk}ATR", j + 1, int(np.sign(mv)), sd)
        # E Mittagsumkehr: Bewegung 11:30-13:30 > k ATR -> um 13:30 dagegen
        j1, j2 = minute(ii, 689), minute(ii, 809)
        if j1 is not None and j2 is not None:
            mv = C[j2] - C[j1]
            for kk in (0.1, 0.2, 0.3):
                if abs(mv) > kk * a: add(f"E Mittagsumkehr >{kk}ATR", j2 + 1, int(-np.sign(mv)), sd)
        # F Eroeffnung ausserhalb der Nachtspanne -> folgen (09:31 bzw. nach 5-Min-Bestaetigung)
        if np.isfinite(r.on_h) and j5 is not None:
            if o0 > r.on_h:
                add("F ausserhalb Nachtspanne eroeffnet 09:31", ii[0] + 1, 1, sd)
                if C[j5] > r.on_h: add("F ausserhalb Nachtspanne + 5m", j5 + 1, 1, sd)
            if o0 < r.on_l:
                add("F ausserhalb Nachtspanne eroeffnet 09:31", ii[0] + 1, -1, sd)
                if C[j5] < r.on_l: add("F ausserhalb Nachtspanne + 5m", j5 + 1, -1, sd)
        # H Inside Day / NR4 / NR7 -> Ausbruch Vortagesspanne (1-Min-Schluss) folgen
        flags = {"H Inside Day": pr.h < T.iloc[k - 2].h and pr.l > T.iloc[k - 2].l, "H NR4": rg[k - 1] <= rg[k - 4:k].min(), "H NR7": rg[k - 1] <= rg[k - 7:k].min()}
        for nm, fl in flags.items():
            if not fl: continue
            for j in ii[(MI[ii] >= 575) & (MI[ii] < 900)]:
                if C[j] > pr.h: add(nm, j + 1, 1, sd); break
                if C[j] < pr.l: add(nm, j + 1, -1, sd); break
        # I Vortagesschluss als Magnet um 10:00
        j = minute(ii, 599)
        if j is not None and abs(C[j] - pr.c) > 0.3 * a: add("I Vortagesschluss-Magnet 10:00", j + 1, int(-np.sign(C[j] - pr.c)), sd)
        # P Initial-Balance (60 Min) Ausbruch per 5-Min-Schluss nach 10:30
        ib = ii[MI[ii] < 630]
        if len(ib) > 50:
            ibh, ibl = H[ib].max(), L[ib].min()
            for j in ii[(MI[ii] >= 634) & (MI[ii] < 900) & (MI[ii] % 5 == 4)]:
                if C[j] > ibh: add("P IB-Ausbruch", j + 1, 1, sd); break
                if C[j] < ibl: add("P IB-Ausbruch", j + 1, -1, sd); break
        # R Wochentag long 10:00 bzw. 09:35 -> 15:55 ; S Monatswechsel
        wd = ["Mo", "Di", "Mi", "Do", "Fr"][int(r.wt)]
        for hhmm, lbl in ((599, "10:00"), (574, "09:35")):
            j = minute(ii, hhmm)
            if j is not None: add(f"R {wd} long ab {lbl}", j + 1, 1, sd)
        j = minute(ii, 599)
        if j is not None and r.erster_im_monat: add("S erster Handelstag im Monat long", j + 1, 1, sd)
        if j is not None and r.letzter_im_monat: add("S letzter Handelstag im Monat long", j + 1, 1, sd)
        # T Volatilitaetsphase: nach grossem Tag (Spanne > 1,5 ATR) erste 30 Min faden / folgen; nach ruhigem Tag (< 0,6 ATR) Vortagesausbruch folgen
        j30 = minute(ii, 599)
        if j30 is not None and rg[k - 1] > 1.5 * a:
            mv = C[j30] - o0
            if abs(mv) > 0.1 * a: add("T nach grossem Tag 30m faden", j30 + 1, int(-np.sign(mv)), sd); add("T nach grossem Tag 30m folgen", j30 + 1, int(np.sign(mv)), sd)
        if rg[k - 1] < 0.6 * a:
            for j in ii[(MI[ii] >= 575) & (MI[ii] < 900)]:
                if C[j] > pr.h: add("T nach ruhigem Tag Ausbruch", j + 1, 1, sd); break
                if C[j] < pr.l: add("T nach ruhigem Tag Ausbruch", j + 1, -1, sd); break
        # V 5-Min-ORB-Fehlausbruch: Bruch der ersten 5 Min, dann Schluss zurueck in der Spanne -> Gegenrichtung
        orb = ii[MI[ii] < 575]
        if len(orb) >= 4:
            oh, ol = H[orb].max(), L[orb].min(); raus = 0
            for j in ii[(MI[ii] >= 575) & (MI[ii] < 720)]:
                if raus == 0 and C[j] > oh: raus = 1
                elif raus == 0 and C[j] < ol: raus = -1
                elif raus != 0 and ol < C[j] < oh: add("V 5m-ORB-Fehlausbruch", j + 1, -raus, sd); break
        # W Nachmittags-Trendtag: 14:00 Kurs > Eroeffnung + 0,5 ATR und nahe Tageshoch -> long bis Schluss (und gespiegelt)
        j = minute(ii, 839)
        if j is not None:
            bis = ii[MI[ii] <= 839]; hod, lod = H[bis].max(), L[bis].min()
            if C[j] - o0 > 0.5 * a and hod - C[j] < 0.1 * a: add("W Nachmittags-Trendtag", j + 1, 1, sd)
            if o0 - C[j] > 0.5 * a and C[j] - lod < 0.1 * a: add("W Nachmittags-Trendtag", j + 1, -1, sd)
        # X Pivot-Punkte (klassisch, Vortag) / Y Camarilla: erste Beruehrung -> Abpraller (gegen = Durchbruch)
        P_ = (pr.h + pr.l + pr.c) / 3; R1 = 2 * P_ - pr.l; S1 = 2 * P_ - pr.h; rng_ = pr.h - pr.l
        H3, L3, H4, L4 = pr.c + rng_ * 1.1 / 4, pr.c - rng_ * 1.1 / 4, pr.c + rng_ * 1.1 / 2, pr.c - rng_ * 1.1 / 2
        fen = ii[(MI[ii] >= 571) & (MI[ii] < 900)]
        for nm, lvl, rolle in (("X Pivot R1 Abpraller", R1, -1), ("X Pivot S1 Abpraller", S1, 1), ("Y Camarilla H3 Abpraller", H3, -1), ("Y Camarilla L3 Abpraller", L3, 1),
                               ("Y Camarilla H4 Abpraller", H4, -1), ("Y Camarilla L4 Abpraller", L4, 1)):
            if (rolle == -1 and o0 >= lvl) or (rolle == 1 and o0 <= lvl): continue
            hit = np.flatnonzero(H[fen] >= lvl) if rolle == -1 else np.flatnonzero(L[fen] <= lvl)
            if len(hit): add(nm, int(fen[hit[0]]) + 1, rolle, sd)
        # Z runde Zahlen (Rohkurs): Schrittweite ~0,4 % -> erste Beruehrung naechster runder Zahl ueber/unter Eroeffnung -> Abpraller
        roh_off = D["CROH"][ii[0]] - C[ii[0]]; step = min((10, 25, 50, 100, 250, 500), key=lambda s_: abs(s_ - 0.004 * pr.c_roh))     # Fix: Vortag (vorher r.c_roh = heutiger Schluss)
        oben = (np.floor((o0 + roh_off) / step) + 1) * step - roh_off; unten = np.floor((o0 + roh_off) / step) * step - roh_off
        for lvl, rolle in ((oben, -1), (unten, 1)):
            hit = np.flatnonzero(H[fen] >= lvl) if rolle == -1 else np.flatnonzero(L[fen] <= lvl)
            if len(hit): add("Z runde Zahl Abpraller", int(fen[hit[0]]) + 1, rolle, sd)
        # AB Gap geschlossen -> Fortsetzung in Schliess-Richtung ; AC Uebernacht-Bewegung faden
        if abs(gap) > 0.2 * a:
            hit = np.flatnonzero(L[fen] <= pr.c) if gap > 0 else np.flatnonzero(H[fen] >= pr.c)
            if len(hit): add("AB Gap geschlossen -> weiter", int(fen[hit[0]]) + 1, int(-np.sign(gap)), sd)
        if j30 is not None:                                        # AC Gap noch offen um 10:00 -> faden
            for kk in (0.3, 0.6, 1.0):
                offen = (gap > 0 and L[ii[MI[ii] <= 599]].min() > pr.c) or (gap < 0 and H[ii[MI[ii] <= 599]].max() < pr.c)
                if abs(gap) > kk * a and offen: add(f"AC Gap um 10:00 offen faden >{kk}ATR", j30 + 1, int(-np.sign(gap)), sd)
    # ---- Kerzen-Regeln (5m / 15m), Stop 1 ATR der Zeitebene, Einstieg nach Kerzenschluss, 09:45-15:00
    for tf in (5, 15):
        B = TF[tf]; o, h, l, c, v, i1, atr, mi, wt = B["o"], B["h"], B["l"], B["c"], B["v"], B["i1"], B["atr"], B["mi"], B["wt"]
        ok = (mi >= 585) & (mi < 900) & (wt < 5) & np.isfinite(atr)
        def addv(name, maske, d):
            d = np.nan_to_num(np.asarray(d, dtype=np.float64)).astype(np.int64); k = np.flatnonzero(ok & np.nan_to_num(maske).astype(bool) & (d != 0))
            for kk_ in k: add(f"{name} ({tf}m)", int(i1[kk_]) + 1, int(d[kk_]), float(atr[kk_]))
        farbe = np.sign(c - o)
        for N in (3, 4, 5):
            s_ = pd.Series(farbe); run = s_.groupby((s_ != s_.shift()).cumsum()).cumcount().to_numpy() + 1
            addv(f"J {N} gleichfarbige Kerzen folgen", (run == N), farbe)
        for m in (2.0, 3.0): addv(f"K Expansionskerze >{m}ATR folgen", (h - l) > m * np.r_[np.nan, atr[:-1]], farbe)
        pos = (c - l) / np.maximum(h - l, 1e-9); vm = pd.Series(v).rolling(50).mean().shift(1).to_numpy()
        addv("L Schluss am Extrem + Volumen", (v > 1.5 * vm) & ((pos > 0.9) | (pos < 0.1)), np.where(pos > 0.9, 1, -1))
        tp = (h + l + c) / 3; g = pd.Series(np.where(mi >= 570, B["tag"], -1))
        pv = pd.Series(np.where(mi >= 570, tp * v, 0.0)).groupby(g).cumsum().to_numpy(); vv = pd.Series(np.where(mi >= 570, v, 0.0)).groupby(g).cumsum().to_numpy()
        vw = np.where(vv > 0, pv / np.maximum(vv, 1e-9), np.nan); seite = np.sign(c - vw); ss = pd.Series(seite)
        lauf_ = ss.groupby((ss != ss.shift()).cumsum()).cumcount().to_numpy() + 1
        for kk, dd in ((6, 1.0), (6, 2.0), (12, 1.0), (12, 2.0)):
            addv(f"M VWAP-Rueckkehr {kk} Kerzen >{dd}ATR", (lauf_ == kk) & (np.abs(c - vw) > dd * atr), -seite)
        # N Ruecksetzer im 60-Min-Trend: EMA20(60m) steigt & RSI14 kreuzt von unten durch Schwelle -> long (gespiegelt)
        B6 = TF[60]; e60 = pd.Series(B6["c"]).ewm(span=20, adjust=False).mean().to_numpy(); sl60 = np.sign(e60 - np.r_[np.nan, e60[:-1]])
        pos60 = np.clip(np.searchsorted(B6["i1"], i1, side="left") - 1, 0, len(B6["i1"]) - 1); tr60 = sl60[pos60]      # nur abgeschlossene 60-Min-Kerzen
        r14 = np.asarray(ta.RSI(c, 14), dtype=np.float64)
        for th in (30, 35, 40):
            addv(f"N Ruecksetzer im 60m-Trend RSI{th}", ((tr60 == 1) & kreuz_auf(r14, th)) | ((tr60 == -1) & kreuz_ab(r14, 100 - th)), np.where(tr60 == 1, 1, -1))
        # O Donchian20 nur in Richtung des 60-Min-Trends
        hh = pd.Series(h).rolling(20).max().shift(1).to_numpy(); ll = pd.Series(l).rolling(20).min().shift(1).to_numpy()
        dn = np.where(kreuz_auf(c - hh, 0), 1, np.where(kreuz_ab(c - ll, 0), -1, 0)); addv("O Donchian20 mit 60m-Trend", dn == tr60, dn)
        # Q Turtle Soup: neues 20-Kerzen-Tief, Schluss innerhalb 2 Kerzen wieder darueber -> long (gespiegelt)
        for N in (20, 55):
            lo_ = pd.Series(l).rolling(N).min().shift(1).to_numpy(); hi_ = pd.Series(h).rolling(N).max().shift(1).to_numpy()
            neu_t = l < lo_; neu_h = h > hi_; lo_v = np.r_[np.nan, lo_[:-1]]; hi_v = np.r_[np.nan, hi_[:-1]]      # gebrochenes Niveau der Bruchkerze
            z1l = neu_t & (c > lo_); z1h = neu_h & (c < hi_)
            zur_l = z1l | (np.r_[False, neu_t[:-1]] & ~np.r_[False, z1l[:-1]] & (c > lo_v)); zur_h = z1h | (np.r_[False, neu_h[:-1]] & ~np.r_[False, z1h[:-1]] & (c < hi_v))
            beide = zur_l & zur_h; zur_l, zur_h = zur_l & ~beide, zur_h & ~beide
            addv(f"Q Turtle Soup {N}", zur_l | zur_h, np.where(zur_l, 1, -1))
        # AD enge Kerze nach Expansionskerze -> Ausbruch der engen Kerze in der Folgekerze
        ex = (h - l) > 2 * np.r_[np.nan, atr[:-1]]; eng = np.r_[False, ex[:-1]] & ((h - l) < 0.5 * atr)
        brk = np.r_[False, eng[:-1]]; ph, pl_ = np.r_[np.nan, h[:-1]], np.r_[np.nan, l[:-1]]
        addv("AD enge Kerze nach Expansion Ausbruch", brk & ((c > ph) | (c < pl_)), np.where(c > ph, 1, -1))
    return {k: (np.array(v_[0], np.int64), np.array(v_[1], np.int64), np.array(v_[2], np.float64)) for k, v_ in S.items()}

def lauf(D, P, d, sd, rr, jahre, skal):
    J = D["JAHR"]; kurs = pd.Series(D["CROH"]).groupby(J).median(); res = {0: [], 1: []}
    o_ = np.argsort(P, kind="stable"); P, d, sd = P[o_], d[o_], sd[o_]; ok = P < len(D["O"]); P, d, sd = P[ok], d[ok], sd[ok]
    ref = D["C"][P - 1]
    for y in range(jahre[0], jahre[1] + 1):
        m = J[P] == y
        if m.sum() == 0: continue
        f = kurs[y] / 20000.0 if skal else 1.0
        out, fi, ex = I.sim(P[m], d[m], np.ones(m.sum(), np.int64), np.zeros(m.sum()), ref[m] - d[m] * sd[m], np.full(m.sum(), rr), P[m] + 1,
                            D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], 1.74 * f, 955, 4.0 * f, 150.0 * f)
        for v in (0, 1): x = out[fi >= 0, v]; res[v].append(x[~np.isnan(x)] / f)
    return {v: np.concatenate(res[v]) if res[v] else np.array([]) for v in (0, 1)}

ZR = (("NQ 2010-18", "nq", (2010, 2018), True), ("MNQ 2019-22", "mnq", (2019, 2022), False), ("MNQ 2023-26", "mnq", (2023, 2026), False))
if __name__ == "__main__":
    t0 = time.time(); DS = {}
    for key, pfad in (("nq", "daten/nq_1m_db.parquet"), ("mnq", "daten/mnq_1m_db.parquet")):
        D, tage, T, TF = vorbereiten(pfad); DS[key] = (D, strategien(D, tage, T, TF))
    namen = sorted(set(DS["nq"][1]) | set(DS["mnq"][1])); print(f"{len(namen)} Strategien erzeugt ({time.time() - t0:.0f}s)", flush=True)
    zeilen = []
    for name, rr in itertools.product(namen, (2.0, 0.0)):
        z = {"Strategie": name, "Ziel": f"{rr:g}R" if rr else "15:55"}
        for zr, key, jahre, skal in ZR:
            D, S = DS[key]
            if name not in S:
                for vn in ("mit", "gegen"): z[f"{vn} N {zr}"] = 0; z[f"{vn} PF {zr}"] = np.nan
                continue
            r = lauf(D, *S[name], rr, jahre, skal)
            for v, vn in ((0, "mit"), (1, "gegen")): x = r[v]; z[f"{vn} N {zr}"] = len(x); z[f"{vn} PF {zr}"] = round(pf(x), 2) if len(x) else np.nan
        zeilen.append(z)
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r574_strategien.csv", index=False); pd.set_option("display.width", 260); pd.set_option("display.max_rows", 300)
    print(f"Varianten {len(R)}, Laufzeit {time.time() - t0:.0f}s")
    for vn in ("mit", "gegen"):
        pfc = [f"{vn} PF {zr}" for zr, *_ in ZR]; nc = [f"{vn} N {zr}" for zr, *_ in ZR]
        ok = (R[pfc] >= 1.10).all(axis=1) & (R[nc] >= 100).all(axis=1)
        print(f"\n{vn}: BESTANDEN {ok.sum()} von {len(R)}")
        if ok.sum(): print(R.loc[ok, ["Strategie", "Ziel"] + pfc + nc].to_string(index=False))
        X = R[(R[nc] >= 100).all(axis=1)].assign(minPF=lambda d: d[pfc].min(axis=1)).sort_values("minPF", ascending=False)
        print(f"  beste 15 ({vn}):"); print(X[["Strategie", "Ziel"] + pfc + ["minPF"]].head(15).to_string(index=False))
        print(f"  Median ({vn}):", R[pfc].median().round(2).to_dict())
