#!/usr/bin/env python3
# r784b (beschreibend, nach dem Bestehen von F1): USDJPY allein vs. Yen-Korb (USDJPY + die 4 bestandenen Kreuze), gleiches Risiko je Paar
# (Gewicht = 1 / Schwankung des Fensters im Lernzeitraum 2013-19). Kennzahlen je Monatsletzter.
import glob, numpy as np, pandas as pd
def sek(ix): return ((ix - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype(np.int64)
def oeff(d):
    t, o = d.t.values.astype(np.int64), d.o.values
    def f(ts):
        i = np.searchsorted(t, ts); i2 = np.minimum(i, len(t) - 1); return np.where((i < len(t)) & (t[i2] - ts < 300), o[i2], np.nan)
    return f
U = pd.concat([pd.read_parquet(f, columns=["t", "o"]) for f in sorted(glob.glob("backtest/daten/hd_usdjpy_*_1m.parquet"))]).sort_values("t").drop_duplicates("t"); pU = oeff(U)
tage = pd.bdate_range("2013-01-02", "2026-10-31"); fz = sek((tage + pd.Timedelta(minutes=55)).tz_localize("UTC")); da = ~np.isnan(pU(fz)); tage, fz = tage[da], fz[da]
me = pd.Series(tage).groupby([tage.year, tage.month]).transform("max").values == tage.values; ME, FZ = tage[me], fz[me]
KO = {"USDJPY": 1.0, "EURJPY": 1.8, "GBPJPY": 2.8, "CADJPY": 2.3, "CHFJPY": 2.8}
R = {}
for s, kp in KO.items():
    f = pU if s == "USDJPY" else oeff(pd.concat([pd.read_parquet(x) for x in sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{s}_1m/*.parquet"))]).drop_duplicates("t").sort_values("t"))
    R[s] = pd.Series((f(FZ) - f(FZ + 7200) - kp * 0.01) / f(FZ), index=ME)
R = pd.DataFrame(R)
sd = R[R.index.year <= 2019].std(); W = (1 / sd) / (1 / sd).sum()
print("Schwankung je Paar im Fenster (2013-19, %):", (100 * sd).round(3).to_dict()); print("Gewichte gleiches Risiko:", W.round(2).to_dict())
def kenn(x, nm):
    x = x.dropna(); v = -x[x < 0].sum(); pf = x[x > 0].sum() / v
    for lab, m in (("2013-19", x.index.year <= 2019), ("2020-26", x.index.year >= 2020), ("gesamt", x.index.year > 0)):
        y = x[m]; print(f"  {nm:28s} {lab}: Schnitt/Schwankung (Sharpe je Trade) {y.mean() / y.std():+.3f} | PF {y[y > 0].sum() / -y[y < 0].sum():.2f} | schlechtester Monat {y.min() / x.std():+.2f} Schwankungen")
kenn(R.USDJPY / sd.USDJPY, "USDJPY allein")
kenn((R / sd).mean(axis=1), "Korb 5 Paare gleiches Risiko")
kenn((R[["USDJPY", "EURJPY", "CHFJPY"]] / sd[["USDJPY", "EURJPY", "CHFJPY"]]).mean(axis=1), "Korb USDJPY+EURJPY+CHFJPY")
print("Korrelationen der Paare (Monatsletzte):"); print(R.corr().round(2).to_string())
R.to_csv("backtest/nacht/r784b_yen_monatsletzte.csv")
