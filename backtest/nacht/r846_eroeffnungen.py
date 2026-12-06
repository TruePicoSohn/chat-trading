# r846: r842-Struktur (5-Min-Eroeffnungskerze, Koerper > 0,1 ATR, Stop 0,1 ATR, 10R) an 10 weiteren Eroeffnungen. Vorab r846_vorab.json (Commit e582dd0).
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
DATEN = {"NQ": lambda: parq("/home/user/btc/databento/NQ_1m/*.parquet"), "XAU": lambda: parq("/home/user/btc/histdata/XAUUSD_1m/*.parquet"),
         "BTC": btc, "UJ": lambda: parq("/home/user/btc/histdata/USDJPY_1m/*.parquet")}
KOMBI = {"NQ_0300": ("NQ", "America/New_York", 180, 565, 0.00006, 2017), "NQ_0830": ("NQ", "America/New_York", 510, 955, 0.00006, 2017),
         "NQ_1000": ("NQ", "America/New_York", 600, 955, 0.00006, 2017),
         "XAU_0300": ("XAU", "America/New_York", 180, 495, 0.00012, 2017), "XAU_0820": ("XAU", "America/New_York", 500, 1015, 0.00012, 2017),
         "XAU_0930": ("XAU", "America/New_York", 570, 1015, 0.00012, 2017),
         "BTC_0930": ("BTC", "America/New_York", 570, 955, 0.0009, 2022), "BTC_0000": ("BTC", "UTC", 0, 480, 0.0009, 2022),
         "UJ_2000": ("UJ", "Asia/Tokyo", 540, 900, 0.00007, 2019), "UJ_0300": ("UJ", "Europe/London", 480, 720, 0.00007, 2019)}
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
E, ROH, SER = {}, {}, {}
q("r846 - 5-Min-Eroeffnungs-Struktur (Koerper > 0,1 ATR, Stop 0,1 ATR, Ziel 10R) an 10 Eroeffnungen, Ergebnis in R")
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
q(f"=============== ERGEBNIS r846: bestanden {OK or 'keine'}")
pd.DataFrame(SER).to_parquet("r846_R.parquet"); open("r846_log.txt", "w").write("\n".join(LOG) + "\n")
