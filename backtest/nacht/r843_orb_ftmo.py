# r843: 5-Min-ORB (r842 Gewinner: Koerper > 0,1 ATR, Stop 0,1 ATR, Ziel 10R) zusaetzlich zum FTMO-100K-Plan (4 Bots, FTMO-Kosten, r836) - Risiko je Trade 0,25-1,0 %.
# Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r843_orb_ftmo.py
import numpy as np, pandas as pd
from r797_ftmo_flotte import flotte
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
T = pd.read_parquet("r836_tage.parquet"); O = pd.read_parquet("r842c_gewinner_R.parquet")["L5_th0.1_st0.1_tg10.0"].fillna(0.0)
orbR = O.reindex(T.index).fillna(0.0); q(f"r843 - ORB-Tage im Plan-Zeitraum: {(orbR != 0).sum()} Trades, Summe {orbR.sum():+.0f} R, PF {orbR[orbR > 0].sum() / -orbR[orbR < 0].sum():.2f}")
dt = T.index; STARTS = [int(dt.searchsorted(s)) for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS")]
def auswertung(nm, y, cr):
    nn, vv = [], []
    for i0 in STARTS:
        i1 = min(int(dt.searchsorted(dt[i0] + pd.DateOffset(months=24))), len(dt)); r = flotte(y.values, dt, i0, i1, 2000, 1, puffer=5000, carry=cr.values)
        nn.append(r["netto"] + r["offen"]); vv.append(r["verl"])
    ev = []; r1 = flotte(y.values, dt, 0, len(dt), 2000, 1, log=ev, puffer=10000, carry=cr.values); az = [b for _, _, w, b in ev if w.startswith("Auszahlung")]
    cs = y.cumsum(); M = y.groupby(y.index.to_period("M")).sum()
    q(f"  {nm:30s} {M.mean():+6,.0f} $/Mon | Rueckg. {(cs.cummax() - cs).max():6,.0f} | schl. Tag inkl. offen {(y + cr).min():+6,.0f} | 24 M Median {np.median(nn):+7,.0f} | schl. Start {min(nn):+7,.0f} | verloren {np.mean(vv):.2f}x"
      f" || 1 Konto ab 2021, Puffer 10K: {len(az)} Auszahlungen, {r1['aus']:,.0f} $, verloren {r1['verl']}")
q("  (Plan = Nasdaq-EA + Gold + BTC + USDJPY mit FTMO-Kosten; 47 Starts je 24 M mit Puffer 5.000; rechts: ein Konto ab Jan 2021 mit Puffer 10.000)")
auswertung("Plan ohne ORB", T.y, T.carry)
for r in (0.25, 0.5, 0.75, 1.0):
    auswertung(f"Plan + ORB {r:.2f} % je Trade", T.y + orbR * r * 1000, T.carry)
auswertung("nur ORB 0,5 %", orbR * 500, T.carry * 0)
open("r843_log.txt", "w").write("\n".join(LOG) + "\n")
