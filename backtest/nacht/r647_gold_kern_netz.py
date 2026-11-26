# r647: Gold - Einstellungen des Trendfolge-Kerns (A) + Netz-Hypothesen London-Fixing (B), Monatswechsel (C), FOMC (D), Asien verfeinert (E).
# Vorab: nacht/r647_vorab.json (Commit b589cef). NUR TICKS (5-s-Raster Bid/Ask 2009-03..2026-11). Daten/Motor/Signale aus r646 (unveraendert).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r646_gold_breit.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
MGC = lambda mitte_pnl: mitte_pnl - 0.22                                                              # Spread 0,10 + Kommission 0,12 je Unze und Runde

def blk_summen(jahr, werte):
    return [float(werte[(jahr >= j0) & (jahr <= j1)].sum()) for _, j0, j1 in BLOECKE]

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40); pd.set_option("display.max_colwidth", 70)
    tage = [(a_, b_, int(DAYR[a_])) for a_, b_ in zip(ds, de) if WT_TAG[DAYR[a_]] < 5]
    idx = lambda a_, b_, arr, sek: (lambda k: k if k < b_ else None)(a_ + np.searchsorted(arr[a_:b_], sek))
    # ---------------- B: London-Fixing ----------------
    lon = pd.to_datetime(t, unit="s", utc=True).tz_convert("Europe/London"); LSOD = (lon.hour.to_numpy() * 3600 + lon.minute.to_numpy() * 60 + lon.second.to_numpy()).astype(np.int64); del lon
    zb = []
    for a_, b_, d in tage:
        seg = LSOD[a_:b_]                                       # London-Zeit steigt innerhalb des NY-Handelstags nicht immer monoton (Mitternacht London)
        def k_at(sek):
            pos = np.flatnonzero(seg >= sek)
            pos = pos[seg[pos] < sek + 3600] if len(pos) else pos
            return a_ + pos[0] if len(pos) else None
        ks = {s: k_at(s) for s in (36000, 37800, 39600, 52200, 54000, 55800)}
        if any(v is None for v in ks.values()): continue
        j = JAHR_TAG[d]
        for nm, s0, s1, sd in (("B1 short vor PM-Fix 14:30-15:00", 52200, 54000, -1), ("B2 long nach PM-Fix 15:00-15:30", 54000, 55800, 1),
                               ("B3 short vor AM-Fix 10:00-10:30", 36000, 37800, -1), ("B4 long nach AM-Fix 10:30-11:00", 37800, 39600, 1)):
            k0, k1 = ks[s0], ks[s1]; mitte = sd * float(MO[k1] - MO[k0]); daten = float(BO[k1] - AO[k0]) if sd == 1 else float(BO[k0] - AO[k1])
            zb.append((nm, j, mitte, daten, MGC(mitte)))
    B = pd.DataFrame(zb, columns=["regel", "jahr", "mitte", "daten", "mgc"])
    print("B London-Fixing - Summe $/Unze je Block: Mitte | MGC netto | Datenspread netto")
    for nm in B.regel.unique():
        X = B[B.regel == nm]; m_, g_, d_ = (blk_summen(X.jahr.values, X[c].values) for c in ("mitte", "mgc", "daten"))
        ok = sum(x > 0 for x in m_) >= 4 and sum(x > 0 for x in g_) >= 4
        print(f"  {nm}: Mitte {[round(x) for x in m_]} | MGC {[round(x) for x in g_]} | Daten {[round(x) for x in d_]} -> {'BESTANDEN' if ok else 'nicht bestanden'}")
    # ---------------- C: Monatswechsel ----------------
    T_ = pd.DataFrame([(d, a_, idx(a_, b_, TSR, 82500)) for a_, b_, d in tage], columns=["d", "k0", "kx"]).dropna(); T_["kx"] = T_.kx.astype(int)
    T_["datum"] = pd.to_datetime(T_.d + d0, unit="D", origin="2000-01-01"); T_["mon"] = T_.datum.dt.to_period("M"); T_["jahr"] = T_.datum.dt.year
    T_["nr"] = T_.groupby("mon").cumcount(); T_["nr_rev"] = T_.groupby("mon").cumcount(ascending=False)
    T_["tom"] = (T_.nr <= 2) | (T_.nr_rev == 0); T_["mitte"] = MO[T_.kx.values] - MO[T_.k0.values]; T_["mgc"] = MGC(T_.mitte); T_["daten"] = BO[T_.kx.values] - AO[T_.k0.values]
    hoeher = [T_[(T_.jahr >= j0) & (T_.jahr <= j1) & T_.tom].mitte.mean() > T_[(T_.jahr >= j0) & (T_.jahr <= j1) & ~T_.tom].mitte.mean() for _, j0, j1 in BLOECKE]
    netto = blk_summen(T_[T_.tom].jahr.values, T_[T_.tom].mgc.values)
    print(f"\nC Monatswechsel: TOM-Tage hoeher als uebrige in {sum(hoeher)}/5 Bloecken; Mittel $/oz TOM vs. Rest je Block: "
          f"{[(round(T_[(T_.jahr >= j0) & (T_.jahr <= j1) & T_.tom].mitte.mean(), 2), round(T_[(T_.jahr >= j0) & (T_.jahr <= j1) & ~T_.tom].mitte.mean(), 2)) for _, j0, j1 in BLOECKE]}"
          f"\n  long TOM netto MGC je Block: {[round(x) for x in netto]} -> {'BESTANDEN' if sum(hoeher) >= 4 and sum(x > 0 for x in netto) >= 4 else 'nicht bestanden'}")
    # ---------------- E: Asien nach fallendem / steigendem NY-Tag ----------------
    ze = []; vor_ny = None
    for a_, b_, d in tage:
        k2 = idx(a_, b_, TSR, 8 * 3600); k8, kx = idx(a_, b_, TSR, 14 * 3600), idx(a_, b_, TSR, 82500)
        if k2 is not None and vor_ny is not None and TSR[a_] <= 4000:
            ze.append((JAHR_TAG[d], vor_ny, float(MO[k2] - MO[a_]), MGC(float(MO[k2] - MO[a_])), float(BO[k2] - AO[a_])))
        vor_ny = np.sign(MO[kx] - MO[k8]) if (k8 is not None and kx is not None) else None
    E = pd.DataFrame(ze, columns=["jahr", "vor", "mitte", "mgc", "daten"])
    nf, ns = blk_summen(E[E.vor < 0].jahr.values, E[E.vor < 0].mgc.values), blk_summen(E[E.vor > 0].jahr.values, E[E.vor > 0].mgc.values)
    print(f"\nE Asien long nach FALLENDEM NY-Tag, MGC netto je Block: {[round(x) for x in nf]} | nach STEIGENDEM: {[round(x) for x in ns]}"
          f"\n  Datenspread nach fallend: {[round(x) for x in blk_summen(E[E.vor < 0].jahr.values, E[E.vor < 0].daten.values)]}"
          f" -> {'BESTANDEN' if sum(x > 0 for x in nf) >= 4 and sum(a > b for a, b in zip(nf, ns)) >= 4 else 'nicht bestanden'}")
    # ---------------- D: FOMC ----------------
    try:
        fomc = sorted({pd.Timestamp(x.strip()) for x in open("nacht/fomc_termine.txt") if x.strip() and not x.startswith("#")})
    except FileNotFoundError:
        fomc = []
    if fomc:
        # Uhrzeit der Erklaerung: bis Jan. 2013 14:15 ET, an Pressekonferenz-Terminen 2011/12 12:30 ET, ab Maerz 2013 14:00 ET (Vorab schrieb vereinfachend "14:00, bis 2010 14:15" -> beide gezeigt)
        PK = {pd.Timestamp(x) for x in ("2011-04-27", "2011-06-22", "2011-11-02", "2012-01-25", "2012-04-25", "2012-06-20", "2012-09-13", "2012-12-12")}
        tsr = lambda sek: (sek - 18 * 3600) % 86400
        fdat = {(f - pd.Timestamp("2000-01-01")).days - d0: f for f in fomc}
        def zeit_korr(f): return 12 * 3600 + 1800 if f in PK else (14 * 3600 + 900 if f < pd.Timestamp("2013-03-01") else 14 * 3600)
        def zeit_vorab(f): return 14 * 3600 + 900 if f.year <= 2010 else 14 * 3600
        pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
        for fass, zf in (("korrigierte Uhrzeit (massgeblich)", zeit_korr), ("Uhrzeit wie im Vorab geschrieben", zeit_vorab)):
            zd = []
            for a_, b_, d in tage:
                f = fdat.get(d); ann = zf(f) if f is not None else 14 * 3600
                k0, k15 = idx(a_, b_, TSR, tsr(ann)), idx(a_, b_, TSR, tsr(ann + 900)); kx, kf = idx(a_, b_, TSR, tsr(15 * 3600 + 1800)), idx(a_, b_, TSR, 82500)
                if None in (k0, k15, kx, kf) or k0 == a_ or kx <= k15: continue
                r = MC[k15 - 1] - MC[k0 - 1]
                if r == 0: continue
                sd = 1 if r > 0 else -1
                for ex_nm, kk in (("15:30", kx), ("16:55", kf)):
                    mitte = sd * float(MO[kk] - MO[k15]); zd.append((f is not None, ex_nm, JAHR_TAG[d], mitte, MGC(mitte)))
            D = pd.DataFrame(zd, columns=["fomc", "aus", "jahr", "mitte", "mgc"])
            for ex_nm in ("15:30", "16:55"):
                F = D[(D.aus == ex_nm) & D.fomc]; P = D[(D.aus == ex_nm) & ~D.fomc]; bl = blk_summen(F.jahr.values, F.mgc.values)
                ok = pf(F.mgc.values) >= 1.3 and sum(x > 0 for x in bl) >= 3 and pf(P.mgc.values) <= 1.05
                print(f"\nD FOMC [{fass}] Ausstieg {ex_nm}: {len(F)} Termine, PF MGC {pf(F.mgc.values):.2f}, Summe {F.mgc.sum():+.0f} $/oz, je Block {[round(x) for x in bl]} | "
                      f"Placebo {len(P)} Tage PF {pf(P.mgc.values):.2f} -> {('BESTANDEN' if ok else 'nicht bestanden') if ex_nm == '15:30' else '(Info)'}")
    else:
        print("\nD FOMC: keine Terminliste (nacht/fomc_termine.txt) - uebersprungen")
    # ---------------- A: Kern-Landschaft ----------------
    zeilen = []; rng = np.random.default_rng(647)
    for tfn, m in (("30m", 30), ("1h", 60)):
        k = t // (m * 60); st_ = np.r_[0, np.flatnonzero(np.diff(k)) + 1]; en_ = np.r_[st_[1:], len(k)]
        o = MO[st_].astype(np.float64); h = np.maximum.reduceat(MH, st_).astype(np.float64); l = np.minimum.reduceat(ML, st_).astype(np.float64); c = MC[en_ - 1].astype(np.float64)
        nb = len(c); a = atr(h, l, c); vr = a / np.maximum(atr(h, l, c, 100), 1e-12); E_ = {n_: ema(c, n_) for n_ in (10, 15, 20, 25, 30, 40, 50, 60, 80, 150, 200, 300, 400)}
        for tr in (150, 200, 300, 400):
            tl, ts = c > E_[tr], c < E_[tr]
            for thr in (0.8, 0.9, 1.0, 1.1):
                vm = vr <= thr
                for f_ in (10, 15, 20, 25, 30):
                    for s_ in (40, 50, 60, 80):
                        eb, ed, ea, opp = ereignisse(kreuz(E_[f_], E_[s_]), tl & vm, ts & vm, a)
                        for kst in (1.5, 2.0, 2.5, 3.0):
                            rows, pnl = sim3(eb, ed, ea, opp, st_, nb, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, 2, kst, 0.0, 0, EIN_SPAET)
                            jahr = JAHR_TAG[DAYR[rows]]; p64 = pnl.astype(np.float64)
                            zeilen.append(dict(TF=tfn, schnell=f_, langsam=s_, trend=tr, ruhig=thr, stop=kst, muenze=False, **block_kz(jahr, p64 * OZ, (p64 - 0.2) * OZ)))
            vm1 = vr <= 1.0
            for sd_ in range(20):
                ev = (rng.random(nb) < 0.02) & vm1; sig = np.where(ev, np.where(tl, 1, np.where(ts, -1, 0)), 0)
                eb, ed, ea, opp = ereignisse(sig, np.ones(nb, bool), np.ones(nb, bool), a)
                for kst in (1.5, 2.0, 2.5, 3.0):
                    rows, pnl = sim3(eb, ed, ea, opp, st_, nb, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, 2, kst, 0.0, 0, EIN_SPAET)
                    jahr = JAHR_TAG[DAYR[rows]]; p64 = pnl.astype(np.float64)
                    zeilen.append(dict(TF=tfn, schnell=0, langsam=0, trend=tr, ruhig=1.0, stop=kst, muenze=True, **block_kz(jahr, p64 * OZ, (p64 - 0.2) * OZ)))
        print(f"A {tfn} fertig", flush=True)
    A = pd.DataFrame(zeilen); A.to_csv("nacht/r647_kern_landschaft.csv.gz", index=False); R_ = A[~A.muenze]; M_ = A[A.muenze]
    print(f"\nA Kern-Landschaft: {len(R_)} Varianten, robust {R_.robust.sum()} ({100 * R_.robust.mean():.1f} %) | Muenze+Trend+ruhig {len(M_)}, robust {M_.robust.sum()} ({100 * M_.robust.mean():.1f} %)")
    print("  Bloecke_ok echt:", R_.Bloecke_ok.value_counts().sort_index().to_dict(), "| Muenze:", M_.Bloecke_ok.value_counts().sort_index().to_dict())
    flaeche = True
    for dim in ("TF", "schnell", "langsam", "trend", "ruhig", "stop"):
        G = R_.groupby(dim).agg(robust_pct=("robust", lambda s: 100 * s.mean()), PF_ges=("PF_ges", "median"), Bl_ok=("Bloecke_ok", "mean"))
        print(f"\n  je {dim}:\n{G.round(2).to_string()}"); flaeche &= G.robust_pct.median() > 0                  # Vorab: Median-Anteil je Dimensionswert > 0
    echt = R_.robust.mean() >= 2 * max(M_.robust.mean(), 1e-9) and flaeche
    print(f"\nURTEIL A: {'ECHTER Kern (Flaeche, >= 2x Muenze)' if echt else 'kein belastbarer Kern'}")
    print(R_[R_.robust].sort_values("PF_ges", ascending=False)[["TF", "schnell", "langsam", "trend", "ruhig", "stop", "PF_2009-12", "PF_2013-16", "PF_2017-20", "PF_2021-23", "PF_2024-26",
                                                                 "PF_ges", "PF_stress", "usd_ges"]].head(25).to_string(index=False))
