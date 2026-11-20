# Runde 540: Nachbarschaft der Index-Mean-Reversion (nur Einstieg naechste Eroeffnung = kein Vorgriff) und MFFU-Variante (Kauf 09:30, Verkauf 16:00 gleicher Tag).
# Gitter: RSI-Laenge 2/3, Schwelle 5/10/15/20/25, Trendfilter keiner/SMA100/SMA200, Ausstieg Schluss>SMA5 / >SMA10 / RSI>50 / RSI>70 / erster hoeherer Schluss, max. 5/10 Tage.
import sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r539_tages_meanrev import tagesdaten, M
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
def rsi(c, n):
    d = c.diff(); g = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); v = (-d).clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + g / v.replace(0, np.nan))
for name in ("NAS100", "SP500"):
    qs, spread, (auf, zu) = M[name]; D = tagesdaten(qs, auf, zu); c = D.c; cv, ov = c.to_numpy(), D.o.to_numpy(); n = len(cv); jahre_idx = D.index.year.to_numpy()
    zeilen = []
    for rl, thr, tf, ex, mx in itertools.product((2, 3), (5, 10, 15, 20, 25), (0, 100, 200), ("SMA5", "SMA10", "RSI50", "RSI70", "hoeher"), (5, 10)):
        r = rsi(c, rl).to_numpy(); ok = np.ones(n, bool) if tf == 0 else (c > c.rolling(tf).mean()).to_numpy().copy(); ok[:200] = False
        s5, s10 = c.rolling(5).mean().to_numpy(), c.rolling(10).mean().to_numpy()
        aus = {"SMA5": lambda j: cv[j] > s5[j], "SMA10": lambda j: cv[j] > s10[j], "RSI50": lambda j: r[j] > 50, "RSI70": lambda j: r[j] > 70, "hoeher": lambda j: cv[j] > cv[j - 1]}[ex]
        sig = (r < thr) & ok; i = 0; R = []; J = []
        while i < n - 2:
            if not sig[i]: i += 1; continue
            e_i = i + 1; e = ov[e_i]; x_i = None
            for jj in range(e_i, min(n, e_i + mx + 1)):
                if aus(jj) or jj == e_i + mx: x_i = jj; break
            if x_i is None: break
            R.append((cv[x_i] - e - spread) / e - 0.04 / 365 * (D.index[x_i] - D.index[e_i]).days); J.append(jahre_idx[e_i]); i = x_i + 1
        if len(R) < 15: continue
        R = np.array(R); jp = pd.Series(R).groupby(J).sum()
        zeilen.append(dict(rl=rl, thr=thr, tf=tf, ex=ex, mx=mx, n=len(R), pf=pf(R), mittel=R.mean() * 100, jahre_plus=(jp > 0).sum(), jahre=len(jp)))
    Z = pd.DataFrame(zeilen); Z.to_csv(f"nacht/r540_{name}.csv", index=False)
    print(f"\n===== {name}: {len(Z)} Nachbarn (Einstieg naechste Eroeffnung) =====")
    print(f"  PF>1: {(Z.pf > 1).mean():.0%} | PF>1,3: {(Z.pf > 1.3).mean():.0%} | Median-PF {Z.pf.median():.2f} | Jahre plus Median {Z.jahre_plus.median():.0f}/{Z.jahre.max()} | Median {Z.mittel.median():+.2f} %/Trade")
    for col in ("rl", "thr", "tf", "ex", "mx"): print(f"  {col}: " + " | ".join(f"{k}: PF {v.pf.median():.2f}, {(v.pf > 1).mean():.0%}>1" for k, v in Z.groupby(col)))
    # MFFU-Variante: Kauf 09:30 Eroeffnung nach Signal, Verkauf 16:00 gleicher Tag
    print("  MFFU-Variante (gleicher Tag, 09:30->16:00):")
    for thr, tf in itertools.product((5, 10, 15, 20, 25), (0, 200)):
        r = rsi(c, 2).to_numpy(); ok = np.ones(n, bool) if tf == 0 else (c > c.rolling(tf).mean()).to_numpy().copy(); ok[:200] = False
        idx = np.flatnonzero(((r < thr) & ok)[:-1]) + 1; R = (cv[idx] - ov[idx] - spread) / ov[idx]; jp = pd.Series(R).groupby(jahre_idx[idx]).sum()
        alle = (cv[201:] - ov[201:] - spread) / ov[201:]
        print(f"    RSI2<{thr:2d} {'SMA200' if tf else 'ohne  '}: {len(R):3d} Tage, Schnitt {R.mean() * 100:+.3f} % (alle Tage {alle.mean() * 100:+.3f} %), Treffer {(R > 0).mean():.0%}, PF {pf(R):.2f}, Jahre plus {(jp > 0).sum()}/{len(jp)}")
