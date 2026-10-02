# Auswertung r294 (Chris Creamer). Kerzen-Varianten: Lernen/Pruefen/Test. Orderflow-Varianten: nur 09/2025-09/2026 (PF_P = 09-12/2025, PF_T = 2026).
import numpy as np, pandas as pd
R = pd.read_csv("nacht/r294_chris.csv"); pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200)
K = R[~R.Orderflow].copy(); K["besteht"] = (K.PF_L > 1) & (K.PF_P > 1) & (K.PF_T > 1); K["Summe"] = K["$L"] + K["$P"] + K["$T"]
print("=== 5 JAHRE KERZEN: Anteil bestanden / Median-PF nach Modus")
print(K.groupby("Modus").agg(Var=("N", "size"), bestanden=("besteht", "mean"), PF_L=("PF_L", "median"), PF_P=("PF_P", "median"), PF_T=("PF_T", "median"), Summe=("Summe", "median")).round(2).to_string())
for dim in ("Umfeld", "Location", "Bestaetigung", "Volumen", "Ziel", "Ende"):
    print(f"\nMedian-PF (mit) nach {dim}:"); print(K[K.Modus == "mit"].groupby(dim)[["PF_L", "PF_P", "PF_T", "N"]].median().round(2).to_string())
print("\nChris-Regel genau (Umfeld POC 2T, Fib unter VA, A+B, 20k):")
print(K[(K.Umfeld == "POC 2T") & (K.Location == "Fib unter VA") & (K.Bestaetigung == "A+B") & (K.Volumen == "20k")][["Ziel", "Ende", "Modus", "N", "PF_L", "$L", "PF_P", "$P", "PF_T", "$T"]].to_string(index=False))
for mod in ("mit", "gegen", "Muenze"):
    y = K[(K.Modus == mod) & (K.N_T >= 10)].copy(); y["s"] = np.minimum(y.PF_L, y.PF_P); y = y.sort_values("s", ascending=False).head(20)
    print(f"Auswahl-Test {mod}: Top-20 -> PF 2026 Median {y.PF_T.median():.2f} ({(y.PF_T > 1).mean():.0%} > 1)")
y = K[K.Modus == "mit"].copy(); y["s"] = np.minimum(y.PF_L, y.PF_P); print("\nBeste 'mit':"); print(y.sort_values("s", ascending=False).head(10).drop(columns=["Orderflow", "Treffer", "s"]).to_string(index=False))
O_ = R[R.Orderflow].copy()
print("\n=== ORDERFLOW-Varianten (Tick-Jahr): PF 09-12/2025 | PF 2026")
print(O_.groupby("Modus").agg(Var=("N", "size"), N=("N", "median"), PF_P=("PF_P", "median"), PF_T=("PF_T", "median")).round(2).to_string())
print("Gleiche Varianten OHNE Orderflow im selben Zeitraum ist nicht getrennt -> Vergleich ueber 2026:")
k26 = K[K.Modus == "mit"].groupby(["Umfeld", "Location", "Bestaetigung", "Volumen", "Ziel", "Ende"]).PF_T.first()
o26 = O_[O_.Modus == "mit"].set_index(["Umfeld", "Location", "Bestaetigung", "Volumen", "Ziel", "Ende"]).PF_T
j = pd.concat([k26.rename("ohne_OF"), o26.rename("mit_OF")], axis=1).dropna()
print(f"  {len(j)} Paare: Median PF 2026 ohne Orderflow {j.ohne_OF.median():.2f} | mit Orderflow {j.mit_OF.median():.2f} | Orderflow besser in {(j.mit_OF > j.ohne_OF).mean():.0%}")
