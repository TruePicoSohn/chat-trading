# Runde 33: woechentliche Auszahlung im Funded-Konto (MFFU Rapid: taeglich ab 2.100 $ Puffer; Lucid Flex: 5 Gewinntage >= 150 $) - Prop-Simulation (Trades/Monat, bestanden, Tage bis bestanden / 1. Auszahlung)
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

def tage(t):
    tag = t.groupby("datum").R.sum(); return tag
def sim_hyb(tv_eval, tv_fund, firma, eval_max=250, funded_tage=180):
    kons = 0.30 if firma == "MFFU" else 0.50; puffer = 2100 if firma == "MFFU" else 0
    idx = pd.date_range(min(tv_eval.index[0], tv_fund.index[0]), max(tv_eval.index[-1], tv_fund.index[-1]), freq="B")
    ve = tv_eval.reindex(idx, fill_value=0.0).to_numpy(); vf = tv_fund.reindex(idx, fill_value=0.0).to_numpy(); n = len(idx)
    res = []
    for s0 in range(0, n - eval_max - funded_tage, 5):
        bal = hoch = best = 0.0; ok = None; i = s0
        while i < s0 + eval_max:
            bal += ve[i]; best = max(best, ve[i]); hoch = max(hoch, bal)
            if bal <= min(hoch - 2000, 0.0): ok = False; break
            if bal >= 3000 and best <= kons * bal: ok = True; break
            i += 1
        if ok is None: res.append(dict(e="Zeit", tage=eval_max)); continue
        if not ok: res.append(dict(e="geplatzt", tage=i - s0 + 1)); continue
        f0 = i + 1; bal = hoch = ausg = letzte = 0.0; zahl = 0; platzt = False; erste = None
        for k in range(f0, min(f0 + funded_tage, n)):
            bal += vf[k]; hoch = max(hoch, bal)
            if bal <= min(hoch - 2000, 0.0): platzt = True; break
            frei = bal - puffer
            if frei >= 500 and bal - letzte >= 500:
                ausg += 0.9 * frei; bal -= frei; hoch = min(hoch, bal) if puffer == 0 else hoch - frei; letzte = bal; zahl += 1; erste = erste or (k - f0 + 1)
        res.append(dict(e="bestanden", tage=i - s0 + 1, zahl=zahl, ausg=ausg, fplatzt=platzt, erste=erste))
    r = pd.DataFrame(res); b = r[r.e == "bestanden"]
    return dict(bestanden=(r.e == "bestanden").mean(), geplatzt=(r.e == "geplatzt").mean(), tage=b.tage.median(),
                tage_1_ausz=b.erste.median(), funded_platzt=b.fplatzt.mean(), ausz=(b.zahl > 0).sum() / len(r),
                je_konto=r.get("ausg", pd.Series(dtype=float)).fillna(0).sum() / len(r),
                erste_ausz_ab_start=(b.tage + b.erste).median())
def paket(pk, rg):
    rk = {"MGC": rg, "MCL": rg / 2, "ES": rg / 2}
    return tage(pd.concat([usd(einzeln(l), m, rk[m]) for m, l in pk.items()]))
RUHIG = {"MGC": G_ALT, "MCL": OEL}; SCHNELL = {"MGC": G_NEU, "MCL": OEL2, "ES": ES}
G_ALLE2 = [T("MGC", "crabel", 2, 3, "alle"), T("MGC", "comex0820_15", 3, 2, "ruhig"), T("MGC", "london03_15", 3, 3, "ruhig"), T("MGC", "asien20_30", 3, 2, "ruhig")]
ALLE = {"MGC": G_ALLE2, "MCL": OEL2, "ES": ES}
def funded(tv, firma, wochen=26):
    idx = pd.date_range(tv.index[0], tv.index[-1], freq="B"); v = tv.reindex(idx, fill_value=0.0).to_numpy(); fr = (idx.dayofweek == 4)
    res = []
    for s0 in range(0, len(v) - wochen * 5, 5):
        bal = hoch = 0.0; gtage = 0; ausg = 0.0; wo_mit = set(); platzt = False; erste = None
        for k in range(s0, s0 + wochen * 5):
            bal += v[k]; hoch = max(hoch, bal)
            if bal <= min(hoch - 2000, 0.0): platzt = True; break
            if firma == "Lucid":
                gtage += v[k] >= 150
                if gtage >= 5 and bal >= 1000:
                    b = min(0.5 * bal, 2000); ausg += 0.9 * b; bal -= b; hoch = bal; gtage = 0; wo_mit.add((k - s0) // 5); erste = erste or (k - s0 + 1)
            else:
                if fr[k] and bal - 2100 >= 500:
                    b = bal - 2100; ausg += 0.9 * b; bal -= b; hoch -= b; wo_mit.add((k - s0) // 5); erste = erste or (k - s0 + 1)
        res.append(dict(platzt=platzt, ausg=ausg, n=len(wo_mit), erste=erste))
    r = pd.DataFrame(res)
    return dict(wochen_mit_ausz=r.n.mean() / wochen, ausz_anzahl=r.n.mean(), erste_tag=r.erste.median(), funded_platzt=r.platzt.mean(), usd_6mon=r.ausg.mean(), usd_woche=r.ausg.mean() / wochen)
def wochenstat(tv):
    idx = pd.date_range(tv.index[0], tv.index[-1], freq="B"); w = tv.reindex(idx, fill_value=0.0).resample("W-FRI").sum()
    return dict(woche_plus=(w > 0).mean(), woche_500=(w >= 500).mean(), woche_median=w.median())
V = {"ruhig": RUHIG, "schnell": SCHNELL, "alle Tage": ALLE}
rows = []
for (nm, pk), rg in itertools.product(V.items(), (450, 750, 1000)):
    tv = paket(pk, rg); ws = wochenstat(tv)
    for firma in ("MFFU", "Lucid"):
        rows.append(dict(paket=nm, risiko=rg, firma=firma, **ws, **funded(tv, firma)))
pd.set_option("display.width", 250)
print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
