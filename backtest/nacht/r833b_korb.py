# r833b (beschreibend): Tokio-Fix-Korb (USDJPY + bestandene Kreuze) vs. USDJPY allein - Korrelation, Risiko je Trade in % des Kurses.
import numpy as np, pandas as pd
src = open("r833_fixing.py").read(); exec(src[:src.index('q("r833 - Fixing')]); LOG.clear()
KOST = {"USDJPY": 1.0, "EURJPY": 1.5, "CHFJPY": 2.5, "CADJPY": 2.0}; R = {}
for sym, k in KOST.items():
    s = lade(sym); r = {}
    for d in monatsletzte(s.index):
        e, x = kurs(s, d + pd.Timedelta(minutes=55)), kurs(s, d + pd.Timedelta(hours=2, minutes=55))
        if np.isfinite(e) and np.isfinite(x): r[d] = (e - x - k * 0.01) / e * 100          # Netto in % des Kurses (short)
    R[sym] = pd.Series(r)
D = pd.DataFrame(R).dropna(); P = D.index.year >= 2020
q(f"r833b - {len(D)} Monatsletzte 2013-2026, Netto in % je Trade")
q("  Korrelation:\n  " + D.corr().round(2).to_string().replace("\n", "\n  "))
sh = lambda x: x.mean() / x.std()
for nm, x in (("USDJPY allein", D.USDJPY), ("Korb 4 gleich", D.mean(1)), ("Korb 3 Kreuze", D[["EURJPY", "CHFJPY", "CADJPY"]].mean(1))):
    q(f"  {nm:15s} Mittel {x.mean():+.3f} % | Std {x.std():.3f} | Mittel/Std {sh(x):.2f} (2013-19 {sh(x[~P]):.2f}, 2020-26 {sh(x[P]):.2f}) | schlechtester {x.min():+.3f} % | Treffer {(x > 0).mean():.0%}")
open("r833b_log.txt", "w").write("\n".join(LOG) + "\n")
