# r856: BTC Wochenende / Tages-Trend / Nasdaq-ORB -> BTC mit FTMO-Kosten. Vorab r856_vorab.json (Commit 004c971). Aufruf: cd backtest/nacht && python3 r856_btc_weiter.py
import glob, zipfile, numpy as np, pandas as pd, numba
from math import erf, sqrt
s9 = open("r849_ausstiege.py").read(); exec(s9[s9.index("@numba.njit(cache=True)"):s9.index("RASTER =")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); KOST, HALT = 0.0009, 0.0005
T = []
for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
    if int(f[-11:-7]) < 2018: continue
    z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4]); d.columns = ["t", "o", "h", "l", "c"]
    d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T.append(d)
K = pd.concat(T).drop_duplicates("t").sort_values("t").reset_index(drop=True)
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
o, h, l, c = (K[k].to_numpy() for k in "ohlc"); mm = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64)
def ix(ts):
    i = ny.searchsorted(ts); return i if i < len(ny) and (ny[i] - ts) <= pd.Timedelta(minutes=5) else -1
td = (ny + pd.Timedelta(hours=6)).normalize()
D = pd.DataFrame({"o": o, "h": h, "l": l, "c": c}, index=td).groupby(level=0).agg(O=("o", "first"), H=("h", "max"), L=("l", "min"), C=("c", "last"))
tr = np.maximum(D.H - D.L, np.maximum((D.H - D.C.shift()).abs(), (D.L - D.C.shift()).abs())); D["atr"] = tr.rolling(20).mean()
E, SER = {}, {}
def werte(nm, x, x2, nmin):
    x = x.sort_index(); x2 = x2.sort_index(); j = x.index.year; Lm, Pm = (j >= 2019) & (j <= 2022), j >= 2023; SER[nm] = x
    E[nm] = dict(pfL=pf(x[Lm]), pfP=pf(x[Pm]), nL=Lm.sum(), nP=Pm.sum(), p2=pf(x2[x2.index.year >= 2023]), p=pw(x.mean() / x.std() * np.sqrt(len(x))) if len(x) > 2 else 1, nmin=nmin)
    e = E[nm]; q(f"  {nm}: Trades {len(x):4d} | PF Lernen {e['pfL']:.2f} (n {e['nL']}) Pruefen {e['pfP']:.2f} (n {e['nP']}) | doppelte Kosten {e['p2']:.2f} | Summe {100 * x.sum():+.0f} % | p {e['p']:.4f}")
q("r856 - BTC mit FTMO-Kosten (0,09 %/Runde + 0,05 %/Nacht), Ergebnis in % vom Kurs je Trade")
# W1 Wochenende
w1, w2 = {}, {}
for fr in pd.date_range("2019-01-04", "2026-11-20", freq="W-FRI"):
    i0, i1 = ix(fr + pd.Timedelta(hours=17)), ix(fr + pd.Timedelta(days=2, hours=18)); iend = ix(fr + pd.Timedelta(days=7, hours=16))
    if min(i0, i1, iend) < 0: continue
    pf_, ps = o[i0], o[i1]; d = 1 if ps > pf_ else -1; R = abs(ps - pf_)
    if R <= 0: continue
    seg = slice(i1, iend + 1); msg = np.arange(iend + 1 - i1, dtype=np.int64)
    g = aus(msg, o[seg], h[seg], l[seg], c[seg], 0, ps, d, R, 2.0, 0, 0, 0, len(msg) - 1, 0)
    for nn in range(1, 6):
        pass
    tage = 5; w1[ny[i1]] = g / ps - KOST - HALT * tage; w2[ny[i1]] = g / ps - 2 * KOST - 2 * HALT * tage
werte("W1", pd.Series(w1), pd.Series(w2), 30)
# T1-T3 Tages-Trend long (Signal am Schluss Tag i, Handel zur Eroeffnung Tag i+1)
Dd = D.dropna(); C_, O_ = Dd.C.values, Dd.O.values; idx = Dd.index
s50, s20, s100 = Dd.C.rolling(50).mean().values, Dd.C.rolling(20).mean().values, Dd.C.rolling(100).mean().values
hi20, lo10 = Dd.H.rolling(20).max().shift(1).values, Dd.L.rolling(10).min().shift(1).values
def trend(regel):
    out, out2 = {}, {}; pos = 0; e = 0.0; t0 = 0
    for i in range(100, len(Dd) - 1):
        if regel == "T1": want = 1 if C_[i] > s50[i] else 0
        elif regel == "T3": want = 1 if s20[i] > s100[i] else 0
        else: want = 1 if (pos == 0 and C_[i] > hi20[i]) or (pos == 1 and C_[i] >= lo10[i]) else 0
        if pos == 1 and want == 0:
            x = O_[i + 1]; n = i + 1 - t0; out[idx[i + 1]] = (x - e) / e - KOST - HALT * n; out2[idx[i + 1]] = (x - e) / e - 2 * KOST - 2 * HALT * n; pos = 0
        elif pos == 0 and want == 1: pos = 1; e = O_[i + 1]; t0 = i + 1
    return pd.Series(out), pd.Series(out2)
for rg in ("T1", "T2", "T3"):
    a_, b_ = trend(rg); a_ = a_[a_.index >= "2019-01-01"]; b_ = b_[b_.index >= "2019-01-01"]; werte(rg, a_, b_, 10)
# X1 Nasdaq-ORB -> BTC
N = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/NQ_1m_20[12]*.parquet"))]).drop_duplicates("t").sort_values("t")
N.index = pd.to_datetime(N.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); nm_ = N.index.hour * 60 + N.index.minute
N = N[(nm_ >= 570) & (nm_ < 960)]; x1, x2 = {}, {}; sp = []
ATRb = D.atr.shift(1)
for tag, g in N.groupby(N.index.normalize()):
    if len(g) < 300: continue
    if len(sp) >= 14 and tag >= pd.Timestamp("2019-01-01"):
        atrn = np.mean(sp[-14:]); f5 = g[g.index < tag + pd.Timedelta(minutes=575)]
        if len(f5) >= 4 and (g.index[0] - tag) <= pd.Timedelta(minutes=571):
            bd = f5.c.iloc[-1] - g.o.iloc[0]
            if bd != 0 and abs(bd) > 0.1 * atrn and tag in ATRb.index and np.isfinite(ATRb[tag]):
                d = 1 if bd > 0 else -1; i0, i1 = ix(tag + pd.Timedelta(minutes=575)), ix(tag + pd.Timedelta(minutes=960))
                if i0 > 0 and i1 > i0:
                    seg = slice(i0, i1 + 1); e = o[i0]; R = 0.5 * ATRb[tag]
                    gg = aus(mm[seg], o[seg], h[seg], l[seg], c[seg], 0, e, d, R, 0.0, 0, 0, 0, 960, 0)
                    x1[tag] = gg / e - KOST; x2[tag] = gg / e - 2 * KOST
    sp.append(g.h.max() - g.l.min())
werte("X1", pd.Series(x1), pd.Series(x2), 30)
ps = sorted(E, key=lambda k: E[k]["p"]); bh = set()
for i, k in enumerate(ps, 1):
    if E[k]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
OK = [k for k in E if k in bh and min(E[k]["pfL"], E[k]["pfP"]) > 1.15 and min(E[k]["nL"], E[k]["nP"]) >= E[k]["nmin"] and E[k]["p2"] > 1.0]
q(f"=============== ERGEBNIS r856: bestanden {OK or 'keine'}")
pd.DataFrame(SER).to_parquet("r856_serien.parquet"); open("r856_log.txt", "w").write("\n".join(LOG) + "\n")
