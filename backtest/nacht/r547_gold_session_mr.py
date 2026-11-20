# Runde 547: Gold-Mean-Reversion als EINZEL-SITZUNG (MFFU-tauglich, MGC): Signal am Sitzungsschluss 16:50 (RSI2<10/15/20 bzw. 3 tiefere Schluesse, mit/ohne SMA200),
# Kauf zur naechsten Sitzungseroeffnung (18:00), Verkauf 16:50 am Ende dieser Sitzung. Gold 2009-2026 aus Ticks. MGC: 10 $/Pkt, Kosten 0,35 $ Spread + 2,48 $ Gebuehr = 0,6 Pkt.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r539_tages_meanrev import tagesdaten, M, rsi2
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
qs, _, (auf, zu) = M["Gold"]; D = tagesdaten(qs, auf, zu); c = D.c; sitz = (D.c - D.o - 0.6) * 10.0     # $ je MGC je Sitzung
r = rsi2(c); ok = c > c.rolling(200).mean(); dn = (c < c.shift(1)) & (c.shift(1) < c.shift(2)) & (c.shift(2) < c.shift(3))
alle = sitz.iloc[200:]
print(f"Alle Sitzungen: Schnitt {alle.mean():+.1f} $/MGC, PF {pf(alle.to_numpy()):.2f}")
for name, sig in (("RSI2<10", r < 10), ("RSI2<15", r < 15), ("RSI2<20", r < 20), ("3 Down", dn)):
    for filt in ("ohne", "SMA200"):
        s = (sig & ok) if filt == "SMA200" else sig; s = s.shift(1).fillna(False).astype(bool); s.iloc[:200] = False
        x = sitz[s]; j = x.groupby(x.index.year).sum()
        print(f"  {name:8s} {filt:6s}: {len(x):4d} Sitzungen, Schnitt {x.mean():+6.1f} $/MGC, Treffer {(x > 0).mean():.0%}, PF {pf(x.to_numpy()):.2f}, Jahre plus {(j > 0).sum()}/{len(j)}", flush=True)
