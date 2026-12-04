# r808b (beschreibend): EIN FTMO 200K Swing, Plan "Alle Bots + 9 Regeln" - wie viel Gewinn bei Auszahlung im Konto stehen lassen (Puffer gegen die 10-%-Grenze)?
# Werte in 100K-Einheiten gerechnet, Ausgabe x2 (alle FTMO-Regeln in Prozent). Netto 24 M inkl. noch nicht ausgezahltem Anteil (80 %).
import numpy as np, pandas as pd
src = open("r808_ftmo200k_swing.py").read(); exec(src[:src.index('    q("r808 -')].replace('if __name__ == "__main__":', "if True:"))
x = (plan + r9a).values; dt = (plan + r9a).index
for puf in (0, 2500, 5000, 10000):
    n12, n24, verl, a1 = [], [], [], []
    for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS"):
        i0 = int(dt.searchsorted(s)); ev = []
        r = flotte(x, dt, i0, int(dt.searchsorted(s + pd.DateOffset(months=24))), 2000, 1, log=ev, puffer=puf)
        n24.append(2 * (r["netto"] + r["offen"])); verl.append(r["verl"])
        r12 = flotte(x, dt, i0, int(dt.searchsorted(s + pd.DateOffset(months=12))), 2000, 1, puffer=puf); n12.append(2 * (r12["netto"] + r12["offen"]))
        a = [d for d, nr, w, b in ev if w.startswith("Auszahlung")]; a1.append((a[0] - dt[i0]).days / 30.44 if a else np.nan)
    q(f"Puffer {2 * puf:>6,} $: 12 M netto Median {np.median(n12):+,.0f} (schlechtester {min(n12):+,.0f}) | 24 M {np.median(n24):+,.0f} (schlechtester {min(n24):+,.0f})"
      f" | Konto verloren in 24 M {np.mean(verl):.2f}x | Starts ohne Verlust {np.mean(np.array(verl) == 0):.0%} | 1. Auszahlung {np.nanmedian(a1):.1f} Mon.")
open("r808b_log.txt", "w").write("\n".join(LOG) + "\n")
