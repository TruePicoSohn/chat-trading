# r691: Nutzer: "rechne nur mit FTMO static drawdown" -> Gold-Bericht ab April 2026 (r689), Einsatz x1-x4, NUR FTMO 100K 2-Step (Puffer 10.000 $ beim Auszahlen):
# (A) nur feste 10-%-Grenze (Equity >= 90.000, KEINE Tagesgrenze)  (B) echte 2-Step-Regeln: feste 10 % + 5.000 $ Tagesgrenze. Tatsaechlich + Monte-Carlo 12 Monate.
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m89 = {"__name__": "modul"}; exec(open("nacht/r689_gold_april_mc.py").read().split("\nif __name__ == \"__main__\":", 1)[0], m89); lese, DATEI = m89["lese"], m89["DATEI"]
m88 = {"__name__": "modul"}; exec(open("nacht/r688_ftmo_puffer.py").read().split("\nif __name__ == \"__main__\":", 1)[0], m88); F, ftmo_p = m88["F"], m88["ftmo_p"]
if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    T = lese(DATEI); T["netto"] = T.gewinn - 1.24 * T.lots * 10; bt = len(pd.bdate_range(T.datum.min(), "2026-11-25")); p_tag = T.datum.nunique() / bt
    kal = list(pd.bdate_range(T.datum.min(), T.datum.max())); kal_n = [(d - kal[0]).days for d in kal]; monate = len(kal) / 21.75; rows = []
    for regel, tag in (("nur feste 10 %", 1e12), ("feste 10 % + 5.000 $ Tagesgrenze", 5000.0)):
        F["tag"] = tag; rng = np.random.default_rng(691)
        for f in (1, 2, 3, 4):
            g = T.netto.to_numpy() * f; rk = T.risiko.to_numpy() * f; tage = {}
            for d, u, r in zip(T.datum, g, rk): tage.setdefault(d, []).append((u, r))
            tg = [tage.get(d, []) for d in kal]
            for pess in (True, False):
                ist = ftmo_p(tg, kal_n, pess, 10000); A = []
                for _ in range(3000):
                    hat = rng.random(252) < p_tag; idx = rng.integers(0, len(g), 252); pfad = [[(g[idx[t]], rk[idx[t]])] if hat[t] else [] for t in range(252)]
                    q = ftmo_p(pfad, [int(i * 365 / 252) for i in range(252)], pess, 10000); A.append((q["ausz"], q["netto"], q["gekauft"], q["platzt_funded"]))
                A = np.array(A)
                rows.append(dict(Regel=regel, Einsatz=f"x{f} ({0.2 * f:.1f}+{0.2 * f:.1f})", Rechnung="streng" if pess else "mild", Ist_Challenges=ist["gekauft"],
                                 Ist_Auszahlungen=ist["ausz"], Ist_Netto=round(ist["netto"]), Ist_je_Monat=round(ist["netto"] / monate),
                                 MC_Auszahlungen=int(np.median(A[:, 0])), MC_Challenges=int(np.median(A[:, 2])), MC_je_Monat=int(np.median(A[:, 1]) / 12),
                                 MC_je_Monat_5=int(np.quantile(A[:, 1], .05) / 12), MC_je_Monat_95=int(np.quantile(A[:, 1], .95) / 12), MC_Verlust_Jahre=f"{100 * np.mean(A[:, 1] < 0):.0f} %"))
    R = pd.DataFrame(rows); R.to_csv("nacht/r691_gold_ftmo_statisch.csv", index=False); print(R.to_string(index=False))
