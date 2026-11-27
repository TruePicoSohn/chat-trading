# r668b: Vorab nacht/r668b_vorab.json (Commit 91e2e92). Gold-Kandidaten G1-G3 (06:00-09:30 -> 09:30) mit GNF-0,75 (2009-26) und mit F5/V2 + GNF auf Lucid 150K. NUR TICKS.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read())
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("pf_ = lambda"):s50.rindex('if __name__ == "__main__":')])
KOST = 0.42

if __name__ == "__main__":
    pd.set_option("display.width", 250)
    zeiten = [72000, 21600, 30000, 34200, 48600, 59100, 60900]
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, zeiten); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    jahr = JAHR_TAG[T.d.values]; atrv = T.ATRv.values; a = T.a.values; nT = len(T); TAGABS = T.d.values + d0
    def regel(s0, s1, x, k, st, gew, risk_atr):
        k0, k1, kx = T[f"k{s0}"].values, T[f"k{s1}"].values, T[f"k{x}"].values
        r = np.where((k0 > a) & (k1 > k0), MC[np.maximum(k1 - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
        ok = (k1 > a) & (kx > k1) & np.isfinite(atrv) & np.isfinite(r) & (np.abs(r) > k * gew * atrv); i = np.flatnonzero(ok)
        pnl = np.zeros(nT); risk = np.zeros(nT)
        pnl[i] = handel(k1[i].astype(np.int64), kx[i].astype(np.int64), np.sign(r[i]).astype(np.int64), np.nan_to_num(atrv[i]) * st, MO, MH, ML) - KOST
        risk[i] = risk_atr * atrv[i] + KOST; return pnl, risk, ok
    w = np.sqrt(3.5 / 23.0)
    R = {"GNF": regel(72000, 30000, 59100, 0.75, 0.5, 1.0, 0.5), "G1": regel(21600, 34200, 59100, 1.5, 0.5, w, 0.5),
         "G2": regel(21600, 34200, 59100, 1.5, 0.0, w, 1.0), "G3": regel(21600, 34200, 48600, 1.5, 0.0, w, 1.0)}
    sh = lambda y: y.mean() / y.std() * np.sqrt(252); dd = lambda y: (np.maximum.accumulate(np.r_[0, np.cumsum(y)])[1:] - np.cumsum(y)).max()
    print("(1) GOLD 2009-2026, je 1 MGC ($):")
    for nm, (p, rk, ok) in R.items():
        y = p * 10; print(f"  {nm}: N {ok.sum()}, PF {pf_(p[ok]):.2f}, Sharpe {sh(y):.2f}, Summe {y.sum():+.0f} $, Rueckgang {dd(y):.0f} $, Bloecke {[round(b) for b in blk(jahr, y)]}")
    g = R["GNF"][0] * 10; urteil_a = {}
    for nm in ("G1", "G2", "G3"):
        c = R[nm][0] * 10; s = g + c; bl = blk(jahr, s)
        urteil_a[nm] = sh(s) > sh(g) and sum(b > 0 for b in bl) >= 4
        print(f"  GNF + {nm}: Sharpe {sh(s):.2f} (GNF allein {sh(g):.2f}), Korrelation {np.corrcoef(g, c)[0, 1]:+.2f}, Summe {s.sum():+.0f} $, Rueckgang {dd(s):.0f} $ "
              f"(GNF {dd(g):.0f}), Bloecke {[round(b) for b in bl]} -> (a) {'erfuellt' if urteil_a[nm] else 'NICHT erfuellt'}")
        jj = pd.Series(s).groupby(jahr).sum(); jg = pd.Series(g).groupby(jahr).sum(); print(f"     Jahre im Plus: GNF {int((jg > 0).sum())}/{len(jg)}, GNF+{nm} {int((jj > 0).sum())}/{len(jj)}")
    # (2) Lucid 150K in der Tick-Zeit
    m6 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r666_f5_neue_erkenntnisse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m6)
    m39 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r639_f5_kontogroesse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m39)
    KAL = m6["KAL"]; f5_tage, lauf, K = m39["f5_tage"], m39["lauf"], m39["GROESSEN"]["150K"]
    MNQ = {"F5": f5_tage(m6["kandidaten2"](m6["P5"]), 7, KAL), "V2": f5_tage(m6["kandidaten2"](m6["P5"], a_rangestop=2.0), 7, KAL)}
    pos = {int(t): n for n, t in enumerate(TAGABS)}
    for nm in ("GNF", "G1"):
        p, rk, ok = R[nm]; sel = [pos[d] for d in KAL if d in pos and ok[pos[d]]]
        print(f"  Tick-Zeit {nm}: {len(sel)} Trades, PF {pf_(p[sel]):.2f}, je 1 MGC {10 * p[sel].sum():+.0f} $")
    def tage(mnq, extra):
        out = []
        for n_, d in enumerate(KAL):
            L = list(MNQ[mnq][n_]); q = pos.get(int(d))
            for nm, m in extra:
                if q is not None and R[nm][2][q]: L.append((R[nm][0][q] * 10 * m, R[nm][1][q] * 10 * m))
            out.append(L)
        return out
    print("\n(2) LucidFlex 150K, Tick-Zeit (Monte-Carlo 3.000 x 12 Monate, 20-Tage-Bloecke):")
    KOMBI = [("F5 + GNF 2 (bisher)", "F5", [("GNF", 2)]), ("F5 + GNF 2 + G1 1", "F5", [("GNF", 2), ("G1", 1)]), ("F5 + GNF 2 + G1 2", "F5", [("GNF", 2), ("G1", 2)]),
             ("F5 + GNF 2 + G2 1", "F5", [("GNF", 2), ("G2", 1)]), ("F5 + GNF 2 + G3 1", "F5", [("GNF", 2), ("G3", 1)]),
             ("V2 + GNF 2", "V2", [("GNF", 2)]), ("V2 + GNF 2 + G1 1", "V2", [("GNF", 2), ("G1", 1)]), ("V2 + GNF 2 + G1 2", "V2", [("GNF", 2), ("G1", 2)])]
    erg = {}
    for kn, mnq, ex in KOMBI:
        tg = tage(mnq, ex); ts = np.array([sum(u for u, _ in x) for x in tg]); row = dict(Kombination=kn, Summe=round(ts.sum()), Sharpe=round(sh(ts), 2), Rueckgang=round(dd(ts)))
        for pess in (False, True):
            s = lauf(tg, K, pess); rng = np.random.default_rng(5); Rr = []
            for _ in range(3000):
                seq = []
                while len(seq) < 252: s0 = rng.integers(0, len(tg) - 20); seq.extend(tg[s0:s0 + 20])
                Rr.append(lauf(seq[:252], K, pess)["netto"])
            Rr = np.array(Rr); tag_ = "vS" if pess else "TE"
            row |= {f"echt_{tag_}": round(s["netto"]), f"geplatzt_{tag_}": s["platzt"], f"MC_Median_{tag_}": round(np.median(Rr)), f"P_plus_{tag_}": round(100 * np.mean(Rr > 0)),
                    f"P5_{tag_}": round(np.quantile(Rr, 0.05))}
        erg[kn] = row
    E = pd.DataFrame(erg.values()); print(E.to_string(index=False)); E.to_csv("nacht/r668b_lucid.csv", index=False)
    print("\nURTEIL (je Kandidat, gegen 'F5 + GNF 2 (bisher)', voller Stop):")
    b = erg["F5 + GNF 2 (bisher)"]
    for nm in ("G1", "G2", "G3"):
        rr = erg[f"F5 + GNF 2 + {nm} 1"]; ok_b = rr["MC_Median_vS"] >= b["MC_Median_vS"] and rr["P_plus_vS"] >= b["P_plus_vS"]
        print(f"  {nm}: (a) {urteil_a[nm]} | (b) Median {rr['MC_Median_vS']} vs. {b['MC_Median_vS']}, P(>0) {rr['P_plus_vS']} vs. {b['P_plus_vS']} -> {ok_b} "
              f"=> {'NEUER BAUSTEIN (empfohlen)' if urteil_a[nm] and ok_b else 'nicht empfohlen'}")
