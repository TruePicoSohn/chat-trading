# r692: Nutzer: "kalkuliere so, dass wir hoechstens 3.300 verlieren max" -> Gold-Bericht ab April 2026 (r689), Lots je Trade aus der Stopweite:
# V1: Risiko je Gold-Trade = 3.300 $ (ALT oder ALT+NEU gleich);  V2: Risiko je Teil 1.650 $ (ALT-Tage 1.650 $, ALT+NEU-Tage 3.300 $).
# FTMO 100K 2-Step (feste 10 % + 5.000 $ Tagesgrenze, Auszahlung alle 14 Tage mit 10.000 $ Puffer). Tatsaechlich + Monte-Carlo 12 Monate.
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m89 = {"__name__": "modul"}; exec(open("nacht/r689_gold_april_mc.py").read().split("\nif __name__ == \"__main__\":", 1)[0], m89); lese, DATEI = m89["lese"], m89["DATEI"]
m88 = {"__name__": "modul"}; exec(open("nacht/r688_ftmo_puffer.py").read().split("\nif __name__ == \"__main__\":", 1)[0], m88); ftmo_p = m88["ftmo_p"]
if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    T = lese(DATEI); bt = len(pd.bdate_range(T.datum.min(), "2026-11-25")); p_tag = T.datum.nunique() / bt
    kal = list(pd.bdate_range(T.datum.min(), T.datum.max())); kal_n = [(d - kal[0]).days for d in kal]; monate = len(kal) / 21.75; rows = []; rng = np.random.default_rng(692)
    beide = T.teil.str.contains("NEU").to_numpy()
    VAR = [("V1: 3.300 $ je Trade", np.full(len(T), 3300.0)), ("V2: 1.650 $ je Teil", np.where(beide, 3300.0, 1650.0))] + \
          [(f"zum Vergleich fest x{f}", T.risiko.to_numpy() * f) for f in (1, 2)]
    for nm, ziel in VAR:
        k = ziel / T.risiko.to_numpy(); lots = T.lots.to_numpy() * k
        g = T.gewinn.to_numpy() * k - 1.24 * lots * 10; rk = ziel
        tage = {}
        for d, u, r in zip(T.datum, g, rk): tage.setdefault(d, []).append((u, r))
        tg = [tage.get(d, []) for d in kal]
        for pess in (True, False):
            ist = ftmo_p(tg, kal_n, pess, 10000); A = []
            for _ in range(3000):
                hat = rng.random(252) < p_tag; idx = rng.integers(0, len(g), 252); pfad = [[(g[idx[t]], rk[idx[t]])] if hat[t] else [] for t in range(252)]
                q = ftmo_p(pfad, [int(i * 365 / 252) for i in range(252)], pess, 10000); A.append((q["ausz"], q["netto"], q["gekauft"]))
            A = np.array(A)
            rows.append(dict(Variante=nm, Rechnung="streng" if pess else "mild", Lots_min_max=f"{lots.min():.2f}-{lots.max():.2f}", groesster_Verlust=int(g.min()),
                             Ist_Auszahlungen=ist["ausz"], Ist_Netto=round(ist["netto"]), Ist_je_Monat=round(ist["netto"] / monate),
                             MC_Auszahlungen=int(np.median(A[:, 0])), MC_Challenges=int(np.median(A[:, 2])), MC_je_Monat=int(np.median(A[:, 1]) / 12),
                             MC_je_Monat_5=int(np.quantile(A[:, 1], .05) / 12), MC_je_Monat_95=int(np.quantile(A[:, 1], .95) / 12), MC_Verlust_Jahre=f"{100 * np.mean(A[:, 1] < 0):.0f} %"))
    R = pd.DataFrame(rows); R.to_csv("nacht/r692_gold_risiko3300.csv", index=False); print(R.to_string(index=False))
