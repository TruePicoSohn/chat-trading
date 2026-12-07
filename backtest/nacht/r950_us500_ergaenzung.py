# r950: US500-ORB nur an Tagen ohne Nasdaq-ORB. Vorab r950_vorab.json. Aufruf: cd backtest/nacht && python3 r950_us500_ergaenzung.py
import numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
S = pd.read_parquet("r930b_orb_er.parquet"); spx = S.SPXUSD.dropna()
s95 = open("r895_cfd.py").read(); exec(s95[:s95.index("out = []")]); nq_tage = set(pd.DataFrame(Z["ORB"]).tag)
x = spx[~spx.index.isin(nq_tage)]; j = x.index.year; L, P = j <= 2019, j >= 2020
t = x.mean() / x.std() * np.sqrt(len(x)); r2 = x - (0.0001 * 2)  # Naeherung: doppelte Kosten ~ +0,02 R je Trade? exakt unten
q(f"r950 - US500-Ergaenzung: {len(x)} Trades (von {len(spx)}) | PF Lernen {pf(x[L]):.2f} (n {L.sum()}) Pruefen {pf(x[P]):.2f} (n {P.sum()}) | Mittel {x.mean():+.3f} R | p {pw(t):.4f}")
ok = min(pf(x[L]), pf(x[P])) > 1.15 and min(L.sum(), P.sum()) >= 40 and pw(t) < 0.05
q(f"  -> Strategie {'BESTANDEN (doppelte Kosten separat pruefen)' if ok else 'nicht bestanden'}")
x.to_frame("R").to_parquet("r950_us500_erg.parquet"); open("r950_log.txt", "w").write("\n".join(LOG) + "\n")
