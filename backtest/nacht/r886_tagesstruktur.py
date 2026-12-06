# r886: Nasdaq-Tagesstruktur aus dem Orderflow (r884-Kerzen). Vorab r886_vorab.json (Commit 68e2ada). Aufruf: cd backtest/nacht && python3 r886_tagesstruktur.py
import numpy as np, pandas as pd, numba
from math import erf, sqrt
s70 = open("r870_orb_weiter.py").read(); exec(s70[s70.index("@numba.njit(cache=True)\ndef walk"):s70.index("def weiter(")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); K_ = 1.5
B = pd.read_parquet("r884_mnq_1m.parquet").sort_values(["tag", "m"]).reset_index(drop=True); T = {t: g for t, g in B.groupby("tag")}; tage = sorted(T)
rng = pd.Series({t: g.h.max() - g.l.min() for t, g in T.items()}); ATR = rng.rolling(14).mean().shift(1)
Z = {k: {} for k in ("B1a", "B1b", "B2", "B3", "B4", "B5")}
def tr(g, i0, d, sl, tp, iend):
    o, h, l, c = (g[x].values for x in "ohlc"); e = o[i0]; x, _, _, _ = walk(o, h, l, c, i0, 1, d, e, sl if sl is not None else (-1e9 if d == 1 else 1e9), tp if tp is not None else 0.0, iend); return d * (x - e) - K_, e
for n, t in enumerate(tage):
    g = T[t]; A = ATR.get(t, np.nan)
    if not np.isfinite(A) or len(g) < 380 or g.m.iloc[0] != 0: continue
    m = g.m.values; ix = lambda mm: int(np.searchsorted(m, mm)); i30, i385 = ix(30), ix(385)
    if m[i30] != 30 or i385 >= len(g): continue
    p30 = g.c.values[i30 - 1] - g.o.values[0]; d30 = g.delta.values[:i30].sum()
    if p30 != 0 and d30 != 0:
        d = int(np.sign(p30)) if np.sign(p30) == np.sign(d30) else -int(np.sign(p30)); e = g.o.values[i30]
        pts, _ = tr(g, i30, d, e - d * 0.5 * A, None, i385); Z["B1a" if np.sign(p30) == np.sign(d30) else "B1b"][t] = pts / (0.5 * A)
    if n + 1 < len(tage):
        g2 = T[tage[n + 1]]
        if len(g2) >= 380 and g2.m.iloc[0] == 0:
            m2 = g2.m.values; j60, j385 = int(np.searchsorted(m2, 60)), int(np.searchsorted(m2, 385))
            dl = g.delta.values[m >= 330].sum()
            if dl != 0 and j60 < len(g2): d = int(np.sign(dl)); pts = d * (g2.o.values[j60] - g2.o.values[0]) - K_; Z["B2"][tage[n + 1]] = pts / (0.5 * A)
            bg = g.big.values.sum()
            if bg != 0 and j385 < len(g2):
                d = int(np.sign(bg)); e = g2.o.values[0]; pts, _ = tr(g2, 0, d, e - d * 0.5 * A, None, j385); Z["B3"][tage[n + 1]] = pts / (0.5 * A)
            gap = g2.o.values[0] - g.c.values[-1]; i15 = int(np.searchsorted(m2, 15)); dl15 = g2.delta.values[:i15].sum()
            if abs(gap) > 0.3 * A and np.sign(dl15) == -np.sign(gap) and j385 < len(g2):
                d = -int(np.sign(gap)); e = g2.o.values[i15]
                if d * (g.c.values[-1] - e) > 0:
                    pts, _ = tr(g2, i15, d, e - d * 0.5 * A, g.c.values[-1], j385); Z["B5"][tage[n + 1]] = pts / (0.5 * A)
H = pd.read_parquet("r884_mnq_60m.parquet").sort_values(["tag", "m"]).reset_index(drop=True); ad = H.delta.abs(); q90 = ad.rolling(100, min_periods=50).quantile(0.9).shift(1)
for i in range(len(H) - 1):
    if ad[i] >= q90[i] and np.sign(H.delta[i]) == np.sign(H.c[i] - H.o[i]) != 0 and H.tag[i + 1] == H.tag[i] and np.isfinite(ATR.get(H.tag[i], np.nan)):
        d = np.sign(H.delta[i]); Z["B4"][H.tag[i] + pd.Timedelta(minutes=int(H.m[i]))] = (d * (H.c[i + 1] - H.o[i + 1]) - K_) / (0.5 * ATR[H.tag[i]])
GR = pd.Timestamp("2025-12-01"); E = []
for k, v in Z.items():
    x = pd.Series(v).sort_index(); L, P = x[x.index < GR], x[x.index >= GR]
    if len(L) < 30 or len(P) < 15: q(f"  {k}: zu wenige ({len(L)}/{len(P)})"); continue
    t = L.mean() / L.std() * np.sqrt(len(L)); kR = K_ / (0.5 * ATR.reindex(P.index.normalize()).values)
    E.append(dict(k=k, nL=len(L), nP=len(P), pfL=pf(L), pfP=pf(P), mL=L.mean(), mP=P.mean(), p2=pf(P - kR), p=pw(t)))
E = pd.DataFrame(E).sort_values("p").reset_index(drop=True); mm = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(mm) + 1) / mm; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & (E.pfP > 1.15) & (E.mP > 0) & (E.p2 > 1.0)
q(f"r886 - Nasdaq-Tagesstruktur aus dem Orderflow: {mm} Hypothesen | BH: {E.bh.sum()} | bestaetigt: {E.ok.sum()}  (R = 0,5 ATR)")
for r in E.itertuples(): q(f"  {r.k:4s} | Lernen n {r.nL:4d} PF {r.pfL:.2f} Mittel {r.mL:+.3f} R p {r.p:.4f} | Pruefen n {r.nP:4d} PF {r.pfP:.2f} Mittel {r.mP:+.3f} R dopp.K {r.p2:.2f} | {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r886_log.txt", "w").write("\n".join(LOG) + "\n")
