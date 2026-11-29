#!/usr/bin/env python3
# r788b: strengere Pruefung der 9 bestandenen MNQ-Tagesregeln (alle nur long): (1) gegen ZUFAELLIGE KAUFTAGE mit gleicher Haltedauer
# (der Zufallsrichtungs-Test in r788 bevorzugt Long-Regeln in einem steigenden Markt), (2) FTMO-CFD-Kosten 1,5 Pkt + 0,02 %/Tag, (3) Jahre, Ueberlappung.
import numpy as np, pandas as pd, r788_katalog as KAT
from r788_lib import *
rng = np.random.default_rng(7882); LOG = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
def pf(x): x = np.asarray(x, float); v = -x[x < 0].sum(); return x[x > 0].sum() / v if v > 0 else np.inf
IDS = ["D01", "D06", "D12", "D14", "D18", "D28", "D32", "D35", "D118"]
M = lade("MNQ"); B = M["tag"]; c = B.c; dat = B.datum; n = len(c)
FN = {k[0]: k for k in KAT.K}
def trades_idx(pos):
    E, X, Dd = _trades(np.asarray(pos, float), c); return E, X
from r788_lib import _trades
ALLE = {}
p("r788b - Nasdaq-Rueckkauf-Regeln: strengere Pruefung (nach r788, beschreibend + Zufallskauftage)")
for i in IDS:
    sid, name, q, art, f = FN[i]; pos = f(B); E, X = trades_idx(pos); ALLE[i] = (E, X)
    for kost_nm, k_abs, halt in (("Futures 0,75 Pkt", 0.75, 0.0001), ("FTMO-CFD 1,5 Pkt + 0,02 %/Tag", 1.5, 0.0002)):
        tg = (dat[X] - dat[E]).days.values; r = c[X] / c[E] - 1 - k_abs / c[E] - halt * tg; jahr = dat[E].year
        L, P_ = r[jahr <= 2017], r[jahr >= 2018]
        # Zufallskauftage: gleiche Anzahl und gleiche Haltedauern (in Handelstagen), Einstieg zufaellig im selben Zeitraum
        halte = X - E; erg = []
        for maske, rr in ((jahr <= 2017, L), (jahr >= 2018, P_)):
            hz = halte[maske]; lo, hi_ = (0, np.searchsorted(dat, pd.Timestamp("2018-01-01"))) if maske is not None and (jahr[maske] <= 2017).all() else (np.searchsorted(dat, pd.Timestamp("2018-01-01")), n)
            zm = np.empty(2000)
            for z_ in range(2000):
                e = rng.integers(lo, hi_ - hz.max() - 1, len(hz)); x = e + hz; tz = (dat[x] - dat[e]).days.values
                zm[z_] = (c[x] / c[e] - 1 - k_abs / c[e] - halt * tz).mean()
            erg.append(((np.sum(zm >= rr.mean()) + 1) / 2001, np.median([0])))
        p(f"  {i} {name[:52]:52s} [{kost_nm}] Lernen n={len(L)} PF {pf(L):.2f} p(Zufallskauf) {erg[0][0]:.3f} | Pruefen n={len(P_)} PF {pf(P_):.2f} p {erg[1][0]:.3f}")
# Zufalls-Long-Benchmark: PF zufaelliger 3-Tage-Kaeufe
for hz in (1, 3, 5):
    e = np.arange(0, n - hz); r = c[e + hz] / c[e] - 1 - 0.75 / c[e]; j = dat[e].year
    p(f"  (Vergleich) jeder Tag long fuer {hz} Tage: PF Lernen {pf(r[j <= 2017]):.2f} | Pruefen {pf(r[j >= 2018]):.2f}")
# Ueberlappung der Handelstage
tage_in = {}
for i, (E, X) in ALLE.items():
    s = set()
    for e, x in zip(E, X): s.update(range(e, x))
    tage_in[i] = s
p("  Ueberlappung (Anteil gemeinsamer Markttage, Jaccard): " + " | ".join(f"{a}/{b} {len(tage_in[a] & tage_in[b]) / max(1, len(tage_in[a] | tage_in[b])):.2f}" for a, b in [("D01", "D14"), ("D01", "D32"), ("D14", "D32"), ("D01", "D18"), ("D06", "D32"), ("D12", "D118")]))
# Jahre fuer die drei mit den meisten Trades (Futures-Kosten)
for i in ("D01", "D14", "D32"):
    E, X = ALLE[i]; r = c[X] / c[E] - 1 - 0.75 / c[E] - 0.0001 * (dat[X] - dat[E]).days.values; s = pd.Series(r, index=dat[E])
    p(f"  {i} je Jahr (Summe %): " + " | ".join(f"{y} {100 * g.sum():+.1f}" for y, g in s.groupby(s.index.year)))
open("r788b_log.txt", "w").write("\n".join(LOG) + "\n")
