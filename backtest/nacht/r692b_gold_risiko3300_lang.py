# r692b: Gegenprobe zu r692 auf 17 Jahren Gold (GNF-Trades 2009-2026 aus r677, eigener Motor): Risiko je Trade fest 3.300 $ (V1) bzw. 1.650 $ je Teil (V2),
# FTMO 100K 2-Step wie r692. Ergebnis je Trade in R = Ergebnis / Risiko (Kosten 0,42 $/oz enthalten). Tatsaechlich je Zeitraum + Monte-Carlo 12 Monate.
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m88 = {"__name__": "modul"}; exec(open("nacht/r688_ftmo_puffer.py").read().split("\nif __name__ == \"__main__\":", 1)[0], m88); ftmo_p = m88["ftmo_p"]
if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    G = pd.read_parquet("nacht/r677_gnf_alle.parquet").drop_duplicates("tag"); G = G[G.q > 0.5].copy(); G["r"] = G.mit / G.risiko; G["beide"] = G.q > 0.75
    alle = pd.read_parquet("nacht/r677_gnf_alle.parquet").drop_duplicates("tag").tag.sort_values().to_numpy()      # alle Gold-Handelstage (Kalender)
    rows = []; rng = np.random.default_rng(6921)
    for nm, fn in (("V1: 3.300 $ je Trade", lambda b: 3300.0), ("V2: 1.650 $ je Teil", lambda b: 3300.0 if b else 1650.0)):
        G["u"] = [r * fn(b) for r, b in zip(G.r, G.beide)]; G["rk"] = [fn(b) for b in G.beide]
        print(f"{nm}: {len(G)} Trades, PF {G.u[G.u > 0].sum() / -G.u[G.u < 0].sum():.2f}, Summe {G.u.sum():,.0f} $ ({G.u.sum() / 17.7:,.0f} $/Jahr), groesster Verlust {G.u.min():,.0f} $")
        for von, bis in ((2009, 2026), (2013, 2026), (2021, 2026)):
            kal = alle[(pd.to_datetime(alle, unit="D", origin="2000-01-01").year >= von) & (pd.to_datetime(alle, unit="D", origin="2000-01-01").year <= bis)]
            d = G.set_index("tag"); tg = [[(float(d.u.loc[t]), float(d.rk.loc[t]))] if t in d.index else [] for t in kal]
            p_tag = sum(1 for x in tg if x) / len(tg); g = np.array([x[0][0] for x in tg if x]); rk = np.array([x[0][1] for x in tg if x])
            for pess in (True, False):
                ist = ftmo_p(tg, list(kal), pess, 10000); A = []
                for _ in range(3000):
                    hat = rng.random(252) < p_tag; idx = rng.integers(0, len(g), 252); pfad = [[(g[idx[t]], rk[idx[t]])] if hat[t] else [] for t in range(252)]
                    q = ftmo_p(pfad, [int(i * 365 / 252) for i in range(252)], pess, 10000); A.append((q["ausz"], q["netto"], q["gekauft"]))
                A = np.array(A); jahre = len(kal) / 252
                rows.append(dict(Variante=nm, Zeitraum=f"{von}-{bis}", Rechnung="streng" if pess else "mild", Ist_Challenges=ist["gekauft"], Ist_Auszahlungen=ist["ausz"],
                                 Ist_je_Monat=round(ist["netto"] / jahre / 12), MC_Auszahlungen=int(np.median(A[:, 0])), MC_Challenges=int(np.median(A[:, 2])),
                                 MC_je_Monat=int(np.median(A[:, 1]) / 12), MC_je_Monat_5=int(np.quantile(A[:, 1], .05) / 12), MC_Verlust_Jahre=f"{100 * np.mean(A[:, 1] < 0):.0f} %"))
    R = pd.DataFrame(rows); R.to_csv("nacht/r692b_gold_risiko3300_lang.csv", index=False); print(R.to_string(index=False))
