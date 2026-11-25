# r605: Regime-Filter fuer Strategie A (Nutzer 25.11.: "Strategie A handelt nur, wenn der Impuls in den letzten z. B. 60 Tagen oft weitergelaufen ist;
# entwickeln auf 2010-2018, testen auf 2019-2026"). Messgroesse NUR aus der Vergangenheit: Impuls-Tag = |Schluss 09:44 - Eroeffnung 09:30| > 0,15 x ATR;
# Weiterlauf = Vorzeichen(Impuls) x (Eroeffnung 15:55 - Schluss 09:44) / ATR. Je Tag: Quote "Weiterlauf > 0" bzw. mittlerer Weiterlauf der Impuls-Tage in den
# N Handelstagen DAVOR (ohne heute). Filter: A nur, wenn Quote >= Schwelle (bzw. Mittel > 0); zu wenig Geschichte -> A handelt (wie ohne Filter).
# Rest = Fassung 5 (B bis 12:00, gleiche Richtung, Tagessperre 600 $), 3 MNQ je Bot, Kosten streng, NQ 2010-18 kursproportional (wie r604c).
# Modus "entwicklung": nur NQ 2010-18, ganzes Raster; Wahl = hoechste Sharpe von Fassung 5, Nachbarn (N +- eine Stufe, gleiche Regel) muessen ebenfalls besser sein als
# ohne Filter -> r605_vorab.json. Modus "test": einmal MNQ 2019-22 und 2023-26; Urteil: Filter VERBESSERT, wenn PF UND Sharpe von Fassung 5 in BEIDEN Zeitraeumen hoeher.
import sys, json, itertools, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g4 = {"__name__": "modul"}; exec(open("nacht/r604c_16jahre.py").read().rsplit('if __name__ == "__main__":', 1)[0], g4)
g2 = g4["g"]; pf = g2["pf"]; AE = dict(eine=False, bBis=720, limit=600.0); P5 = dict(g2["BASIS"], **AE)
NS = (20, 40, 60, 90, 120); REGELN = (("Quote >= 0,50", "rate", 0.50), ("Quote >= 0,55", "rate", 0.55), ("Quote >= 0,60", "rate", 0.60), ("Mittel > 0", "mean", 0.0))

def tagesmerkmale(D):
    O, H, L, C, MI, TAG = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG")); u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]; sp = []; rows = []
    for t, a, b in zip(u, st, en):
        ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]
        if len(r) == 0: continue
        atr = np.mean(sp[-14:]) if len(sp) >= 14 else np.nan; j944 = ii[MI[ii] == 584]; j955 = ii[MI[ii] == 955]; imp = False; cont = np.nan
        if np.isfinite(atr) and len(j944) and len(j955) and MI[r[0]] == 570:
            mv = C[j944[0]] - O[r[0]]
            if abs(mv) > 0.15 * atr: imp = True; cont = np.sign(mv) * (O[j955[0]] - C[j944[0]]) / atr
        rows.append((int(t), imp, cont)); sp.append(H[r].max() - L[r].min())
    F = pd.DataFrame(rows, columns=["tag", "imp", "cont"]); w = F.cont.where(F.imp)
    for N in NS:
        F[f"rate{N}"] = (w > 0).astype(float).where(F.imp).rolling(N, min_periods=max(5, N // 4)).mean().shift(1)     # nur Tage DAVOR
        F[f"mean{N}"] = w.rolling(N, min_periods=max(5, N // 4)).mean().shift(1)
    return F.set_index("tag")

def erlaubt(F, art, N, schw):
    x = F[f"{art}{N}"]; return (x.isna() | ((x >= schw) if art == "rate" else (x > schw))).to_dict()

def auswerten(T, kal, ok_A=None, nur_A=False):
    T = T if ok_A is None else T[(T.bot != "A") | T.tag.map(ok_A).fillna(True).astype(bool)]
    if nur_A: T = T[T.bot == "A"]
    X = g2["regeln"](T, P5); y = X.groupby("tag").usd.sum().reindex(kal, fill_value=0.0); d = pd.Timestamp("2000-01-01") + pd.to_timedelta(kal, unit="D")
    m = pd.Series(y.values, index=d).groupby(d.strftime("%Y-%m")).sum()
    return dict(Trades=len(X), PF=round(pf(X.usd.values), 3), Sharpe=round(y.mean() / y.std() * np.sqrt(252), 3), **{"$/Monat": round(m.mean())},
                **{"max. Rueckgang $": round((y.cumsum() - y.cumsum().cummax()).min())})

def daten(key):
    pfad, jahre, skal = {"nq": ("daten/nq_1m_db.parquet", (2010, 2018), True), "mnq": ("daten/mnq_1m_db.parquet", (2019, 2026), False)}[key]
    D = g4["lade"](pfad); T, tj = g4["trades"](D, AE, jahre, skal); F = tagesmerkmale(D); return D, T, tj, F

def kal_von(D, tj, j0, j1): return np.array(sorted(set(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if j0 <= tj.get(t, 0) <= j1)))

if __name__ == "__main__":
    modus = sys.argv[1] if len(sys.argv) > 1 else "entwicklung"; pd.set_option("display.width", 220); pd.set_option("display.max_rows", 100)
    if modus == "entwicklung":
        D, T, tj, F = daten("nq"); kal = kal_von(D, tj, 2010, 2018); basis = auswerten(T, kal); basisA = auswerten(T, kal, nur_A=True); z = []
        print("Ohne Filter (NQ 2010-18):", basis, "| nur A:", basisA)
        for (rn, art, schw), N in itertools.product(REGELN, NS):
            ok = erlaubt(F, art, N, schw); r = auswerten(T, kal, ok); rA = auswerten(T, kal, ok, nur_A=True)
            z.append({"Regel": rn, "N": N, **r, "PF nur A": rA["PF"], "Sharpe nur A": rA["Sharpe"], "A-Trades": rA["Trades"]})
        R = pd.DataFrame(z); R["besser als ohne"] = (R.Sharpe > basis["Sharpe"]) & (R.PF > basis["PF"]); print(R.to_string(index=False)); R.to_csv("nacht/r605_entwicklung.csv", index=False)
        kand = []
        for i, r in R.sort_values("Sharpe", ascending=False).iterrows():
            nachb = R[(R.Regel == r.Regel) & (R.N.isin([NS[k] for k in range(len(NS)) if abs(k - NS.index(r.N)) == 1]))]
            if r["besser als ohne"] and nachb["besser als ohne"].all(): kand.append(r); break
        print(f"\nVarianten besser als ohne Filter: {int(R['besser als ohne'].sum())} von {len(R)}")
        if kand:
            w = kand[0]; json.dump({"erstellt": "VOR dem Blick auf 2019-2026", "Regel": w.Regel, "N": int(w.N), "art": dict((a, b) for a, b, c in [(x[0], x[1], x[2]) for x in REGELN])[w.Regel],
                                    "schwelle": dict((x[0], x[2]) for x in REGELN)[w.Regel], "Entwicklung": {k: (float(w[k]) if k != "Regel" else w[k]) for k in ("Trades", "PF", "Sharpe", "$/Monat")},
                                    "ohne Filter": basis, "Urteil": "VERBESSERT, wenn PF UND Sharpe von Fassung 5 mit Filter in MNQ 2019-22 UND MNQ 2023-26 hoeher als ohne Filter"},
                                   open("nacht/r605_vorab.json", "w"), indent=1, ensure_ascii=False)
            print("GEWAEHLT (vorab festgeschrieben):", w.Regel, "N =", int(w.N), dict(w))
        else: print("KEINE Variante mit stabilen Nachbarn besser als ohne Filter -> nichts fuer den Test vorzumerken")
    if modus == "test":
        V = json.load(open("nacht/r605_vorab.json")); D, T, tj, F = daten("mnq"); ok = erlaubt(F, V["art"], V["N"], V["schwelle"]); z = []
        for zr, j0, j1 in (("MNQ 2019-22", 2019, 2022), ("MNQ 2023-26", 2023, 2026)):
            kal = kal_von(D, tj, j0, j1); Tz = T[T.tag.map(tj).between(j0, j1)]
            for nm, okx, na in (("ohne Filter", None, False), (f"mit Filter ({V['Regel']}, N={V['N']})", ok, False), ("nur A ohne Filter", None, True), ("nur A mit Filter", ok, True)):
                z.append({"Zeitraum": zr, "Variante": nm, **auswerten(Tz, kal, okx, na)})
        R = pd.DataFrame(z); print(R.to_string(index=False)); R.to_csv("nacht/r605_test.csv", index=False)
        o = R[R.Variante == "ohne Filter"].set_index("Zeitraum"); m = R[R.Variante.str.startswith("mit Filter")].set_index("Zeitraum")
        ok_ = ((m.PF > o.PF) & (m.Sharpe > o.Sharpe)).all(); print(f"\nVORAB-URTEIL: {'VERBESSERT (beide Testzeitraeume)' if ok_ else 'NICHT verbessert'}")
