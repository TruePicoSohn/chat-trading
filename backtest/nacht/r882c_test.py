# r882c: Nacht-Orderflow als ORB-Hilfe, Test NUR Jahr 2. Vorab r882_vorab.json. Aufruf: cd backtest/nacht && python3 r882c_test.py
import numpy as np, pandas as pd
from math import erf, sqrt
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
M = pd.read_parquet("r882_mnq_tag.parquet"); X = pd.read_parquet("r866_trades.parquet"); O = X[X.bot == "ORB"].set_index("tag")[["d", "R"]].join(M, how="inner")
for jahr, B in (("Jahr 1 (gesehen)", O[O.index < "2025-12-01"]), ("JAHR 2 (Test)", O[O.index >= "2025-12-01"])):
    print(f"\n{jahr}: {len(B)} ORB-Trades, Mittel {B.R.mean():+.3f} R, PF {pf(B.R):.2f}")
    for k, ag in (("N1", np.sign(B.on_imb) == B.d), ("N2", (np.sign(B.on_imb) == B.d) & (np.sign(B.on_imb) == np.sign(B.on_ret)))):
        ag = ag.values; a, b = B.R[ag], B.R[~ag]; t = (a.mean() - b.mean()) / sqrt(a.var() / len(a) + b.var() / len(b)); w = B.R * np.where(ag, 1.5, 0.5)
        ok = pw(t) < 0.025 and sh(w) > sh(B.R) and pf(a) > pf(B.R)
        print(f"  {k}: zustimmend {a.mean():+.3f} R (n {len(a)}, PF {pf(a):.2f}) | Rest {b.mean():+.3f} R (n {len(b)}, PF {pf(b):.2f}) | p {pw(t):.4f} | Sharpe {sh(B.R):.3f} -> {sh(w):.3f} | Summe {B.R.sum():+.1f} -> hart {a.sum():+.1f} / Gewicht {w.sum():+.1f}"
              + (f" | {'BESTANDEN' if ok else 'nicht bestanden'}" if "Test" in jahr else ""))
