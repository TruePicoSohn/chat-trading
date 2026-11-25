# r575: MFFU Builder 50K (Eval + Sim-Funded) - kann man JEDEN MONAT 2.000 $ auszahlen? (Nutzer 25.11.: "mffu 50k builder ... jeden Monat Auszahlung von 2k")
# Regeln (Webseite 19.11.2026, Gegenprobe Websuche 25.11.: nur EIN Sim-Funded-Konto gleichzeitig erlaubt):
#   Eval: Ziel +3.000 $, MLL 2.000 $ EOD-nachlaufend (stoppt bei +100 $), Tagesverlust 1.000 $ = weiche Pause, mind. 2 Handelstage, max 40 Micros, flat vor 16:00.
#   Eval-Gebuehr 107 $ (Rabattpreis), ANNAHME konservativ: monatliches Abo, solange die Eval laeuft; nach jedem Bruch neue Eval.
#   Sim-Funded: Start 0, gleiche MLL; Auszahlung wenn Kontostand >= 2.100 $ Puffer + 500 $, Betrag min(Kontostand - 2.100, 2.000 $), fruehestens alle 48 h,
#   >= 2 Gewinntage im Zyklus, Konsistenz: bester Tag <= 50 % des Zyklusgewinns, 80 % an den Trader. (Nach 5 Auszahlungen Live: hier vereinfachend gleiche Regeln.)
# Trade-Stroeme (alle auf der geprueften Maschine ict_lib v2, R-Vielfache NACH Kosten; NQ 2010-18 kursproportional auf 20.000 skaliert, MNQ ab 2019 echt):
#   S1 Malaysian-SnR-Tagesdurchbruch Stop 0,3 ATR, 2R (einziger 16-Jahre-Ueberlebender) | S2 dasselbe mit Stop 0,15 ATR
#   S3 Vormittags-Momentum 10:30 (k 0,2, Stop 0,25 ATR, 15:55) - NICHT bestaetigt (r574b/c), nur als Zusatz | S4 = S1 + S3
# Positionsgroesse: Risiko je Trade R$ -> Micros = floor(R$ / (Stop-Punkte x 2 $)), max 40; passt kein Micro -> Trade entfaellt.
# Auswertung: Start am ersten Handelstag jedes Monats 2010-08..2025-11, je 12 Monate; Kennzahlen je Kalendermonat (Trader-Anteil, abzueglich Gebuehren).
import sys, time, warnings, itertools; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
exec(open("nacht/r574b_momentum_nachbarn.py").read().split("if __name__")[0])
exec(open("nacht/r568_level_durchbruch.py").read().split('if __name__ == "__main__":')[0])
EPOCHE = pd.Timestamp("2000-01-01")

def strom_msnr(pfad, jahre, skal, sf):
    D, ev = ereignisse(pfad); J = D["JAHR"]; kurs = pd.Series(D["CROH"]).groupby(J).median(); E_ = np.array(ev["L4"], dtype=float); E_ = E_[np.argsort(E_[:, 0], kind="stable")]
    ei = E_[:, 0].astype(np.int64); lv = E_[:, 1]; ro = E_[:, 2].astype(np.int64); a = E_[:, 3]; z = []
    for y in range(jahre[0], jahre[1] + 1):
        m = J[ei] == y
        if m.sum() == 0: continue
        f = kurs[y] / 20000.0 if skal else 1.0; R = np.clip(sf * a[m], 4 * f, 150 * f)
        out, fi, ex = I.sim(ei[m], ro[m], np.zeros(m.sum(), np.int64), lv[m], lv[m] - ro[m] * R, np.full(m.sum(), 2.0), ei[m] + 1,
                            D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], 1.74 * f, 955, 4.0 * f, 150.0 * f)
        ok = (fi >= 0) & ~np.isnan(out[:, 1]); lvm, rom, Om = lv[m][ok], ro[m][ok], D["O"][fi[ok]]
        gap = ((rom == 1) & (Om <= lvm - I.TICK)) | ((rom == -1) & (Om >= lvm + I.TICK)); e = np.where(gap, Om, lvm)          # wie sim(): Fuellkurs
        Ra = (e - (lvm - rom * R[ok])) * rom; Ra = np.where(Ra > 0, Ra, R[ok])                                               # Fix: echtes R (vorher geplantes R)
        z.append(pd.DataFrame({"tag": D["TAG"][fi[ok]], "mi": D["MI"][fi[ok]], "R": out[ok, 1] / Ra, "Req": Ra / f}))
    return pd.concat(z)

def strom_momentum(D, tage, T, jahre, skal):
    P, d, sd = setups(D, tage, T, 630, 0.2, 0.25, "Eroeffnung"); J = D["JAHR"]; kurs = pd.Series(D["CROH"]).groupby(J).median(); z = []
    stop = D["C"][P - 1] - d * sd
    for y in range(jahre[0], jahre[1] + 1):
        m = J[P] == y
        if m.sum() == 0: continue
        f = kurs[y] / 20000.0 if skal else 1.0
        out, fi, ex = I.sim(P[m], d[m], np.ones(m.sum(), np.int64), np.zeros(m.sum()), stop[m], np.zeros(m.sum()), P[m] + 1,
                            D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], 1.74 * f, 955, 4.0 * f, 150.0 * f)
        ok = (fi >= 0) & ~np.isnan(out[:, 0]); Ract = np.abs(D["O"][fi[ok]] - stop[m][ok])
        z.append(pd.DataFrame({"tag": D["TAG"][fi[ok]], "mi": D["MI"][fi[ok]], "R": out[ok, 0] / Ract, "Req": Ract / f}))
    return pd.concat(z)

def konto(kal, tr, i0, i1, risiko, preis=107.0):
    """kal: Array der Handelstage (TAG-Zahlen); tr: dict TAG -> Liste (R, Req) in Zeitfolge. Rueckgabe: dict Monat -> [Auszahlung Trader, Gebuehren], Kennzahlen."""
    mon = {}; ph = "eval"; bal = 0.0; peak = 0.0; evals = 1; ndays = 0; zyk = []; letzte = None; naechste_gebuehr = kal[i0] + 30; anz = 0; erste = None
    def buche(t, a=0.0, g=0.0):
        k = (EPOCHE + pd.Timedelta(days=int(t))).strftime("%Y-%m"); x = mon.setdefault(k, [0.0, 0.0]); x[0] += a; x[1] += g
    buche(kal[i0], g=preis)
    for i in range(i0, i1):
        t = kal[i]
        if ph == "eval":
            while t >= naechste_gebuehr: buche(t, g=preis); naechste_gebuehr += 30
        mll = min(max(peak - 2000.0, -2000.0), 100.0); tag = 0.0; bruch = False; gehandelt = False
        for R, Req in tr.get(t, ()):
            if tag <= -1000.0: break
            n = min(int(risiko // (Req * 2.0)), 40)
            if n == 0: continue
            p = R * Req * 2.0 * n; bal += p; tag += p; gehandelt = True
            if bal < mll: bruch = True; break
        if bruch:
            evals += 1; buche(t, g=preis); ph = "eval"; bal = peak = 0.0; ndays = 0; zyk = []; letzte = None; naechste_gebuehr = t + 30; continue
        peak = max(peak, bal); ndays += gehandelt
        if ph == "eval":
            if bal >= 3000.0 and ndays >= 2: ph = "funded"; bal = peak = 0.0; zyk = []; letzte = None
        else:
            if gehandelt: zyk.append(tag)
            zg = sum(zyk); gew = sum(1 for x in zyk if x > 0)
            if (letzte is None or t - letzte >= 2) and bal >= 2600.0 and gew >= 2 and zg > 0 and max(zyk) <= 0.5 * zg:
                b = min(bal - 2100.0, 2000.0); bal -= b; buche(t, a=0.8 * b); letzte = t; zyk = []; anz += 1
                if erste is None: erste = (t - kal[i0]) / 30.4
    return mon, evals, anz, erste

if __name__ == "__main__":
    t0 = time.time()
    Dn, tn, Tn, _ = vorbereiten("daten/nq_1m_db.parquet"); Dm, tm, Tm, _ = vorbereiten("daten/mnq_1m_db.parquet")
    kal = np.array([t for t, _ in tn if (EPOCHE + pd.Timedelta(days=t)).year <= 2018] + [t for t, _ in tm if (EPOCHE + pd.Timedelta(days=t)).year >= 2019])
    S = {}
    for sf, nm in ((0.3, "S1 MSNR 0,3 ATR 2R"), (0.15, "S2 MSNR 0,15 ATR 2R")):
        S[nm] = pd.concat([strom_msnr("daten/nq_1m_db.parquet", (2010, 2018), True, sf), strom_msnr("daten/mnq_1m_db.parquet", (2019, 2026), False, sf)])
    S["S3 Momentum 10:30 (unbestaetigt)"] = pd.concat([strom_momentum(Dn, tn, Tn, (2010, 2018), True), strom_momentum(Dm, tm, Tm, (2019, 2026), False)])
    S["S4 S1 + S3"] = pd.concat([S["S1 MSNR 0,3 ATR 2R"], S["S3 Momentum 10:30 (unbestaetigt)"]])
    print(f"Stroeme fertig ({time.time() - t0:.0f}s). Handelstage {len(kal)}", flush=True)
    for nm, X in S.items():
        X = X[np.isin(X.tag, kal)]; S[nm] = X; mo = len(kal) / 21.0
        print(f"  {nm}: {len(X)} Trades = {len(X) / mo:.1f}/Monat | mittleres R nach Kosten {X.R.mean():+.3f} | PF {pf(X.R.to_numpy()):.2f} | Trefferquote {100 * (X.R > 0).mean():.0f} % "
              f"| Stop-Median {X.Req.median():.0f} Pkt (auf NQ 20.000 bezogen)")
    starts = [np.flatnonzero(kal >= (pd.Timestamp(f"{y}-{m:02d}-01") - EPOCHE).days)[0] for y in range(2010, 2026) for m in range(1, 13)
              if pd.Timestamp("2010-08-01") <= pd.Timestamp(f"{y}-{m:02d}-01") <= pd.Timestamp("2025-11-01")]
    zeilen = []
    for nm, X in S.items():
        tr = {}
        for t_, mi_, r_, q_ in sorted(zip(X.tag, X.mi, X.R, X.Req)): tr.setdefault(int(t_), []).append((float(r_), float(q_)))
        for risiko in (250, 400, 600, 800, 1000):
            M, E, A, F, NJ, ST = [], [], [], [], [], []
            for s in starts:
                ende = (EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=12) - EPOCHE).days; i1 = int(np.searchsorted(kal, ende))
                mon, ev, anz, erste = konto(kal, tr, s, i1, risiko)
                monate = [(EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=k)).strftime("%Y-%m") for k in range(12)]
                aus = np.array([mon.get(k, [0, 0])[0] for k in monate]); geb = np.array([mon.get(k, [0, 0])[1] for k in monate])
                M.append(aus); E.append(ev); A.append(anz); F.append(erste if erste is not None else np.nan); NJ.append(aus.sum() - geb.sum()); ST.append(kal[s])
            M = np.array(M); NJ = np.array(NJ); jahr = np.array([(EPOCHE + pd.Timedelta(days=int(t))).year for t in ST])
            zeilen.append({"Strom": nm, "Risiko $": risiko, "Monate >= 2.000 $ %": round(100 * (M >= 2000).mean(), 1), "Monate mit Auszahlung %": round(100 * (M > 0).mean(), 1),
                           "Auszahlung/Monat Mittel $": round(M.mean()), "Netto/Jahr Median $": round(np.median(NJ)), "Netto/Jahr 25 %": round(np.percentile(NJ, 25)),
                           "Netto/Jahr 75 %": round(np.percentile(NJ, 75)), "Netto/Jahr 2010-18": round(np.median(NJ[jahr <= 2018])), "Netto/Jahr 2019-25": round(np.median(NJ[jahr >= 2019])),
                           ">=1 Auszahlung/Jahr %": round(100 * (np.array(A) > 0).mean()), "Evals Median": np.median(E), "erste Auszahlung (Monate)": round(np.nanmedian(F), 1),
                           "Jahre mit 12x >= 2.000 $ %": round(100 * (M >= 2000).all(axis=1).mean(), 1)})
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r575_mffu_2k.csv", index=False); pd.set_option("display.width", 300); pd.set_option("display.max_columns", 30)
    print(R.to_string(index=False)); print(f"Laufzeit {time.time() - t0:.0f}s")
