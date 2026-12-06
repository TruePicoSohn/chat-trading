# r893b (Diagnose): Nachbarn fuer Kern-A adaptiv - Fenster x Rueckblick. Aufruf: cd backtest/nacht && python3 r893b_nachbarn.py
import glob, zipfile, numpy as np, pandas as pd
src = open("r893_kern_adaptiv.py").read(); exec(src[:src.index('KA["best"]')])
print("Fenster      Rueckblick | Sharpe gesamt | bis 2017 | ab 2018 | Summe-Diff R | p | beide")
n_ok = 0; n_all = 0
for von in (510, 540, 555):
    ov = K.o[mi == von]; ov.index = ov.index.normalize(); X = KA.copy(); X["best"] = np.sign((o930 - ov).reindex(X.index)) == X.d; X = X.dropna(); X = X[X.d != 0]
    for n in (150, 250, 500):
        R, b = X.R, X.best.astype(bool); w = adaptiv(R, b, n); g = R * w; R2, g2 = R.iloc[500:], g.iloc[500:]; d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
        h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; beide = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2]); n_ok += beide; n_all += 1
        print(f"{von // 60:02d}:{von % 60:02d}-09:30  {n:4d}      | {sh(R2):.3f}->{sh(g2):.3f} | {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | {d.sum():+6.0f} | {pw(t):.4f} | {'ja' if beide else '-'}")
print(f"-> in beiden Haelften besser: {n_ok} von {n_all}")
