# r876: VIX + VIX-Laufzeitstruktur (Vortag) als Hilfe fuer ORB, GOLD, BTC_T1, BTC_T2. Vorab r876_vorab.json (Commit 435da66). Aufruf: cd backtest/nacht && python3 r876_vix.py
import numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
lv = lambda f: pd.read_csv(f"/home/user/btc/cboe/{f}.csv", parse_dates=["DATE"], date_format="%m/%d/%Y").set_index("DATE").CLOSE
V = pd.DataFrame({"v": lv("VIX"), "v3": lv("VIX3M")})
F = pd.DataFrame({"vix": V.v, "ts": V.v / V.v3, "ch5": V.v / V.v.shift(5) - 1, "pz": V.v.rolling(252).rank(pct=True)}).shift(1)   # nur Vortag
X = pd.read_parquet("r866_trades.parquet"); GR = {"ORB": 2017, "GOLD": 2017, "BTC_T1": 2022, "BTC_T2": 2022}; ERG = []
for bot, B in X.groupby("bot"):
    B = B.set_index("tag"); f = F.reindex(B.index.normalize(), method="ffill"); f.index = B.index; d = B.d
    Z = {"V1": f.vix > 20, "V2": f.vix > 30, "V3": f.vix < 15, "V4": f.ts > 1, "V5": f.ts < 0.85, "V6": f.ch5 > 0.2, "V7": f.ch5 < -0.15, "V8": f.pz > 0.8,
         "V9": ((d == -1) & (f.vix > 20)) | ((d == 1) & (f.vix <= 20))}
    y = B.index.year; gr = GR[bot]; L = (y <= gr) & ((y >= 2019) if bot.startswith("BTC") else True); P = y > gr
    for k, ag in Z.items():
        ag = ag.fillna(False).astype(bool).values; a1, b1 = B.R[L & ag], B.R[L & ~ag]
        if min(len(a1), len(b1)) < 30: continue
        t = (a1.mean() - b1.mean()) / sqrt(a1.var() / len(a1) + b1.var() / len(b1)); w = B.R * np.where(ag, 1.5, 0.5)
        ERG.append(dict(bot=bot, f=k, nA=len(a1), nD=len(b1), mA=a1.mean(), mD=b1.mean(), p=pw(t), mA2=B.R[P & ag].mean(), mD2=B.R[P & ~ag].mean(), nA2=(P & ag).sum(),
                        sh0=sh(B.R[P]), shW=sh(w[P]), pf0=pf(B.R[P]), pfH=pf(B.R[P & ag]), s0=B.R[P].sum(), sH=B.R[P & ag].sum(), sW=w[P].sum()))
E = pd.DataFrame(ERG).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & (E.mA2 > E.mD2) & (E.shW > E.sh0) & (E.pfH > E.pf0)
q(f"r876 - VIX als Hilfe: {m} Hypothesen | BH-FDR q 0,10: {E.bh.sum()} | im Pruefen bestaetigt: {E.ok.sum()}")
q("  bot     filt  Lernen n zu/rest  R zu/rest      p      | Pruefen R zu/rest (n zu) | Sharpe Basis/Gewicht | PF Basis/hart | Summe Basis/hart/Gewicht | BH ok")
for r in E.head(15).itertuples():
    q(f"  {r.bot:7s} {r.f:4s}  {r.nA:4d}/{r.nD:4d}  {r.mA:+.3f}/{r.mD:+.3f}  {r.p:.5f} | {r.mA2:+.3f}/{r.mD2:+.3f} ({r.nA2}) | {r.sh0:.3f}/{r.shW:.3f} | {r.pf0:.2f}/{r.pfH:.2f} | "
      f"{r.s0:+6.1f}/{r.sH:+6.1f}/{r.sW:+6.1f} | {'J' if r.bh else '-'} {'J' if r.ok else '-'}")
E.to_csv("r876_ergebnis.csv", index=False); open("r876_log.txt", "w").write("\n".join(LOG) + "\n")
