# Runde 551: Strenge Pruefung Heikin-Ashi-Funde (r550): Ein- UND Ausstieg erst zur naechsten Eroeffnung nach dem Signal (kein Vorgriff). Je Jahr, Zufalls-Kontrolle 300x,
# Nachbarn (HA aus Tageskerzen, glatte HA = HA der HA "M"), Gold 2009-26, S&P 2018-26, NQ 2017-26. Kosten Spread + 4 %/Jahr.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r550_heikin_linebreak import tages_ohlc, MAERKTE
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
rng = np.random.default_rng(551)
def ha(o, h, l, c):
    n = len(c); hc = (o + h + l + c) / 4; ho = np.empty(n); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, n): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    return ho, np.maximum.reduce([h, ho, hc]), np.minimum.reduce([l, ho, hc]), hc
for name, (qs, spread, fen) in MAERKTE.items():
    D = tages_ohlc(qs, fen); o, h, l, c = (D[x].to_numpy() for x in "ohlc"); n = len(c); ok200 = (D.c > D.c.rolling(200).mean()).to_numpy()
    for glatt in (1, 2):
        ho, hh, hl, hc = ha(o, h, l, c)
        if glatt == 2: ho, hh, hl, hc = ha(ho, hh, hl, hc)
        gruen = hc > ho
        for modus in ("L/S", "nur Long", "nur Short"):
            T = []; pos = 0; e = 0
            for i in range(1, n - 1):
                if pos != 0 and gruen[i] != (pos == 1): T.append((e, i + 1, pos)); pos = 0       # Ausstieg naechste Eroeffnung
                if pos == 0 and gruen[i] != gruen[i - 1]:
                    d = 1 if gruen[i] else -1
                    if (modus == "nur Long" and d == -1) or (modus == "nur Short" and d == 1): continue
                    pos = d; e = i + 1
            E = np.array([t[0] for t in T]); X = np.array([t[1] for t in T]); Dd = np.array([t[2] for t in T], float)
            tage = (D.index[X] - D.index[E]).days.to_numpy(); R = (Dd * (o[X] - o[E]) - spread) / o[E] - 0.04 / 365 * tage
            zz = []
            for _ in range(300):
                if modus == "L/S": dz = rng.choice([-1.0, 1.0], len(E)); zz.append(pf((dz * (o[X] - o[E]) - spread) / o[E] - 0.04 / 365 * tage))
                else:
                    w = rng.integers(200, n - 30, len(E)); xw = np.minimum(w + (X - E), n - 1); zz.append(pf((Dd * (o[xw] - o[w]) - spread) / o[w] - 0.04 / 365 * (D.index[xw] - D.index[w]).days.to_numpy()))
            j = pd.Series(R).groupby(D.index[E].year).sum()
            print(f"{name:7s} HA{'' if glatt == 1 else '-geglaettet'} {modus:9s}: {len(R):4d} Tr ({len(R) / (n / 252):.0f}/J), Schnitt {R.mean() * 100:+.2f} %, Treffer {(R > 0).mean():.0%}, PF {pf(R):.2f}, "
                  f"Jahre plus {(j > 0).sum()}/{len(j)}, Rang gegen Zufall {np.mean(np.array(zz) < pf(R)):.0%} | letzte 5 J.: " + " ".join(f"{y}:{v * 100:+.0f}%" for y, v in j.tail(5).items()), flush=True)
