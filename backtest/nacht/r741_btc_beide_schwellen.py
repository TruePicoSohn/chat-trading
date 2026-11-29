# r741: Nutzer "was wenn beide Schwellen getradet werden?" - BTC US-Vormittag (Signal 08:30-11:00, Handel 11:00-16:00, 8 Bp):
# Teil 1 = k 1,0 mit Stop 0,5 ATR, Teil 2 = k 1,5 ohne Stop, je 1 Einheit (gleicher Positionswert); beschreibend.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; exec(open("nacht/r674_btc_verbessern.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
g["ZEITEN"] = [30600, 34200, 39600, 57600, 61200]
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-12) if len(v) else np.nan
for s in ("BTC", "ETH"):
    M = g["markt"](s); T = M["T"]; a = T.a.values; atrv = T.ATRv.values; k0 = T.k30600.values; k1 = T.k39600.values; kx = T.k57600.values
    lang = (M["tsr"](39600) - M["tsr"](30600)) / 82800.0
    r = np.where((k0 > a) & (k1 > k0), M["MC"][np.maximum(k1 - 1, 0)] - M["MO"][np.maximum(k0, 0)], np.nan)
    def teil(k, st):
        ok = (k1 > a) & (kx > k1) & np.isfinite(atrv) & (T.wt.values < 5) & np.isfinite(r) & (np.abs(r) > k * atrv * np.sqrt(lang)); i = np.flatnonzero(ok)
        d = np.sign(r[i]).astype(np.int64); net = M["handel"](k1[i].astype(np.int64), kx[i].astype(np.int64), d, atrv[i] * st, M["MO"], M["MH"], M["ML"]) / M["MO"][k1[i]] - M["KOST"]
        return pd.Series(net, index=T.dabs.values[i])
    A, B = teil(1.0, 0.5), teil(1.5, 0.0); C = A.add(B, fill_value=0)                   # je Tag Summe beider Teile (Einheiten)
    jahr = pd.to_datetime(C.index, unit="D", origin="2000-01-01").year
    def kz(x, j):
        eq = np.cumsum(x.values); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
        jj = " | ".join(f"{y}: {pf(x.values[j == y]):.2f}" for y in (2023, 2024, 2025, 2026))
        return f"PF {pf(x.values):.2f}, Summe {100*x.sum():+.0f} %, groesster Rueckgang {100*dd:.0f} %, {len(x)} Handelstage | {jj}"
    print(f"{s}:")
    for nm, x in (("nur k1,0 + Stop 0,5", A), ("nur k1,5 ohne Stop", B), ("BEIDE (starke Tage 2 Einheiten)", C)):
        j = pd.to_datetime(x.index, unit="D", origin="2000-01-01").year; print(f"  {nm:32s} {kz(x, j)}")
    print(f"  Tage mit beiden Teilen: {len(A.index.intersection(B.index))} von {len(C)}")
