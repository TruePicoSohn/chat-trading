# r841: Feierabend (NY-ORB 09:30-09:45) mit 1 Trade/Tag und breiten Ausstiegen auf NQ 1-Min 2010-2026. Vorab r841_vorab.json (Commit 111e1d5).
# Aufruf: cd backtest/nacht && python3 r841_feierabend.py
import glob, numpy as np, pandas as pd, numba
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
@numba.njit(cache=True)
def trade(m, o, h, l, c, oh, ol, rart, rw, ziel, richt):
    """Erster M1-Schluss ausserhalb ORB (09:45-12:00) -> Einstieg zum Schluss; rart 0 = Stop andere ORB-Seite, 1 = rw Punkte; Ziel ziel x R (0 = keins); richt 0 = beide, 1/-1 = nur diese. Rueckgabe Punkte (nan = kein Trade)."""
    n = len(m); pos = 0; e = 0.0; sl = 0.0; tp = 0.0
    for i in range(n):
        if pos == 0:
            if m[i] >= 585 and m[i] < 720:
                d = 1 if c[i] > oh else (-1 if c[i] < ol else 0)
                if d != 0 and (richt == 0 or richt == d):
                    e = c[i]; R = (e - ol if d == 1 else oh - e) if rart == 0 else rw
                    if R <= 0: return np.nan
                    pos = d; sl = e - d * R; tp = e + d * ziel * R if ziel > 0 else 0.0
            continue
        if m[i] >= 955: return pos * (o[i] - e)
        a, b = (h[i], l[i]) if h[i] - o[i] < o[i] - l[i] else (l[i], h[i])
        for p in (o[i], a, b):
            if pos == 1:
                if p <= sl: return (p if p == o[i] else sl) - e
                if tp > 0 and p >= tp: return (p if p == o[i] else tp) - e
            else:
                if p >= sl: return e - (p if p == o[i] else sl)
                if tp > 0 and p <= tp: return e - (p if p == o[i] else tp)
    return pos * (c[n - 1] - e) if pos != 0 else np.nan
# Selbstpruefung: Ausbruch nach oben, laeuft +100 -> Ziel 2R
_m = np.arange(570, 700); _p = np.concatenate([np.full(15, 100.0), np.linspace(101, 200, 115)])
_r = trade(_m, _p, _p + 0.1, _p - 0.1, _p, 100.1, 99.9, 0, 0.0, 2.0, 0); assert abs(_r - 2 * (101.0 + 99 / 114 * 0 - 99.9)) < 2.5, _r
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
K.index = ny; mi = ny.hour * 60 + ny.minute; K = K[(mi >= 570) & (mi < 960)]; K["m"] = (K.index.hour * 60 + K.index.minute).astype(np.int64)
Z, sp, sc = [], [], []
for tag, g in K.groupby(K.index.normalize()):
    if len(g) < 300: continue
    orb = g[(g.m >= 570) & (g.m < 585)]
    if len(spannen := sp) >= 20 and len(orb) >= 10:
        atr = float(np.mean(sp[-14:])); oh, ol = orb.h.max(), orb.l.min(); tr = 1 if sc[-1] > np.mean(sc[-20:]) else -1
        a = [g.m.values, g.o.values, g.h.values, g.l.values, g.c.values, oh, ol]
        Z.append(dict(tag=tag, F1=trade(*a, 0, 0.0, 2.0, 0), F2=trade(*a, 1, 0.25 * atr, 2.0, 0), F3=trade(*a, 0, 0.0, 2.0, tr), F4=trade(*a, 0, 0.0, 0.0, 0),
                      R1=(oh - ol)))
    sp.append(g.h.max() - g.l.min()); sc.append(g.c.iloc[-1])
R = pd.DataFrame(Z).set_index("tag")
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
j = R.index.year; L, P = j <= 2017, j >= 2018; BL = [(2010, 2012), (2013, 2016), (2017, 2020), (2021, 2023), (2024, 2026)]
q(f"r841 - Feierabend-ORB 09:30-09:45, 1 Trade/Tag, NQ 1-Min {R.index[0].date()}..{R.index[-1].date()}, Punkte je Kontrakt, Kosten 1,5 Pkt")
OK = []
for v in ("F1", "F2", "F3", "F4"):
    g = R[v].dropna(); x = g - 1.5; jj = g.index.year; Lx, Px = jj <= 2017, jj >= 2018
    bl = [pf(x[(jj >= a) & (jj <= b)]) for a, b in BL]; p3 = pf((g - 3.0)[Px])
    q(f"  {v}: Trades/Tag {len(g) / len(R):.2f} | Treffer {(x > 0).mean():.0%} | PF Lernen {pf(x[Lx]):.2f} Pruefen {pf(x[Px]):.2f} (3 Pkt {p3:.2f}) | Bloecke {' '.join(f'{b:.2f}' for b in bl)} | "
      f"Pruefen {x[Px].sum():+,.0f} Pkt | 2024-26 PF {pf(x[jj >= 2024]):.2f}")
    if min(pf(x[Lx]), pf(x[Px])) > 1.15 and sum(b > 1 for b in bl) >= 4 and p3 > 1.0: OK.append(v)
q(f"=============== ERGEBNIS r841: bestanden {OK or 'keine'}")
R.to_parquet("r841_tage.parquet"); open("r841_log.txt", "w").write("\n".join(LOG) + "\n")
