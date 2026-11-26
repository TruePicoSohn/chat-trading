# r656b: Vorab nacht/r656_vorab.json. F5 (3 MNQ) + Gold (GNF 1 MGC / ORB 2 MGC): Korrelation, Monte-Carlo normal, LucidFlex. NUR TICKS.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
s39 = open("nacht/r639_f5_kontogroesse.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(s39)
NP = 10000

def maxdd(eq):
    return (np.maximum.accumulate(np.concatenate([np.zeros((eq.shape[0], 1)), eq], axis=1), axis=1)[:, 1:] - eq).max(axis=1)

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    g2 = g["g"]; P = dict(g2["BASIS"], eine=False, bBis=720, limit=600.0); T = g2["kandidaten"](P); TAG, MI = g["TAG"], g["MI"]
    kal = np.array(sorted(set(int(t) for t in np.unique(TAG[MI == 600]) if t >= (pd.Timestamp("2024-11-25") - pd.Timestamp("2000-01-01")).days)))
    f5 = f5_tage(T, 3, kal); f5_sum = np.array([sum(u for u, _ in tg) for tg in f5])
    G = pd.read_csv("nacht/r656_gold_trades.csv"); gk = pd.read_csv("nacht/r656_gold_kalender.csv").tag.values
    MGC = {"GNF": 1, "ORB": 2}; gold_tag = {}
    for sn in MGC:
        X = G[G.strat == sn].set_index("tag"); gold_tag[sn] = (X.pnl_hist * 10 * MGC[sn], X.risk_hist * 10 * MGC[sn], X.pnl_heute * 10 * MGC[sn])
    gem = np.array([d in set(gk) for d in kal]); print(f"F5-Tage {len(kal)}, davon auch Gold-Handelstag {gem.sum()}", flush=True)
    gday = {sn: np.array([float(gold_tag[sn][0].get(d, 0.0)) for d in kal]) for sn in MGC}; grisk = {sn: np.array([float(gold_tag[sn][1].get(d, 0.0)) for d in kal]) for sn in MGC}
    # ---- A Korrelation ----
    print("\nA KORRELATION Tages-P&L (2 gemeinsame Jahre):")
    for sn in MGC:
        both = (f5_sum != 0) & (gday[sn] != 0)
        print(f"  F5 vs. {sn}: alle Tage r = {np.corrcoef(f5_sum, gday[sn])[0, 1]:+.3f} | Tage mit beiden Trades ({both.sum()}) r = {np.corrcoef(f5_sum[both], gday[sn][both])[0, 1]:+.3f} | "
              f"Gold in diesen 2 Jahren: {gday[sn].sum():+,.0f} $ ({(gday[sn] != 0).sum()} Trades); F5: {f5_sum.sum():+,.0f} $")
    # ---- B Monte-Carlo normal ----
    rng = np.random.default_rng(656); n = len(kal)
    st = rng.integers(0, n - 20, size=(NP, 13)); Pj = (st[:, :, None] + np.arange(20)[None, None, :]).reshape(NP, -1)[:, :252]
    gall = pd.read_csv("nacht/r656_gold_kalender.csv").tag.values; ng = len(gall)
    st2 = rng.integers(0, ng - 20, size=(NP, 13)); Pi = (st2[:, :, None] + np.arange(20)[None, None, :]).reshape(NP, -1)[:, :252]
    gheute = {sn: np.array([float(gold_tag[sn][2].get(d, 0.0)) for d in gall]) for sn in MGC}
    def kz(pfad_pnl, name, art):
        eq = np.cumsum(pfad_pnl, axis=1); fin = eq[:, -1]; dd = maxdd(eq)
        return dict(Kombination=name, Bootstrap=art, Median=round(np.median(fin)), P5=round(np.quantile(fin, 0.05)), P95=round(np.quantile(fin, 0.95)), P_Gewinn_pct=round(100 * (fin > 0).mean(), 1),
                    DD_Median=round(np.median(dd)), DD_95=round(np.quantile(dd, 0.95)), Median_durch_DD95=round(np.median(fin) / np.quantile(dd, 0.95), 2))
    zb = [kz(f5_sum[Pj], "F5 allein (3 MNQ)", "gemeinsam 2 J.")]
    for sn in MGC:
        lab = f"{sn} {MGC[sn]} MGC"
        zb += [kz(gday[sn][Pj], f"{lab} allein", "gemeinsam 2 J."), kz(f5_sum[Pj] + gday[sn][Pj], f"F5 + {lab}", "gemeinsam 2 J."),
               kz(gheute[sn][Pi], f"{lab} allein", "Gold 17,7 J. heute-skaliert"), kz(f5_sum[Pj] + gheute[sn][Pi], f"F5 + {lab}", "unabhaengig (Gold 17,7 J.)")]
    B = pd.DataFrame(zb); B.to_csv("nacht/r656_mc_normal.csv", index=False); print("\nB MONTE-CARLO 12 Monate, $ (normales Konto, kein Prop):"); print(B.to_string(index=False))
    # ---- C Lucid ----
    zc = []
    for kn in ("F5 allein", "F5 + GNF 1 MGC", "F5 + ORB 2 MGC"):
        tage = []
        for n_, d in enumerate(kal):
            if kn == "F5 allein": tage.append(list(f5[n_])); continue
            sn = kn.split()[2]; gu, gr = gday[sn][n_], grisk[sn][n_]
            tage.append([(u, rk + gr) for u, rk in f5[n_]] + ([(gu, gr)] if gr > 0 else []))
        for gr_, K in GROESSEN.items():
            if gr_ == "25K": continue
            for pess in (False, True):
                s_ = lauf(tage, K, pess); R = []; rng2 = np.random.default_rng(5)
                for _ in range(3000):
                    seq = []
                    while len(seq) < 252: s0 = rng2.integers(0, len(tage) - 20); seq.extend(tage[s0:s0 + 20])
                    R.append(lauf(seq[:252], K, pess)["netto"])
                R = np.array(R)
                zc.append({"Kombination": kn, "Konto": gr_, "Pruefung": "voller Stop" if pess else "Trade-Ende", "Evals": s_["evals"], "bestanden": s_["bestanden"], "Auszahlungen": s_["ausz"],
                           "Ausz_$": round(s_["ausz_usd"]), "Gebuehren_$": s_["gebuehren"], "NETTO_2J_$": round(s_["netto"]), "MC12_Median": round(float(np.median(R))),
                           "MC12_5%": round(float(np.quantile(R, 0.05))), "MC12_P>0_%": round(100 * float((R > 0).mean()))})
        print(f"C {kn} fertig", flush=True)
    C = pd.DataFrame(zc); C.to_csv("nacht/r656_lucid.csv", index=False); print("\nC LUCIDFLEX (2 gemeinsame Jahre chronologisch + Monte-Carlo 12 Monate):"); print(C.to_string(index=False))
