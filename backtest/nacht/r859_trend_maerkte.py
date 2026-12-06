# r859: Tages-Trend long (Schluss > SMA) auf Nasdaq (SMA50/200) und ETH (SMA50). Vorab r859_vorab.json. Aufruf: cd backtest/nacht && python3 r859_trend_maerkte.py
import glob, zipfile, numpy as np, pandas as pd
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
def tage(t, o, h, l, c):
    ny = pd.to_datetime(t, unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); td = (ny + pd.Timedelta(hours=6)).normalize()
    D = pd.DataFrame({"o": o, "c": c}, index=td).groupby(level=0).agg(O=("o", "first"), C=("c", "last")); return D[D.index.day_of_week < 5] if False else D
def nq():
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
    D = tage(K.t.to_numpy(), K.o.to_numpy(), K.h.to_numpy(), K.l.to_numpy(), K.c.to_numpy()); return D[D.index.day_of_week < 5]
def eth():
    T = []
    for f in sorted(glob.glob("/home/user/btc/binance/ETHUSDT_1m_klines/ETHUSDT-1m-*.zip")):
        z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 4]); d.columns = ["t", "o", "c"]
        d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T.append(d)
    K = pd.concat(T).drop_duplicates("t").sort_values("t"); return tage(K.t.to_numpy(), K.o.to_numpy(), None, None, K.c.to_numpy())
def lauf(D, n, kost, halt):
    C, O, idx = D.C.values, D.O.values, D.index; s = D.C.rolling(n).mean().values; tr = []; pos = 0
    for i in range(n, len(D) - 1):
        want = C[i] > s[i]
        if pos and not want: tr.append((t0, i + 1)); pos = 0
        elif not pos and want: pos = 1; t0 = i + 1
    net = lambda a, b, k=1: (O[b] - O[a]) / O[a] - k * (kost + halt * (idx[b] - idx[a]).days)
    return tr, net, idx
SPEC = {"N50": (nq, 50, 0.00006, 0.0002, 2017), "N200": (nq, 200, 0.00006, 0.0002, 2017), "E50": (eth, 50, 0.0015, 0.0005, 2021)}
DAT, OK, SER = {}, [], {}
q("r859 - Tages-Trend long, Ergebnis in % vom Kurs je Trade (Kosten + Finanzierung je Nacht)")
for nm, (lad, n, kost, halt, gr) in SPEC.items():
    if lad not in DAT: DAT[lad] = lad()
    tr, net, idx = lauf(DAT[lad], n, kost, halt)
    x = pd.Series({idx[b]: net(a, b) for a, b in tr}); x2 = pd.Series({idx[b]: net(a, b, 2) for a, b in tr}); SER[nm] = x
    j = x.index.year; L, P = j <= gr, j > gr; du = np.array([b - a for a, b in tr]); lo, hi = tr[0][0], tr[-1][1]
    rng = np.random.default_rng(859); zuf = np.array([sum(net(a, a + d) for d in du for a in [rng.integers(lo, hi - d)]) for _ in range(2000)])
    rp = np.mean(zuf >= x.sum()); ok = min(pf(x[L]), pf(x[P])) > 1.15 and min(L.sum(), P.sum()) >= 10 and pf(x2[x2.index.year > gr]) > 1.0 and rp <= 0.05
    if ok: OK.append(nm)
    q(f"  {nm}: Trades {len(x)} | PF Lernen {pf(x[L]):.2f} (n {L.sum()}) Pruefen {pf(x[P]):.2f} (n {P.sum()}) | doppelte Kosten {pf(x2[x2.index.year > gr]):.2f} | Summe {100 * x.sum():+.0f} % "
      f"| Zufall Median {100 * np.median(zuf):+.0f} % -> Rang-p {rp:.3f} | im Markt {du.sum() / (hi - lo):.0%} | {'BESTANDEN' if ok else 'nicht bestanden'}")
q(f"=============== ERGEBNIS r859: bestanden {OK or 'keine'}")
pd.DataFrame(SER).to_parquet("r859_serien.parquet"); open("r859_log.txt", "w").write("\n".join(LOG) + "\n")
