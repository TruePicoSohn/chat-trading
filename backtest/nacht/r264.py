# Runde 264: AUSWAHL-TEST ueber ALLE Quellen je Markt: Top-20 Varianten nach min(PF Lernen, PF Pruefen) (nur 2021-2025) -> wie gut 2026?
# Dasselbe Verfahren auf die Kontroll-Varianten (Muenzwurf bzw. Gegenrichtung). Nur wenn die echte Auswahl 2026 klar besser ist, traegt die Quelle.
import numpy as np, pandas as pd, os
def auswahl(df, pl, pp, pt, nl, np_, nt, k=20):
    x = df[(df[nl] >= 40) & (df[np_] >= 25) & (df[nt] >= 10)].copy()
    if len(x) == 0: return np.nan, np.nan, 0
    x["s"] = np.minimum(x[pl], x[pp]); x = x.sort_values("s", ascending=False).head(k)
    return x[pt].median(), (x[pt] > 1).mean(), len(x)
rows = []
for m in ("MNQ", "ES", "MGC", "MCL", "BTC"):
    Q = {"Maschine R1": f"nacht/r255_{m}_varianten.csv.gz" if m != "MNQ" else "nacht/r244_varianten.csv.gz",
         "Maschine R2": f"nacht/r256_{m}_varianten.csv.gz" if m != "MNQ" else "nacht/r245_varianten.csv.gz",
         "Volumenprofil/Vortag": f"nacht/r260_{m}_varianten.csv.gz" if m != "MNQ" else "nacht/r250_varianten.csv.gz",
         "Swing (Tage halten)": f"nacht/r261_{m}_varianten.csv.gz"}
    for qn, f in Q.items():
        if not os.path.exists(f): continue
        R = pd.read_csv(f)
        for mod in ("Regel", "Muenze", "gegen"):
            a, b, n = auswahl(R[R.Modus == mod], "PF_L", "PF_P", "PF_T", "N_L", "N_P", "N_T"); rows.append((m, qn, mod, a, b, n))
    f = f"nacht/r147_{m}_erg.pkl"
    if os.path.exists(f):
        E = pd.read_pickle(f)
        for mod, z in (("Regel", False), ("Muenze", True)):
            a, b, n = auswahl(E[E.zufall == z], "pf_A", "pf_B", "pf_C", "n_A", "n_B", "n_C"); rows.append((m, "Bibliothek", mod, a, b, n))
    f = f"nacht/r262_{m}_fvg.csv" if m != "MNQ" else "nacht/r219_fvg_mtf.csv"
    if os.path.exists(f):
        F = pd.read_csv(f)
        for mod, rr in (("Regel", "mit"), ("gegen", "gegen")):
            a, b, n = auswahl(F[F.Richtung == rr], "PF 21-23", "PF 24-25", "PF 2026", "N 21-23", "N 24-25", "N 2026"); rows.append((m, "FVG/IFVG-Kette", mod, a, b, n))
T = pd.DataFrame(rows, columns=["Markt", "Quelle", "Modus", "PF2026_Median", "Anteil_PF2026>1", "n"])
P = T.pivot_table(index=["Markt", "Quelle"], columns="Modus", values=["PF2026_Median", "Anteil_PF2026>1"]).round(2)
pd.set_option("display.width", 220); print(P.to_string())
T.to_csv("nacht/r264_auswahltest.csv", index=False)
