# r689: Nutzer: MT5-Bericht "Gold Alt Neu 2026" ab 01.04.2026 ("ohne Bull-Run"), NEU 0,2 + ALT 0,2 Lot -> Monte-Carlo wie r680, fuer Lucid 150K (r679-Regeln)
# und FTMO 100K 2-Step (r688: Auszahlung alle 14 Tage mit 10.000 $ Puffer im Konto, Rest am Ende). Kommission 1,24 $ je MGC-Aequivalent und Runde.
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m79 = {"__name__": "modul"}; exec(open("nacht/r679_lucid_aus_mt5.py").read().rsplit('if __name__ == "__main__":', 1)[0], m79); lese, lauf, GR = m79["lese"], m79["lauf"], m79["GR"]
m88 = {"__name__": "modul"}; exec(open("nacht/r688_ftmo_puffer.py").read().split("\nif __name__ == \"__main__\":", 1)[0], m88); ftmo_p = m88["ftmo_p"]
DATEI = sys.argv[1] if len(sys.argv) > 1 else "/root/.claude/uploads/753563d0-4c33-5f8a-8539-feba54a2882c/f0e9ae94-gold_1min_seit_april_ohne_bull_run.xlsx"

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    T = lese(DATEI); T["netto"] = T.gewinn - 1.24 * T.lots * 10
    bt = len(pd.bdate_range(T.datum.min(), "2026-11-25")); p_tag = T.datum.nunique() / bt
    print(f"Bericht: {len(T)} Trades {T.datum.min().date()}..{T.datum.max().date()}, Summe {T.gewinn.sum():,.0f} $ (netto nach Kommission {T.netto.sum():,.0f} $), "
          f"PF {T.gewinn[T.gewinn > 0].sum() / -T.gewinn[T.gewinn < 0].sum():.2f}, Trade-Tage {100 * p_tag:.0f} %, Risiko je Trade Median {T.risiko.median():,.0f} $ / max {T.risiko.max():,.0f} $")
    kal = list(pd.bdate_range(T.datum.min(), T.datum.max())); tage = {}
    for r in T.itertuples(): tage.setdefault(r.datum, []).append((r.netto, r.risiko))
    tg = [tage.get(d, []) for d in kal]; kal_n = [(d - kal[0]).days for d in kal]; rows = []
    for pess in (True, False):
        st, _ = lauf(tg, kal, GR["150K"], pess); f = ftmo_p(tg, kal_n, pess, 10000)
        rows.append(dict(Rechnung="streng" if pess else "mild", Lucid_Auszahlungen=st["ausz"], Lucid_Evals=st["evals"], Lucid_bestanden=st["bestanden"],
                         Lucid_Netto=round(st["ausz_usd"] - st["evals"] * GR["150K"]["preis"]), FTMO_Challenges=f["gekauft"], FTMO_Auszahlungen=f["ausz"], FTMO_Netto=round(f["netto"])))
    print("\nTATSAECHLICH 01.04.-25.11.2026:"); print(pd.DataFrame(rows).to_string(index=False))
    g = T.netto.to_numpy(); rk = T.risiko.to_numpy(); rng = np.random.default_rng(689); zz = []
    for pess in (True, False):
        L, Fx = [], []
        for _ in range(3000):
            hat = rng.random(252) < p_tag; idx = rng.integers(0, len(g), 252)
            pfad = [[(g[idx[t]], rk[idx[t]])] if hat[t] else [] for t in range(252)]
            s, _ = lauf(pfad, list(range(252)), GR["150K"], pess); L.append((s["ausz"], s["ausz_usd"] - s["evals"] * GR["150K"]["preis"], s["evals"]))
            f = ftmo_p(pfad, [int(i * 365 / 252) for i in range(252)], pess, 10000); Fx.append((f["ausz"], f["netto"], f["gekauft"]))
        for nm, A in (("Lucid 150K", np.array(L)), ("FTMO 100K (Puffer 10.000 $)", np.array(Fx))):
            zz.append(dict(Konto=nm, Rechnung="streng" if pess else "mild", Auszahlungen_Median=int(np.median(A[:, 0])),
                           Auszahlungen_5_95=f"{int(np.quantile(A[:, 0], .05))}-{int(np.quantile(A[:, 0], .95))}", Evals_Challenges_Median=int(np.median(A[:, 2])),
                           Netto_Median=int(np.median(A[:, 1])), Netto_5=int(np.quantile(A[:, 1], .05)), Netto_95=int(np.quantile(A[:, 1], .95)),
                           mind_1_Auszahlung=f"{100 * np.mean(A[:, 0] >= 1):.0f} %", Verlust=f"{100 * np.mean(A[:, 1] < 0):.0f} %"))
    Z = pd.DataFrame(zz); Z.to_csv("nacht/r689_gold_april_mc.csv", index=False); print("\nMONTE-CARLO 12 Monate (3.000 Laeufe):"); print(Z.to_string(index=False))
