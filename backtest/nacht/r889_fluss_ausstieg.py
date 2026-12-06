# r889: Orderflow als Ausstieg fuer ORB/Kern-A auf MNQ-1-Min-Kerzen (r884). Vorab r889_vorab.json (Commit bfcfc55). Aufruf: cd backtest/nacht && python3 r889_fluss_ausstieg.py
import numpy as np, pandas as pd
from math import erf, sqrt
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std(); pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); KOST = 1.5
B = pd.read_parquet("r884_mnq_1m.parquet").sort_values(["tag", "m"]).reset_index(drop=True); T = {t: g.reset_index(drop=True) for t, g in B.groupby("tag")}; tage = sorted(T)
ATR = pd.Series({t: g.h.max() - g.l.min() for t, g in T.items()}).rolling(14).mean().shift(1)
SIG = {}
for tf in (5, 15):
    X = pd.read_parquet(f"r884_mnq_{tf}m.parquet").sort_values(["tag", "m"]).reset_index(drop=True); dr = X.delta.abs() / X.v.clip(lower=1)
    q90 = dr.rolling(100, min_periods=50).quantile(0.9).shift(1); vm = X.v.rolling(20, min_periods=10).median().shift(1)
    stark = (dr >= q90) & (X.v >= 1.5 * vm); X["gegen_long"] = stark & (X.delta < 0); X["gegen_short"] = stark & (X.delta > 0); X["ende"] = X.m + tf   # Minute nach Kerzenende
    SIG[tf] = {t: g for t, g in X.groupby("tag")}
def pfad(g, i0, d, e, sl, tp, iend, ausst):
    """1-Min-Pfad ab Kerze i0 (Einstieg zur Eroeffnung); ausst = Menge der Minuten-Indizes, an deren Eroeffnung wegen Fluss geschlossen wird."""
    o, h, l, c = g.o.values, g.h.values, g.l.values, g.c.values
    for k in range(i0, iend):
        if k > i0 and k in ausst: return d * (o[k] - e)
        nr, fr = (h[k], l[k]) if h[k] - o[k] < o[k] - l[k] else (l[k], h[k])
        for s, p in ((0, o[k]), (1, nr), (2, fr)):
            if s == 0 and k == i0: continue
            if d * (p - sl) <= 0: return d * ((p if s == 0 else sl) - e)
            if d * (p - tp) >= 0: return d * ((p if s == 0 else tp) - e)
    return d * (o[iend] - e)
Z = []
for t in tage:
    g = T[t]; A = ATR.get(t, np.nan)
    if not np.isfinite(A) or len(g) < 380 or g.m.iloc[0] != 0: continue
    m = g.m.values; iend = int(np.searchsorted(m, 385))
    if iend >= len(g) or m[iend] != 385: continue
    for bot, bis, th, stp, tg in (("ORB", 5, 0.05, 0.1, 10.0), ("KA", 15, 0.15, 0.25, 2.0)):
        i0 = int(np.searchsorted(m, bis))
        if m[i0] != bis: continue
        body = g.c.values[i0 - 1] - g.o.values[0]
        if abs(body) <= th * A or body == 0: continue
        d = 1 if body > 0 else -1; e = g.o.values[i0]; R = stp * A; sl, tp = e - d * R, e + d * tg * R
        z = {"tag": t, "bot": bot, "base": (pfad(g, i0, d, e, sl, tp, iend, set()) - KOST) / R}
        for tf in (5, 15):
            S = SIG[tf].get(t)
            if S is None: continue
            col = "gegen_long" if d == 1 else "gegen_short"; ends = S.ende[S[col] & (S.ende > bis)].values
            ausst = set(int(np.searchsorted(m, x)) for x in ends if x < 385)
            z[f"X{tf}"] = (pfad(g, i0, d, e, sl, tp, iend, ausst) - KOST) / R
        Z.append(z)
D = pd.DataFrame(Z); GR = pd.Timestamp("2025-12-01"); out = []
for bot in ("ORB", "KA"):
    x = D[D.bot == bot]
    for v in ("X5", "X15"):
        y = x.dropna(subset=[v]); diff = y[v] - y.base; L, P = y.tag < GR, y.tag >= GR
        t1 = diff[L].mean() / diff[L].std() * np.sqrt(L.sum()); t2 = diff[P].mean() / diff[P].std() * np.sqrt(P.sum())
        out.append(dict(h=f"{bot} {v}", p=pw(t1), ok2=diff[P].mean() > 0 and pw(t2) < 0.05 and sh(y[v][P]) > sh(y.base[P]),
                        txt=f"Lernen Basis {y.base[L].mean():+.3f} -> {y[v][L].mean():+.3f} R (PF {pf(y.base[L]):.2f}->{pf(y[v][L]):.2f}) p {pw(t1):.3f} | Pruefen Basis {y.base[P].mean():+.3f} -> {y[v][P].mean():+.3f} R (PF {pf(y.base[P]):.2f}->{pf(y[v][P]):.2f}) p {pw(t2):.3f} | geaendert {(diff != 0).mean():.0%}"))
O = pd.DataFrame(out).sort_values("p").reset_index(drop=True); mm = len(O); O["bh"] = O.p <= 0.10 * (np.arange(mm) + 1) / mm; O["bh"] = O.bh[::-1].cummax()[::-1]
print(f"r889 - Orderflow als Ausstieg (Trades: ORB {(D.bot == 'ORB').sum()}, Kern-A {(D.bot == 'KA').sum()}) | BH {O.bh.sum()} | bestaetigt {(O.bh & O.ok2).sum()}")
for r in O.itertuples(): print(f"  {r.h:8s} {r.txt} | {'BH' if r.bh else '-'} {'BESTANDEN' if (r.bh and r.ok2) else 'nicht'}")
