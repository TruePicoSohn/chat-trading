# Runde 517: Haupt-Bot-Logik (nur Long: Schluss > EMA150, RSI14 kreuzt 35 nach oben, Stop 2*ATR14, Ziel 2R) auf NAS100-H1, 9 Jahre Ticks (2017-2025),
# Kosten 2,0 Punkte (CFD-Spread ~1,5 + Schlupf), frei halten (CFD/Vantage) und flat 16:00 (MFFU). Kontrolle: zufaellige Longs im Aufwaertstrend (300x).
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from r509_david_vier_jahre import kerzen_srv, indik
from r513_haupt_nachbarn import handel_l
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
rng = np.random.default_rng(517)
def flat16(sec):
    ny = pd.DatetimeIndex(pd.to_datetime(sec, unit="s", utc=True)).tz_convert("America/New_York")
    f = ny.normalize() + pd.Timedelta(hours=16); f = f.where(ny < f, f + pd.Timedelta(days=1))
    return ((f.tz_convert("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).to_numpy().astype(np.int64)
for asset in [f"NQH{j}" for j in range(17, 26)]:
    s0, c1, hi, lo, *_ = raster(asset); a = kerzen_srv(asset, 60); s_next = a.s_last.to_numpy().astype(np.int64) + 1
    c, e, rsi, atr = indik(a, 150); ok = (np.arange(len(c)) >= 300) & np.isfinite(atr); up = (c > e) & ok; rp = np.roll(rsi, 1)
    sig = np.flatnonzero(up & (rp <= 35) & (rsi > 35)); zeile = f"{asset}: Kurs {c[300]:.0f}->{c[-1]:.0f} ({c[-1] / c[300] - 1:+.0%})"
    for mf in (False, True):
        sec = s_next[sig]; R, _ = handel_l(s0, c1, hi, lo, sec, 2.0 * atr[sig], 2.0, flat16(sec), mf, 2.0); rb = R[np.isfinite(R)]
        kand = np.flatnonzero(up); zp = []
        for _ in range(200):
            w = np.sort(rng.choice(kand, min(len(kand), 3 * max(1, len(rb))), replace=False)); sw = s_next[w]
            Rz, _ = handel_l(s0, c1, hi, lo, sw, 2.0 * atr[w], 2.0, flat16(sw), mf, 2.0); zp.append(pf(Rz[np.isfinite(Rz)][:len(rb)]))
        zeile += f" | {'flat16' if mf else 'frei'}: {len(rb)} Tr. PF {pf(rb):.2f} {rb.sum():+.1f}R (Zufall Median {np.nanmedian(zp):.2f}, Rang {np.mean(np.array(zp) < pf(rb)):.0%})"
    print(zeile, flush=True); del c1, hi, lo
