# r891b (Diagnose): Nachbarn des adaptiven Filters A1 - Fenster vor der Eroeffnung x Rueckblick. Aufruf: cd backtest/nacht && python3 r891b_nachbarn.py
import glob, zipfile, numpy as np, pandas as pd
from math import erf, sqrt
src = open("r891_adaptiv.py").read(); exec(src[:src.index("A1 = ")]); exec(src[src.index("def adaptiv"):src.index("for nm, best")])
print("Fenster      Rueckblick | Sharpe Basis -> adaptiv: gesamt | bis 2017 | ab 2018 | Summe-Diff R | p")
for von in (510, 540, 555):
    ov = K.o[mi == von]; ov.index = ov.index.normalize(); best = (np.sign(o930 - ov).reindex(O.index) == O.d)
    for n in (150, 250, 500):
        msk = best.notna(); R = O.R[msk]; b = best[msk].astype(bool); w = adaptiv(R, b, n); g = R * w; gl = R.index[max(n, 500):]
        R2, g2 = R[gl], g[gl]; d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d)); h1, h2 = R2.index.year <= 2017, R2.index.year > 2017
        print(f"{von // 60:02d}:{von % 60:02d}-09:30  {n:4d}      | {sh(R2):.3f}->{sh(g2):.3f} | {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | {d.sum():+6.0f} | {pw(t):.4f}")
