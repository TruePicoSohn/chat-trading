# Runde 35c: welche Filter wirken ueberall gleich? (alle Maerkte/Sessions, Ziel 3R, gepoolt), IS vs OOS
import sys, numpy as np, pandas as pd; sys.path.insert(0, ".")
import scalp
X = pd.read_pickle("nacht/r35.pkl"); X = X[X.exit == "3R"].reset_index(drop=True)
for f in ["spanne_atr", "stop_atr", "relvol", "kerze", "kerze_vol", "minute", "vwap", "gap", "nacht"]:
    X[f + "_hoch"] = X.groupby(["m", "ses"])[f].transform(lambda s: s > s.median())
C = {"trend>=3": X.trend >= 3, "trend>=1": X.trend >= 1, "trend<=-1": X.trend <= -1, "ruhig": X.ruhig == 1, "ueber_vortag": X.ueber_vortag == 1,
     "im_vortag": X.ueber_vortag == 0, "gegen_vortag": X.ueber_vortag == -1, "vwap_richtung": X.vwap > 0, "ema200": X.ema200 == 1, "ema200_steig": X.ema200_steig == 1,
     "vortag_mit": X.vortag_richtung == 1, "vortag_gegen": X.vortag_richtung == -1, "gap_mit": X.gap > 0, "nacht_mit": X.nacht > 0}
C.update({f + "_hoch": X[f + "_hoch"] for f in ["spanne_atr", "stop_atr", "relvol", "kerze", "kerze_vol", "minute", "vwap", "gap", "nacht"]})
iis = X.jahr <= 2023
rows = []
for nm, mk in C.items():
    for teil, sel in (("alle", pd.Series(True, index=X.index)), ("trend>=3", X.trend >= 3)):
        r = {}
        for per, p in (("IS", iis), ("OOS", ~iis)):
            a = X.R[mk & sel & p].to_numpy(); b = X.R[~mk & sel & p].to_numpy()
            r[per] = (scalp.pf(a), scalp.pf(b), len(a))
        # Anteil Markt/Session-Gruppen, in denen der Filter den PF hebt (beide Perioden)
        gw = []
        for _, g in X[sel].groupby(["m", "ses"]):
            mm = mk[g.index] if False else mk.loc[g.index]
            gw.append(scalp.pf(g.R[mm].to_numpy()) > scalp.pf(g.R[~mm].to_numpy()))
        rows.append(dict(filter=nm, basis=teil, pf_mit_is=r["IS"][0], pf_ohne_is=r["IS"][1], pf_mit_oos=r["OOS"][0], pf_ohne_oos=r["OOS"][1],
                         n=r["IS"][2] + r["OOS"][2], anteil_gruppen_besser=np.mean(gw)))
e = pd.DataFrame(rows); pd.set_option("display.width", 250)
print(e.sort_values(["basis", "pf_mit_oos"], ascending=[True, False]).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
