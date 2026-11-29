#!/usr/bin/env python3
# r765 (Was-waere-wenn, keine Strategie-Auswahl): mehr Risiko bei Gold und USDJPY auf FTMO 100K 2-Step, streng wie r763.
# Nasdaq 1.250 / BTC 625 fest; Gold R_G {1250 (Plan), 1875, 2500}; USDJPY R_U {0, 1000, 2000, 3000} $ bis Not-Stop 0,70 %, Monatsletzter bzw. Gotobi.
import sys, io, contextlib, glob, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
M = {"__name__": "modul"}; s = open("nacht/r763_risiko_je_bot.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("RI_ = (")], M)
KAL, dat, nas1, gold1, btc1, ftmo_p, stL, stP, tn, kal_p, iP = (M[k] for k in ("KAL", "dat", "nas1", "gold1", "btc1", "ftmo_p", "stL", "stP", "tn", "kal_p", "iP"))
U = pd.concat([pd.read_parquet(f, columns=["t", "o"]) for f in sorted(glob.glob("/home/user/btc/histdata/USDJPY_1m/*.parquet"))]).sort_values("t")
t, o = U.t.values.astype(np.int64), U.o.values
def px(ts):
    i = np.searchsorted(t, ts); i2 = np.minimum(i, len(t) - 1); return np.where((i < len(t)) & (t[i2] - ts < 300), o[i2], np.nan)
def ml(d): return (d + pd.Timedelta(days=3 if d.weekday() == 4 else 1)).month != d.month
def gz(x): return x in (5, 10, 15, 20, 25, 30)
def gb(d): return gz(d.day) or (d.weekday() == 4 and (gz((d + pd.Timedelta(days=1)).day) or gz((d + pd.Timedelta(days=2)).day))) or ml(d)
fz = ((dat + pd.Timedelta(minutes=55)).tz_localize("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1); fz = fz.values.astype(np.int64)
pa, pb = px(fz), px(fz + 7200)
rU = np.maximum((pa - pb) / pa, -0.007) - 0.01 / pa          # short 2 h, Not-Stop 0,70 % gekappt, 1 Pip Kosten
uME = [[(r / 0.007, 1.0)] if (ml(d) and np.isfinite(r)) else [] for d, r in zip(dat, rU)]
uGO = [[(r / 0.007, 1.0)] if (gb(d) and np.isfinite(r)) else [] for d, r in zip(dat, rU)]
print(f"USDJPY in den FTMO-Tagen {dat[0].date()}-{dat[-1].date()}: Monatsletzte {sum(map(len, uME))}, Gotobi {sum(map(len, uGO))}; "
      f"Summe in R: ME {sum(u for L in uME for u, _ in L):+.1f}, Gotobi {sum(u for L in uGO for u, _ in L):+.1f}")
def kombi(RG, RU, uj):
    return [[(u * RG, r * RG) for u, r in g] + [(u * 1250, r * 1250) for u, r in n] + [(u * 625, r * 625) for u, r in b] + [(u * RU, r * RU) for u, r in j]
            for g, n, b, j in zip(gold1, nas1, btc1, uj)]
def mc(tg, starts):
    A = np.array([(s_["netto"], s_["platzt_funded"]) for s_ in (ftmo_p([tg[a + i] for a in st_ for i in range(20)][:tn], kal_p, True, 10000) for st_ in starts)])
    return np.median(A[:, 0]) / 24, np.quantile(A[:, 0], .05) / 24, 100 * np.mean(A[:, 1] > 0)
rows = []
for tage, uj in (("Monatsletzter", uME), ("Gotobi", uGO)):
    for RG in (1250, 1875, 2500):
        for RU in (0, 1000, 2000, 3000):
            if RU == 0 and tage == "Gotobi": continue
            tg = kombi(RG, RU, uj)
            mA, pA, gA = mc(tg, stL); mP, pP, gP = mc(tg, stP)
            ist = ftmo_p(tg[iP[0]:], list(KAL[iP[0]:]), True, 10000); mon = (KAL[-1] - KAL[iP[0]]) / 30.44
            rows.append(dict(USDJPY_Tage=tage if RU else "-", Gold_R=RG, USDJPY_R=RU, Med_2021_23=round(mA), geplatzt_2021_23=round(gA, 1),
                             Med_2024_26=round(mP), P5_2024_26=round(pP), geplatzt_2024_26=round(gP, 1), echt_ab_2024=round(ist["netto"] / mon)))
R = pd.DataFrame(rows); pd.set_option("display.width", 250)
print("\nFTMO 100K streng, Median netto $/Monat aus 24-Monats-Pfaden (Bloecke aus 2021-23 bzw. 2024-26), Anteil Pfade mit geplatztem Funded-Konto in %:")
print(R.to_string(index=False))
R.to_csv("nacht/r765_mehr_gold_usdjpy.csv", index=False)
