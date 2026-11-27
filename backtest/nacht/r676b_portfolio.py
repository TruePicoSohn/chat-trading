# r676 Teil 4: Vorab nacht/r676_vorab.json (Commit 2a5ba9e). Vorwochen-Ausbruch (W-A 0,5 ATR / 2R aus r675) neben den bestehenden Bots:
# (a) Korrelation der Tagesergebnisse (W-A MNQ vs. F5/V2 2021-26, W-A Gold vs. GNF 2009-26, W-A der 4 Maerkte), (b) LucidFlex wie r639/r669 in der Tick-Zeit.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read())
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("pf_ = lambda"):s50.rindex('if __name__ == "__main__":')])
m75 = {"__name__": "modul"}; exec(open("nacht/r675_htf_niveaus.py").read().rsplit('if __name__ == "__main__":', 1)[0], m75)
TAG0 = pd.Timestamp("2000-01-01")
def tagnr(d):
    x = (pd.to_datetime(d) - TAG0) // pd.Timedelta("1D"); return x.to_numpy() if hasattr(x, "to_numpy") else int(x)

def wa(markt, D=None):
    """W-A 0,5/2R-Trades aus r675 mit Risiko (Stop + Kosten) je Trade, in Markteinheiten."""
    E = pd.read_parquet(f"nacht/r675_ev_{markt}.parquet"); E = E[(E.niveau == "W") & (E.setup == "A") & (E.stop == 0.5) & (E.ziel == 2.0)].copy()
    E["net"] = np.where(E.d > 0, E.L, E.S); E["tag"] = tagnr(E.datum)
    if D is not None:
        S, _ = m75["sitzungen"](D, markt); atr_ = pd.Series(S.ATR.values, index=tagnr(S.datum)); E["risiko"] = 0.5 * E.tag.map(atr_).values + D["kost"]
    return E

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
    # ---------- GNF 0,75 (wie r669) und W-A Gold
    zeiten = [72000, 30000, 59100, 60900]
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, zeiten); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    atrv = T.ATRv.values; a = T.a.values; k0, k1, kx = T.k72000.values, T.k30000.values, T.k59100.values
    r = np.where((k0 > a) & (k1 > k0), MC[np.maximum(k1 - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
    ok = (k1 > a) & (kx > k1) & np.isfinite(atrv) & np.isfinite(r) & (np.abs(r) > 0.75 * atrv); i = np.flatnonzero(ok)
    pnl = np.zeros(len(T)); risk = np.zeros(len(T))
    pnl[i] = handel(k1[i].astype(np.int64), kx[i].astype(np.int64), np.sign(r[i]).astype(np.int64), np.nan_to_num(atrv[i]) * 0.5, MO, MH, ML) - 0.42; risk[i] = 0.5 * atrv[i] + 0.42
    GNF = pd.Series(pnl[i], index=T.d.values[i] + d0)
    Dg = dict(MO=MO, MH=MH, ML=ML, MC=MC, TSR=TSR, DAYR=DAYR, d0=int(d0), bar=5, kost=0.42, rel=False, tick=0.10)
    WAg = wa("GOLD", Dg); del Dg
    Dm = m75["lade"]("MNQ"); WAm = wa("MNQ", Dm); del Dm
    WAb, WAe = wa("BTC"), wa("ETH")
    # ---------- F5 / V2 auf MNQ-Minuten 2021-26 (r667-Motor)
    m67 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m67)
    Dmin = m67["lade"]("daten/mnq_1m_db.parquet")
    F5y, _ = m67["tagesreihe"](Dmin, m67["F5"], (2021, 2026), False); V2y, _ = m67["tagesreihe"](Dmin, dict(m67["F5"], aRange=True, aZiel=2.0), (2021, 2026), False)
    # ---------- Korrelationen (Tage mit Handel in mindestens einer Reihe; sonst 0)
    def reihe(s): return s.groupby(level=0).sum()
    R = {"W-A MNQ": reihe(WAm.set_index("tag").net), "W-A Gold": reihe(WAg.set_index("tag").net), "W-A BTC": reihe(WAb.set_index("tag").net), "W-A ETH": reihe(WAe.set_index("tag").net),
         "F5 MNQ": F5y[F5y != 0], "V2 MNQ": V2y[V2y != 0], "GNF Gold": reihe(GNF)}
    def korr(x, y, von, bis):
        idx = sorted(set(R[x].index) | set(R[y].index)); idx = [t for t in idx if von <= t <= bis]
        a_, b_ = R[x].reindex(idx, fill_value=0.0), R[y].reindex(idx, fill_value=0.0); beide = ((a_ != 0) & (b_ != 0)).sum()
        return round(float(np.corrcoef(a_, b_)[0, 1]), 3), int(beide)
    t21, t26, t09, t18 = tagnr("2021-01-01"), tagnr("2026-11-30"), tagnr("2009-01-01"), tagnr("2018-01-01")
    print("KORRELATION der Tagesergebnisse (Tage mit Handel in einer der beiden Reihen; in Klammern: Tage mit Handel in beiden):")
    for x, y, v, b in (("W-A MNQ", "F5 MNQ", t21, t26), ("W-A MNQ", "V2 MNQ", t21, t26), ("W-A Gold", "GNF Gold", t09, t26), ("W-A MNQ", "W-A Gold", t21, t26),
                       ("W-A Gold", "W-A BTC", t18, t26), ("W-A BTC", "W-A ETH", t18, t26), ("W-A MNQ", "W-A BTC", t21, t26), ("GNF Gold", "F5 MNQ", t21, t26)):
        c, n = korr(x, y, v, b); print(f"  {x} ~ {y}: {c:+.3f} ({n})")
    # ---------- LucidFlex (wie r669)
    m6 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r666_f5_neue_erkenntnisse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m6)
    m39 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r639_f5_kontogroesse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m39)
    KAL = m6["KAL"]; f5_tage, lauf, GR = m39["f5_tage"], m39["lauf"], m39["GROESSEN"]; V2 = m6["kandidaten2"](m6["P5"], a_rangestop=2.0)
    pos = {int(t): n for n, t in enumerate(T.d.values + d0)}
    wam = {t: list(zip(g.net * 2.0, g.risiko * 2.0)) for t, g in WAm.groupby("tag")}; wag = {t: list(zip(g.net * 10.0, g.risiko * 10.0)) for t, g in WAg.groupby("tag")}
    def tage(mnq, mgc, wa_mnq, wa_mgc):
        M = f5_tage(V2, mnq, KAL); out = []
        for n_, d in enumerate(KAL):
            L = list(M[n_]); q = pos.get(int(d))
            if q is not None and ok[q]: L.append((pnl[q] * 10 * mgc, risk[q] * 10 * mgc))
            L += [(u * wa_mnq, rk * wa_mnq) for u, rk in wam.get(int(d), [])] + [(u * wa_mgc, rk * wa_mgc) for u, rk in wag.get(int(d), [])]
            out.append(L)
        return out
    SET = [("150K", 7, 2, 0, 0, "Basis V2 7 + GNF 2"), ("150K", 7, 2, 2, 0, "+ W-A 2 MNQ"), ("150K", 7, 2, 0, 2, "+ W-A 2 MGC"), ("150K", 7, 2, 2, 2, "+ W-A 2 MNQ + 2 MGC"),
           ("50K", 3, 1, 0, 0, "Basis V2 3 + GNF 1"), ("50K", 3, 1, 1, 1, "+ W-A 1 MNQ + 1 MGC")]
    zz = []
    for gr, mnq, mgc, wm, wg, nm in SET:
        tg = tage(mnq, mgc, wm, wg); jahr_tage = len(KAL) / 252
        for pess in (True, False):
            st = lauf(tg, GR[gr], pess); tag_usd = np.array([sum(u for u, _ in L) for L in tg])
            zz.append(dict(Konto=gr, Setup=nm, Pruefung="voller Stop" if pess else "Trade-Ende", Netto=round(st["netto"]), Auszahlungen=st["ausz"],
                           Ausgezahlt=round(st["ausz_usd"]), Evals=st["evals"], geplatzt=st["platzt"], Summe_Trades=round(tag_usd.sum()),
                           Sharpe=round(tag_usd.mean() / tag_usd.std() * np.sqrt(252), 2), Rueckgang=round(float((np.cumsum(tag_usd) - np.maximum.accumulate(np.cumsum(tag_usd))).min()))))
    Z = pd.DataFrame(zz); Z.to_csv("nacht/r676_teil4_lucid.csv", index=False)
    print(f"\nLUCIDFLEX Tick-Zeit {TAG0 + pd.Timedelta(days=int(KAL[0]))}..{TAG0 + pd.Timedelta(days=int(KAL[-1]))} ({len(KAL)} Handelstage):"); print(Z.to_string(index=False))
    print(f"\nW-A in der Tick-Zeit: MNQ {int(WAm.tag.isin(KAL).sum())} Trades, Summe {WAm[WAm.tag.isin(KAL)].net.sum() * 2:+.0f} $ je MNQ; "
          f"Gold {int(WAg.tag.isin(KAL).sum())} Trades, Summe {WAg[WAg.tag.isin(KAL)].net.sum() * 10:+.0f} $ je MGC")
