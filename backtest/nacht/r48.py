# Runde 48: Zeit-Bots - je Symbol (MGC, MCL, ES/MES, MNQ) und Zeitfenster (Asien 18-02, London 02-08, New York 08-16:10) ein Bot mit der
# besten robusten Strategie dieses Fensters. Bots desselben Symbols ueberschneiden sich zeitlich nicht (Pruefung), alle auf einem Prop-Konto.
import sys, io, contextlib, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import scalp
src = open("nacht/r43.py").read(); src = src[:src.index("V = {")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
A29 = pd.read_pickle("nacht/r29.pkl"); A29["name"] = A29.ses + " " + A29.crv.astype(str) + "R T>=" + A29.tmin.astype(str) + " " + A29.filt
B38 = pd.read_pickle("nacht/r38_tr.pkl"); B38 = B38[~B38.strat.str.contains("ohne Groessenfilter")]
teile = [A29[["t_ein", "t_aus", "R", "stop", "m", "name"]]]
for fn, mk in (("ohne", B38.trend > -99), ("T>=3", B38.trend >= 3), ("ruhig", B38.ruhig.astype(bool)), ("ruhig+T>=3", B38.ruhig.astype(bool) & (B38.trend >= 3))):
    x = B38[mk]; teile.append(x.assign(name=x.strat + " [" + fn + "]")[["t_ein", "t_aus", "R", "stop", "m", "name"]])
teile.append(ibx[wva].assign(m="MNQ", name="MNQ-IB Wochen-VA")[["t_ein", "t_aus", "R", "stop", "m", "name"]])
C = pd.concat(teile).reset_index(drop=True)
ny = pd.to_datetime(C.t_ein, unit="s", utc=True).dt.tz_convert("America/New_York"); mi = (ny.dt.hour * 60 + ny.dt.minute).to_numpy()
C["fenster"] = np.where((mi >= 18 * 60) | (mi < 2 * 60), "Asien", np.where(mi < 8 * 60, "London", "New York"))
C["jahr"] = pd.to_datetime(C.t_aus, unit="s").dt.year
# Strategie gehoert zu dem Fenster, in dem >= 80 % ihrer Einstiege liegen
rows = []
for (m, nm), g in C.groupby(["m", "name"]):
    fw = g.fenster.value_counts(normalize=True)
    if fw.iloc[0] < 0.8 or len(g) < 50: continue
    R = g.R.to_numpy(); y = g.jahr.to_numpy()
    rows.append(dict(m=m, name=nm, fenster=fw.index[0], n=len(R), mon=len(R) / 60, pf=scalp.pf(R), avgR=R.mean(), pf_is=scalp.pf(R[y <= 2023]), pf_oos=scalp.pf(R[y >= 2024]),
                     jahre_plus=sum(R[y == q].sum() > 0 for q in range(2022, 2027))))
S = pd.DataFrame(rows); rob = S[(S.pf_is > 1.2) & (S.pf_oos > 1.2) & (S.jahre_plus >= 4)]
best = rob.sort_values("avgR", ascending=False).groupby(["m", "fenster"]).head(1).sort_values(["m", "fenster"])
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 70); f = lambda v: f"{v:.2f}"
print("== robuste Kandidaten je Symbol/Fenster:", rob.groupby(["m", "fenster"]).size().to_dict())
print("\n== bester Bot je Symbol und Zeitfenster"); print(best.to_string(index=False, float_format=f))
# Bots bauen; Ueberschneidung pruefen (Trade eines Bots noch offen, wenn anderer Bot desselben Symbols einsteigt)
bots = {(r.m, r.fenster): C[(C.m == r.m) & (C.name == r.name)][["t_ein", "t_aus", "R", "stop"]].assign(p=0) for r in best.itertuples()}
for m in best.m.unique():
    ks = [k for k in bots if k[0] == m]
    if len(ks) < 2: continue
    alle = pd.concat([bots[k].assign(b=k[1]) for k in ks]).sort_values("t_ein"); t0 = alle.t_ein.to_numpy(); t1 = alle.t_aus.to_numpy(); b = alle.b.to_numpy()
    offen_end = np.maximum.accumulate(np.r_[0, t1[:-1]]); konflikt = (t0 < offen_end).sum()
    print(f"{m}: {len(alle)} Trades in {len(ks)} Zeit-Bots, Ueberschneidungen: {konflikt}")
PVx = {"MGC": 10.0, "ES": 5.0, "MNQ": 2.0, "MCL": 100.0}
def T(m, nm): return C[(C.m == m) & (C.name == nm)][["t_ein", "t_aus", "R", "stop"]].assign(p=0)
gibx = B38[(B38.m == "MGC") & (B38.strat == "S2 IB Limit, Ziel IB-Rand+50% (=75% ab Einstieg) (mit Groessenfilter)")].reset_index(drop=True)
import markt
Lg = pd.read_pickle("nacht/r40_levels_MGC.pkl"); dg = markt.lade("MGC").reset_index(drop=True)
jg = np.searchsorted(dg.t.to_numpy(), gibx.t_ein.to_numpy(np.int64)) - 1; zg = Lg["Monat"].to_numpy()[jg]; cgx = dg.c.to_numpy()[jg]
GIB = gibx[np.where(gibx.dir.to_numpy() == 1, cgx > zg[:, 1], cgx < zg[:, 2])][["t_ein", "t_aus", "R", "stop"]].assign(p=0)
BOTS = {  # (Symbol, Fenster, Name): Strategien (im Bot hintereinander)
 ("MGC", "Asien", "Gold Asien 20:00 (Paket)"):          [T("MGC", "asien20_30 3R T>=3 ruhig")],
 ("MGC", "Asien", "Gold Asien 18:00 60m"):              [T("MGC", "asien18_60 3R T>=3 unter_schnitt")],
 ("MGC", "London", "Gold London 03:00 (Paket)"):        [T("MGC", "london03_15 3R T>=3 ruhig")],
 ("MGC", "NY", "Gold Crabel (Paket)"):                  [T("MGC", "crabel 2R T>=3 ruhig")],
 ("MGC", "NY", "Gold COMEX (Paket)"):                   [T("MGC", "comex0820_15 3R T>=3 ruhig")],
 ("MGC", "NY", "Gold-IB Monats-VA"):                    [GIB],
 ("ES", "NY", "MES NYSE 5m"):                           [T("ES", "nyse0930_5 3R T>=3 alle")],
 ("ES", "NY", "MES NYSE 15m"):                          [T("ES", "nyse0930_15 3R T>=3 unter_schnitt")],
 ("MNQ", "London", "MNQ London 30m"):                   [T("MNQ", "london03_30 3R T>=3 unter_schnitt")],
 ("MNQ", "NY", "MNQ-IB Wochen-VA"):                     [T("MNQ", "MNQ-IB Wochen-VA")],
 ("MNQ", "NY", "MNQ Gap-Fill"):                         [T("MNQ", "S5 Gap-Fill, Ziel Vortagesschluss, Stop 0,5x Luecke [ruhig]")],
 ("MCL", "Asien", "Oel Asien 18:00 60m"):               [T("MCL", "asien18_60 2R T>=3 alle")],
 ("MCL", "NY", "Oel Crabel (Paket)"):                   OEL}
print("\n== Zeit-Bots einzeln")
for k, l in BOTS.items():
    x = einzeln(l); R = x.R.to_numpy(); y = pd.to_datetime(x.t_aus, unit="s").dt.year.to_numpy()
    print(f"{k[0]:4s} {k[1]:7s} {k[2]:28s} {len(R):4d} Tr ({len(R)/60:4.1f}/Mon) WR {(R>0).mean():.2f} PF {scalp.pf(R):.2f} | 21-23 {scalp.pf(R[y<=2023]):.2f} 24-26 {scalp.pf(R[y>=2024]):.2f}")
def usdb(x, m, risk):
    q = np.clip(np.floor(risk / (x.stop.to_numpy() * PVx[m])), 1, 10)
    return pd.DataFrame({"datum": datum(x.t_aus), "R": q * x.R.to_numpy() * x.stop.to_numpy() * PVx[m]})
def paket(keys, risk):
    t = []; n_ueber = 0
    for m in set(k[0] for k in keys):
        l = [x for k in keys if k[0] == m for x in BOTS[k]]; roh = pd.concat(l); e_ = einzeln(l); n_ueber += len(roh) - len(e_)
        t.append(usdb(e_, m, risk[m] if isinstance(risk, dict) else risk))
    return pd.concat(t), n_ueber
PAKET = [k for k in BOTS if "(Paket)" in k[2] and k[0] == "MGC"]
V = {"Gold Paket (4 Zeit-Bots)": PAKET,
     "Gold alle 6 Zeit-Bots": [k for k in BOTS if k[0] == "MGC"],
     "Gold Paket + MES 5m + MNQ-IB (bisher bestes)": PAKET + [("ES", "NY", "MES NYSE 5m"), ("MNQ", "NY", "MNQ-IB Wochen-VA")],
     "alle 13 Zeit-Bots": list(BOTS),
     "alle ohne Gold-IB/Oel": [k for k in BOTS if k[2] not in ("Gold-IB Monats-VA", "Oel Asien 18:00 60m", "Oel Crabel (Paket)")],
     "alle ohne Gold-IB": [k for k in BOTS if k[2] != "Gold-IB Monats-VA"]}
rows = []
for (vn, keys), rg, firma in itertools.product(V.items(), (150, 200, 250, 350, 500), ("Lucid", "MFFU")):
    risk = {"MGC": rg * 2, "ES": rg, "MNQ": rg, "MCL": rg} if "Gold" in vn and len(set(k[0] for k in keys)) > 1 else rg
    t, nu = paket(keys, risk); tv = tage(t)
    try: s = sim_hyb(tv, tv, firma)
    except Exception: s = dict(bestanden=0, geplatzt=1, tage=np.nan, erste_ausz_ab_start=np.nan, funded_platzt=np.nan, je_konto=0)
    rows.append(dict(variante=vn, bots=len(keys), risiko=rg, firma=firma, tr_mon=len(t) / 60, blockiert=nu, wr=(t.R > 0).mean(), usd_mon=tv.sum() / 60,
                     **{k: s[k] for k in ("bestanden", "geplatzt", "tage", "erste_ausz_ab_start", "funded_platzt", "je_konto")}))
e = pd.DataFrame(rows); e.to_pickle("nacht/r48.pkl")
print("\n(Risiko: bei gemischten Paketen Gold = 2x, andere = 1x der Zahl)")
for firma in ("Lucid", "MFFU"):
    print(f"\n== {firma}"); print(e[e.firma == firma].drop(columns="firma").to_string(index=False, float_format=f))
