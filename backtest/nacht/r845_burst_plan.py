# r845 (Pruefung, keine Auswahl): bestandene r842-Variante B "Momentum-Burst k2,5 h30" zusaetzlich zu Plan + ORB 0,25 %? Einheit wie ORB: R = Punkte / (0,1 x ATR14).
# Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r845_burst_plan.py
import numpy as np, pandas as pd
from r797_ftmo_flotte import flotte
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
T = pd.read_parquet("r836_tage.parquet"); G = pd.read_parquet("r842c_gewinner_R.parquet"); B = pd.read_parquet("r842_tage.parquet")["B k2.5 h30"]
bR = (B / (0.1 * G.atr.reindex(B.index))).dropna(); oR = G["L5_th0.1_st0.1_tg10.0"].fillna(0.0)
q(f"r845 - Burst k2,5 h30 in R (0,1 ATR): Tage mit Trades {len(bR)}, schlimmster Tag {bR.min():+.1f} R, 1 %-Quantil {bR.quantile(0.01):+.1f} R, Summe {bR.sum():+.0f} R")
q(f"  Korrelation Burst mit ORB {bR.reindex(oR.index).fillna(0).corr(oR):.2f} | mit Plan (4 Bots) {bR.reindex(T.index).fillna(0).corr(T.y):.2f}")
dt = T.index; STARTS = [int(dt.searchsorted(s)) for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS")]
def zeile(nm, y):
    nn, vv = [], []
    for i0 in STARTS:
        i1 = min(int(dt.searchsorted(dt[i0] + pd.DateOffset(months=24))), len(dt)); r = flotte(y.values, dt, i0, i1, 2000, 1, puffer=5000, carry=T.carry.values)
        nn.append(r["netto"] + r["offen"]); vv.append(r["verl"])
    q(f"  {nm:34s} {y.groupby(y.index.to_period('M')).sum().mean():+6,.0f} $/Mon | schl. Tag {(y + T.carry).min():+6,.0f} | 24 M Median {np.median(nn):+7,.0f} | schl. Start {min(nn):+7,.0f} | verloren {np.mean(vv):.2f}x")
basis = T.y + oR.reindex(dt).fillna(0) * 250
zeile("Plan + ORB 0,25 %", basis)
for r in (0.1, 0.25):
    zeile(f"Plan + ORB 0,25 % + Burst {r} %", basis + bR.reindex(dt).fillna(0) * r * 1000)
open("r845_log.txt", "w").write("\n".join(LOG) + "\n")
