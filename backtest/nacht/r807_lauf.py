#!/usr/bin/env python3
# r807: ~2.100 Indikator-/Strategie-Varianten auf MNQ, Ziel >= 3 Trades/Tag mit PF >= 1,3 (Vorab r807_vorab.json, Commit ed6dff1).
# Motor, Zufallstests und Daten wie r801 (Lernen 2010-2017, Pruefen 2018-2026), Kosten 1,74 Pkt. Aufruf: cd backtest/nacht && python3 r807_lauf.py
import sys, time, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
import r788_lib as L8
import r795_katalog as K5
import r801_katalog as KAT
from r801_lauf import motor, zufallszeit, pf
KOST = 1.74; (L0, L1), (P0, P1) = (2010, 2017), (2018, 2026)
S_ = pd.Series
def pv(a): a = np.asarray(a, float); return np.r_[np.nan, a[:-1]]
def kreuz(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float) * np.ones(len(a)); pa, pb = pv(a), pv(b)
    return (a > b) & (pa <= pb), (a < b) & (pa >= pb)
def hoch_durch(a, lv): a = np.asarray(a, float); return (a > lv) & (pv(a) <= lv)
def tief_durch(a, lv): a = np.asarray(a, float); return (a < lv) & (pv(a) >= lv)
def flip(s): s = np.asarray(s, float); return (s > 0) & (pv(s) <= 0), (s < 0) & (pv(s) >= 0)
def ereignis(x): x = np.asarray(x, bool); return x & ~np.r_[False, x[:-1]]

def signale(X):
    """66 Grundsignale: Name -> (L, S) bullisches / baerisches Ereignis zum Kerzenschluss."""
    B = K5.Bx(X); c = X.C; H, Lw = X.H, X.L_; o, h, l, cc = X.o, X.h, X.l, X.c; Z = {}
    for a, b in ((5, 20), (9, 21), (20, 50), (50, 200)): Z[f"EMA{a}x{b}"] = kreuz(L8.ema(c, a), L8.ema(c, b))
    for n in (10, 20, 50): Z[f"KursxEMA{n}"] = kreuz(c, L8.ema(c, n))
    for a, b, s in ((12, 26, 9), (5, 35, 5)): m, sg = L8.macd(c, a, b, s); Z[f"MACD{a}/{b}/{s}xSig"] = kreuz(m, sg)
    Z["MACDx0"] = kreuz(L8.macd(c)[0], 0)
    for n, lo, hi in ((2, 10, 90), (7, 25, 75), (14, 30, 70)): r = L8.rsi(c, n); Z[f"RSI{n}-Umkehr{lo}/{hi}"] = (hoch_durch(r, lo), tief_durch(r, hi))
    r = L8.rsi(c, 14); Z["RSI14x50"] = kreuz(r, 50); Z["RSI14-Schub70/30"] = (hoch_durch(r, 70), tief_durch(r, 30))
    K, Dd = L8.stoch(B, 14, 3); ku, kd = kreuz(K, Dd)
    Z["StochKxD-Extrem"] = (ku & (K.values < 20), kd & (K.values > 80)); Z["StochKxD"] = (ku, kd); Z["Stoch20/80"] = (hoch_durch(K, 20), tief_durch(K, 80))
    ci = L8.cci(B, 20); Z["CCI-Schub100"] = (hoch_durch(ci, 100), tief_durch(ci, -100)); Z["CCI-Umkehr100"] = (hoch_durch(ci, -100), tief_durch(ci, 100))
    w = L8.willr(B, 14); Z["WR-80/-20"] = (hoch_durch(w, -80), tief_durch(w, -20))
    for k in (1.5, 2.0, 2.5): lo_, _, hi_ = L8.bb(c, 20, k); Z[f"BB{k}-Ausbruch"] = (hoch_durch(c, hi_.values), tief_durch(c, lo_.values))
    lo_, _, hi_ = L8.kelt(B, 20, 1.5); Z["Keltner-Ausbruch"] = (hoch_durch(c, hi_.values), tief_durch(c, lo_.values))
    for n in (10, 20, 40):
        Z[f"Donchian{n}"] = (ereignis(cc > L8.hh(H, n).shift(1).values), ereignis(cc < L8.ll(Lw, n).shift(1).values))
    Z["KursxVWAP"] = kreuz(cc, X.vwap)
    for k in (1, 2): Z[f"VWAP{k}SD-Ausbruch"] = (hoch_durch(cc, X.vwap + k * X.vsd), tief_durch(cc, X.vwap - k * X.vsd))
    for m in (3, 2): Z[f"Supertrend10/{m}"] = flip(L8.supertrend(B, 10, m))
    Z["PSAR"] = flip(L8.psar(B))
    pdi, ndi, adx = L8.dmi(B, 14); Z["DMI"] = kreuz(pdi, ndi)
    u, d = kreuz(c, L8.ema(c, 20)); Z["ADX25+KursxEMA20"] = (u & (adx.values > 25), d & (adx.values > 25))
    au, ad = L8.aroon(B, 25); Z["Aroon"] = kreuz(au, ad)
    Z["HeikinAshi"] = flip(L8.heikin(B))
    zz = L8.z(c, 20); Z["Z20-Schub2"] = (hoch_durch(zz, 2), tief_durch(zz, -2)); Z["Z20-Umkehr2"] = (hoch_durch(zz, -2), tief_durch(zz, 2))
    Z["ROC10x0"] = kreuz(c.pct_change(10), 0)
    t, ts = L8.trix(c); Z["TRIX"] = kreuz(t, ts)
    hu = L8.hull(c, 20); Z["Hull20-Steigung"] = flip(hu - hu.shift(1))
    vp, vm = L8.vortex(B, 14); Z["Vortex"] = kreuz(vp, vm)
    Z["AOx0"] = kreuz(L8.ao(B), 0)
    Z["KursxKAMA"] = kreuz(cc, L8.kama(c))
    f = L8.fisher(B, 10); Z["Fisher"] = kreuz(f, f.shift(1))
    lg = L8.laguerre(c, 0.5); Z["Laguerre0.2/0.8"] = (hoch_durch(lg, 0.2), tief_durch(lg, 0.8))
    mf = L8.mfi(B, 14); Z["MFI20/80"] = (hoch_durch(mf, 20), tief_durch(mf, 80))
    uo = L8.ultimate(B); Z["Ultimate30/70"] = (hoch_durch(uo, 30), tief_durch(uo, 70))
    Z["CMFx0"] = kreuz(L8.cmf(B, 20), 0)
    ob = L8.obv(B); Z["OBVxEMA20"] = kreuz(ob, L8.ema(ob, 20))
    tk = (L8.hh(H, 9) + L8.ll(Lw, 9)) / 2; kj = (L8.hh(H, 26) + L8.ll(Lw, 26)) / 2; Z["Ichimoku-TK"] = kreuz(tk, kj)
    Z["KursxSMA200"] = kreuz(c, L8.sma(c, 200))
    k1, k2 = L8.kst(c); Z["KST"] = kreuz(k1, k2)
    for N in (30, 60):
        orH = S_(np.where(X.te <= N, h, -np.inf)).groupby(X.day).transform("max").values; orL = S_(np.where(X.te <= N, l, np.inf)).groupby(X.day).transform("min").values
        nach = X.te > N; Z[f"OR{N}-Ausbruch"] = (hoch_durch(cc, orH) & nach, tief_durch(cc, orL) & nach)
    Z["Tageshoch/-tief"] = ((cc > X.dHp) & (pv(cc) <= pv(X.dHp)) & (X.te > 30), (cc < X.dLp) & (pv(cc) >= pv(X.dLp)) & (X.te > 30))
    h1, l1, h2, l2 = pv(h), pv(l), np.r_[np.nan, np.nan, h[:-2]], np.r_[np.nan, np.nan, l[:-2]]; ins = (h1 <= h2) & (l1 >= l2)
    Z["InsideBar-Ausbruch"] = (ins & (cc > h2), ins & (cc < l2))
    c1, c2, c3 = pv(cc), np.r_[np.nan, np.nan, cc[:-2]], np.r_[np.nan, np.nan, np.nan, cc[:-3]]
    Z["3Kerzen"] = (ereignis((cc > c1) & (c1 > c2) & (c2 > c3)), ereignis((cc < c1) & (c1 < c2) & (c2 < c3)))
    big = (h - l) > 2 * X.batr; Z["GrosseKerze"] = (big & (cc > o), big & (cc < o))
    o1 = pv(o); Z["Engulfing"] = ((cc > o) & (c1 < o1) & (cc >= o1) & (o <= c1), (cc < o) & (c1 > o1) & (cc <= o1) & (o >= c1))
    Z["Regression20-Steigung"] = flip(L8.linslope(c, 20))
    Z["Vortageshoch/-tief"] = (hoch_durch(cc, X.pH), tief_durch(cc, X.pL))
    Z["Globexhoch/-tief"] = (hoch_durch(cc, X.onH), tief_durch(cc, X.onL))
    Z["KursxPivot"] = kreuz(cc, (X.pH + X.pL + X.pC) / 3)
    return {k: (np.nan_to_num(np.asarray(a, float)) != 0, np.nan_to_num(np.asarray(b, float)) != 0) for k, (a, b) in Z.items()}

def teil(nr):
    t0 = time.time(); M = L8.lade("MNQ"); CTX = KAT.kontexte(M["voll"]); rng = np.random.default_rng(807 + nr); rows = []; TR = []
    for tf in ("5", "15"):
        X = CTX[tf]; nk = S_(X.k).groupby(X.day).transform("max").values; X.rem = (nk - X.k).astype(np.int64)
        y = X.datum.year; tageP = len(np.unique(X.day[(y >= P0) & (y <= P1)])); SG = signale(X); b = X.batr; cc = X.c
        W = {"W1": np.ones(X.n, bool), "W2": (X.te >= 30) & (X.te <= 360)}
        print(f"Teil {nr}: tf {tf} {len(SG)} Signale fertig in {time.time() - t0:.0f} s", flush=True)
        for j, (nm, (Lb, Sb)) in enumerate(SG.items()):
            if j % 2 != nr: continue
            for modus in ("MIT", "GEGEN"):
                Le, Se = (Lb, Sb) if modus == "MIT" else (Sb, Lb)
                for ex in ("E1", "E2", "E3", "E4"):
                    for wn, wm in W.items():
                        sk = 2.0 if ex in ("E3", "E4") else 1.0; zk = {"E1": 1.0, "E2": 2.0}.get(ex, np.nan)
                        sp = K5.spec(X, le=Le & wm, se=Se & wm, stL=cc - sk * b, stS=cc + sk * b, tpL=cc + zk * b, tpS=cc - zk * b,
                                     lx=Se if ex == "E3" else np.zeros(X.n), sx=Le if ex == "E3" else np.zeros(X.n))
                        E, XI, Dd, PI, PO = motor(X.o, X.h, X.l, X.c, X.day.astype(np.int64), X.last, sp["le"], sp["se"], sp["bE"], sp["sE"], sp["bL"], sp["sL"],
                                                  sp["lx"], sp["sx"], sp["stL"], sp["stS"], sp["tpL"], sp["tpS"], sp["tx"], 99, 6 if ex == "E4" else 0)
                        vid = f"{nm}|{modus}|{tf}|{ex}|{wn}"; r = dict(id=vid, signal=nm, modus=modus, tf=tf, aus=ex, fenster=wn)
                        if len(E) == 0: rows.append(r | dict(n_L=0, n_P=0)); continue
                        T = pd.DataFrame({"datum": X.datum[E], "ei": E, "xi": XI, "d": Dd, "pin": PI, "pout": PO})
                        T["brutto"] = T.d * (T.pout / T.pin - 1); T["kost"] = KOST / T.pin; T["netto"] = T.brutto - T.kost
                        yy = T.datum.dt.year; Lt, Pt = T[(yy >= L0) & (yy <= L1)], T[(yy >= P0) & (yy <= P1)]
                        r.update(n_L=len(Lt), pf_L=pf(Lt.netto), n_P=len(Pt), pf_P=pf(Pt.netto), proTag_P=len(Pt) / tageP,
                                 pkt_P=float((Pt.netto * Pt.pin).mean()) if len(Pt) else np.nan)
                        if len(Lt) >= 30 and len(Pt) >= 30 and r["pf_L"] >= 1.2 and r["pf_P"] >= 1.2:
                            g, k = Pt.brutto.values, Pt.kost.values; ist = Pt.netto.mean(); cnt = 0
                            for _ in range(4):
                                s = np.where(rng.random((500, len(g))) < 0.5, 1.0, -1.0); cnt += np.sum((s * g - k).mean(axis=1) >= ist)
                            pool = np.nonzero(((X.datum.year >= P0) & (X.datum.year <= P1)) & (X.rem > 0))[0].astype(np.int64)
                            sim = zufallszeit(X.c, X.rem, pool, Pt.d.values.astype(np.float64), (Pt.xi - Pt.ei).values.astype(np.int64), KOST, 1000, 807)
                            r["p"] = max((cnt + 1) / 2001, (np.sum(sim >= ist) + 1) / 1001)
                            TR.append(Pt.assign(id=vid)[["id", "datum", "netto", "pin"]])
                        rows.append(r)
    print(f"Teil {nr} fertig in {time.time() - t0:.0f} s", flush=True)
    return rows, (pd.concat(TR) if TR else pd.DataFrame())

if __name__ == "__main__":
    with Pool(2) as P: RES = P.map(teil, [0, 1])
    E = pd.DataFrame([r for rr, _ in RES for r in rr]); TRS = pd.concat([t for _, t in RES if len(t)]) if any(len(t) for _, t in RES) else pd.DataFrame(columns=["id", "datum", "netto", "pin"])
    LOG = []
    def p(*a):
        s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
    E["p"] = E.get("p", pd.Series(np.nan, index=E.index)).fillna(1.0)
    pvs = np.sort(E.p.values); m = len(pvs); grenze = 0.0
    for i, v in enumerate(pvs, 1):
        if v <= 0.10 * i / m: grenze = v
    E["bh"] = (E.p <= grenze) & (grenze > 0)
    E["bestanden"] = E.bh & (E.proTag_P >= 3.0) & (E.pf_L >= 1.3) & (E.pf_P >= 1.3)
    E.to_csv("r807_ergebnisse.csv.gz", index=False)
    p(f"r807 - {len(E)} Varianten ({E.signal.nunique()} Grundsignale) MNQ, Lernen 2010-17 / Pruefen 2018-26, Kosten 1,74 Pkt. BH-Grenze p <= {grenze:.5f}")
    p(f"PF > 1 im Pruefen: {int((E.pf_P > 1).sum())} | PF >= 1,2 beide: {int(((E.pf_L >= 1.2) & (E.pf_P >= 1.2)).sum())} | BH bestanden: {int(E.bh.sum())}")
    p("\nGrenzkurve (Pruefen): Haeufigkeit -> Anzahl Varianten, bester Pruef-PF, Median-PF, Auswahl nach LERN-PF -> deren Pruef-PF")
    for lo, hi in ((0, .5), (.5, 1), (1, 2), (2, 3), (3, 99)):
        e = E[(E.proTag_P >= lo) & (E.proTag_P < hi) & (E.n_L >= 30) & (E.n_P >= 30)]
        if len(e) == 0: continue
        s = e.loc[e.pf_L.idxmax()]
        p(f"  {lo:>3}-{hi:<3} Trades/Tag: n {len(e):4d} | bester PF_P {e.pf_P.max():.2f} | Median {e.pf_P.median():.2f} | nach Lernen gewaehlt: {s.id} PF_L {s.pf_L:.2f} -> PF_P {s.pf_P:.2f}")
    p("\nTop 15 nach Pruef-PF mit >= 3 Trades/Tag:")
    for _, r in E[E.proTag_P >= 3].sort_values("pf_P", ascending=False).head(15).iterrows():
        p(f"  {r.id:55s} {r.proTag_P:4.1f}/Tag | PF_L {r.pf_L:.2f} PF_P {r.pf_P:.2f} | {r.pkt_P:+.2f} Pkt/Trade | p {r.p:.4f}")
    p("\nBH bestanden (alle Haeufigkeiten):")
    for _, r in E[E.bh].sort_values("pf_P", ascending=False).iterrows():
        p(f"  {r.id:55s} {r.proTag_P:4.2f}/Tag | PF_L {r.pf_L:.2f} PF_P {r.pf_P:.2f} | {r.pkt_P:+.2f} Pkt | p {r.p:.4f}")
    gut = E[E.bh & (E.pf_L >= 1.2) & (E.pf_P >= 1.2)]
    if len(gut):
        Tb = TRS[TRS.id.isin(gut.id)]; v = (Tb.netto * Tb.pin).values; tage = (E.n_P / E.proTag_P).dropna().iloc[0]
        p(f"\nBUENDEL ({len(gut)} Varianten, {gut.signal.nunique()} Grundsignale, je 1 MNQ): {len(Tb) / tage:.1f} Trades je Handelstag, PF_P {pf(v):.2f}")
    B_ = E[E.bestanden]
    p(f"\n=============== ERGEBNIS r807: {len(B_)} Varianten erfuellen das Ziel (>= 3 Trades/Tag, PF >= 1,3 beide, BH)")
    for _, r in B_.iterrows(): p(f"  {r.id} | {r.proTag_P:.1f}/Tag | PF_L {r.pf_L:.2f} PF_P {r.pf_P:.2f} | p {r.p:.4f}")
    open("r807_log.txt", "w").write("\n".join(LOG) + "\n")
