# r713b: Korrektur zu r713 Teil 1 - das vorab geplante datengetriebene Rollen fiel an Rohoel durch (nur 19 % Treffer gegen die Verfallsregel).
# Daher Verfallsregeln der Boerse: Heizoel/Benzin = letzter Handelstag des Vormonats -> Wechsel am 1. Handelstag; Erdgas = 3 Handelstage vor dem 1. des
# Liefermonats -> Wechsel am vorletzten Handelstag des Monats; Propan wie Heizoel (Annahme, Pruefung zeigt es). Pruefung je Markt: Versatz 0 muss am besten passen.
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
src = open("nacht/r713_energie.py").read().split('\nif __name__ == "__main__":')[0]; exec(src)


def roll_regel(ds, art):
    ds = pd.DatetimeIndex(ds); roll = np.zeros(len(ds), bool)
    for _, idx in pd.Series(np.arange(len(ds))).groupby([ds.year, ds.month]):
        i = idx.values
        if art == "monatsanfang": roll[i[0]] = True
        elif art == "erdgas" and len(i) >= 2: roll[i[-2]] = True
    return roll


def versatz(F, roll):
    c = F[["c1", "c2", "c3"]].values.astype(float); j0 = np.flatnonzero(roll); out = []
    for k in range(-3, 4):
        j = j0 + k; j = j[(j > 0) & (j < len(c))]
        out.append(np.nanmean(np.abs(c[j, 0] - c[j - 1, 1]) - np.abs(c[j, 0] - c[j - 1, 0])))
    return out


if __name__ == "__main__":
    pd.set_option("display.width", 230)
    Cr = lade_futures(); print("Rohoel (Regel r712) Versatz -3..+3:", [round(v, 3) for v in versatz(Cr, rolltage(Cr.datum))])
    G1 = kurve("PET_PRI_FUT_S1_D.xls", "Data 2"); G2 = kurve("PET_PRI_FUT_S1_D.xls", "Data 3"); G1 = G1[G1.datum < "2006-01-01"].reset_index(drop=True); G2 = G2[G2.datum >= "2006-01-01"].reset_index(drop=True)
    MK = {"Heizoel": (kurve("PET_PRI_FUT_S1_D.xls", "Data 4"), "monatsanfang", 0.0005), "Erdgas": (kurve("NG_PRI_FUT_S1_D.xls", "Data 2"), "erdgas", 0.001),
          "Propan": (kurve("PET_PRI_FUT_S1_D.xls", "Data 5"), "monatsanfang", 0.0005), "Benzin NYH": (G1, "monatsanfang", 0.0005), "Benzin RBOB": (G2, "monatsanfang", 0.0005)}
    ok = {}
    for nm, (F, art, rate) in MK.items():
        r = roll_regel(F.datum, art); v = versatz(F, r); ok[nm] = int(np.argmin(v)) == 3
        print(f"{nm:12s} Versatz -3..+3: {[round(x, 4) for x in v]} -> {'Regel passt (Versatz 0 am besten)' if ok[nm] else 'Regel passt NICHT'}")
    # Teil 1 neu mit Verfallsregeln
    rows = []; NORM = {}
    pnlC, rollC = tagesergebnis(Cr); sigC = pd.Series(pnlC).rolling(60, min_periods=40).std().to_numpy(); dsC = pd.DatetimeIndex(Cr.datum)
    for rn, pos in regeln(Cr, np.nancumsum(np.nan_to_num(pnlC))).items(): NORM[("Rohoel", rn)] = pd.Series(ergebnis(pos, pnlC, rollC.astype(float), sigC), index=dsC)
    serien = {}
    for nm in ("Heizoel", "Erdgas", "Propan"):
        F, art, rate = MK[nm]; r = roll_regel(F.datum, art); serien[nm] = (F, pnl_aus(F, r), r.astype(float), rate)
    F1, F2 = MK["Benzin NYH"][0], MK["Benzin RBOB"][0]; r1, r2 = roll_regel(F1.datum, "monatsanfang"), roll_regel(F2.datum, "monatsanfang")
    p1, p2 = pnl_aus(F1, r1), pnl_aus(F2, r2); p2[0] = np.nan
    serien["Benzin"] = (pd.concat([F1, F2]).reset_index(drop=True), np.r_[p1, p2], np.r_[r1, r2].astype(float), 0.0005)
    for nm, (F, pnl, roll, rate) in serien.items():
        preis = np.nancumsum(np.nan_to_num(pnl)); sig = pd.Series(pnl).rolling(60, min_periods=40).std().to_numpy(); ds = pd.DatetimeIndex(F.datum)
        for rn, pos in regeln(F, preis).items():
            r = ergebnis_rel(pos, pnl, roll, sig, F.c1.values, rate); NORM[(nm, rn)] = pd.Series(r, index=ds)
            a = kennz(r, ds, "1990-01-01", "2024-12-31", BL_ALL); t = kennz(r, ds, *TEST, BL_TEST)
            rows.append(dict(Markt=nm, Regel=rn, Sharpe_gesamt=a["Sharpe"], Jahre_plus=a["Jahre_plus"], Sharpe_2006_24=t["Sharpe"], Bloecke_2006_24=t["Bloecke_plus"], MaxRueck_R=a["MaxRueck_R"]))
    T = pd.DataFrame(rows); T.to_csv("nacht/r713b_teil1.csv", index=False)
    print("\n=== TEIL 1 NEU (Verfallsregeln) ==="); print(T.to_string(index=False))
    a = T[T.Regel == "Trend 60 + Carry C1-C2"]; n_ok = int((a.Sharpe_gesamt >= 0.3).sum())
    print(f"Erfolg laut Vorab (Trend 60 + Carry Sharpe >= 0,3 in >= 3 von 4 anderen Maerkten): {n_ok} von {len(a)} -> {'JA' if n_ok >= 3 else 'NEIN'}")
    for rn in ("Trend 60 + Carry C1-C2", "Carry C1-C2 long/flat", "Trend 60 long/short"):
        D = pd.concat({m: NORM[(m, rn)] for m in ("Rohoel", "Heizoel", "Benzin", "Erdgas")}, axis=1); port = D.mean(axis=1, skipna=True)
        txt = []
        for von, bis in (("1994-01-01", "2005-12-31"), ("2006-01-01", "2011-12-31"), ("2012-01-01", "2017-12-31"), ("2018-01-01", "2024-04-05"), ("2006-01-01", "2024-04-05")):
            x = port[von:bis].dropna(); txt.append(f"{von[:4]}-{bis[:4]} {x.mean() / x.std() * np.sqrt(252):.2f}")
        print(f"  Energie-Portfolio {rn}: Sharpe " + " | ".join(txt))
