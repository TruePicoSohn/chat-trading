# r915 (Selbstpruefung): Sind die bestandenen adaptiven Filter nur Hebel? Gewichte auf Mittel 1 normiert (gleiches Gesamtrisiko) + Jahres-Bootstrap der Sharpe-Differenz.
# Aufruf: cd backtest/nacht && python3 r915_hebel_check.py
import numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
def adaptiv(R, b, n=250):
    w = np.ones(len(R)); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = 1.5 if b[i] else 0.5
    return w
F = {}
E = pd.read_parquet("r902_orb_eff.parquet"); F["ORB x EFF (Futures, r901)"] = (E.R, E.EFF)
F["ORB x A1 (Futures, r891)"] = (E.R, E.A1)
s95 = open("r895_cfd.py").read(); exec(s95[:s95.index("out = []")])
for nm in ("ORB", "KA"):
    D = pd.DataFrame(Z[nm]).set_index("tag").sort_index(); F[f"{nm} x A1 (CFD, r895)"] = (D.R, D.b.astype(bool))
s93 = open("r893_kern_adaptiv.py").read(); exec(s93[:s93.index("R, b = KA.R")]); F["KA x A1 (Futures, r893)"] = (KA.R, KA.best.astype(bool))
rng = np.random.default_rng(915)
q("r915 - Hebel-Pruefung: Gewichte auf Mittel 1 normiert | Sharpe-Differenz im Jahres-Bootstrap (1.000x)")
for nm, (R, b) in F.items():
    w = adaptiv(R, b); ev = np.arange(len(R)) >= 250; R2 = R[ev]; w2 = w[ev] / w[ev].mean(); g = R2 * w2; d = g - R2
    t = d.mean() / d.std() * np.sqrt(len(d)); jahre = R2.index.year.values; uj = np.unique(jahre); diffs = []
    for _ in range(1000):
        pick = rng.choice(uj, len(uj)); idx = np.concatenate([np.flatnonzero(jahre == j) for j in pick])
        diffs.append(sh(g.values[idx]) - sh(R2.values[idx]))
    diffs = np.array(diffs)
    q(f"  {nm:28s} mittleres Gewicht {w[ev].mean():.3f} | normiert: Summe {R2.sum():+.0f} -> {g.sum():+.0f} R, p {pw(t):.4f} | Sharpe {sh(R2):.3f} -> {sh(g):.3f}, Bootstrap: besser in {(diffs > 0).mean():.0%}")
open("r915_log.txt", "w").write("\n".join(LOG) + "\n")
