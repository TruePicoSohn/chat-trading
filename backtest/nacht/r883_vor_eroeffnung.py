# r883: Vor-Eroeffnungs-Bewegung 09:00-09:30 in ORB-Richtung, NQ-1-Min 2010-2024 (unberuehrt). Vorab r883_vorab.json. Aufruf: cd backtest/nacht && python3 r883_vor_eroeffnung.py
import glob, numpy as np, pandas as pd
from math import erf, sqrt
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); K.index = ny; mi = ny.hour * 60 + ny.minute
o900 = K.o[mi == 540]; o930 = K.o[mi == 570]; o900.index = o900.index.normalize(); o930.index = o930.index.normalize()
X = pd.read_parquet("r866_trades.parquet"); B = X[X.bot == "ORB"].set_index("tag")[["d", "R"]]; B["vor"] = np.sign(o930 - o900).reindex(B.index)
B = B[(B.index < "2024-11-23") & B.vor.notna() & (B.vor != 0)]
print(f"r883 - ORB-Trades mit Vor-Eroeffnungs-Bewegung: {len(B)} ({B.index.min().date()} - {B.index.max().date()}); 'mit' bei {(B.vor == B.d).mean():.0%}")
erg = {}
for nm, x in (("2010-2024 gesamt", B), ("2010-2017", B[B.index.year <= 2017]), ("2018-2024", B[B.index.year >= 2018])):
    ag = (x.vor == x.d).values; a, b = x.R[ag], x.R[~ag]; t = (a.mean() - b.mean()) / sqrt(a.var() / len(a) + b.var() / len(b)); w = x.R * np.where(ag, 1.5, 0.5)
    erg[nm] = (a.mean() > b.mean(), pw(t), sh(w) > sh(x.R))
    print(f"  {nm:17s}: mit {a.mean():+.3f} R (n {len(a)}, PF {pf(a):.2f}) | gegen {b.mean():+.3f} R (n {len(b)}, PF {pf(b):.2f}) | p {pw(t):.5f} | Sharpe {sh(x.R):.3f} -> {sh(w):.3f} | Summe {x.R.sum():+.0f} -> hart {a.sum():+.0f} / Gewicht {w.sum():+.0f}")
    for j, g in x.groupby(x.index.year):
        pass
ok = erg["2010-2024 gesamt"][1] < 0.01 and erg["2010-2017"][0] and erg["2018-2024"][0] and erg["2010-2017"][2] and erg["2018-2024"][2]
J = B.assign(mit=(B.vor == B.d)).groupby([B.index.year, "mit"]).R.mean().unstack(); print("  je Jahr (gegen / mit): " + " ".join(f"{j}:{r[False]:+.2f}/{r[True]:+.2f}" for j, r in J.iterrows()))
print(f"  Jahre mit 'mit' > 'gegen': {(J[True] > J[False]).sum()} von {len(J)}")
print(f"=============== ERGEBNIS r883: {'BESTANDEN' if ok else 'nicht bestanden'}")
