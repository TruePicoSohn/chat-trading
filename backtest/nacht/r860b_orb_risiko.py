# r860b (Groessen-Pruefung wie r843): ORB th 0,05 mit 0,25 / 0,30 / 0,35 % je Trade im FTMO-Plan. Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r860b_orb_risiko.py
import numpy as np, pandas as pd
from r797_ftmo_flotte import flotte
T = pd.read_parquet("r836_tage.parquet"); dt = T.index; R = pd.read_parquet("r860_R.parquet")[0.05].fillna(0).reindex(dt).fillna(0)
STARTS = [int(dt.searchsorted(s)) for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS")]; LOG = []
for r in (0.25, 0.30, 0.35):
    y = T.y + R * r * 1000; nn, vv = [], []
    for i0 in STARTS:
        x = flotte(y.values, dt, i0, min(int(dt.searchsorted(dt[i0] + pd.DateOffset(months=24))), len(dt)), 2000, 1, puffer=5000, carry=T.carry.values); nn.append(x["netto"] + x["offen"]); vv.append(x["verl"])
    LOG.append(f"ORB th 0,05 mit {r:.2f} %: {y.groupby(y.index.to_period('M')).sum().mean():+,.0f} $/Mon | 24 M Median {np.median(nn):+,.0f} | schl. Start {min(nn):+,.0f} | verloren {np.mean(vv):.2f}x")
print("\n".join(LOG)); open("r860b_log.txt", "w").write("\n".join(LOG) + "\n")
