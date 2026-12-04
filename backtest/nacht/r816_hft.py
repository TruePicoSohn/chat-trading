#!/usr/bin/env python3
# r816: MNQ Hochfrequenz - ~3.600 Varianten auf 10 s / 30 s / 60 s (r807-Indikatoren + Auftragsfluss). Vorab r816_vorab.json (Commit faffd00).
# Aufruf: cd backtest/nacht && python3 r816_hft.py
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
import r788_lib as L8
import r795_katalog as K5
from r801_lauf import motor, zufallszeit, pf
from r807_lauf import signale, kreuz, hoch_durch, tief_durch, flip, ereignis
SRC = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/tick_10s.parquet"
TEST0 = pd.Timestamp("2025-11-25"); KOST = 1.0
AUS = {"S2Z2": (2.0, 2.0), "S2Z4": (2.0, 4.0), "S4Z4": (4.0, 4.0), "S4Z8": (4.0, 8.0)}

class X_: pass
def kontext(k):
    d = pd.read_parquet(SRC, columns=["t", "o", "h", "l", "c", "v", "vb", "va"])
    lt = pd.to_datetime(d.t.values, unit="s", utc=True).tz_convert("America/New_York"); s = (lt.hour * 3600 + lt.minute * 60 + lt.second).values
    m = (s >= 34200) & (s < 57600) & (lt.weekday < 5); d = d[m].assign(s=s[m], datum=lt.tz_localize(None).normalize()[m])
    d["g"] = (d.s - 34200) // k
    G = d.groupby(["datum", "g"], sort=True)
    B = pd.DataFrame({"o": G.o.first(), "h": G.h.max(), "l": G.l.min(), "c": G.c.last(), "v": G.v.sum(), "vb": G.vb.sum(), "va": G.va.sum()}).reset_index()
    n = B.groupby("datum").size(); B = B[B.datum.isin(n[n >= 0.5 * n.median()].index)].reset_index(drop=True)
    X = X_(); X.n = len(B); X.bar = k
    for c_ in ("o", "h", "l", "c", "v", "vb", "va"): setattr(X, c_, B[c_].values.astype(float))
    X.O, X.H, X.C, X.V, X.L_ = (pd.Series(getattr(X, c_)) for c_ in ("o", "h", "c", "v", "l"))
    X.day = pd.factorize(B.datum)[0]; X.datum = pd.DatetimeIndex(B.datum.values); X.te = (B.g.values + 1) * k / 60.0
    X.last = np.r_[X.day[1:] != X.day[:-1], True]; X.k = B.groupby("datum").cumcount().values
    gd = pd.Series(X.h).groupby(X.day); X.dHp = gd.cummax().groupby(X.day).shift(1).values; X.dLp = pd.Series(X.l).groupby(X.day).cummin().groupby(X.day).shift(1).values
    tp = (X.h + X.l + X.c) / 3; vv = np.where(X.v > 0, X.v, 1.0); cv = pd.Series(vv).groupby(X.day).cumsum().values
    X.vwap = pd.Series(tp * vv).groupby(X.day).cumsum().values / cv
    X.vsd = np.sqrt(np.maximum(pd.Series(vv * tp * tp).groupby(X.day).cumsum().values / cv - X.vwap ** 2, 0)) + 1e-9
    D = pd.DataFrame({"H": gd.max(), "L": pd.Series(X.l).groupby(X.day).min(), "C": pd.Series(X.c).groupby(X.day).last()}).shift(1)
    X.pH, X.pL, X.pC = (D[c_].values[X.day] for c_ in ("H", "L", "C"))
    X.onH = X.onL = np.full(X.n, np.nan)                                              # kein Globex-Feld -> Signal faellt weg
    X.batr = L8.atr(K5.Bx(X), 14).values
    X.rem = (pd.Series(X.k).groupby(X.day).transform("max").values - X.k).astype(np.int64)
    return X

def fluss(X):
    c, o = X.c, X.o; d = X.vb - X.va; D = pd.Series(d); Z = {}
    z20 = ((D - D.rolling(20).mean()) / D.rolling(20).std()).values; z60 = ((D - D.rolling(60).mean()) / D.rolling(60).std()).values
    cvd = D.groupby(X.day).cumsum(); Z["F-CVDxEMA20"] = kreuz(cvd, cvd.ewm(span=20, adjust=False).mean())
    Z["F-Delta-z20>2"] = (hoch_durch(z20, 2), tief_durch(z20, -2)); Z["F-Delta-z60>3"] = (hoch_durch(z60, 3), tief_durch(z60, -3))
    vb6, va6 = pd.Series(X.vb).rolling(6).sum(), pd.Series(X.va).rolling(6).sum(); imb = (vb6 / (vb6 + va6).replace(0, np.nan)).values
    Z["F-Ungleich6"] = (hoch_durch(imb, 0.65), tief_durch(imb, 0.35))
    vs = X.v > 3 * pd.Series(X.v).rolling(60).mean().shift(1).values; Z["F-Volspitze"] = (ereignis(vs & (c > o)), ereignis(vs & (c < o)))
    klein = np.abs(c - o) < 0.25 * X.batr; Z["F-Absorption"] = (ereignis((z20 < -2) & klein), ereignis((z20 > 2) & klein))   # Verkaeufer absorbiert -> long
    hh, ll = X.H.rolling(20).max().shift(1).values, X.L_.rolling(20).min().shift(1).values
    ch, cl = cvd.rolling(20).max().shift(1).values, cvd.rolling(20).min().shift(1).values
    Z["F-CVD-Div"] = (ereignis((c < ll) & (cvd.values > cl)), ereignis((c > hh) & (cvd.values < ch)))
    Z["F-Deltawechsel6"] = flip(D.rolling(6).sum())
    Z["F-Ausbruch+Delta"] = (hoch_durch(c, hh) & (d > 0), tief_durch(c, ll) & (d < 0))
    u, w = kreuz(c, X.vwap); Z["F-VWAPx+Delta"] = (u & (d > 0), w & (d < 0))
    return {k_: (np.nan_to_num(np.asarray(a, float)) != 0, np.nan_to_num(np.asarray(b, float)) != 0) for k_, (a, b) in Z.items()}

def lauf(k):
    X = kontext(k); SG = signale(X); SG.pop("Globexhoch/-tief", None); SG.update(fluss(X))
    dev = X.datum < TEST0; tage_t = len(np.unique(X.day[~dev])); rows = []; rng = np.random.default_rng(816 + k)
    pool = np.nonzero((~dev) & (X.rem > 0))[0].astype(np.int64); c = X.c
    print(f"{k}s: {X.n} Kerzen, {X.day.max() + 1} Tage (Test {tage_t}), {len(SG)} Signale", flush=True)
    for nm, (Lb, Sb) in SG.items():
        for modus in ("MIT", "GEGEN"):
            Le, Se = (Lb, Sb) if modus == "MIT" else (Sb, Lb)
            for fn, fm in (("RTH", np.ones(X.n, bool)), ("AUF90", X.te <= 90)):
                for ex, (sl, tp) in AUS.items():
                    sp = K5.spec(X, le=Le & fm, se=Se & fm, stL=c - sl, stS=c + sl, tpL=c + tp, tpS=c - tp)
                    E, XI, Dd, PI, PO = motor(X.o, X.h, X.l, c, X.day.astype(np.int64), X.last, sp["le"], sp["se"], sp["bE"], sp["sE"], sp["bL"], sp["sL"],
                                              sp["lx"], sp["sx"], sp["stL"], sp["stS"], sp["tpL"], sp["tpS"], sp["tx"], 100000, 0)
                    r = dict(id=f"{k}s|{nm}|{modus}|{fn}|{ex}", tf=k, signal=nm, modus=modus, fenster=fn, aus=ex)
                    if len(E) == 0: rows.append(r | dict(n_E=0, n_T=0)); continue
                    br = Dd * (PO - PI); t_ = ~dev[E]; nt = br - KOST
                    r.update(n_E=int((~t_).sum()), n_T=int(t_.sum()), proTag_T=t_.sum() / tage_t, pf_E=pf(nt[~t_]), pf_T=pf(nt[t_]),
                             pf_T_brutto=pf(br[t_]), pf_T_05=pf(br[t_] - 0.5), pkt_T=float(nt[t_].mean()) if t_.any() else np.nan)
                    if r["proTag_T"] >= 10 and r["pf_E"] >= 1.10 and r["pf_T"] >= 1.10:
                        g = br[t_]; ist = nt[t_].mean(); cnt = 0
                        for _ in range(100):
                            s = np.where(rng.random((1000, len(g))) < 0.5, 1.0, -1.0); cnt += np.sum((s * g - KOST).mean(1) >= ist)
                        sim = zufallszeit(c, X.rem, pool, Dd[t_].astype(np.float64), (XI - E)[t_].astype(np.int64), KOST, 50000, 816)
                        r["p"] = max((cnt + 1) / 100001, (np.sum(sim >= ist) + 1) / 50001)
                    rows.append(r)
    print(f"{k}s fertig: {len(rows)} Varianten", flush=True)
    return rows

if __name__ == "__main__":
    with Pool(3) as P: R = P.map(lauf, [10, 30, 60])
    E = pd.DataFrame([r for rr in R for r in rr]); LOG = []
    def p(*a): s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
    E["p"] = E.get("p", pd.Series(np.nan, index=E.index)).fillna(1.0)
    pv = np.sort(E.p.values); grenze = 0.0
    for i, v in enumerate(pv, 1):
        if v <= 0.10 * i / len(pv): grenze = v
    E["bh"] = (E.p <= grenze) & (grenze > 0); E["bestanden"] = E.bh & (E.proTag_T >= 10) & (E.pf_E >= 1.10) & (E.pf_T >= 1.10)
    E.to_csv("r816_ergebnisse.csv.gz", index=False); g = (E.n_E >= 30) & (E.n_T >= 30)
    p(f"r816 - MNQ Hochfrequenz | {len(E)} Varianten ({E.signal.nunique()} Signale x 3 Zeitrahmen x 2 x 2 x 4) | Kosten {KOST} Pkt | BH-Grenze p <= {grenze:.6f}")
    p(f"Vorab nacht/r816_vorab.json (Commit faffd00). Entwicklung bis 2025-11-24, Test ab 2025-11-25.")
    p(f">= 10 Trades/Tag im Test: {int((g & (E.proTag_T >= 10)).sum())} | davon PF >= 1,10 beide: {int((g & (E.proTag_T >= 10) & (E.pf_E >= 1.1) & (E.pf_T >= 1.1)).sum())} | BH: {int(E.bh.sum())}")
    p("\nGrenzkurve Test: Trades/Tag -> n | bester PF netto | Median netto | Median BRUTTO | Median bei 0,5 Pkt | nach Entwicklung gewaehlt -> Test")
    for lo, hi in ((0, 2), (2, 5), (5, 10), (10, 20), (20, 50), (50, 1e9)):
        e = E[g & (E.proTag_T >= lo) & (E.proTag_T < hi)]
        if len(e): s = e.loc[e.pf_E.idxmax()]; p(f"  {lo:>3}-{hi if hi < 1e9 else 'mehr':<4}: n {len(e):4d} | bester {e.pf_T.max():.2f} | Median {e.pf_T.median():.2f} | brutto {e.pf_T_brutto.median():.2f} | 0,5 Pkt {e.pf_T_05.median():.2f} | {s.id} {s.pf_E:.2f} -> {s.pf_T:.2f}")
    p("\nje Zeitrahmen (>= 10/Tag): Median PF brutto / netto")
    for tf in (10, 30, 60):
        e = E[g & (E.tf == tf) & (E.proTag_T >= 10)]
        if len(e): p(f"  {tf}s: n {len(e)} | brutto {e.pf_T_brutto.median():.3f} | netto {e.pf_T.median():.3f} | bester netto {e.pf_T.max():.2f}")
    p("\nAuftragsfluss-Signale (>= 10/Tag, Test): bester PF netto je Signal")
    for nm, e in E[g & E.signal.str.startswith("F-") & (E.proTag_T >= 10)].groupby("signal"): p(f"  {nm:20s} bester {e.pf_T.max():.2f} | brutto-Median {e.pf_T_brutto.median():.3f}")
    p("\nTop 15 nach PF Test (>= 10/Tag):")
    for _, r in E[g & (E.proTag_T >= 10)].sort_values("pf_T", ascending=False).head(15).iterrows():
        p(f"  {r.id:45s} {r.proTag_T:5.1f}/Tag | PF Entw. {r.pf_E:.2f} Test {r.pf_T:.2f} (brutto {r.pf_T_brutto:.2f}) | {r.pkt_T:+.2f} Pkt/Trade | p {r.p:.5f}")
    B_ = E[E.bestanden]
    p(f"\n=============== ERGEBNIS r816: {len(B_)} von {len(E)} bestanden" + (": " + ", ".join(B_.id) if len(B_) else ""))
    open("r816_log.txt", "w").write("\n".join(LOG) + "\n")
