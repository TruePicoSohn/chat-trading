# These: MT5-EA wertet jede M1-Kerze beim ersten Tick aus (H=L=C=Eroeffnung). FVG-Signale aus solchen Kerzen, Ausfuehrung auf echten Kerzen.
import sys, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, ict_lib as I
g78 = {"__name__": "modul"}; exec(open("nacht/r578_fvg_msnr.py").read().split('ZR = ((')[0], g78); g78["TFS"] = [10]
D = I.lade_daten("daten/mnq_1m_db.parquet")
def msnr4h(D_):
    o, h, l, c, i0h, endh, atr_h = I.htf_kerzen(D_, 240); out = I.msnr(o, h, l, c, endh, atr_h, D_["H"], D_["L"], D_["C"], 120); return {"MSNR-4h": ("msnr", out[5], out[6])}
F = dict(D); F["H"] = D["O"].copy(); F["L"] = D["O"].copy(); F["C"] = D["O"].copy()
NM = "A1 FVG 10m Kante Ziel MSNR-4h"; T0 = (pd.Timestamp("2026-01-01") - pd.Timestamp("2000-01-01")).days; T1 = (pd.Timestamp("2026-11-23") - pd.Timestamp("2000-01-01")).days
for nm, Dsig in (("echt (wie Python)", D), ("nur Eroeffnungskurs (MT5-Fehler)", F)):
    X = g78["setups_alle"](Dsig, msnr4h(Dsig), 0.1, 12)[NM]; X = X[np.argsort(X[:, 0], kind="stable")]
    out, fi, ex = I.sim(X[:, 0].astype(np.int64), X[:, 1].astype(np.int64), X[:, 2].astype(np.int64), X[:, 3], X[:, 4], X[:, 5], X[:, 6].astype(np.int64),
                        D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], 1.74, 955, 4.0, 150.0)
    ok = (fi >= 0) & ~np.isnan(out[:, 0]); tag = D["TAG"][fi[ok]]; pkt = out[ok, 0]; m = (tag >= T0) & (tag <= T1); p = pkt[m]
    tage = pd.Series(p).groupby(tag[m]).sum()
    print(f"{nm:34s} 2026: {m.sum():4d} Trades ({m.sum() / len(np.unique(D['TAG'][(D['TAG'] >= T0) & (D['TAG'] <= T1)])):.2f}/Tag) | PF {p[p > 0].sum() / -p[p < 0].sum():.2f} | "
          f"Treffer {(p > 0).mean():.0%} | {p.sum():+8,.0f} Pkt = {p.sum() * 7.875:+9,.0f} $ bei 200K (15,75 $/Pkt)")
