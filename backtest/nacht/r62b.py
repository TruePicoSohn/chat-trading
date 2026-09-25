# Runde 62b: Pakete aus den robusten "bis Tagesschluss"-Kombis (r62) vs. bisheriges Paket (15 + 2x US 10:00). Prop 5 Jahre + ab 2025.
import sys, io, contextlib, pickle, re, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r61.py").read(); src = src[:src.index("ROH = {}")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import scalp
e = pd.read_pickle("nacht/r62.pkl"); TRS = pickle.load(open("nacht/r62_tr.pkl", "rb"))
R_ = e[(e.pf_21_24 >= 1.3) & (e.pf_25_26 >= 1.3) & (e.n >= 60) & (e.jahre_plus >= 4)].copy()
def gruppe(s):   # gleiche Startzeit = eine Gruppe (sonst doppelte Trades)
    if s.startswith("ORB London"): return "London 03:00"
    if s.startswith("ORB NYSE"): return "NYSE 09:30"
    if s.startswith("NEU Open-Drive"): return "Open-Drive"
    return s
R_["gruppe"] = R_.strategie.map(gruppe)
W = R_.sort_values("avgR", ascending=False).groupby(["m", "gruppe"]).head(1)
pd.set_option("display.width", 260); F = lambda v: f"{v:.2f}"
print("== gewaehlte Bots (je Markt und Startzeit der beste robuste, nach Ø R)")
print(W.drop(columns="gruppe").to_string(index=False, float_format=F))
NEUP = {(r.m, "tages", f"{r.strategie} | {r.trend} | {r.vortag} | {r.filter} | {r.ausstieg}"): [TRS[(r.m, r.strategie, r.trend, r.vortag, r.filter, r.ausstieg)].assign(p=0)] for r in W.itertuples()}
us = {k: NEU[k] for k in NEU if "us1000" in k[2]}; ALT = {**B15, **us}
BELEGT_ALT = {("MGC", "ORB Asien 20:00 30m"), ("MGC", "ORB Asien 18:00 60m"), ("MGC", "London 03:00"), ("MGC", "Crabel Vortagesspanne"), ("MGC", "ORB COMEX 08:20 15m"),
              ("ES", "NYSE 09:30"), ("MNQ", "London 03:00"), ("MCL", "ORB Asien 18:00 60m"), ("MCL", "NYSE 09:30"), ("MCL", "Stretch"),
              ("MNQ", "ORB US 10:00 15m"), ("MCL", "ORB US 10:00 15m")}
ZUSATZ = {k: v for k, v in NEUP.items() if (k[0], gruppe(k[2].split(" | ")[0])) not in BELEGT_ALT}
ERSATZ = {**{k: v for k, v in ALT.items()}, **{k: v for k, v in NEUP.items() if (k[0], gruppe(k[2].split(" | ")[0])) in BELEGT_ALT}}
# Ersatz: bisherige Bots derselben Gruppe raus
alt_gruppe = {"Gold Asien 20:00 (Paket)": ("MGC", "ORB Asien 20:00 30m"), "Gold Asien 18:00 60m": ("MGC", "ORB Asien 18:00 60m"), "Gold London 03:00 (Paket)": ("MGC", "London 03:00"),
              "Gold Crabel (Paket)": ("MGC", "Crabel Vortagesspanne"), "Gold COMEX (Paket)": ("MGC", "ORB COMEX 08:20 15m"), "MES NYSE 5m": ("ES", "NYSE 09:30"),
              "MES NYSE 15m": ("ES", "NYSE 09:30"), "MNQ London 30m": ("MNQ", "London 03:00"), "Oel Asien 18:00 60m": ("MCL", "ORB Asien 18:00 60m"),
              "Oel NYSE 5m ruhig": ("MCL", "NYSE 09:30"), "Oel NYSE 15m ruhig": ("MCL", "NYSE 09:30"), "Oel Stretch": ("MCL", "Stretch")}
neu_gr = {(k[0], gruppe(k[2].split(" | ")[0])) for k in NEUP}
ERSATZ = {k: v for k, v in ERSATZ.items() if not (k[2] in alt_gruppe and alt_gruppe[k[2]] in neu_gr)}
for k in us:
    if (k[0], "ORB US 10:00 15m") in neu_gr: ERSATZ.pop(k, None)
pol = POL["dynamisch 15 % / 8 %"]; rows = []
def teste(name, bots):
    global DAYS
    T_ = [einzeln([x for k in bots if k[0] == m for x in bots[k]]).assign(m=m) for m in set(k[0] for k in bots)]
    TR = pd.concat(T_); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {d: g for d, g in TR.groupby("tag")}
    DAYS = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx]
    D25 = [x for x in DAYS if x[0] >= pd.Timestamp("2025-01-01")]
    for firma in ("Lucid", "MFFU"):
        res = [konto_ev(s, pol, firma) for s in range(0, len(DAYS) - 500, 5)]; st = np.array([r[0] for r in res])
        erste = [r[1][0][0] - s for s, r in zip(range(0, len(DAYS) - 500, 5), res) if r[1]]
        ev_n, ev = kette(D25, pol, firma)
        rows.append(dict(paket=name, bots=len(bots), firma=firma, tr_mon=len(TR) / 60, pf=scalp.pf(TR.R.to_numpy()), bestanden_5j=(st == "bestanden").mean(), geplatzt_5j=(st == "geplatzt").mean(),
                         erste_ausz_tag=np.median(erste) if erste else np.nan, ausgezahlt_5j=np.mean([sum(b for _, b in r[1]) for r in res]),
                         ab25_evals=ev_n, ab25_payouts=len(ev), ab25_usd=sum(b for _, b in ev)))
    print(name, flush=True)
teste("A bisher: 15 + 2x US 10:00", ALT)
teste("B nur neue Tagesschluss-Bots", NEUP)
teste("C bisher + neue Zeiten dazu", {**ALT, **ZUSATZ})
teste("D bisher, gleiche Zeiten durch neue ersetzt, + neue Zeiten", {**ERSATZ, **ZUSATZ})
print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:,.0f}" if abs(v) >= 100 else f"{v:.2f}"))
pickle.dump(dict(NEUP=NEUP, ZUSATZ=list(ZUSATZ), ERSATZ=list(ERSATZ)), open("nacht/r62b.pkl", "wb"))
