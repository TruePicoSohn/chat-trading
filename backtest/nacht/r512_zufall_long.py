# Runde 512: Kontrolle "Gold steigt" fuer die Long-Bots (Haupt/Divergenz: EMA150-Aufwaertstrend, Stop 2*ATR14, Ziel 2R, nur Long, eine Position):
# zufaellige Long-Einstiege (H1-Kerzenschluss, Serverzeit NY+7) im Aufwaertstrend, N je Jahr = Trades des Bots im Jahr, 300 Ziehungen, 1-s-Ausfuehrung.
# Zusaetzlich der Vektor-Nachbau des Haupt-Signals (RSI14 kreuzt 35 nach oben). Aufruf: python nacht/r512_zufall_long.py ASSET[,ASSET...] [N je Jahr]
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from r509_david_vier_jahre import kerzen_srv, indik, handel
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
rng = np.random.default_rng(512); N_FEST = int(sys.argv[2]) if len(sys.argv) > 2 else 0
for asset in sys.argv[1].split(","):
    s0, c1, hi, lo, *_ = raster(asset); a = kerzen_srv(asset, 60); s_next = a.s_last.to_numpy().astype(np.int64) + 1
    c, e, rsi, atr = indik(a, 150); ok = (np.arange(len(c)) >= 300) & np.isfinite(atr); up = (c > e) & ok
    rp = np.roll(rsi, 1); sig = np.flatnonzero(up & (rp <= 35) & (rsi > 35))
    R, te = handel(s0, c1, hi, lo, s_next[sig], np.ones(len(sig), np.int64), 2.0 * atr[sig], 2.0, False, 0.30 if "XAU" in asset else 0.03, 99.0)
    rb = R[np.isfinite(R)]; n = N_FEST or len(rb); kand = np.flatnonzero(up); zp = []
    for _ in range(300):
        w = np.sort(rng.choice(kand, min(len(kand), 3 * n), replace=False))
        Rz, _ = handel(s0, c1, hi, lo, s_next[w], np.ones(len(w), np.int64), 2.0 * atr[w], 2.0, False, 0.30 if "XAU" in asset else 0.03, 99.0)
        rz = Rz[np.isfinite(Rz)][:n]; zp.append(pf(rz))
    zp = np.array(zp); preis = (c[-1] / c[300] - 1) if len(c) > 300 else np.nan
    print(f"{asset}: Preis {c[300]:.0f} -> {c[-1]:.0f} ({preis:+.0%}) | Haupt-Nachbau {len(rb)} Tr. PF {pf(rb):.2f} ({rb.sum():+.1f} R) | "
          f"Zufalls-Long im Aufwaertstrend ({n} Tr.): PF Median {np.nanmedian(zp):.2f} (10-90 %: {np.nanquantile(zp, 0.1):.2f}-{np.nanquantile(zp, 0.9):.2f}) | "
          f"Rang Haupt-Nachbau {np.mean(zp < pf(rb)):.0%}", flush=True)
    del c1, hi, lo
