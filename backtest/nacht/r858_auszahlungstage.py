# r858: Tage bis zur ersten FTMO-Auszahlung mit den AKTUELLEN Bots (FTMO-Kosten, offene Nacht-Verluste):
# Plan r836 (Nasdaq Kern/V3/Rueckkauf + Gold-Nacht + BTC + USDJPY aus den MT5-Tests) + ORB 0,25 % (r842) + BTC Longs bis 20:00 (r855, Differenz) + BTC-Trend 20 % Nennwert (r856).
# 47 Starts (monatlich 2021-01..2024-11), Phase 1 +10 %, Phase 2 +5 %, Auszahlung alle 14 Tage ab 2.000 $ ueber dem Puffer. Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r858_auszahlungstage.py
import numpy as np, pandas as pd
from r797_ftmo_flotte import flotte
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
T = pd.read_parquet("r836_tage.parquet"); dt = T.index
orb = pd.read_parquet("r842c_gewinner_R.parquet")["L5_th0.1_st0.1_tg10.0"].reindex(dt).fillna(0) * 250
b = pd.read_parquet("r855_R.parquet"); l20 = (b["T1|L20"].fillna(b["T1|Basis"]) - b["T1|Basis"]).fillna(0).reindex(dt).fillna(0) * 625
tr = pd.read_parquet("r856_serien.parquet")["T1"].dropna(); trend = pd.Series(0.0, index=dt)
for d, v in tr.items():
    i = dt.searchsorted(d); trend.iloc[min(i, len(dt) - 1)] += v * 20000          # Abschluss am Ausstiegstag (shortcut: offene Trend-Verluste nicht in der Tagesgrenze)
PL = {"Alter Plan (4 Bots)": T.y, "Neu: + ORB": T.y + orb, "Neu: + ORB + BTC-Verbesserungen (alle Bots, die du nutzen sollst)": T.y + orb + l20 + trend}
STARTS = [int(dt.searchsorted(s)) for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS")]
q("r858 - Tage bis zur Auszahlung FTMO Swing 100K (47 Starts 2021-2024, Kalendertage ab Kauf)")
for nm, y in PL.items():
    q(f"\n{nm}: Gewinn im Schnitt {y.groupby(y.index.to_period('M')).sum().mean():+,.0f} $/Monat")
    for pu in (2500, 5000, 10000):
        p1, p2, a1, vl = [], [], [], []
        for i0 in STARTS:
            ev = []; r = flotte(y.values, dt, i0, min(int(dt.searchsorted(dt[i0] + pd.DateOffset(months=24))), len(dt)), 2000, 1, log=ev, puffer=pu, carry=T.carry.values)
            t_ = lambda w: next(((d - dt[i0]).days for d, _, ww, _ in ev if ww.startswith(w)), np.nan)
            p1.append(t_("Phase 1")); p2.append(t_("Phase 2")); a1.append(t_("Auszahlung")); vl.append(r["verl"])
        p1, p2, a1 = map(np.array, (p1, p2, a1))
        q(f"  Puffer {pu:6,d} $: Phase 1 nach {np.nanmedian(p1):3.0f} T | Phase 2 nach {np.nanmedian(p2):3.0f} T | ERSTE AUSZAHLUNG nach {np.nanmedian(a1):3.0f} T (schnellste {np.nanmin(a1):.0f}, "
          f"langsamste {np.nanmax(a1):.0f}, 75 % der Starts bis {np.nanpercentile(a1, 75):.0f}) | Konto verloren {np.mean(vl):.2f}x")
open("r858_log.txt", "w").write("\n".join(LOG) + "\n")
