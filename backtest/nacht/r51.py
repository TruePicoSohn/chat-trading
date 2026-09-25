# Runde 51: seltene Strategien mit sehr hohem PF zusaetzlich zu den 13 Zeit-Bots (bis 20 Bots / Alarme). Dynamisches Risiko 15 % / 8 %.
import sys, io, contextlib, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import scalp
src = open("nacht/r50.py").read(); src = src[:src.index("M = 21; rows")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
# Kandidaten-Pool aus Runde 48 (C) mit Kennzahlen
rows = []
for (m, nm), g in C.groupby(["m", "name"]):
    R = g.R.to_numpy(); y = g.jahr.to_numpy()
    if len(R) < 25: continue
    rows.append(dict(m=m, name=nm, n=len(R), mon=len(R) / 60, wr=(R > 0).mean(), pf=scalp.pf(R), avgR=R.mean(), pf_is=scalp.pf(R[y <= 2023]), pf_oos=scalp.pf(R[y >= 2024]),
                     n_is=(y <= 2023).sum(), n_oos=(y >= 2024).sum(), jahre_plus=sum(R[y == q].sum() > 0 for q in range(2022, 2027))))
S = pd.DataFrame(rows)
schon = {"asien20_30 3R T>=3 ruhig", "asien18_60 3R T>=3 unter_schnitt", "london03_15 3R T>=3 ruhig", "crabel 2R T>=3 ruhig", "comex0820_15 3R T>=3 ruhig",
         "nyse0930_5 3R T>=3 alle", "nyse0930_15 3R T>=3 unter_schnitt", "london03_30 3R T>=3 unter_schnitt", "MNQ-IB Wochen-VA",
         "S5 Gap-Fill, Ziel Vortagesschluss, Stop 0,5x Luecke [ruhig]", "asien18_60 2R T>=3 alle"}
H = S[(S.pf >= 2.0) & (S.pf_is >= 1.5) & (S.pf_oos >= 1.5) & (S.n_is >= 10) & (S.n_oos >= 10) & (S.jahre_plus >= 4) & ~S.name.isin(schon)]
# je Symbol nur die beste Variante einer Grundstrategie (Session) nehmen, damit nicht 5 fast gleiche Varianten doppelt zaehlen
H = H.assign(basis=H.name.str.split(" ").str[0]).sort_values("avgR", ascending=False).groupby(["m", "basis"]).head(1)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 70); f = lambda v: f"{v:.2f}"
print("== seltene Strategien mit hohem PF (PF >= 2, beide Zeitraeume >= 1,5, >= 4 von 5 Jahren plus)"); print(H.drop(columns="basis").to_string(index=False, float_format=f))
basis_bots = dict(BOTS)
def bau(extra):
    global DAYS
    b = dict(basis_bots)
    for r in extra: b[(r.m, "extra", r.name)] = [C[(C.m == r.m) & (C.name == r.name)][["t_ein", "t_aus", "R", "stop"]].assign(p=0)]
    T_ = [einzeln([x for k in b if k[0] == m for x in b[k]]).assign(m=m) for m in set(k[0] for k in b)]
    TR = pd.concat(T_).sort_values("t_aus"); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {d: g for d, g in TR.groupby("tag")}
    DAYS = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx]
    return len(b), len(TR) / 60
out = []
pol = POL["dynamisch 15 % / 8 %"]
H = H.sort_values("pf", ascending=False)
for k in (0, 2, 4, len(H)):
    nb, trm = bau(list(H.head(k).itertuples()))
    for firma in ("Lucid", "MFFU"):
        res = [konto_ev(s, pol, firma) for s in range(0, len(DAYS) - 500, 5)]
        st = np.array([r[0] for r in res]); ev = [r[1] for r in res]
        erste = [e[0][0] - s for (s, e) in zip(range(0, len(DAYS) - 500, 5), ev) if e]
        summe = [sum(b for _, b in e) for e in ev]
        out.append(dict(extra_bots=k, bots=nb, tr_mon=trm, firma=firma, bestanden=(st == "bestanden").mean(), geplatzt=(st == "geplatzt").mean(),
                        erste_ausz_tag=np.median(erste) if erste else np.nan, ausgezahlt_12m=np.mean(summe)))
    print("extra", k, flush=True)
print(pd.DataFrame(out).to_string(index=False, float_format=f))
