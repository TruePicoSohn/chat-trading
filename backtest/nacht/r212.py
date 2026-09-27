# Runde 212: LERNEN NUR AUF ECHTEN TICKS 2026 (r184, ganze Bibliothek), TESTEN auf 2021-2025 (r207, 1m-Kerzen, ungesehen).
# Auswahl auf Ticks: PF >= Schwelle in BEIDEN Tick-Haelften (Jan-Mai, Jun-Sep), mind. 25/20 Trades. Dann gleiche Kombination 2021-23 und 2024-25.
# Kontrolle: dieselbe Auswahl mit Muenzwurf-Richtung.
import numpy as np, pandas as pd
A = pd.read_pickle("nacht/r184_R.pkl"); B = pd.read_pickle("nacht/r207_R.pkl")
A["sitzung"] = A.sitzung.replace({"RTH (09:30-15:45)": "RTH", "rund um die Uhr": "ganzer Tag"})
key = ["einstieg", "filter", "sitzung", "exit", "richtung"]
M = A.merge(B[key + ["nA", "pfA", "usdA", "nB", "pfB", "usdB"]], on=key, how="inner", suffixes=("", "_5J"))
M = M.rename(columns={"pf_A": "tickJanMai", "pf_B": "tickJunSep", "pfA": "PF_21_23", "pfB": "PF_24_25", "nA": "N_21_23", "nB": "N_24_25"})
print(f"Kombinationen mit Tick- und Kerzen-Ergebnis: {len(M):,}")
pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 40); pd.set_option("display.max_rows", 200)
for schw in (1.2, 1.5, 2.0):
    print(f"\n== Auswahl auf Ticks: PF >= {schw} in beiden Tick-Haelften 2026")
    for rn in ("mit", "gegen", "zufall"):
        X = M[(M.richtung == rn) & (M.tickJanMai >= schw) & (M.tickJunSep >= schw)]
        if not len(X): print(f"  {rn}: keine"); continue
        h1 = (X.PF_21_23 > 1).mean(); h2 = (X.PF_24_25 > 1).mean(); beide = ((X.PF_21_23 > 1) & (X.PF_24_25 > 1)).mean(); stark = ((X.PF_21_23 >= 1.2) & (X.PF_24_25 >= 1.2)).mean()
        print(f"  {rn:7s}: {len(X):6,} ausgewaehlt | spaeter PF>1 2021-23: {h1:.0%} | 2024-25: {h2:.0%} | beide: {beide:.0%} | beide >=1,2: {stark:.1%} | "
              f"Median-PF 2021-23 {X.PF_21_23.median():.2f} / 2024-25 {X.PF_24_25.median():.2f}")
X = M[(M.richtung != "zufall") & (M.tickJanMai >= 1.3) & (M.tickJunSep >= 1.3) & (M.PF_21_23 >= 1.2) & (M.PF_24_25 >= 1.2)].copy()
X["min_alle"] = X[["tickJanMai", "tickJunSep", "PF_21_23", "PF_24_25"]].min(axis=1)
X["familie"] = X.einstieg.str.replace(r" \d+m$| \(1m\)| 1m$", "", regex=True)
print(f"\n== Bestehen ALLES (Ticks 2026 beide Haelften >= 1,3 UND 2021-23 >= 1,2 UND 2024-25 >= 1,2): {len(X)} Kombinationen, Familien:")
print(X.familie.value_counts().head(25).to_string())
Z = M[(M.richtung == "zufall") & (M.tickJanMai >= 1.3) & (M.tickJunSep >= 1.3) & (M.PF_21_23 >= 1.2) & (M.PF_24_25 >= 1.2)]
print(f"   Muenzwurf mit derselben Huerde: {len(Z)} Kombinationen")
k = ["einstieg", "filter", "sitzung", "exit", "richtung", "n_A", "tickJanMai", "n_B", "tickJunSep", "N_21_23", "PF_21_23", "N_24_25", "PF_24_25"]
print("\n== Top 40 nach schwaechstem der vier Zeitraeume:"); print(X.sort_values("min_alle", ascending=False).head(40)[k].round(2).to_string(index=False))
X.to_csv("nacht/r212_bestehen.csv", index=False)
