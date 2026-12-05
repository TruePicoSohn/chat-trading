# FVG-10m-MSNR-4h: ict_lib.sim (aeltester Auftrag hat Vorrang, auch wenn ein neuerer frueher gefuellt wird) vs. kausal (erste Fuellung gewinnt, wie live/MT5).
import sys, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, ict_lib as I
g78 = {"__name__": "modul"}; exec(open("nacht/r578_fvg_msnr.py").read().split('ZR = ((')[0], g78); g78["TFS"] = [10]
NM = "A1 FVG 10m Kante Ziel MSNR-4h"; EP = pd.Timestamp("2000-01-01")
def msnr4h(D_):
    o, h, l, c, i0h, endh, atr_h = I.htf_kerzen(D_, 240); out = I.msnr(o, h, l, c, endh, atr_h, D_["H"], D_["L"], D_["C"], 120); return {"MSNR-4h": ("msnr", out[5], out[6])}
def lauf(pfad, jahre):
    D = I.lade_daten(pfad); X = g78["setups_alle"](D, msnr4h(D), 0.1, 12)[NM]; X = X[np.argsort(X[:, 0], kind="stable")]
    P, dr, ty, en, st, rr, ab = X[:, 0].astype(np.int64), X[:, 1].astype(np.int64), X[:, 2].astype(np.int64), X[:, 3], X[:, 4], X[:, 5], X[:, 6].astype(np.int64)
    a = lambda m: I.sim(P[m], dr[m], ty[m], en[m], st[m], rr[m], ab[m], D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], 1.74, 955, 4.0, 150.0)
    out, fi, ex = a(np.ones(len(P), bool)); alt = [(fi[i], out[i, 0]) for i in range(len(P)) if fi[i] >= 0 and not np.isnan(out[i, 0])]
    # jeder Auftrag einzeln: eigene Fuellung/Ausstieg
    F = np.full(len(P), -1); E_ = np.full(len(P), -1); R = np.full(len(P), np.nan)
    for i in range(len(P)):
        m = np.zeros(len(P), bool); m[i] = True; o1, f1, e1 = a(m); F[i], E_[i], R[i] = f1[0], e1[0], o1[0, 0]
    ok = (F >= 0) & ~np.isnan(R); idx = np.flatnonzero(ok); idx = idx[np.lexsort((-P[idx], F[idx]))]     # nach Fuellzeit; gleiche Minute: neuerer Auftrag zuerst
    frei = 0; tagn = {}; neu = []
    for i in idx:
        if P[i] < frei or F[i] < frei: continue
        t = D["TAG"][F[i]]
        if tagn.get(t, 0) >= 3: continue
        tagn[t] = tagn.get(t, 0) + 1; neu.append((F[i], R[i])); frei = E_[i] + 1     # Fuellung loescht alle anderen; waehrend der Position keine neuen
    J = D["JAHR"]; pf = lambda x: x[x > 0].sum() / -x[x < 0].sum()
    for nm, L in (("ict_lib.sim (bisher)", alt), ("kausal, erste Fuellung", neu)):
        j = np.array([f for f, _ in L]); x = np.array([r for _, r in L]); y = J[j]
        for lo, hi in jahre:
            m = (y >= lo) & (y <= hi); print(f"  {pfad[6:9]} {lo}-{hi} {nm:24s} Trades {m.sum():5d} | PF {pf(x[m]):.2f} | Treffer {(x[m] > 0).mean():.0%} | Summe {x[m].sum():+8,.0f} Pkt")
lauf("daten/nq_1m_db.parquet", [(2010, 2018)]); lauf("daten/mnq_1m_db.parquet", [(2019, 2025), (2026, 2026)])
