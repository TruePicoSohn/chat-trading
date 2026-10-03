# Runde 333 (Zyklus 26): ZERFALLSANALYSE der Sitzungsplan-Bausteine - wird ein Vorteil ueber die Zeit kleiner?
# Je Baustein: Halbjahres-PF und -Summe, Steigung des mittleren Ergebnisses je Trade ueber die Zeit (Regression, t-Wert), letzte 12 Monate vs. davor (PF), und
# Anteil der Halbjahre mit Gewinn. Zusaetzlich gleitender 250-Trade-PF fuer den Gesamtplan.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r275.py").read().split("for fen in (5, 15, 30):")[0])
TR = TR.reset_index(drop=True); TR["dt"] = pd.to_datetime(TR.dt.astype(str)); TR["usd"] = TR.usd.astype(float); TR["hj"] = TR.dt.dt.year.astype(str) + "-H" + np.where(TR.dt.dt.month <= 6, "1", "2")
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
grenze = TR.dt.max() - pd.Timedelta(days=365)
pd.set_option("display.width", 250)
tab = TR.pivot_table(index="s", columns="hj", values="usd", aggfunc=lambda v: round(pf(np.asarray(v)), 2)); print("PF je Halbjahr:"); print(tab.to_string())
tab2 = TR.pivot_table(index="s", columns="hj", values="usd", aggfunc="sum").round(0); print("\nSumme $ je Halbjahr:"); print(tab2.to_string())
print("\nTrend je Baustein:")
for s, g in list(TR.groupby("s")) + [("GESAMT", TR)]:
    x = (g.dt - TR.dt.min()).dt.days.to_numpy() / 365; y = g.usd.to_numpy(); A = np.c_[np.ones(len(x)), x]; b, res, *_ = np.linalg.lstsq(A, y, rcond=None)
    sig = np.sqrt(np.sum((y - A @ b) ** 2) / (len(y) - 2) / np.sum((x - x.mean()) ** 2)); alt = g[g.dt < grenze].usd.to_numpy(); neu = g[g.dt >= grenze].usd.to_numpy()
    hj = g.groupby("hj").usd.sum(); print(f"  {s:6s} N {len(g):4d} | Mittel je Trade {y.mean():+7.1f} $ | Steigung {b[1]:+6.1f} $/Trade/Jahr (t {b[1] / sig:+.1f}) | PF letzte 12 Mon. {pf(neu):.2f} vs. davor {pf(alt):.2f} | Halbjahre im Plus {(hj > 0).mean():.0%}")
