# Runde 74a: Datenfehler Kontraktwechsel - Eroeffnungsspannen-/Crabel-Bots (r29) mit rueckwaerts angepassten Daten neu rechnen, Vergleich roh vs. angepasst.
import os, sys, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import scalp
src = open("nacht/r29.py").read(); exec(src[:src.rindex('if __name__')])
A = pd.concat([run(m) for m in ("MGC", "MCL", "MNQ", "ES")]); A.to_pickle("nacht/r29_adj.pkl")
R0 = pd.read_pickle("nacht/r29.pkl")
def stat(X):
    X = X.assign(name=X.ses + " " + X.crv.astype(str) + "R T>=" + X.tmin.astype(str) + " " + X.filt)
    return X.groupby(["m", "name"]).R.agg(n="size", pf=lambda r: scalp.pf(r.to_numpy()), sumR="sum")
v = stat(R0).join(stat(A), lsuffix="_roh", rsuffix="_angepasst", how="outer")
PB = [("MGC", "asien20_30 3R T>=3 ruhig"), ("MGC", "asien18_60 3R T>=3 unter_schnitt"), ("MGC", "london03_15 3R T>=3 ruhig"), ("MGC", "crabel 2R T>=3 ruhig"),
      ("MGC", "comex0820_15 3R T>=3 ruhig"), ("ES", "nyse0930_5 3R T>=3 alle"), ("ES", "nyse0930_15 3R T>=3 unter_schnitt"), ("MNQ", "london03_30 3R T>=3 unter_schnitt"),
      ("MNQ", "us1000_15 3R T>=3 unter_schnitt"), ("MCL", "asien18_60 2R T>=3 alle"), ("MCL", "nyse0930_5 3R T>=3 ruhig"), ("MCL", "nyse0930_15 2R T>=3 ruhig"),
      ("MCL", "us1000_15 3R T>=2 ruhig"), ("MGC", "asien18_60 3R T>=2 unter_schnitt"), ("MGC", "london03_15 3R T>=2 ruhig"), ("ES", "us1000_15 3R T>=2 ruhig"), ("MNQ", "us1000_15 3R T>=2 nr4")]
pd.set_option("display.width", 220)
print("== Paket-Bots: roh vs. angepasst"); print(v.loc[[p for p in PB if p in v.index]].to_string(float_format=lambda x: f"{x:.2f}"))
print("\n== alle 1.000+ Varianten: Median PF roh", round(v.pf_roh.median(), 3), "| angepasst", round(v.pf_angepasst.median(), 3),
      "| Korrelation", round(v[["pf_roh", "pf_angepasst"]].corr().iloc[0, 1], 3))
