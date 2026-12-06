# r917: EFF-Stundenmomentum BTC/ETH als eigene Strategie. Vorab r917_vorab.json. Aufruf: cd backtest/nacht && python3 r917_krypto_eff.py
import glob, zipfile, numpy as np, pandas as pd
from math import erf, sqrt
s85 = open("r885_krypto_fluss.py").read(); exec(s85[:s85.index("ST = {}")])
LOG.clear(); E = []
for s in ("BTC", "ETH"):
    H = stunden(lade(s)); r = (H.c / H.o - 1).abs(); eff = r / H.v
    er = eff / eff.rolling(720, min_periods=360).mean().shift(1); gross = r > r.rolling(720, min_periods=360).mean().shift(1)
    sig = H.kr.where((er > 2) & gross, 0)
    for n in (4, 24):
        x = halten(H, sig, n).dropna().sort_index(); j = x.index.year; L, P = (j >= 2019) & (j <= 2022), j >= 2023; xl, xp = x[L], x[P]
        t = xl.mean() / xl.std() * np.sqrt(len(xl))
        E.append(dict(v=f"{s} {n}h", nL=len(xl), nP=len(xp), pfL=pf(xl), pfP=pf(xp), mL=xl.mean() * 100, mP=xp.mean() * 100, p2=pf(xp - KOST), p=pw(t)))
E = pd.DataFrame(E).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & (E.pfP > 1.15) & (E.mP > 0) & (E.p2 > 1.0)
q(f"r917 - EFF-Stundenmomentum Krypto | {m} Varianten | BH q 0,10: {E.bh.sum()} | BESTANDEN: {E.ok.sum()}")
for r in E.itertuples(): q(f"  {r.v:7s} | Lernen n {r.nL:4d} PF {r.pfL:.2f} Mittel {r.mL:+.3f} % p {r.p:.4f} | Pruefen n {r.nP:4d} PF {r.pfP:.2f} Mittel {r.mP:+.3f} % dopp.K {r.p2:.2f} | {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r917_log.txt", "w").write("\n".join(LOG) + "\n")
