# Runde 214: Kombi P/B/C/L + neuer Baustein W (r213) - Auswahl nur 2021-25 (Lucid 50K), Test 2026.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, itertools
exec(open("nacht/r209.py").read().split("TR = pd.DataFrame(")[0])
W = pd.read_pickle("nacht/r213_bausteine.pkl"); W = W[W.s == "W"]
TR = pd.concat([pd.DataFrame(genP() + gen() + genL(), columns=["s", "dt", "ein", "aus", "dr", "usd", "mae"]), W[W.dt.isin(TAGE)]]).sort_values(["dt", "ein"]).reset_index(drop=True)
TA = np.array(TAGE); lern = TA < "2026-01-01"; test = ~lern
starts = [i for i in range(len(TAGE)) if (i == 0 or TAGE[i][:7] != TAGE[i - 1][:7]) and TAGE[i] <= "2024-12-31"]
D = pd.DataFrame({s: g.groupby("dt").usd.sum().reindex(TAGE).fillna(0) for s, g in TR.groupby("s")}); print("Korrelation:\n" + D.corr().round(2).to_string())
rows = []
for kP, kB, kC, kL, kW in itertools.product((1, 2, 3), (0, 1), (0, 1, 2), (0, 1, 2, 3), (0, 1, 2, 3)):
    k = dict(P=kP, B=kB, C=kC, L=kL, W=kW); p, t = konto(TR, k); a = lucid(p, t, starts); eq = np.cumsum(p[lern])
    rows.append(dict(**k, PF_21_25=round(pf(p[lern][p[lern] != 0]), 2), Summe_21_25=round(p[lern].sum()), MaxDD_21_25=round((eq - np.maximum.accumulate(eq)).min()),
                     Eval=round(a[0], 2), Tage=a[1], Ausz_je_Versuch=round(a[2]), Funded_geplatzt=round(a[3], 2), PF_2026=round(pf(p[test][p[test] != 0]), 2), Summe_2026=round(p[test].sum())))
R = pd.DataFrame(rows).sort_values("Ausz_je_Versuch", ascending=False); R.to_csv("nacht/r214_kombis.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30)
print(f"\n{len(R)} Kombinationen, Rang nach 2021-25:"); print(R.head(12).to_string(index=False))
print("\nReferenz P2 C1 L2 (ohne W):"); print(R[(R.P == 2) & (R.B == 0) & (R.C == 1) & (R.L == 2) & (R.W == 0)].to_string(index=False))
