# Runde 266b: Deflated Sharpe der Swing-Bots (r265) - Versuche = Varianten der Swing-Maschine je Markt x 3 Modi.
import sys, os, math; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from scipy.stats import norm, skew, kurtosis
exec(open("nacht/r265.py").read().split("pf = lambda")[0])
B = bot(); d_ = B.groupby("dt").usd.sum(); idx = pd.bdate_range(B.dt.min(), B.dt.max()).strftime("%Y-%m-%d"); r = d_.reindex(idx).fillna(0).to_numpy()
T_ = len(r); sr = r.mean() / r.std(); g3 = skew(r); g4 = kurtosis(r, fisher=False); emc = 0.5772156649
for n_tr in (100_000, 1_000_000):
    sr0 = np.sqrt(1.0 / T_) * ((1 - emc) * norm.ppf(1 - 1 / n_tr) + emc * norm.ppf(1 - 1 / (n_tr * math.e)))
    print(f"Swing-Bot {MARKT} ({MODUS}): Sharpe/Jahr {sr * np.sqrt(252):.2f} | {n_tr:,} Versuche -> DSR {norm.cdf((sr - sr0) * np.sqrt(T_ - 1) / np.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2)):.3f}")
