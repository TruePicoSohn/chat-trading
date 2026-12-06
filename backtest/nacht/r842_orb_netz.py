# r842: Nasdaq-ORB nach Zarattini/Aziz (Familie A, 24) + Momentum-Burst (Familie B, 6) auf NQ 1-Min 2010-2026. Vorab r842_vorab.json (Commit 5a96fc7).
# Aufruf: cd backtest/nacht && python3 r842_orb_netz.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
@numba.njit(cache=True)
def pfad_exit(m, o, h, l, c, i0, d, e, sl, tp):
    """Ab Kerze i0 (Einstieg zur Eroeffnung von i0): Stop/Ziel zum Level, sonst raus zur Eroeffnung der 15:55-Kerze. Rueckgabe Punkte."""
    for i in range(i0, len(m)):
        if m[i] >= 955: return d * (o[i] - e)
        a, b = (h[i], l[i]) if h[i] - o[i] < o[i] - l[i] else (l[i], h[i])
        for k in range(3):
            p = o[i] if k == 0 else (a if k == 1 else b)
            if k == 0 and i == i0: continue
            if d == 1:
                if p <= sl: return (p if k == 0 else sl) - e
                if tp > 0 and p >= tp: return (p if k == 0 else tp) - e
            else:
                if p >= sl: return e - (p if k == 0 else sl)
                if tp > 0 and p <= tp: return e - (p if k == 0 else tp)
    return d * (c[len(m) - 1] - e)
@numba.njit(cache=True)
def orb(m, o, h, l, c, L, th, smode, spts, tgt):
    i0 = -1; hi = -1e18; lo = 1e18; op = np.nan; cl = np.nan
    for i in range(len(m)):
        if m[i] >= 570 and m[i] < 570 + L:
            if np.isnan(op): op = o[i]
            hi = max(hi, h[i]); lo = min(lo, l[i]); cl = c[i]
        if m[i] >= 570 + L: i0 = i; break
    if i0 < 0 or np.isnan(op): return np.nan, np.nan
    body = cl - op
    if body == 0 or abs(body) <= th: return np.nan, np.nan
    d = 1 if body > 0 else -1; e = o[i0]
    sl = (lo if d == 1 else hi) if smode == 0 else e - d * spts
    R = (e - sl) * d
    if R <= 0: return np.nan, np.nan
    tp = e + d * tgt * R if tgt > 0 else 0.0
    return pfad_exit(m, o, h, l, c, i0, d, e, sl, tp), e
@numba.njit(cache=True)
def burst(m, o, h, l, c, k, hold):
    n = len(m); out = np.zeros(200); ein = np.zeros(200); z = 0; i = 30
    while i < n - 1 and z < 199:
        if m[i] >= 600 and m[i] < 900:
            a = 0.0
            for j in range(i - 29, i + 1): a += h[j] - l[j]
            a /= 30.0; mv = c[i] - c[i - 5]
            if abs(mv) > k * a * sqrt(5.0):
                d = 1 if mv > 0 else -1; e = o[i + 1]; x = min(i + 1 + hold, n - 1)
                for jj in range(i + 1, n):
                    if m[jj] >= 955: x = min(x, jj); break
                out[z] = d * (o[x] - e); ein[z] = e; z += 1; i = x; continue
        i += 1
    return out[:z], ein[:z]
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
K.index = ny; mi = ny.hour * 60 + ny.minute; K = K[(mi >= 570) & (mi < 960)]; K["m"] = (K.index.hour * 60 + K.index.minute).astype(np.int64)
VA = [(L, th, sm, tg) for L in (5, 15, 30) for th in (0.0, 0.10) for sm in (0, 1) for tg in (10.0, 0.0)]
VB = [(k, hd) for k in (2.5, 3.0) for hd in (5, 15, 30)]
KOST = 0.00006
Z, sp = [], []
for tag, g in K.groupby(K.index.normalize()):
    if len(g) < 300 or g.m.iloc[0] > 571: sp.append(g.h.max() - g.l.min()) if len(g) >= 300 else None; continue
    if len(sp) >= 14:
        atr = float(np.mean(sp[-14:])); a = (g.m.values, g.o.values, g.h.values, g.l.values, g.c.values); z = {"tag": tag}
        for (L, th, sm, tg) in VA:
            p, e = orb(*a, L, th * atr, sm, 0.10 * atr, tg); nm = f"A L{L} th{th} {'Kerze' if sm == 0 else '0,1ATR'} {'10R' if tg else 'Schluss'}"
            z[nm] = p - KOST * e if np.isfinite(p) else np.nan; z[nm + "|3"] = p - 3.0 if np.isfinite(p) else np.nan
        p, e = orb(*a, 15, 0.15 * atr, 1, 0.25 * atr, 2.0); z["KA"] = p - KOST * e if np.isfinite(p) else np.nan; z["KA|3"] = p - 3.0 if np.isfinite(p) else np.nan
        for (k, hd) in VB:
            r, e = burst(*a, k, hd); nm = f"B k{k} h{hd}"
            z[nm] = (r - KOST * e).sum() if len(r) else np.nan; z[nm + "|3"] = (r - 3.0).sum() if len(r) else np.nan; z[nm + "|n"] = len(r)
        Z.append(z)
    sp.append(g.h.max() - g.l.min())
R = pd.DataFrame(Z).set_index("tag"); R.to_parquet("r842_tage.parquet")
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
BL = [(2010, 2012), (2013, 2016), (2017, 2020), (2021, 2023), (2024, 2026)]
namen = [c for c in R.columns if not c.endswith(("|3", "|n")) and c != "KA"]; E = {}
q(f"r842 - NQ 1-Min {R.index[0].date()}..{R.index[-1].date()}, {len(R)} Tage, Kosten 0,006 % je Runde (Pruefen auch fest 3 Pkt), PF der Tage")
for nm in namen + ["KA"]:
    x = R[nm].dropna(); x3 = R[nm + "|3"].dropna(); jj = x.index.year; Lx, Px = jj <= 2017, jj >= 2018
    bl = [pf(x[(jj >= a) & (jj <= b)]) for a, b in BL]; t_ = x.mean() / x.std() * np.sqrt(len(x))
    E[nm] = dict(pfL=pf(x[Lx]), pfP=pf(x[Px]), bl=sum(b > 1 for b in bl), p3=pf(x3[x3.index.year >= 2018]), p=pw(t_), hf=len(x) / len(R))
    e = E[nm]; tpd = R[nm + "|n"].mean() if nm + "|n" in R else e["hf"]
    q(f"  {nm:30s} Trades/Tag {tpd:4.2f} | PF Lernen {e['pfL']:.2f} Pruefen {e['pfP']:.2f} (3 Pkt {e['p3']:.2f}) | Bloecke {' '.join(f'{b:.2f}' for b in bl)} | p {e['p']:.4f}")
ps = sorted(namen, key=lambda k: E[k]["p"]); bh = set()
for i, k in enumerate(ps, 1):
    if E[k]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
OK = [k for k in namen if k in bh and min(E[k]["pfL"], E[k]["pfP"]) > 1.15 and E[k]["bl"] >= 4 and E[k]["p3"] > 1.0]
q(f"\n  BH-FDR q 0,10: {len(bh)} Varianten")
q(f"=============== ERGEBNIS r842: bestanden {OK or 'keine'}")
for k in OK: q(f"  Korrelation {k} mit Kern-Bot A (Tage): {R[k].fillna(0).corr(R['KA'].fillna(0)):.2f}")
open("r842_log.txt", "w").write("\n".join(LOG) + "\n")
