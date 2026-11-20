# Runde 520: Datenquellen-Pruefung 2026 (Jan-Okt): gleicher Zeitraum, zwei Quellen.
# Gold: HistData-Ticks (Bid/Ask-Mitte, XAUH26) vs Binance-Perp-Trades (XAU). Gold-Kern v1/v2 und Einzelfamilien, Kosten 0,35 $.
# Nasdaq: Sitzungsplan auf HistData-NAS100-CFD 2026 (sekundengenau) - Vergleich mit frueheren MNQ-Future-Werten fuer 2026 (Journal: Plan 2026 PF ~2,3-2,5).
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from r481_ict_grid import ausfuehren, flat_zeit
from r505_aussertest import familien, kern
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
von, bis = pd.Timestamp("2026-01-05"), pd.Timestamp("2026-10-30")
for asset in ("XAUH26", "XAU"):
    s0, c1, hi, lo, *_ = raster(asset); F = familien(asset); z = f"{asset:7s}:"
    for f, rr in (("MSS", 2.0), ("MSS", 3.0), ("AR", 2.0), ("VT", 2.0)):
        S = F[f]; sec = S[:, 0].astype(np.int64)
        R, te = ausfuehren(s0, c1, hi, lo, sec, S[:, 1].astype(np.int64), S[:, 2].astype(np.int64), S[:, 3], S[:, 4], np.full(len(S), rr), S[:, 5].astype(np.int64), flat_zeit(sec), 0.35)
        ok = np.isfinite(R); tt = pd.to_datetime(te[ok], unit="s"); m = (tt >= von) & (tt <= bis); r = R[ok][m]
        z += f" {f} {rr:.0f}R {m.sum()} Tr PF {pf(r):.2f} |"
    for name, fams in (("v1", (("MSS", 2.0), ("AR", 2.0), ("VT", 2.0))), ("v2", (("MSS", 3.0), ("AR", 2.0)))):
        D = kern(s0, c1, hi, lo, F, fams, 0.35); D = D[(D.zeit >= von) & (D.zeit <= bis)]; z += f" Kern {name} {len(D)} Tr PF {pf(D.R.to_numpy()):.2f} {D.R.sum():+.1f}R |"
    print(z, flush=True); del c1, hi, lo
