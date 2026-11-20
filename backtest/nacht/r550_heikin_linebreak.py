# Runde 550: Heikin-Ashi (Tag) und 3-Linien-Break (Tag) auf NAS100 2017-26, S&P 2018-26, Gold 2009-26 (Tages-OHLC der Sitzung aus Ticks).
# HA-Trend: Einstieg bei Farbwechsel (nach >= M gleichfarbigen HA-Kerzen), Ausstieg beim Gegenwechsel, L/S und nur Long.
# HA-MR: nach N roten HA-Kerzen ueber SMA200 kaufen (naechste Eroeffnung), raus bei erster gruener HA-Kerze (max 10 Tage).
# 3LB: Umkehrsignal des 3-Linien-Breaks -> Position in neue Richtung (L/S und nur Long), raus bei Gegenumkehr.
# Kosten Spread + 4 %/Jahr Finanzierung; Kontrolle: Zufallsrichtung (L/S) bzw. Zufalls-Long gleicher Haltedauer (Long/MR).
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from ict_bausteine import kerzen
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
rng = np.random.default_rng(550)
MAERKTE = {"NAS100": ([f"NQH{j}" for j in range(17, 27)], 2.0, (570, 960)), "SP500": ([f"SPH{j}" for j in range(18, 27)], 0.8, (570, 960)),
           "Gold": ([f"XAUH{j:02d}" for j in range(9, 27)], 0.35, None)}
def tages_ohlc(qs, fenster):
    K = pd.concat([kerzen(q, 1) for q in qs]); K = K[~K.index.duplicated()].sort_index(); ny = pd.to_datetime(K.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
    mi = (ny.hour * 60 + ny.minute).to_numpy()
    if fenster: m = (mi >= fenster[0]) & (mi < fenster[1]); tag = ny.strftime("%Y-%m-%d")
    else: m = mi < 1010; m |= mi >= 1080; tag = (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d")
    D = K[m].groupby(np.asarray(tag)[m]).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")); D.index = pd.to_datetime(D.index); return D[D.index.day_of_week < 5]
def bewerte(D, T, spread, name, art, kontrolle_ls):
    if len(T) < 15: return None
    o, c = D.o.to_numpy(), D.c.to_numpy(); E = np.array([t[0] for t in T]); X = np.array([t[1] for t in T]); Dd = np.array([t[2] for t in T], float)
    tage = (D.index[X] - D.index[E]).days.to_numpy(); R = (Dd * (c[X] - o[E]) - spread) / o[E] - 0.04 / 365 * tage
    if kontrolle_ls: dz = rng.choice([-1.0, 1.0], len(E)); Rz = (dz * (c[X] - o[E]) - spread) / o[E] - 0.04 / 365 * tage
    else:
        ok = (D.c > D.c.rolling(200).mean()).to_numpy(); kand = np.flatnonzero(ok[:-12]); w = rng.choice(kand, len(E)) + 1; xw = np.minimum(w + (X - E), len(c) - 1)
        Rz = (c[xw] - o[w] - spread) / o[w] - 0.04 / 365 * (D.index[xw] - D.index[w]).days.to_numpy()
    j = pd.Series(R).groupby(D.index[E].year).sum()
    print(f"  {name:7s} {art:28s}: {len(R):4d} Tr, Schnitt {R.mean() * 100:+.2f} %, Treffer {(R > 0).mean():.0%}, PF {pf(R):.2f}, Jahre plus {(j > 0).sum()}/{len(j)} | Kontrolle PF {pf(Rz):.2f}", flush=True)
if __name__ == "__main__":
    for name, (qs, spread, fen) in MAERKTE.items():
        D = tages_ohlc(qs, fen); o, h, l, c = (D[x].to_numpy() for x in "ohlc"); n = len(c)
        hc = (o + h + l + c) / 4; ho = np.empty(n); ho[0] = (o[0] + c[0]) / 2
        for i in range(1, n): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
        gruen = hc > ho; ok = (D.c > D.c.rolling(200).mean()).to_numpy()
        for M in (1, 2, 3):
            for nur_long in (False, True):
                T = []; i = M; pos = 0; e = 0
                while i < n - 1:
                    wechsel = gruen[i] != gruen[i - 1] and all(gruen[i - k] == gruen[i - 1] for k in range(1, M + 1))
                    if pos != 0 and gruen[i] != (pos == 1): T.append((e, i, pos)); pos = 0
                    if pos == 0 and wechsel and (gruen[i] or not nur_long): pos = 1 if gruen[i] else -1; e = i + 1
                    i += 1
                T = [t for t in T if t[1] > t[0]]
                bewerte(D, T, spread, name, f"HA-Trend M{M} {'nur Long' if nur_long else 'L/S'}", not nur_long)
        for N in (2, 3, 4):
            T = []; i = N
            while i < n - 2:
                if ok[i] and all(not gruen[i - k] for k in range(N)):
                    e = i + 1; x = None
                    for j in range(e, min(n, e + 11)):
                        if gruen[j] or j == e + 10: x = j; break
                    if x is None: break
                    T.append((e, x, 1)); i = x + 1
                else: i += 1
            bewerte(D, T, spread, name, f"HA-MR {N} rote ueber SMA200", False)
        # 3-Linien-Break
        linien = [c[0]]; richt = 0; umk = np.zeros(n, int)
        for i in range(1, n):
            hoch, tief = max(linien[-3:]), min(linien[-3:])
            if richt >= 0 and c[i] > linien[-1]: linien.append(c[i]); richt = 1 if richt == 1 else (1 if c[i] > hoch or richt == 0 else richt)
            elif richt <= 0 and c[i] < linien[-1]: linien.append(c[i]); richt = -1 if richt == -1 else (-1 if c[i] < tief or richt == 0 else richt)
            elif richt == 1 and c[i] < tief: linien.append(c[i]); richt = -1; umk[i] = -1
            elif richt == -1 and c[i] > hoch: linien.append(c[i]); richt = 1; umk[i] = 1
        for nur_long in (False, True):
            T = []; pos = 0; e = 0
            for i in range(1, n - 1):
                if umk[i] != 0:
                    if pos != 0: T.append((e, i, pos)); pos = 0
                    if umk[i] == 1 or not nur_long: pos = umk[i]; e = i + 1
            T = [t for t in T if t[1] > t[0]]
            bewerte(D, T, spread, name, f"3-Linien-Break {'nur Long' if nur_long else 'L/S'}", not nur_long)
