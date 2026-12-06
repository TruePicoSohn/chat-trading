# r898 (Diagnose): Nachbarn auf NAS100-CFD (Fenster x Rueckblick) + Anteil aktiver Filter-Tage je Jahr. Aufruf: cd backtest/nacht && python3 r898_cfd_nachbarn.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
s95 = open("r895_cfd.py").read(); exec(s95[:s95.index("out = []")])
pre_o = {v: K.o[K.m == v] for v in (510, 540, 555)}
for v in pre_o: s = pre_o[v]; s.index = s.index.normalize(); pre_o[v] = s[~s.index.duplicated()]
o930 = K.o[K.m == 570]; o930.index = o930.index.normalize(); o930 = o930[~o930.index.duplicated()]
def adaptiv_info(R, b, n):
    w = np.ones(len(R)); akt = np.zeros(len(R), bool); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = 1.5 if b[i] else 0.5; akt[i] = True
    return w, akt
print("Strat Fenster      N   | Sharpe gesamt | bis 2019 | ab 2020 | Summe-Diff | p | beide")
for nm in ("ORB", "KA"):
    D0 = pd.DataFrame(Z[nm]).set_index("tag").sort_index(); ok = 0
    for v in (510, 540, 555):
        D = D0.copy(); D["b"] = np.sign(o930 - pre_o[v]).reindex(D.index) == D.d
        for n in (150, 250, 500):
            w, akt = adaptiv_info(D.R, D.b, n); g = D.R * w; R2, g2 = D.R.iloc[500:], g.iloc[500:]; d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
            h1, h2 = R2.index.year <= 2019, R2.index.year >= 2020; beide = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2]); ok += beide
            print(f"{nm:3s}  {v // 60:02d}:{v % 60:02d}-09:30 {n:3d} | {sh(R2):.3f}->{sh(g2):.3f} | {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | {d.sum():+6.0f} | {pw(t):.4f} | {'ja' if beide else '-'}")
            if v == 540 and n == 250: aktiv = pd.Series(akt, index=D.index)
    print(f"  -> {nm}: in beiden Haelften besser {ok} von 9")
    print(f"  {nm} Filter aktiv je Jahr (09:00-Fenster, N 250): " + " ".join(f"{j}:{a:.0%}" for j, a in aktiv.groupby(aktiv.index.year).mean().items()))
