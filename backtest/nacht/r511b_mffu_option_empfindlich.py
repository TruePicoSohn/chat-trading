# Runde 511b: Empfindlichkeit des "Options-Effekts" (r511): schlechtere Kante (-0,15 R), Listenpreis 153 $ statt 107 $, 1 Trade/Tag, RR 2.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r486_mffu_builder import simuliere
rng = np.random.default_rng(5112); TAGE = 252; LAEUFE = 800; daten = pd.bdate_range("2027-01-04", periods=TAGE).strftime("%Y-%m-%d")
for preis in (107.0, 153.0):
    for kante in (-0.07, -0.15, -0.25):
        for risiko in (600, 900, 1200):
            p = (1 + kante + 0.07) / 3.0; res = []
            for _ in range(LAEUFE):
                tage = [(d, [((2.0 if rng.random() < p else -1.0) - 0.07) * risiko]) for d in daten]
                res.append(simuliere(tage, 0, eval_preis=preis, max_tage=TAGE))
            r = pd.DataFrame(res)
            print(f"Preis {preis:.0f} $ | Kante {kante:+.2f} R | Risiko {risiko} $: Netto/Jahr Mittel {r.netto.mean():>7,.0f} $ (Median {r.netto.median():>7,.0f}, 10 % {r.netto.quantile(0.1):>7,.0f}) | "
                  f"P(netto>0) {(r.netto > 0).mean():.0%} | Evals {r.Evals.mean():.0f} (= {r.Eval_Kosten.mean():,.0f} $ Gebuehren) | Auszahlungen {r.Auszahlungen.mean():.1f}", flush=True)
