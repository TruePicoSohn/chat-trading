# Runde 515b: Gleiche Sitzungsplan-Signale auf denselben NAS100-Tick-Daten, aber mit der ALTEN Minuten-OHLC-Ausfuehrung aus r252
# (Einstieg naechste Minuten-Eroeffnung + 1 Tick, Stop/Ziel aus Minuten-Hoch/Tief, Stop vor Ziel) -> trennt Ausfuehrungs- von Daten-Effekt.
import sys, os, time; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r515_sitzungsplan_nq_ticks.py").read().split("@numba.njit")[0]
exec(src)
r252 = open("nacht/r252.py").read()
exec("def ausf" + r252.split("def ausf")[1].split("NEU = {k:")[0])
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
GR = {"L": 2, "P": 2, "C": 1, "B": 1, "W": 1, "N": 3, "I": 1}; zeilen = []
for kb, v in sig.items():
    for s in v:
        x = ausf(*s)
        if x: zeilen.append(dict(baustein=kb, datum=x[0], minute=x[1], usd=x[3]))
M = pd.DataFrame(zeilen); M["jahr"] = M.datum.str[:4]; M["usd_plan"] = M.usd * M.baustein.map(GR)
S = pd.read_csv("nacht/r515_trades.csv"); S["usd_plan"] = S.usd * S.baustein.map(GR)
print("Baustein: Minuten-Ausfuehrung PF / $  vs  Sekunden-Ausfuehrung PF / $")
for kb in "LPCBWNI":
    a, b = M[M.baustein == kb].usd.to_numpy(), S[S.baustein == kb].usd.to_numpy()
    print(f"  {kb}: {len(a):4d} {pf(a):.2f} {a.sum():+8,.0f} | {len(b):4d} {pf(b):.2f} {b.sum():+8,.0f}")
print(f"PLAN Minuten: PF {pf(M.usd_plan.to_numpy()):.2f}, {M.usd_plan.sum():+,.0f} $ | Sekunden: PF {pf(S.usd_plan.to_numpy()):.2f}, {S.usd_plan.sum():+,.0f} $")
for j in sorted(M.jahr.unique()):
    a, b = M[M.jahr == j].usd_plan.to_numpy(), S[S.datum.str[:4] == j].usd_plan.to_numpy()
    print(f"  {j}: Minuten PF {pf(a):.2f} {a.sum():+8,.0f} | Sekunden PF {pf(b):.2f} {b.sum():+8,.0f}")
