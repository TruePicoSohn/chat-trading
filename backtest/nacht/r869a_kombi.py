# r869 A: Indikator-Paare + Konsens als Filter/Gewicht fuer ORB, GOLD, BTC_T1, BTC_T2. Vorab r869_vorab.json (Commit 0c17d6c). Aufruf: cd backtest/nacht && python3 r869a_kombi.py
import itertools, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
X = pd.read_parquet("r866_trades.parquet"); RICHT = ["D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "W1", "W2", "H1", "H4", "G1"]; REG = ["R1", "R2", "R3", "R4", "R5", "R6"]
GR = {"ORB": 2017, "GOLD": 2017, "BTC_T1": 2022, "BTC_T2": 2022}
def test(bot, nm, B, ag):
    gr = GR[bot]; y = B.tag.dt.year; L = (y <= gr) & ((y >= 2019) if bot.startswith("BTC") else True); P = y > gr
    a1, b1 = B.R[L & ag], B.R[L & ~ag]
    if min(len(a1), len(b1)) < 30: return None
    t = (a1.mean() - b1.mean()) / sqrt(a1.var() / len(a1) + b1.var() / len(b1)); w = B.R * np.where(ag, 1.5, 0.5)
    return dict(bot=bot, f=nm, nA=len(a1), nD=len(b1), mA=a1.mean(), mD=b1.mean(), p=pw(t), mA2=B.R[P & ag].mean(), mD2=B.R[P & ~ag].mean(), nA2=(P & ag).sum(),
                sh0=sh(B.R[P]), shW=sh(w[P]), pf0=pf(B.R[P]), pfH=pf(B.R[P & ag]), s0=B.R[P].sum(), sH=B.R[P & ag].sum(), sW=w[P].sum())
def zust(B, f): return ((B[f] == B.d) if f in RICHT else (B[f] == True)).fillna(False).astype(bool)
A1, A2 = [], []
for bot, B in X.groupby("bot"):
    B = B.reset_index(drop=True); Z = {f: zust(B, f) for f in RICHT + REG}
    for f1, f2 in itertools.combinations(RICHT + REG, 2):
        r = test(bot, f"{f1}+{f2}", B, Z[f1] & Z[f2])
        if r: A1.append(r)
    kons = sum((B[f] == B.d).astype(int) - (B[f] == -B.d).astype(int) for f in RICHT)
    for nm, ag in (("Konsens>=4", kons >= 4), ("Konsens>=8", kons >= 8), ("Konsens<=-4", kons <= -4)):
        r = test(bot, nm, B, ag)
        if r: A2.append(r)
def bh(E):
    E = pd.DataFrame(E).sort_values("p").reset_index(drop=True); m = len(E)
    E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]
    E["ok"] = E.bh & (E.mA2 > E.mD2) & (E.shW > E.sh0) & (E.pfH > E.pf0); return E
for nm, E in (("A1 Paare", bh(A1)), ("A2 Konsens", bh(A2))):
    q(f"\nr869 {nm}: {len(E)} Hypothesen | BH-FDR q 0,10: {E.bh.sum()} | im Pruefen bestaetigt: {E.ok.sum()}")
    q("  bot     Filter         Lernen n zu/rest  R zu/rest      p      | Pruefen R zu/rest (n zu) | Sharpe Basis/Gewicht | PF Basis/hart | Summe Basis/hart/Gewicht | BH ok")
    for r in E.head(15).itertuples():
        q(f"  {r.bot:7s} {r.f:13s}  {r.nA:4d}/{r.nD:4d}  {r.mA:+.3f}/{r.mD:+.3f}  {r.p:.5f} | {r.mA2:+.3f}/{r.mD2:+.3f} ({r.nA2}) | {r.sh0:.3f}/{r.shW:.3f} | {r.pf0:.2f}/{r.pfH:.2f} | "
          f"{r.s0:+6.1f}/{r.sH:+6.1f}/{r.sW:+6.1f} | {'J' if r.bh else '-'} {'J' if r.ok else '-'}")
    E.to_csv(f"r869a_{nm.split()[0]}.csv", index=False)
open("r869a_log.txt", "w").write("\n".join(LOG) + "\n")
