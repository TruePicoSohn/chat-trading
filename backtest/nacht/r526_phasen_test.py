# Runde 526: Phasen-Test der H1-Funde: gleiche Regeln, aber Stundenkerzen um 0/15/30/45 Minuten verschoben (Kerze 10:15-11:15 statt 10:00-11:00 usw.).
# Echter Effekt -> aehnlich in allen Phasen; Stundengrenzen-Zufall -> nur Phase 0 gut.
# A) Haupt-Logik Gold H1 long (EMA150, RSI14 kreuzt 35, Stop 2 ATR, 2R), 14 Jahre Gold-Ticks, Kosten 0,30 $.
# B) Rohoel H1 short (EMA150, RSI14 kreuzt 65 von oben, Stop 2 ATR, 2R), 7 Jahre WTI-Ticks, Kosten 0,045 $.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from r509_david_vier_jahre import kerzen_srv, indik, handel
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
FAELLE = {"A Gold Haupt long": ([f"XAUH{j}" for j in (13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26)], 1, 35, 0.30),
          "B Oel short": ([f"OIL{j}" for j in range(17, 24)], -1, 65, 0.045)}
for name, (assets, d0, lvl, kost) in FAELLE.items():
    erg = {v: [] for v in (0, 15, 30, 45)}
    for asset in assets:
        s0, c1, hi, lo, *_ = raster(asset)
        for v in erg:
            a = kerzen_srv(asset, 60, v); s_next = a.s_last.to_numpy().astype(np.int64) + 1; c, e, rsi, at = indik(a, 150); ok = (np.arange(len(c)) >= 300) & np.isfinite(at); rp = np.roll(rsi, 1)
            m = ok & (c > e) & (rp <= lvl) & (rsi > lvl) if d0 == 1 else ok & (c < e) & (rp >= lvl) & (rsi < lvl); idx = np.flatnonzero(m)
            R, _ = handel(s0, c1, hi, lo, s_next[idx], np.full(len(idx), d0, np.int64), 2.0 * at[idx], 2.0, False, kost, 99.0); r = R[np.isfinite(R)]
            erg[v].append((asset, len(r), r.sum(), pf(r)))
        del c1, hi, lo
    print(f"\n=== {name} ===")
    for v, z in erg.items():
        Rs = np.array([x[2] for x in z]); print(f"  Versatz {v:2d} min: {sum(x[1] for x in z):4d} Tr., {Rs.sum():+6.1f} R, Jahre plus {(Rs > 0).sum()}/{len(Rs)} | PF je Jahr " + " ".join(f"{x[3]:.2f}" for x in z), flush=True)
