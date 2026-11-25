# r576c: "und co" - optimistisches Buendel fuer MFFU Builder 50K (Regeln/Simulator aus r575). NUR BESCHREIBEND: ausser MSNR ist nichts bestaetigt.
#   B1 MSNR-Tagesdurchbruch 0,3 ATR 2R (bestaetigt) | B2 B1 + NY-Eroeffnung "Vorlauf 240 Min faden" (r576, Familie NICHT robust, r576b)
#   B3 B2 + Vormittags-Momentum 10:30 (r574b/c, NICHT bestaetigt). Gleiche Kennzahlen wie r575 (Start jeden Monat 2010-08..2025-11, je 12 Monate).
import sys, time, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
exec(open("nacht/r575_mffu_2k.py").read().rsplit('if __name__ == "__main__":', 1)[0])
exec(open("nacht/r576b_nachbarn.py").read().split('if __name__ == "__main__":')[0])
if __name__ == "__main__":
    t0 = time.time()
    Dn, tn, Tn, _ = vorbereiten("daten/nq_1m_db.parquet"); Dm, tm, Tm, _ = vorbereiten("daten/mnq_1m_db.parquet")
    kal = np.array([t for t, _ in tn if (EPOCHE + pd.Timedelta(days=t)).year <= 2018] + [t for t, _ in tm if (EPOCHE + pd.Timedelta(days=t)).year >= 2019])
    msnr = pd.concat([strom_msnr("daten/nq_1m_db.parquet", (2010, 2018), True, 0.3), strom_msnr("daten/mnq_1m_db.parquet", (2019, 2026), False, 0.3)])
    mom = pd.concat([strom_momentum(Dn, tn, Tn, (2010, 2018), True), strom_momentum(Dm, tm, Tm, (2019, 2026), False)])
    k1 = []
    for pfad, jahre, skal in (("daten/nq_1m_db.parquet", (2010, 2018), True), ("daten/mnq_1m_db.parquet", (2019, 2026), False)):
        D = laden(pfad); X = familie(D, oeffnungen(D, "MI", 570), "K1", 240, 0.5, 0.5)["2R"]; t_ = lauf(D, X, jahre, skal, False, mit_trades=True)["trades"]
        t_["mi"] = (t_.mi + 1080) % 1440; k1.append(t_)
    k1 = pd.concat(k1)
    S = {"B1 MSNR": msnr, "B2 MSNR + NY-Eroeffnung faden": pd.concat([msnr, k1]), "B3 B2 + Momentum 10:30": pd.concat([msnr, k1, mom])}
    starts = [np.flatnonzero(kal >= (pd.Timestamp(f"{y}-{m:02d}-01") - EPOCHE).days)[0] for y in range(2010, 2026) for m in range(1, 13)
              if pd.Timestamp("2010-08-01") <= pd.Timestamp(f"{y}-{m:02d}-01") <= pd.Timestamp("2025-11-01")]
    zeilen = []
    for nm, X in S.items():
        X = X[np.isin(X.tag, kal)]; n_j = len(kal) / 252
        print(f"{nm}: {len(X) / n_j / 12:.1f} Trades/Monat | R-Mittel {X.R.mean():+.3f} | PF {pf(X.R.to_numpy()):.2f} | Sharpe/Jahr {X.R.mean() / X.R.std() * (len(X) / n_j) ** 0.5:.2f}", flush=True)
        tr = {}
        for t_, mi_, r_, q_ in sorted(zip(X.tag, X.mi, X.R, X.Req)): tr.setdefault(int(t_), []).append((float(r_), float(q_)))
        for risiko in (400, 600, 800, 1000):
            M, NJ, A = [], [], []
            for s in starts:
                ende = (EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=12) - EPOCHE).days; i1 = int(np.searchsorted(kal, ende))
                mon, ev, anz, erste = konto(kal, tr, s, i1, risiko)
                monate = [(EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=k)).strftime("%Y-%m") for k in range(12)]
                aus = np.array([mon.get(k, [0, 0])[0] for k in monate]); geb = np.array([mon.get(k, [0, 0])[1] for k in monate])
                M.append(aus); NJ.append(aus.sum() - geb.sum()); A.append(anz)
            M = np.array(M); NJ = np.array(NJ)
            zeilen.append({"Buendel": nm, "Risiko $": risiko, "Monate >= 2.000 $ %": round(100 * (M >= 2000).mean(), 1), "Monate mit Auszahlung %": round(100 * (M > 0).mean(), 1),
                           "Auszahlung/Monat Mittel $": round(M.mean()), "Netto/Jahr Median $": round(np.median(NJ)), "Netto/Jahr 25 %": round(np.percentile(NJ, 25)),
                           "Netto/Jahr 75 %": round(np.percentile(NJ, 75)), "Jahre 12x >= 2.000 $ %": round(100 * (M >= 2000).all(axis=1).mean(), 1)})
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r576c_buendel_mffu.csv", index=False); pd.set_option("display.width", 250); print(R.to_string(index=False)); print(f"Laufzeit {time.time() - t0:.0f}s")
