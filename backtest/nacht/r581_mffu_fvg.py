# r581: MFFU Builder 50K mit der FVG-Familie aus r578 (Nutzer 25.11.: OHLCV fuer die MFFU-Simulation freigegeben). Ziel des Nutzers: jeden Monat 2.000 $.
# Stroeme (16 Jahre: NQ 2010-18 kursproportional, MNQ 2019-26; gepruefte Maschine; R aus dem ECHTEN Fuellkurs):
#   F1 A1 FVG 10m Kante, Ziel naechstes MSNR-Tag-Level | F2 A1 FVG 10m Kante, Ziel MSNR-4h | F3 A0 FVG 10m Kante, Ziel 2R | F4 A1 FVG 30m Kante, Ziel MSNR-Tag
#   K1 = F1 + MSNR-Tagesdurchbruch (S1 aus r575) | K2 = F1 + F4
#   ACHTUNG: die Familie ist nach r578b knapp NICHT robust (49 % statt 50 %) -> Ergebnis ist optimistisch.
# Konto: konto() aus r575 (13 Handrechnungen in test_neu T8): Eval +3.000 $, MLL 2.000 $ EOD-nachlaufend (Sperre +100), Tagespause 1.000 $, max 40 Micros,
#   Eval-Abo 107 $/Monat, Funded: Puffer 2.100 $, Auszahlung ab +500 $ (max 2.000 $), 48 h, >= 2 Gewinntage, Konsistenz 50 %, 80/20; nur EIN Funded-Konto.
#   Start jeden Monat 2010-08..2025-11, je 12 Monate. Risiko je Trade 250-1.000 $.
import sys, time, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import ict_lib as I
g75 = {"__name__": "modul"}; exec(open("nacht/r575_mffu_2k.py").read().rsplit('if __name__ == "__main__":', 1)[0], g75)
g78 = {"__name__": "modul"}; exec(open("nacht/r578_fvg_msnr.py").read().split('ZR = ((')[0], g78)
konto, EPOCHE, pf = g75["konto"], g75["EPOCHE"], g75["pf"]

def strom_fvg(D, S, name, jahre, skal):
    J = D["JAHR"]; kurs = pd.Series(D["CROH"]).groupby(J).median(); X = S[name]; X = X[np.argsort(X[:, 0], kind="stable")]; P = X[:, 0].astype(np.int64); z = []
    for y in range(jahre[0], jahre[1] + 1):
        m = J[np.minimum(P, len(J) - 1)] == y
        if m.sum() == 0: continue
        f = kurs[y] / 20000.0 if skal else 1.0; Xm = X[m]
        out, fi, ex = I.sim(P[m], Xm[:, 1].astype(np.int64), Xm[:, 2].astype(np.int64), Xm[:, 3], Xm[:, 4], Xm[:, 5], Xm[:, 6].astype(np.int64),
                            D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], 1.74 * f, 955, 4.0 * f, 150.0 * f)
        ok = (fi >= 0) & ~np.isnan(out[:, 0]); d = Xm[ok, 1]; lim = Xm[ok, 3]; st = Xm[ok, 4]; Of = D["O"][fi[ok]]
        gap = ((d == 1) & (Of <= lim - I.TICK)) | ((d == -1) & (Of >= lim + I.TICK)); e = np.where(gap, Of, lim)
        Ra = (e - st) * d; Ra = np.where(Ra > 0, Ra, (lim - st) * d)
        z.append(pd.DataFrame({"tag": D["TAG"][fi[ok]], "mi": D["MI"][fi[ok]], "R": out[ok, 0] / Ra, "Req": Ra / f}))
    return pd.concat(z)

if __name__ == "__main__":
    t0 = time.time()
    Dn, tn, Tn, _ = g75["vorbereiten"]("daten/nq_1m_db.parquet"); Dm, tm, Tm, _ = g75["vorbereiten"]("daten/mnq_1m_db.parquet")
    kal = np.array([t for t, _ in tn if (EPOCHE + pd.Timedelta(days=t)).year <= 2018] + [t for t, _ in tm if (EPOCHE + pd.Timedelta(days=t)).year >= 2019]); del Dn, Dm
    msnr = pd.concat([g75["strom_msnr"]("daten/nq_1m_db.parquet", (2010, 2018), True, 0.3), g75["strom_msnr"]("daten/mnq_1m_db.parquet", (2019, 2026), False, 0.3)])
    NAMEN = {"F1": "A1 FVG 10m Kante Ziel MSNR-Tag", "F2": "A1 FVG 10m Kante Ziel MSNR-4h", "F3": "A0 FVG 10m Kante Ziel 2R", "F4": "A1 FVG 30m Kante Ziel MSNR-Tag"}
    ST = {k: [] for k in NAMEN}
    for pfad, jahre, skal in (("daten/nq_1m_db.parquet", (2010, 2018), True), ("daten/mnq_1m_db.parquet", (2019, 2026), False)):
        D, LV = g78["laden"](pfad); S = g78["setups_alle"](D, LV, 0.1, 12)
        for k, nm in NAMEN.items(): ST[k].append(strom_fvg(D, S, nm, jahre, skal))
        del D, LV, S
    S_ = {f"{k} {NAMEN[k]}": pd.concat(v) for k, v in ST.items()}
    S_["K1 F1 + MSNR-Durchbruch"] = pd.concat([S_[f"F1 {NAMEN['F1']}"], msnr]); S_["K2 F1 + F4"] = pd.concat([S_[f"F1 {NAMEN['F1']}"], S_[f"F4 {NAMEN['F4']}"]])
    print(f"Stroeme fertig ({time.time() - t0:.0f}s), Handelstage {len(kal)}", flush=True)
    starts = [np.flatnonzero(kal >= (pd.Timestamp(f"{y}-{m:02d}-01") - EPOCHE).days)[0] for y in range(2010, 2026) for m in range(1, 13)
              if pd.Timestamp("2010-08-01") <= pd.Timestamp(f"{y}-{m:02d}-01") <= pd.Timestamp("2025-11-01")]
    zeilen = []; nj = len(kal) / 252
    for nm, X in S_.items():
        X = X[np.isin(X.tag, kal)]
        print(f"  {nm}: {len(X) / nj / 12:.1f} Trades/Monat | R-Mittel {X.R.mean():+.3f} | PF {pf(X.R.to_numpy()):.2f} | Treffer {100 * (X.R > 0).mean():.0f} % | "
              f"Sharpe/Jahr {X.R.mean() / X.R.std() * (len(X) / nj) ** 0.5:.2f} | Stop-Median {X.Req.median():.0f} Pkt", flush=True)
        tr = {}
        for t_, mi_, r_, q_ in sorted(zip(X.tag, X.mi, X.R, X.Req)): tr.setdefault(int(t_), []).append((float(r_), float(q_)))
        for risiko in (250, 400, 600, 800, 1000):
            M, NJ, A, E, F, ST_ = [], [], [], [], [], []
            for s in starts:
                ende = (EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=12) - EPOCHE).days; i1 = int(np.searchsorted(kal, ende))
                mon, ev, anz, erste = konto(kal, tr, s, i1, risiko)
                monate = [(EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=k)).strftime("%Y-%m") for k in range(12)]
                aus = np.array([mon.get(k, [0, 0])[0] for k in monate]); geb = np.array([mon.get(k, [0, 0])[1] for k in monate])
                M.append(aus); NJ.append(aus.sum() - geb.sum()); A.append(anz); E.append(ev); F.append(erste if erste is not None else np.nan); ST_.append(kal[s])
            M = np.array(M); NJ = np.array(NJ); jahr = np.array([(EPOCHE + pd.Timedelta(days=int(t))).year for t in ST_])
            zeilen.append({"Strom": nm[:34], "Risiko $": risiko, "Monate >= 2.000 $ %": round(100 * (M >= 2000).mean(), 1), "Monate mit Auszahlung %": round(100 * (M > 0).mean(), 1),
                           "Auszahlung/Monat Mittel $": round(M.mean()), "Netto/Jahr Median $": round(np.median(NJ)), "Netto/Jahr 25 %": round(np.percentile(NJ, 25)),
                           "Netto/Jahr 75 %": round(np.percentile(NJ, 75)), "Netto 2010-18": round(np.median(NJ[jahr <= 2018])), "Netto 2019-25": round(np.median(NJ[jahr >= 2019])),
                           ">=1 Auszahlung/Jahr %": round(100 * (np.array(A) > 0).mean()), "Evals Median": np.median(E), "erste Auszahlung (Mon.)": round(np.nanmedian(F), 1),
                           "Jahre 12x >= 2.000 $ %": round(100 * (M >= 2000).all(axis=1).mean(), 1)})
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r581_mffu_fvg.csv", index=False); pd.set_option("display.width", 320); pd.set_option("display.max_columns", 30)
    print(R.to_string(index=False)); print(f"Laufzeit {time.time() - t0:.0f}s")
