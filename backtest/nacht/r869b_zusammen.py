# r869 B: alte Strategien zusammen - Uebereinstimmung zweier Bots/Maerkte am selben Tag als Gewicht. Vorab r869_vorab.json (Commit 0c17d6c).
# Aufruf: cd backtest/nacht && python3 r869b_zusammen.py
import glob, zipfile, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
def ny_idx(t): return pd.to_datetime(t, unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
def parq(m):
    K = pd.concat([pd.read_parquet(f, columns=["t", "o"]) for f in sorted(glob.glob(m))]).drop_duplicates("t").sort_values("t"); return ny_idx(K.t.to_numpy()), K.o.to_numpy()
def btc():
    T = []
    for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
        if int(f[-11:-7]) < 2019: continue
        z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1]); d.columns = ["t", "o"]
        d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T.append(d)
    K = pd.concat(T).drop_duplicates("t").sort_values("t"); return ny_idx(K.t.to_numpy()), K.o.to_numpy()
MK = {"NQ": parq("/home/user/btc/databento/NQ_1m/*.parquet"), "GOLD": parq("/home/user/btc/histdata/XAUUSD_1m/*.parquet"), "BTC": btc()}
def px(mk, ts):
    ny, o = MK[mk]; i = ny.searchsorted(ts); return o[i] if i < len(ny) and (ny[i] - ts) <= pd.Timedelta(minutes=5) else np.nan
def bew(mk, tag, von, bis):                    # von/bis = (Tage-Versatz, Stunde, Minute)
    a = px(mk, tag + pd.Timedelta(days=von[0], hours=von[1], minutes=von[2])); b = px(mk, tag + pd.Timedelta(days=bis[0], hours=bis[1], minutes=bis[2])); return np.sign(b - a)
X = pd.read_parquet("r866_trades.parquet"); T = {b: g.set_index("tag")[["d", "R"]] for b, g in X.groupby("bot")}
H = []
def hyp(nm, bot, s, gr, ab=None):
    B = T[bot].copy(); B["s"] = s.reindex(B.index) if isinstance(s, pd.Series) else [s(t) for t in B.index]
    B = B[B.s.notna() & (B.s != 0)]
    if ab is not None: B = B[B.index >= ab]
    y = B.index.year; L, P = y <= gr, y > gr
    for art, ag in (("a gleich", B.s == B.d), ("b entgegen", B.s == -B.d)):
        a1, b1 = B.R[L & ag], B.R[L & ~ag]
        if min(len(a1), len(b1)) < 30: continue
        t = (a1.mean() - b1.mean()) / sqrt(a1.var() / len(a1) + b1.var() / len(b1)); w = B.R * np.where(ag, 1.5, 0.5)
        H.append(dict(h=f"{nm} {art}", bot=bot, nA=len(a1), nD=len(b1), mA=a1.mean(), mD=b1.mean(), p=pw(t), mA2=B.R[P & ag].mean(), mD2=B.R[P & ~ag].mean(),
                      sh0=sh(B.R[P]), shW=sh(w[P]), pf0=pf(B.R[P]), pfH=pf(B.R[P & ag]), s0=B.R[P].sum(), sH=B.R[P & ag].sum(), sW=w[P].sum()))
hyp("B2 ORB~Gold-Nacht", "ORB", T["GOLD"].d, 2017)
hyp("B3 BTC-T1~ORB", "BTC_T1", T["ORB"].d, 2022)
hyp("B4 BTC-T1~NQ 08:30-11:00", "BTC_T1", lambda t: bew("NQ", t, (0, 8, 30), (0, 10, 59)), 2022)
hyp("B5 Gold~NQ 20:00-08:20", "GOLD", lambda t: bew("NQ", t, (-1, 20, 0), (0, 8, 19)), 2017)
hyp("B6 BTC-T2~ORB", "BTC_T2", T["ORB"].d, 2022)
hyp("B7 ORB~BTC 08:30-09:30", "ORB", lambda t: bew("BTC", t, (0, 8, 30), (0, 9, 29)) if t.year >= 2019 else np.nan, 2022, ab=pd.Timestamp("2019-01-01"))
hyp("B8 ORB~Gold 20:00-09:30", "ORB", lambda t: bew("GOLD", t, (-1, 20, 0), (0, 9, 29)), 2017)
E = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & (E.mA2 > E.mD2) & (E.shW > E.sh0) & (E.pfH > E.pf0)
q(f"r869 B - Bots zusammen: {m} Hypothesen | BH-FDR q 0,10: {E.bh.sum()} | im Pruefen bestaetigt: {E.ok.sum()}")
q("  Hypothese                         Lernen n pass/rest R pass/rest   p      | Pruefen R pass/rest | Sharpe Basis/Gewicht | PF Basis/hart | Summe Basis/hart/Gewicht | BH ok")
for r in E.itertuples():
    q(f"  {r.h:33s} {r.nA:4d}/{r.nD:4d} {r.mA:+.3f}/{r.mD:+.3f} {r.p:.4f} | {r.mA2:+.3f}/{r.mD2:+.3f} | {r.sh0:.3f}/{r.shW:.3f} | {r.pf0:.2f}/{r.pfH:.2f} | {r.s0:+6.1f}/{r.sH:+6.1f}/{r.sW:+6.1f} | {'J' if r.bh else '-'} {'J' if r.ok else '-'}")
E.to_csv("r869b_ergebnis.csv", index=False); open("r869b_log.txt", "w").write("\n".join(LOG) + "\n")
