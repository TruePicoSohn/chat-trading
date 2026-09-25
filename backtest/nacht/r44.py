# Runde 44: nur 2024-2026. Auswahl auf 01/2024-06/2025 (A), Kontrolle auf 07/2025-09/2026 (B). Kandidaten aus r29 (Eroeffnungsspannen/Crabel,
# 4 Maerkte, Filter, Ziele) und r38 (Strategien aus Studien/Internet, Filter).
import sys, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import scalp
A = pd.read_pickle("nacht/r29.pkl"); A["name"] = A.m + " " + A.ses + " " + A.crv.astype(str) + "R T>=" + A.tmin.astype(str) + " " + A.filt
B = pd.read_pickle("nacht/r38_tr.pkl"); rows = []
for fn, mk in (("ohne", B.trend > -99), ("T>=3", B.trend >= 3), ("T<=-3 gegen", B.trend <= -3), ("ruhig", B.ruhig.astype(bool)), ("ruhig+T>=3", B.ruhig.astype(bool) & (B.trend >= 3))):
    x = B[mk]; rows.append(x.assign(name=x.m + " " + x.strat + " [" + fn + "]")[["t_ein", "t_aus", "R", "stop", "m", "name"]])
C = pd.concat([A[["t_ein", "t_aus", "R", "stop", "m", "name"]]] + rows)
C["dt"] = pd.to_datetime(C.t_aus, unit="s"); C = C[C.dt >= "2024-01-01"]; C["teil"] = np.where(C.dt < "2025-07-01", "A", "B")
def st(g):
    a = g.R[g.teil == "A"].to_numpy(); b = g.R[g.teil == "B"].to_numpy()
    return pd.Series(dict(nA=len(a), pfA=scalp.pf(a) if len(a) else np.nan, avgA=a.mean() if len(a) else np.nan, nB=len(b), pfB=scalp.pf(b) if len(b) else np.nan,
                          wrB=(b > 0).mean() if len(b) else np.nan, avgB=b.mean() if len(b) else np.nan))
e = C.groupby(["m", "name"]).apply(st).reset_index(); e.to_pickle("nacht/r44.pkl"); C.to_pickle("nacht/r44_tr.pkl")
sel = e[(e.nA >= 15) & (e.pfA >= 1.3)]
print("Kandidaten gesamt", len(e), "| in A ausgewaehlt (PF >= 1,3, >= 15 Trades):", len(sel), "| davon in B PF > 1:", round((sel.pfB > 1).mean(), 2),
      "| Median PF B:", round(sel.pfB.median(), 2), "| Median PF B aller Kandidaten:", round(e[e.nA >= 15].pfB.median(), 2))
# Wie gut sagt A den B-Wert voraus? (Rangkorrelation)
z = e[(e.nA >= 15) & (e.nB >= 10)]; print("Rangkorrelation avgR A vs. B:", round(z.avgA.corr(z.avgB, method="spearman"), 2))
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); pd.set_option("display.max_colwidth", 80)
top = sel.assign(n_mon=(sel.nA + sel.nB) / 33).sort_values("avgA", ascending=False)
print(top.head(60).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
