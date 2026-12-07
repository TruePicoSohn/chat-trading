# r963 (Diagnose, FTMO-Spread zur Eroeffnung): ORB auf NAS100-CFD mit festen Pfad-Effizienz-Gewichten 1,25/0,5 bei Kosten 0,01/0,02/0,03/0,05 % je Runde (bei 20.000 Pkt = 2/4/6/10 Pkt).
# Aufruf: cd backtest/nacht && python3 r963_kosten_orb.py
import numpy as np, pandas as pd
s39 = open("r939_jahre.py").read(); exec(s39[:s39.index("for nm, D in")])
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
D = C_.copy(); w = np.where(D.ER, 1.25, 0.5)
# r895-R enthaelt 0,01 % Kosten: R = (d*(x-e) - 0,0001*e)/(0,1*ATR) -> Kosten in R = 0,0001*e/(0,1*ATR); Naeherung ueber mittleres e/ATR je Trade nicht gespeichert -> aus den Daten neu:
s95 = open("r895_cfd.py").read(); s95 = s95[:s95.index("out = []")].replace('Z[nm].append(dict(tag=tag, d=d, R=(d * (x - e) - KOST * e) / R, b=best == d))', 'Z[nm].append(dict(tag=tag, d=d, R=(d * (x - e) - KOST * e) / R, b=best == d, k=e / R))')
exec(s95); Q = pd.DataFrame(Z["ORB"]).set_index("tag").sort_index().reindex(D.index)
for ko in (0.0001, 0.0002, 0.0003, 0.0005):
    r = Q.R - (ko - 0.0001) * Q.k; g = r * w; j = r.index.year
    q(f"  Kosten {ko * 100:.2f} %: ORB ohne Filter PF {pf(r):.2f} Mittel {r.mean():+.3f} R | mit Gewichten PF {pf(g):.2f} Mittel {g.mean():+.3f} R | Pruefen ab 2020 PF {pf(g[j >= 2020]):.2f} | Kosten je Trade {(ko * Q.k).mean():.3f} R")
open("r963_log.txt", "w").write("\n".join(LOG) + "\n")
