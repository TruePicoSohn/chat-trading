#!/usr/bin/env python3
# r810: 66 Intraday-Signale (r807) auf 8 CFD-Maerkten, 5 Min, Ziel >= 2 Trades/Tag mit PF >= 1,2 (Vorab r810_vorab.json). cd backtest/nacht && python3 r810_lauf.py
import glob, time, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
import r795_katalog as K5
import r801_katalog as KAT                                                    # setzt die r801-Kerzenfunktion (braucht Spalte off)
from r801_lauf import motor, zufallszeit, pf
from r807_lauf import signale
MK = {"SPXUSD": ("America/New_York", 570, 960, 0.0002), "GRXEUR": ("Europe/Berlin", 540, 1050, 0.0002), "JPXJPY": ("Asia/Tokyo", 540, 900, 0.0002),
      "UKXGBP": ("Europe/London", 480, 990, 0.0002), "GBPUSD": ("Europe/London", 480, 1020, 0.00015), "USDJPY": ("Europe/London", 480, 1020, 0.00015),
      "AUDUSD": ("Europe/London", 480, 1020, 0.00015), "EURJPY": ("Europe/London", 480, 1020, 0.00015)}
L0, L1, P0, P1 = 2013, 2019, 2020, 2026

def kontext(sym):
    tz, a, b, _ = MK[sym]
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{sym}_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
    K["t"] = K.t // 300 * 300; G = K.groupby("t"); V = pd.DataFrame({"o": G.o.first(), "h": G.h.max(), "l": G.l.min(), "c": G.c.last()}).reset_index()
    lt = pd.to_datetime(V.t.values, unit="s", utc=True).tz_convert(tz)
    V["v"] = 1.0; V["mi"] = lt.hour * 60 + lt.minute; V["datum"] = lt.tz_localize(None).normalize(); V["off"] = 0.0
    V = V[V.datum.dt.weekday < 5].reset_index(drop=True)
    K5.SITZ[sym] = (a, b); return K5.kontext(V, sym, "5")

def lauf(sym):
    t0 = time.time(); X = kontext(sym); krel = MK[sym][3]; rng = np.random.default_rng(810); rows = []; TR = []
    nk = pd.Series(X.k).groupby(X.day).transform("max").values; X.rem = (nk - X.k).astype(np.int64)
    y = X.datum.year; tageP = len(np.unique(X.day[(y >= P0) & (y <= P1)])); SG = signale(X); b = X.batr; cc = X.c
    pool = np.nonzero(((y >= P0) & (y <= P1)) & (X.rem > 0))[0].astype(np.int64); kabs = krel * float(np.median(cc[pool]))   # Zufallszeit-Probe: Kosten als Punkte zum Median-Kurs
    for nm, (Lb, Sb) in SG.items():
        for modus in ("MIT", "GEGEN"):
            Le, Se = (Lb, Sb) if modus == "MIT" else (Sb, Lb)
            for ex in ("E1", "E2", "E3", "E4"):
                sk = 2.0 if ex in ("E3", "E4") else 1.0; zk = {"E1": 1.0, "E2": 2.0}.get(ex, np.nan)
                sp = K5.spec(X, le=Le, se=Se, stL=cc - sk * b, stS=cc + sk * b, tpL=cc + zk * b, tpS=cc - zk * b,
                             lx=Se if ex == "E3" else np.zeros(X.n), sx=Le if ex == "E3" else np.zeros(X.n))
                E, XI, Dd, PI, PO = motor(X.o, X.h, X.l, X.c, X.day.astype(np.int64), X.last, sp["le"], sp["se"], sp["bE"], sp["sE"], sp["bL"], sp["sL"],
                                          sp["lx"], sp["sx"], sp["stL"], sp["stS"], sp["tpL"], sp["tpS"], sp["tx"], 99, 6 if ex == "E4" else 0)
                r = dict(id=f"{sym}|{nm}|{modus}|{ex}", markt=sym, signal=nm, modus=modus, aus=ex)
                if len(E) == 0: rows.append(r | dict(n_L=0, n_P=0)); continue
                yy = X.datum.year.values[E]; br = Dd * (PO / PI - 1); nt = br - krel; Lm = (yy >= L0) & (yy <= L1); Pm = (yy >= P0) & (yy <= P1)
                r.update(n_L=int(Lm.sum()), pf_L=pf(nt[Lm]), n_P=int(Pm.sum()), pf_P=pf(nt[Pm]), proTag_P=Pm.sum() / tageP, bp_P=float(nt[Pm].mean() * 1e4) if Pm.any() else np.nan)
                if Lm.sum() >= 30 and Pm.sum() >= 30 and r["pf_L"] >= 1.2 and r["pf_P"] >= 1.2:
                    g = br[Pm]; ist = nt[Pm].mean(); cnt = 0
                    for _ in range(100):
                        s = np.where(rng.random((1000, len(g))) < 0.5, 1.0, -1.0); cnt += np.sum((s * g - krel).mean(axis=1) >= ist)
                    sim = zufallszeit(X.c, X.rem, pool, Dd[Pm].astype(np.float64), (XI - E)[Pm].astype(np.int64), kabs, 50000, 810)
                    r["p"] = max((cnt + 1) / 100001, (np.sum(sim >= ist) + 1) / 50001)
                rows.append(r)
    print(f"{sym}: {X.n} Kerzen, {tageP} Pruef-Tage, fertig in {time.time() - t0:.0f} s", flush=True)
    return rows

if __name__ == "__main__":
    with Pool(2) as P: R = P.map(lauf, list(MK))
    E = pd.DataFrame([r for rr in R for r in rr]); LOG = []
    def p(*a):
        s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
    E["p"] = E.get("p", pd.Series(np.nan, index=E.index)).fillna(1.0)
    pv = np.sort(E.p.values); m = len(pv); grenze = 0.0
    for i, v in enumerate(pv, 1):
        if v <= 0.10 * i / m: grenze = v
    E["bh"] = (E.p <= grenze) & (grenze > 0); E["bestanden"] = E.bh & (E.proTag_P >= 2) & (E.pf_L >= 1.2) & (E.pf_P >= 1.2)
    E.to_csv("r810_ergebnisse.csv.gz", index=False)
    g = (E.n_L >= 30) & (E.n_P >= 30)
    p(f"r810 - {len(E)} Varianten (66 Signale x 2 x 4 x 8 Maerkte), 5 Min, Lernen 2013-19 / Pruefen 2020-26 | BH-Grenze p <= {grenze:.6f}")
    p(f"PF >= 1,2 in beiden Zeitraeumen: {int((g & (E.pf_L >= 1.2) & (E.pf_P >= 1.2)).sum())} | BH bestanden: {int(E.bh.sum())}")
    p("\nGrenzkurve Pruefen (alle Maerkte): Haeufigkeit -> n, bester PF_P, Median, nach LERN-PF gewaehlt -> PF_P")
    for lo, hi in ((0, .5), (.5, 1), (1, 2), (2, 3), (3, 99)):
        e = E[g & (E.proTag_P >= lo) & (E.proTag_P < hi)]
        if len(e): s = e.loc[e.pf_L.idxmax()]; p(f"  {lo:>3}-{hi:<3}/Tag: n {len(e):4d} | bester {e.pf_P.max():.2f} | Median {e.pf_P.median():.2f} | gewaehlt {s.id} {s.pf_L:.2f} -> {s.pf_P:.2f}")
    p("\nJe Markt (Varianten mit >= 2 Trades/Tag): bester PF_P / Median")
    for mk in MK:
        e = E[g & (E.markt == mk) & (E.proTag_P >= 2)]
        if len(e): p(f"  {mk}: n {len(e):3d} | bester {e.pf_P.max():.2f} ({e.loc[e.pf_P.idxmax(), 'id']}, PF_L {e.loc[e.pf_P.idxmax(), 'pf_L']:.2f}) | Median {e.pf_P.median():.2f}")
    p("\nKandidaten mit p (PF >= 1,2 beide):")
    for _, r in E[E.p < 1].sort_values("p").head(15).iterrows():
        p(f"  {r.id:45s} {r.proTag_P:4.2f}/Tag | PF_L {r.pf_L:.2f} PF_P {r.pf_P:.2f} | {r.bp_P:+.1f} Bp/Trade | p {r.p:.6f}{'  <- BH' if r.bh else ''}")
    B_ = E[E.bestanden]
    p(f"\n=============== ERGEBNIS r810: {len(B_)} Varianten mit >= 2 Trades/Tag, PF >= 1,2 beide und BH")
    for _, r in B_.iterrows(): p(f"  {r.id} | {r.proTag_P:.1f}/Tag | PF {r.pf_L:.2f}/{r.pf_P:.2f} | p {r.p:.6f}")
    open("r810_log.txt", "w").write("\n".join(LOG) + "\n")
