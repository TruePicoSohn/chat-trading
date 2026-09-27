# Runde 285b: wie r285, aber realistisch: platzt das Funded-Konto vor der ersten Auszahlung -> sofort neue Eval, bis das erste Geld kommt. Kosten bis dahin.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r285.py").read().split("R = [pfad")[0])
def bis_geld(s):
    n = s; geb = 0.0; konten = 0
    while n < N:
        r = pfad(n)
        if r is None: return None
        geb += r["geb"]; konten += 1
        if r["aus"]: return dict(start=s, ende=r["aus"][0][0], geb=geb, konten=konten, betrag=r["aus"][0][1])
        if r["platzt"] is None: return None
        n = r["platzt"] + 1
    return None
Z = [z for z in (bis_geld(s) for s in range(N - 20)) if z]
Y = pd.DataFrame(Z); Y["Wo"] = [(D[e] - D[s]).days / 7 for s, e in zip(Y.start, Y.ende)]; Y["jahr"] = [TAGE[s][:4] for s in Y.start]
Y = Y[[TAGE[s] <= "2025-12-31" for s in Y.start]]
q = lambda s: f"Median {s.median():.1f} | 25 % schneller als {s.quantile(.25):.1f} | 25 % langsamer als {s.quantile(.75):.1f} | schlechteste 10 % > {s.quantile(.9):.1f}"
print(f"{len(Y)} Starts bis 12/2025, alle erreichen irgendwann Geld: Wochen bis erstes Geld -> {q(Y.Wo)}")
print(f"Innerhalb 4 Wochen {(Y.Wo <= 4).mean():.0%} | 8 Wochen {(Y.Wo <= 8.7).mean():.0%} | 13 Wochen (3 Mon.) {(Y.Wo <= 13).mean():.0%} | 26 Wochen (6 Mon.) {(Y.Wo <= 26).mean():.0%}")
print(f"Gebuehren bis dahin: Median {Y.geb.median():.0f} $ | 90 % <= {Y.geb.quantile(.9):.0f} $ | Konten gebraucht: {Y.konten.value_counts(normalize=True).sort_index().round(2).to_dict()}")
print("Nach Startjahr (Median Wochen):", Y.groupby("jahr").Wo.median().round(1).to_dict())
