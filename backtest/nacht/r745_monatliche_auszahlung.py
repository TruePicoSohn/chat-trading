# r745: Monatliche Auszahlung mit allen 4 Bots (Nasdaq V2 1 %, Gold 1+1 %, BTC x2 = 1 % Risiko, ETH x2 = 40 % Positionswert), 2021-01..2026-10.
# Grundlage: Tagesergebnisse r742 (% vom Konto, mit Kosten). Groesse taeglich vom aktuellen Konto (wie die EAs).
# Regel A: am Monatsende alles ueber dem Startkapital auszahlen; liegt das Konto darunter, erst aufholen (keine Auszahlung).
# Regel B: am Monatsende die Haelfte des Gewinns ueber dem bisherigen Konto-Hoch auszahlen, Rest bleibt drin (Konto waechst).
import pandas as pd, numpy as np
S = pd.read_csv("nacht/r742_tage.csv", index_col=0, parse_dates=True).fillna(0.0)
def paket(kx): return S["Nasdaq V2"] + S["Gold"] + kx * (S["BTC Vormittag"] + S["ETH Kapitulation"])
def regel_a(x, K=10000.0):
    E = K; aus = {}
    for m, xs in x.groupby(x.index.to_period("M")):
        for v in xs.values: E *= 1 + v / 100.0
        p = max(0.0, E - K); aus[m] = p; E -= p
    return pd.Series(aus)
def regel_b(x, K=10000.0, anteil=0.5):
    E = K; hoch = K; aus = {}; konto = {}
    for m, xs in x.groupby(x.index.to_period("M")):
        for v in xs.values: E *= 1 + v / 100.0
        p = anteil * max(0.0, E - hoch); E -= p; hoch = max(hoch, E); aus[m] = p; konto[m] = E
    return pd.Series(aus), pd.Series(konto)
def laengste_null(a):
    best = cur = 0
    for v in a.values: cur = cur + 1 if v <= 0 else 0; best = max(best, cur)
    return best
for nm, kx in [("alle 4, Krypto x2 (aktuelle Dateien)", 2), ("alle 4, Krypto x1", 1)]:
    a = regel_a(paket(kx))
    print(f"=== {nm} | Regel A (alles ueber Startkapital auszahlen), je 10.000 $ Startkapital ===")
    print(f"Schnitt je Monat {a.mean():,.0f} $ | Median {a.median():,.0f} $ | Monate mit Auszahlung {100*(a>0).mean():.0f} % | "
          f"laengste Pause ohne Auszahlung {laengste_null(a)} Monate | schwaechstes Jahr Summe {a.groupby(a.index.year).sum().min():,.0f} $")
    print("Schnitt je Monat nach Jahr: " + " | ".join(f"{j}: {v:,.0f} $" for j, v in a.groupby(a.index.year).mean().items()))
    print(f"nur 2023-2026: Schnitt je Monat {a[a.index.year >= 2023].mean():,.0f} $ | ohne 2025-26: {a[a.index.year <= 2024].mean():,.0f} $")
    q = a.quantile([0.1, 0.25, 0.5, 0.75, 0.9]); print("Monatsauszahlung Verteilung (10/25/50/75/90 %): " + " / ".join(f"{v:,.0f}" for v in q.values) + " $\n")
a = regel_a(paket(2))
print("Startkapital -> Schnitt je Monat (Regel A, Krypto x2; ab ~5.000 $, darunter Mindest-Lots zu grob):")
for K in [5000, 10000, 25000, 50000, 100000]:
    s = a * K / 10000; print(f"  {K:>7,} $ -> {s.mean():>7,.0f} $ je Monat (Median {s.median():,.0f} $, ohne 2025-26: {s[s.index.year <= 2024].mean():,.0f} $)")
b, k = regel_b(paket(2))
print("\nRegel B (Haelfte vom neuen Gewinn auszahlen, Rest bleibt drin), Start 10.000 $, Krypto x2:")
for j in sorted(set(b.index.year)):
    print(f"  {j}: Schnitt je Monat {b[b.index.year == j].mean():>8,.0f} $ | Konto Jahresende {k[k.index.year == j].iloc[-1]:>10,.0f} $")
print(f"  gesamt ausgezahlt {b.sum():,.0f} $, Konto am Ende {k.iloc[-1]:,.0f} $")
