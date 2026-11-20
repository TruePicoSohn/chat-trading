# Runde 527: ECHTER Aussertest des Rohoel-Short-Funds (r524-r526) auf Binance-WTI-Perpetual-Trades (CLUSDT, 04/2026 - 11/2026, nie benutzt),
# gleiche Regeln (H1, EMA150, RSI14 kreuzt 65 von oben, Stop 2 ATR, 2R, nur Short), Phasen 0/15/30/45 min, Kosten 0,045 $; dazu Long-Seite und Zufalls-Shorts.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from r509_david_vier_jahre import kerzen_srv, indik, handel
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
rng = np.random.default_rng(527); s0, c1, hi, lo, *_ = raster("OILB")
for v in (0, 15, 30, 45):
    a = kerzen_srv("OILB", 60, v); s_next = a.s_last.to_numpy().astype(np.int64) + 1; c, e, rsi, at = indik(a, 150); ok = (np.arange(len(c)) >= 300) & np.isfinite(at); rp = np.roll(rsi, 1)
    sh = np.flatnonzero(ok & (c < e) & (rp >= 65) & (rsi < 65)); lg = np.flatnonzero(ok & (c > e) & (rp <= 35) & (rsi > 35))
    R, te = handel(s0, c1, hi, lo, s_next[sh], -np.ones(len(sh), np.int64), 2.0 * at[sh], 2.0, False, 0.045, 99.0); r = R[np.isfinite(R)]
    Rl, _ = handel(s0, c1, hi, lo, s_next[lg], np.ones(len(lg), np.int64), 2.0 * at[lg], 2.0, False, 0.045, 99.0); rl = Rl[np.isfinite(Rl)]
    zp = []
    kand = np.flatnonzero(ok & (c < e))
    for _ in range(300):
        if len(kand) < 3 * max(1, len(r)): break
        w = np.sort(rng.choice(kand, 3 * max(1, len(r)), replace=False)); Rz, _ = handel(s0, c1, hi, lo, s_next[w], -np.ones(len(w), np.int64), 2.0 * at[w], 2.0, False, 0.045, 99.0)
        zp.append(pf(Rz[np.isfinite(Rz)][:len(r)]))
    print(f"Versatz {v:2d}: Short {len(r)} Tr. PF {pf(r):.2f} {r.sum():+.1f} R (Zufall-Shorts Median {np.nanmedian(zp) if zp else np.nan:.2f}) | Long {len(rl)} Tr. PF {pf(rl):.2f} {rl.sum():+.1f} R", flush=True)
print(f"Kurs Beginn/Ende: {c[300]:.2f} -> {c[-1]:.2f}, Bewertungszeitraum ab {pd.to_datetime(a.index[300]):%Y-%m-%d}")
