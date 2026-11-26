# r646b: nur Information zu r646 Teil c - Long Asien-Sitzung (18:00 -> 02:00 NY) je Handelstag mit MGC-artigen Kosten (Mitte +/- 0,05 $ + 0,12 $/Unze Kommission)
# und mit HistData-Spread; je Jahr, Sharpe, max. Rueckgang, je 1 MGC (10 oz). Nicht vorab als Hauptregel festgelegt (r646 c verlangte netto mit Datenspread -> nicht bestanden).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r646_gold_breit.py").read().rsplit('if __name__ == "__main__":', 1)[0]; g = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(src, g)
TSR, DAYR, ds, de, WT_TAG, JAHR_TAG, MO, AO, BO = (g[k] for k in ("TSR", "DAYR", "ds", "de", "WT_TAG", "JAHR_TAG", "MO", "AO", "BO"))
z = []
for a_, b_ in zip(ds, de):
    d = DAYR[a_]
    if WT_TAG[d] >= 5: continue
    k1 = a_ + np.searchsorted(TSR[a_:b_], 8 * 3600)
    if k1 >= b_ or k1 - a_ < 50 or TSR[a_] > 4000: continue                                       # Feed beginnt im Sommer erst 19:00 NY (18:00 EST fest) -> bis 1,1 h erlauben
    z.append((JAHR_TAG[d], float(MO[k1] - MO[a_]) - 0.10 - 0.12, float(BO[k1] - AO[a_])))
Z = pd.DataFrame(z, columns=["jahr", "mgc", "histdata"]); Z[["mgc", "histdata"]] *= 10
for sp in ("mgc", "histdata"):
    y = Z.groupby("jahr")[sp].sum().round(); x = Z[sp]; eq = x.cumsum()
    print(f"\nLong Asien 18-02 je 1 MGC, Kosten {sp}: Tage {len(x)}, Summe {x.sum():+,.0f} $, Treffer {100 * (x > 0).mean():.0f} %, Sharpe {x.mean() / x.std() * np.sqrt(252):.2f}, "
          f"max. Rueckgang {(eq - eq.cummax()).min():,.0f} $\n  je Jahr: {y.to_dict()}")
