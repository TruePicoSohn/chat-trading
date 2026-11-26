# r657: Vorab nacht/r657_vorab.json. F5 skaliert (r639) allein vs. + GNF skaliert, LucidFlex 50K/100K/150K. NUR TICKS.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
s39 = open("nacht/r639_f5_kontogroesse.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(s39)
if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    g2 = g["g"]; P = dict(g2["BASIS"], eine=False, bBis=720, limit=600.0); T = g2["kandidaten"](P); TAG, MI = g["TAG"], g["MI"]
    kal = np.array(sorted(set(int(t) for t in np.unique(TAG[MI == 600]) if t >= (pd.Timestamp("2024-11-25") - pd.Timestamp("2000-01-01")).days)))
    G = pd.read_csv("nacht/r656_gold_trades.csv"); G = G[G.strat == "GNF"].set_index("tag"); z = []
    for gr, K in GROESSEN.items():
        if gr == "25K": continue
        qty = max(1, int(round(3 * K["mll"] / 2000))); mgc = int(round(K["mll"] / 2000)); f5 = f5_tage(T, qty, kal)
        for kn in ("F5 allein", f"F5 + GNF {mgc} MGC"):
            tage = []
            for n_, d in enumerate(kal):
                if kn == "F5 allein": tage.append(list(f5[n_])); continue
                gu = float(G.pnl_hist.get(d, 0.0)) * 10 * mgc; grk = float(G.risk_hist.get(d, 0.0)) * 10 * mgc
                tage.append([(u, rk + grk) for u, rk in f5[n_]] + ([(gu, grk)] if grk > 0 else []))
            for pess in (False, True):
                s_ = lauf(tage, K, pess); R = []; rng = np.random.default_rng(5)
                for _ in range(3000):
                    seq = []
                    while len(seq) < 252: s0 = rng.integers(0, len(tage) - 20); seq.extend(tage[s0:s0 + 20])
                    R.append(lauf(seq[:252], K, pess)["netto"])
                R = np.array(R)
                z.append({"Konto": gr, "MNQ": qty, "Kombination": kn, "Pruefung": "voller Stop" if pess else "Trade-Ende", "Evals": s_["evals"], "geplatzt": s_["platzt"], "Auszahlungen": s_["ausz"],
                          "NETTO_2J_$": round(s_["netto"]), "MC12_Median": round(float(np.median(R))), "MC12_5%": round(float(np.quantile(R, 0.05))), "MC12_P>0_%": round(100 * float((R > 0).mean()))})
        print(f"{gr} fertig", flush=True)
    Z = pd.DataFrame(z); Z.to_csv("nacht/r657_bestes_setup.csv", index=False); print(Z.to_string(index=False))
