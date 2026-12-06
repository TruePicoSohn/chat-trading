# r874 (aus r846 erzeugt, Vorab r874_vorab.json): r842-Struktur (5-Min-Eroeffnungskerze, Koerper > 0,1 ATR, Stop 0,1 ATR, 10R) an 10 weiteren Eroeffnungen. Vorab r846_vorab.json (Commit e582dd0).
# Aufruf: cd backtest/nacht && python3 r846_eroeffnungen.py
import glob, zipfile, numpy as np, pandas as pd, numba
from math import erf, sqrt
src = open("r842_orb_netz.py").read(); exec(src[src.index("@numba.njit(cache=True)\ndef pfad_exit"):src.index("@numba.njit(cache=True)\ndef burst")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
def parq(muster):
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(muster))]).drop_duplicates("t").sort_values("t"); return K[["t", "o", "h", "l", "c"]]
def btc():
    T = []
    for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
        z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4]); d.columns = ["t", "o", "h", "l", "c"]
        d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T.append(d)
    return pd.concat(T).drop_duplicates("t").sort_values("t")
fx = lambda m: (lambda: parq(f"/home/user/ftmo-1/histdata_m1/{m}_1m/*.parquet") if glob.glob(f"/home/user/ftmo-1/histdata_m1/{m}_1m/*.parquet") else parq(f"/home/user/btc/histdata/{m}_1m/*.parquet"))
DATEN = {"EU": fx("EURUSD"), "GU": fx("GBPUSD"), "UJ": fx("USDJPY"), "AU": fx("AUDUSD"), "EJ": fx("EURJPY")}
KOMBI = {"EU_0800L": ("EU", "Europe/London", 480, 720, 0.000096, 2019), "GU_0800L": ("GU", "Europe/London", 480, 720, 0.0001, 2019),
         "EJ_0800L": ("EJ", "Europe/London", 480, 720, 0.000133, 2019), "EU_0830N": ("EU", "America/New_York", 510, 660, 0.000096, 2019),
         "GU_0830N": ("GU", "America/New_York", 510, 660, 0.0001, 2019), "UJ_0830N": ("UJ", "America/New_York", 510, 660, 0.000104, 2019),
         "AU_0900T": ("AU", "Asia/Tokyo", 540, 720, 0.000167, 2019)}
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
E, ROH, SER = {}, {}, {}
q("r874 - 5-Min-Eroeffnungs-Struktur (Koerper > 0,1 ATR, Stop 0,1 ATR, Ziel 10R) auf Devisen, Ergebnis in R")
for nm, (mk, tz, auf, aus, kost, grenze) in KOMBI.items():
    if mk not in ROH: ROH[mk] = DATEN[mk]()
    K = ROH[mk]; lt = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert(tz).tz_localize(None)
    mm = (lt.hour * 60 + lt.minute).to_numpy(); sel = (mm >= auf) & (mm <= aus)
    D = K[sel].copy(); D.index = lt[sel]; D["m"] = (mm[sel] - auf + 570).astype(np.int64); D.loc[D.m >= 570 + (aus - auf), "m"] = 955
    sp, Z = [], []
    for tag, g in D.groupby(D.index.normalize()):
        if len(g) < 0.6 * (aus - auf) or g.m.iloc[0] > 571: 
            if len(g) >= 0.6 * (aus - auf): sp.append(g.h.max() - g.l.min())
            continue
        if len(sp) >= 14:
            atr = float(np.mean(sp[-14:]))
            p, e = orb(g.m.values, g.o.values, g.h.values, g.l.values, g.c.values, 5, 0.10 * atr, 1, 0.10 * atr, 10.0)
            if np.isfinite(p): Z.append(dict(tag=tag, r1=(p - kost * e) / (0.1 * atr), r2=(p - 2 * kost * e) / (0.1 * atr)))
        sp.append(g[g.m < 955].h.max() - g[g.m < 955].l.min())
    R = pd.DataFrame(Z).set_index("tag"); j = R.index.year; L, P = j <= grenze, j > grenze; x = R.r1; SER[nm] = x
    E[nm] = dict(pfL=pf(x[L]), pfP=pf(x[P]), nL=L.sum(), nP=P.sum(), p2=pf(R.r2[P]), p=pw(x.mean() / x.std() * np.sqrt(len(x))))
    e = E[nm]; jj = x.groupby(j).sum()
    q(f"  {nm:9s} Trades {len(x):5d} | PF Lernen {e['pfL']:.2f} (n {e['nL']}) Pruefen {e['pfP']:.2f} (n {e['nP']}) | doppelte Kosten {e['p2']:.2f} | Jahre plus {(jj > 0).sum()}/{len(jj)} | {x.sum():+.0f} R | p {e['p']:.4f}")
ps = sorted(E, key=lambda k: E[k]["p"]); bh = set()
for i, k in enumerate(ps, 1):
    if E[k]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
OK = [k for k in E if k in bh and min(E[k]["pfL"], E[k]["pfP"]) > 1.15 and min(E[k]["nL"], E[k]["nP"]) >= 40 and E[k]["p2"] > 1.0]
q(f"=============== ERGEBNIS r874: bestanden {OK or 'keine'}")
pd.DataFrame(SER).to_parquet("r874_R.parquet"); open("r874_log.txt", "w").write("\n".join(LOG) + "\n")
