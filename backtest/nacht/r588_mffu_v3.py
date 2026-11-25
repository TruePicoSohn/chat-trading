# r588: MFFU Builder 50K mit V3 Noise-Area (Nutzer-Skript 3in1, in r585 ueber 16 J. PF 1,25-1,36) und V3 + VB 85. Ziel des Nutzers: jeden Monat 2.000 $.
# Trades aus dem gepruefter Nachbau (test_pine.py 0 Fehler), 16 Jahre Minutenmodell, STRENGE Kosten (1,74 Pkt je Runde); NQ 2010-18 kursproportional.
# V3 hat keinen festen Stop (Ausstieg zur halben Stunde) -> feste Kontraktzahl n MNQ (1, 2, 3, 4, 6, 8). Kontoregeln/Simulator wie r575 (konto(), 13 Handrechnungen).
import sys, time, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g5 = {"__name__": "modul"}; exec(open("nacht/r585_pine_vb85_3in1.py").read().split('ZR = ((')[0], g5)
g75 = {"__name__": "modul"}; exec(open("nacht/r575_mffu_2k.py").read().rsplit('if __name__ == "__main__":', 1)[0], g75)
konto, EPOCHE, pf = g75["konto"], g75["EPOCHE"], g5["pf"]

def trades(fn, DS, DB):
    T = []
    for key, jahre in (("nq", (2010, 2018)), ("mnq", (2019, 2026))):
        D = DS[key]; kurs = pd.Series(D["CROH"]).groupby(D["JAHR"]).median()
        for y in range(jahre[0], jahre[1] + 1):
            f = kurs[y] / 20000.0 if key == "nq" else 1.0
            for e in fn(D, g5["Ausfuehrung"](D, "min", f), (y, y), key, f, DB): T.append((e["tag"], e["pnl_streng"] / f))
    return T

if __name__ == "__main__":
    t0 = time.time(); DS = {k: g5["laden"](p) for k, p in (("nq", "daten/nq_1m_db.parquet"), ("mnq", "daten/mnq_1m_db.parquet"))}
    DB = {k: g5["tagesbalken"](D) for k, D in DS.items()}
    V3 = trades(lambda D, X, j, k, f, DB: g5["v3_noise"](D, X, j), DS, DB); VB = trades(lambda D, X, j, k, f, DB: g5["vb85"](D, X, DB[k], j), DS, DB)
    Dn = DS["nq"]; Dm = DS["mnq"]
    kal = np.array(sorted(set([int(t) for t in np.unique(Dn["TAG"][(Dn["JAHR"] <= 2018) & (Dn["MI"] == 600)])] + [int(t) for t in np.unique(Dm["TAG"][(Dm["JAHR"] >= 2019) & (Dm["MI"] == 600)])])))
    starts = [np.flatnonzero(kal >= (pd.Timestamp(f"{y}-{m:02d}-01") - EPOCHE).days)[0] for y in range(2010, 2026) for m in range(1, 13)
              if pd.Timestamp("2010-08-01") <= pd.Timestamp(f"{y}-{m:02d}-01") <= pd.Timestamp("2025-11-01")]
    zeilen = []; nj = len(kal) / 252
    for nm, T in (("V3 Noise-Area", V3), ("V3 + VB 85", V3 + VB)):
        x = np.array([p for _, p in T]); tage = pd.Series([p for _, p in T]).groupby([t for t, _ in T]).sum()
        dsh = tage.reindex(kal, fill_value=0.0); sh = dsh.mean() / dsh.std() * np.sqrt(252)
        print(f"{nm}: {len(x) / nj:.0f} Trades/Jahr | PF {pf(x):.2f} | Pkt/Trade {x.mean():+.2f} | $/Jahr je MNQ {x.sum() * 2 / nj:,.0f} | Sharpe/Jahr (Tage) {sh:.2f} | "
              f"schlechtester Tag {tage.min() * 2:,.0f} $ je MNQ", flush=True)
        for n in (1, 2, 3, 4, 6, 8):
            tr = {}
            for t, p in sorted(T): tr.setdefault(int(t), []).append((p / 1.0, 1.0))                         # Req = 1 Pkt, Risiko 2 n $ -> genau n Micros
            M, NJ, A, E = [], [], [], []
            for s in starts:
                ende = (EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=12) - EPOCHE).days; i1 = int(np.searchsorted(kal, ende))
                mon, ev, anz, erste = konto(kal, tr, s, i1, 2.0 * n)
                monate = [(EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=k)).strftime("%Y-%m") for k in range(12)]
                aus = np.array([mon.get(k, [0, 0])[0] for k in monate]); geb = np.array([mon.get(k, [0, 0])[1] for k in monate])
                M.append(aus); NJ.append(aus.sum() - geb.sum()); A.append(anz); E.append(ev)
            M = np.array(M); NJ = np.array(NJ)
            zeilen.append({"Strategie": nm, "MNQ": n, "Monate >= 2.000 $ %": round(100 * (M >= 2000).mean(), 1), "Monate mit Auszahlung %": round(100 * (M > 0).mean(), 1),
                           "Auszahlung/Monat Mittel $": round(M.mean()), "Netto/Jahr Median $": round(np.median(NJ)), "Netto/Jahr 25 %": round(np.percentile(NJ, 25)),
                           "Netto/Jahr 75 %": round(np.percentile(NJ, 75)), ">=1 Auszahlung/Jahr %": round(100 * (np.array(A) > 0).mean()), "Evals Median": np.median(E),
                           "Jahre 12x >= 2.000 $ %": round(100 * (M >= 2000).all(axis=1).mean(), 1)})
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r588_mffu_v3.csv", index=False); pd.set_option("display.width", 250); print(R.to_string(index=False)); print(f"Laufzeit {time.time() - t0:.0f}s")
