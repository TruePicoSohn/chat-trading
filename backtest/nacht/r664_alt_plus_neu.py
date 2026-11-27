# r664: Nutzer 27.11.: "was wenn alte und neue Gold-Bot in einem sind?" = beide gleichzeitig: Tage 0,5-0,75 ATR 1 Einheit (nur alter Bot),
# Tage > 0,75 ATR 2 Einheiten (beide Bots). Vergleich mit alt allein (k 0,5 x1), neu allein (k 0,75 x1) und neu doppelt (k 0,75 x2, gleiche Hoechstgroesse).
# Korrigierte Zeiten, MGC-Kosten 0,42 $/oz, je Einheit 0,1 Lot (= 1 MGC); Monte-Carlo wie r663 (heutige Schwankung, CFD 0,77 $/oz). Beschreibend, keine Auswahl. NUR TICKS.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read())
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("pf_ = lambda"):s50.rindex('if __name__ == "__main__":')])
NP = 10000
if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, [20 * 3600, 30000, 59100, 60900]); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    a, k20, e, x, atrv = T.a.values, T.k72000.values, T.k30000.values, T.k59100.values, T.ATRv.values; nT = len(T); jahr = JAHR_TAG[T.d.values]
    ok = (k20 >= a) & (e > k20) & (x > e) & np.isfinite(atrv) & (atrv > 0); r = np.where(ok, MC[np.maximum(e - 1, 0)] - MO[np.maximum(k20, 0)], 0.0); q = np.abs(r) / np.where(ok, atrv, np.inf)
    i = np.flatnonzero(ok & (q > 0.5)); sd = np.sign(r[i]).astype(np.int64)
    g = handel(e[i].astype(np.int64), x[i].astype(np.int64), sd, 0.5 * atrv[i], MO, MH, ML)
    ATR_HEUTE = float(atrv[-1]); kost_cfd = float(np.median((AO[e] - BO[e])[(jahr == 2026) & ok])) + 0.2
    gross = (q[i] > 0.75)
    VAR = {"alt allein (k 0,5, 1x)": np.ones(len(i)), "neu allein (k 0,75, 1x)": gross * 1.0, "neu doppelt (k 0,75, 2x)": gross * 2.0,
           "ALT + NEU zusammen (0,5-0,75: 1x, >0,75: 2x)": np.where(gross, 2.0, 1.0), "nur 0,5-0,75 (was der alte Bot zusaetzlich macht)": (~gross) * 1.0}
    rng = np.random.default_rng(664); st = rng.integers(0, nT - 20, size=(NP, 13)); P12 = (st[:, :, None] + np.arange(20)[None, None, :]).reshape(NP, -1)[:, :252]
    z = []
    for nm, w in VAR.items():
        m = w > 0; n = (g[m] - 0.42) * w[m]; usd = 10 * n; eq = np.cumsum(usd); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max(); j = jahr[i][m]
        tp = np.zeros(nT); tp[i[m]] = (g[m] / atrv[i][m] * ATR_HEUTE - kost_cfd) * w[m] * 10
        eqm = np.cumsum(tp[P12], axis=1); fin = eqm[:, -1]; ddm = (np.maximum.accumulate(np.concatenate([np.zeros((NP, 1)), eqm], axis=1), axis=1)[:, 1:] - eqm).max(axis=1)
        z.append({"Variante": nm, "Trades": int(m.sum()), "PF": round(pf_(n), 2), "PF_Bloecke": [round(pf_(n[(j >= a0) & (j <= b0)]), 2) for _, a0, b0 in BLOECKE],
                  "Summe_$": round(usd.sum()), "Rueckgang_$": round(dd), "Summe/Rueckgang": round(usd.sum() / dd, 1), "Minusjahre": int(sum(usd[j == y].sum() < 0 for y in range(2009, 2027))),
                  "MC12_Median": round(np.median(fin)), "MC12_5%": round(np.quantile(fin, 0.05)), "MC12_P>0_%": round(100 * (fin > 0).mean()), "MC12_DD95": round(np.quantile(ddm, 0.95)),
                  "MC_Median/DD95": round(np.median(fin) / np.quantile(ddm, 0.95), 2)})
    Z = pd.DataFrame(z); Z.to_csv("nacht/r664_alt_plus_neu.csv", index=False)
    print("Je Einheit 0,1 Lot (= 1 MGC); historisch 2009-03..2026-11 (MGC 0,42 $/oz); Monte-Carlo 12 Monate auf heutige Schwankung (CFD-Kosten):")
    print(Z.to_string(index=False))
