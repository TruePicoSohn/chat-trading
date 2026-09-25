# Runde 30: Pakete mit mehr Trades - Prop-Simulation (Trades/Monat, bestanden, Tage bis bestanden / 1. Auszahlung)
import sys, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import scalp
src = open("prop.py").read(); exec(src[src.index("def sim("):src.index('if __name__')])
A = pd.read_pickle("nacht/r29.pkl"); PV = {"MGC": 10.0, "MCL": 100.0, "MNQ": 2.0, "ES": 5.0}
def T(m, ses, crv, tmin, filt): return A[(A.m == m) & (A.ses == ses) & (A.crv == crv) & (A.tmin == tmin) & (A.filt == filt)].assign(p=0)
def einzeln(listen):
    x = pd.concat([l.assign(p=i) for i, l in enumerate(listen)]).sort_values(["t_ein", "p"]); frei = 0; keep = []
    for t0, t1 in zip(x.t_ein.to_numpy(), x.t_aus.to_numpy()):
        keep.append(t0 >= frei); frei = t1 if t0 >= frei else frei
    return x[np.array(keep)]
def datum(t): return pd.to_datetime(np.asarray(t, np.int64), unit="s", utc=True).tz_convert("America/New_York").tz_localize(None).normalize()
def usd(tr, m, risiko):
    q = np.clip(np.floor(risiko / (tr.stop.to_numpy() * PV[m])), 1, 10)
    return pd.DataFrame({"datum": datum(tr.t_aus), "R": q * tr.R.to_numpy() * tr.stop.to_numpy() * PV[m], "m": m})
G_ALT = [T("MGC", "crabel", 2, 3, "ruhig"), T("MGC", "comex0820_15", 3, 3, "ruhig"), T("MGC", "london03_15", 3, 3, "ruhig"), T("MGC", "asien20_30", 3, 3, "ruhig")]
G_NEU = [T("MGC", "crabel", 2, 3, "unter_schnitt"), T("MGC", "comex0820_15", 3, 2, "ruhig"), T("MGC", "london03_15", 3, 3, "ruhig"), T("MGC", "asien20_30", 3, 2, "ruhig")]
G_ALLE = [T("MGC", "crabel", 2, 3, "alle"), T("MGC", "comex0820_15", 3, 2, "ruhig"), T("MGC", "london03_15", 3, 3, "ruhig"), T("MGC", "asien20_30", 3, 2, "ruhig")]
OEL = [T("MCL", "crabel", 2, 3, "ruhig")]; OEL2 = [T("MCL", "crabel", 2, 3, "ruhig"), T("MCL", "nyse0930_5", 3, 3, "nr4")]
ES = [T("ES", "nyse0930_5", 3, 3, "alle")]; ES2 = [T("ES", "nyse0930_5", 3, 3, "alle"), T("ES", "nyse0930_15", 3, 3, "unter_schnitt")]
P = {"jetzt (Gold ruhig + Oel)": {"MGC": G_ALT, "MCL": OEL},
     "Gold locker + Oel": {"MGC": G_NEU, "MCL": OEL},
     "Gold locker + Oel + MES 5m": {"MGC": G_NEU, "MCL": OEL, "ES": ES},
     "Gold locker + Oel2 + MES 5m": {"MGC": G_NEU, "MCL": OEL2, "ES": ES},
     "Gold locker + Oel2 + MES 5m/15m": {"MGC": G_NEU, "MCL": OEL2, "ES": ES2},
     "Gold alle Tage + Oel2 + MES": {"MGC": G_ALLE, "MCL": OEL2, "ES": ES},
     "nur Gold locker": {"MGC": G_NEU}}
rows = []
for nm, pk in P.items():
    tr = {m: einzeln(l) for m, l in pk.items()}
    allR = pd.concat([t.R for t in tr.values()]); j = pd.to_datetime(pd.concat([t.t_aus for t in tr.values()]), unit="s").dt.year.to_numpy()
    for rg, firma in itertools.product((500, 750, 1000), ("Lucid", "MFFU")):
        rk = {"MGC": rg, "MCL": rg / 2, "ES": rg / 2, "MNQ": rg / 2}
        t = pd.concat([usd(x, m, rk[m]) for m, x in tr.items()])
        s_ = sim(t[["datum", "R"]], 1.0, firma, eval_max=250)
        rows.append(dict(paket=nm, risiko=rg, firma=firma, tr_mon=len(t) / 60, wr=(t.R > 0).mean(), pf=scalp.pf(allR.to_numpy()),
                         usd_mon=t.R.sum() / 60, pf_is=scalp.pf(allR.to_numpy()[j < 2024]), pf_oos=scalp.pf(allR.to_numpy()[j >= 2024]),
                         bestanden=s_["bestanden"], geplatzt=s_["geplatzt"], tage=s_["tage_bis_bestanden"], tage_1_ausz=s_["tage_bis_1_auszahlung"],
                         ausz=s_["mit_auszahlung"], je_konto=s_["ausgezahlt_je_konto"]))
e = pd.DataFrame(rows); pd.set_option("display.width", 250)
print(e.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
