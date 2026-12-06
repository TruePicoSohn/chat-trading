# r881b: BTC-Orderflow im Fenster 08:30-11:00 als Hilfe fuer BTC T1/T2. Vorab r881_vorab.json (Commit 6f36650). Aufruf: cd backtest/nacht && python3 r881b_btc_fluss_test.py
import glob, zipfile, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
T = []
for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
    if int(f[-11:-7]) < 2018: continue
    z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 4, 5, 9]); d.columns = ["t", "o", "c", "v", "tb"]
    d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T.append(d)
K = pd.concat(T).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); K.index = ny
mi = K.index.hour * 60 + K.index.minute; W = K[(mi >= 510) & (mi < 660)]
F = W.groupby(W.index.normalize()).agg(v=("v", "sum"), tb=("tb", "sum"), o=("o", "first"), c=("c", "last"), n=("v", "size"))
F = F[F.n >= 140]; F["imb"] = (2 * F.tb - F.v) / F.v; F["volr"] = F.v / F.v.rolling(20, min_periods=10).median().shift(1); F["d"] = np.sign(F.c - F.o)
R = pd.read_parquet("r855_R.parquet"); ERG = []
for teil, sp in (("T1", "T1|L20"), ("T2", "T2|Basis")):
    B = R[[sp]].dropna().rename(columns={sp: "R"}).join(F, how="inner"); y = B.index.year; L, P = (y >= 2019) & (y <= 2022), y >= 2023
    grenze = B.imb.abs()[L].quantile(1 / 3)
    Z = {"F1": np.sign(B.imb) == B.d, "F2": B.imb.abs() >= grenze, "F3": B.volr >= 1, "F4": (np.sign(B.imb) == B.d) & (B.volr >= 1)}
    q(f"r881b {teil}: {len(B)} Signaltage (Lernen {L.sum()}, Pruefen {P.sum()}), F2-Grenze |imb| >= {grenze:.4f} (aus Lernen)")
    for k, ag in Z.items():
        ag = ag.fillna(False).astype(bool).values; a1, b1 = B.R[L & ag], B.R[L & ~ag]; a2, b2 = B.R[P & ag], B.R[P & ~ag]
        if min(len(a1), len(b1), len(a2), len(b2)) < 15: q(f"   {k}: zu wenige ({len(a1)}/{len(b1)} | {len(a2)}/{len(b2)})"); continue
        t1 = (a1.mean() - b1.mean()) / sqrt(a1.var() / len(a1) + b1.var() / len(b1)); t2 = (a2.mean() - b2.mean()) / sqrt(a2.var() / len(a2) + b2.var() / len(b2))
        w = B.R * np.where(ag, 1.5, 0.5)
        ERG.append(dict(teil=teil, f=k, nA=len(a1), nD=len(b1), mA=a1.mean(), mD=b1.mean(), p=pw(t1), nA2=len(a2), nD2=len(b2), mA2=a2.mean(), mD2=b2.mean(), p2=pw(t2),
                        sh0=sh(B.R[P]), shW=sh(w[P]), pf0=pf(B.R[P]), pfH=pf(B.R[P & ag]), s0=B.R[P].sum(), sH=B.R[P & ag].sum(), sW=w[P].sum()))
E = pd.DataFrame(ERG).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]
E["ok"] = E.bh & (E.mA2 > E.mD2) & (E.p2 < 0.05) & (E.shW > E.sh0) & (E.pfH > E.pf0)
q(f"\n  {m} Hypothesen | BH (Lernen): {E.bh.sum()} | im Pruefen bestaetigt (p < 0,05 + Sharpe + PF): {E.ok.sum()}")
q("  Teil Filt | Lernen n zu/rest  R zu/rest     p     | PRUEFEN n zu/rest  R zu/rest     p     | Sharpe Basis/Gewicht | PF Basis/hart | Summe Basis/hart/Gewicht | BH ok")
for r in E.itertuples():
    q(f"  {r.teil}   {r.f}  | {r.nA:3d}/{r.nD:3d} {r.mA:+.3f}/{r.mD:+.3f} {r.p:.4f} | {r.nA2:3d}/{r.nD2:3d} {r.mA2:+.3f}/{r.mD2:+.3f} {r.p2:.4f} | {r.sh0:.3f}/{r.shW:.3f} | {r.pf0:.2f}/{r.pfH:.2f} | "
      f"{r.s0:+6.1f}/{r.sH:+6.1f}/{r.sW:+6.1f} | {'J' if r.bh else '-'} {'J' if r.ok else '-'}")
F.to_parquet("r881_fluss_fenster.parquet"); E.to_csv("r881_ergebnis.csv", index=False); open("r881b_log.txt", "w").write("\n".join(LOG) + "\n")
