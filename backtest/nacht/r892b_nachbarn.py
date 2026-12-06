# r892b (Diagnose): Nachbarn fuer B1 (BTC T1 Trend-Konsens adaptiv) und G1 (Gold gegen Trend adaptiv). Aufruf: cd backtest/nacht && python3 r892b_nachbarn.py
import numpy as np, pandas as pd
src = open("r892_adaptiv2.py").read(); exec(src[:src.index("lv = lambda")]); RICHT = ["D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "W1", "W2", "H1", "H4", "G1"]
def adaptiv_w(R, b, n, hi, lo):
    w = np.ones(len(R)); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = hi if b[i] else lo
    return w
kons = sum((Bt[f] == Bt.d).astype(int) - (Bt[f] == -Bt.d).astype(int) for f in RICHT)
print("B1 BTC T1 Trend-Konsens: Schwelle / Rueckblick / Gewicht | Sharpe gesamt | bis 2022 | ab 2023 | Summe-Diff R | p")
pos = 0; n_ = 0
for th in (6, 8, 10):
    for n in (40, 60, 100):
        for hi, lo in ((1.5, 0.5), (1.25, 0.75), (2.0, 0.0)):
            R = Bt.R; w = adaptiv_w(R, kons >= th, n, hi, lo); g = R * w; R2, g2 = R.iloc[100:], g.iloc[100:]; d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
            h1, h2 = R2.index.year <= 2022, R2.index.year > 2022; beide = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2]); pos += beide; n_ += 1
            print(f"  {th:2d} / {n:3d} / {hi}-{lo} | {sh(R2):.3f}->{sh(g2):.3f} | {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | {d.sum():+5.1f} | {pw(t):.3f} {'beide' if beide else ''}")
print(f"  -> in beiden Haelften besser: {pos} von {n_}")
pos = 0; n_ = 0; print("\nG1 Gold gegen Trend (SMA20/50/200): Rueckblick / Gewicht | Sharpe gesamt | bis 2017 | ab 2018 | Summe-Diff | p")
for f in ("D1", "D2", "D3"):
    for n in (60, 100, 150):
        R = G.R; w = adaptiv_w(R, G[f] == -G.d, n, 1.5, 0.5); g = R * w; R2, g2 = R.iloc[150:], g.iloc[150:]; d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
        h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; beide = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2]); pos += beide; n_ += 1
        print(f"  {f} / {n:3d} | {sh(R2):.3f}->{sh(g2):.3f} | {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | {d.sum():+6.1f} | {pw(t):.3f} {'beide' if beide else ''}")
print(f"  -> in beiden Haelften besser: {pos} von {n_}")
