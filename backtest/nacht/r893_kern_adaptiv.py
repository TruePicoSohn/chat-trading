# r893: adaptiver Vor-Eroeffnungs-Filter fuer Kern-A. Vorab r893_vorab.json. Aufruf: cd backtest/nacht && python3 r893_kern_adaptiv.py
import glob, zipfile, numpy as np, pandas as pd
src = open("r891_adaptiv.py").read(); exec(src[:src.index("A1 = ")]); exec(src[src.index("def adaptiv"):src.index("for nm, best")])
c944 = K.c[mi == 584]; c944.index = c944.index.normalize()
N = pd.read_parquet("r849_nasdaq.parquet")["KA|Basis"].dropna(); KA = pd.DataFrame({"R": N}); KA["d"] = np.sign((c944 - o930).reindex(KA.index))
KA["best"] = np.sign((o930 - o900).reindex(KA.index)) == KA.d; KA = KA.dropna(); KA = KA[KA.d != 0]
R, b = KA.R, KA.best.astype(bool); w = adaptiv(R, b, 250); g = R * w; R2, g2 = R.iloc[250:], g.iloc[250:]; d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; ok = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2]) and pw(t) < 0.05
print(f"r893 - Kern-A adaptiv: {len(R2)} Trades ({R2.index[0].date()} - {R2.index[-1].date()}), Filter aktiv {(w[250:] != 1).mean():.0%}")
for lab, m in (("gesamt", slice(None)), ("bis 2017", h1), ("ab 2018", h2)):
    print(f"  {lab:9s}: Basis Sharpe {sh(R2[m]):.3f} PF {pf(R2[m]):.2f} Summe {R2[m].sum():+.0f} R | adaptiv Sharpe {sh(g2[m]):.3f} PF {pf(g2[m]):.2f} Summe {g2[m].sum():+.0f} R")
print(f"  gepaarte Differenz p {pw(t):.4f} -> {'BESTANDEN' if ok else 'nicht bestanden'}")
