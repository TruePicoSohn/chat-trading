# r663b: Vorab nacht/r663_vorab.json. F5 (MNQ, Kontrakte nach Verlustgrenze) + Gold GNF mit KORRIGIERTEN Zeiten (k 0,5 alt vs. k 0,75 neu), LucidFlex + Kennzahlen. NUR TICKS.
# Kombinationen festgelegt: 50K 3 MNQ + 1/2 MGC, 100K 4 MNQ + 2/3 MGC, 150K 7 MNQ + 2/3/4 MGC; alle berichtet.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
s39 = open("nacht/r639_f5_kontogroesse.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(s39)
pf = lambda x: x[x > 0].sum() / -x[x < 0].sum()

def kennz(tr, tp):
    x = np.array(tr); eq = np.cumsum(tp); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
    return dict(Trades=len(x), Treffer=round(100 * (x > 0).mean(), 1), PF=round(pf(x), 2), je_Monat=round(x.sum() / (len(tp) / 21)), Rueckgang=round(dd), Sharpe=round(tp.mean() / tp.std() * np.sqrt(252), 2))

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    g2 = g["g"]; P = dict(g2["BASIS"], eine=False, bBis=720, limit=600.0); T = g2["kandidaten"](P); TAG, MI = g["TAG"], g["MI"]
    kal = np.array(sorted(set(int(t) for t in np.unique(TAG[MI == 600]) if t >= (pd.Timestamp("2024-11-25") - pd.Timestamp("2000-01-01")).days)))
    G = pd.read_csv("nacht/r663_gold_trades_korr.csv")
    GS = {s: G[G.strat == s].set_index("tag") for s in ("GNF050", "GNF075")}
    z = []; zk = []
    for gr, mnq, mgcs in (("50K", 3, (1, 2)), ("100K", 4, (2, 3)), ("150K", 7, (2, 3, 4))):
        K = GROESSEN[gr]; f5 = f5_tage(T, mnq, kal); f5_tr = [u for tg in f5 for u, _ in tg]; f5_tag = np.array([sum(u for u, _ in tg) for tg in f5])
        kombis = [("F5 allein", None, 0)] + [(f"F5 + {s} {m} MGC", s, m) for s in ("GNF050", "GNF075") for m in mgcs]
        for kn, s, m in kombis:
            tage = []; g_tag = np.zeros(len(kal)); g_tr = []
            for n_, d in enumerate(kal):
                if s is None: tage.append(list(f5[n_])); continue
                gu = float(GS[s].pnl_hist.get(d, 0.0)) * 10 * m; grk = float(GS[s].risk_hist.get(d, 0.0)) * 10 * m
                tage.append([(u, rk + grk) for u, rk in f5[n_]] + ([(gu, grk)] if grk > 0 else [])); g_tag[n_] = gu
                if grk > 0: g_tr.append(gu)
            zk.append(dict(Konto=gr, Kombination=kn, **kennz(f5_tr + g_tr, f5_tag + g_tag)))
            for pess in (False, True):
                st = lauf(tage, K, pess); R = []; rng = np.random.default_rng(5)
                for _ in range(3000):
                    seq = []
                    while len(seq) < 252: s0 = rng.integers(0, len(tage) - 20); seq.extend(tage[s0:s0 + 20])
                    R.append(lauf(seq[:252], K, pess)["netto"])
                R = np.array(R)
                z.append({"Konto": gr, "Kombination": kn, "Pruefung": "voller Stop" if pess else "Trade-Ende", "Evals": st["evals"], "Auszahlungen": st["ausz"], "NETTO_2J": round(st["netto"]),
                          "MC12_Median": round(float(np.median(R))), "MC12_5%": round(float(np.quantile(R, 0.05))), "MC12_P>0": round(100 * float((R > 0).mean()))})
        print(f"{gr} fertig", flush=True)
    Z = pd.DataFrame(z); Z.to_csv("nacht/r663_lucid.csv", index=False); K_ = pd.DataFrame(zk); K_.to_csv("nacht/r663_kombi_kennzahlen.csv", index=False)
    print("\nKENNZAHLEN (2 J. Ticks 11/2024-11/2026, nach Kosten):"); print(K_.to_string(index=False))
    print("\nLUCIDFLEX:"); print(Z.to_string(index=False))
