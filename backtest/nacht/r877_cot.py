# r877: COT-Positionierung als Hilfe fuer GOLD, ORB, BTC_T1/T2. Vorab r877_vorab.json. Aufruf: cd backtest/nacht && python3 r877_cot.py
import glob, zipfile, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
T = []
for f in sorted(glob.glob("/home/user/btc/cftc/deacot*.zip")):
    z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), low_memory=False, dtype={"CFTC Contract Market Code": str})
    T.append(d[["CFTC Contract Market Code", "As of Date in Form YYYY-MM-DD", "Open Interest (All)", "Noncommercial Positions-Long (All)", "Noncommercial Positions-Short (All)"]])
C = pd.concat(T); C.columns = ["code", "dat", "oi", "nl", "ns"]; C["code"] = C.code.str.strip(); C["dat"] = pd.to_datetime(C.dat)
CODE = {"GOLD": "088691", "ORB": "209742", "BTC_T1": "133741", "BTC_T2": "133741"}; GR = {"ORB": 2017, "GOLD": 2017, "BTC_T1": 2022, "BTC_T2": 2022}
X = pd.read_parquet("r866_trades.parquet"); ERG = []
for bot, B in X.groupby("bot"):
    c = C[C.code == CODE[bot]].drop_duplicates("dat").sort_values("dat").set_index("dat"); net = (c.nl - c.ns) / c.oi
    fen = 104 if bot.startswith("BTC") else 156
    z = (net - net.rolling(fen, min_periods=52).mean()) / net.rolling(fen, min_periods=52).std(); ch = np.sign(net - net.shift(4))
    F = pd.DataFrame({"z": z, "ch": ch}); F.index = F.index + pd.Timedelta(days=6)                    # erst ab Montag nach Veroeffentlichung
    B = B.set_index("tag"); f = F.reindex(B.index, method="ffill"); d = B.d
    if bot == "GOLD": q(f"r877 - COT-Wochen je Markt: GOLD {len(c)}, ab {c.index[0].date()}")
    Z = {"C1": ((d == 1) & (f.z < -1)) | ((d == -1) & (f.z > 1)), "C2": ((d == 1) & (f.z > 0)) | ((d == -1) & (f.z < 0)), "C3": f.z.abs() > 1.5, "C4": f.ch == d}
    y = B.index.year; gr = GR[bot]; L = (y <= gr) & ((y >= 2019) if bot.startswith("BTC") else True); P = y > gr
    for k, ag in Z.items():
        ag = ag.fillna(False).astype(bool).values; a1, b1 = B.R[L & ag], B.R[L & ~ag]
        if min(len(a1), len(b1)) < 30: continue
        t = (a1.mean() - b1.mean()) / sqrt(a1.var() / len(a1) + b1.var() / len(b1)); w = B.R * np.where(ag, 1.5, 0.5)
        ERG.append(dict(bot=bot, f=k, nA=len(a1), nD=len(b1), mA=a1.mean(), mD=b1.mean(), p=pw(t), mA2=B.R[P & ag].mean(), mD2=B.R[P & ~ag].mean(), nA2=(P & ag).sum(),
                        sh0=sh(B.R[P]), shW=sh(w[P]), pf0=pf(B.R[P]), pfH=pf(B.R[P & ag]), s0=B.R[P].sum(), sH=B.R[P & ag].sum(), sW=w[P].sum()))
E = pd.DataFrame(ERG).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & (E.mA2 > E.mD2) & (E.shW > E.sh0) & (E.pfH > E.pf0)
q(f"r877 - COT als Hilfe: {m} Hypothesen | BH-FDR q 0,10: {E.bh.sum()} | im Pruefen bestaetigt: {E.ok.sum()}")
q("  bot     filt  Lernen n zu/rest  R zu/rest      p      | Pruefen R zu/rest (n zu) | Sharpe Basis/Gewicht | PF Basis/hart | Summe Basis/hart/Gewicht | BH ok")
for r in E.itertuples():
    q(f"  {r.bot:7s} {r.f:4s}  {r.nA:4d}/{r.nD:4d}  {r.mA:+.3f}/{r.mD:+.3f}  {r.p:.5f} | {r.mA2:+.3f}/{r.mD2:+.3f} ({r.nA2}) | {r.sh0:.3f}/{r.shW:.3f} | {r.pf0:.2f}/{r.pfH:.2f} | "
      f"{r.s0:+6.1f}/{r.sH:+6.1f}/{r.sW:+6.1f} | {'J' if r.bh else '-'} {'J' if r.ok else '-'}")
E.to_csv("r877_ergebnis.csv", index=False); open("r877_log.txt", "w").write("\n".join(LOG) + "\n")
