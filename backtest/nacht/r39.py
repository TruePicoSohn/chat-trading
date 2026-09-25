# Runde 39: Prop-Pakete mit Gold-Initial-Balance (tradethatswing) und MNQ-IB (Trend>=3)
import sys, io, contextlib, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import scalp
src = open("nacht/r32.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index("\nV = {")])
PV["MNQ"] = 2.0
B = pd.read_pickle("nacht/r38_tr.pkl")
def s38(m, nm, filt=None):
    x = B[(B.m == m) & (B.strat == nm)]
    if filt == "T3": x = x[x.trend >= 3]
    return x[["t_ein", "t_aus", "R", "stop"]].assign(p=0)
IBG = s38("MGC", "S2 IB Limit, Ziel IB-Rand+50% (=75% ab Einstieg) (mit Groessenfilter)")
IBG50 = s38("MGC", "S2 IB Limit, Ziel 50% IB ab Einstieg (mit Groessenfilter)")
IBN = s38("MNQ", "S2 IB Limit, Ziel IB-Rand+50% (=75% ab Einstieg) (mit Groessenfilter)", "T3")
exec(open("nacht/r37.py").read().split("TR = {}")[0].split("TRAIL = ")[0])     # orb_tr
MES = orb_tr("ES", 570, 5, (3, 1, 0, 0, 0, 0), lambda F: F["trend"] >= 3).assign(p=0)
def pk(teile, rg):
    return tage(pd.concat([usd(einzeln(l), m, rg * f) for m, l, f in teile])), sum(len(einzeln(l)) for _, l, _ in teile)
P = {"Gold ruhig + Oel (jetzt)": [("MGC", G_ALT, 1), ("MCL", OEL, 0.5)],
     "nur Gold-IB": [("MGC", [IBG], 1)],
     "Gold ruhig + Gold-IB": [("MGC", G_ALT + [IBG], 1)],
     "Gold ruhig + Gold-IB (Ziel 50%)": [("MGC", G_ALT + [IBG50], 1)],
     "Gold ruhig + Gold-IB + MES": [("MGC", G_ALT + [IBG], 1), ("ES", [MES], 0.5)],
     "Gold ruhig + Gold-IB + MNQ-IB T3": [("MGC", G_ALT + [IBG], 1), ("MNQ", [IBN], 0.5)],
     "Gold ruhig + MES + MNQ-IB T3": [("MGC", G_ALT, 1), ("ES", [MES], 0.5), ("MNQ", [IBN], 0.5)],
     "Gold ruhig + Gold-IB + MES + MNQ-IB T3": [("MGC", G_ALT + [IBG], 1), ("ES", [MES], 0.5), ("MNQ", [IBN], 0.5)]}
rows = []
for (nm, teile), rg, firma in itertools.product(P.items(), (400, 500, 750), ("Lucid", "MFFU")):
    tv, n = pk(teile, rg); s = sim_hyb(tv, tv, firma)
    idx = pd.date_range(tv.index[0], tv.index[-1], freq="B"); w = tv.reindex(idx, fill_value=0).resample("W-FRI").sum(); mo = tv.resample("ME").sum()
    rows.append(dict(paket=nm, risiko=rg, firma=firma, tr_mon=n / 60, usd_mon=tv.sum() / 60, monate_plus=(mo > 0).mean(), wochen_plus=(w > 0).mean(),
                     **{k: s[k] for k in ("bestanden", "geplatzt", "tage", "erste_ausz_ab_start", "funded_platzt", "je_konto")}))
pd.set_option("display.width", 260); print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
