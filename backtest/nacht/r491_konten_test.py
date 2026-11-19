# Runde 491: Konten NUR im unberuehrten Testteil (ab 2026-07-28) mit Rueckgang-Regeln aus r490 (Tagesstopp -2R, Wochenstopp -4R, max 2 Positionen)
# fuer (1) das ganze ehrliche Portfolio r489 und (2) den Gold-Kern. MFFU Builder: Risiko 75/100/150 $. Vantage 300 EUR: nur Trades, deren
# Risiko bei 0,01 Lot <= X % des Kapitals ist (X = 2/3/4), Entnahme 50 % des Wochengewinns.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r486_mffu_builder import simuliere
T = pd.read_csv("nacht/r489_trades.csv"); T["zeit"] = pd.to_datetime(T.t_ein, unit="s")
T["tag"] = (T.zeit.dt.tz_localize("UTC").dt.tz_convert("America/New_York") + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")
X0 = T[T.zeit >= pd.Timestamp("2026-07-28")].copy()
MULT_F = {"XAU": 10.0, "XAG": 1000.0}; MULT_V = {"XAU": 1.0, "XAG": 50.0}
def mit_regeln(D, max_pos=2, tag_stop=2, woche_stop=4):
    keep = []; offen = []; tr = {}; wr = {}
    for i, r in D.iterrows():
        offen = [x for x in offen if x > r.zeit]; w = r.zeit.isocalendar()[:2]
        if len(offen) >= max_pos or tr.get(r.tag, 0) <= -tag_stop or wr.get(w, 0) <= -woche_stop: continue
        keep.append(i); offen.append(r.zeit + pd.Timedelta(hours=2)); tr[r.tag] = tr.get(r.tag, 0) + r.R; wr[w] = wr.get(w, 0) + r.R
    return D.loc[keep]
for name, D in (("Portfolio r489 + Regeln", mit_regeln(X0)), ("Gold-Kern + Regeln", mit_regeln(X0[X0.strategie.str.contains("FVG-Ruecklauf Asien|MSS Asien|AsienRange NY") & (X0.asset == "XAU")]))):
    w = D.set_index("zeit").R.resample("W").sum()
    print(f"\n=== {name}: {len(D)} Trades, {D.R.sum():+.1f} R, Wochen im Plus {(w > 0).sum()}/{len(w)} ===")
    for risiko in (75, 100, 150):
        sd = D.risiko_preis * D.asset.map(MULT_F); k = np.floor(risiko / sd); k = np.where((k == 0) & (sd <= 1.5 * risiko), 1, k); k = np.minimum(k, 40)
        d = D.assign(pnl=D.R * sd * k)[k > 0]; tage = [(t, list(g.pnl)) for t, g in d.groupby("tag", sort=True)]
        res = pd.DataFrame([simuliere(tage, s, max_tage=len(tage)) for s in range(0, max(1, len(tage) - 15), 2)])
        print(f"  MFFU Risiko {risiko} $: Starts {len(res)} | mind. 1 Auszahlung: {(res.Auszahlungen > 0).mean():.0%} | Auszahlungen Median {res.Auszahlungen.median():.0f} | "
              f"Evals Median {res.Evals.median():.0f} | Netto Median {res.netto.median():,.0f} $ (in Rest-Laufzeit)")
    for maxr in (2, 3, 4):
        kap = 325.0; entn = []; wo = None; ruin = False; n = 0
        for r in D.itertuples():
            ww = r.zeit.isocalendar()[:2]
            if wo is not None and ww != wo and kap > 325: b = (kap - 325) * 0.5; kap -= b; entn.append(b)
            wo = ww; sd = r.risiko_preis * MULT_V[r.asset]
            if sd > maxr / 100 * kap: continue
            lots = max(1, np.floor(0.02 * kap / sd)); kap += r.R * sd * lots; n += 1
            if kap < 50: ruin = True; break
        print(f"  Vantage 300 EUR, nur Trades mit Risiko <= {maxr} %: {n} Trades | Ruin {ruin} | Endkapital {kap:,.0f} $ | entnommen {sum(entn):,.0f} $ "
              f"in {sum(1 for x in entn if x >= 1)} von {len(w)} Wochen")
