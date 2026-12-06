# r848: Nasdaq Nacht-Long (N1-N3) + Gold Sitzungs-Momentum (G1-G4). Vorab r848_vorab.json (Commit f02b258). Aufruf: cd backtest/nacht && python3 r848_gold_nasdaq.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
def lade(muster):
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(muster))]).drop_duplicates("t").sort_values("t")
    K.index = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); return K[["o", "h", "l", "c"]]
def preis(K, ts, tol=5):
    i = K.index.searchsorted(ts); return (K.o.iloc[i], i) if i < len(K) and (K.index[i] - ts) <= pd.Timedelta(minutes=tol) else (np.nan, -1)
@numba.njit(cache=True)
def weg(o, h, l, c, i0, i1, d, sl):
    e = o[i0]
    for i in range(i0, i1):
        a, b = (h[i], l[i]) if h[i] - o[i] < o[i] - l[i] else (l[i], h[i])
        for k in range(3):
            p = o[i] if k == 0 else (a if k == 1 else b)
            if k == 0 and i == i0: continue
            if (d == 1 and p <= sl) or (d == -1 and p >= sl): return d * ((p if k == 0 else sl) - e)
    return d * (o[i1] - e)
E, SER = {}, {}
def werte(nm, x, x2, grenze):
    j = x.index.year; L, P = j <= grenze, j > grenze; SER[nm] = x
    E[nm] = dict(pfL=pf(x[L]), pfP=pf(x[P]), nL=L.sum(), nP=P.sum(), p2=pf(x2[P]), p=pw(x.mean() / x.std() * np.sqrt(len(x))))
    e = E[nm]; jj = x.groupby(j).sum()
    q(f"  {nm}: Trades {len(x):5d} | PF Lernen {e['pfL']:.2f} (n {e['nL']}) Pruefen {e['pfP']:.2f} (n {e['nP']}) | doppelte Kosten {e['p2']:.2f} | Jahre plus {(jj > 0).sum()}/{len(jj)} | p {e['p']:.4f}")
q("r848 - Nasdaq Nacht-Long + Gold Sitzungs-Momentum (Ergebnis in % vom Kurs je Trade)")
# ---------- Nasdaq
K = lade("/home/user/btc/databento/NQ_1m/*.parquet"); tage = sorted(set(K.index.normalize())); Z = []
for d in tage:
    if d.weekday() >= 5: continue
    s, _ = preis(K, d + pd.Timedelta(hours=15, minutes=58)); o, _ = preis(K, d + pd.Timedelta(hours=9, minutes=30))
    Z.append(dict(d=d, s=s, o=o))
Z = pd.DataFrame(Z).set_index("d").dropna(); Z["sma50"] = Z.s.rolling(50).mean(); Z["nxt_o"] = np.nan; Z["naechte"] = np.nan
idx = list(Z.index)
for a, b in zip(idx[:-1], idx[1:]):
    if (b - a).days <= 4:
        x, _ = preis(K, b + pd.Timedelta(hours=9, minutes=31)); Z.loc[a, "nxt_o"] = x; Z.loc[a, "naechte"] = (b - a).days
Z = Z.dropna(subset=["nxt_o"]); brut = (Z.nxt_o - Z.s) / Z.s * 100
kost = 0.006 + 0.022 * Z.naechte
for nm, m in (("N1", np.ones(len(Z), bool)), ("N2", (Z.s < Z.o).values), ("N3", (Z.s > Z.sma50).values)):
    werte(nm, (brut - kost)[m], (brut - 2 * kost)[m], 2017)
# ---------- Gold
G = lade("/home/user/btc/histdata/XAUUSD_1m/*.parquet"); td = (G.index + pd.Timedelta(hours=6)).normalize()     # Handelstag beginnt 18:00 NY
D = G.groupby(td).agg(H=("h", "max"), L=("l", "min"), C=("c", "last")); D = D[D.index.weekday < 5]
tr = np.maximum(D.H - D.L, np.maximum((D.H - D.C.shift()).abs(), (D.L - D.C.shift()).abs())); D["atr"] = tr.rolling(20).mean().shift(1)
o, h, l, c = (G[k].to_numpy() for k in "ohlc")
for nm, (von, ein, aus, k_) in {"G1": ((-6, 0), (3, 0), (8, 15), 0.5), "G2": ((-6, 0), (3, 0), (8, 15), 0.75), "G3": ((8, 20), (9, 50), (16, 25), 0.5), "G4": ((8, 20), (9, 50), (16, 25), 0.75)}.items():
    r1, r2 = {}, {}
    for d, row in D.dropna().iterrows():
        p0, _ = preis(G, d + pd.Timedelta(hours=von[0], minutes=von[1])); pe, ie = preis(G, d + pd.Timedelta(hours=ein[0], minutes=ein[1])); _, ia = preis(G, d + pd.Timedelta(hours=aus[0], minutes=aus[1]))
        if not (np.isfinite(p0) and np.isfinite(pe) and ie > 0 and ia > ie): continue
        mv = pe - p0
        if abs(mv) <= k_ * row.atr: continue
        dd = 1 if mv > 0 else -1; g = weg(o, h, l, c, ie, ia, dd, o[ie] - dd * 0.5 * row.atr)
        r1[d] = (g - 0.00012 * o[ie]) / o[ie] * 100; r2[d] = (g - 0.00024 * o[ie]) / o[ie] * 100
    werte(nm, pd.Series(r1), pd.Series(r2), 2017)
ps = sorted(E, key=lambda k: E[k]["p"]); bh = set()
for i, k in enumerate(ps, 1):
    if E[k]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
OK = [k for k in E if k in bh and min(E[k]["pfL"], E[k]["pfP"]) > 1.15 and min(E[k]["nL"], E[k]["nP"]) >= 40 and E[k]["p2"] > 1.0]
q(f"=============== ERGEBNIS r848: bestanden {OK or 'keine'}")
pd.DataFrame(SER).to_parquet("r848_serien.parquet"); open("r848_log.txt", "w").write("\n".join(LOG) + "\n")
