# Runde 153b: Mix A4 B3 M4 C4 P4 Q2 (gewaehlt auf 2021-23) - Monatsergebnis (Konto ohne Prop-Regeln) und Lucid-Auszahlungen je Monat.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
D = pd.read_pickle("nacht/r153_tage.pkl"); K = dict(A=4, B=3, M=4, C=4, P=4, Q=2)
x = sum(D[k] * v for k, v in K.items()); Mo = x.groupby(x.index.str[:7]).sum()
ph = "eval"; bal = hoch = best = 0.0; gt = 0; ev = 1; aus = {}; ereig = {}
for tag, v in x.items():
    if v == 0: continue
    bal += v; best = max(best, v); hoch = max(hoch, bal)
    if bal <= min(hoch - 2000, 0): ereig[tag[:7]] = ereig.get(tag[:7], "") + " GEPLATZT"; ph = "eval"; bal = hoch = best = 0.0; gt = 0; ev += 1; continue
    if ph == "eval":
        if bal >= 3000 and best <= 0.5 * bal: ereig[tag[:7]] = ereig.get(tag[:7], "") + " bestanden"; ph = "funded"; bal = hoch = 0.0; gt = 0
    else:
        gt += v >= 150
        if gt >= 5 and bal >= 1000: b_ = min(0.5 * bal, 2000); aus[tag[:7]] = aus.get(tag[:7], 0) + 0.9 * b_; bal -= b_; hoch = max(bal, 0); gt = 0
T = pd.DataFrame({"Konto_ohne_Regeln": Mo, "Lucid_Auszahlung": pd.Series(aus).reindex(Mo.index).fillna(0), "Ereignis": pd.Series(ereig).reindex(Mo.index).fillna("")})
print(T.round(0).to_string())
for a, b in (("2021", "2024"), ("2024", "2026"), ("2026", "2027")):
    s = T[(T.index >= a) & (T.index < b)]
    print(f"{a}-{int(b) - 1}: Konto Monate im Plus {(s.Konto_ohne_Regeln > 0).mean():.0%}, Ø {s.Konto_ohne_Regeln.mean():+,.0f} $/Monat | Lucid: Monate mit Auszahlung {(s.Lucid_Auszahlung > 0).mean():.0%}, Ø {s.Lucid_Auszahlung.mean():,.0f} $/Monat")
eq = x.cumsum(); print(f"Konto ohne Regeln: max. Rueckgang {(eq - eq.cummax()).min():,.0f} $ | groesster Tagesverlust {x.min():,.0f} $")
