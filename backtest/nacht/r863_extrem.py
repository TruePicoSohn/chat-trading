# r863: seltene grosse Asien/London/Wochenend-Signale. Vorab r863_vorab.json. Aufruf: cd backtest/nacht && python3 r863_extrem.py
import glob, zipfile, numpy as np, pandas as pd, numba
from math import erf, sqrt
s9 = open("r849_ausstiege.py").read(); exec(s9[s9.index("@numba.njit(cache=True)"):s9.index("RASTER =")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
def parq(muster):
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(muster))]).drop_duplicates("t").sort_values("t"); return K[["t", "o", "h", "l", "c"]]
def btc():
    T = []
    for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
        if int(f[-11:-7]) < 2018: continue
        z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4]); d.columns = ["t", "o", "h", "l", "c"]
        d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T.append(d)
    return pd.concat(T).drop_duplicates("t").sort_values("t")
MKT = {"NQ": (lambda: parq("/home/user/btc/databento/NQ_1m/*.parquet"), 0.00006, 2017, False), "GOLD": (lambda: parq("/home/user/btc/histdata/XAUUSD_1m/*.parquet"), 0.00012, 2017, False),
       "BTC": (btc, 0.0009, 2022, True)}
PAARE = {"A1": ((18, 0), (3, 0), (9, 30)), "A2": ((18, 0), (3, 0), (16, 0)), "L1": ((3, 0), (9, 30), (16, 0))}
KS = (1.0, 1.5)
def zeit(tag, hm, nach=None):                                            # Handelstag 'tag' beginnt 18:00 NY am Vortag
    t = tag - pd.Timedelta(days=1) + pd.Timedelta(hours=hm[0], minutes=hm[1]) if hm[0] >= 18 else tag + pd.Timedelta(hours=hm[0], minutes=hm[1])
    if nach is not None and t <= nach: t += pd.Timedelta(days=1)
    return t
E, SER = {}, {}
for mk, (lad, kost, gr, alle_tage) in MKT.items():
    K = lad(); ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    o, h, l, c = (K[x].to_numpy() for x in "ohlc"); td = (ny + pd.Timedelta(hours=6)).normalize()
    D = pd.DataFrame({"h": h, "l": l, "c": c}, index=td).groupby(level=0).agg(H=("h", "max"), L=("l", "min"), C=("c", "last"), n=("c", "size"))
    tr = np.maximum(D.H - D.L, np.maximum((D.H - D.C.shift()).abs(), (D.L - D.C.shift()).abs())); ATR = tr.rolling(20).mean().shift(1)
    tage = [d for d in D.index if (alle_tage or d.day_of_week < 5) and D.n[d] > 600 and np.isfinite(ATR[d])]
    def ix(ts):
        i = ny.searchsorted(ts); return i if i < len(ny) and (ny[i] - ts) <= pd.Timedelta(minutes=5) else -1
    for pn, (a, b, z_) in PAARE.items():
        res = {(k, r): {} for k in KS for r in (1, -1)}; res2 = {(k, r): {} for k in KS for r in (1, -1)}; n_tage = 0
        for d in tage:
            ta = zeit(d, a); tb = zeit(d, b, ta); tz = zeit(d, z_, tb); ia, ib, iz = ix(ta), ix(tb), ix(tz)
            if min(ia, ib, iz) < 0 or not (ia < ib < iz): continue
            n_tage += 1; A = ATR[d]; mv = o[ib] - o[ia]; len1 = (tb - ta).total_seconds() / 60
            seg = slice(ib, iz + 1); msg = np.arange(iz + 1 - ib, dtype=np.int64)
            for k in KS:
                if abs(mv) <= k * A * np.sqrt(len1 / 1440): continue
                for r in (1, -1):
                    dd = int(np.sign(mv)) * r; g = aus(msg, o[seg], h[seg], l[seg], c[seg], 0, o[ib], dd, 0.5 * A, 0.0, 0, 0, 0, len(msg) - 1, 0)
                    res[(k, r)][d] = g / o[ib] - kost; res2[(k, r)][d] = g / o[ib] - 2 * kost
        for (k, r), v in res.items():
            nm = f"{mk} {pn} k{k} {'mit' if r == 1 else 'gegen'}"; x = pd.Series(v).sort_index(); x2 = pd.Series(res2[(k, r)]).sort_index()
            if len(x) < 20: continue
            j = x.index.year; L = (j <= gr) & (j >= (2019 if mk == "BTC" else 2000)); P = j > gr; SER[nm] = x
            E[nm] = dict(hf=len(x) / max(n_tage, 1), pfL=pf(x[L]), pfP=pf(x[P]), p2=pf(x2[x2.index.year > gr]), p=pw(x.mean() / x.std() * np.sqrt(len(x))), nL=L.sum(), nP=P.sum())
    if mk in ("NQ", "GOLD"):                                              # Wochenend-Luecke
        fin = 0.0002 if mk == "NQ" else 0.00015; res = {(k, r): {} for k in KS for r in (1, -1)}; res2 = {(k, r): {} for k in KS for r in (1, -1)}; n_tage = 0
        for d in tage:
            if d.day_of_week != 0: continue                                 # Montag-Handelstag (beginnt So 18:00)
            ia, ib, iz = ix(d - pd.Timedelta(days=3) + pd.Timedelta(hours=16, minutes=55)), ix(d - pd.Timedelta(hours=6)), ix(d + pd.Timedelta(hours=16))
            if min(ia, ib, iz) < 0 or not (ia < ib < iz): continue
            n_tage += 1; A = ATR[d]; mv = o[ib] - o[ia]; seg = slice(ib, iz + 1); msg = np.arange(iz + 1 - ib, dtype=np.int64)
            for k in KS:
                if abs(mv) <= k * A: continue
                for r in (1, -1):
                    dd = int(np.sign(mv)) * r; g = aus(msg, o[seg], h[seg], l[seg], c[seg], 0, o[ib], dd, 0.5 * A, 0.0, 0, 0, 0, len(msg) - 1, 0)
                    res[(k, r)][d] = g / o[ib] - kost - fin; res2[(k, r)][d] = g / o[ib] - 2 * (kost + fin)
        for (k, r), v in res.items():
            nm = f"{mk} W k{k} {'mit' if r == 1 else 'gegen'}"; x = pd.Series(v).sort_index(); x2 = pd.Series(res2[(k, r)]).sort_index()
            if len(x) < 20: continue
            j = x.index.year; L = j <= gr; P = j > gr; SER[nm] = x
            E[nm] = dict(hf=len(x) / max(n_tage, 1), pfL=pf(x[L]), pfP=pf(x[P]), p2=pf(x2[x2.index.year > gr]), p=pw(x.mean() / x.std() * np.sqrt(len(x))), nL=L.sum(), nP=P.sum())
    print(mk, "fertig", flush=True)
ps = sorted(E, key=lambda k: E[k]["p"]); bh = set()
for i, k in enumerate(ps, 1):
    if E[k]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
q(f"r863 - seltene grosse Asien/London/Wochenend-Signale, {len(E)} Varianten, sortiert nach p (beste 20):")
for k in ps[:20]:
    e = E[k]; q(f"  {k:24s} n {e['nL']}/{e['nP']} | Anteil Tage {e['hf']:.2f} | PF Lernen {e['pfL']:.2f} Pruefen {e['pfP']:.2f} | doppelte Kosten {e['p2']:.2f} | p {e['p']:.4f}{' | BH' if k in bh else ''}")
OK = [k for k in E if k in bh and min(E[k]["nL"], E[k]["nP"]) >= 30 and min(E[k]["pfL"], E[k]["pfP"]) > 1.2 and E[k]["p2"] > 1.0]
q(f"\n  BH-FDR q 0,10: {len(bh)} Varianten")
q(f"=============== ERGEBNIS r863: bestanden {OK or 'keine'}")
pd.DataFrame(SER).to_parquet("r863_serien.parquet"); open("r863_log.txt", "w").write("\n".join(LOG) + "\n")
