# r752b: Nutzer "schaue auf alle Wochentage": je Bot und Wochentag - Wirkung des Weglassens in Lernen UND Pruefen, und in wie vielen Jahren der Tag im Minus war.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; s = open("nacht/r752_wochentage.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("def pf(")], g)
BOTS, WT = g["BOTS"], g["WT"]
def pf(x): return x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf
zeilen = []
for nm, (D, grenze, nwt) in BOTS.items():
    D = D[D.datum <= "2026-11-30"].copy(); D["wt"] = D.datum.dt.weekday; D["j"] = D.datum.dt.year; L = D[D.datum < grenze]; P = D[D.datum >= grenze]
    print(f"\n=== {nm} (Lernen bis {pd.Timestamp(grenze).year - 1}, Pruefen ab {pd.Timestamp(grenze).year})")
    print("Tag weglassen | Lernen: Gewinn danach / PF danach | Pruefen: Gewinn danach / PF danach | Jahre im Minus | Urteil")
    print(f"  (nichts)     |   {L.R.sum():+7.1f} / {pf(L.R.values):.2f}         |   {P.R.sum():+7.1f} / {pf(P.R.values):.2f}")
    for w in range(nwt):
        dl, dp = L[L.wt != w].R, P[P.wt != w].R; jahr = D[D.wt == w].groupby("j").R.sum()
        besser_l = dl.sum() > L.R.sum(); besser_p = dp.sum() > P.R.sum()
        urteil = "in BEIDEN besser -> Kandidat" if besser_l and besser_p else ("nur im Pruefen besser" if besser_p else ("nur im Lernen besser" if besser_l else "schlechter"))
        print(f"  ohne {WT[w]}      |   {dl.sum():+7.1f} / {pf(dl.values):.2f}         |   {dp.sum():+7.1f} / {pf(dp.values):.2f}         | {int((jahr < 0).sum())} von {len(jahr)}        | {urteil}")
        zeilen.append(dict(Bot=nm, ohne=WT[w], Lernen_vorher=L.R.sum(), Lernen_nachher=dl.sum(), Pruefen_vorher=P.R.sum(), Pruefen_nachher=dp.sum(),
                           PF_Pruefen_vorher=pf(P.R.values), PF_Pruefen_nachher=pf(dp.values), Jahre_Minus=int((jahr < 0).sum()), Jahre=len(jahr), Urteil=urteil))
Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r752b_alle_wochentage.csv", index=False)
print("\nKandidaten (Weglassen in Lernen UND Pruefen besser):", Z[Z.Urteil.str.startswith("in BEIDEN")][["Bot", "ohne"]].values.tolist())
