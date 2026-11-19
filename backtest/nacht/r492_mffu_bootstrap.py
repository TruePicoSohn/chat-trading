# Runde 492: MFFU Builder Monte-Carlo mit TESTTEIL-Wochen (r491: Regeln Tag -2R, Woche -4R, max 2 Positionen) per Wochen-Bootstrap, 26 Wochen, 2.000 Laeufe.
# Gibt realistische Erwartung fuer Bestehen, Auszahlungen und Wochen mit Auszahlung (statt der zu kurzen 17 echten Testwochen).
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r486_mffu_builder import simuliere
from r491_konten_test import mit_regeln, X0, MULT_F
rng = np.random.default_rng(492)
for name, D in (("Portfolio r489 + Regeln", mit_regeln(X0)), ("Gold-Kern + Regeln", mit_regeln(X0[X0.strategie.str.contains("FVG-Ruecklauf Asien|MSS Asien|AsienRange NY") & (X0.asset == "XAU")]))):
    D = D.copy(); D["woche"] = D.zeit.dt.isocalendar().week.astype(int)
    for risiko in (100, 150, 250, 400):
        sd = D.risiko_preis * D.asset.map(MULT_F); k = np.floor(risiko / sd); k = np.where((k == 0) & (sd <= 1.5 * risiko), 1, k); k = np.minimum(k, 40)
        D["pnl"] = D.R * sd * k
        wochen = [[(t, list(g2.pnl)) for t, g2 in g.groupby("tag", sort=True)] for _, g in D[k > 0].groupby("woche", sort=True)]
        res = []
        for _ in range(2000):
            tage = []; datum = pd.Timestamp("2027-01-04")
            for wi in rng.integers(0, len(wochen), 26):
                for j, (_t, p) in enumerate(wochen[wi]): tage.append(((datum + pd.Timedelta(days=j)).strftime("%Y-%m-%d"), p))
                datum += pd.Timedelta(days=7)
            if len(tage) > 2: res.append(simuliere(tage, 0, max_tage=len(tage)))
        r = pd.DataFrame(res)
        print(f"{name} | Risiko {risiko} $: mind. 1 Auszahlung in {(r.Auszahlungen > 0).mean():.0%} | Auszahlungen Median {r.Auszahlungen.median():.0f} (90 %: {r.Auszahlungen.quantile(0.9):.0f}) | "
              f"Wochen mit Auszahlung Median {r['Wochen_mit_Auszahlung_%'].median():.0f} % | erste nach {r.erste_Auszahlung_Tag.median():.0f} Tagen | "
              f"Evals Median {r.Evals.median():.0f} | Netto 26 Wo. Median {r.netto.median():,.0f} $ (25 % {r.netto.quantile(0.25):,.0f} $ / 75 % {r.netto.quantile(0.75):,.0f} $)", flush=True)
