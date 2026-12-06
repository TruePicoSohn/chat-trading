# r847 (Pruefung der bekannten r762-Variante, keine neue Suche): USDJPY short 00:55 -> 02:55 UTC an Gotobi-Tagen (5./10./15./20./25./30., Wochenende -> Freitag davor),
# OHNE Monatsletzte (die handelt der USDJPY-EA schon). r762: Gotobi inkl. Monatsletzter PF 1,61 (2013-19) / 1,68 (2020-26).
# Dann FTMO-100K-Plan (r836 FTMO-Kosten + ORB 0,25 %) + Gotobi mit Risiko r % bis Not-Stop 0,70 %. Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r847_gotobi_plan.py
import glob, numpy as np, pandas as pd
from r797_ftmo_flotte import flotte
f = open("r833_fixing.py").read(); exec(f[f.index("LOG = []"):f.index("pw = lambda")])          # LOG, q, lade, kurs, monatsletzte
s = lade("USDJPY"); tage = pd.Series(s.index.normalize().unique()); tage = tage[tage.dt.weekday < 5]
ml = set(monatsletzte(s.index)); gz = {5, 10, 15, 20, 25, 30}; G = []
for d in tage:
    gt = d.day in gz or (d.weekday() == 4 and ((d + pd.Timedelta(days=1)).day in gz or (d + pd.Timedelta(days=2)).day in gz))
    if gt and d not in ml:
        e, x = kurs(s, d + pd.Timedelta(minutes=55)), kurs(s, d + pd.Timedelta(hours=2, minutes=55))
        if np.isfinite(e) and np.isfinite(x): G.append((d, (e - x - 0.01) / e * 100))
G = pd.Series(dict(G)); pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); j = G.index.year
q(f"r847 - USDJPY Gotobi OHNE Monatsletzte, short 00:55-02:55 UTC, netto 1 Pip: {len(G)} Trades ({len(G) / 14:.0f}/Jahr) | PF 2013-19 {pf(G[j <= 2019]):.2f} | 2020-26 {pf(G[j >= 2020]):.2f} | "
  f"Jahre plus {(G.groupby(j).sum() > 0).sum()}/{j.nunique()} | schlechtester {G.min():+.3f} %")
T = pd.read_parquet("r836_tage.parquet"); O = pd.read_parquet("r842c_gewinner_R.parquet")["L5_th0.1_st0.1_tg10.0"].fillna(0.0)
dt = T.index; basis = T.y + O.reindex(dt).fillna(0) * 250; g = G.reindex(dt).fillna(0.0)
STARTS = [int(dt.searchsorted(x)) for x in pd.date_range("2021-01-01", "2024-11-01", freq="MS")]
def zeile(nm, y):
    nn, vv = [], []
    for i0 in STARTS:
        i1 = min(int(dt.searchsorted(dt[i0] + pd.DateOffset(months=24))), len(dt)); r = flotte(y.values, dt, i0, i1, 2000, 1, puffer=5000, carry=T.carry.values)
        nn.append(r["netto"] + r["offen"]); vv.append(r["verl"])
    ev = []; r1 = flotte(y.values, dt, 0, len(dt), 2000, 1, log=ev, puffer=10000, carry=T.carry.values)
    q(f"  {nm:34s} {y.groupby(y.index.to_period('M')).sum().mean():+6,.0f} $/Mon | schl. Tag {(y + T.carry).min():+6,.0f} | 24 M Median {np.median(nn):+7,.0f} | schl. Start {min(nn):+7,.0f} | verloren {np.mean(vv):.2f}x"
      f" || 1 Konto ab 2021 (10K Puffer): {r1['aus']:,.0f} $, verloren {r1['verl']}")
zeile("Plan + ORB 0,25 %", basis)
for r in (0.5, 1.0, 1.5, 2.0):
    zeile(f"Plan + ORB 0,25 % + Gotobi {r} %", basis + g * 100000 * r / 100 / 0.70)
open("r847_log.txt", "w").write("\n".join(LOG) + "\n")
