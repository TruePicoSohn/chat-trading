# Runde 254: SITZUNGSPLAN AUF ANDEREN MAERKTEN - ohne jede Neu-Optimierung (Markt-Uebertragungstest) + Kombination mit MNQ fuer Lucid 50K.
# Regeln 1:1 wie Pine/r252; feste Punkt-Groessen (30-Pkt-Stop, Stop-Grenzen, Zonen-Mindesthoehe) skaliert mit Median-Tagesspanne (RTH) Markt / MNQ.
# Zeitfenster: SH = 0 (wie MNQ) und fuer Gold/Oel zusaetzlich auf deren Eroeffnung verschoben (MGC 08:20 -> -70 Min, MCL 09:00 -> -30 Min).
# Mikro-Kontrakte: MES (ES-Daten, 5 $/Pkt), MGC (10 $/Pkt), MCL (100 $/Pkt), MBT (CME-BTC-Daten, 0,1 $/Pkt). Kosten 2,48 $ + 1 Tick je Seite.
import sys, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
KERN = open("nacht/r254_kern.py").read()
def spanne(m):
    d = markt.lade(m); ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); nm = ny.dt.hour * 60 + ny.dt.minute
    x = d[(nm >= 570) & (nm < 960)].groupby("tag").agg(h=("h", "max"), l=("l", "min")); return float((x.h - x.l).median())
ref = spanne("MNQ")
MAERKTE = [("MNQ", 0.25, 2.0, 0), ("ES", 0.25, 5.0, 0), ("MGC", 0.1, 10.0, 0), ("MGC", 0.1, 10.0, -70), ("MCL", 0.01, 100.0, 0), ("MCL", 0.01, 100.0, -30), ("BTC", 5.0, 0.1, 0)]
GEW = dict(L=2, P=2, C=1, B=1, W=1, N=1, I=1)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
per = lambda dt: 0 if dt < "2024-01-01" else (1 if dt < "2026-01-01" else 2)
ERG = {}
for m, tick, pv, sh in MAERKTE:
    sk = spanne(m) / ref; t0 = time.time()
    ns = dict(MARKT=m, TICK_=tick, PV_=pv, FEE_=2.48, SK=sk, SH=sh, __name__="kern"); exec(KERN, ns); NEU = ns["NEU"]
    key = f"{m}{'' if sh == 0 else f' (Zeit {sh:+d} Min)'}"; ERG[key] = NEU
    print(f"\n######## {key}: Skalierung {sk:.3f} (30-Pkt-Stop -> {30 * sk:.2f} Pkt), {time.time() - t0:.0f}s")
    print("  Baustein |   N | PF Lernen 21-23 | PF Pruefen 24-25 | PF Test 26 | Summe (1 Kontrakt)")
    for k in "LPCBWNI":
        a = NEU[k]
        if not a: print(f"  {k}: keine Trades"); continue
        u = np.array([x[3] for x in a]); p = np.array([per(x[0]) for x in a])
        print(f"  {k:8s} | {len(u):3d} | {pf(u[p == 0]):5.2f} ({(p == 0).sum():3d}) | {pf(u[p == 1]):5.2f} ({(p == 1).sum():3d}) | {pf(u[p == 2]):5.2f} ({(p == 2).sum():3d}) | {u.sum():+9,.0f} $")
pd.to_pickle(ERG, "nacht/r254_trades.pkl")
# ---- Plan je Markt (Netting wie Pine) -> Tagesreihen
TAGE = sorted({x[0] for v in ERG["MNQ"].values() for x in v} | {x[0] for E in ERG.values() for v in E.values() for x in v})
TAGE = [t for t in TAGE if t >= "2021-10-04"]; ix = {t: i for i, t in enumerate(TAGE)}
def plan(E):
    rows = sorted([(x[0], x[1], x[5], x[2], x[3] * GEW[k], x[4] * GEW[k], k) for k in "PCBLWNI" for x in E[k] if x[0] in ix], key=lambda r: (r[0], r[1]))
    p = np.zeros(len(TAGE)); t = np.zeros(len(TAGE)); offen = []; tag = None
    for dt, ein, aus, dr, u, mae, k in rows:
        if dt != tag: offen = []; tag = dt
        offen = [o for o in offen if o[1] > ein]
        if any(o[0] != dr for o in offen): continue
        offen.append((dr, aus)); p[ix[dt]] += u; t[ix[dt]] -= mae
    return p, t
PL = {k: plan(E) for k, E in ERG.items()}
TA = np.array(TAGE); J = np.array([int(x[:4]) for x in TAGE])
print("\n=== Plan je Markt (alle 7 Bausteine, Gewichte wie MNQ, Netting): PF je Jahr | Summe | Korrelation der Tagesergebnisse mit MNQ")
for k, (p, t) in PL.items():
    print(f"  {k:22s} " + " ".join(f"{y}:{pf(p[(J == y) & (p != 0)]):.2f}" for y in range(2022, 2027)) + f" | {p.sum():+9,.0f} $ | r = {np.corrcoef(p, PL['MNQ'][0])[0, 1]:+.2f}")
pd.to_pickle({"TAGE": TAGE, "PL": PL}, "nacht/r254_plaene.pkl")
