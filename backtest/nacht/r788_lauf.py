#!/usr/bin/env python3
# r788: 200 Strategien aus dem Internet auf MNQ (NQ-Minuten), Gold, BTC - genau nach r788_vorab.json. Aufruf: cd backtest/nacht && python3 r788_lauf.py
import sys, re, warnings, time, traceback; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
import r788_katalog as KAT
from r788_lib import *
def pf(x):
    x = np.asarray(x, float); v = -x[x < 0].sum(); return x[x > 0].sum() / v if v > 0 else (np.inf if (x > 0).any() else np.nan)
def lauf_markt(markt):
    t0 = time.time(); M = lade(markt); V = M["voll"]
    VB = Bars(V[["o", "h", "l", "c", "v"]], V.datum.values, np.zeros(len(V), bool), V.datum.values)
    out = []
    for (sid, name, q, art, f) in KAT.K:
        try:
            if art == "D": T = trades(M["tag"], f(M["tag"]), markt)
            elif art == "T": T = KAT.tag_lauf(M, markt, f[0], f[1])
            elif art == "Z": T = trades(VB, f(V), markt)
            else: B = M[{"I5": "m5", "I15": "m15", "I60": "m60"}[art]]; T = trades(B, f(B), markt)
            if T is not None and len(T): T = T.assign(id=sid, markt=markt); out.append(T)
        except Exception as e:
            print(f"FEHLER {markt} {sid}: {type(e).__name__} {e}", flush=True); traceback.print_exc()
    print(f"{markt} fertig in {time.time() - t0:.0f} s", flush=True)
    return pd.concat(out) if out else pd.DataFrame()
if __name__ == "__main__":
    rng = np.random.default_rng(788)
    with Pool(3) as P: R = pd.concat(P.map(lauf_markt, list(MARKT)))
    R.to_parquet(SP + "r788_trades.parquet")
    LOG = []
    def p(*a):
        s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
    proto = open("../journal/LERNPROTOKOLL.md").read().lower()
    rows = []
    for (sid, name, q, art, f) in KAT.K:
        for markt, m in MARKT.items():
            T = R[(R.id == sid) & (R.markt == markt)]
            y = T.datum.dt.year if len(T) else pd.Series(dtype=int); L = T[(y >= m["lern"][0]) & (y <= m["lern"][1])]; P_ = T[(y >= m["pruef"][0]) & (y <= m["pruef"][1])]
            r = dict(id=sid, name=name, quelle=q, art=art, markt=markt, n_L=len(L), pf_L=pf(L.netto), n_P=len(P_), pf_P=pf(P_.netto),
                     schnitt_P=P_.netto.mean() if len(P_) else np.nan, trades_jahr=len(T) / max(1, T.datum.dt.year.nunique()) if len(T) else 0)
            if len(P_) >= 30 and len(L) >= 30:
                g, k = P_.brutto.values, P_.kost.values; ist = (g - k).mean(); cnt = 0; nz = 2000
                for _ in range(4):
                    s = np.where(rng.random((nz // 4, len(g))) < 0.5, 1.0, -1.0); cnt += np.sum((s * g - k).mean(axis=1) >= ist)
                r["p_P"] = (cnt + 1) / (nz + 1)
                # Zufalls-Ersatz fuer die Familienzaehlung (je 20 Zufallsrichtungen: PF > 1,1 in beiden Zeitraeumen?)
                gL, kL = L.brutto.values, L.kost.values; sL = np.where(rng.random((20, len(gL))) < 0.5, 1.0, -1.0); sP = np.where(rng.random((20, len(g))) < 0.5, 1.0, -1.0)
                xL, xP = sL * gL - kL, sP * g - k
                pfL = np.where(xL < 0, -xL, 0).sum(1); pfL = np.where(pfL > 0, np.where(xL > 0, xL, 0).sum(1) / np.maximum(pfL, 1e-12), np.inf)
                pfP = np.where(xP < 0, -xP, 0).sum(1); pfP = np.where(pfP > 0, np.where(xP > 0, xP, 0).sum(1) / np.maximum(pfP, 1e-12), np.inf)
                r["zufall_robust"] = np.mean((pfL > 1.1) & (pfP > 1.1))
            else: r["p_P"] = np.nan; r["zufall_robust"] = np.nan
            woerter = [w for w in re.findall(r"[A-Za-zÄÖÜäöü%][\w%-]{3,}", name) if w[0].isupper() and w.lower() not in ("long", "short", "raus", "tage", "schluss", "immer", "markt", "kreuz", "nach", "sitzungsende")]
            r["im_protokoll"] = any(w.lower() in proto for w in woerter[:2]) if woerter else False
            rows.append(r)
    E = pd.DataFrame(rows); gueltig = E.p_P.notna()
    # Benjamini-Hochberg q = 0,10 ueber alle gueltigen Tests
    pv = E.loc[gueltig, "p_P"].sort_values(); mtest = len(pv); grenze = 0.0
    for i, (ix, v) in enumerate(pv.items(), 1):
        if v <= 0.10 * i / mtest: grenze = v
    E["robust"] = gueltig & (E.pf_L > 1.1) & (E.pf_P > 1.1)
    E["bestanden"] = gueltig & (E.pf_L > 1.2) & (E.pf_P > 1.2) & (E.p_P <= grenze) & (grenze > 0)
    E.to_csv("r788_ergebnisse.csv", index=False)
    p(f"r788 - 200 Strategien aus dem Internet x 3 Maerkte (MNQ = NQ-Minuten 2010-26, Gold 2013-26, BTC 2017-26). Gueltige Tests (>= 30 Trades je Zeitraum): {gueltig.sum()} von {len(E)}")
    p(f"Strategie-Namen mit Treffer im Lernprotokoll (Indikator schon einmal erwaehnt): {E.drop_duplicates('id').im_protokoll.sum()} von 200 - der Rest ist dem Namen nach neu")
    p(f"Benjamini-Hochberg-Grenze (q 0,10): p <= {grenze:.5f}")
    for markt in MARKT:
        e = E[(E.markt == markt) & gueltig]; erw = e.zufall_robust.sum()
        p(f"\n=== {markt}: gueltig {len(e)} | robust (PF > 1,1 Lernen UND Pruefen) {int(e.robust.sum())} | bei Zufallsrichtung erwartet {erw:.1f} | BESTANDEN {int(e.bestanden.sum())}")
        for art in ("D", "T", "Z", "I5", "I15", "I60"):
            a = e[e.art == art]
            if len(a): p(f"    {art:4s}: gueltig {len(a):3d} | Pruef-PF Median {a.pf_P.median():.2f} | PF > 1 im Pruefen {int((a.pf_P > 1).sum())} | robust {int(a.robust.sum())} (Zufall {a.zufall_robust.sum():.1f})")
        top = e.sort_values("pf_P", ascending=False).head(8)
        for _, r in top.iterrows():
            p(f"    {r.id:5s} {r['name'][:58]:58s} L n={r.n_L:5d} PF {r.pf_L:.2f} | P n={r.n_P:5d} PF {r.pf_P:.2f} p {r.p_P:.4f}{'  <- BESTANDEN' if r.bestanden else ''}")
    B_ = E[E.bestanden]
    p(f"\n=============== ERGEBNIS r788: {len(B_)} von {gueltig.sum()} Tests bestanden" + (":" if len(B_) else ""))
    for _, r in B_.iterrows(): p(f"  {r.markt} {r.id} {r['name']} | Lernen PF {r.pf_L:.2f} (n {r.n_L}) | Pruefen PF {r.pf_P:.2f} (n {r.n_P}) p {r.p_P:.4f} | {r.trades_jahr:.0f} Trades/Jahr")
    open("r788_log.txt", "w").write("\n".join(LOG) + "\n")
