# Runde 513: Nachbarschaft der Haupt-Bot-Logik (nur Long: Schluss > EMA, RSI14 kreuzt Schwelle nach oben, Stop k*ATR14, Ziel RR) auf Gold,
# 9 Jahre echte Ticks (HistData 2013-15, 2021-25; Binance 2026), 1-s-Ausfuehrung, eine Position, Kosten 0,30 $.
# Gitter: TF 30/60/120 min, EMA 100/150/200, RSI 30/35/40, Stop 1,5/2,0/2,5 ATR, RR 1,5/2/3, Halten frei / flat 16:50 NY (MFFU-tauglich).
import sys, itertools, numpy as np, pandas as pd, numba
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from r481_ict_grid import flat_zeit
from r509_david_vier_jahre import kerzen_srv, indik
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
JAHRE = {"XAUH13": 2013, "XAUH14": 2014, "XAUH15": 2015, "XAUH21": 2021, "XAUH22": 2022, "XAUH23": 2023, "XAUH24": 2024, "XAUH25": 2025, "XAU": 2026}

@numba.njit(cache=True)
def handel_l(s0, c, hi, lo, e_sec, e_stopd, rr, e_flat, mit_flat, kosten):
    n = len(c); m = len(e_sec); R = np.full(m, np.nan); t_ein = np.full(m, -1, np.int64); frei = -1
    for k in range(m):
        i = e_sec[k] - s0 + 1
        if i <= frei or i >= n - 2: continue
        ein = c[i]; sd = e_stopd[k]
        if sd <= 0: continue
        sl = ein - sd; tp = ein + rr * sd; fl = e_flat[k] - s0 if mit_flat else n + 10; aus = np.nan; q = i + 1
        while q < n:
            if q >= fl: aus = c[q]; break
            if lo[q] <= sl: aus = min(sl, hi[q]); break
            if hi[q] >= tp: aus = tp; break
            q += 1
        if np.isnan(aus): continue
        R[k] = (aus - ein - kosten) / sd; t_ein[k] = i + s0; frei = q
    return R, t_ein

if __name__ == "__main__":
    zeilen = []
    for asset, jahr in JAHRE.items():
        s0, c1, hi, lo, *_ = raster(asset)
        for tf in (30, 60, 120):
            a = kerzen_srv(asset, tf); s_next = a.s_last.to_numpy().astype(np.int64) + 1
            for ema_n in (100, 150, 200):
                c, e, rsi, atr = indik(a, ema_n); ok = (np.arange(len(c)) >= 2 * ema_n) & np.isfinite(atr); rp = np.roll(rsi, 1)
                for lvl in (30, 35, 40):
                    idx = np.flatnonzero(ok & (c > e) & (rp <= lvl) & (rsi > lvl))
                    if len(idx) < 3: continue
                    sec = s_next[idx]; fl = flat_zeit(sec)
                    for mult, rr, mf in itertools.product((1.5, 2.0, 2.5), (1.5, 2.0, 3.0), (False, True)):
                        R, te = handel_l(s0, c1, hi, lo, sec, mult * atr[idx], rr, fl, mf, 0.30)
                        r = R[np.isfinite(R)]
                        zeilen.append(dict(jahr=jahr, tf=tf, ema=ema_n, rsi=lvl, mult=mult, rr=rr, flat=mf, n=len(r), R=r.sum(), pf=pf(r)))
        print(asset, "fertig", flush=True); del c1, hi, lo
    Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r513_haupt_nachbarn.csv", index=False); key = ["tf", "ema", "rsi", "mult", "rr", "flat"]
    B = Z[(Z.tf == 60) & (Z.ema == 150) & (Z.rsi == 35) & (Z.mult == 2.0) & (Z.rr == 2.0)]
    print("\nBasis (Haupt H1) je Jahr, frei / flat 16:50:"); print(B.pivot_table(index="flat", columns="jahr", values="pf").to_string(float_format=lambda v: f"{v:.2f}"))
    print(B.groupby("flat")[["n", "R"]].sum().to_string())
    for mf, g in Z.groupby("flat"):
        P = g.pivot_table(index=key, columns="jahr", values="pf"); S = g.pivot_table(index=key, columns="jahr", values="R")
        plus = (P > 1).sum(axis=1)
        print(f"\n== {'flat 16:50 NY (MFFU)' if mf else 'frei halten'}: {len(P)} Nachbarn | PF>1 je Jahr: " + " ".join(f"{j}:{(P[j] > 1).mean():.0%}" for j in P.columns))
        print(f"   Jahre im Plus je Nachbar: Median {plus.median():.0f}/9, >= 7/9: {(plus >= 7).mean():.0%}, >= 8/9: {(plus >= 8).mean():.0%} | Gewinn ueber 9 Jahre: {(S.sum(axis=1) > 0).mean():.0%} | "
              f"Median Summe {S.sum(axis=1).median():+.1f} R")
        for col in ("tf", "ema", "rsi", "mult", "rr"):
            print(f"   {col}: " + " | ".join(f"{k}: {(v.groupby(key).R.sum() > 0).mean():.0%} plus, Median {v.groupby(key).R.sum().median():+.1f} R" for k, v in g.groupby(col)))
