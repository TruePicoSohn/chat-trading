# r575b: Wie gut muesste eine Strategie sein, damit ein MFFU Builder 50K (MLL 2.000 $ EOD-nachlaufend) jeden Monat 2.000 $ an den Trader auszahlt?
# 2.000 $ Trader-Anteil = 2.500 $ Brutto-Gewinn/Monat (80/20). Modell: taegliche Ergebnisse normalverteilt, 21 Handelstage/Monat, Mittel 2.500/21 $/Tag,
# Streuung aus der Jahres-Sharpe-Quote. Gemessen: Anteil der Wege, die innerhalb von 12 Monaten den nachlaufenden Verlust von 2.000 $ (EOD) reissen.
# Zum Vergleich die Sharpe-Quoten der echten Stroeme aus r575 (pro Trade -> pro Jahr).
import numpy as np, pandas as pd
rng = np.random.default_rng(575); m = 2500 / 21; zeilen = []
for S in (0.7, 1.2, 2, 3, 4, 6, 8, 10):
    sd = m * np.sqrt(252) / S; x = rng.normal(m, sd, (20000, 252)); eq = np.cumsum(x, axis=1)
    peak = np.maximum.accumulate(np.maximum(eq, 0), axis=1); mll = np.minimum(np.maximum(peak - 2000, -2000), 100)
    bruch = (eq < mll).any(axis=1); mon = eq[:, 20::21] - np.r_[0] if False else np.diff(np.c_[np.zeros(len(eq)), eq[:, 20::21]], axis=1)
    zeilen.append({"Sharpe/Jahr": S, "Bruch in 12 Mon. %": round(100 * bruch.mean(), 1), "Monate mit Verlust %": round(100 * (mon < 0).mean(), 1),
                   "Monate >= 2.500 $ brutto %": round(100 * (mon >= 2500).mean(), 1)})
print(pd.DataFrame(zeilen).to_string(index=False))
