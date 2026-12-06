# r834 (Groessen-Pruefung, keine Regelsuche): Tokio-Fix-Kreuze EURJPY/CHFJPY/CADJPY zusaetzlich zum FTMO-100K-Plan (r830). Risiko R % bis Not-Stop 0,70 %.
# P/L $ = 100.000 x R/100 x (Netto-% je Trade / 0,70). Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r834_yen_korb.py
import glob, numpy as np, pandas as pd
src = open("r830_plan_pruefung.py").read(); exec(src[:src.index("for nm, y, cr in")]); LOG.clear()
f = open("r833_fixing.py").read(); exec(f[f.index("def lade"):f.index("pw = lambda")])   # lade/kurs/monatsletzte aus r833 (ueberschreibt r788-lade)
b = open("r833b_korb.py").read(); exec(b[b.index("KOST ="):b.index("D = pd.DataFrame")])          # R[sym] = Netto-% je Monatsletztem (UTC-Datum = FTMO-Tag)
uj = tbr["USDJPY"]; tage = uj[uj != 0].index
q(f"r834 - Abgleich: USDJPY-Plan-Tage {len(tage)}, davon in r833b {len(tage.intersection(R['USDJPY'].index))}")
X = {s: (R[s].reindex(alle_idx).fillna(0) * 1000 / 0.70) for s in ("EURJPY", "CHFJPY", "CADJPY")}   # $ je 1 % Risiko
kreuze = lambda r: sum(X.values()) * r
basis = nas + rest; cr = crN + cGold
for nm, y in (("Plan r830 (USDJPY 3 %)", basis), ("+ Kreuze je 0,5 %", basis + kreuze(0.5)), ("+ Kreuze je 0,75 %", basis + kreuze(0.75)),
              ("+ Kreuze je 1,0 %", basis + kreuze(1.0)), ("Yen-Korb 4 x 0,75 % (USDJPY 0,75)", basis - uj * 0.75 + kreuze(0.75))):
    druck(zeile(nm, y, cr))
for r in (0.5, 0.75, 1.0):
    yen = uj + kreuze(r); yen = yen[yen != 0]
    q(f"  Yen-Tag USDJPY 3 % + Kreuze je {r} %: schlimmster {yen.min():+,.0f} $ | Mittel {yen.mean():+,.0f} $ | Tage < -3.000 $: {(yen < -3000).sum()}")
open("r834_log.txt", "w").write("\n".join(LOG) + "\n")
