# r897 (Strenge-Pruefung): Permutationstest des adaptiven Filters - Bestaetigung zufaellig innerhalb jedes Jahres vertauscht (gleicher Anteil), 1000x.
# Nullverteilung der gepaarten t-Statistik; Daten: NQ-Futures (ORB r866, Kern-A r849) und NAS100-CFD (r895). Aufruf: cd backtest/nacht && python3 r897_permutation.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
@numba.njit
def adapt_t(r, b, n, hi, lo):
    m = len(r); w = np.ones(m)
    for i in range(n, m):
        s1 = 0.0; c1 = 0; s0 = 0.0; c0 = 0
        for j in range(i - n, i):
            if b[j]: s1 += r[j]; c1 += 1
            else: s0 += r[j]; c0 += 1
        if c1 > 0 and c0 > 0 and s1 / c1 - s0 / c0 > 0: w[i] = hi if b[i] else lo
    d = (w[n:] - 1.0) * r[n:]; sd = d.std()
    return d.mean() / sd * np.sqrt(len(d)) if sd > 0 else 0.0
def perm(R, b, jahre, n=250, k=1000, seed=897):
    t0 = adapt_t(R, b, n, 1.5, 0.5); rng = np.random.default_rng(seed); ts = np.empty(k)
    for z in range(k):
        bb = b.copy()
        for j in np.unique(jahre):
            ix = np.flatnonzero(jahre == j); bb[ix] = rng.permutation(bb[ix])
        ts[z] = adapt_t(R, bb, n, 1.5, 0.5)
    return t0, (ts >= t0).mean(), np.quantile(ts, 0.95)
src = open("r891_adaptiv.py").read(); exec(src[:src.index("src = open")])
c944 = K.c[mi == 584]; c944.index = c944.index.normalize(); N = pd.read_parquet("r849_nasdaq.parquet")["KA|Basis"].dropna()
KA = pd.DataFrame({"R": N}); KA["d"] = np.sign((c944 - o930).reindex(KA.index)); KA["b"] = np.sign((o930 - o900).reindex(KA.index)) == KA.d; KA = KA.dropna(); KA = KA[KA.d != 0]
OB = O.assign(b=A1).dropna(); OB = OB[OB.index < "2026-12-31"]
print("r897 - Permutationstest (1000x, Bestaetigung je Jahr vertauscht): t echt | Anteil Zufall >= echt (p) | 95-%-Quantil Zufall")
for nm, D in (() if "--nur-cfd" in __import__("sys").argv else (("ORB NQ-Futures", OB), ("Kern-A NQ-Futures", KA))):
    t0, p, q95 = perm(D.R.values.astype(float), D.b.values.astype(bool), D.index.year.values); print(f"  {nm:20s} t {t0:+.2f} | p {p:.3f} | Zufall-95 % {q95:+.2f}")
s70 = open("r870_orb_weiter.py").read(); exec(s70[s70.index("@numba.njit(cache=True)\ndef walk"):s70.index("def weiter(")].replace("@numba.njit(cache=True)", "@numba.njit"))
KOST = 0.0001; s95 = open("r895_cfd.py").read(); exec(s95[s95.index("K = pd.concat"):s95.index("out = []")])
for nm in ("ORB", "KA", "KB"):
    D = pd.DataFrame(Z[nm]).set_index("tag").sort_index(); t0, p, q95 = perm(D.R.values.astype(float), D.b.values.astype(bool), D.index.year.values)
    print(f"  {nm + ' NAS100-CFD':20s} t {t0:+.2f} | p {p:.3f} | Zufall-95 % {q95:+.2f}")
