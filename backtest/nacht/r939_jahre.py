# r939 (Diagnose): ORB-Pfad-Effizienz je Jahr (bestaetigt / nicht, R je Trade) auf NQ-Futures und NAS100-CFD - haelt der Effekt bis 2026? Aufruf: cd backtest/nacht && python3 r939_jahre.py
import glob, numpy as np, pandas as pd, numba
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
F = pd.read_parquet("r924_orb_er.parquet")
s95 = open("r895_cfd.py").read(); exec(s95[:s95.index("out = []")])
W5 = K[(K.m >= 570) & (K.m < 575)].copy(); W5["tg"] = W5.index.normalize()
W5["schritt"] = np.where(W5.m == 570, (W5.c - W5.o).abs(), W5.groupby("tg").c.diff().abs())
g = W5.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum"), n_=("c", "size")); g = g[(g.n_ >= 4) & (g.weg > 0)]
e = (g.c - g.o).abs() / g.weg; er = e / e.rolling(20, min_periods=15).mean().shift(1)
C_ = pd.DataFrame(Z["ORB"]).set_index("tag").sort_index(); C_ = C_[er.reindex(C_.index).notna()]; C_["ER"] = er.reindex(C_.index) > 1
for nm, D in (("Futures", F), ("CFD", C_)):
    j = D.groupby(D.index.year).apply(lambda x: pd.Series({"ja": x.R[x.ER].mean(), "nein": x.R[~x.ER].mean(), "n": len(x)}))
    q(f"{nm}: " + " ".join(f"{y}:{r.ja:+.2f}/{r.nein:+.2f}" for y, r in j.iterrows()) + f" | Jahre bestaetigt > nicht: {(j.ja > j.nein).sum()}/{len(j)}")
open("r939_log.txt", "w").write("\n".join(LOG) + "\n")
