# r851: Gold-Swing-Trendfolger auf Tageskerzen. Vorab r851_vorab.json. Aufruf: cd backtest/nacht && python3 r851_gold_swing.py
import glob, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/histdata/XAUUSD_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
td = (ny + pd.Timedelta(hours=6)).normalize(); K.index = td
D = K.groupby(level=0).agg(O=("o", "first"), H=("h", "max"), L=("l", "min"), C=("c", "last")); D = D[D.index.day_of_week < 5]
tr = np.maximum(D.H - D.L, np.maximum((D.H - D.C.shift()).abs(), (D.L - D.C.shift()).abs())); D["atr"] = tr.rolling(20).mean()
D["hi55"], D["lo55"] = D.H.rolling(55).max().shift(1), D.L.rolling(55).min().shift(1)
D["hi20"], D["lo20"] = D.H.rolling(20).max().shift(1), D.L.rolling(20).min().shift(1)
D["sma200"], D["s20"], D["s100"] = D.C.rolling(200).mean(), D.C.rolling(20).mean(), D.C.rolling(100).mean()
D = D.dropna(); O, H, L, C = D.O.values, D.H.values, D.L.values, D.C.values; WT = D.index.day_of_week.values; n = len(D)
def lauf(regel, k2=1.0):
    pos = 0; e = 0.0; sl = 0.0; t0 = 0; out = []; sperre = 0
    for i in range(1, n - 1):
        if pos != 0:                                                     # Stop intraday (zum Level, Luecke zur Eroeffnung)
            hit = (pos == 1 and L[i] <= sl) or (pos == -1 and H[i] >= sl)
            if hit:
                f = min(sl, O[i]) if pos == 1 else max(sl, O[i]); out.append((D.index[i], pos * (f - e) / e * 100 - kost(t0, i, e, k2))); sperre = pos; pos = 0; continue
        r = D.iloc[i]; sig = 0
        if regel in ("T1", "T2"):
            if pos == 1 and C[i] < r.lo20: sig = -9
            elif pos == -1 and C[i] > r.hi20: sig = -9
            elif pos == 0 and C[i] > r.hi55 and (regel == "T1" or C[i] > r.sma200): sig = 1
            elif pos == 0 and regel == "T1" and C[i] < r.lo55: sig = -1
        else:
            want = 1 if r.s20 > r.s100 else (-1 if regel == "T3" else 0)
            if want != sperre: sperre = 0
            if pos != want: sig = -9 if want == 0 else want
            if sperre != 0 and want == sperre: sig = 0 if pos == 0 else sig
        if sig == -9 or (sig != 0 and pos != 0 and sig != pos):          # raus zur naechsten Eroeffnung
            f = O[i + 1]; out.append((D.index[i + 1], pos * (f - e) / e * 100 - kost(t0, i + 1, e, k2))); pos = 0
            if sig == -9: continue
        if sig in (1, -1) and pos == 0:
            pos = sig; e = O[i + 1]; t0 = i + 1; sl = e - pos * (2.0 if regel in ("T1", "T2") else 3.0) * r.atr
    return pd.Series(dict(out)) if out else pd.Series(dtype=float)
def kost(t0, t1, e, k2):
    naechte = sum(3 if WT[j] == 2 else 1 for j in range(t0, t1))
    return k2 * (0.012 + 0.015 * naechte)
E = {}
q("r851 - Gold-Swing-Trendfolger (Tageskerzen 2009-2026), % vom Kurs je Trade netto")
for rg in ("T1", "T2", "T3", "T4"):
    x = lauf(rg); x2 = lauf(rg, 2.0); j = x.index.year; Lm, Pm = j <= 2017, j >= 2018
    E[rg] = dict(pfL=pf(x[Lm]), pfP=pf(x[Pm]), nL=Lm.sum(), nP=Pm.sum(), p2=pf(x2[x2.index.year >= 2018]), p=pw(x.mean() / x.std() * np.sqrt(len(x))))
    e = E[rg]; jj = x.groupby(j).sum()
    q(f"  {rg}: Trades {len(x):4d} | PF Lernen {e['pfL']:.2f} (n {e['nL']}) Pruefen {e['pfP']:.2f} (n {e['nP']}) | doppelte Kosten {e['p2']:.2f} | Jahre plus {(jj > 0).sum()}/{len(jj)} | Summe {x.sum():+.0f} % | p {e['p']:.4f}")
ps = sorted(E, key=lambda k: E[k]["p"]); bh = set()
for i, k in enumerate(ps, 1):
    if E[k]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
OK = [k for k in E if k in bh and min(E[k]["pfL"], E[k]["pfP"]) > 1.15 and min(E[k]["nL"], E[k]["nP"]) >= 25 and E[k]["p2"] > 1.0]
q(f"=============== ERGEBNIS r851: bestanden {OK or 'keine'}")
open("r851_log.txt", "w").write("\n".join(LOG) + "\n")
