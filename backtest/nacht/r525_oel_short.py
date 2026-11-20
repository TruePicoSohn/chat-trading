# Runde 525: Gegenpruefung des Nachtrag-Funds aus r524: Rohoel NUR SHORT im Abwaertstrend (Schluss < EMA, RSI kreuzt Schwelle von oben, Stop k*ATR, Ziel RR),
# WTI-Ticks 2017-2023, 1-s-Ausfuehrung, MCL-Kosten. Nachbarschaft (TF 30/60/120, EMA 100/150/200, RSI 60/65/70, Stop 1,5/2/2,5, RR 1,5/2/3) und
# Kontrolle: zufaellige Shorts im Abwaertstrend (gleiche Ausstiege) -> trennt Timing von "Abwaertstrend haelt an".
import sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from r509_david_vier_jahre import kerzen_srv, indik, handel
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
K = 0.045; rng = np.random.default_rng(525); zeilen = []; ktr = []
for asset in [f"OIL{j}" for j in range(17, 24)]:
    jahr = 2000 + int(asset[-2:]); s0, c1, hi, lo, *_ = raster(asset)
    for tf in (30, 60, 120):
        a = kerzen_srv(asset, tf); s_next = a.s_last.to_numpy().astype(np.int64) + 1
        for en in (100, 150, 200):
            c, e, rsi, at = indik(a, en); ok = (np.arange(len(c)) >= 2 * en) & np.isfinite(at); rp = np.roll(rsi, 1); dn = ok & (c < e)
            for lvl, mult, rr in itertools.product((60, 65, 70), (1.5, 2.0, 2.5), (1.5, 2.0, 3.0)):
                idx = np.flatnonzero(dn & (rp >= lvl) & (rsi < lvl))
                if len(idx) < 3: continue
                R, _ = handel(s0, c1, hi, lo, s_next[idx], -np.ones(len(idx), np.int64), mult * at[idx], rr, False, K, 99.0); r = R[np.isfinite(R)]
                zeilen.append(dict(jahr=jahr, tf=tf, ema=en, rsi=lvl, mult=mult, rr=rr, n=len(r), R=r.sum(), pf=pf(r)))
                if tf == 60 and en == 150 and lvl == 65 and mult == 2.0 and rr == 2.0:
                    kand = np.flatnonzero(dn); zp = []
                    for _ in range(300):
                        w = np.sort(rng.choice(kand, min(len(kand), 3 * len(r)), replace=False))
                        Rz, _ = handel(s0, c1, hi, lo, s_next[w], -np.ones(len(w), np.int64), mult * at[w], rr, False, K, 99.0); zp.append(pf(Rz[np.isfinite(Rz)][:len(r)]))
                    ktr.append(dict(jahr=jahr, n=len(r), pf=pf(r), zufall_median=np.nanmedian(zp), rang=np.mean(np.array(zp) < pf(r))))
    print(asset, "fertig", flush=True); del c1, hi, lo
Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r525_oel_short.csv", index=False); key = ["tf", "ema", "rsi", "mult", "rr"]
P = Z.pivot_table(index=key, columns="jahr", values="pf"); S = Z.pivot_table(index=key, columns="jahr", values="R"); plus = (P > 1).sum(axis=1)
print(f"\nNur Short, {len(P)} Nachbarn | PF>1 je Jahr: " + " ".join(f"{j}:{(P[j] > 1).mean():.0%}" for j in P.columns))
print(f"Jahre plus Median {plus.median():.0f}/7, >=6/7: {(plus >= 6).mean():.0%} | Gewinn 7 J.: {(S.sum(axis=1) > 0).mean():.0%} | Median {S.sum(axis=1).median():+.1f} R")
for col in key: print(f"  {col}: " + " | ".join(f"{k_}: {(v.groupby(key).R.sum() > 0).mean():.0%} plus, Median {v.groupby(key).R.sum().median():+.1f} R" for k_, v in Z.groupby(col)))
Kd = pd.DataFrame(ktr); print("\nKontrolle (Basis H1/EMA150/RSI65/2ATR/2R) gegen zufaellige Shorts im Abwaertstrend:"); print(Kd.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
print(f"Rang im Mittel {Kd.rang.mean():.0%}")
