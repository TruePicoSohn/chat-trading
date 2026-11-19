# Runde 508: Gold-Kern-Regeln (MSS Asien 2R/3R, AsienRange NY 2R, Vortag London 2R; v1/v2) UNVERAENDERT auf HistData-Silber-TICKS 2023-2025 (Kosten 0,03 / 0,05 $).
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from r481_ict_grid import ausfuehren, flat_zeit
from r505_aussertest import familien, kern
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
zeilen = []; kerne = []
for asset in ("XAGH23", "XAGH24", "XAGH25"):
    s0, c1, hi, lo, *_ = raster(asset); F = familien(asset)
    for kosten in (0.03, 0.05):
        for f, rr in (("MSS", 2.0), ("MSS", 3.0), ("AR", 2.0), ("VT", 2.0)):
            S = F[f]; sec = S[:, 0].astype(np.int64)
            R, te = ausfuehren(s0, c1, hi, lo, sec, S[:, 1].astype(np.int64), S[:, 2].astype(np.int64), S[:, 3], S[:, 4], np.full(len(S), rr), S[:, 5].astype(np.int64), flat_zeit(sec), kosten)
            ok = np.isfinite(R); zeilen.append(dict(jahr=asset[-2:], kosten=kosten, fam=f"{f} {rr:.0f}R", n=ok.sum(), pf=pf(R[ok]), R=R[ok].sum()))
        for name, fams in (("v1", (("MSS", 2.0), ("AR", 2.0), ("VT", 2.0))), ("v2", (("MSS", 3.0), ("AR", 2.0)))):
            D = kern(s0, c1, hi, lo, F, fams, kosten); kerne.append(dict(jahr=asset[-2:], kosten=kosten, kern=name, n=len(D), pf=pf(D.R.to_numpy()), R=D.R.sum()))
    del c1, hi, lo
print(pd.DataFrame(zeilen).pivot_table(index=["fam", "kosten"], columns="jahr", values="pf").to_string(float_format=lambda v: f"{v:.2f}"))
K = pd.DataFrame(kerne); print(K.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
for (k, c), g in K.groupby(["kern", "kosten"]): print(f"Silber {k} Kosten {c}: 3 Jahre {g.n.sum()} Trades, {g.R.sum():+.1f} R")
pd.DataFrame(zeilen).to_csv("nacht/r508_silber.csv", index=False)
