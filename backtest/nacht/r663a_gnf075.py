# r663a: Vorab nacht/r663_vorab.json. GNF k 0,5 vs. 0,75 mit KORRIGIERTEN Zeiten: Kennzahlen, Vantage-Fills gefiltert, Monte-Carlo mit Lots, Tagesreihen fuer F5-Kombination. NUR TICKS.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read())
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("pf_ = lambda"):s50.rindex('if __name__ == "__main__":')])
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"; NP = 10000

def maxdd(eq):
    return (np.maximum.accumulate(np.concatenate([np.zeros((eq.shape[0], 1)), eq], axis=1), axis=1)[:, 1:] - eq).max(axis=1)

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, [20 * 3600, 30000, 59100, 60900]); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    a, k20, e, x, atrv = T.a.values, T.k72000.values, T.k30000.values, T.k59100.values, T.ATRv.values; nT = len(T); jahr = JAHR_TAG[T.d.values]
    ok = (k20 >= a) & (e > k20) & (x > e) & np.isfinite(atrv) & (atrv > 0); r = np.where(ok, MC[np.maximum(e - 1, 0)] - MO[np.maximum(k20, 0)], 0.0); q = np.abs(r) / np.where(ok, atrv, np.inf)
    ATR_HEUTE = float(atrv[-1]); sp_ent = (AO[e] - BO[e]).astype(float); sp26 = float(np.median(sp_ent[(jahr == 2026) & ok]))
    print(f"ATR heute {ATR_HEUTE:.1f} $/oz, Median-Spread 08:20 2026 {sp26:.2f}", flush=True)
    G = {}; zk = []
    for kk in (0.5, 0.75):
        i = np.flatnonzero(ok & (q > kk)); sd = np.sign(r[i]).astype(np.int64)
        g = handel(e[i].astype(np.int64), x[i].astype(np.int64), sd, 0.5 * atrv[i], MO, MH, ML); G[kk] = (i, g)
        n = g - 0.42; usd = 10 * n; eq = np.cumsum(usd); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max(); ser = cur = 0
        for v in n: cur = cur + 1 if v < 0 else 0; ser = max(ser, cur)
        j = jahr[i]; bl = blk(j, n)
        zk.append({"k": kk, "Trades": len(i), "je_Jahr": round(len(i) / 17.7, 1), "Treffer_%": round(100 * (n > 0).mean()), "PF": round(pf_(n), 2),
                   "PF_Bloecke": [round(pf_(n[(j >= a0) & (j <= b0)]), 2) for _, a0, b0 in BLOECKE], "$_Bloecke_01Lot": [round(10 * b) for b in bl],
                   "Summe_01Lot": round(usd.sum()), "Rueckgang_01Lot": round(dd), "Verlustserie": ser})
        print(f"\nk {kk}: je Jahr $ (0,1 Lot, MGC-Kosten):", {int(y): round(float(usd[j == y].sum())) for y in range(2009, 2027)})
    print("\nKENNZAHLEN (korrigierte Zeiten, 2009-03..2026-11, je 0,1 Lot = 1 MGC, Kosten 0,42 $/oz):"); print(pd.DataFrame(zk).to_string(index=False))
    # Vantage-Fills des Nutzers gefiltert
    V = pd.read_csv("nacht/r661_vantage_tester_trades.csv"); V["tag"] = pd.to_datetime(V.tag)
    qmap = pd.Series(q, index=pd.to_datetime(T.d.values + int(d0), unit="D", origin="2000-01-01")); V["q"] = V.tag.map(qmap)
    for kk in (0.5, 0.75):
        X = V[V.q > kk]; print(f"Vantage-Test des Nutzers, nur Tage mit |Nacht| > {kk} ATR: {len(X)} Trades, PF {pf_(X.gewinn.values):.2f}, Summe {X.gewinn.sum():+,.0f} $, Treffer {100 * (X.gewinn > 0).mean():.0f} %, "
              f"je Jahr {X.groupby(X.tag.dt.year).gewinn.sum().round(0).to_dict()}")
    print(f"  (ohne Treffer in der Zuordnung: {V.q.isna().sum()})")
    # Monte-Carlo mit Lots (wie r655, auf heutige Schwankung skaliert)
    rng = np.random.default_rng(663)
    def pf_ade(nn):
        st = rng.integers(0, nT - 20, size=(NP, nn // 20 + 1)); return (st[:, :, None] + np.arange(20)[None, None, :]).reshape(NP, -1)[:, :nn]
    P12, P36 = pf_ade(252), pf_ade(756); zm = []; zr = []; zl = []
    for kk in (0.5, 0.75):
        i, g = G[kk]
        for kn, kost in (("CFD", sp26 + 0.2), ("MGC", 0.42)):
            pnl = g / atrv[i] * ATR_HEUTE - kost; stop = 0.5 * ATR_HEUTE; tag_pnl = np.zeros(nT); tag_pnl[i] = pnl
            for hn, P in (("12 Mon", P12), ("36 Mon", P36)):
                eqm = np.cumsum(tag_pnl[P] * 10, axis=1); fin = eqm[:, -1]; ddm = maxdd(eqm)
                zm.append(dict(k=kk, Kosten=kn, Horizont=hn, Median=round(np.median(fin)), P5=round(np.quantile(fin, 0.05)), P95=round(np.quantile(fin, 0.95)), P_Gewinn=round(100 * (fin > 0).mean()),
                               DD_Median=round(np.median(ddm)), DD_95=round(np.quantile(ddm, 0.95))))
                if hn == "12 Mon" and kn == "CFD":
                    for konto in (10000, 25000, 50000, 100000):
                        zl.append(dict(k=kk, Konto=konto, Lots_DD95_10pct=np.floor(0.10 * konto / np.quantile(ddm, 0.95) * 0.1 * 100) / 100,
                                       Lots_DD95_20pct=np.floor(0.20 * konto / np.quantile(ddm, 0.95) * 0.1 * 100) / 100))
            if kn == "CFD":
                for rp in (0.005, 0.01, 0.02):
                    eqv = np.full(NP, 100000.0); peak = eqv.copy(); dd = np.zeros(NP); tag_has = np.zeros(nT, bool); tag_has[i] = True
                    for c in range(252):
                        idx = P12[:, c]; lots = np.floor(eqv * rp / ((stop + kost) * 100) * 100) / 100
                        eqv = eqv + np.where(tag_has[idx], lots * 100 * tag_pnl[idx], 0.0); peak = np.maximum(peak, eqv); dd = np.maximum(dd, (peak - eqv) / peak)
                    ret = eqv / 100000 - 1
                    zr.append(dict(k=kk, Risiko_pct=100 * rp, Rendite_Median=round(100 * np.median(ret), 1), Rendite_P5=round(100 * np.quantile(ret, 0.05), 1), P_Gewinn=round(100 * (ret > 0).mean()),
                                   DD_95=round(100 * np.quantile(dd, 0.95), 1), P_DD20=round(100 * (dd >= 0.2).mean())))
    print("\nMONTE-CARLO feste Lots ($ je 0,1 Lot, heutige Schwankung):"); print(pd.DataFrame(zm).to_string(index=False))
    print("\nRISIKO-% (100K, CFD, 12 Monate):"); print(pd.DataFrame(zr).to_string(index=False))
    print("\nLOTS fuer 95-%-Rueckgang <= 10 % / 20 % (CFD, 12 Monate):"); print(pd.DataFrame(zl).to_string(index=False))
    # Tagesreihen fuer die F5-Kombination
    zt = []
    for kk, nm in ((0.5, "GNF050"), (0.75, "GNF075")):
        i, g = G[kk]
        for ii, gg in zip(i, g):
            zt.append(dict(tag=int(T.d.values[ii]) + int(d0), strat=nm, pnl_hist=gg - 0.42, risk_hist=0.5 * atrv[ii] + 0.42, pnl_heute=gg / atrv[ii] * ATR_HEUTE - 0.42, risk_heute=0.5 * ATR_HEUTE + 0.42))
    pd.DataFrame(zt).to_csv("nacht/r663_gold_trades_korr.csv", index=False); pd.DataFrame({"tag": T.d.values + int(d0)}).to_csv("nacht/r663_gold_kalender_korr.csv", index=False)
    pd.DataFrame(zk).to_csv("nacht/r663_kennzahlen.csv", index=False); pd.DataFrame(zm).to_csv("nacht/r663_mc.csv", index=False)
