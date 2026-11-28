# r690: Nutzer: "was, wenn wir den Gold-Einsatz verdoppeln oder mehr - wie viel waere es monatlich?" -> Gold-Bericht ab April 2026 (r689) mit Einsatz x1-x4
# (0,2+0,2 bis 0,8+0,8 Lot), Lucid 150K und FTMO 100K (10.000 $ Puffer): tatsaechlich + Monte-Carlo 12 Monate, Netto je Monat.
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m89 = {"__name__": "modul"}; exec(open("nacht/r689_gold_april_mc.py").read().split("\nif __name__ == \"__main__\":", 1)[0], m89)
lese, lauf, GR, ftmo_p, DATEI = m89["lese"], m89["lauf"], m89["GR"], m89["ftmo_p"], m89["DATEI"]
if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    T = lese(DATEI); T["netto"] = T.gewinn - 1.24 * T.lots * 10; bt = len(pd.bdate_range(T.datum.min(), "2026-11-25")); p_tag = T.datum.nunique() / bt
    kal = list(pd.bdate_range(T.datum.min(), T.datum.max())); kal_n = [(d - kal[0]).days for d in kal]; monate = len(kal) / 21.75; rng = np.random.default_rng(690); rows = []
    for f in (1, 2, 3, 4):
        g = T.netto.to_numpy() * f; rk = T.risiko.to_numpy() * f; tage = {}
        for d, u, r in zip(T.datum, g, rk): tage.setdefault(d, []).append((u, r))
        tg = [tage.get(d, []) for d in kal]
        for pess in (True, False):
            st, _ = lauf(tg, kal, GR["150K"], pess); fx = ftmo_p(tg, kal_n, pess, 10000); L, Fx = [], []
            for _ in range(3000):
                hat = rng.random(252) < p_tag; idx = rng.integers(0, len(g), 252); pfad = [[(g[idx[t]], rk[idx[t]])] if hat[t] else [] for t in range(252)]
                s, _ = lauf(pfad, list(range(252)), GR["150K"], pess); L.append((s["ausz"], s["ausz_usd"] - s["evals"] * GR["150K"]["preis"], s["evals"]))
                q = ftmo_p(pfad, [int(i * 365 / 252) for i in range(252)], pess, 10000); Fx.append((q["ausz"], q["netto"], q["gekauft"]))
            for nm, ist_a, ist_n, A in (("Lucid 150K", st["ausz"], st["ausz_usd"] - st["evals"] * GR["150K"]["preis"], np.array(L)), ("FTMO 100K", fx["ausz"], fx["netto"], np.array(Fx))):
                rows.append(dict(Einsatz=f"x{f} ({0.2 * f:.1f}+{0.2 * f:.1f} Lot)", Konto=nm, Rechnung="streng" if pess else "mild", Risiko_Trade_max=int(rk.max()),
                                 Ist_Auszahlungen=ist_a, Ist_Netto=round(ist_n), Ist_je_Monat=round(ist_n / monate), MC_Auszahlungen_Jahr=int(np.median(A[:, 0])),
                                 MC_Evals_Jahr=int(np.median(A[:, 2])), MC_Netto_je_Monat=int(np.median(A[:, 1]) / 12), MC_je_Monat_5=int(np.quantile(A[:, 1], .05) / 12),
                                 MC_je_Monat_95=int(np.quantile(A[:, 1], .95) / 12), MC_Verlust_Jahre=f"{100 * np.mean(A[:, 1] < 0):.0f} %"))
    R = pd.DataFrame(rows); R.to_csv("nacht/r690_gold_april_einsatz.csv", index=False); print(R.to_string(index=False))
