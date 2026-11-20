# Runde 546: Gegenstueck fuer fallende Maerkte: Mean-Reversion SHORT unter SMA200 (RSI2 > 85/90/95 -> Short naechste Eroeffnung, raus Schluss < SMA5, max 10 Tage).
# NAS100/US500 aus Ticks. Soll die Luecken (z. B. 2022) des Long-Portfolios fuellen. Kosten wie r539.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r539_tages_meanrev import tagesdaten, M, rsi2
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
for name, key, spread in (("NAS100", "NAS100", 2.0), ("US500", "SP500", 0.8)):
    qs, _, (auf, zu) = M[key]; D = tagesdaten(qs, auf, zu); c = D.c; cv, ov = c.to_numpy(), D.o.to_numpy(); s5 = c.rolling(5).mean().to_numpy()
    unter = (c < c.rolling(200).mean()).to_numpy(); r = rsi2(c).to_numpy(); n = len(cv)
    for thr in (85, 90, 95):
        for filt in ("unter SMA200", "ohne Filter"):
            sig = (r > thr) & (unter if filt == "unter SMA200" else np.ones(n, bool)); sig[:200] = False; i = 0; T = []
            while i < n - 2:
                if not sig[i]: i += 1; continue
                e_i = i + 1; x_i = None
                for jj in range(e_i, min(n, e_i + 11)):
                    if cv[jj] < s5[jj] or jj == e_i + 10: x_i = jj; break
                if x_i is None: break
                T.append((D.index[e_i], (ov[e_i] - cv[x_i] - spread) / ov[e_i])); i = x_i + 1
            if len(T) < 8: print(f"{name} RSI2>{thr} {filt}: nur {len(T)} Trades"); continue
            R = np.array([t[1] for t in T]); j = pd.Series(R).groupby([t[0].year for t in T]).sum()
            print(f"{name} Short RSI2>{thr} {filt:12s}: {len(R):3d} Tr, Schnitt {R.mean() * 100:+.2f} %, Treffer {(R > 0).mean():.0%}, PF {pf(R):.2f}, Jahre plus {(j > 0).sum()}/{len(j)} | " + " ".join(f"{y}:{v * 100:+.1f}%" for y, v in j.items()), flush=True)
