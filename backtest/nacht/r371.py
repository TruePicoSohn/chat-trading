# Runde 371: MATHEMATIK + PSYCHOLOGIE KOMBINIERT – "warum kaufe ich was wo".
# Grundregel je Sitzung = beste Lern-Regel aus r370e (Renko-Limit-Ruecksetzer im Trend). Jeder Trade bekommt 15 Merkmale (r370) + 8 neue psychologische:
#   rund50/rund100 (Abstand zur runden Zahl, Ticks), rund_im_weg (runde Zahl zwischen Einstieg und Ziel = Widerstand), rund_stuetze (runde Zahl zwischen Stop und Einstieg),
#   stopjagd (letzte 15 min altes Tief/Hoch der 15-60 min davor abgeholt und zurueckerobert), abst_hoch (Abstand zum Sitzungs-Extrem in Trendrichtung = Liquiditaet/Ziel),
#   aufwand_ergebnis (|Delta im Ruecksetzer| je Tick Ruecksetzer = Absorption), kaufdruck60 (Aggressor-Ungleichgewicht 60 s in Trendrichtung), spanne (Tagesspanne bisher, Steine).
# Modelle NUR auf Lernzeitraum (erste 2/3) trainiert: (a) Logistische Regression (erklaerbar: Vorzeichen = warum), (b) Gradient Boosting (nichtlinear),
#   (c) einfacher Punkte-Score (je Merkmal Lern-PF je Fuenftel). Schwelle: behalte die besten 40/50/60/70 % (im Lernen festgelegt). Test entscheidet.
import sys; sys.argv = ["x"]
exec(open("nacht/r370.py").read().split('if __name__')[0])
from metriken import kennzahlen
src9 = open("nacht/r369.py").read(); exec("def lucid" + src9.split("def lucid")[1].split("K = []; LU = []")[0])
WAHL = {"Asien": ("24", 5, (0, 0.0), 3, 0), "London": ("24", 5, (1, 0.382), 4, 0), "NY-Vormittag": ("24", 6, (2, 3.0), 4, 0), "NY-Nachmittag": ("24", 6, (1, 0.5), 2, 0)}
NEU = ["rund50", "rund100", "rund_im_weg", "rund_stuetze", "stopjagd", "abst_hoch", "aufwand_ergebnis", "kaufdruck60", "spanne"]
def psycho(o, px, ts, T, box, z_st):
    if len(o) == 0: return np.empty((0, len(NEU)))
    cd, cv = T["cd"], T["cv"]; i_in = o[:, 1].astype(int); ia = o[:, 3].astype(int); e = o[:, 4]; trd = np.sign(o[:, 6])
    r50 = np.abs(e - np.round(e / 50) * 50) / TK; r100 = np.abs(e - np.round(e / 100) * 100) / TK
    tgt = e + trd * (z_st * box if z_st > 0 else box); stp_ = e - trd * 2 * box
    def zwischen(a, b): lo = np.minimum(a, b); hi = np.maximum(a, b); return (np.floor(hi / 50) * 50 > lo).astype(float)
    weg = zwischen(e + trd * TK, tgt); stuetze = zwischen(stp_, e - trd * TK)
    runmax = np.maximum.accumulate(px); runmin = np.minimum.accumulate(px)
    i900 = np.searchsorted(ts, ts[i_in] - 900000); i3600 = np.searchsorted(ts, ts[i_in] - 3600000)
    jagd = np.zeros(len(o)); hoch_abst = np.zeros(len(o)); aufwand = np.zeros(len(o)); druck = np.zeros(len(o)); spanne = np.zeros(len(o))
    for k in range(len(o)):
        a, b, c_ = i3600[k], i900[k], i_in[k]
        if b > a and c_ > b:
            if trd[k] > 0: alt = px[a:b].min(); jagd[k] = float(px[b:c_].min() < alt and px[c_] > alt)
            else: alt = px[a:b].max(); jagd[k] = float(px[b:c_].max() > alt and px[c_] < alt)
        hoch_abst[k] = ((runmax[c_] - e[k]) if trd[k] > 0 else (e[k] - runmin[c_])) / box
        tief_r = abs(px[ia[k]] - px[c_]) / TK + 1; aufwand[k] = abs(cd[c_] - cd[ia[k]]) / tief_r
        i60 = np.searchsorted(ts, ts[c_] - 60000); vol = cv[c_] - cv[i60]; druck[k] = trd[k] * (cd[c_] - cd[i60]) / max(vol, 1)
        spanne[k] = (runmax[c_] - runmin[c_]) / box
    return np.column_stack([r50, r100, weg, stuetze, jagd, hoch_abst, aufwand, druck, spanne])
def sitzung(sn):
    b, zz, (em, rr), z, be = WAHL[sn]; Z = []; liste = []
    for di, (tg, px, ts, sz, sg, ts0, te, vor) in enumerate(tage(sn)):
        liste.append(tg); T = tagesdaten(px, ts, sz, sg, ts0); bx = box_von(b, vor); o = maschine(px, ts, bx, zz, em, rr, z, be, 1, 1, te)
        if not len(o): continue
        F = merkmale(o, px, ts, T, bx * TK, steine(px, bx * TK, 2)[0]); P = psycho(o, px, ts, T, bx * TK, z)
        Z.append(np.column_stack([np.full(len(o), di), (o[:, 0] - 0.5) * 2, ts[o[:, 1].astype(int)], F, P]))
    np.savez_compressed(f"nacht/r370_daten/r371_{sn}.npz", A=np.concatenate(Z), tage=np.array(liste)); print(sn, len(liste), flush=True)
if __name__ == "__main__":
    import multiprocessing as mp
    if not all(os.path.exists(f"nacht/r370_daten/r371_{sn}.npz") for sn in WAHL):
        with mp.Pool(4) as pool: pool.map(sitzung, list(WAHL))
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.preprocessing import StandardScaler
    pd.set_option("display.width", 400); pd.set_option("display.max_rows", 300); pd.set_option("display.max_columns", 40)
    NAMEN = MERK + NEU
    def pf(v): v = np.asarray(v); return round(v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9), 2) if len(v) else np.nan
    ERG = []; GEWICHTE = {}; PAK = {}
    for gruppe, sitz in (("Nacht (Asien+London)", ("Asien", "London")), ("New York (Vormittag+Nachmittag)", ("NY-Vormittag", "NY-Nachmittag")), ("Asien", ("Asien",)), ("London", ("London",))):
        XL, yL, XT, vT, vL, meta = [], [], [], [], [], []
        for si, sn in enumerate(sitz):
            z = np.load(f"nacht/r370_daten/r371_{sn}.npz"); A = z["A"]; tg = [str(t) for t in z["tage"]]; nL = int(len(tg) * 2 / 3)
            X = np.column_stack([A[:, 3:], np.full(len(A), si)]); L = A[:, 0] < nL
            XL.append(X[L]); vL.append(A[L, 1]); XT.append(X[~L]); vT.append(A[~L, 1])
            meta.append((sn, tg, nL, A, X))
        XL = np.nan_to_num(np.concatenate(XL)); vL = np.concatenate(vL); XT = np.nan_to_num(np.concatenate(XT)); vT = np.concatenate(vT); yL = (vL > 0).astype(int)
        nTL = sum(m[2] for m in meta); nTT = sum(len(m[1]) - m[2] for m in meta)
        sc = StandardScaler().fit(XL); lr = LogisticRegression(C=0.05, max_iter=2000).fit(sc.transform(XL), yL)
        gb = HistGradientBoostingClassifier(max_depth=3, min_samples_leaf=300, learning_rate=0.04, max_iter=150, l2_regularization=1.0).fit(XL, yL)
        # einfacher Punkte-Score: je Merkmal log(PF) des Lern-Fuenftels
        grenzen = [np.quantile(XL[:, j], [0.2, 0.4, 0.6, 0.8]) for j in range(len(NAMEN))]
        tab = [[np.log(max(pf(vL[np.digitize(XL[:, j], grenzen[j]) == q]), 0.05)) for q in range(5)] for j in range(len(NAMEN))]
        def score(X): return sum(np.array(tab[j])[np.digitize(X[:, j], grenzen[j])] for j in range(len(NAMEN)))
        sL = {"Logistisch": lr.predict_proba(sc.transform(XL))[:, 1], "Boosting": gb.predict_proba(XL)[:, 1], "Punkte-Score": score(XL)}
        sT = {"Logistisch": lr.predict_proba(sc.transform(XT))[:, 1], "Boosting": gb.predict_proba(XT)[:, 1], "Punkte-Score": score(XT)}
        ERG.append(dict(Gruppe=gruppe, Modell="ohne Modell (alle)", behalten="100 %", TpT_L=round(len(vL) / nTL, 1), WR_L=round((vL > 0).mean() * 100, 1), PF_L=pf(vL), PnL_L=round(vL.sum() / nTL, 1),
                        TpT_T=round(len(vT) / nTT, 1), WR_T=round((vT > 0).mean() * 100, 1), PF_T=pf(vT), PnL_T=round(vT.sum() / nTT, 1)))
        for mn in sL:
            for keep in (0.4, 0.5, 0.6, 0.7):
                th = np.quantile(sL[mn], 1 - keep); mL = sL[mn] >= th; mT = sT[mn] >= th
                ERG.append(dict(Gruppe=gruppe, Modell=mn, behalten=f"{int(keep * 100)} %", TpT_L=round(mL.sum() / nTL, 1), WR_L=round((vL[mL] > 0).mean() * 100, 1), PF_L=pf(vL[mL]), PnL_L=round(vL[mL].sum() / nTL, 1),
                                TpT_T=round(mT.sum() / nTT, 1), WR_T=round((vT[mT] > 0).mean() * 100, 1), PF_T=pf(vT[mT]), PnL_T=round(vT[mT].sum() / nTT, 1)))
                if keep == 0.6: PAK[(gruppe, mn)] = (meta, th, lr, sc, gb, score)
        GEWICHTE[gruppe] = pd.Series(lr.coef_[0], index=NAMEN + ["Sitzung"]).round(3)
        # Psychologie-Pruefung der NEUEN Merkmale: PF je Fuenftel Lernen | Test
        print(f"\n=== {gruppe}: neue Psychologie-Merkmale, PF je Fuenftel (Lernen | Test) ===")
        for j in range(len(MERK), len(NAMEN)):
            x = XL[:, j]; u = np.unique(x)
            if len(u) <= 2:
                print(f"{NAMEN[j]:18s} nein: {pf(vL[x == 0]):.2f} | {pf(vT[XT[:, j] == 0]):.2f}   ja: {pf(vL[x == 1]):.2f} | {pf(vT[XT[:, j] == 1]):.2f}   (Anteil ja {x.mean():.0%})")
            else:
                g = np.quantile(x, [0.2, 0.4, 0.6, 0.8]); qL = np.digitize(x, g); qT = np.digitize(XT[:, j], g)
                print(f"{NAMEN[j]:18s} " + "  ".join(f"Q{q + 1} {pf(vL[qL == q]):.2f}|{pf(vT[qT == q]):.2f}" for q in range(5)) + f"   Grenzen {' / '.join(f'{a:.1f}' for a in g)}")
    E = pd.DataFrame(ERG); E.to_csv("nacht/r371_modelle.csv", index=False)
    print("\n=== Modelle (trainiert NUR im Lernen; Schwelle im Lernen; TEST entscheidet) ==="); print(E.to_string(index=False))
    print("\n=== WARUM: Gewichte der logistischen Regression (+ = erhoeht Gewinnchance, standardisiert) ===")
    print(pd.DataFrame(GEWICHTE).to_string())
    # Kennzahlen + Lucid fuer Nacht mit Modellen (60 % behalten)
    K = []; LU = []
    for (gruppe, mn), (meta, th, lr, sc, gb, score) in PAK.items():
        if not gruppe.startswith("Nacht"): continue
        S = {}
        for sn, tg, nL, A, X in meta:
            Xn = np.nan_to_num(X); s = {"Logistisch": lambda: lr.predict_proba(sc.transform(Xn))[:, 1], "Boosting": lambda: gb.predict_proba(Xn)[:, 1], "Punkte-Score": lambda: score(Xn)}[mn]()
            for r, ok in zip(A, s >= th):
                if ok: d = pd.Timestamp(tg[int(r[0])]) + (pd.offsets.BDay(1) if sn == "Asien" else pd.Timedelta(0)); S.setdefault(d, []).append((r[2], r[1]))
        alle = sorted(pd.Timestamp(t) for t in meta[1][1]); grenze = alle[int(len(alle) * 2 / 3)]; tr = [(d, v) for d in alle for _, v in sorted(S.get(d, []))]
        for tn, sel in (("LERNEN", lambda d: d < grenze), ("TEST", lambda d: d >= grenze), ("GESAMT", lambda d: True)):
            K.append(kennzahlen([v for d, v in tr if sel(d)], [d for d, v in tr if sel(d)], [d for d in alle if sel(d)], f"Nacht + {mn} (60 %) | {tn}"))
        pe = np.array([sum(v for _, v in S.get(d, [])) for d in alle]); te_ = np.array([min(0, np.cumsum([0] + [v for _, v in sorted(S.get(d, []))]).min()) for d in alle])
        for m in (1, 2): z_ = lucid(None, pe * m, te_ * m, m); z_["Strategie"] = f"Nacht + {mn}"; LU.append(z_)
    print("\n=== Nacht-Paket mit Modell (60 % behalten), 1 MNQ ==="); print(pd.DataFrame(K).to_string(index=False)); print(); print(pd.DataFrame(LU).to_string(index=False))
