# r746: Hoechste Monatsauszahlung + was passiert, wenn man alles groesser handelt (Regel A wie r745: alles ueber Startkapital auszahlen).
# Basis = Paket mit Krypto x2 (Nasdaq 1 %, Gold 1+1 %, BTC 1 %, ETH 40 %). Faktor f = alle Groessen x f.
import pandas as pd, numpy as np
S = pd.read_csv("nacht/r742_tage.csv", index_col=0, parse_dates=True).fillna(0.0)
basis = S["Nasdaq V2"] + S["Gold"] + 2 * (S["BTC Vormittag"] + S["ETH Kapitulation"])
def sim(x, K=10000.0):
    E = K; aus = {}; tief = K
    for m, xs in x.groupby(x.index.to_period("M")):
        for v in xs.values: E *= 1 + v / 100.0; tief = min(tief, E)
        p = max(0.0, E - K); aus[m] = p; E -= p
    return pd.Series(aus), tief
a, _ = sim(basis)
print("Beste Monate (je 10.000 $, Groesse wie in den Dateien):")
for m, v in a.sort_values(ascending=False).head(5).items(): print(f"  {m}: {v:,.0f} $")
print(f"  bester Monat ohne 2025-26: {a[a.index.year <= 2024].max():,.0f} $ ({a[a.index.year <= 2024].idxmax()})\n")
print("Alles groesser handeln (je 10.000 $):")
print(" Faktor | Nasdaq/Gold-Risiko | Schnitt/Monat | bester Monat | Konto am tiefsten | schlechtester Monat")
for f in [1.0, 1.5, 2.0, 3.0]:
    x = f * basis; a, tief = sim(x)
    mon = (1 + x / 100).groupby(x.index.to_period("M")).prod() - 1
    print(f"  x{f:<4} | {1*f:.1f} % / {1*f:.1f}+{1*f:.1f} %     | {a.mean():>9,.0f} $  | {a.max():>9,.0f} $  | {tief:>9,.0f} $ ({100*(tief/10000-1):+.0f} %) | {100*mon.min():+.0f} %")
