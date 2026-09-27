# Runde 284b: Nachpruefung der MNQ-Gewinner (Pivot Reversal 24h, 15m/60m): Long/Short-Anteil, max. Rueckgang, Vergleich Kaufen-und-Halten, Jahre.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
src = open("nacht/r284.py").read(); exec(src.split("rows = []")[0])
import numba
@numba.njit
def sim2(O, H, L, PH, PL, kost, tick, pv):
    n = len(O); pos = 0; px = 0.0; hp = np.nan; lp = np.nan; le = False; se = False
    tr = np.zeros((n, 3)); k = 0
    for i in range(1, n):
        bL = le and pos <= 0 and H[i] >= hp + tick; bS = se and pos >= 0 and L[i] <= lp - tick
        ev = [(0, 0.0)]; ev.pop()
        if bL and bS:
            if abs(O[i] - hp) <= abs(O[i] - lp): ev = [(1, max(O[i], hp + tick)), (-1, min(O[i], lp - tick))]
            else: ev = [(-1, min(O[i], lp - tick)), (1, max(O[i], hp + tick))]
        elif bL: ev = [(1, max(O[i], hp + tick))]
        elif bS: ev = [(-1, min(O[i], lp - tick))]
        for d, lv in ev:
            f = lv + d * tick
            if pos != 0: tr[k, 0] = i; tr[k, 1] = pos; tr[k, 2] = pos * (f - px) * pv - kost; k += 1
            pos = d; px = f
        if PH[i] == PH[i]: hp = PH[i]; le = True
        elif le and H[i] > hp: le = False
        if PL[i] == PL[i]: lp = PL[i]; se = True
        elif se and L[i] < lp: se = False
    return tr[:k]
d = markt.lade("MNQ").reset_index(drop=True); d["ts"] = pd.to_datetime(d.t, unit="s", utc=True)
print(f"Kaufen und Halten 1 MNQ: {(d.c.iloc[-1] - d.c.iloc[0]) * 2:+,.0f} $ (back-adjusted)")
for tf, lb, rb in (("60min", 2, 1), ("60min", 3, 2), ("15min", 10, 5), ("15min", 5, 3)):
    b = d.set_index("ts").resample(tf, label="left", closed="left").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).dropna().reset_index()
    O, H, L = (b[x].to_numpy(np.float64) for x in "ohl"); hs, ls = pd.Series(H), pd.Series(L)
    c = hs.shift(rb); ph = (c > hs.shift(rb + 1).rolling(lb).max()) & (c >= hs.rolling(rb).max())
    c2 = ls.shift(rb); pl = (c2 < ls.shift(rb + 1).rolling(lb).min()) & (c2 <= ls.rolling(rb).min())
    T = pd.DataFrame(sim2(O, H, L, np.where(ph, c, np.nan), np.where(pl, c2, np.nan), 2.48, 0.25, 2.0), columns=["i", "d", "usd"])
    T["jahr"] = b.ts.iloc[T.i.astype(int)].dt.year.to_numpy(); eq = T.usd.cumsum()
    print(f"\n{tf} Pivot {lb},{rb}: {len(T)} Trades, Summe {T.usd.sum():+,.0f} $, Long {T.usd[T.d > 0].sum():+,.0f} $ | Short {T.usd[T.d < 0].sum():+,.0f} $, "
          f"Treffer {(T.usd > 0).mean():.0%}, max. Rueckgang {(eq - eq.cummax()).min():,.0f} $, groesster Einzelverlust {T.usd.min():,.0f} $")
    print("  je Jahr:", T.groupby("jahr").usd.sum().round().astype(int).to_dict())
